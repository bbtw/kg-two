"""Ranking for the messaging engine, on a tiny table."""

import json
from dataclasses import replace
from datetime import date, timedelta
from typing import Any

import pytest
from journey_engine.engine import make_plan
from journey_engine.messaging import RankedTask, State, rank_tasks, to_json
from journey_engine.task_list import Channel, TaskList, TaskListError, TaskRow
from journey_engine.tasks import Area, Importance, Task, TaskTable

TODAY = date(2026, 11, 15)
OPEN = TaskRow(applies=True, completed=False, advisor=False, reconfirm=False, due=None)
DONE = replace(OPEN, completed=True)
SKIP = replace(OPEN, applies=False, completed=None)
UNSURE = replace(OPEN, completed=None)
MAYBE = replace(OPEN, applies=None, completed=None)


def task(task_id: str, importance: Importance = Importance.HIGH, area: str = "plan", **fields: Any) -> Task:
    return Task(task_id, task_id, area, importance, "do it", "is it done?", "why", **{"phase": 1, **fields})


TABLE = TaskTable(
    "v1",
    {"facts": Area("Facts", None, None, intake=True), "plan": Area("Plan", None, None)},
    (
        task("questions", area="facts", gives="facts"),
        task("debt", needs=("facts",), gives="no_debt"),
        task("sum", needs=("facts", "no_debt"), gives="total", calculates="total"),
        task("save", needs=("total",)),
        task("small", Importance.LOW, needs=("facts",)),
        task("big", Importance.TOP),
    ),
)


def task_list(**rows: TaskRow) -> TaskList:
    everything = {item.id: OPEN for item in TABLE.tasks} | rows
    return TaskList("c1", "v1", TODAY, everything, Channel.SELF_DIRECTED)


def ranked(**rows: TaskRow) -> dict[str, RankedTask]:
    return {item.task: item for item in rank_tasks(TABLE, task_list(**rows), TODAY)}


def test_questions_and_calculations_are_never_sent_or_waited_for() -> None:
    assert list(ranked()) == ["big", "debt", "small"]
    assert list(ranked(questions=MAYBE)) == ["big", "debt", "small"]


@pytest.mark.parametrize("row", [DONE, SKIP])
def test_finished_tasks_and_tasks_for_others_are_left_out(row: TaskRow) -> None:
    assert "big" not in ranked(big=row)


def test_an_open_step_holds_back_what_builds_on_it() -> None:
    assert "save" not in ranked()  # through the calculation
    assert ranked(debt=DONE, sum=DONE)["save"].state is State.OPEN
    assert ranked(debt=SKIP, sum=DONE)["save"].state is State.OPEN


def test_later_phases_are_left_out_until_the_table_allows_them() -> None:
    later = replace(TABLE, tasks=(*TABLE.tasks, task("advisor_topic", Importance.TOP, phase=2)))
    rows = replace(task_list(), rows={**task_list().rows, "advisor_topic": replace(OPEN, due=TODAY)})
    first_phase = [item.task for item in rank_tasks(later, rows, TODAY)]
    assert first_phase == ["big", "debt", "small"]
    opened = replace(later, self_directed_phase=2)
    assert [item.task for item in rank_tasks(opened, rows, TODAY)] == ["advisor_topic", *first_phase]


@pytest.mark.parametrize("debt", [UNSURE, MAYBE])
def test_an_unknown_step_holds_nothing_back_but_allows_no_firm_claim(debt: TaskRow) -> None:
    assert ranked(debt=debt, sum=DONE)["save"].state is State.UNKNOWN


def test_a_missing_calculation_allows_no_firm_claim() -> None:
    assert ranked(debt=DONE)["save"].state is State.UNKNOWN


@pytest.mark.parametrize("row", [UNSURE, MAYBE, replace(OPEN, applies=None)])
def test_only_a_known_no_is_open(row: TaskRow) -> None:
    assert ranked(small=row)["small"].state is State.UNKNOWN


def test_known_needs_come_first_and_tasks_that_may_not_be_for_them_last() -> None:
    assert list(ranked(big=MAYBE, debt=UNSURE, sum=DONE, save=DONE)) == ["small", "debt", "big"]


def test_a_close_deadline_comes_first() -> None:
    soon = replace(UNSURE, due=TODAY + timedelta(days=60))
    later = replace(UNSURE, due=TODAY + timedelta(days=61))
    assert next(iter(ranked(small=soon))) == "small"
    assert ranked(small=soon)["small"].due == soon.due
    assert list(ranked(small=later))[-1] == "small"


def test_a_deadline_moves_up_the_step_it_waits_for() -> None:
    result = ranked(save=replace(OPEN, due=TODAY))
    assert next(iter(result)) == "debt"
    assert result["debt"].due == TODAY


def test_a_family_change_puts_a_task_first_without_saying_why() -> None:
    again = task_list(small=replace(UNSURE, reconfirm=True))
    result = rank_tasks(TABLE, again, TODAY)
    assert (result[0].task, result[0].state) == ("small", State.UNKNOWN)
    assert "reconfirm" not in to_json(again, result)


def test_json_for_the_messaging_engine() -> None:
    made = task_list(big=replace(OPEN, due=TODAY), debt=UNSURE, sum=SKIP, save=SKIP, small=DONE)
    assert json.loads(to_json(made, rank_tasks(TABLE, made, TODAY))) == {
        "client": "c1",
        "version": "v1",
        "tasks": [
            {"rank": 1, "task": "big", "state": "open", "due": "2026-11-15"},
            {"rank": 2, "task": "debt", "state": "unknown", "due": None},
        ],
    }


def test_nothing_left_gives_an_empty_list() -> None:
    assert ranked(**{item.id: DONE for item in TABLE.tasks}) == {}


def test_each_channel_refuses_the_others_list() -> None:
    with pytest.raises(TaskListError, match="for self_directed clients, not advised"):
        make_plan(TABLE, task_list(), TODAY)
    with pytest.raises(TaskListError, match="for advised clients, not self_directed"):
        rank_tasks(TABLE, replace(task_list(), channel=Channel.ADVISED), TODAY)
