"""Turn client facts into a task list: which tasks apply, and which are completed."""

import json
from dataclasses import dataclass, field, replace
from datetime import date
from enum import StrEnum
from typing import Any

from task_processor import rules
from task_processor.calculations import CALCULATIONS, with_calculations
from task_processor.checks import (
    CHECKS,
    DUE_DATES,
    in_doubt_after_family_change,
    on_file,
)
from task_processor.definitions import Definition, DefinitionTable, Scope
from task_processor.facts import ClientFacts, Fact, FactError, add_months


class Channel(StrEnum):
    ADVISED = "advised"
    SELF_DIRECTED = "self_directed"  # no advisor, and the answers decide which messages fit


@dataclass(frozen=True)
class TaskRow:
    task: str
    applies: bool | None  # None when we don't know
    completed: bool | None  # None when we don't know, or it doesn't apply
    advisor: bool  # True when an advisor has to do this, not the client
    reconfirm: bool  # True when a family change put it in doubt, so it should be asked soon
    due: date | None


@dataclass(frozen=True)
class TaskList:
    client: str  # an internal ID, not a name
    version: str  # of the task table
    as_of: date
    channel: Channel
    rows: tuple[TaskRow, ...]


def process(
    table: DefinitionTable, facts: ClientFacts, client: str, channel: Channel = Channel.ADVISED
) -> TaskList:
    """Work out one row for every task."""
    answered = (facts.value("specialist_answers") or {}).keys()
    if unexpected := answered - {task.id for task in table.definitions if task.specialist}:
        raise FactError(f"specialist_answers: not specialist tasks: {', '.join(sorted(unexpected))}")
    facts = with_calculations(facts)
    rows = tuple(_row(task, facts, table, channel) for task in table.definitions)
    return TaskList(client, table.version, facts.today, channel, rows)


def mark_done(table: DefinitionTable, facts: ClientFacts, task_id: str) -> ClientFacts:
    """Add a tap on "I've done this" to a client's facts, dated today."""
    task = table.by_id.get(task_id)
    if task is None or not task.done_button:
        raise FactError(f"{task_id} doesn't have a done button")
    taps = {**(facts.value("marked_done") or {}), task_id: facts.today}
    return replace(facts, facts={**facts.facts, "marked_done": Fact(taps, facts.today, "client")})


# Without these, a check still has an answer, so only a step that asks for one can be missing it.
HAS_FALLBACK = {
    "declined",
    "emergency_savings_goal",
    "marked_done",
    "social_security_claim_date",
    "social_security_eligible",
}


@dataclass(frozen=True)
class _WatchedFacts(ClientFacts):
    """Remembers every fact that was looked for and not found."""

    missed: set[str] = field(default_factory=set)

    def get(self, name: str) -> Fact | None:
        fact = super().get(name)
        if fact is None:
            self.missed.add(name)
        return fact


def missing_facts(
    table: DefinitionTable, facts: ClientFacts, channel: Channel = Channel.ADVISED
) -> dict[str, frozenset[str]]:
    """For each task we have no answer for, the facts we looked for and don't have.

    A set can be empty, such as when the answer depends on a partner's facts.
    """
    known = with_calculations(facts).facts
    found: dict[str, frozenset[str]] = {}
    for task in table.definitions:
        watched = _WatchedFacts(known, facts.today)
        row = _row(task, watched, table, channel)
        if row.applies is False or (row.applies and row.completed is not None):
            continue
        # The step that asks for a fact does need it, even if everything else can do without.
        asks_for = set() if task.done_when else set(task.records)
        missed = watched.missed - (HAS_FALLBACK - asks_for)
        if not task.specialist:
            missed.discard("specialist_answers")
        for name in missed & CALCULATIONS.keys():
            missed = missed - {name} | _missing_for_calculation(name, facts)
        found[task.id] = frozenset(missed)
    return found


def _missing_for_calculation(name: str, facts: ClientFacts) -> set[str]:
    watched = _WatchedFacts(facts.facts, facts.today)
    if watched.value("has_partner") is False:
        CALCULATIONS[name](watched)
    return watched.missed


def to_json(task_list: TaskList) -> str:
    """Write a task list the way the engine reads it: 1, 0, or null for unknown."""
    rows = [
        json.dumps(
            {
                "task": row.task,
                "applies": _as_number(row.applies),
                "completed": _as_number(row.completed),
                "advisor": int(row.advisor),
                "reconfirm": int(row.reconfirm),
                "due": row.due.isoformat() if row.due else None,
            }
        )
        for row in task_list.rows
    ]
    return (
        "{\n"
        f'  "client": {json.dumps(task_list.client)},\n'
        f'  "version": {json.dumps(task_list.version)},\n'
        f'  "as_of": "{task_list.as_of.isoformat()}",\n'
        f'  "channel": "{task_list.channel}",\n'
        '  "tasks": [\n    ' + ",\n    ".join(rows) + "\n  ]\n}\n"
    )


def _as_number(answer: bool | None) -> int | None:
    return None if answer is None else int(answer)


def _row(
    task: Definition, facts: ClientFacts, table: DefinitionTable, channel: Channel
) -> TaskRow:
    answer = _specialist_answer(task, facts)
    own_check = task.self_directed_check if channel is Channel.SELF_DIRECTED else None
    due = DUE_DATES[task.due](facts) if task.due else None
    applies: bool | None
    if answer:
        applies, completed = answer["applies"], answer["completed"]
        due = answer["due"] if task.due else None
        completed = completed if applies is not False else None
    elif own_check:
        completed = _answer(own_check, facts)
        applies = None if completed is None else True
    else:
        if task.toward:
            applies = _is_known_open(_row(table.by_id[task.toward], facts, table, channel))
        else:
            applies = _answer(task.applies_to or "", facts)
        completed = None if applies is False else _is_completed(task, facts, table, channel)
    is_open = applies and not completed  # no deadline until we know it is for them
    is_for_couple = task.scope is Scope.HOUSEHOLD and bool(facts.value("has_partner"))
    return TaskRow(
        task=task.id,
        applies=applies,
        completed=completed,
        advisor=channel is Channel.ADVISED and (is_for_couple or task.calculates is not None),
        reconfirm=(
            task.reconfirm_after_family_change
            and not own_check
            and bool(is_open)
            and in_doubt_after_family_change(facts, task.records)
        ),
        due=due if is_open else None,
    )


def _is_known_open(row: TaskRow) -> bool | None:
    """Whether a task is still to do. For a couple, only their advisor knows."""
    if row.applies is False or row.completed:
        return False
    if row.advisor or row.applies is None or row.completed is None:
        return None
    return True


def _specialist_answer(task: Definition, facts: ClientFacts) -> dict[str, Any] | None:
    """What another engine says about this task, if it said so recently."""
    fact = facts.get("specialist_answers")
    if not task.specialist or fact is None:
        return None
    if not 0 <= (facts.today - fact.as_of).days <= rules.SPECIALIST_ANSWER_MAX_AGE_DAYS:
        return None
    answer: dict[str, Any] | None = fact.value.get(task.id)
    return answer


def _answer(name: str, facts: ClientFacts) -> bool | None:
    if name in CHECKS:
        return CHECKS[name](facts)
    value: bool | None = facts.value(name)
    return value


def _is_completed(
    task: Definition, facts: ClientFacts, table: DefinitionTable, channel: Channel
) -> bool | None:
    if task.can_decline and _is_recent(_decided_on(facts, "declined", task), facts):
        return True
    has_partner = facts.value("has_partner")
    if task.scope is Scope.HOUSEHOLD and channel is Channel.ADVISED:
        if has_partner is None:
            return None
        if has_partner:
            confirmed = _decided_on(facts, "advisor_confirmed", task)
            return (
                confirmed is not None
                and _is_recent(confirmed, facts)
                and confirmed >= _last_change(task, facts, table)
            )
    completed = _is_shown_by_facts(task, facts)
    if not completed and _is_marked_done(task, facts):
        return True
    if task.scope is Scope.HOUSEHOLD and has_partner is not False and completed is False:
        return None  # a partner's facts could turn this no into a yes
    return completed


def _is_shown_by_facts(task: Definition, facts: ClientFacts) -> bool | None:
    if task.specialist:
        return None  # it hasn't told us, so we don't know
    if task.calculates:
        return facts.value(task.calculates) is not None
    if task.done_when:
        return _answer(task.done_when, facts)
    return on_file(facts, task.records, task.good_for_months, task.yearly)


def _is_marked_done(task: Definition, facts: ClientFacts) -> bool:
    """The client told us it is done, and nothing we learned later says otherwise."""
    tapped = _decided_on(facts, "marked_done", task) if task.done_button else None
    if tapped is None or tapped > facts.today or not _is_recent(tapped, facts):
        return False
    return all(fact.as_of <= tapped for name in task.records if (fact := facts.get(name)))


def _decided_on(facts: ClientFacts, kind: str, task: Definition) -> date | None:
    day: date | None = (facts.value(kind) or {}).get(task.id)
    return day


def _is_recent(day: date | None, facts: ClientFacts) -> bool:
    return day is not None and day > add_months(facts.today, -rules.CONFIRMATION_MONTHS)


def _last_change(task: Definition, facts: ClientFacts, table: DefinitionTable) -> date:
    """When this task's facts, or anything it builds on, last changed."""
    changes = [fact.last_change for name in task.records if (fact := facts.get(name))]
    for need in task.needs:
        giver = table.givers[need]
        changes.append(_last_change(giver, facts, table))
        if confirmed := _decided_on(facts, "advisor_confirmed", giver):
            changes.append(confirmed)
    return max(changes, default=date.min)
