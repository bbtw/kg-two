"""The engine's part of the task table: what each task needs, how it ranks, what to say."""

from dataclasses import dataclass
from datetime import date
from enum import IntEnum
from functools import cached_property
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Any

import yaml


class Importance(IntEnum):
    TOP = 1
    HIGH = 2
    MEDIUM = 3
    LOW = 4


@dataclass(frozen=True)
class Area:
    """A label that groups tasks for display and approval."""

    name: str
    owner: str | None
    approved_on: date | None
    intake: bool = False  # its tasks only collect facts, so they are never a message


@dataclass(frozen=True)
class Task:
    id: str
    name: str
    area: str
    importance: Importance
    action: str  # shown when the task is not completed
    ask: str  # shown when we don't know; the same as action unless given
    why: str
    phase: int  # self-directed customers only get tasks up to the table's phase
    needs: tuple[str, ...] = ()  # what other tasks must give first
    gives: str | None = None  # what other tasks can need
    calculates: str | None = None  # a number worked out for the client, not a step


@dataclass(frozen=True)
class TaskTable:
    version: str
    areas: dict[str, Area]
    tasks: tuple[Task, ...]
    self_directed_phase: int = 1

    @cached_property
    def givers(self) -> dict[str, Task]:
        """Map each result to the task that gives it."""
        return {task.gives: task for task in self.tasks if task.gives}

    @cached_property
    def in_needs_order(self) -> list[Task]:
        """Return tasks so that each one comes after everything it needs."""
        by_id = {task.id: task for task in self.tasks}
        links = {task.id: [self.givers[need].id for need in task.needs] for task in self.tasks}
        return [by_id[task_id] for task_id in TopologicalSorter(links).static_order()]


class TaskError(ValueError):
    """The task table is incomplete or refers to something that doesn't exist."""


def load_tasks(path: Path) -> TaskTable:
    """Load and validate the engine's part of the task table."""
    raw: dict[str, Any] = yaml.safe_load(path.read_text())
    try:
        table = TaskTable(
            version=raw["version"],
            areas={name: Area(**area) for name, area in raw["areas"].items()},
            tasks=tuple(_parse(task) for task in raw["tasks"]),
            self_directed_phase=raw["self_directed_phase"],
        )
    except (KeyError, TypeError) as error:
        raise TaskError(f"{path.name}: missing or unexpected field: {error}") from error

    problems = _problems(table)
    if problems:
        raise TaskError(f"{path.name}: {'; '.join(problems)}")
    return table


def _parse(raw: dict[str, Any]) -> Task:
    shared = {name: value for name, value in raw.items() if name != "processor"}
    own = shared.pop("engine")
    fields = {**shared, **own}
    return Task(
        **{
            **fields,
            "importance": Importance[fields["importance"].upper()],
            "ask": fields.get("ask", fields["action"]),
            "needs": tuple(fields.get("needs", ())),
        }
    )


def _problems(table: TaskTable) -> list[str]:
    ids = [task.id for task in table.tasks]
    results = [task.gives for task in table.tasks if task.gives]
    problems = [f"{name} is listed twice" for name in sorted({i for i in ids if ids.count(i) > 1})]
    problems += [
        f"{name} is given by two tasks" for name in sorted({r for r in results if results.count(r) > 1})
    ]
    phases = [("self_directed_phase", table.self_directed_phase)]
    phases += [(f"{task.id}: phase", task.phase) for task in table.tasks]
    problems += [f"{name} must be 1 or more" for name, n in phases if type(n) is not int or n < 1]
    for task in table.tasks:
        if task.area not in table.areas:
            problems.append(f"{task.id}: unknown area {task.area}")
        problems += [f"{task.id}: nothing gives {need}" for need in task.needs if need not in results]
    if not problems:
        problems += [
            f"{task.id}: phase {task.phase} needs {need} from a later phase"
            for task in table.tasks
            for need in task.needs
            if table.givers[need].phase > task.phase
        ]
        try:
            _ = table.in_needs_order
        except CycleError as error:
            problems.append(f"tasks need each other in a loop: {' -> '.join(error.args[1])}")
    return problems
