"""For self-directed customers: rank the tasks that a message could be about.

A messaging engine uses the result to check which messages a customer is eligible
for. It owns the messages themselves, including their wording and approval.
"""

import json
from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from journey_engine.engine import Status, TaskResult, check_list, due_dates, raised_to_top, rank
from journey_engine.task_list import Channel, TaskList, TaskRow
from journey_engine.tasks import Importance, Task, TaskTable


class State(StrEnum):
    OPEN = "open"  # we know it is for them and not completed, so a message can say so
    UNKNOWN = "unknown"  # we can't be sure, so only a general message fits


@dataclass(frozen=True)
class RankedTask:
    rank: int  # 1 is best
    task: str
    state: State
    due: date | None


def rank_tasks(table: TaskTable, task_list: TaskList, today: date) -> tuple[RankedTask, ...]:
    """Rank every task that still matters to a self-directed customer.

    Tasks that are completed, not for them, behind an open step, or in a later phase
    are left out.
    """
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
    return tuple(
        RankedTask(
            rank=number,
            task=task.id,
            state=State.UNKNOWN if task.id in unsure else State.OPEN,
            due=deadlines.get(task.id),
        )
        for number, task in enumerate(sorted(ready, key=sort_key), start=1)
    )


def to_json(task_list: TaskList, ranked: tuple[RankedTask, ...]) -> str:
    """Write the ranked tasks the way the messaging engine reads them."""
    return json.dumps(
        {
            "client": task_list.client,
            "version": task_list.version,
            "tasks": [
                {
                    "rank": item.rank,
                    "task": item.task,
                    "state": item.state,
                    "due": item.due.isoformat() if item.due else None,
                }
                for item in ranked
            ],
        }
    )


def _status(
    table: TaskTable, task: Task, row: TaskRow, has_unmet: bool, waiting_for: tuple[str, ...]
) -> Status:
    if table.areas[task.area].intake:
        return Status.DONE  # never a message, and nothing waits for it
    if row.applies is False or task.phase > table.self_directed_phase:
        return Status.SKIP
    if row.completed and not (task.calculates and has_unmet):
        return Status.DONE
    return Status.WAITING if waiting_for else Status.READY
