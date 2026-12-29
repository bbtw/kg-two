"""Next tasks from a journey, on a tiny table."""

import json
from dataclasses import replace
from datetime import date, timedelta
from typing import Any

import pytest
from journey_engine.journeys import NextTasks, pick, to_json
from journey_engine.task_list import Channel, TaskList, TaskListError, TaskRow
from journey_engine.tasks import Area, Importance, Journey, Task, TaskTable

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
        task("question", area="facts"),
        task("sum", calculates="sum"),
        task("low", Importance.LOW),
        task("top", Importance.TOP),
        task("invest", Importance.MEDIUM),
        task("mix", Importance.MEDIUM),
        task("rebalance", Importance.MEDIUM),
        task("later", phase=2),
        task("later_step", phase=2),
        task("match"),
        task("debt", Importance.LOW),
        task("goal"),
    ),
    journeys=(
        Journey("debt", "Pay off debt", "It costs the most", ("match", "debt")),
        Journey("save", "Save", "You need a goal first", ("match", "goal", "later_step")),
    ),
    wait_for={"goal": ("debt",), "invest": ("debt", "mix")},
)


def picked(
    journey: str = "debt", channel: Channel = Channel.ADVISED, certain: bool = True, **rows: TaskRow
) -> NextTasks:
    everything = {item.id: SKIP for item in TABLE.tasks} | rows
    return pick(TABLE, TaskList("c1", "v1", TODAY, everything, channel, journey, certain), TODAY)


def names(result: NextTasks) -> tuple[list[str], list[str]]:
    return [item.task for item in result.next], [item.task for item in result.others]


def test_every_step_left_comes_in_the_journeys_order() -> None:
    assert names(picked(match=OPEN, debt=OPEN))[0] == ["match", "debt"]
    assert names(picked(match=DONE, debt=OPEN))[0] == ["debt"]
    assert names(picked(match=SKIP, debt=OPEN))[0] == ["debt"]


@pytest.mark.parametrize("unknown", [UNSURE, MAYBE])
def test_a_step_we_are_unsure_of_keeps_its_place(unknown: TaskRow) -> None:
    result = picked(match=unknown, debt=OPEN)
    assert [(item.task, item.is_open) for item in result.next] == [("match", False), ("debt", True)]


def test_a_shared_step_done_once_is_done_in_every_journey() -> None:
    assert names(picked("debt", match=DONE, goal=OPEN, debt=OPEN))[0] == ["debt"]
    assert names(picked("save", match=DONE, goal=OPEN))[0] == ["goal"]


def test_other_journeys_steps_are_left_out() -> None:
    assert names(picked("debt", debt=OPEN, goal=OPEN)) == (["debt"], [])


def test_other_tasks_come_by_importance_and_known_ones_first() -> None:
    rows = {"low": OPEN, "top": MAYBE, "mix": UNSURE, "rebalance": OPEN}
    assert names(picked("save", **rows))[1] == ["top", "rebalance", "mix", "low"]


def test_questions_and_calculations_are_never_listed() -> None:
    assert names(picked(question=OPEN, sum=OPEN)) == ([], [])


@pytest.mark.parametrize("days", [-5, 0, 60])
def test_a_close_deadline_goes_first_whatever_journey_it_is_in(days: int) -> None:
    due = replace(OPEN, due=TODAY + timedelta(days=days))
    result = picked("debt", match=OPEN, debt=OPEN, goal=due, low=due)
    assert names(result) == (["low", "goal", "match", "debt"], [])
    assert [item.in_journey for item in result.next] == [False, False, True, True]


def test_a_step_with_a_close_deadline_is_listed_once() -> None:
    due = replace(OPEN, due=TODAY + timedelta(days=5))
    assert names(picked("debt", match=OPEN, debt=due))[0] == ["debt", "match"]


def test_a_far_deadline_changes_nothing() -> None:
    due = replace(OPEN, due=TODAY + timedelta(days=61))
    assert names(picked("debt", match=OPEN, debt=due))[0] == ["match", "debt"]


@pytest.mark.parametrize("unsettled", [OPEN, UNSURE, MAYBE])
def test_a_single_card_waits_until_everything_before_it_is_settled(unsettled: TaskRow) -> None:
    assert "invest" not in names(picked(debt=unsettled, invest=OPEN))[1]
    assert "invest" not in names(picked(debt=DONE, mix=unsettled, invest=OPEN))[1]
    assert "invest" in names(picked(debt=DONE, mix=SKIP, invest=OPEN))[1]


def test_a_step_that_should_wait_keeps_its_place_but_is_not_called_open() -> None:
    rows = {"match": OPEN, "goal": OPEN, "later_step": OPEN}
    for debt, is_open in ((UNSURE, False), (DONE, True)):
        result = picked("save", debt=debt, **rows)
        assert [item.task for item in result.next] == ["match", "goal", "later_step"]
        assert [item.is_open for item in result.next] == [True, is_open, True]


def test_a_family_change_puts_a_task_first_among_the_others() -> None:
    assert names(picked(top=OPEN, low=replace(OPEN, reconfirm=True)))[1] == ["low", "top"]


def test_only_advised_clients_get_later_tasks_but_a_step_is_always_kept() -> None:
    rows = {"later": OPEN, "later_step": OPEN}
    assert names(picked("save", Channel.ADVISED, **rows)) == (["later_step"], ["later"])
    assert names(picked("save", Channel.SELF_DIRECTED, **rows)) == (["later_step"], [])


def test_both_channels_get_the_same_steps() -> None:
    rows = {"match": UNSURE, "debt": OPEN, "low": OPEN}
    assert picked(channel=Channel.ADVISED, **rows) == picked(channel=Channel.SELF_DIRECTED, **rows)


def test_a_task_for_the_advisor_says_so_and_is_never_called_open() -> None:
    [step] = picked(debt=replace(OPEN, advisor=True)).next
    assert (step.advisor, step.is_open) == (True, False)


def test_an_unknown_journey_is_refused() -> None:
    with pytest.raises(TaskListError, match="doesn't know the journey travel"):
        picked("travel")


def test_json_says_which_journey_and_why() -> None:
    task_list = TaskList("c1", "v1", TODAY, {}, Channel.ADVISED)
    shown = json.loads(to_json(task_list, picked(match=OPEN, debt=UNSURE, low=OPEN)))
    step = {"state": "open", "due": None, "in_journey": True, "advisor": False}
    assert shown == {
        "client": "c1",
        "version": "v1",
        "journey": {"id": "debt", "name": "Pay off debt", "why": "It costs the most"},
        "journey_certain": True,
        "next_tasks": [{"task": "match", **step}, {"task": "debt", **step, "state": "unknown"}],
        "other_tasks": [{"task": "low", **step, "in_journey": False}],
    }
