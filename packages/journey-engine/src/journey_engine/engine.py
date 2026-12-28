"""Sort every task from its 0s and 1s, then rank what the client can do now."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from journey_engine import rules
from journey_engine.task_list import Channel, TaskList, TaskListError, TaskRow
from journey_engine.tasks import Importance, Task, TaskTable


class Status(StrEnum):
    SKIP = "skip"  # not for this client
    DONE = "done"
    WAITING = "waiting"  # something it needs isn't completed
    READY = "ready"


@dataclass(frozen=True)
class TaskResult:
    task: Task
    status: Status
    applies: bool | None  # None when we don't know yet if it is for this client
    waiting_for: tuple[str, ...]  # needs that aren't met yet


@dataclass(frozen=True)
class Recommendation:
    task_id: str
    area: str
    version: str  # of the task table
    message: str
    why: str
    importance: Importance  # its own, or top if raised_to_top finds it
    due: date | None  # its own deadline, or that of a task waiting for it


@dataclass(frozen=True)
class Plan:
    results: tuple[TaskResult, ...]  # every task, in table order
    for_client: tuple[Recommendation, ...]  # best first
    for_advisor: tuple[Recommendation, ...]  # best first; never show to the client

    @property
    def next_steps(self) -> tuple[Recommendation, ...]:
        """The few best steps to show the client."""
        return self.for_client[: rules.STEPS_SHOWN]


def make_plan(table: TaskTable, task_list: TaskList, today: date) -> Plan:
    """Work out what a client, and their advisor, should do next."""
    check_list(table, task_list, today, Channel.ADVISED)
    rows = task_list.rows
    results: dict[str, TaskResult] = {}
    for task in table.in_needs_order:
        waiting_for = tuple(
            need
            for need in task.needs
            if results[table.givers[need].id].status not in (Status.DONE, Status.SKIP)
        )
        results[task.id] = _sort(task, rows[task.id], waiting_for)

    ordered = tuple(results[task.id] for task in table.tasks)
    deadlines = due_dates(table, rows, results)
    raised = raised_to_top(table, rows, results)

    def importance(task: Task) -> Importance:
        return Importance.TOP if task.id in raised else task.importance

    ready = sorted(
        (result.task for result in ordered if result.status is Status.READY),
        key=lambda task: rank(importance(task), deadlines.get(task.id), today),
    )

    def recommend(task: Task) -> Recommendation:
        return Recommendation(
            task_id=task.id,
            area=task.area,
            version=table.version,
            message=_message(task, rows[task.id]),
            why=task.why,
            importance=importance(task),
            due=deadlines.get(task.id),
        )

    return Plan(
        results=ordered,
        for_client=tuple(recommend(task) for task in ready if not rows[task.id].advisor),
        for_advisor=tuple(recommend(task) for task in ready if rows[task.id].advisor),
    )


def check_list(table: TaskTable, task_list: TaskList, today: date, channel: Channel) -> None:
    """Refuse a list that could lead to wrong advice."""
    ids = {task.id for task in table.tasks}
    problems: list[str] = []
    if task_list.channel is not channel:
        problems.append(f"it is a list for {task_list.channel} clients, not {channel}")
    if task_list.version != table.version:
        problems.append(f"it uses version {task_list.version}, but the engine has {table.version}")
    if missing := sorted(ids - task_list.rows.keys()):
        problems.append(f"it is missing {', '.join(missing)}")
    if unknown := sorted(task_list.rows.keys() - ids):
        problems.append(f"the engine doesn't know {', '.join(unknown)}")
    if not 0 <= (today - task_list.as_of).days <= rules.LIST_MAX_AGE_DAYS:
        problems.append(f"it is dated {task_list.as_of}, and today is {today}")
    if problems:
        raise TaskListError("; ".join(problems))


def _sort(task: Task, row: TaskRow, waiting_for: tuple[str, ...]) -> TaskResult:
    # A calculation is only as good as its inputs, so it waits for current ones.
    can_finish = not (task.calculates and waiting_for)
    if row.applies is False:
        status = Status.SKIP
    elif row.completed and can_finish:  # settled work counts, even if we aren't sure it applied
        status = Status.DONE
    else:
        status = Status.WAITING if waiting_for else Status.READY
    still_waiting = waiting_for if status is Status.WAITING else ()
    return TaskResult(task, status, row.applies, still_waiting)


def due_dates(
    table: TaskTable, rows: dict[str, TaskRow], results: dict[str, TaskResult]
) -> dict[str, date]:
    """Find each open task's deadline, passing it back to the tasks it waits for."""
    deadlines: dict[str, date] = {}
    for task in reversed(table.in_needs_order):
        result = results[task.id]
        if result.status not in (Status.READY, Status.WAITING):
            continue
        found = [day for day in (rows[task.id].due, deadlines.get(task.id)) if day is not None]
        if not found:
            continue
        deadlines[task.id] = min(found)
        for need in result.waiting_for:
            giver_id = table.givers[need].id
            deadlines[giver_id] = min(deadlines.get(giver_id, date.max), deadlines[task.id])
    return deadlines


def raised_to_top(
    table: TaskTable, rows: dict[str, TaskRow], results: dict[str, TaskResult]
) -> set[str]:
    """Find tasks that must be confirmed again soon, and the tasks they wait for.

    Also finds steps that a top task is waiting for. Questions are left out, because
    their own importance already puts them in order.
    """
    raised: set[str] = set()
    unlocks_top: set[str] = set()
    for task in reversed(table.in_needs_order):
        result = results[task.id]
        if result.status not in (Status.READY, Status.WAITING):
            continue
        if rows[task.id].reconfirm or task.id in raised:
            raised.add(task.id)
            raised.update(table.givers[need].id for need in result.waiting_for)
        if (task.importance is Importance.TOP and result.applies) or task.id in unlocks_top:
            givers = [table.givers[need] for need in result.waiting_for]
            unlocks_top.update(giver.id for giver in givers if not table.areas[giver.area].intake)
    return raised | unlocks_top


def rank(importance: Importance, due: date | None, today: date) -> tuple[bool, Importance, date]:
    """Sort key: close deadlines first, then importance, then the due date."""
    is_urgent = due is not None and (due - today).days <= rules.DEADLINE_WINDOW_DAYS
    return (not is_urgent, importance, due or date.max)


def _message(task: Task, row: TaskRow) -> str:
    if row.advisor:
        return f"Review: {task.name}"
    is_known = row.applies is not None and row.completed is not None
    return task.action if is_known else task.ask
