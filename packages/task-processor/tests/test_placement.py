"""Which journey a customer is on, and how sure we are."""

import json
from datetime import date
from typing import Any

import pytest
from processor_helpers import TABLE, TODAY, example, make_facts, with_facts, without
from task_processor.facts import ClientFacts
from task_processor.processor import Channel, missing_for_journey, process, to_json

# Single, aged 45, with every foundation in place and 22 years until they retire.
STEADY: dict[str, Any] = {
    "birth_date": date(1981, 3, 1),
    "retired": False,
    "has_partner": False,
    "retirement_age_goal": 67,
    "debts": {},
    "behind_on_payments": False,
    "take_home_pay": 60_000,
    "essential_spending": 30_000,
    "optional_spending": 10_000,
    "cash_reserve": 20_000,
    "emergency_savings_goal": 15_000,
}
CARD = {"Card": {"balance": 5_000, "rate_pct": 24}}


def placed(facts: ClientFacts, channel: Channel = Channel.ADVISED) -> tuple[str, bool]:
    made = process(TABLE, facts, "c1", channel)
    return made.journey, made.journey_certain


def person(**changes: Any) -> ClientFacts:
    return make_facts(**{**STEADY, **changes})


@pytest.mark.parametrize("channel", Channel)
@pytest.mark.parametrize(
    ("changes", "journey"),
    [
        ({}, "save_enough_for_retirement"),
        ({"behind_on_payments": True}, "back_on_track"),
        ({"optional_spending": 40_000}, "back_on_track"),
        ({"debts": CARD}, "pay_off_expensive_debt"),
        ({"cash_reserve": 500}, "build_a_safety_net"),
        ({"retired": True}, "make_the_money_last"),
        ({"retirement_age_goal": 50}, "get_ready_to_retire"),
        # The first one that fits wins.
        ({"behind_on_payments": True, "debts": CARD, "cash_reserve": 0}, "back_on_track"),
        ({"debts": CARD, "cash_reserve": 0}, "pay_off_expensive_debt"),
        ({"debts": CARD, "retired": True}, "pay_off_expensive_debt"),
        ({"cash_reserve": 0, "retirement_age_goal": 50}, "get_ready_to_retire"),
    ],
)
def test_the_first_situation_that_fits(
    changes: dict[str, Any], journey: str, channel: Channel
) -> None:
    assert placed(person(**changes), channel) == (journey, True)


def test_retiring_soon_means_within_five_years() -> None:
    # They turn 50 on March 1, 2031, and five years from today is November 15, 2031.
    assert placed(person(retirement_age_goal=50))[0] == "get_ready_to_retire"
    assert placed(person(retirement_age_goal=51))[0] == "save_enough_for_retirement"


@pytest.mark.parametrize(
    ("born", "expected"),
    [
        (date(1951, 3, 1), ("make_the_money_last", False)),
        (date(1961, 11, 15), ("make_the_money_last", False)),  # 65 today
        (date(1961, 11, 16), ("get_ready_to_retire", False)),
        (date(1966, 11, 15), ("get_ready_to_retire", False)),  # 60 today
        (date(1966, 11, 16), ("save_enough_for_retirement", True)),
    ],
)
def test_age_is_a_guess_when_we_do_not_know_if_they_retired(
    born: date, expected: tuple[str, bool]
) -> None:
    facts = without(person(birth_date=born), "retired", "retirement_age_goal", "take_home_pay")
    # Whether they overspend depends on being retired, so settle that first.
    facts = with_facts(facts, take_home_pay=60_000)
    assert placed(facts) == expected


def test_someone_still_working_at_70_is_not_treated_as_retired() -> None:
    facts = without(person(birth_date=date(1956, 3, 1)), "retirement_age_goal")
    assert placed(facts) == ("get_ready_to_retire", False)


def test_a_known_problem_is_certain_even_when_later_facts_are_missing() -> None:
    assert placed(make_facts(behind_on_payments=True, debts=CARD)) == ("back_on_track", True)


def test_an_unknown_problem_makes_a_later_journey_a_guess() -> None:
    facts = without(person(), "debts")
    assert placed(facts) == ("save_enough_for_retirement", False)
    assert missing_for_journey(TABLE, facts) == {"debts"}


def test_someone_we_know_nothing_about_gets_the_last_journey_as_a_guess() -> None:
    assert placed(make_facts()) == ("save_enough_for_retirement", False)
    assert "birth_date" in missing_for_journey(TABLE, make_facts())


def test_nothing_is_missing_when_we_are_sure() -> None:
    assert missing_for_journey(TABLE, person()) == frozenset()
    # Age already rules out the retirement journeys, so their goal doesn't matter yet.
    assert missing_for_journey(TABLE, without(person(), "retirement_age_goal")) == frozenset()


@pytest.mark.parametrize("channel", Channel)
def test_one_partner_short_on_savings_is_a_guess_for_a_couple(channel: Channel) -> None:
    facts = person(has_partner=True, cash_reserve=0)
    assert placed(facts, channel) == ("build_a_safety_net", False)
    assert missing_for_journey(TABLE, facts, channel) == frozenset()
    # With no goal on file we use three months of essentials, so the goal isn't what's missing.
    no_goal = without(facts, "emergency_savings_goal")
    assert placed(no_goal, channel) == ("build_a_safety_net", False)
    assert missing_for_journey(TABLE, no_goal, channel) == frozenset()
    # The same goes for someone who may have a partner. Here, the answer would settle it.
    maybe = without(facts, "has_partner")
    assert placed(maybe, channel) == ("build_a_safety_net", False)
    assert missing_for_journey(TABLE, maybe, channel) == {"has_partner"}


@pytest.mark.parametrize("channel", Channel)
def test_an_earlier_journey_still_comes_before_that_guess(channel: Channel) -> None:
    couple = {"has_partner": True, "cash_reserve": 0}
    assert placed(person(**couple, debts=CARD), channel)[0] == "pay_off_expensive_debt"
    assert placed(person(**couple, retirement_age_goal=50), channel)[0] == "get_ready_to_retire"


@pytest.mark.parametrize("channel", Channel)
def test_one_partner_spending_more_than_their_own_pay_does_not_move_a_couple(channel: Channel) -> None:
    # The other partner's pay may cover it, and "Get back on track" would hide every other step.
    facts = person(has_partner=True, optional_spending=40_000)
    assert placed(facts, channel) == ("save_enough_for_retirement", False)


def test_an_advisor_can_settle_a_couples_journey() -> None:
    facts = person(has_partner=True)
    assert placed(facts) == ("save_enough_for_retirement", False)
    confirmed = {"balance_spending": TODAY, "build_emergency_savings": TODAY}
    assert placed(with_facts(facts, advisor_confirmed=confirmed)) == (
        "save_enough_for_retirement",
        True,
    )


@pytest.mark.parametrize(
    ("name", "journey", "certain"),
    [
        ("starter_age_32", "pay_off_expensive_debt", 1),
        ("self_directed_age_75", "make_the_money_last", 0),
    ],
)
def test_the_task_list_carries_the_journey(name: str, journey: str, certain: int) -> None:
    made = json.loads(to_json(process(TABLE, example(name), "c1", Channel.SELF_DIRECTED)))
    assert (made["journey"], made["journey_certain"]) == (journey, certain)
