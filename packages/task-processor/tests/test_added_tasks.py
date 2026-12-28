from datetime import date
from typing import Any

import pytest
from processor_helpers import TABLE, make_facts, row
from task_processor.processor import process

WORKER = {"retired": False, "has_earned_income": True}


@pytest.mark.parametrize(
    ("task_id", "facts", "applies", "completed"),
    [
        ("get_health_coverage", {"birth_date": date(1990, 1, 1), "health_coverage": "none"}, True, False),
        ("get_health_coverage", {"birth_date": date(1990, 1, 1), "health_coverage": "other"}, True, True),
        ("get_health_coverage", {"birth_date": date(1950, 1, 1), "health_coverage": "none"}, False, None),
        ("check_benefits", {"income": {"job": 39_999}, "children_birth_dates": {}}, True, None),
        ("check_benefits", {"income": {"job": 40_000}, "children_birth_dates": {}}, False, None),
        ("check_benefits", {"income": {"job": 49_999}, "children_birth_dates": {"A": date(2020, 1, 1)}}, True, None),
        ("check_benefits", {"income": {"job": 49_999}, "children_birth_dates": {"A": date(2000, 1, 1)}}, False, None),
        ("open_retirement_account", {**WORKER, "has_workplace_plan": True}, False, None),
        ("open_retirement_account", {**WORKER, "has_workplace_plan": False, "retirement_accounts": {},
                                     "old_workplace_plans": []}, True, False),
        ("open_retirement_account", {**WORKER, "has_workplace_plan": False, "retirement_accounts": {"Old": 1},
                                     "old_workplace_plans": ["Old"]}, True, False),
        ("open_retirement_account", {**WORKER, "has_workplace_plan": False, "retirement_accounts": {"IRA": 1},
                                     "old_workplace_plans": []}, True, True),
        ("reduce_single_stock", {"largest_stock_pct": 0}, False, None),
        ("reduce_single_stock", {"largest_stock_pct": 10}, True, True),
        ("reduce_single_stock", {"largest_stock_pct": 11}, True, False),
        ("choose_student_loan_plan", {"has_student_loans": True}, True, None),
        ("choose_student_loan_plan", {"has_student_loans": False}, False, None),
        ("review_estate_documents", {"estate_documents_dated": date(2021, 11, 16)}, True, True),
        ("review_estate_documents", {"estate_documents_dated": date(2021, 11, 15)}, True, False),
    ],
)  # fmt: skip
def test_who_it_is_for_and_when_it_is_completed(
    task_id: str, facts: dict[str, Any], applies: bool, completed: bool | None
) -> None:
    result = row(make_facts(has_partner=False, **facts), task_id)
    assert (result.applies, result.completed) == (applies, completed)


def test_no_deadline_until_we_know_a_task_is_for_the_client() -> None:
    assert {item.due for item in process(TABLE, make_facts(), "client-1").rows} == {None}


@pytest.mark.parametrize(
    ("today", "paid_through", "completed", "due"),
    [
        (date(2026, 11, 30), date(2026, 9, 15), True, None),  # 46 days before January 15
        (date(2026, 12, 1), date(2026, 9, 15), False, date(2027, 1, 15)),
        (date(2026, 12, 1), date(2027, 1, 15), True, None),
        (date(2026, 11, 15), date(2026, 6, 15), False, date(2026, 9, 15)),  # missed one
        (date(2026, 11, 15), None, None, date(2027, 1, 15)),  # don't know, so ask
        (date(2026, 9, 15), None, None, date(2026, 9, 15)),  # due today
    ],
)
def test_estimated_taxes(
    today: date, paid_through: date | None, completed: bool | None, due: date | None
) -> None:
    paid = {} if paid_through is None else {"estimated_tax_paid_through": paid_through}
    result = row(make_facts(today, income_without_withholding=True, **paid), "pay_estimated_taxes")
    assert (result.completed, result.due) == (completed, due)


@pytest.mark.parametrize(
    ("facts", "applies"),
    [
        ({"birth_date": date(1994, 1, 1)}, False),  # 32, coverage unknown
        ({"birth_date": date(1994, 1, 1), "health_coverage": "medicare"}, True),  # disability
        ({"birth_date": date(1951, 1, 1)}, None),
        ({"birth_date": date(1951, 1, 1), "health_coverage": "medicare"}, True),
        ({}, None),
    ],
)
def test_medicare_review_is_not_raised_with_younger_clients(
    facts: dict[str, Any], applies: bool | None
) -> None:
    assert row(make_facts(**facts), "review_medicare_plan").applies is applies
