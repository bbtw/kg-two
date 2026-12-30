"""Where a client is on the ladder of 20 levels, and what to do next.

They are on the lowest level with something we know is open. Three rules bend the line:
dates jump it, free steps don't wait for steps that need money, and missing facts hold
nobody back.
"""

import json
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from journey_engine import rules
from journey_engine.task_list import Channel, TaskList, TaskRow, check_list
from journey_engine.tasks import Level, Task, TaskTable, Topic, TopicError


@dataclass(frozen=True)
class Step:
    task: str
    level: int  # 1 is the first
    is_open: bool  # False when we can't be sure it is for them and not done
    advisor: bool  # True when an advisor has to do this. Never show it to the client
    due: date | None
    in_topic: bool  # False for a step outside the topic they picked, such as a deadline
    done_button: bool  # True when its card can have an "I've done this" button
    message: str  # what an advised client sees. The messaging engine has its own words
    why: str


@dataclass(frozen=True)
class Place:
    number: int | None  # None when nothing we know of is open
    level: Level | None
    next: tuple[Step, ...]  # what jumps the line, then what is left in their level, in order
    meanwhile: tuple[Step, ...]  # one step from each other level that doesn't have to wait. If the
    # advisor has one on that level too, it's here as well
    questions: tuple[Step, ...]  # facts to ask for. Nothing waits for them
    topic: str | None = None  # what they picked to explore
    one_card: bool = False  # True when small steps are left out, so a big task is one card

    @property
    def for_client(self) -> tuple[Step, ...]:
        """Everything the client can be shown."""
        return tuple(step for step in self._all if not step.advisor)

    @property
    def for_advisor(self) -> tuple[Step, ...]:
        """What an advisor has to do. Never show it to the client."""
        return tuple(step for step in self._all if step.advisor)

    @property
    def _all(self) -> tuple[Step, ...]:
        return (*self.next, *self.meanwhile, *self.questions)


def pick(
    table: TaskTable,
    task_list: TaskList,
    today: date,
    topic_id: str | None = None,
    one_card: bool = False,
) -> Place:
    """Find a client's level, and list what they should do next.

    With one_card, a big task is shown in place of the small steps toward it. Their level and
    the questions stay the same.

    If they picked a topic, their level stays the same, but only the topic's tasks are listed,
    plus two kinds of others: open steps to finish first, and anything with a close deadline.
    """
    check_list(table, task_list, today)
    topic = _find_topic(table, topic_id)
    rows = task_list.rows
    is_advised = task_list.channel is Channel.ADVISED
    levels = tasks_by_level(table, rows)
    level_of = {task: n for n, on_level in enumerate(levels, start=1) for task in on_level}
    tasks = {task.id: task for task in table.tasks}
    unsettled = [
        tasks[task_id]
        for task_id in level_of
        if not _is_settled(rows[task_id])
        and (is_advised or tasks[task_id].phase <= table.self_directed_phase)
    ]
    # A number we have every fact for but couldn't work out is the advisor's. What builds on it waits.
    by_hand = {
        task.id
        for task in unsettled
        if is_advised
        and task.calculates
        and all(_is_settled(rows[table.givers[need].id]) for need in task.needs)
    }
    left = [
        task.id
        for task in unsettled
        if task.id in by_hand
        or not (table.areas[task.area].intake or task.calculates)
        and not any(table.givers[need].id in by_hand for need in task.needs)
        and (task.toward is None or _is_theirs(rows[task.toward]))
    ]
    covered = [task for task in left if topic is None or topic.covers(tasks[task])]
    hidden = {task for task in left if one_card and tasks[task].toward}

    def is_ready(task_id: str) -> bool:
        return all(_is_settled(rows[first]) for first in table.wait_for.get(task_id, ()))

    def can_show_early(task_id: str) -> bool:
        if topic is None:
            return is_ready(task_id)
        # They asked about it, so only a step we know is open keeps it back.
        return not any(_is_open(rows[first]) for first in table.wait_for.get(task_id, ()))

    def describe(task_id: str) -> Step:
        task, row = tasks[task_id], rows[task_id]
        is_open = _is_open(row) and is_ready(task_id)
        return Step(
            task=task_id,
            level=level_of[task_id],
            is_open=is_open,
            advisor=row.advisor,
            due=row.due,
            in_topic=topic is None or topic.covers(task),
            done_button=task.done_button and not row.advisor,
            message=_message(task, row, is_open),
            why=task.why,
        )

    def lowest_open(task_ids: Iterable[str]) -> int | None:
        return min((level_of[task] for task in task_ids if _is_open(rows[task])), default=None)

    number = lowest_open(left)
    current = lowest_open(covered)  # their level, or the lowest one with an open step in the topic
    urgent = sorted(
        (task for task in left if _is_urgent(rows[task], today)),
        key=lambda task: rows[task].due or date.max,
    )
    timely = [
        task
        for task in covered
        if table.levels[level_of[task] - 1].jumps_line and _is_open(rows[task]) and is_ready(task)
    ]
    mine = [task for task in covered if level_of[task] == current and task not in hidden]
    first: list[str] = []
    if topic:
        to_do = mine or covered
        named = _steps_before(table, topic, to_do)
        last = max((level_of[task] for task in to_do if tasks[task].needs_money), default=0)
        first = [
            task
            for task in left
            if _is_open(rows[task])
            and task not in covered
            and task not in hidden
            and (task in named or (tasks[task].needs_money and level_of[task] < last))
        ]
    listed = list(dict.fromkeys([*urgent, *timely, *first, *mine]))

    meanwhile: list[str] = []
    for level_number, on_level in enumerate(levels, start=1):
        if level_number == current:
            continue
        found: set[bool] = set()  # one for the client, and one for the advisor
        for task_id in on_level:
            if task_id not in covered or task_id in hidden:
                continue
            if task_id in listed or rows[task_id].advisor in found:
                continue
            if current is not None and level_number > current and tasks[task_id].needs_money:
                break
            if can_show_early(task_id):
                meanwhile.append(task_id)
                found.add(rows[task_id].advisor)
    meanwhile.sort(key=lambda task: not rows[task].reconfirm)

    questions = [
        task.id
        for task in unsettled
        if table.areas[task.area].intake and (is_advised or task.self_directed_ask)
    ]
    if topic:
        unsure = [tasks[task] for task in covered if not _is_open(rows[task])]
        needs = {need for task in unsure for need in task.needs} | set(topic.needs if unsure else ())
        useful = _questions_for(table, needs)
        questions = [task for task in questions if task in useful]

    return Place(
        number=number,
        level=table.levels[number - 1] if number else None,
        next=tuple(describe(task) for task in listed),
        meanwhile=tuple(describe(task) for task in meanwhile),
        questions=tuple(describe(task) for task in questions),
        topic=topic_id,
        one_card=one_card,
    )


def tasks_by_level(table: TaskTable, rows: dict[str, TaskRow]) -> list[list[str]]:
    """List the tasks on each level for one client, in order."""
    levels = [list(level.tasks) for level in table.levels]
    ids = [level.id for level in table.levels]
    for task, move in table.moves.items():
        if rows[move.unless].applies is not True:
            for on_level in levels:
                if task in on_level:
                    on_level.remove(task)
            levels[ids.index(move.level)].insert(0, task)
    return levels


def to_json(table: TaskTable, task_list: TaskList, place: Place) -> str:
    """Write a client's place on the ladder for whatever turns tasks into cards or messages."""
    level = place.level and {
        "number": place.number,
        "of": len(table.levels),
        "name": place.level.name,
        "why": place.level.why,
    }

    def as_dict(step: Step) -> dict[str, str | int | bool | None]:
        return {
            "task": step.task,
            "level": step.level,
            "state": "open" if step.is_open else "unknown",
            "due": step.due.isoformat() if step.due else None,
            "advisor": step.advisor,
            "done_button": step.done_button,
            **({"in_topic": step.in_topic} if place.topic else {}),
        }

    return json.dumps(
        {
            "client": task_list.client,
            "version": task_list.version,
            **({"topic": place.topic} if place.topic else {}),
            **({"one_card": True} if place.one_card else {}),
            "level": level,
            "next_tasks": [as_dict(step) for step in place.next],
            "meanwhile": [as_dict(step) for step in place.meanwhile],
            "questions": [{"task": step.task, "advisor": step.advisor} for step in place.questions],
        }
    )


def _find_topic(table: TaskTable, topic_id: str | None) -> Topic | None:
    if topic_id is None:
        return None
    if topic_id not in table.topics:
        raise TopicError(f"no topic called {topic_id}; pick from {', '.join(table.topics)}")
    return table.topics[topic_id]


def _steps_before(table: TaskTable, topic: Topic, task_ids: Iterable[str]) -> set[str]:
    """Find what the table says to finish before a topic, or before these tasks in it."""
    found = {first for task in task_ids for first in table.wait_for.get(task, ())}
    return found | {table.givers[need].id for need in topic.needs} if task_ids else set()


def _questions_for(table: TaskTable, needs: Iterable[str]) -> set[str]:
    """Find the questions that give these results, directly or through a calculation."""
    found: set[str] = set()
    for need in needs:
        giver = table.givers[need]
        if table.areas[giver.area].intake:
            found.add(giver.id)
        elif giver.calculates:
            found |= _questions_for(table, giver.needs)
    return found


def _message(task: Task, row: TaskRow, is_open: bool) -> str:
    if row.advisor:
        return f"Review: {task.name}"
    if is_open:
        return task.action
    if task.ask != task.action:
        return task.ask
    # It has no question of its own, so don't tell them to do something they may not need.
    return f"See if you need to {task.action[0].lower()}{task.action[1:]}"


def _is_open(row: TaskRow) -> bool:
    # For a couple, "not completed" only means an advisor hasn't confirmed it yet.
    return row.applies is True and row.completed is False and not row.advisor


def _is_theirs(row: TaskRow) -> bool:
    # Small steps only make sense while the task they lead to is the client's, and isn't done.
    return row.applies is True and row.completed is not True and not row.advisor


def _is_settled(row: TaskRow) -> bool:
    return row.applies is False or row.completed is True


def _is_urgent(row: TaskRow, today: date) -> bool:
    return row.due is not None and (row.due - today).days <= rules.DEADLINE_WINDOW_DAYS
