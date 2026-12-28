import pytest
from processor_helpers import example, make_facts, row, with_facts
from task_processor import rules
from task_processor.calculations import with_calculations


def test_saving_the_target_reaches_the_goal() -> None:
    facts = with_calculations(example("starter_age_32"))
    target = facts.value("target_savings_pct")
    assert target is not None

    years = 34.76  # from 2026-11-15 to age 67 on 2061-08-19
    growth = 1 + rules.REAL_RETURN_PCT / 100
    balance = 14_000.0
    for _ in range(34):
        balance = balance * growth + 68_000 * target / 100
    balance = balance * growth ** (years - 34) + 68_000 * target / 100 * (years - 34)
    yearly_income = balance * rules.WITHDRAWAL_RATE_PCT / 100
    assert yearly_income == pytest.approx(45_000 - 24_000, rel=0.01)


def test_target_is_zero_when_savings_are_already_enough() -> None:
    facts = with_facts(example("starter_age_32"), retirement_accounts={"401(k)": 5_000_000})
    assert with_calculations(facts).value("target_savings_pct") == 0


def test_goal_out_of_reach_is_left_for_an_advisor() -> None:
    facts = with_facts(example("starter_age_32"), retirement_age_goal=33)
    gap = row(facts, "calculate_savings_gap")
    assert (gap.completed, gap.advisor) == (False, True)


def test_life_insurance_replaces_income_and_clears_debt() -> None:
    facts = with_calculations(example("starter_age_32"))
    assert facts.value("life_insurance_need") == 68_000 * 10 + 7_500 + 18_000


def test_income_gap() -> None:
    retired = with_calculations(example("retiree_age_74"))
    assert retired.value("income_gap") == 48_000 + 15_000 - 31_000 - 14_000
    not_yet = with_calculations(example("starter_age_32"))
    assert not_yet.value("income_gap") == 45_000 - 24_000


def test_nothing_is_calculated_for_couples_or_from_missing_facts() -> None:
    couple = with_calculations(with_facts(example("starter_age_32"), has_partner=True))
    empty = with_calculations(make_facts(has_partner=False))
    for name in ("target_savings_pct", "life_insurance_need", "income_gap"):
        assert couple.value(name) is None
        assert empty.value(name) is None
