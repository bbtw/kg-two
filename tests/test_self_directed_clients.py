"""Self-directed customers, through both apps, with only some of their facts known."""

import json
import random
from dataclasses import replace

import pytest
from helpers import (
    DEFINITION_TABLE,
    DEFINITIONS,
    ROOT,
    TASKS,
    TODAY,
    example,
    make_facts,
    with_facts,
)
from journey_engine.messaging import RankedTask, State, rank_tasks
from journey_engine.task_list import TaskList, parse_task_list
from task_processor.facts import ClientFacts
from task_processor.processor import Channel, process, to_json
from test_any_client import random_person
from test_packages import run


def visit(facts: ClientFacts) -> tuple[TaskList, tuple[RankedTask, ...]]:
    made = to_json(process(DEFINITION_TABLE, facts, "c1", Channel.SELF_DIRECTED))
    task_list = parse_task_list(made)
    return task_list, rank_tasks(TASKS, task_list, TODAY)


FIRST_PHASE = {
    t.id
    for t in TASKS.tasks
    if t.phase == 1 and not TASKS.areas[t.area].intake and not t.calculates
}
NOT_MESSAGES = {t.id for t in TASKS.tasks} - FIRST_PHASE


@pytest.mark.parametrize("seed", range(300))
def test_every_task_is_listed_or_has_a_reason_not_to_be(seed: int) -> None:
    rng = random.Random(seed)
    share_known = rng.random()
    person = {k: v for k, v in random_person(rng).items() if rng.random() < share_known}
    task_list, ranked = visit(make_facts(**person))
    listed = {item.task: item for item in ranked}
    assert [item.rank for item in ranked] == list(range(1, len(listed) + 1))
    assert not NOT_MESSAGES & listed.keys()

    def is_held_back(task_id: str) -> bool:
        """An open step comes somewhere before it."""
        givers = [TASKS.givers[need].id for need in DEFINITIONS[task_id].needs]
        return any(
            (giver in listed and listed[giver].state is State.OPEN)
            or (task_list.rows[giver].applies is not False and is_held_back(giver))
            for giver in givers
        )

    for task_id, row in task_list.rows.items():
        if task_id in listed:
            assert row.applies is not False and not row.completed
            if listed[task_id].state is State.OPEN:
                assert (row.applies, row.completed) == (True, False)
        elif task_id not in NOT_MESSAGES:
            assert row.applies is False or row.completed or is_held_back(task_id)


def test_day_one_leads_with_what_we_already_know() -> None:
    _, ranked = visit(example("self_directed_age_75"))
    assert [(item.task, item.state) for item in ranked[:3]] == [
        ("take_rmd", State.OPEN),
        ("confirm_beneficiaries", State.OPEN),
        ("build_emergency_savings", State.UNKNOWN),
    ]


def test_a_finished_task_is_gone_on_the_next_visit() -> None:
    done = {"take_rmd": {"applies": True, "completed": True, "due": None}}
    facts = with_facts(example("self_directed_age_75"), specialist_answers=done)
    assert "take_rmd" not in {item.task for item in visit(facts)[1]}
    facts = with_facts(facts, beneficiary_on_file={"IRA": True})
    assert "confirm_beneficiaries" not in {item.task for item in visit(facts)[1]}


@pytest.mark.parametrize("has_match", [True, False])
def test_joining_the_plan_beats_paying_debt_only_when_there_is_a_match(has_match: bool) -> None:
    facts = with_facts(
        example("starter_age_32"),
        cash_reserve=3000, contribution_pct=0, total_savings_pct=0, match_offered=has_match,
    )  # fmt: skip
    top = [item.task for item in visit(facts)[1]]
    assert (top.index("join_workplace_plan") < top.index("pay_high_interest_debt")) is has_match
    assert "maximize_employer_match" not in top  # it waits until they join
    joined = [item.task for item in visit(with_facts(facts, contribution_pct=1))[1]]
    assert (joined[0] == "maximize_employer_match") is has_match


def test_a_customer_we_know_nothing_about_gets_no_firm_claims() -> None:
    _, ranked = visit(make_facts())
    assert ranked
    assert {item.state for item in ranked} == {State.UNKNOWN}


def test_command_line_gives_data_to_the_messaging_engine() -> None:
    today = ("--today", "2026-11-15")
    made = run("task_processor", "examples/self_directed_age_75.json", "--self-directed", *today)
    shown = run("journey_engine", "-", *today, text=made.stdout)
    assert json.loads(shown.stdout)["tasks"][0] == {
        "rank": 1, "task": "take_rmd", "state": "open", "due": "2026-12-31",
    }  # fmt: skip
    refused = run("journey_engine", "-", *today, "--history", "x.jsonl", text=made.stdout)
    assert refused.returncode != 0 and refused.stdout == ""
    assert "only for advised clients" in refused.stderr


def test_first_phase_has_no_life_events_or_health_care() -> None:
    assert len(FIRST_PHASE) == 31
    assert f"{len(FIRST_PHASE)} tasks" in (ROOT / "docs" / "overview.html").read_text()
    words = ("medicare", "health", "hsa", "care", "child", "survivor_benefits", "guardian", "will")
    assert [task for task in FIRST_PHASE if any(word in task.split("_") for word in words)] == []


# --- The examples in docs/overview.html. If one of these fails, change the page too. ---


def test_overview_saver_moves_through_the_steps_in_order() -> None:
    facts = example("starter_age_32")
    steps: list[tuple[str, dict[str, object]]] = [
        ("maximize_employer_match", {"contribution_pct": 5, "total_savings_pct": 6.5}),
        ("pay_high_interest_debt", {"debts": {"Credit card": {"balance": 0, "rate_pct": 24}}}),
        ("build_emergency_savings", {"cash_reserve": 9000}),
    ]
    for task_id, finished in steps:
        ranked = visit(facts)[1]
        assert (ranked[0].task, ranked[0].state) == (task_id, State.OPEN)
        assert "raise_retirement_savings" not in {item.task for item in ranked}
        facts = with_facts(facts, **finished)
    ranked = visit(facts)[1]
    assert (ranked[0].task, ranked[0].state) == ("raise_retirement_savings", State.OPEN)


def test_overview_saver_whose_savings_and_debts_we_cannot_see() -> None:
    facts = example("starter_age_32")
    hidden = {
        "cash_reserve", "other_accounts", "debts", "behind_on_payments", "has_student_loans",
        "take_home_pay", "essential_spending", "optional_spending",
    }  # fmt: skip
    assert hidden <= facts.facts.keys()
    known = {name: fact for name, fact in facts.facts.items() if name not in hidden}
    ranked = visit(replace(facts, facts=known))[1]
    assert (ranked[0].task, ranked[0].state) == ("maximize_employer_match", State.OPEN)
    assert {item.state for item in ranked[1:]} == {State.UNKNOWN}


@pytest.mark.parametrize(
    ("name", "first"),
    [
        ("saver_age_45", "maximize_employer_match"),
        ("pre_retiree_age_63", "decide_social_security"),
        ("self_directed_age_75", "take_rmd"),
    ],
)
def test_overview_first_task_for_each_customer(name: str, first: str) -> None:
    top = visit(example(name))[1][0]
    assert (top.task, top.state) == (first, State.OPEN)
