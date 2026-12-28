"""Numbers the processor works out from the facts, so nobody has to supply them.

These are simple planning estimates that use the assumptions in rules.py.
They cover clients without a partner. For couples, an advisor does this work,
because one partner's facts would give a wrong answer.
"""

from collections.abc import Callable
from dataclasses import replace
from datetime import date

from task_processor import rules
from task_processor.facts import ClientFacts, Fact, add_months


def with_calculations(facts: ClientFacts) -> ClientFacts:
    """Add every number we have enough facts to work out."""
    if facts.value("has_partner") is not False:
        return facts
    results = {name: calculate(facts) for name, calculate in CALCULATIONS.items()}
    calculated = {
        name: Fact(value, facts.today, "calculated")
        for name, value in results.items()
        if value is not None
    }
    return replace(facts, facts={**facts.facts, **calculated})


def _target_savings_pct(facts: ClientFacts) -> float | None:
    """Share of pay to save each year, in today's money, to reach the goal.

    None if the goal is out of reach, so that an advisor looks at it.
    """
    birth_date: date | None = facts.value("birth_date")
    goal_age: float | None = facts.value("retirement_age_goal")
    income: dict[str, float] | None = facts.value("income")
    accounts: dict[str, float] | None = facts.value("retirement_accounts")
    yearly_need = _need_after_benefits(facts)
    if birth_date is None or goal_age is None or accounts is None or yearly_need is None:
        return None
    if not income or sum(income.values()) <= 0:
        return None

    retirement_date = add_months(birth_date, int(goal_age * 12))
    years = max(1.0, (retirement_date - facts.today).days / 365.25)
    rate = rules.REAL_RETURN_PCT / 100
    growth: float = (1 + rate) ** years
    savings_needed = yearly_need / (rules.WITHDRAWAL_RATE_PCT / 100)
    shortfall = max(0.0, savings_needed - sum(accounts.values()) * growth)
    yearly_saving = shortfall * rate / (growth - 1)
    target = round(yearly_saving / sum(income.values()) * 100, 1)
    return target if target <= rules.REALISTIC_SAVINGS_PCT else None


def _life_insurance_need(facts: ClientFacts) -> float | None:
    """Years of income to replace, plus debts to pay off."""
    income: dict[str, float] | None = facts.value("income")
    debts: dict[str, dict[str, float]] | None = facts.value("debts")
    if income is None or debts is None:
        return None
    owed = sum(debt["balance"] for debt in debts.values())
    return sum(income.values()) * rules.LIFE_INSURANCE_INCOME_YEARS + owed


def _income_gap(facts: ClientFacts) -> float | None:
    """What savings must cover each year, before tax."""
    if not facts.value("retired"):
        return _need_after_benefits(facts)
    income: dict[str, float] | None = facts.value("income")
    essential: float | None = facts.value("essential_spending")
    optional: float | None = facts.value("optional_spending")
    if income is None or essential is None or optional is None:
        return None
    return max(0.0, essential + optional - sum(income.values()))


def _need_after_benefits(facts: ClientFacts) -> float | None:
    spending: float | None = facts.value("retirement_spending_goal")
    social_security: float | None = facts.value("social_security_estimate")
    pension: float | None = facts.value("pension_estimate")
    if spending is None or social_security is None or pension is None:
        return None
    return max(0.0, spending - social_security - pension)


CALCULATIONS: dict[str, Callable[[ClientFacts], float | None]] = {
    "target_savings_pct": _target_savings_pct,
    "life_insurance_need": _life_insurance_need,
    "income_gap": _income_gap,
}
