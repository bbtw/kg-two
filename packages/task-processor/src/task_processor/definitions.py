"""The processor's part of the task table: who a task is for and when it is completed."""

from dataclasses import dataclass
from enum import StrEnum
from functools import cached_property
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Any

import yaml

from task_processor.checks import CHECKS, DUE_DATES
from task_processor.facts import CALCULATED_FACTS, FACT_TYPES


class Scope(StrEnum):
    PERSON = "person"  # the client's own facts are enough
    HOUSEHOLD = "household"  # needs the partner's facts too, if there is one


@dataclass(frozen=True)
class Definition:
    id: str
    scope: Scope
    applies_to: str  # a check or a yes/no fact
    needs: tuple[str, ...] = ()
    gives: str | None = None
    calculates: str | None = None  # a calculated fact
    records: tuple[str, ...] = ()  # facts this task puts on file
    good_for_months: int | None = None  # how long those facts stay current
    yearly: bool = False  # those facts are needed again each year
    done_when: str | None = None  # a check or a yes/no fact; default: records are current
    self_directed_check: str | None = None  # for them, this alone decides if it is needed
    specialist: bool = False  # another engine decides it. See specialist_answers in facts.py
    can_decline: bool = False
    reconfirm_after_family_change: bool = False
    due: str | None = None  # a name in DUE_DATES


@dataclass(frozen=True)
class JourneyDefinition:
    """Who a journey fits. The last one in the table is for everyone else."""

    id: str
    any_open: tuple[str, ...] = ()  # tasks: it fits if one is for them and not completed
    when: str | None = None  # or a check or a yes/no fact
    likely_when: str | None = None  # a guess, for when we don't know


@dataclass(frozen=True)
class DefinitionTable:
    version: str
    definitions: tuple[Definition, ...]
    journeys: tuple[JourneyDefinition, ...]  # the first one that fits is theirs

    @cached_property
    def givers(self) -> dict[str, Definition]:
        """Map each result to the task that gives it."""
        return {task.gives: task for task in self.definitions if task.gives}


class DefinitionError(ValueError):
    """The task table refers to something the processor doesn't have."""


def load_definitions(path: Path) -> DefinitionTable:
    """Load and validate the processor's part of the task table."""
    raw: dict[str, Any] = yaml.safe_load(path.read_text())
    try:
        table = DefinitionTable(
            raw["version"],
            tuple(_parse(task) for task in raw["tasks"]),
            tuple(_parse_journey(journey) for journey in raw["journeys"]),
        )
    except (KeyError, TypeError) as error:
        raise DefinitionError(f"{path.name}: missing or unexpected field: {error}") from error

    problems = [
        f"{task.id}: {problem}" for task in table.definitions for problem in _problems(task, table)
    ]
    problems += _journey_problems(table)
    if not problems:
        links = {task.id: [table.givers[n].id for n in task.needs] for task in table.definitions}
        try:
            TopologicalSorter(links).prepare()
        except CycleError as error:
            problems.append(f"tasks need each other in a loop: {' -> '.join(error.args[1])}")
    if problems:
        raise DefinitionError(f"{path.name}: {'; '.join(problems)}")
    return table


def _parse(raw: dict[str, Any]) -> Definition:
    shared = {name: value for name, value in raw.items() if name not in ("name", "engine")}
    own = shared.pop("processor")
    fields = {**shared, **own}
    return Definition(
        **{
            **fields,
            "scope": Scope[fields["scope"].upper()],
            "needs": tuple(fields.get("needs", ())),
            "records": tuple(fields.get("records", ())),
        }
    )


def _parse_journey(raw: dict[str, Any]) -> JourneyDefinition:
    own = raw["processor"]
    return JourneyDefinition(**{"id": raw["id"], **own, "any_open": tuple(own.get("any_open", ()))})


def _is_question(name: str) -> bool:
    return name in CHECKS or FACT_TYPES.get(name) is bool


def _journey_problems(table: DefinitionTable) -> list[str]:
    ids = {task.id for task in table.definitions}
    problems: list[str] = []
    for journey in table.journeys:
        problems += [f"{journey.id}: unknown task {task}" for task in journey.any_open if task not in ids]
        problems += [
            f"{journey.id}: {name} is not a check or a yes/no fact"
            for name in filter(None, (journey.when, journey.likely_when))
            if not _is_question(name)
        ]
    return problems


def _problems(task: Definition, table: DefinitionTable) -> list[str]:
    problems: list[str] = []
    for name in (task.applies_to, task.done_when, task.self_directed_check):
        if name is not None and not _is_question(name):
            problems.append(f"{name} is not a check or a yes/no fact")
    problems += [f"nothing gives {need}" for need in task.needs if need not in table.givers]
    problems += [f"unknown fact {name}" for name in task.records if name not in FACT_TYPES]
    if task.calculates is not None and task.calculates not in CALCULATED_FACTS:
        problems.append(f"nothing calculates {task.calculates}")
    if task.due is not None and task.due not in DUE_DATES:
        problems.append(f"unknown deadline {task.due}")
    own_rule = task.records or task.done_when or task.calculates or task.self_directed_check
    if task.specialist and own_rule:
        problems.append("a specialist task can't also have its own rule for when it is completed")
    if not (task.specialist or own_rule):
        problems.append("nothing says when it is completed")
    if task.scope is Scope.HOUSEHOLD and "household" not in task.needs:
        problems.append("a household task must need household, to know if there is a partner")
    return problems
