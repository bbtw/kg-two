"""The task list the engine receives: 1 or 0 for each task, and null for unknown."""

import json
from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from typing import Any

from journey_engine import rules
from journey_engine.tasks import TaskTable

FIELDS = {"task", "applies", "completed", "advisor", "reconfirm", "due"}


class Channel(StrEnum):
    ADVISED = "advised"
    SELF_DIRECTED = "self_directed"


@dataclass(frozen=True)
class TaskRow:
    applies: bool | None  # None when unknown
    completed: bool | None  # None when unknown, or when it doesn't apply
    advisor: bool  # True when an advisor has to do this, not the client
    reconfirm: bool  # True when something changed and the client should be asked again soon
    due: date | None


@dataclass(frozen=True)
class TaskList:
    client: str  # an internal ID
    version: str  # of the task table it was made with
    as_of: date
    rows: dict[str, TaskRow]  # by task id
    channel: Channel = Channel.ADVISED


class TaskListError(ValueError):
    """The task list can't be trusted: malformed, out of date, or made with other tasks."""


def parse_task_list(text: str) -> TaskList:
    """Read a task list from JSON."""
    try:
        raw: dict[str, Any] = json.loads(text)
        as_of = date.fromisoformat(raw["as_of"])
        rows: dict[str, TaskRow] = {}
        for item in raw["tasks"]:
            if item["task"] in rows:
                raise TaskListError(f"{item['task']} is listed twice")
            rows[item["task"]] = _parse_row(item)
        if not isinstance(raw["client"], str) or not raw["client"]:
            raise TaskListError("client must be an ID")
        channel = Channel(raw["channel"])
        return TaskList(raw["client"], raw["version"], as_of, rows, channel)
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise TaskListError(f"not a task list: {error!r}") from error
    except ValueError as error:
        raise TaskListError(str(error)) from error


def check_list(table: TaskTable, task_list: TaskList, today: date) -> None:
    """Refuse a list that could lead to wrong advice."""
    ids = {task.id for task in table.tasks}
    problems: list[str] = []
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


def _parse_row(item: dict[str, Any]) -> TaskRow:
    task_id = item["task"]
    if item.keys() != FIELDS:
        different = ", ".join(sorted(item.keys() ^ FIELDS))
        raise TaskListError(f"{task_id} has missing or unexpected fields: {different}")
    advisor, reconfirm = (_parse_flag(task_id, name, item[name]) for name in ("advisor", "reconfirm"))
    if advisor is None or reconfirm is None:
        raise TaskListError(f"{task_id}: advisor and reconfirm must be 0 or 1")
    return TaskRow(
        applies=_parse_flag(task_id, "applies", item["applies"]),
        completed=_parse_flag(task_id, "completed", item["completed"]),
        advisor=advisor,
        reconfirm=reconfirm,
        due=None if item["due"] is None else date.fromisoformat(item["due"]),
    )


def _parse_flag(task_id: str, name: str, value: Any) -> bool | None:
    if value is None:
        return None
    if type(value) is not int or value not in (0, 1):
        raise TaskListError(f"{task_id}: {name} must be 0, 1, or null, got {value!r}")
    return bool(value)
