"""The engine on a tiny table, with nothing but 0s, 1s, and dates."""

from dataclasses import replace
from datetime import date, timedelta
from typing import Any

import pytest
from journey_engine.engine import Plan, Status, make_plan
from journey_engine.task_list import TaskList, TaskListError, TaskRow
from journey_engine.tasks import Area, Importance, Task, TaskTable

TODAY = date(2026, 11, 15)


def task(task_id: str, importance: Importance = Importance.HIGH, **fields: Any) -> Task:
    return Task(task_id, f"Name of {task_id}", "area", importance, "do it", "is it done?", "why", **{"phase": 1, **fields})


TABLE = TaskTable(
    "v1",
    {},
    (
        task("ask", gives="answer"),
        task("sum", gives="total", needs=("answer",), calculates="total"),
        task("act", needs=("total",)),
        task("small", Importance.LOW),
        task("big", Importance.TOP),
    ),
)


def plan(today: date = TODAY, **rows: TaskRow) -> Plan:
    """Plan with every task open, except those given."""
    everything = {item.id: OPEN for item in TABLE.tasks} | rows
    return make_plan(TABLE, TaskList("c1", "v1", today, everything), today)


OPEN = TaskRow(applies=True, completed=False, advisor=False, reconfirm=False, due=None)
DONE = replace(OPEN, completed=True)
SKIP = TaskRow(applies=False, completed=None, advisor=False, reconfirm=False, due=None)


def statuses(result: Plan) -> dict[str, str]:
    return {item.task.id: item.status for item in result.results}


def ids(result: Plan) -> list[str]:
    return [step.task_id for step in result.for_client]


def test_waiting_is_worked_out_from_needs() -> None:
    result = plan()
    assert statuses(result) == {
        "ask": Status.READY,
        "sum": Status.WAITING,
        "act": Status.WAITING,
        "small": Status.READY,
        "big": Status.READY,
    }
    assert result.results[1].waiting_for == ("answer",)


def test_a_need_is_met_when_its_task_is_done_or_not_for_this_client() -> None:
    assert statuses(plan(ask=DONE))["sum"] is Status.READY
    assert statuses(plan(ask=SKIP))["sum"] is Status.READY


def test_calculation_does_not_count_until_its_inputs_are_current() -> None:
    assert statuses(plan(sum=DONE))["sum"] is Status.WAITING
    assert statuses(plan(ask=DONE, sum=DONE))["sum"] is Status.DONE


def test_importance_then_table_order() -> None:
    assert ids(plan(ask=DONE, sum=DONE)) == ["big", "act", "small"]


def test_only_a_close_deadline_beats_importance() -> None:
    def first(days: int) -> str:
        return ids(plan(small=replace(OPEN, due=TODAY + timedelta(days=days))))[0]

    assert first(60) == "small"
    assert first(61) == "big"
    assert first(-5) == "small"


def test_deadline_moves_up_the_task_it_is_waiting_for() -> None:
    due = TODAY + timedelta(days=10)
    step = plan(act=replace(OPEN, due=due)).for_client[0]
    assert (step.task_id, step.due) == ("ask", due)


def test_task_to_confirm_again_moves_to_the_top() -> None:
    again = replace(OPEN, completed=None, reconfirm=True)
    result = plan(ask=DONE, sum=DONE, small=again)
    assert ids(result) == ["small", "big", "act"]  # both are top now, and small is listed first
    assert result.for_client[0].importance is Importance.TOP
    assert ids(plan(small=again, act=replace(OPEN, due=TODAY)))[0] == "ask"  # deadlines still win


def test_task_to_confirm_again_moves_up_what_it_is_waiting_for() -> None:
    result = plan(act=replace(OPEN, completed=None, reconfirm=True))
    assert result.results[2].status is Status.WAITING
    assert [(step.task_id, step.importance) for step in result.for_client[:2]] == [
        ("ask", Importance.TOP),  # normally high, below "big"
        ("big", Importance.TOP),
    ]


@pytest.mark.parametrize(
    ("match", "expected"),
    [
        (TaskRow(True, False, False, False, None), ["join", "ask", "debt"]),
        (TaskRow(None, None, False, False, None), ["ask", "debt", "join"]),  # there may be no match
        (TaskRow(False, None, False, False, None), ["ask", "debt", "join"]),
    ],
)
def test_a_step_counts_as_top_while_a_top_task_waits_for_it(
    match: TaskRow, expected: list[str]
) -> None:
    table = TaskTable(
        "v1",
        {"facts": Area("Facts", None, None, intake=True), "area": Area("Plan", None, None)},
        (
            replace(task("ask", gives="answer"), area="facts"),  # questions keep their own importance
            task("debt"),
            task("join", gives="joined"),
            task("match", Importance.TOP, needs=("answer", "joined")),
        ),
    )
    rows = {item.id: OPEN for item in table.tasks} | {"match": match}
    assert ids(make_plan(table, TaskList("c1", "v1", TODAY, rows), TODAY)) == expected


def test_unknown_leads_to_a_question_and_0_to_an_action() -> None:
    def message(row: TaskRow) -> str:
        return next(step.message for step in plan(big=row).for_client if step.task_id == "big")

    assert message(OPEN) == "do it"
    assert message(replace(OPEN, completed=None)) == "is it done?"
    assert message(replace(OPEN, applies=None)) == "is it done?"


def test_settled_task_stays_done_when_we_never_learned_if_it_applied() -> None:
    assert statuses(plan(big=replace(DONE, applies=None)))["big"] is Status.DONE


def test_advisor_tasks_never_reach_the_client() -> None:
    result = plan(big=replace(OPEN, advisor=True))
    assert "big" not in ids(result)
    assert [step.message for step in result.for_advisor] == ["Review: Name of big"]


def test_client_sees_three_steps() -> None:
    result = plan(ask=DONE, sum=SKIP)
    assert len(result.next_steps) == 3
    many = replace(TABLE, tasks=(*TABLE.tasks, task("more")))
    rows = {item.id: OPEN for item in many.tasks}
    assert len(make_plan(many, TaskList("c1", "v1", TODAY, rows), TODAY).next_steps) == 3


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"version": "v2"}, "uses version v2, but the engine has v1"),
        ({"rows": {"ask": OPEN}}, "missing act, big, small, sum"),
        ({"rows": {**{item.id: OPEN for item in TABLE.tasks}, "new": OPEN}}, "doesn't know new"),
        ({"as_of": TODAY - timedelta(days=2)}, "dated 2026-11-13"),
        ({"as_of": TODAY + timedelta(days=1)}, "dated 2026-11-16"),
    ],
)
def test_untrustworthy_lists_are_refused(change: dict[str, Any], message: str) -> None:
    good = TaskList("c1", "v1", TODAY - timedelta(days=1), {item.id: OPEN for item in TABLE.tasks})
    make_plan(TABLE, good, TODAY)
    with pytest.raises(TaskListError, match=message):
        make_plan(TABLE, replace(good, **change), TODAY)
