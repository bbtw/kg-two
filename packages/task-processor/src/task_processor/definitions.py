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
    applies_to: str | None = None  # a check or a yes/no fact
    toward: str | None = None  # or the bigger task it leads to, and it's for them while that is open
    done_button: bool = False  # the client can tell us it is done. See mark_done in processor.py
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
class DefinitionTable:
    version: str
    definitions: tuple[Definition, ...]

    @cached_property
    def by_id(self) -> dict[str, Definition]:
        """Map each task id to its task."""
        return {task.id: task for task in self.definitions}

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
        )
    except (KeyError, TypeError) as error:
        raise DefinitionError(f"{path.name}: missing or unexpected field: {error}") from error

    problems = [
        f"{task.id}: {problem}" for task in table.definitions for problem in _problems(task, table)
    ]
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


def _is_question(name: str) -> bool:
    return name in CHECKS or FACT_TYPES.get(name) is bool


def _is_simple(records: tuple[str, ...]) -> bool:
    return bool(records) and all(FACT_TYPES.get(name) in (bool, str) for name in records)


def _problems(task: Definition, table: DefinitionTable) -> list[str]:
    problems: list[str] = []
    for name in (task.applies_to, task.done_when, task.self_directed_check):
        if name is not None and not _is_question(name):
            problems.append(f"{name} is not a check or a yes/no fact")
    if (task.applies_to is None) == (task.toward is None):
        problems.append("it needs either applies_to or toward")
    if task.toward is not None and task.toward not in table.by_id:
        problems.append(f"unknown task {task.toward}")
    elif task.toward is not None and table.by_id[task.toward].toward is not None:
        problems.append(f"{task.toward} is a small step itself")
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
    if task.done_button and (task.due or task.specialist or task.calculates):
        problems.append("a done button can't finish a deadline, a calculation, or a specialist task")
    if task.done_button and not _is_simple(task.records):
        problems.append("a done button needs records, and none can be an amount, a date, or a list")
    if task.scope is Scope.HOUSEHOLD and "household" not in task.needs:
        problems.append("a household task must need household, to know if there is a partner")
    return problems
