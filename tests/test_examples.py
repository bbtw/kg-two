"""The example clients, and a few changes to them, checked from file to next step."""

from datetime import date

import pytest
from helpers import TASKS, TODAY, example, make_facts, place, with_facts
from journey_engine.ladder import Step
from task_processor.facts import ClientFacts
from task_processor.processor import Channel


def first(facts: ClientFacts, channel: Channel = Channel.ADVISED) -> str:
    return place(facts, channel)[1].next[0].task


def names(steps: tuple[Step, ...]) -> list[str]:
    return [step.task for step in steps]


@pytest.mark.parametrize("channel", Channel)
def test_starter_path_follows_from_the_facts(channel: Channel) -> None:
    def first_open(facts: ClientFacts) -> str:
        return next(step.task for step in place(facts, channel)[1].next if step.is_open)

    facts = example("starter_age_32")
    path = [first_open(facts)]
    for change in (
        {"contribution_pct": 5, "total_savings_pct": 7.5},
        {"debts": {"Credit card": {"balance": 0, "rate_pct": 24}}},
        {"cash_reserve": 3_500},
        {"cash_reserve": 9000},
    ):
        facts = with_facts(facts, **change)
        path.append(first_open(facts))
    assert path == [
        "maximize_employer_match",
        "pay_high_interest_debt",
        "save_one_month",
        "build_emergency_savings",
        "raise_retirement_savings",
    ]


def test_small_steps_drop_off_one_at_a_time() -> None:
    facts = with_facts(example("starter_age_32"), contribution_pct=5, total_savings_pct=7.5)
    changes: tuple[dict[str, object], ...] = (
        {"looked_for_lower_rate": True},
        {"debt_payoff_monthly": 300},
        {"debt_payment_automatic": True},
        {"debts": {}},
        {"emergency_savings_kept_apart": True},
        {"emergency_saving_automatic": True},
        {"cash_reserve": 3_500},
        {"cash_reserve": 9_000},
    )
    path = [(place(facts)[1].number, first(facts))]
    for change in changes:
        facts = with_facts(facts, **change)
        path.append((place(facts)[1].number, first(facts)))
    assert path[:-1] == [
        (6, "look_for_lower_rate"),
        (6, "set_debt_payoff_amount"),
        (6, "automate_debt_payment"),
        (6, "pay_high_interest_debt"),
        (7, "choose_emergency_savings_account"),  # their goal is already on file
        (7, "automate_emergency_savings"),
        (7, "save_one_month"),
        (7, "build_emergency_savings"),
    ]
    assert path[-1][0] not in (6, 7)


def test_retiree_deadline_comes_first() -> None:
    _, found = place(example("retiree_age_74"))
    assert names(found.next)[:2] == ["take_rmd", "set_withdrawal_plan"]
    assert found.next[0].due == date(2026, 12, 31)


def test_couple_is_split_between_client_and_advisor() -> None:
    _, found = place(example("couple_age_58"))
    assert "sign_will" in names(found.for_client)
    assert "build_emergency_savings" in names(found.for_advisor)
    assert not set(names(found.for_client)) & set(names(found.for_advisor))


@pytest.mark.parametrize("channel", Channel)
def test_someone_we_know_nothing_about_gets_no_firm_claims(channel: Channel) -> None:
    _, found = place(make_facts(), channel)
    assert (found.number, found.next) == (None, ())
    assert found.meanwhile and not any(step.is_open for step in found.meanwhile)
    everything = [task.id for task in TASKS.tasks if TASKS.areas[task.area].intake]
    asked = ["confirm_income", "list_accounts"] if channel is Channel.SELF_DIRECTED else everything
    assert sorted(names(found.questions)) == sorted(asked)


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
    assert first(at_74) == "take_rmd"
    assert first(at_65) == "sign_up_for_medicare"


def test_a_savings_target_out_of_reach_goes_to_their_advisor() -> None:
    facts = with_facts(example("saver_age_45"), retirement_age_goal=50, retirement_spending_goal=200_000, social_security_estimate=0, pension_estimate=0)
    _, found = place(facts)
    assert "calculate_savings_gap" in names(found.for_advisor)
    assert "raise_retirement_savings" not in names(found.for_client)


def test_divorced_and_self_employed() -> None:
    _, found = place(example("divorced_age_41"))
    assert found.next[0].task == "pay_estimated_taxes"  # the September payment was missed
    assert found.next[0].due is not None and found.next[0].due < TODAY
    assert found.meanwhile[0].task == "confirm_beneficiaries"  # the divorce put it in doubt


@pytest.mark.parametrize("match", [True, False, None])
def test_joining_the_plan_beats_paying_debt_only_when_there_is_a_match(match: bool | None) -> None:
    facts = with_facts(
        example("starter_age_32"), cash_reserve=3000, contribution_pct=0, total_savings_pct=0, match_offered=match
    )
    if match is None:
        facts = ClientFacts({k: v for k, v in facts.facts.items() if k != "match_offered"}, TODAY)
    _, found = place(facts, Channel.SELF_DIRECTED)
    if match:
        assert (found.number, names(found.next)) == (5, ["join_workplace_plan", "maximize_employer_match"])
        return
    assert (found.number, names(found.next)[-1]) == (6, "pay_high_interest_debt")
    assert "join_workplace_plan" not in names(found.next)
    # Once the debt and savings are done, it's the first way to save.
    _, later = place(with_facts(facts, debts={}, cash_reserve=9000), Channel.SELF_DIRECTED)
    assert (later.number, later.next[0].task) == (12, "join_workplace_plan")


def test_a_finished_task_is_gone_on_the_next_visit() -> None:
    done = {"take_rmd": {"applies": True, "completed": True, "due": None}}
    facts = with_facts(example("self_directed_age_75"), specialist_answers=done)
    assert first(facts, Channel.SELF_DIRECTED) == "confirm_beneficiaries"
    _, found = place(with_facts(facts, beneficiary_on_file={"IRA": True}), Channel.SELF_DIRECTED)
    assert not {"take_rmd", "confirm_beneficiaries"} & set(names((*found.next, *found.meanwhile)))


def test_saver_whose_savings_and_debts_we_cannot_see() -> None:
    hidden = {
        "cash_reserve", "other_accounts", "debts", "behind_on_payments", "has_student_loans",
        "take_home_pay", "essential_spending", "optional_spending",
    }  # fmt: skip
    facts = example("starter_age_32").facts
    assert hidden <= facts.keys()
    known = {name: fact for name, fact in facts.items() if name not in hidden}
    _, found = place(ClientFacts(known, TODAY), Channel.SELF_DIRECTED)
    assert [(step.task, step.is_open) for step in found.next] == [("maximize_employer_match", True)]
    assert not any(step.is_open for step in found.meanwhile)


def test_first_phase_has_no_life_events_or_health_care() -> None:
    first_phase = [
        task.id
        for task in TASKS.tasks
        if task.phase == 1 and not TASKS.areas[task.area].intake and not task.calculates
    ]
    assert len(first_phase) == 39
    words = ("medicare", "health", "hsa", "care", "child", "survivor_benefits", "guardian", "will")
    assert [task for task in first_phase if any(word in task.split("_") for word in words)] == []
