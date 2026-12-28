"""Without an advisor, one partner's facts are never enough to say no."""

import json
from datetime import date
from typing import Any

import pytest
from processor_helpers import TABLE, TODAY, example, make_facts, row, with_facts, without
from task_processor.facts import ClientFacts
from task_processor.processor import Channel, TaskRow, process, to_json


def self_directed(facts: ClientFacts, task_id: str) -> TaskRow:
    rows = process(TABLE, facts, "c1", Channel.SELF_DIRECTED).rows
    return next(item for item in rows if item.task == task_id)


@pytest.mark.parametrize("name", ["couple_age_58", "saver_age_45", "self_directed_age_75"])
def test_nothing_goes_to_an_advisor(name: str) -> None:
    rows = process(TABLE, example(name), "c1", Channel.SELF_DIRECTED).rows
    assert not any(item.advisor for item in rows)


def test_a_no_from_one_partner_is_unknown() -> None:
    facts = with_facts(example("starter_age_32"), has_partner=False, cash_reserve=0)
    assert self_directed(facts, "build_emergency_savings").completed is False
    assert self_directed(with_facts(facts, has_partner=True), "build_emergency_savings").completed is None
    assert self_directed(without(facts, "has_partner"), "build_emergency_savings").completed is None


def test_a_yes_from_one_partner_counts() -> None:
    facts = with_facts(example("starter_age_32"), has_partner=True, cash_reserve=1_000_000)
    assert self_directed(facts, "build_emergency_savings").completed is True
    assert row(facts, "build_emergency_savings").completed is False  # advised: an advisor confirms


def test_a_partner_does_not_change_their_own_tasks() -> None:
    facts = with_facts(example("saver_age_45"), has_partner=True, will_signed=False)
    assert self_directed(facts, "sign_will").completed is False


def test_the_list_says_which_channel_it_is_for() -> None:
    made = process(TABLE, make_facts(), "c1", Channel.SELF_DIRECTED)
    assert json.loads(to_json(made))["channel"] == "self_directed"
    assert json.loads(to_json(process(TABLE, make_facts(), "c1")))["channel"] == "advised"


@pytest.mark.parametrize(
    ("facts", "completed"),
    [
        ({"retirement_accounts": {"IRA": 1}, "beneficiaries_confirmed": []}, False),
        ({"retirement_accounts": {"IRA": 1}, "beneficiaries_confirmed": ["IRA"]}, None),
        ({"life_insurance": 1, "beneficiaries_confirmed": ["IRA"]}, False),
        ({"retirement_accounts": {"IRA": 1}}, None),
        ({"retirement_accounts": {"IRA": 1}, "life_insurance": 0,
          "beneficiaries_confirmed": ["IRA"]}, True),
    ],
)  # fmt: skip
def test_one_missing_beneficiary_is_a_definite_no(facts: dict[str, Any], completed: bool | None) -> None:
    assert row(make_facts(**facts), "confirm_beneficiaries").completed is completed


def test_an_old_yes_stays_unknown_after_a_family_change() -> None:
    facts = make_facts(as_of=date(2024, 1, 1), will_signed=True)
    facts = with_facts(facts, TODAY, family_changes={"divorce": date(2026, 8, 1)})
    found = self_directed(facts, "sign_will")
    assert (found.completed, found.reconfirm) == (None, True)


@pytest.mark.parametrize(
    ("on_file", "applies", "completed"),
    [
        ({"IRA": False}, True, False),
        ({"IRA": True}, True, True),
        ({"IRA": True, "Roth IRA": False}, True, False),
        (None, None, None),
    ],
)
def test_beneficiaries_are_judged_only_on_accounts_held_with_us(
    on_file: dict[str, bool] | None, applies: bool | None, completed: bool | None
) -> None:
    """An account elsewhere, a policy, or an unconfirmed form never leads to a claim."""
    facts = make_facts(
        retirement_accounts={"IRA": 1, "401(k) elsewhere": 1},
        life_insurance=100_000,
        beneficiaries_confirmed=[],
    )
    if on_file is not None:
        facts = with_facts(facts, beneficiary_on_file=on_file)
    found = self_directed(facts, "confirm_beneficiaries")
    assert (found.applies, found.completed, found.reconfirm) == (applies, completed, False)
    assert row(facts, "confirm_beneficiaries").completed is False  # advised: confirms them all


@pytest.mark.parametrize(
    ("task_id", "fact", "answer"),
    [
        ("confirm_income", "income", {"Salary": 60_000}),
        ("list_accounts", "other_accounts", {"Savings": 2_000}),
        ("list_accounts", "other_accounts", {}),  # they told us they have none
    ],
)
def test_one_answer_finishes_a_question_for_a_year(
    task_id: str, fact: str, answer: dict[str, float]
) -> None:
    assert self_directed(make_facts(), task_id).completed is False
    answered = self_directed(make_facts(**{fact: answer}), task_id)
    assert (answered.applies, answered.completed) == (True, True)
    old = make_facts(as_of=date(2025, 11, 1), **{fact: answer})
    assert self_directed(old, task_id).completed is False
    assert row(make_facts(**{fact: answer}), task_id).completed is None  # advised: needs the rest


def test_old_plans_are_unknown_until_we_are_told_about_decisions() -> None:
    facts = make_facts(old_workplace_plans=["a"])
    assert self_directed(facts, "decide_old_workplace_plans").completed is None
