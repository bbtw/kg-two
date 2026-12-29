"""Both apps together: every client gets the right journey, and nothing important vanishes."""

import json
import random
import re

import pytest
from helpers import DEFINITION_TABLE, ROOT, TASKS, TODAY, example, make_facts, with_facts
from journey_engine.journeys import NextTasks, pick
from journey_engine.task_list import TaskList, parse_task_list
from task_processor.facts import ClientFacts
from task_processor.processor import Channel, process, to_json
from test_any_client import random_person
from test_packages import run

STEPS = {journey.id: journey.steps for journey in TASKS.journeys}
IN_JOURNEYS = {task for steps in STEPS.values() for task in steps}


def next_tasks(facts: ClientFacts, channel: Channel) -> tuple[TaskList, NextTasks]:
    task_list = parse_task_list(to_json(process(DEFINITION_TABLE, facts, "client-1", channel)))
    return task_list, pick(TASKS, task_list, TODAY)


@pytest.mark.parametrize("channel", Channel)
@pytest.mark.parametrize(
    ("name", "journey", "certain", "first"),
    [
        ("starter_age_32", "pay_off_expensive_debt", True, "maximize_employer_match"),
        ("divorced_age_41", "save_enough_for_retirement", True, "open_retirement_account"),
        ("saver_age_45", "save_enough_for_retirement", True, "maximize_employer_match"),
        ("couple_age_58", "save_enough_for_retirement", False, "set_retirement_goal"),
        ("pre_retiree_age_63", "get_ready_to_retire", True, "decide_social_security"),
        ("retiree_age_74", "make_the_money_last", True, "take_rmd"),
        ("self_directed_age_75", "make_the_money_last", False, "take_rmd"),
    ],
)
def test_example_customers(
    name: str, journey: str, certain: bool, first: str, channel: Channel
) -> None:
    _, picked = next_tasks(example(name), channel)
    assert (picked.journey.id, picked.certain) == (journey, certain)
    assert next(item.task for item in picked.next if item.in_journey) == first


def test_the_starter_moves_from_debt_to_savings_to_retirement() -> None:
    facts = example("starter_age_32").facts
    seen = []
    for changes in (
        {},
        {"contribution_pct": 5.0},
        {"debts": {}},
        {"cash_reserve": 9_000.0},
    ):
        facts = {**facts, **make_facts(**changes).facts}
        _, picked = next_tasks(ClientFacts(facts, TODAY), Channel.SELF_DIRECTED)
        seen.append((picked.journey.id, picked.next[0].task))
    assert seen == [
        ("pay_off_expensive_debt", "maximize_employer_match"),
        ("pay_off_expensive_debt", "pay_high_interest_debt"),
        ("build_a_safety_net", "build_emergency_savings"),
        ("save_enough_for_retirement", "raise_retirement_savings"),
    ]


@pytest.mark.parametrize(
    "problem",
    [
        {"behind_on_payments": True},
        {"optional_spending": 60_000},
        {"debts": {"Card": {"balance": 5_000, "rate_pct": 24}}},
        {"cash_reserve": 0},
    ],
)
def test_choosing_accounts_waits_until_money_problems_are_settled(problem: dict[str, object]) -> None:
    choices = {"choose_savings_accounts", "choose_pretax_or_roth"}
    saver = example("saver_age_45")
    _, picked = next_tasks(saver, Channel.SELF_DIRECTED)
    assert choices <= {item.task for item in picked.others}
    _, picked = next_tasks(with_facts(saver, **problem), Channel.SELF_DIRECTED)
    assert not choices & {item.task for item in (*picked.next, *picked.others)}


@pytest.mark.parametrize("channel", Channel)
@pytest.mark.parametrize("seed", range(150))
def test_every_task_is_listed_once_or_has_a_reason_not_to_be(seed: int, channel: Channel) -> None:
    rng = random.Random(seed)
    share_known = rng.random()
    person = {k: v for k, v in random_person(rng).items() if rng.random() < share_known}
    task_list, picked = next_tasks(make_facts(**person), channel)
    steps = STEPS[picked.journey.id]

    in_order = [item.task for item in picked.next if item.task in steps and not item.due]
    assert in_order == [task for task in steps if task in in_order]
    listed = [item.task for item in (*picked.next, *picked.others)]
    assert len(listed) == len(set(listed))

    for task in TASKS.tasks:
        row = task_list.rows[task.id]
        is_settled = row.applies is False or row.completed is True
        if is_settled or task.calculates or TASKS.areas[task.area].intake:
            assert task.id not in listed
        elif task.id not in listed:
            is_later = channel is Channel.SELF_DIRECTED and task.phase > TASKS.self_directed_phase
            assert is_later or task.id in TASKS.wait_for or task.id in IN_JOURNEYS - set(steps)


@pytest.mark.parametrize("options", [(), ("--self-directed",)])
def test_command_line_gives_next_tasks_for_both_kinds_of_client(options: tuple[str, ...]) -> None:
    today = ("--today", "2026-11-15")
    made = run("task_processor", "examples/starter_age_32.json", *options, *today).stdout
    shown = json.loads(run("journey_engine", "-", *today, "--journey", text=made).stdout)
    assert shown["journey"]["name"] == "Pay off expensive debt"
    assert [item["task"] for item in shown["next_tasks"]] == [
        "maximize_employer_match",
        "pay_high_interest_debt",
    ]
    refused = run("journey_engine", "-", *today, "--journey", "--all", text=made)
    assert refused.returncode == 2
    assert "can't be used with" in refused.stderr


def test_the_draft_names_every_journey() -> None:
    page = (ROOT / "docs" / "journeys-draft.md").read_text()
    assert [journey.name for journey in TASKS.journeys if f"**{journey.name}**" not in page] == []


# --- The claims in docs/overview.html. If one of these fails, change the page too. ---


def test_overview_lists_the_journeys_in_order_and_counts_their_steps() -> None:
    page = (ROOT / "docs" / "overview.html").read_text()
    assert re.findall(r'<th scope="row">(.+?)</th>', page) == [item.name for item in TASKS.journeys]
    first_phase = {
        task.id
        for task in TASKS.tasks
        if task.phase <= TASKS.self_directed_phase
        and not (TASKS.areas[task.area].intake or task.calculates)
    }
    covered = first_phase | IN_JOURNEYS
    assert f"Of these {len(covered)}, {len(IN_JOURNEYS)} are journey steps" in page
    assert f"The other {len(covered - IN_JOURNEYS)}," in page


@pytest.mark.parametrize(
    ("name", "journey", "first"),
    [
        ("starter_age_32", "Pay off expensive debt", "maximize_employer_match"),
        ("saver_age_45", "Save enough for retirement", "maximize_employer_match"),
        ("pre_retiree_age_63", "Get ready to retire", "decide_social_security"),
        ("self_directed_age_75", "Make the money last", "take_rmd"),
    ],
)
def test_overview_first_step_for_each_customer(name: str, journey: str, first: str) -> None:
    _, picked = next_tasks(example(name), Channel.SELF_DIRECTED)
    assert picked.journey.name == journey
    assert (picked.next[0].task, picked.next[0].is_open) == (first, True)
    assert picked.certain is (name != "self_directed_age_75")


def test_a_75_year_old_is_not_asked_when_to_claim_unless_we_know_they_have_not() -> None:
    facts = example("self_directed_age_75")
    _, picked = next_tasks(facts, Channel.SELF_DIRECTED)
    assert "decide_social_security" not in {item.task for item in picked.next}
    single = with_facts(facts, social_security_claimed=False, has_partner=False)
    _, picked = next_tasks(single, Channel.SELF_DIRECTED)
    step = next(item for item in picked.next if item.task == "decide_social_security")
    assert step.is_open


def test_overview_saver_whose_savings_and_debts_we_cannot_see() -> None:
    hidden = {
        "cash_reserve", "other_accounts", "debts", "behind_on_payments", "has_student_loans",
        "take_home_pay", "essential_spending", "optional_spending",
    }  # fmt: skip
    facts = example("starter_age_32").facts
    assert hidden <= facts.keys()
    known = {name: fact for name, fact in facts.items() if name not in hidden}
    _, picked = next_tasks(ClientFacts(known, TODAY), Channel.SELF_DIRECTED)
    assert picked.certain is False
    # The second step may be too early for them, so it must not be called open. The page says so.
    assert [(item.task, item.is_open) for item in picked.next[:2]] == [
        ("maximize_employer_match", True),
        ("raise_retirement_savings", False),
    ]
