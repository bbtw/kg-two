"""For self-directed customers: rank the tasks that a message could be about.

A messaging engine uses the result to check which messages a customer is eligible
for. It owns the messages themselves, including their wording and approval.
"""

import json
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from journey_engine.engine import Status, TaskResult, check_list, due_dates, raised_to_top, rank
from journey_engine.task_list import Channel, TaskList, TaskRow
from journey_engine.tasks import Importance, Task, TaskTable, Topic


class State(StrEnum):
    OPEN = "open"  # we know it is for them and not completed, so a message can say so
    UNKNOWN = "unknown"  # we can't be sure, so only a general message fits
    ASK = "ask"  # we don't have this fact, or it is old, so a message can ask for it


@dataclass(frozen=True)
class RankedTask:
    rank: int  # 1 is best
    task: str
    state: State
    due: date | None
    in_topic: bool = True  # False for a step to do before the topic they picked, or a deadline


class TopicError(ValueError):
    """The customer picked a topic that isn't in the task table."""


def rank_tasks(
    table: TaskTable, task_list: TaskList, today: date, topic_id: str | None = None
) -> tuple[RankedTask, ...]:
    """Rank every task that still matters to a self-directed customer.

    Tasks that are completed, not for them, behind an open step, or in a later phase
    are left out. A question comes right after the first task it would help answer, so
    the customer has a reason to answer it.

    If the customer picked a topic, only its tasks are listed, plus two kinds of others:
    steps we know they should finish first, and anything with a close deadline.
    """
    if topic_id is not None and topic_id not in table.topics:
        raise TopicError(f"no topic called {topic_id}; pick from {', '.join(table.topics)}")
    topic = table.topics[topic_id] if topic_id is not None else None
    check_list(table, task_list, today, Channel.SELF_DIRECTED)
    rows = task_list.rows
    results: dict[str, TaskResult] = {}
    unsure: set[str] = set()
    for task in table.in_needs_order:
        unmet = {
            need: table.givers[need].id
            for need in task.needs
            if results[table.givers[need].id].status not in (Status.DONE, Status.SKIP)
        }
        # Only a step we know is open holds others back. Otherwise a customer who
        # never tells us about their debts would never see a savings message.
        waiting_for = tuple(
            need
            for need, giver in unmet.items()
            if results[giver].status is Status.WAITING or giver not in unsure
        )
        row = rows[task.id]
        results[task.id] = TaskResult(
            task, _status(table, task, row, bool(unmet), waiting_for), row.applies, waiting_for
        )
        is_open = row.applies is True and row.completed is False
        if not is_open or unmet or task.calculates:
            unsure.add(task.id)

    deadlines = due_dates(table, rows, results)
    raised = raised_to_top(table, rows, results)

    def sort_key(task: Task) -> tuple[bool, int, Importance, date]:
        importance = Importance.TOP if task.id in raised else task.importance
        is_later, importance, due = rank(importance, deadlines.get(task.id), today)
        if task.id not in unsure or task.id in raised:
            certainty = 0  # we know it needs attention
        else:
            certainty = 1 if rows[task.id].applies else 2  # last: it may not be for them
        return is_later, certainty, importance, due

    ready = [
        task
        for task in table.tasks
        if results[task.id].status is Status.READY and not task.calculates
    ]
    if topic:
        first = _steps_before(table, topic, results, unsure)
        ready = [t for t in ready if topic.covers(t) or t.id in first or not sort_key(t)[0]]

    states: dict[str, State] = {}
    outside: set[str] = set()
    for task in sorted(ready, key=sort_key):
        states[task.id] = State.UNKNOWN if task.id in unsure else State.OPEN
        is_covered = topic is None or topic.covers(task)
        if not is_covered:
            outside.add(task.id)
        if task.id in unsure and is_covered:
            for question in _questions_for(table, (*(topic.needs if topic else ()), *task.needs)):
                if _can_ask(table, question, rows[question.id]):
                    states.setdefault(question.id, State.ASK)
    return tuple(
        RankedTask(number, task_id, state, deadlines.get(task_id), task_id not in outside)
        for number, (task_id, state) in enumerate(states.items(), start=1)
    )


def _steps_before(
    table: TaskTable, topic: Topic, results: dict[str, TaskResult], unsure: set[str]
) -> set[str]:
    """Find the open steps that a topic, or any task in it, is waiting for."""
    found: set[str] = set()
    to_check = [*topic.needs]
    for result in results.values():
        if topic.covers(result.task) and result.status is Status.WAITING:
            to_check += result.waiting_for
    seen: set[str] = set()
    while to_check:
        giver = results[table.givers[to_check.pop()].id]
        if giver.task.id in seen:
            continue
        seen.add(giver.task.id)
        if giver.status is Status.WAITING:
            to_check += giver.waiting_for
        elif giver.status is Status.READY and giver.task.id not in unsure:
            found.add(giver.task.id)
    return found


def _questions_for(table: TaskTable, needs: tuple[str, ...]) -> Iterator[Task]:
    """The questions that give these results, directly or through a calculation."""
    for need in needs:
        giver = table.givers[need]
        if table.areas[giver.area].intake:
            yield giver
        elif giver.calculates:
            yield from _questions_for(table, giver.needs)


def _can_ask(table: TaskTable, question: Task, row: TaskRow) -> bool:
    is_missing = row.applies is True and row.completed is False
    return question.self_directed_ask and question.phase <= table.self_directed_phase and is_missing


def to_json(
    task_list: TaskList, ranked: tuple[RankedTask, ...], topic_id: str | None = None
) -> str:
    """Write the ranked tasks the way the messaging engine reads them."""
    return json.dumps(
        {
            "client": task_list.client,
            "version": task_list.version,
            **({"topic": topic_id} if topic_id else {}),
            "tasks": [
                {
                    "rank": item.rank,
                    "task": item.task,
                    "state": item.state,
                    "due": item.due.isoformat() if item.due else None,
                    **({"in_topic": item.in_topic} if topic_id else {}),
                }
                for item in ranked
            ],
        }
    )


def _status(
    table: TaskTable, task: Task, row: TaskRow, has_unmet: bool, waiting_for: tuple[str, ...]
) -> Status:
    if table.areas[task.area].intake:
        return Status.DONE  # nothing waits for a question, and rank_tasks adds them later
    if row.applies is False or task.phase > table.self_directed_phase:
        return Status.SKIP
    if row.completed and not (task.calculates and has_unmet):
        return Status.DONE
    return Status.WAITING if waiting_for else Status.READY
