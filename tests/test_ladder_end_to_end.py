"""Both apps together: every client gets the right level, and nothing vanishes without a reason."""

import json
import random
from datetime import date

import pytest
from helpers import DEFINITION_TABLE, ROOT, TASKS, TODAY, example, make_facts, place, with_facts
from journey_engine.ladder import tasks_by_level
from journey_engine.task_list import TaskRow
from task_processor.facts import ClientFacts
from task_processor.processor import Channel, mark_done
from test_any_client import random_person
from test_packages import run


def is_theirs(row: TaskRow) -> bool:
    return row.applies is True and row.completed is not True and not row.advisor


def test_there_are_twenty_levels() -> None:
    assert len(TASKS.levels) == 20


@pytest.mark.parametrize(
    ("name", "channel", "level", "first"),
    [
        ("starter_age_32", Channel.ADVISED, 5, "maximize_employer_match"),
        ("divorced_age_41", Channel.ADVISED, 8, "pay_estimated_taxes"),
        ("saver_age_45", Channel.ADVISED, 5, "maximize_employer_match"),
        ("pre_retiree_age_63", Channel.ADVISED, 16, "decide_social_security"),
        ("retiree_age_74", Channel.ADVISED, 18, "take_rmd"),
        ("self_directed_age_75", Channel.SELF_DIRECTED, 9, "take_rmd"),
    ],
)
def test_example_customers(name: str, channel: Channel, level: int, first: str) -> None:
    _, found = place(example(name), channel)
    assert (found.number, found.next[0].task, found.next[0].is_open) == (level, first, True)


def test_the_starter_climbs_one_level_at_a_time() -> None:
    facts = example("starter_age_32")
    climbed = []
    for changes in ({"cash_reserve": 100.0}, {"cash_reserve": 1_200.0}, {"contribution_pct": 5.0},
                    {"debts": {}}, {"cash_reserve": 9_000.0}):  # fmt: skip
        facts = with_facts(facts, **changes)
        climbed.append(place(facts, Channel.SELF_DIRECTED)[1].number)
    assert climbed == [3, 5, 6, 7, 12]


def test_retirement_choices_show_even_with_a_problem_at_a_lower_level() -> None:
    owes = with_facts(example("pre_retiree_age_63"), debts={"Card": {"balance": 5_000, "rate_pct": 24}})
    _, found = place(owes, Channel.SELF_DIRECTED)
    assert found.number == 6
    assert [step.task for step in found.next if step.is_open] == ["decide_social_security", "pay_high_interest_debt"]
    assert found.next[0].task == "decide_social_security"


@pytest.mark.parametrize("channel", Channel)
@pytest.mark.parametrize("seed", range(150))
def test_every_task_is_listed_once_or_has_a_reason_not_to_be(seed: int, channel: Channel) -> None:
    rng = random.Random(seed)
    share_known = rng.random()
    person = {k: v for k, v in random_person(rng).items() if rng.random() < share_known}
    task_list, found = place(make_facts(**person), channel)
    listed = [step.task for step in (*found.next, *found.meanwhile, *found.questions)]
    assert len(listed) == len(set(listed))
    levels = tasks_by_level(TASKS, task_list.rows)
    level_of = {task: n for n, on_level in enumerate(levels, start=1) for task in on_level}
    assert sorted(level_of) == sorted(task.id for task in TASKS.tasks)
    shown_levels = {step.level for step in found.meanwhile}
    # A number the advisor has to work out, whether or not it is their next one.
    by_advisor = {task.id for task in TASKS.tasks if task.calculates and channel is Channel.ADVISED and all(
        (giver := task_list.rows[TASKS.givers[need].id]).applies is False or giver.completed for need in task.needs)}
    by_id = {task.id: task for task in TASKS.tasks}

    for task in TASKS.tasks:
        row = task_list.rows[task.id]
        is_later = channel is Channel.SELF_DIRECTED and task.phase > TASKS.self_directed_phase
        if task.calculates and task.id in listed:
            assert channel is Channel.ADVISED and task.id in {step.task for step in found.for_advisor}
        elif row.applies is False or row.completed is True or task.calculates or is_later:
            assert task.id not in listed
        elif task.toward and not is_theirs(task_list.rows[task.toward]):
            assert task.id not in listed
        elif TASKS.areas[task.area].intake:
            assert (task.id in listed) is (channel is Channel.ADVISED or task.self_directed_ask)
        elif task.id not in listed:
            number = level_of[task.id]
            assert number != found.number
            ahead = levels[number - 1][: levels[number - 1].index(task.id) + 1]
            needs_money = found.number is not None and number > found.number and any(
                by_id[item].needs_money for item in ahead
            )
            by_hand = any(TASKS.givers[need].calculates and TASKS.givers[need].id in by_advisor for need in task.needs)
            assert number in shown_levels or needs_money or by_hand or task.id in TASKS.wait_for
        # Nothing we know is open can sit below their level.
        is_open = row.applies is True and row.completed is False and not row.advisor
        if is_open and not (is_later or task.calculates or TASKS.areas[task.area].intake):
            assert found.number is not None and level_of[task.id] >= found.number


@pytest.mark.parametrize("topic", TASKS.topics)
@pytest.mark.parametrize("seed", range(150))
def test_a_picked_area_is_never_empty_while_something_in_it_is_left(seed: int, topic: str) -> None:
    rng = random.Random(seed)
    share_known = rng.random()
    person = {k: v for k, v in random_person(rng).items() if rng.random() < share_known}
    facts = make_facts(**person)
    task_list, whole = place(facts, Channel.SELF_DIRECTED)
    _, found = place(facts, Channel.SELF_DIRECTED, topic)
    assert found.number == whole.number
    listed = [step.task for step in (*found.next, *found.meanwhile)]
    assert len(listed) == len(set(listed))
    for step in (*found.next, *found.meanwhile):
        assert step.in_topic or step.is_open or step.due is not None
    left = {
        task.id
        for task in TASKS.tasks
        if TASKS.topics[topic].covers(task)
        and task.phase <= TASKS.self_directed_phase
        and not task.calculates
        and task_list.rows[task.id].applies is not False
        and task_list.rows[task.id].completed is not True
    }
    assert listed or not left
    assert {step.task for step in (*found.next, *found.meanwhile) if step.in_topic} <= left


@pytest.mark.parametrize("topic", [None, *TASKS.topics])
@pytest.mark.parametrize("seed", range(150))
def test_one_card_only_takes_out_the_small_steps(seed: int, topic: str | None) -> None:
    rng = random.Random(seed)
    share_known = rng.random()
    person = {k: v for k, v in random_person(rng).items() if rng.random() < share_known}
    facts = make_facts(**person)
    _, steps = place(facts, Channel.SELF_DIRECTED, topic)
    _, one = place(facts, Channel.SELF_DIRECTED, topic, one_card=True)
    toward = {task.id: task.toward for task in TASKS.tasks if task.toward}

    assert (one.number, one.questions) == (steps.number, steps.questions)
    assert one.next == tuple(step for step in steps.next if step.task not in toward)
    # On other levels, the big task takes the place of its small step, unless it has to wait.
    kept = [step for step in steps.meanwhile if step.task not in toward]
    added = [step for step in one.meanwhile if step not in kept]
    assert [step for step in one.meanwhile if step in kept] == kept
    assert {step.task for step in added} <= {toward.get(step.task) for step in steps.meanwhile}
    # Nobody loses their only card, and the same customers start on what they picked.
    first, first_one = (((*p.next, *p.meanwhile) or (None,))[0] for p in (steps, one))
    assert (first is None) == (first_one is None)
    assert first is None or first.in_topic == first_one.in_topic


def test_a_saver_sees_steps_or_one_card() -> None:
    saver = {
        "birth_date": date(1990, 1, 1), "has_partner": False, "retired": False,
        "cash_reserve": 600, "essential_spending": 36_000, "debts": {}, "behind_on_payments": False,
    }  # fmt: skip

    def tasks(*missing: str, one_card: bool) -> list[str]:
        facts = make_facts(**{name: value for name, value in saver.items() if name not in missing})
        _, found = place(facts, Channel.SELF_DIRECTED, "emergency_savings", one_card)
        return [step.task for step in (*found.next, *found.meanwhile) if step.level == 7]

    small = ["set_emergency_savings_goal", "choose_emergency_savings_account",
             "automate_emergency_savings", "save_one_month"]  # fmt: skip
    assert tasks(one_card=False) == [*small, "build_emergency_savings"]
    assert tasks(one_card=True) == ["build_emergency_savings"]
    # We don't know what they spend, so we can't be sure it isn't done. They still get a card.
    assert tasks("essential_spending", one_card=False) == small[:1]
    assert tasks("essential_spending", one_card=True) == ["build_emergency_savings"]


def test_saver_picks_an_area() -> None:
    _, found = place(example("starter_age_32"), Channel.SELF_DIRECTED, "emergency_savings")
    assert [(step.task, step.in_topic) for step in found.next if step.is_open] == [
        ("maximize_employer_match", False),
        ("pay_high_interest_debt", False),
        ("save_one_month", True),
        ("build_emergency_savings", True),
    ]
    _, found = place(example("starter_age_32"), Channel.SELF_DIRECTED, "retirement")
    assert [(step.task, step.in_topic) for step in found.next] == [("maximize_employer_match", True)]


def test_overspending_comes_before_a_picked_area_that_takes_money() -> None:
    facts = with_facts(example("starter_age_32"), optional_spending=60_000)
    _, found = place(facts, Channel.SELF_DIRECTED, "retirement")
    assert [step.task for step in found.next] == ["balance_spending", "maximize_employer_match"]


def test_picking_emergency_savings_follows_the_steps_customers_finished() -> None:
    _, found = place(make_facts(), Channel.SELF_DIRECTED, "emergency_savings")
    assert found.next == ()
    assert [step.task for step in found.meanwhile] == ["save_small_cushion", "set_emergency_savings_goal"]
    assert [step.task for step in found.questions] == ["confirm_income", "list_accounts"]


def test_taps_move_someone_through_the_steps_we_cant_see() -> None:
    saver = make_facts(
        birth_date=date(1990, 1, 1), has_partner=False, retired=False, income={"Job": 65_000},
        other_accounts={"Savings": 600}, cash_reserve=600, essential_spending=36_000,
        optional_spending=6_000, take_home_pay=50_000, debts={}, behind_on_payments=False,
        emergency_savings_goal=9_000,
    )  # fmt: skip
    seen = []
    for _ in range(3):
        _, now = place(saver, Channel.SELF_DIRECTED, "emergency_savings")
        seen.append((now.next[0].task, now.next[0].done_button))
        if now.next[0].done_button:
            saver = mark_done(DEFINITION_TABLE, saver, now.next[0].task)
    assert seen == [
        ("choose_emergency_savings_account", True),
        ("automate_emergency_savings", True),
        ("save_one_month", False),  # only the money finishes this one
    ]


def test_a_couples_question_for_the_advisor_says_so() -> None:
    facts = example("couple_age_58")
    known = {name: fact for name, fact in facts.facts.items() if name != "advisor_confirmed"}
    _, found = place(ClientFacts(known, TODAY), Channel.ADVISED)
    assert {step.task: step.advisor for step in found.questions}["confirm_spending"] is True
    assert "confirm_spending" in {step.task for step in found.for_advisor}


# --- Command line ---

DAY = ("--today", "2026-11-15")


def test_an_advised_client_gets_words_and_a_draft_warning() -> None:
    made = run("task_processor", "examples/couple_age_58.json", *DAY).stdout
    shown = run("journey_engine", "-", *DAY, text=made).stdout
    assert shown.startswith("DRAFT: ")
    assert "Level 9 of 20: Put your wishes in writing" in shown
    client, advisor = shown.split("For the advisor only")
    assert "Make and sign a will." in client
    assert "Review: " not in client and "Review: Save for emergencies" in advisor


@pytest.mark.parametrize("options", [("--self-directed",), ()])
def test_json_for_either_kind_of_client(options: tuple[str, ...]) -> None:
    made = run("task_processor", "examples/starter_age_32.json", *options, *DAY).stdout
    # Self-directed customers always get JSON, for the messaging engine.
    shown = json.loads(run("journey_engine", "-", *DAY, *([] if options else ["--json"]), text=made).stdout)
    assert (shown["level"]["number"], shown["level"]["of"]) == (5, 20)
    assert [step["task"] for step in shown["next_tasks"]] == ["maximize_employer_match"]


def test_command_line_shows_one_card_and_says_so() -> None:
    made = run("task_processor", "examples/starter_age_32.json", "--self-directed", *DAY).stdout
    options = ("journey_engine", "-", *DAY, "--topic", "emergency_savings")
    steps, one = (json.loads(run(*options, *more, text=made).stdout) for more in ((), ("--one-card",)))
    assert one["one_card"] is True and "one_card" not in steps
    assert "automate_emergency_savings" in [step["task"] for step in steps["next_tasks"]]
    assert [step["task"] for step in one["next_tasks"]] == [
        "maximize_employer_match", "pay_high_interest_debt", "build_emergency_savings",
    ]  # fmt: skip


def test_command_line_takes_a_topic_for_self_directed_customers_only() -> None:
    made = run("task_processor", "examples/self_directed_age_75.json", "--self-directed", *DAY).stdout
    shown = json.loads(run("journey_engine", "-", *DAY, "--topic", "emergency_savings", text=made).stdout)
    assert shown["topic"] == "emergency_savings"
    assert [(step["task"], step["in_topic"]) for step in shown["next_tasks"]] == [("take_rmd", False)]
    refused = run("journey_engine", "-", *DAY, "--topic", "travel", text=made)
    assert refused.returncode != 0 and "pick from emergency_savings, retirement" in refused.stderr
    advised = run("task_processor", "examples/starter_age_32.json", *DAY).stdout
    refused = run("journey_engine", "-", *DAY, "--topic", "retirement", text=advised)
    assert refused.returncode != 0 and "only for self-directed" in refused.stderr


@pytest.mark.parametrize(
    ("channel", "options", "message"),
    [
        ((), ("--json", "--history", "x.jsonl"), "--json can't be used with --history"),
        (("--self-directed",), ("--history", "x.jsonl"), "only for advised clients"),
        ((), ("--one-card",), "--one-card is only for self-directed customers"),
    ],
)
def test_options_that_do_not_go_together(
    channel: tuple[str, ...], options: tuple[str, ...], message: str
) -> None:
    made = run("task_processor", "examples/starter_age_32.json", *channel, *DAY).stdout
    refused = run("journey_engine", "-", *DAY, *options, text=made)
    assert (refused.returncode, refused.stdout) == (2, "")
    assert message in refused.stderr
    assert not (ROOT / "x.jsonl").exists()


def test_the_page_lists_every_level_in_order() -> None:
    page = (ROOT / "docs" / "ladder.md").read_text()
    rows = [f"| {n} | {level.name} | {level.why} |" for n, level in enumerate(TASKS.levels, start=1)]
    assert "\n".join(rows) in page
