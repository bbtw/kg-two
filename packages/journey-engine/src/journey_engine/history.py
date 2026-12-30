"""An append-only record of every task list and the steps it led to."""

import json
import os
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import Any

from journey_engine.ladder import Place, Step
from journey_engine.task_list import TaskList


def save(path: Path, task_list: TaskList, place: Place, saved_at: datetime) -> None:
    """Add one line of JSON to the history file.

    The file is private to this user, and existing lines are never changed.
    """
    level = place.level and {
        "number": place.number,
        "name": place.level.name,
        "why": place.level.why,
    }
    record = {
        "saved_at": saved_at.isoformat(),
        "client": task_list.client,
        "version": task_list.version,
        "as_of": task_list.as_of.isoformat(),
        "level": level,
        "shown_to_client": _steps(place.for_client),
        "sent_to_advisor": _steps(place.for_advisor),
        "tasks": _tasks(task_list),
    }
    line = (json.dumps(record) + "\n").encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    # One write in append mode, so that two runs at once can't mix their lines.
    file = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        if os.write(file, line) != len(line):
            raise OSError(f"Could not save the whole record to {path}")
    finally:
        os.close(file)


def _steps(steps: Iterable[Step]) -> list[dict[str, Any]]:
    return [
        {
            "task": step.task,
            "state": "open" if step.is_open else "unknown",
            "message": step.message,
            "why": step.why,
            "due": step.due.isoformat() if step.due else None,
        }
        for step in steps
    ]


def _tasks(task_list: TaskList) -> dict[str, dict[str, Any]]:
    def as_number(answer: bool | None) -> int | None:
        return None if answer is None else int(answer)

    return {
        task_id: {
            "applies": as_number(row.applies),
            "completed": as_number(row.completed),
            "advisor": int(row.advisor),
            "reconfirm": int(row.reconfirm),
            "due": row.due.isoformat() if row.due else None,
        }
        for task_id, row in task_list.rows.items()
    }
