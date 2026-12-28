"""The example clients, checked from file to final ranking."""

from datetime import date

from helpers import (
    advisor_ids,
    client_ids,
    example,
    make_facts,
    plan_for,
    result,
    status,
    with_facts,
)
from journey_engine.engine import Status


def test_starter_rows_are_sorted_as_described() -> None:
    facts = example("starter_age_32")
    expected = {
        "take_rmd": Status.SKIP,
        "confirm_income": Status.DONE,
        "build_emergency_savings": Status.READY,
        "maximize_employer_match": Status.READY,
        "pay_high_interest_debt": Status.READY,
        "list_insurance": Status.READY,
        "close_disability_gap": Status.WAITING,
        "raise_retirement_savings": Status.WAITING,
    }
    assert {task_id: status(facts, task_id) for task_id in expected} == expected
    assert result(facts, "close_disability_gap").waiting_for == ("insurance",)
    assert set(result(facts, "raise_retirement_savings").waiting_for) == {
        "no_high_interest_debt",
        "emergency_savings",
    }


def test_starter_path_follows_from_the_facts() -> None:
    facts = example("starter_age_32")
    debts = facts.value("debts")
    assert debts is not None
    path = [client_ids(plan_for(facts))[0]]
    changes: list[dict[str, object]] = [
        {"contribution_pct": 5, "total_savings_pct": 7.5},
        {
            "health_coverage": "employer",
            "hsa_eligible": False,
            "life_insurance": 0,
            "disability_coverage_pct": 0,
            "has_home_or_car": False,
        },
        {"debts": {**debts, "Credit card": {"balance": 0, "rate_pct": 24}}},
        {"cash_reserve": 9000},
    ]
    for change in changes:
        facts = with_facts(facts, **change)
        path.append(client_ids(plan_for(facts))[0])
    assert path == [
        "maximize_employer_match",
        "list_insurance",
        "pay_high_interest_debt",
        "build_emergency_savings",
        "raise_retirement_savings",
    ]


def test_saver_starts_with_the_match() -> None:
    assert client_ids(plan_for(example("saver_age_45")))[0] == "maximize_employer_match"


def test_retiree_deadline_comes_first() -> None:
    plan = plan_for(example("retiree_age_74"))
    assert client_ids(plan)[:2] == ["take_rmd", "set_withdrawal_plan"]
    assert plan.next_steps[0].due == date(2026, 12, 31)
    assert len(plan.next_steps) == 3


def test_couple_is_split_between_client_and_advisor() -> None:
    plan = plan_for(example("couple_age_58"))
    assert "sign_will" in client_ids(plan)
    assert "build_emergency_savings" in advisor_ids(plan)
    assert not set(client_ids(plan)) & set(advisor_ids(plan))


def test_a_new_client_is_only_asked_for_facts() -> None:
    plan = plan_for(make_facts())
    assert client_ids(plan) == [
        "confirm_household",
        "confirm_income",
        "list_accounts",
        "list_debts",
        "list_insurance",
    ]
    assert not plan.for_advisor


def test_working_client_is_still_reminded_about_age_deadlines() -> None:
    at_74 = with_facts(
        example("retiree_age_74"),
        retired=False,
        has_earned_income=True,
        has_workplace_plan=False,
        match_offered=False,
        contribution_pct=0,
        total_savings_pct=0,
        disability_coverage_pct=60,
    )
    at_65 = with_facts(
        at_74, birth_date=date(1961, 10, 5), health_coverage="other", specialist_answers={}
    )
    assert client_ids(plan_for(at_74))[0] == "take_rmd"
    assert client_ids(plan_for(at_65))[0] == "sign_up_for_medicare"


def test_divorced_and_self_employed() -> None:
    facts = example("divorced_age_41")
    ids = client_ids(plan_for(facts))
    assert ids[:6] == [
        "pay_estimated_taxes",  # the September payment was missed
        "confirm_beneficiaries",
        "sign_will",
        "name_guardians",
        "sign_power_of_attorney",
        "sign_health_care_wishes",
    ]
    assert "open_retirement_account" in ids
    assert "place_to_save" not in result(example("saver_age_45"), "raise_retirement_savings").waiting_for
    assert "place_to_save" in result(facts, "raise_retirement_savings").waiting_for
