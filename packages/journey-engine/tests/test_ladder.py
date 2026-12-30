"""Where someone is on the ladder, on a tiny table."""

import json
from dataclasses import replace
from datetime import date, timedelta
from typing import Any

import pytest
from journey_engine.ladder import Place, pick, to_json
from journey_engine.task_list import Channel, TaskList, TaskListError, TaskRow
from journey_engine.tasks import Area, Importance, Level, Move, Task, TaskTable, Topic, TopicError

TODAY = date(2026, 11, 15)
OPEN = TaskRow(applies=True, completed=False, advisor=False, reconfirm=False, due=None)
DONE = replace(OPEN, completed=True)
SKIP = replace(OPEN, applies=False, completed=None)
UNSURE = replace(OPEN, completed=None)
MAYBE = replace(OPEN, applies=None, completed=None)
SOON = replace(OPEN, due=TODAY + timedelta(days=60))


def task(task_id: str, area: str = "plan", **fields: Any) -> Task:
    return Task(task_id, task_id, area, Importance.HIGH, "do it", "is it done?", "why", **{"phase": 1, **fields})


TABLE = TaskTable(
    "v1",
    {"facts": Area("Facts", None, None, intake=True), "plan": Area("Plan", None, None)},
    (
        task("income", "facts", gives="pay", self_directed_ask=True),
        task("spending", "facts"),
        task("bills", gives="bills_paid", needs_money=True),
        task("join", needs_money=True),
        task("match", needs_money=True),
        task("sum", calculates="sum", gives="target", needs=("pay",)),
        task("will"),
        task("wishes"),
        task("save", needs_money=True),
        task("mix", needs=("target",)),
        task("claim"),
        task("later", phase=2),
        task("review"),
    ),
    levels=(
        Level("facts", "Facts", "why 1", ("income", "spending")),
        Level("bills", "Bills", "why 2", ("bills",)),
        Level("match", "Match", "why 3", ("join", "match")),
        Level("papers", "Papers", "why 4", ("sum", "will", "wishes")),
        Level("save", "Save", "why 5", ("save", "mix")),
        Level("retire", "Retire", "why 6", ("claim",), jumps_line=True),
        Level("last", "Last", "why 7", ("later", "review")),
    ),
    wait_for={"save": ("bills",), "review": ("will",)},
)


def placed(channel: Channel = Channel.ADVISED, **rows: TaskRow) -> Place:
    everything = {item.id: SKIP for item in TABLE.tasks} | rows
    return pick(TABLE, TaskList("c1", "v1", TODAY, everything, channel), TODAY)


def names(place: Place) -> tuple[int | None, list[str], list[str]]:
    return place.number, [step.task for step in place.next], [step.task for step in place.meanwhile]


def test_they_are_on_the_lowest_level_with_something_open() -> None:
    assert names(placed(bills=OPEN, match=OPEN)) == (2, ["bills"], [])
    assert names(placed(bills=DONE, match=OPEN)) == (3, ["match"], [])
    assert names(placed(bills=SKIP, match=DONE, save=OPEN)) == (5, ["save"], [])


def test_a_level_lists_everything_left_in_order() -> None:
    assert names(placed(join=OPEN, match=OPEN))[1] == ["join", "match"]
    assert names(placed(join=DONE, match=OPEN))[1] == ["match"]


@pytest.mark.parametrize("unknown", [UNSURE, MAYBE])
def test_a_missing_fact_never_holds_anyone_back(unknown: TaskRow) -> None:
    place = placed(bills=unknown, match=OPEN)
    assert names(place) == (3, ["match"], ["bills"])
    assert not place.meanwhile[0].is_open


def test_a_question_never_holds_anyone_back() -> None:
    place = placed(income=OPEN, spending=UNSURE, match=OPEN)
    assert (place.number, [step.task for step in place.questions]) == (3, ["income", "spending"])
    asked = placed(Channel.SELF_DIRECTED, income=OPEN, spending=OPEN).questions
    assert [step.task for step in asked] == ["income"]


def test_an_unsure_step_on_their_own_level_keeps_its_place() -> None:
    place = placed(join=MAYBE, match=OPEN)
    assert [(step.task, step.is_open) for step in place.next] == [("join", False), ("match", True)]


def test_a_later_step_that_needs_money_waits_and_a_free_one_does_not() -> None:
    assert names(placed(bills=OPEN, match=OPEN, will=OPEN, wishes=OPEN)) == (2, ["bills"], ["will"])
    # A free step behind one that needs money waits with it, because a level goes in order.
    assert names(placed(bills=OPEN, save=OPEN, mix=OPEN)) == (2, ["bills"], [])
    assert names(placed(bills=OPEN, save=DONE, mix=OPEN)) == (2, ["bills"], ["mix"])


def test_a_step_with_something_to_finish_first_is_not_shown_early_or_called_open() -> None:
    assert "review" not in names(placed(bills=OPEN, will=UNSURE, review=OPEN))[2]
    assert "review" in names(placed(bills=OPEN, will=DONE, review=OPEN))[2]
    [step] = placed(bills=UNSURE, save=OPEN).next
    assert (step.task, step.is_open) == ("save", False)


@pytest.mark.parametrize("days", [-5, 0, 60])
def test_a_close_deadline_jumps_the_line(days: int) -> None:
    due = replace(OPEN, due=TODAY + timedelta(days=days))
    assert names(placed(bills=OPEN, wishes=due)) == (2, ["wishes", "bills"], [])


def test_a_far_deadline_does_not() -> None:
    far = replace(OPEN, due=TODAY + timedelta(days=61))
    assert names(placed(bills=OPEN, wishes=far)) == (2, ["bills"], ["wishes"])


def test_getting_close_to_retirement_jumps_the_line_after_deadlines() -> None:
    assert names(placed(bills=OPEN, claim=OPEN, will=SOON)) == (2, ["will", "claim", "bills"], [])
    # Only when we know it is for them. Otherwise it can wait beside their level.
    assert names(placed(bills=OPEN, claim=MAYBE)) == (2, ["bills"], ["claim"])


def test_a_family_change_comes_first_in_the_meantime() -> None:
    again = replace(OPEN, reconfirm=True)
    assert names(placed(match=OPEN, bills=UNSURE, will=again))[2] == ["will", "bills"]


def test_with_nothing_open_they_are_on_no_level() -> None:
    assert names(placed()) == (None, [], [])
    assert names(placed(bills=UNSURE, match=MAYBE)) == (None, [], ["bills", "match"])


def test_a_couples_unconfirmed_step_is_for_the_advisor_and_holds_nobody_back() -> None:
    place = placed(bills=replace(OPEN, advisor=True), match=OPEN)
    assert names(place) == (3, ["match"], ["bills"])
    assert (place.meanwhile[0].advisor, place.meanwhile[0].is_open) == (True, False)


@pytest.mark.parametrize("match", [SKIP, MAYBE])
def test_a_step_moves_when_the_one_it_leads_to_is_not_known_to_be_for_them(match: TaskRow) -> None:
    def moved(match: TaskRow, **rows: TaskRow) -> Place:
        table = replace(TABLE, moves={"join": Move("match", "save")})
        everything = {item.id: SKIP for item in TABLE.tasks} | {"join": OPEN, "match": match} | rows
        return pick(table, TaskList("c1", "v1", TODAY, everything), TODAY)

    assert names(moved(OPEN, will=OPEN))[:2] == (3, ["join", "match"])
    assert names(moved(match, will=OPEN))[:2] == (4, ["will"])
    assert names(moved(match, save=OPEN))[:2] == (5, ["join", "save"])  # first on its new level


def test_a_settled_task_stays_done_when_we_never_learned_if_it_applied() -> None:
    assert names(placed(bills=replace(DONE, applies=None))) == (None, [], [])


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"version": "v2"}, "uses version v2, but the engine has v1"),
        ({"rows": {item.id: SKIP for item in TABLE.tasks if item.id != "will"}}, "missing will"),
        ({"rows": {**{item.id: SKIP for item in TABLE.tasks}, "new": OPEN}}, "doesn't know new"),
        ({"as_of": TODAY - timedelta(days=2)}, "dated 2026-11-13"),
        ({"as_of": TODAY + timedelta(days=1)}, "dated 2026-11-16"),
    ],
)
def test_untrustworthy_lists_are_refused(change: dict[str, Any], message: str) -> None:
    good = TaskList("c1", "v1", TODAY - timedelta(days=1), {item.id: SKIP for item in TABLE.tasks})
    pick(TABLE, good, TODAY)
    with pytest.raises(TaskListError, match=message):
        pick(TABLE, replace(good, **change), TODAY)


def test_a_small_step_shows_only_while_the_bigger_task_is_theirs_to_do() -> None:
    tasks = tuple(replace(item, toward="match") if item.id == "join" else item for item in TABLE.tasks)

    def shown(match: TaskRow) -> list[str]:
        rows = {item.id: SKIP for item in tasks} | {"join": UNSURE, "match": match}
        place = pick(replace(TABLE, tasks=tasks), TaskList("c1", "v1", TODAY, rows), TODAY)
        return [step.task for step in (*place.next, *place.meanwhile)]

    assert shown(OPEN) == ["join", "match"]
    assert shown(UNSURE) == ["join"]  # for them, but it may be done
    assert shown(MAYBE) == ["match"]  # first find out if it is for them
    assert shown(replace(OPEN, advisor=True)) == ["match"]
    assert shown(DONE) == shown(SKIP) == []


def test_an_advisors_step_does_not_hide_the_clients_own() -> None:
    theirs = replace(OPEN, advisor=True)
    assert names(placed(match=OPEN, will=theirs, wishes=UNSURE))[2] == ["will", "wishes"]
    assert names(placed(match=OPEN, will=UNSURE, wishes=UNSURE))[2] == ["will"]


def test_a_number_we_cannot_work_out_goes_to_the_advisor() -> None:
    number = replace(OPEN, advisor=True)
    place = placed(sum=number, mix=UNSURE)
    assert [step.task for step in place.for_advisor] == ["sum"]
    assert place.for_client == ()  # what builds on it waits
    # Until we have every fact, there is nothing to work out, so we only ask.
    place = placed(income=OPEN, sum=number, mix=UNSURE)
    assert place.for_advisor == ()
    assert [step.task for step in place.for_client] == ["mix", "income"]
    # Self-directed customers have no advisor.
    assert names(placed(Channel.SELF_DIRECTED, sum=OPEN, mix=UNSURE)) == (None, [], ["mix"])


def test_only_advised_clients_get_later_tasks() -> None:
    assert names(placed(Channel.ADVISED, later=OPEN)) == (7, ["later"], [])
    assert names(placed(Channel.SELF_DIRECTED, later=OPEN)) == (None, [], [])


def test_json() -> None:
    task_list = TaskList("c1", "v1", TODAY, {})
    shown = json.loads(to_json(TABLE, task_list, placed(match=OPEN, will=UNSURE, income=OPEN)))
    assert shown == {
        "client": "c1",
        "version": "v1",
        "level": {"number": 3, "of": 7, "name": "Match", "why": "why 3"},
        "next_tasks": [{"task": "match", "level": 3, "state": "open", "due": None, "advisor": False,
                        "done_button": False}],
        "meanwhile": [{"task": "will", "level": 4, "state": "unknown", "due": None, "advisor": False,
                       "done_button": False}],
        "questions": [{"task": "income", "advisor": False}],
    }
    assert json.loads(to_json(TABLE, task_list, placed()))["level"] is None


def test_the_words_never_claim_more_than_we_know() -> None:
    asks = replace(TABLE.tasks[3], action="Join the plan.", ask="Have you joined?")
    acts = replace(TABLE.tasks[4], action="Get the match.", ask="Get the match.")
    table = replace(TABLE, tasks=(*TABLE.tasks[:3], asks, acts, *TABLE.tasks[5:]))

    def says(row: TaskRow) -> list[str]:
        rows = {item.id: SKIP for item in TABLE.tasks} | {"bills": OPEN, "join": row, "match": row}
        place = pick(table, TaskList("c1", "v1", TODAY, {**rows, "bills": DONE}), TODAY)
        rest = pick(table, TaskList("c1", "v1", TODAY, {**rows, "bills": DONE, "join": DONE}), TODAY)
        return [(*place.next, *place.meanwhile)[0].message, (*rest.next, *rest.meanwhile)[0].message]

    assert says(OPEN) == ["Join the plan.", "Get the match."]
    assert says(UNSURE) == says(MAYBE) == ["Have you joined?", "See if you need to get the match."]
    assert says(replace(OPEN, advisor=True)) == ["Review: join", "Review: match"]


def test_an_advisors_steps_are_kept_apart_from_the_clients() -> None:
    theirs = replace(OPEN, advisor=True)
    place = placed(match=OPEN, will=OPEN, bills=theirs, income=OPEN, spending=theirs)
    assert [step.task for step in place.for_client] == ["match", "will", "income"]
    assert [step.task for step in place.for_advisor] == ["bills", "spending"]


# --- When they pick a topic to explore ---

SAVING = Topic("Saving", tasks=("save", "mix"))
PAPERS = Topic("Papers", tasks=("will", "review"), needs=("bills_paid",))


def explored(topic: Topic, **rows: TaskRow) -> Place:
    everything = {item.id: SKIP for item in TABLE.tasks} | rows
    task_list = TaskList("c1", "v1", TODAY, everything, Channel.SELF_DIRECTED)
    return pick(replace(TABLE, topics={"picked": topic}), task_list, TODAY, "picked")


def test_a_topic_lists_its_own_tasks_and_leaves_their_level_alone() -> None:
    assert names(explored(SAVING, will=OPEN, save=OPEN, mix=OPEN)) == (4, ["save", "mix"], [])
    assert names(explored(SAVING, will=OPEN, claim=OPEN, mix=OPEN)) == (4, ["mix"], [])
    assert names(explored(SAVING, will=OPEN)) == (4, [], [])  # nothing is left in it


def test_open_steps_that_take_money_come_before_a_topic_that_does() -> None:
    place = explored(SAVING, match=OPEN, will=OPEN, save=OPEN)
    assert [(step.task, step.in_topic) for step in place.next] == [("match", False), ("save", True)]
    assert names(explored(SAVING, match=UNSURE, save=OPEN))[1] == ["save"]  # only when we know
    assert names(explored(SAVING, match=OPEN, mix=OPEN))[1] == ["mix"]  # a free step doesn't wait


def test_a_topic_can_name_what_comes_first() -> None:
    assert names(explored(PAPERS, bills=OPEN, match=OPEN, will=OPEN)) == (2, ["bills", "will"], [])
    assert names(explored(PAPERS, bills=OPEN)) == (2, [], [])


def test_a_close_deadline_is_shown_whatever_they_pick() -> None:
    place = explored(SAVING, claim=SOON, mix=OPEN)
    assert [(step.task, step.in_topic) for step in place.next] == [("claim", False), ("mix", True)]


def test_a_topic_is_never_empty_while_something_in_it_is_left() -> None:
    # The full list would hold this back until we know about the bills.
    place = explored(Topic("Saving", tasks=("save",)), bills=UNSURE, save=UNSURE)
    assert names(place) == (None, [], ["save"])
    assert not place.meanwhile[0].is_open
    # Once we know the bills are open, they come first instead.
    assert names(explored(Topic("Saving", tasks=("save",)), bills=OPEN, save=UNSURE)) == (2, ["bills"], [])


def test_a_topic_only_asks_what_would_help() -> None:
    def asked(topic: Topic, **rows: TaskRow) -> list[str]:
        return [step.task for step in explored(topic, income=OPEN, **rows).questions]

    assert asked(SAVING, mix=UNSURE) == ["income"]  # reached through the calculation
    assert asked(SAVING, mix=OPEN) == []  # we already know
    assert asked(SAVING, save=UNSURE) == []
    assert asked(Topic("Saving", tasks=("save",), needs=("pay",)), save=UNSURE) == ["income"]


def test_an_unknown_topic_is_refused() -> None:
    table = replace(TABLE, topics={"picked": SAVING})
    with pytest.raises(TopicError, match="no topic called other; pick from picked"):
        pick(table, TaskList("c1", "v1", TODAY, {item.id: SKIP for item in TABLE.tasks}), TODAY, "other")


def test_json_for_a_topic_says_what_is_part_of_it() -> None:
    task_list = TaskList("c1", "v1", TODAY, {})
    shown = json.loads(to_json(TABLE, task_list, explored(SAVING, match=OPEN, save=OPEN)))
    assert shown["topic"] == "picked"
    assert [step["in_topic"] for step in shown["next_tasks"]] == [False, True]


def test_the_done_button_shows_only_on_tasks_that_have_one_and_never_for_an_advisor() -> None:
    table = replace(
        TABLE,
        tasks=tuple(replace(t, done_button=True) if t.id in ("will", "claim") else t for t in TABLE.tasks),
    )
    rows = {item.id: SKIP for item in TABLE.tasks}
    rows |= {"will": UNSURE, "wishes": OPEN, "claim": replace(UNSURE, advisor=True)}
    place = pick(table, TaskList("c1", "v1", TODAY, rows), TODAY)
    steps = (*place.next, *place.meanwhile)
    assert {step.task: step.done_button for step in steps} == {
        "will": True, "wishes": False, "claim": False,
    }  # fmt: skip
