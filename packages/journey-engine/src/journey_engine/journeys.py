"""Next tasks for one client, from the journey that fits their situation.

The task processor finds the journey. This puts its steps in order, the same way for advised
and self-directed clients. Turning tasks into cards happens elsewhere.
"""

import json
from dataclasses import dataclass
from datetime import date

from journey_engine import rules
from journey_engine.engine import check_list
from journey_engine.task_list import Channel, TaskList, TaskListError, TaskRow
from journey_engine.tasks import Journey, TaskTable


@dataclass(frozen=True)
class NextTask:
    task: str
    is_open: bool  # False when we can't be sure it is for them and not done
    in_journey: bool
    advisor: bool  # True when an advisor has to do this. Never show it to the client
    due: date | None


@dataclass(frozen=True)
class NextTasks:
    journey: Journey
    certain: bool  # False when a missing fact could change the journey
    next: tuple[NextTask, ...]  # close deadlines, then every step left in the journey, in order
    others: tuple[NextTask, ...]  # tasks that are in no journey, best first


def pick(table: TaskTable, task_list: TaskList, today: date) -> NextTasks:
    """List what a client should do next: close deadlines, then the steps left in their journey.

    A step we are unsure of keeps its place, so the order always matches the journey. Tasks in
    no journey are listed separately. Steps from other journeys are left out.
    """
    check_list(table, task_list, today, task_list.channel)
    journey = next((item for item in table.journeys if item.id == task_list.journey), None)
    if journey is None:
        raise TaskListError(f"the engine doesn't know the journey {task_list.journey}")
    rows = task_list.rows

    # A later phase keeps a task from self-directed customers, unless it is a step.
    is_advised = task_list.channel is Channel.ADVISED
    left = {
        task.id: task
        for task in table.tasks
        if not (table.areas[task.area].intake or task.calculates)
        and not _is_settled(rows[task.id])
        and (is_advised or task.phase <= table.self_directed_phase or task.id in journey.steps)
    }

    def is_ready(task_id: str) -> bool:
        return all(_is_settled(rows[first]) for first in table.wait_for.get(task_id, ()))

    def describe(task_id: str) -> NextTask:
        row = rows[task_id]
        is_open = _is_open(row) and is_ready(task_id)
        return NextTask(task_id, is_open, task_id in journey.steps, row.advisor, row.due)

    def sort_key(item: NextTask) -> tuple[bool, int, date, bool]:
        return not rows[item.task].reconfirm, left[item.task].importance, _due(item), not item.is_open

    urgent = sorted((describe(task) for task in left if _is_urgent(rows[task], today)), key=_due)
    listed = {item.task for item in urgent}
    steps = [describe(task) for task in journey.steps if task in left and task not in listed]
    listed |= {task for item in table.journeys for task in item.steps}
    others = [describe(task) for task in left if task not in listed and is_ready(task)]
    return NextTasks(
        journey, task_list.journey_certain, (*urgent, *steps), tuple(sorted(others, key=sort_key))
    )


def to_json(task_list: TaskList, picked: NextTasks) -> str:
    """Write the next tasks for whatever turns them into cards."""
    journey = picked.journey
    return json.dumps(
        {
            "client": task_list.client,
            "version": task_list.version,
            "journey": {"id": journey.id, "name": journey.name, "why": journey.why},
            "journey_certain": picked.certain,
            "next_tasks": [_as_dict(item) for item in picked.next],
            "other_tasks": [_as_dict(item) for item in picked.others],
        }
    )


def _as_dict(item: NextTask) -> dict[str, str | bool | None]:
    return {
        "task": item.task,
        "state": "open" if item.is_open else "unknown",
        "due": item.due.isoformat() if item.due else None,
        "in_journey": item.in_journey,
        "advisor": item.advisor,
    }


def _is_open(row: TaskRow) -> bool:
    # For a couple, "not completed" only means an advisor hasn't confirmed it yet.
    return row.applies is True and row.completed is False and not row.advisor


def _is_settled(row: TaskRow) -> bool:
    return row.applies is False or row.completed is True


def _due(item: NextTask) -> date:
    return item.due or date.max


def _is_urgent(row: TaskRow, today: date) -> bool:
    return row.due is not None and (row.due - today).days <= rules.DEADLINE_WINDOW_DAYS
