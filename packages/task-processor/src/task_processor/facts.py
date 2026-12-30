"""The one set of client facts that every task reads."""

import json
from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

# Every fact the processor understands. Amounts are yearly. Percentages are of
# gross pay, such as 6 for 6%.
FACT_TYPES: dict[str, type] = {
    # Household
    "birth_date": date,
    "retired": bool,
    "has_partner": bool,
    "others_rely_on_income": bool,
    "children_birth_dates": dict,  # label -> date
    "family_changes": dict,  # kind -> date of the most recent one, empty if none
    # Income and spending
    "income": dict,  # source -> amount
    "has_earned_income": bool,
    "social_security_claimed": bool,
    "income_without_withholding": bool,  # such as self-employment
    "take_home_pay": float,  # after tax and payroll deductions
    "essential_spending": float,
    "optional_spending": float,
    # Accounts and workplace plan
    "retirement_accounts": dict,  # account -> balance
    "other_accounts": dict,  # account -> balance
    "cash_reserve": float,  # cash set aside for emergencies
    "emergency_savings_goal": float,  # in dollars
    "emergency_savings_kept_apart": bool,  # in an account they don't spend from
    "emergency_saving_automatic": bool,  # a set amount moves in by itself
    "has_pretax_accounts": bool,  # such as a traditional IRA or 401(k)
    "has_taxable_investments": bool,
    "has_inherited_accounts": bool,  # an inherited IRA or 401(k)
    "largest_stock_pct": float,  # share of investments in one company, 0 if none
    "old_workplace_plans": list,  # account names
    "has_workplace_plan": bool,
    "match_offered": bool,
    "match_limit_pct": float,  # contribution needed to get the full match
    "contribution_pct": float,  # client's own contribution to the workplace plan
    "total_savings_pct": float,  # all saving for retirement, employer match included
    # Debts
    "debts": dict,  # name -> {"balance": amount carried, "rate_pct": yearly rate}
    "behind_on_payments": bool,
    "looked_for_lower_rate": bool,
    "debt_payoff_monthly": float,  # paid each month above the minimums, on high-interest debt
    "debt_payment_automatic": bool,  # that payment goes out by itself
    "has_student_loans": bool,
    "student_loan_plan": str,
    "benefits_check": str,
    # Insurance and health coverage
    "health_coverage": str,
    "hsa_eligible": bool,
    "life_insurance": float,  # 0 if none
    "disability_coverage_pct": float,  # share of pay, 0 if none
    "has_home_or_car": bool,
    # Saving for retirement
    "retirement_age_goal": float,
    "retirement_spending_goal": float,
    "social_security_estimate": float,  # 0 if none
    "pension_estimate": float,  # 0 if none
    "savings_accounts_choice": str,  # such as "plan at work, then Roth IRA"
    "pretax_or_roth": str,
    "automatic_increase_on": bool,  # the plan contribution goes up by itself each year
    "catch_up_set_up": bool,
    "stock_pct": float,
    "stock_min_pct": float,
    "stock_max_pct": float,
    "old_plan_decisions": dict,  # account -> decision
    "hsa_contributing": bool,
    # Protection and estate
    "home_car_review": str,
    "liability_decision": str,
    "will_signed": bool,
    "guardians_named": bool,
    "power_of_attorney_signed": bool,
    "health_care_wishes_signed": bool,
    "trust_decision": str,
    "beneficiaries_confirmed": list,  # account names, and "Life insurance"
    "beneficiary_on_file": dict,  # account held with us -> true or false
    "estate_documents_dated": date,  # when they were last signed or reviewed
    "survivor_benefits_claimed": bool,
    "child_coverage_added": bool,
    # Getting ready to retire
    "early_retirement_health_plan": str,
    "social_security_eligible": bool,
    "social_security_claim_date": date,  # planned date
    "pension_to_start": bool,
    "pension_payout_choice": str,
    "retirement_budget_test": str,
    # Living in retirement
    "medicare_plan_review": str,
    "withdrawal_plan": str,
    "money_lasts": bool,  # result of the latest test
    "cash_reserve_target": float,
    "long_term_care_decision": str,
    "survivor_plan": str,
    # Taxes and education
    "withholding_review": str,
    # The due date of the last payment made. For someone who just started owing
    # them, the last due date before that.
    "estimated_tax_paid_through": date,
    "roth_conversion_decision": str,
    "gains_review": str,
    "plans_education_help": bool,
    "education_goal_amount": float,
    "education_start_year": float,
    "education_saving_started": bool,
    # From other engines: task id -> {"applies": true, "completed": false, "due": "2026-12-31"}.
    # Any of the three can be null. Only for tasks marked specialist in tasks.yaml.
    "specialist_answers": dict,
    # Decisions about tasks: task id -> date
    "advisor_confirmed": dict,  # household tasks settled using both partners' facts
    "declined": dict,  # tasks the client chose not to do
    "marked_done": dict,  # tasks the client tapped "I've done this" on
    # Worked out by the processor, never supplied
    "target_savings_pct": float,
    "life_insurance_need": float,
    "income_gap": float,
}

CALCULATED_FACTS = {"target_savings_pct", "life_insurance_need", "income_gap"}
DATES_BY_NAME = {"children_birth_dates", "family_changes", "advisor_confirmed", "declined", "marked_done"}
FAMILY_CHANGES = {"marriage", "divorce", "new_child", "death_of_partner", "other"}
FACT_CHOICES: dict[str, set[str]] = {
    # "employer" means coverage from current work, the client's or a spouse's.
    # COBRA, retiree, and marketplace plans are "other", because they don't
    # replace Medicare.
    "health_coverage": {"medicare", "employer", "other", "none"},
}


class FactError(ValueError):
    """A client fact is misspelled, incomplete, or the wrong type."""


@dataclass(frozen=True)
class Fact:
    value: Any
    as_of: date  # when it was last confirmed, not when the data was copied
    source: str
    changed_on: date | None = None  # when it last changed in a way that matters

    @property
    def last_change(self) -> date:
        """The date it changed, or was confirmed if we don't track changes."""
        return self.changed_on or self.as_of


@dataclass(frozen=True)
class ClientFacts:
    facts: dict[str, Fact]
    today: date

    def get(self, name: str) -> Fact | None:
        """Return a fact with its date and source, or None if we don't have it."""
        if name not in FACT_TYPES:
            raise FactError(f"Unknown fact: {name}")
        return self.facts.get(name)

    def value(self, name: str) -> Any | None:
        """Return a fact's value, or None if we don't have it."""
        fact = self.get(name)
        return None if fact is None else fact.value


def add_months(day: date, months: int) -> date:
    """Move a date by whole months, staying inside short months."""
    year, month_index = divmod(day.year * 12 + day.month - 1 + months, 12)
    month = month_index + 1
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def load_facts(path: Path, today: date) -> ClientFacts:
    """Read a client's facts from a JSON file."""
    return parse_facts(json.loads(path.read_text()), today)


def parse_facts(raw: dict[str, dict[str, Any]], today: date) -> ClientFacts:
    """Check a client's facts: each one's value, the date it was confirmed, and its source."""
    return ClientFacts({name: _parse(name, item) for name, item in raw.items()}, today)


def _parse(name: str, item: dict[str, Any]) -> Fact:
    if name not in FACT_TYPES:
        raise FactError(f"Unknown fact: {name}")
    if name in CALCULATED_FACTS:
        raise FactError(f"{name} is calculated by the processor, so it can't be supplied")
    missing = {"value", "as_of", "source"} - item.keys()
    if missing:
        raise FactError(f"{name} is missing {', '.join(sorted(missing))}")

    value = item["value"]
    expected = FACT_TYPES[name]
    as_of = _parse_date(name, item["as_of"])
    changed_on = _parse_date(name, item["changed_on"]) if "changed_on" in item else None
    if expected is date:
        value = _parse_date(name, value)
    if not (_is_number(value) if expected is float else isinstance(value, expected)):
        raise FactError(f"{name} should be {expected.__name__}, got {value!r}")
    if name in FACT_CHOICES and value not in FACT_CHOICES[name]:
        raise FactError(f"{name} should be one of {sorted(FACT_CHOICES[name])}, got {value!r}")
    if name in DATES_BY_NAME:
        value = {key: _parse_date(f"{name}: {key}", day) for key, day in value.items()}
    if name == "family_changes" and (unknown := value.keys() - FAMILY_CHANGES):
        raise FactError(f"family_changes has unknown kinds: {', '.join(sorted(unknown))}")
    if name == "debts":
        _check_debts(value)
    if name == "specialist_answers":
        value = {task: _parse_answer(task, answer) for task, answer in value.items()}
    if name == "beneficiary_on_file":
        for account, answer in value.items():
            if not isinstance(answer, bool):
                raise FactError(f"beneficiary_on_file: {account} should be true or false")
    return Fact(value, as_of, item["source"], changed_on)


def _parse_answer(task: str, answer: Any) -> dict[str, Any]:
    if not isinstance(answer, dict) or answer.keys() != {"applies", "completed", "due"}:
        raise FactError(f"specialist_answers: {task} needs applies, completed, and due")
    for name in ("applies", "completed"):
        if answer[name] is not None and not isinstance(answer[name], bool):
            raise FactError(f"specialist_answers: {task}: {name} should be true, false, or null")
    due = answer["due"]
    return answer | {"due": due and _parse_date(f"specialist_answers: {task}", due)}


def _parse_date(name: str, text: Any) -> date:
    try:
        return date.fromisoformat(text)
    except (TypeError, ValueError) as error:
        raise FactError(f"{name} has a bad date: {error}") from error


def _is_number(value: object) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _check_debts(debts: dict[str, Any]) -> None:
    for name, debt in debts.items():
        if not isinstance(debt, dict) or not all(
            _is_number(debt.get(field)) for field in ("balance", "rate_pct")
        ):
            raise FactError(f"debts: {name} needs a balance and a rate_pct")
