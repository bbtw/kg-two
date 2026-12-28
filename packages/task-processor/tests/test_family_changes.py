"""Tasks that were completed have to reopen when a client's family changes."""

from datetime import date
from typing import Any

import pytest
from processor_helpers import TABLE, TODAY, example, make_facts, row, with_facts
from task_processor.processor import process

SIGNED = {
    "will_signed": True,
    "guardians_named": True,
    "power_of_attorney_signed": True,
    "health_care_wishes_signed": True,
    "beneficiaries_confirmed": ["401(k)"],
}
FAMILY_TASKS = [
    "sign_will",
    "name_guardians",
    "sign_power_of_attorney",
    "sign_health_care_wishes",
    "confirm_beneficiaries",
]
CHILD = {"children_birth_dates": {"Child 1": date(2020, 1, 1)}}


def completed(signed_on: date, changes: dict[str, date]) -> set[bool | None]:
    facts = with_facts(example("saver_age_45"), **CHILD, family_changes=changes)
    facts = with_facts(facts, as_of=signed_on, **SIGNED)
    return {row(facts, task_id).completed for task_id in FAMILY_TASKS}


def test_family_change_reopens_estate_tasks_as_a_question() -> None:
    signed = date(2024, 5, 1)
    assert completed(signed, {}) == {True}
    assert completed(signed, {"divorce": date(2023, 1, 1)}) == {True}
    assert completed(signed, {"divorce": date(2026, 8, 20)}) == {None}
    assert completed(signed, {"marriage": date(2020, 1, 1), "new_child": date(2026, 8, 20)}) == {None}


def test_answering_after_the_change_completes_them_again() -> None:
    assert completed(date(2026, 9, 1), {"divorce": date(2026, 8, 20)}) == {True}


def test_no_stays_no_after_a_family_change() -> None:
    facts = make_facts(as_of=date(2024, 1, 1), will_signed=False)
    facts = with_facts(facts, family_changes={"divorce": date(2026, 1, 1)})
    assert row(facts, "sign_will").completed is False


def test_household_is_asked_every_year_but_birth_date_is_not() -> None:
    household: dict[str, Any] = {
        "retired": False, "has_partner": False, "others_rely_on_income": False,
        "children_birth_dates": {}, "family_changes": {},
    }  # fmt: skip
    old_birth_date = make_facts(as_of=date(2015, 1, 1), birth_date=date(1980, 1, 1))
    current = with_facts(old_birth_date, as_of=date(2025, 11, 16), **household)
    stale = with_facts(old_birth_date, as_of=date(2025, 11, 15), **household)
    assert row(current, "confirm_household").completed is True
    assert row(stale, "confirm_household").completed is False


def test_confirming_the_same_household_again_reopens_nothing() -> None:
    facts = with_facts(example("saver_age_45"), as_of=date(2024, 5, 1), **SIGNED)
    again = with_facts(facts, as_of=TODAY, has_partner=False, family_changes={})
    assert row(again, "sign_will").completed is True


# --- New child ---


@pytest.mark.parametrize(
    ("born", "applies", "due"),
    [
        (date(2026, 11, 1), True, date(2026, 12, 1)),
        (date(2026, 9, 16), True, date(2026, 10, 16)),  # 60 days ago: late, but still possible
        (date(2026, 9, 15), True, None),  # too late for this window
        (date(2025, 11, 15), False, None),
    ],
)
def test_new_child_coverage(born: date, applies: bool, due: date | None) -> None:
    facts = make_facts(family_changes={"new_child": born})
    result = row(facts, "cover_new_child")
    assert (result.applies, result.due) == (applies, due)


def test_coverage_for_an_earlier_child_does_not_count() -> None:
    facts = make_facts(as_of=date(2023, 1, 1), child_coverage_added=True)
    facts = with_facts(facts, family_changes={"new_child": date(2026, 11, 1)})
    assert row(facts, "cover_new_child").completed is None


# --- Loss of a partner ---


def test_survivor_benefits() -> None:
    def for_death(day: date) -> bool | None:
        return row(make_facts(family_changes={"death_of_partner": day}), "claim_survivor_benefits").applies

    assert for_death(date(2024, 11, 16)) is True
    assert for_death(date(2024, 11, 15)) is False


# --- Asking again soon ---


def reconfirm(answered: date | None, changed: date, value: bool = True) -> bool:
    answers = {} if answered is None else {"power_of_attorney_signed": value}
    facts = make_facts(as_of=answered, **answers)
    return row(with_facts(facts, family_changes={"divorce": changed}), "sign_power_of_attorney").reconfirm


def test_a_family_change_asks_again_until_the_client_answers() -> None:
    assert reconfirm(date(2024, 5, 1), date(2026, 8, 20)) is True
    assert reconfirm(date(2010, 5, 1), date(2015, 8, 20)) is True  # old, but never settled
    assert reconfirm(date(2026, 9, 1), date(2026, 8, 20)) is False
    assert reconfirm(date(2024, 5, 1), date(2026, 8, 20), value=False) is False  # still a plain no


def test_a_question_never_answered_is_urgent_only_after_a_recent_change() -> None:
    assert reconfirm(None, date(2026, 8, 20)) is True
    assert reconfirm(None, date(1990, 6, 1)) is False


def test_an_account_opened_later_does_not_hide_an_old_beneficiary() -> None:
    facts = with_facts(example("saver_age_45"), as_of=date(2024, 5, 1), beneficiaries_confirmed=["401(k)"])
    facts = with_facts(facts, retirement_accounts={"401(k)": 1, "New IRA": 1}, family_changes={"divorce": date(2026, 8, 20)})
    assert row(facts, "confirm_beneficiaries").reconfirm is True


def test_nothing_is_asked_again_without_a_family_change() -> None:
    assert not any(item.reconfirm for item in process(TABLE, example("saver_age_45"), "client-1").rows)
