"""Made-up clients, taken from no facts at all to nothing left to do."""

import random
from datetime import date
from typing import Any

import pytest
from helpers import DEFINITIONS, TODAY, make_facts, place, with_facts
from task_processor.definitions import Scope
from task_processor.facts import ClientFacts

HOUSEHOLD_TASKS = {task.id for task in DEFINITIONS.values() if task.scope is Scope.HOUSEHOLD}


def random_person(rng: random.Random) -> dict[str, Any]:
    """Every fact about a made-up client, before any planning is done."""
    working = rng.random() < 0.6
    children = {"Child 1": date(rng.randint(2000, 2025), 3, 9)} if rng.random() < 0.5 else {}
    birth_year = rng.randint(1945, 2004)
    return {
        "birth_date": date(birth_year, rng.randint(1, 12), rng.randint(1, 28)),
        "retired": not working if rng.random() < 0.9 else False,
        "has_partner": rng.random() < 0.5,
        "others_rely_on_income": rng.random() < 0.5,
        "children_birth_dates": children,
        "family_changes": rng.choice(
            [
                {},
                {"divorce": date(2026, 8, 1)},
                {"new_child": date(2026, 10, 20)},
                {"death_of_partner": date(2025, 12, 1), "new_child": date(2020, 1, 1)},
            ]
        ),
        "income": {"all": rng.choice([0, 40_000, 150_000])},
        "has_earned_income": working,
        "income_without_withholding": rng.random() < 0.3,
        "social_security_claimed": birth_year < 1960,
        "take_home_pay": 30_000,
        "essential_spending": 40_000,
        "optional_spending": 10_000,
        "retirement_accounts": rng.choice([{}, {"IRA": 300_000}, {"IRA": 1_500_000}]),
        "other_accounts": {"Savings": 5_000},
        "cash_reserve": 0,
        "has_pretax_accounts": rng.random() < 0.7,
        "has_taxable_investments": rng.random() < 0.5,
        "old_workplace_plans": rng.choice([[], ["Old plan"]]),
        "has_inherited_accounts": rng.random() < 0.2,
        "largest_stock_pct": rng.choice([0, 5, 60]),
        "has_workplace_plan": rng.random() < 0.6,
        "match_offered": working and rng.random() < 0.6,
        "match_limit_pct": 6,
        "contribution_pct": 0,
        "total_savings_pct": 0,
        "debts": rng.choice([{}, {"Card": {"balance": 5_000, "rate_pct": 25}}]),
        "behind_on_payments": rng.random() < 0.3,
        "has_student_loans": rng.random() < 0.3,
        "health_coverage": rng.choice(["medicare", "employer", "other", "none"]),
        "hsa_eligible": rng.random() < 0.5,
        "life_insurance": 0,
        "disability_coverage_pct": 0,
        "has_home_or_car": rng.random() < 0.8,
        "retirement_age_goal": rng.choice([60, 67, 75]),
        "retirement_spending_goal": 50_000,
        "social_security_estimate": 20_000,
        "pension_estimate": rng.choice([0, 12_000]),
        "social_security_eligible": True,
        "pension_to_start": rng.random() < 0.3,
        "plans_education_help": rng.random() < 0.5,
        "beneficiary_on_file": rng.choice([{}, {"IRA": True}, {"IRA": False, "Roth IRA": True}]),
    }


FINISHED: dict[str, dict[str, Any]] = {
    "catch_up_payments": {"behind_on_payments": False},
    "balance_spending": {"take_home_pay": 50_000},
    "save_small_cushion": {"cash_reserve": 500},
    "set_debt_payoff_amount": {"debt_payoff_monthly": 300},
    "set_emergency_savings_goal": {"emergency_savings_goal": 10_000},
    "save_one_month": {"cash_reserve": 3_500},
    "pay_high_interest_debt": {"debts": {"Card": {"balance": 0, "rate_pct": 25}}},
    "build_emergency_savings": {"cash_reserve": 10_000},
    "join_workplace_plan": {"contribution_pct": 1},
    "maximize_employer_match": {"contribution_pct": 6},
    "raise_retirement_savings": {"total_savings_pct": 1_000},
    "choose_investment_mix": {"stock_min_pct": 50, "stock_max_pct": 70},
    "rebalance_investments": {"stock_pct": 60},
    "set_cash_reserve_and_mix": {
        "cash_reserve": 60_000, "cash_reserve_target": 50_000,
        "stock_pct": 60, "stock_min_pct": 50, "stock_max_pct": 70,
    },
    "decide_old_workplace_plans": {"old_plan_decisions": {"Old plan": "roll over"}},
    "close_life_insurance_gap": {"life_insurance": 10_000_000},
    "close_disability_gap": {"disability_coverage_pct": 60},
    "name_guardians": {"will_signed": True, "guardians_named": True},
    "confirm_beneficiaries": {"beneficiaries_confirmed": ["IRA", "New IRA", "Life insurance"]},
    "open_retirement_account": {"retirement_accounts": {"New IRA": 100}},
    "get_health_coverage": {"health_coverage": "other"},
    "reduce_single_stock": {"largest_stock_pct": 5},
    "review_estate_documents": {"estate_documents_dated": TODAY},
    "pay_estimated_taxes": {"estimated_tax_paid_through": date(2027, 1, 15)},
    "decide_social_security": {"social_security_claimed": True},
    "sign_up_for_medicare": {"health_coverage": "medicare"},
}  # fmt: skip


def do_task(facts: ClientFacts, task_id: str, person: dict[str, Any]) -> ClientFacts:
    """Answer a question, or finish the task if the answer is already on file."""
    task = DEFINITIONS[task_id]
    if task.specialist:
        done = {task_id: {"applies": True, "completed": True, "due": None}}
        return with_facts(
            facts, specialist_answers={**(facts.value("specialist_answers") or {}), **done}
        )
    answers = {name: person[name] for name in task.records if name in person}
    if any(facts.get(name) is None for name in answers):
        return with_facts(facts, **answers)
    default = {name: True if name in BOOLS else "done" for name in task.records}
    default |= {"education_goal_amount": 1.0, "education_start_year": 2030.0}
    chosen = {name: value for name, value in default.items() if name in task.records}
    return with_facts(facts, **(FINISHED.get(task_id) or {**chosen, **answers}))


BOOLS = {
    "automatic_increase_on", "catch_up_set_up", "hsa_contributing", "will_signed", "guardians_named", "money_lasts",
    "power_of_attorney_signed", "health_care_wishes_signed", "education_saving_started",
    "survivor_benefits_claimed", "child_coverage_added", "looked_for_lower_rate", "debt_payment_automatic",
    "emergency_savings_kept_apart", "emergency_saving_automatic",
}  # fmt: skip


@pytest.mark.parametrize("seed", range(300))
def test_no_client_gets_stuck(seed: int) -> None:
    person = random_person(random.Random(seed))
    facts = make_facts()
    for _ in range(150):
        task_list, found = place(facts)
        if person["has_partner"] and facts.get("has_partner"):
            assert not HOUSEHOLD_TASKS & {step.task for step in found.for_client}
        # They answer what we ask, then do the first thing we suggest. Their advisor does the same.
        asked = [step for step in found.questions if not step.advisor]
        if to_do := [*asked, *found.for_client]:
            facts = do_task(facts, to_do[0].task, person)
        elif found.for_advisor:
            task_id = found.for_advisor[0].task
            if not person["has_partner"]:
                assert DEFINITIONS[task_id].calculates  # facts that don't add up, so an advisor looks
                return
            done = facts.value("advisor_confirmed") or {}
            facts = with_facts(facts, advisor_confirmed={**done, task_id: TODAY})
        else:
            assert found.number is None
            assert all(row.applies is False or row.completed for row in task_list.rows.values())
            return
    else:
        pytest.fail(f"still busy: {[step.task for step in (*found.for_client, *found.for_advisor)]}")
