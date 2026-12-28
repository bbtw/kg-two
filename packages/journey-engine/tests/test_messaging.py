"""Ranking for the messaging engine, on a tiny table."""

import json
from dataclasses import replace
from datetime import date, timedelta
from typing import Any

import pytest
from journey_engine.engine import make_plan
from journey_engine.messaging import RankedTask, State, TopicError, rank_tasks, to_json
from journey_engine.task_list import Channel, TaskList, TaskListError, TaskRow
from journey_engine.tasks import Area, Importance, Task, TaskTable, Topic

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


def with_questions(*questions: Task, **rows: TaskRow) -> list[tuple[str, State]]:
    """Rank the usual tasks, plus "later", which needs the answer to a question."""
    later = task("later", Importance.MEDIUM, needs=tuple(q.gives for q in questions if q.gives))
    table = replace(TABLE, tasks=(*questions, *TABLE.tasks, later))
    everything = {item.id: OPEN for item in table.tasks} | {"later": UNSURE} | rows
    ranked = rank_tasks(table, replace(task_list(), rows=everything), TODAY)
    return [(item.task, item.state) for item in ranked]


INCOME = task("income", area="facts", gives="pay", self_directed_ask=True)


def test_a_question_comes_right_after_the_first_unsure_task_it_would_help() -> None:
    result = with_questions(INCOME)
    assert result[-2:] == [("later", State.UNKNOWN), ("income", State.ASK)]
    total = task("total_pay", needs=("pay",), gives="total_pay", calculates="total_pay")
    assert with_questions(INCOME, total)[-1] == ("income", State.ASK)
    through = replace(INCOME, id="other", gives="other")  # reached only through a calculation
    total = replace(total, needs=("other",))
    table = replace(TABLE, tasks=(through, total, task("later", needs=("total_pay",))))
    rows = {"other": OPEN, "total_pay": UNSURE, "later": UNSURE}
    ranked = rank_tasks(table, replace(task_list(), rows=rows), TODAY)
    assert [item.task for item in ranked] == ["later", "other"]


@pytest.mark.parametrize(
    ("question", "rows"),
    [
        (replace(INCOME, self_directed_ask=False), {}),
        (replace(INCOME, phase=2), {}),
        (INCOME, {"income": DONE}),
        (INCOME, {"income": UNSURE}),
        (INCOME, {"later": OPEN}),  # we already know the answer it would help with
        (INCOME, {"later": DONE}),
    ],
)
def test_a_question_is_only_asked_when_the_answer_is_missing_and_useful(
    question: Task, rows: dict[str, TaskRow]
) -> None:
    assert State.ASK not in {state for _, state in with_questions(question, **rows)}


def test_a_question_holds_nothing_back_and_makes_no_task_less_certain() -> None:
    assert ("later", State.OPEN) in with_questions(INCOME, later=OPEN)


def in_topic(topic: Topic, **rows: TaskRow) -> list[tuple[str, State, bool]]:
    table = replace(TABLE, topics={"picked": topic})
    ranked = rank_tasks(table, task_list(**rows), TODAY, "picked")
    return [(item.task, item.state, item.in_topic) for item in ranked]


def test_a_topic_lists_its_own_tasks_and_open_steps_that_come_first() -> None:
    saving = Topic("Saving", tasks=("save",))
    assert in_topic(saving) == [("debt", State.OPEN, False)]  # reached through the calculation
    assert in_topic(saving, debt=DONE, sum=DONE) == [("save", State.OPEN, True)]
    assert in_topic(saving, debt=UNSURE) == [("save", State.UNKNOWN, True)]
    assert in_topic(saving, save=DONE) == []  # nothing is waiting for the debt
    assert in_topic(saving, save=SKIP) == []


def test_a_topic_can_need_a_step_that_its_tasks_do_not() -> None:
    small = Topic("Small", tasks=("small",), needs=("no_debt",))
    assert in_topic(small) == [("debt", State.OPEN, False), ("small", State.OPEN, True)]
    assert in_topic(small, debt=UNSURE) == [("small", State.OPEN, True)]
    assert in_topic(small, debt=DONE) == [("small", State.OPEN, True)]


def test_a_topic_can_cover_a_whole_area() -> None:
    assert [task for task, *_ in in_topic(Topic("All", areas=("plan",)))] == list(ranked())


def test_a_close_deadline_is_shown_whatever_they_pick() -> None:
    small = Topic("Small", tasks=("small",))
    soon = replace(OPEN, due=TODAY + timedelta(days=60))
    assert in_topic(small, big=soon)[0] == ("big", State.OPEN, False)
    later = replace(OPEN, due=TODAY + timedelta(days=61))
    assert [task for task, *_ in in_topic(small, big=later)] == ["small"]


def test_a_topic_asks_its_own_questions_first() -> None:
    pay = task("income", area="facts", gives="pay", self_directed_ask=True)
    asks = replace(TABLE.tasks[0], self_directed_ask=True)
    topic = Topic("Small", tasks=("small",), needs=("pay",))
    table = replace(TABLE, tasks=(asks, pay, *TABLE.tasks[1:]), topics={"picked": topic})

    def ask(small: TaskRow) -> list[str]:
        rows = {**task_list(small=small).rows, "income": OPEN}
        ranked = rank_tasks(table, replace(task_list(), rows=rows), TODAY, "picked")
        return [item.task for item in ranked]

    assert ask(small=UNSURE) == ["small", "income", "questions"]
    assert ask(small=OPEN) == ["small"]  # we already know, so there is nothing to ask
    assert ask(small=DONE) == []


def test_an_unknown_topic_is_refused() -> None:
    table = replace(TABLE, topics={"picked": Topic("Picked", tasks=("small",))})
    with pytest.raises(TopicError, match="no topic called other; pick from picked"):
        rank_tasks(table, task_list(), TODAY, "other")


def test_json_for_a_topic_says_what_is_part_of_it() -> None:
    table = replace(TABLE, topics={"picked": Topic("Saving", tasks=("save",))})
    made = json.loads(to_json(task_list(), rank_tasks(table, task_list(), TODAY, "picked"), "picked"))
    assert made["topic"] == "picked"
    assert made["tasks"] == [
        {"rank": 1, "task": "debt", "state": "open", "due": None, "in_topic": False}
    ]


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
