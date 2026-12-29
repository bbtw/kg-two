from datetime import date
from typing import Any

import pytest
from processor_helpers import example, make_facts, row, with_facts
from task_processor import checks
from task_processor.facts import add_months


def test_unknown_is_not_the_same_as_no() -> None:
    assert checks.employer_match_captured(make_facts()) is None
    assert checks.employer_match_captured(make_facts(contribution_pct=3, match_limit_pct=6)) is False
    assert checks.employer_match_captured(make_facts(contribution_pct=6, match_limit_pct=6)) is True


@pytest.mark.parametrize(
    ("as_of", "expected"), [(date(2025, 11, 16), True), (date(2025, 11, 15), False)]
)
def test_facts_expire_at_twelve_months(as_of: date, expected: bool) -> None:
    facts = make_facts(
        as_of=as_of,
        income={"salary": 1},
        has_earned_income=True,
        income_without_withholding=False,
    )
    assert checks.income_current(facts) is expected


def test_yearly_facts_reopen_in_january() -> None:
    def current(today: date) -> bool | None:
        facts = make_facts(today, as_of=date(2026, 12, 30), withdrawal_plan="IRA first")
        return checks.on_file(facts, ["withdrawal_plan"], None, yearly=True)

    assert current(date(2026, 12, 31)) is True
    assert current(date(2027, 1, 1)) is False


@pytest.mark.parametrize(
    ("debts", "applies", "paid"),
    [
        ({}, False, True),
        ({"Mortgage": {"balance": 300000, "rate_pct": 7}}, False, True),
        ({"Card": {"balance": 0, "rate_pct": 24}}, True, True),
        ({"Card": {"balance": 1, "rate_pct": 10}}, True, False),
    ],
)
def test_high_interest_debt(
    debts: dict[str, dict[str, float]], applies: bool, paid: bool
) -> None:
    facts = make_facts(debts=debts)
    assert checks.has_high_interest_debt(facts) is applies
    assert checks.high_interest_debt_paid(facts) is paid


@pytest.mark.parametrize(
    ("born", "known", "expected"),
    [
        (date(1956, 11, 16), {}, True),  # 69 today
        (date(1956, 11, 15), {}, False),  # 70 today, so they have probably claimed
        (date(1956, 11, 15), {"social_security_claimed": False}, True),
        (date(1956, 11, 15), {"has_partner": True}, True),  # their partner may not have
        (date(1966, 11, 16), {}, False),  # 59 today
    ],
)
def test_social_security_is_assumed_claimed_from_70(
    born: date, known: dict[str, bool], expected: bool
) -> None:
    assert checks.can_plan_social_security(make_facts(birth_date=born, **known)) is expected


def test_social_security_plan_reopens_after_its_date_passes() -> None:
    waiting = make_facts(social_security_claimed=False, social_security_claim_date=date(2027, 1, 1))
    passed = make_facts(social_security_claimed=False, social_security_claim_date=date(2026, 1, 1))
    assert checks.social_security_decided(waiting) is True
    assert checks.social_security_decided(passed) is False


def test_beneficiaries_cover_accounts_and_life_insurance() -> None:
    facts = make_facts(
        retirement_accounts={"IRA": 1}, life_insurance=100, beneficiaries_confirmed=["IRA"]
    )
    assert checks.beneficiaries_all_confirmed(facts) is False


def test_catch_up_starts_the_year_a_client_turns_50() -> None:
    def can(born: date) -> bool | None:
        return checks.can_catch_up(
            make_facts(
                birth_date=born,
                retired=False,
                has_earned_income=True,
                total_savings_pct=5,
                target_savings_pct=10,
            )
        )

    assert can(date(1976, 12, 31)) is True
    assert can(date(1977, 1, 1)) is False


# --- Required withdrawals ---


@pytest.mark.parametrize(
    ("birth_year", "year", "first", "yearly"),
    [
        (1953, 2025, False, False),  # turns 73 in 2026
        (1953, 2026, True, False),
        (1953, 2027, True, True),  # the first could wait until April 1, so two can be open
        (1953, 2028, False, True),
        (1959, 2032, True, False),  # turns 73
        (1960, 2034, False, False),  # turns 75 in 2035
        (1960, 2035, True, False),
    ],
)
def test_required_withdrawals_start_at_the_right_age(
    birth_year: int, year: int, first: bool, yearly: bool
) -> None:
    for today in (date(year, 1, 1), date(year, 12, 31)):
        facts = make_facts(today, birth_date=date(birth_year, 6, 1), has_pretax_accounts=True)
        assert checks.has_first_required_withdrawal(facts) is first
        assert checks.has_yearly_required_withdrawal(facts) is yearly


def test_the_two_withdrawals_have_their_own_deadlines() -> None:
    facts = make_facts(date(2027, 2, 1), birth_date=date(1953, 6, 1), has_pretax_accounts=True)
    assert row(facts, "take_first_rmd").due == date(2027, 4, 1)
    assert row(facts, "take_rmd").due == date(2027, 12, 31)


@pytest.mark.parametrize("task_id", ["take_first_rmd", "take_rmd"])
def test_no_withdrawal_is_required_without_the_right_accounts(task_id: str) -> None:
    facts = make_facts(birth_date=date(1950, 6, 1), has_pretax_accounts=False)
    assert row(facts, task_id).applies is False
    assert row(make_facts(birth_date=date(1950, 6, 1)), "take_rmd").applies is None


# --- Emergency savings ---


@pytest.mark.parametrize(
    ("facts", "completed"),
    [
        ({"emergency_savings_goal": 5_000, "cash_reserve": 5_000}, True),
        ({"emergency_savings_goal": 5_000, "cash_reserve": 4_999}, False),
        ({"emergency_savings_goal": 5_000}, None),
        ({"emergency_savings_goal": 5_000, "cash_reserve": 5_000, "essential_spending": 36_000}, True),
        ({"cash_reserve": 9_000, "essential_spending": 36_000}, True),  # no goal: three months
        ({"cash_reserve": 8_999, "essential_spending": 36_000}, False),
        ({"cash_reserve": 9_000}, None),
    ],
)
def test_emergency_savings_are_judged_by_the_clients_own_goal(
    facts: dict[str, Any], completed: bool | None
) -> None:
    found = row(make_facts(has_partner=False, **facts), "build_emergency_savings")
    assert found.completed is completed


# --- Joining a plan at work ---


@pytest.mark.parametrize(
    ("facts", "applies", "completed"),
    [
        ({"has_workplace_plan": True, "contribution_pct": 0}, True, False),
        ({"has_workplace_plan": True, "contribution_pct": 1}, True, True),
        ({"has_workplace_plan": True}, True, None),
        ({"match_offered": True, "contribution_pct": 0}, True, False),  # a match means a plan
        ({"has_workplace_plan": False, "match_offered": False}, False, None),
        ({"contribution_pct": 0}, None, False),
        ({"has_workplace_plan": True, "has_earned_income": False}, False, None),
    ],
)
def test_joining_a_plan_is_for_people_who_have_one_and_put_in_nothing(
    facts: dict[str, Any], applies: bool | None, completed: bool | None
) -> None:
    found = row(make_facts(**{"has_earned_income": True, **facts}), "join_workplace_plan")
    assert (found.applies, found.completed) == (applies, completed)


# --- Retirement savings strategy ---


@pytest.mark.parametrize(
    ("facts", "applies"),
    [
        ({"has_earned_income": True, "has_partner": False}, None),  # income limits may rule it out
        ({"has_earned_income": False, "has_partner": True}, None),  # a partner's income may count
        ({"has_earned_income": False, "has_partner": False}, False),
        ({"has_earned_income": False}, None),
    ],
)
def test_we_never_say_someone_can_use_an_ira(facts: dict[str, Any], applies: bool | None) -> None:
    assert row(make_facts(**facts), "make_ira_contribution").applies is applies


def test_the_ira_cutoff_is_never_a_deadline() -> None:
    answer = {"applies": True, "completed": False, "due": date(2027, 4, 15)}
    found = row(make_facts(specialist_answers={"make_ira_contribution": answer}), "make_ira_contribution")
    assert (found.applies, found.completed, found.due) == (True, False, None)


@pytest.mark.parametrize(
    ("changes", "applies", "completed"),
    [
        ({}, True, False),
        ({"automatic_increase_on": True}, True, True),
        ({"contribution_pct": 0}, False, None),  # joining the plan comes first
        ({"total_savings_pct": 50}, False, None),  # already at the target
        ({"has_workplace_plan": False, "match_offered": False}, False, None),
    ],
)
def test_automatic_increases_are_for_plan_members_below_their_target(
    changes: dict[str, Any], applies: bool, completed: bool | None
) -> None:
    facts = with_facts(example("starter_age_32"), **{"automatic_increase_on": False, **changes})
    found = row(facts, "turn_on_automatic_increases")
    assert (found.applies, found.completed) == (applies, completed)


# --- Tasks that were split in two ---


def test_each_estimate_is_its_own_task() -> None:
    facts = make_facts(retired=False, social_security_estimate=20_000)
    assert row(facts, "get_social_security_estimate").completed is True
    assert row(facts, "get_pension_estimate").completed is None
    assert row(with_facts(facts, pension_estimate=0), "get_pension_estimate").completed is True


def test_choosing_a_mix_and_going_back_to_it_are_separate() -> None:
    facts = make_facts(retired=False, retirement_accounts={"IRA": 1}, stock_min_pct=50, stock_max_pct=70)
    assert row(facts, "choose_investment_mix").completed is True
    assert row(facts, "rebalance_investments").completed is None
    assert row(with_facts(facts, stock_pct=85), "rebalance_investments").completed is False
    assert row(with_facts(facts, stock_pct=60), "rebalance_investments").completed is True


# --- Medicare ---


@pytest.mark.parametrize(
    ("birth_date", "today", "expected"),
    [
        (date(1961, 9, 20), date(2026, 5, 31), None),  # opens June 1
        (date(1961, 9, 20), date(2026, 6, 1), date(2026, 12, 31)),
        (date(1961, 9, 20), date(2027, 1, 1), None),
        (date(1961, 9, 1), date(2026, 6, 1), date(2026, 11, 30)),  # born on the 1st
    ],
)
def test_medicare_window(birth_date: date, today: date, expected: date | None) -> None:
    assert checks.medicare_deadline(make_facts(today, birth_date=birth_date)) == expected


@pytest.mark.parametrize(
    ("today", "applies"),
    [(date(2026, 10, 14), False), (date(2026, 10, 15), True), (date(2026, 12, 8), False)],
)
def test_medicare_plan_review_only_shows_during_its_window(today: date, applies: bool) -> None:
    assert checks.can_review_medicare(make_facts(today, health_coverage="medicare")) is applies


def test_add_months_stays_inside_short_months() -> None:
    assert add_months(date(2026, 1, 31), 1) == date(2026, 2, 28)
    assert add_months(date(2026, 1, 31), -2) == date(2025, 11, 30)
