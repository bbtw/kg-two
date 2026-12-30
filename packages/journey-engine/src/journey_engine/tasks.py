"""The engine's part of the task table: the levels, what each task needs, and what to say."""

from dataclasses import dataclass, field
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
    intake: bool = False  # its tasks only collect facts


@dataclass(frozen=True)
class Task:
    id: str
    name: str
    area: str
    importance: Importance  # for counting who can be in the live test. The ladder ignores it
    action: str  # shown when the task is not completed
    ask: str  # shown when we don't know; the same as action unless given
    why: str
    phase: int  # self-directed customers only get tasks up to the table's phase
    needs: tuple[str, ...] = ()  # what other tasks must give first
    gives: str | None = None  # what other tasks can need
    calculates: str | None = None  # a number worked out for the client, not a step
    self_directed_ask: bool = False  # an intake task self-directed customers can be asked too
    needs_money: bool = False  # takes spare money, so it waits for its level
    toward: str | None = None  # the bigger task it is a small step toward
    done_button: bool = False  # its card can have an "I've done this" button


@dataclass(frozen=True)
class Topic:
    """Something a self-directed customer can pick to explore."""

    name: str
    tasks: tuple[str, ...] = ()  # the tasks it covers, by id
    areas: tuple[str, ...] = ()  # and by area
    needs: tuple[str, ...] = ()  # what should be in place first

    def covers(self, task: Task) -> bool:
        """Whether the task is part of this topic."""
        return task.id in self.tasks or task.area in self.areas


@dataclass(frozen=True)
class Level:
    """One rung of the ladder: a small journey of its own."""

    id: str
    name: str
    why: str  # one sentence on why it comes here
    tasks: tuple[str, ...]  # task ids, in order
    jumps_line: bool = False  # its open tasks don't wait for earlier levels


@dataclass(frozen=True)
class Move:
    """Where a step goes when the one it leads to isn't for the client."""

    unless: str  # the task it leads to
    level: str  # goes first on this level instead


@dataclass(frozen=True)
class TaskTable:
    version: str
    areas: dict[str, Area]
    tasks: tuple[Task, ...]
    self_directed_phase: int = 1
    topics: dict[str, Topic] = field(default_factory=dict)
    levels: tuple[Level, ...] = ()  # the first comes first
    moves: dict[str, Move] = field(default_factory=dict)  # by task
    wait_for: dict[str, tuple[str, ...]] = field(default_factory=dict)  # task -> what to finish first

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


class TopicError(ValueError):
    """The customer picked a topic that isn't in the task table."""


def load_tasks(path: Path) -> TaskTable:
    """Load and validate the engine's part of the task table."""
    raw: dict[str, Any] = yaml.safe_load(path.read_text())
    try:
        table = TaskTable(
            version=raw["version"],
            areas={name: Area(**area) for name, area in raw["areas"].items()},
            tasks=tuple(_parse(task) for task in raw["tasks"]),
            self_directed_phase=raw["self_directed_phase"],
            topics={name: _parse_topic(**topic) for name, topic in raw["topics"].items()},
            levels=tuple(Level(**{**level, "tasks": tuple(level["tasks"])}) for level in raw["levels"]),
            moves={task: Move(**move) for task, move in raw["moves"].items()},
            wait_for={task: tuple(first) for task, first in raw["wait_for"].items()},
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


def _parse_topic(name: str, **lists: list[str]) -> Topic:
    return Topic(name, **{field_name: tuple(items) for field_name, items in lists.items()})


def _wait_for_problems(table: TaskTable) -> list[str]:
    steps = {
        task.id for task in table.tasks if not task.calculates and not table.areas[task.area].intake
    }
    named = [task for first in table.wait_for.items() for task in (first[0], *first[1])]
    return [f"wait_for: {task} is not a step" for task in named if task not in steps]


def _level_problems(table: TaskTable) -> list[str]:
    placed = [task for level in table.levels for task in level.tasks]
    ids = {task.id for task in table.tasks}
    problems = [f"{level.id}: unknown task {t}" for level in table.levels for t in level.tasks if t not in ids]
    problems += [f"{level.id}: has no tasks" for level in table.levels if not level.tasks]
    problems += [f"{task} is on no level" for task in sorted(ids - set(placed))]
    names = {level.id for level in table.levels}
    moves = table.moves.items()
    problems += [f"moves: unknown task {t}" for task, move in moves for t in (task, move.unless) if t not in ids]
    problems += [f"moves: unknown level {move.level}" for _, move in moves if move.level not in names]
    return problems + [f"{t} is on two levels" for t in sorted({t for t in placed if placed.count(t) > 1})]


def _topic_problems(table: TaskTable) -> list[str]:
    problems: list[str] = []
    ids = {task.id for task in table.tasks}
    results = {task.gives for task in table.tasks}
    for name, topic in table.topics.items():
        problems += [f"{name}: unknown task {task}" for task in topic.tasks if task not in ids]
        problems += [f"{name}: unknown area {area}" for area in topic.areas if area not in table.areas]
        problems += [f"{name}: nothing gives {need}" for need in topic.needs if need not in results]
        if not any(
            topic.covers(task) and task.phase <= table.self_directed_phase and not task.calculates
            for task in table.tasks
        ):
            problems.append(f"{name}: covers no task that self-directed customers get")
    return problems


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
        elif task.self_directed_ask and not (table.areas[task.area].intake and task.gives):
            problems.append(f"{task.id}: self_directed_ask is only for intake tasks that give a result")
        problems += [f"{task.id}: nothing gives {need}" for need in task.needs if need not in results]
        if task.toward is not None and task.toward not in ids:
            problems.append(f"{task.id}: unknown task {task.toward}")
    problems += _topic_problems(table)
    if not problems:
        problems += _wait_for_problems(table)
        problems += _level_problems(table)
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
