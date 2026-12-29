"""Turn client facts into a task list: which tasks apply, and which are completed."""

import json
from dataclasses import dataclass, field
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
from task_processor.definitions import Definition, DefinitionTable, JourneyDefinition, Scope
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
    journey: str
    journey_certain: bool  # False when a missing fact could change it


def process(
    table: DefinitionTable, facts: ClientFacts, client: str, channel: Channel = Channel.ADVISED
) -> TaskList:
    """Work out one row for every task."""
    answered = (facts.value("specialist_answers") or {}).keys()
    if unexpected := answered - {task.id for task in table.definitions if task.specialist}:
        raise FactError(f"specialist_answers: not specialist tasks: {', '.join(sorted(unexpected))}")
    facts = with_calculations(facts)
    rows = tuple(_row(task, facts, table, channel) for task in table.definitions)
    journey, doubts = _place(table, facts, rows)
    return TaskList(client, table.version, facts.today, channel, rows, journey, not doubts)


# Without these, a check still has an answer, so they are never what is missing.
HAS_FALLBACK = {
    "declined",
    "emergency_savings_goal",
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
        missed = watched.missed - HAS_FALLBACK
        if not task.specialist:
            missed.discard("specialist_answers")
        for name in missed & CALCULATIONS.keys():
            missed = missed - {name} | _missing_for_calculation(name, facts)
        found[task.id] = frozenset(missed)
    return found


def missing_for_journey(
    table: DefinitionTable, facts: ClientFacts, channel: Channel = Channel.ADVISED
) -> frozenset[str]:
    """The missing facts that keep us from being sure which journey a customer is on.

    Empty if we are sure, or if it depends on a partner's facts.
    """
    rows = process(table, facts, "", channel).rows
    unsure = {row.task for row in rows if _is_open(row) is None}
    missing = missing_facts(table, facts, channel)
    watched = _WatchedFacts(facts.facts, facts.today)
    for journey in _place(table, facts, rows)[1]:
        for name in filter(None, (journey.when, journey.likely_when)):
            _answer(name, watched)
        for task in unsure.intersection(journey.any_open):
            watched.missed.update(missing.get(task, ()))
    return frozenset(watched.missed - HAS_FALLBACK)


def _place(
    table: DefinitionTable, facts: ClientFacts, rows: tuple[TaskRow, ...]
) -> tuple[str, list[JourneyDefinition]]:
    """Find the first journey that fits, and any before it that we couldn't rule out."""
    by_task = {row.task: row for row in rows}
    *journeys, everyone_else = table.journeys
    doubts: list[JourneyDefinition] = []
    for journey in journeys:
        fits = _fits(journey, facts, by_task)
        if fits is None:
            # Their age, or one partner's facts, can make it our best guess. Age can also rule it out.
            fits = _answer(journey.likely_when, facts) if journey.likely_when else None
            if fits is not False:
                doubts.append(journey)
        if fits:
            return journey.id, doubts
    return everyone_else.id, doubts


def _fits(
    journey: JourneyDefinition, facts: ClientFacts, rows: dict[str, TaskRow]
) -> bool | None:
    if journey.when:
        return _answer(journey.when, facts)
    found = [_is_open(rows[task]) for task in journey.any_open]
    return True if True in found else None if None in found else False


def _is_open(row: TaskRow) -> bool | None:
    if row.applies is False or row.completed:
        return False
    # For a couple, "not completed" only means an advisor hasn't confirmed it yet.
    if row.advisor or row.applies is None or row.completed is None:
        return None
    return True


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
        f'  "journey": {json.dumps(task_list.journey)},\n'
        f'  "journey_certain": {int(task_list.journey_certain)},\n'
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
        applies = _answer(task.applies_to, facts)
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
