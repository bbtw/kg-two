"""missing_facts names what stopped us from answering, and nothing else."""

from datetime import date
from typing import Any

import pytest
from processor_helpers import TABLE, TODAY, make_facts
from task_processor.processor import HAS_FALLBACK, Channel, missing_facts, process

WORKER: dict[str, Any] = {
    "birth_date": date(1980, 6, 1), "retired": False, "has_partner": False,
    "children_birth_dates": {}, "family_changes": {}, "others_rely_on_income": False,
    "income": {"job": 90_000}, "has_earned_income": True, "social_security_claimed": False,
    "take_home_pay": 60_000, "essential_spending": 30_000, "optional_spending": 10_000,
    "retirement_accounts": {"401(k)": 50_000}, "other_accounts": {}, "cash_reserve": 1_000,
    "has_pretax_accounts": True, "old_workplace_plans": [], "has_workplace_plan": True,
    "match_offered": True, "match_limit_pct": 6, "contribution_pct": 3, "total_savings_pct": 5,
    "debts": {}, "behind_on_payments": False, "has_student_loans": False, "life_insurance": 0,
    "retirement_age_goal": 67, "retirement_spending_goal": 50_000,
    "social_security_estimate": 20_000, "pension_estimate": 0, "automatic_increase_on": False,
    "catch_up_set_up": False, "stock_pct": 60, "stock_min_pct": 50, "stock_max_pct": 70,
    "beneficiary_on_file": {"401(k)": False}, "social_security_eligible": True,
    "social_security_claim_date": date(2047, 6, 1), "emergency_savings_goal": 9_000,
}  # fmt: skip
RETIREE = WORKER | {
    "birth_date": date(1955, 6, 1), "retired": True, "has_earned_income": False,
    "has_workplace_plan": False, "match_offered": False, "cash_reserve_target": 20_000,
}  # fmt: skip


def answers(person: dict[str, Any]) -> dict[str, tuple[bool | None, bool | None]]:
    rows = process(TABLE, make_facts(**person), "c1", Channel.SELF_DIRECTED).rows
    return {row.task: (row.applies, row.completed) for row in rows}


def is_unknown(answer: tuple[bool | None, bool | None]) -> bool:
    applies, completed = answer
    return applies is None or (applies and completed is None)


@pytest.mark.parametrize("person", [WORKER, RETIREE], ids=["worker", "retiree"])
@pytest.mark.parametrize("name", sorted(WORKER))
def test_taking_one_fact_away_names_that_fact(person: dict[str, Any], name: str) -> None:
    before = answers(person)
    without = {key: value for key, value in person.items() if key != name}
    after = answers(without)
    missing = missing_facts(TABLE, make_facts(**without), Channel.SELF_DIRECTED)
    assert missing.keys() == {task for task, answer in after.items() if is_unknown(answer)}
    newly_unknown = {t for t in after if is_unknown(after[t]) and not is_unknown(before[t])}
    if name in HAS_FALLBACK:
        asks = {"set_emergency_savings_goal"} if name == "emergency_savings_goal" else set()
        assert newly_unknown == asks
        assert all(missing[task] == {name} for task in asks)
    for task in newly_unknown:
        assert name in missing[task], task
        assert not (missing[task] - {name}) & person.keys(), task  # the rest really are missing


def test_a_calculated_number_is_traced_to_the_facts_behind_it() -> None:
    person = {k: v for k, v in WORKER.items() if k not in ("retirement_age_goal", "income")}
    missing = missing_facts(TABLE, make_facts(**person), Channel.SELF_DIRECTED)
    assert missing["raise_retirement_savings"] == {"retirement_age_goal", "income"}


def test_a_couples_number_is_not_blamed_on_a_missing_fact() -> None:
    couple = make_facts(**WORKER | {"has_partner": True})
    missing = missing_facts(TABLE, couple, Channel.SELF_DIRECTED)
    assert missing["raise_retirement_savings"] == frozenset()


def test_only_specialist_tasks_wait_for_a_specialist() -> None:
    missing = missing_facts(TABLE, make_facts(), Channel.SELF_DIRECTED)
    specialists = {task.id for task in TABLE.definitions if task.specialist}
    assert {task for task, names in missing.items() if "specialist_answers" in names} == specialists


def test_looking_for_missing_facts_does_not_change_the_answers() -> None:
    facts = make_facts(**WORKER)
    before = process(TABLE, facts, "c1", Channel.SELF_DIRECTED)
    missing_facts(TABLE, facts, Channel.SELF_DIRECTED)
    assert facts.today == TODAY and process(TABLE, facts, "c1", Channel.SELF_DIRECTED) == before
