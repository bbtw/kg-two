"""docs/try-a-customer.html matches the apps, and the reasons it gives are the real ones."""

import sys
from collections import defaultdict

import pytest
from helpers import DEFINITION_TABLE, ROOT, TASKS

sys.path.insert(0, str(ROOT / "scripts"))
from build_try_a_customer import (
    CONTROLS,
    DECIDED_BY,
    NOT_ASKED,
    PAGE,
    STARTS,
    Option,
    Result,
    build,
    choices,
    facts_for,
    run,
)
from journey_engine.journeys import pick
from journey_engine.task_list import parse_task_list
from task_processor.processor import Channel, process, to_json

RESULTS = {
    tuple(option.id for option in chosen): run(facts_for(chosen), TASKS, DEFINITION_TABLE)
    for chosen in choices()
}
JOURNEYS = [journey.id for journey in TASKS.journeys]


def options(ids: tuple[str, ...]) -> tuple[Option, ...]:
    return tuple(
        next(option for option in control.options if option.id == wanted)
        for control, wanted in zip(CONTROLS, ids, strict=True)
    )


def test_the_page_is_up_to_date() -> None:
    assert PAGE.read_text() == build(), "run: uv run python scripts/build_try_a_customer.py"


def test_every_journey_can_be_reached() -> None:
    assert {result.task_list.journey for result in RESULTS.values()} == set(JOURNEYS)
    assert DECIDED_BY.keys() == set(JOURNEYS)


@pytest.mark.parametrize("journey", JOURNEYS)
def test_a_situation_depends_only_on_the_facts_shown_beside_it(journey: str) -> None:
    number = JOURNEYS.index(journey)
    # Who they are always counts, because some questions aren't asked of everyone.
    shown = [i for i, control in enumerate(CONTROLS) if control.id in ("who", *DECIDED_BY[journey])]
    verdicts = defaultdict(set)
    for ids, result in RESULTS.items():
        if number < len(result.verdicts):
            verdicts[tuple(ids[i] for i in shown)].add(result.verdicts[number])
    assert verdicts
    assert all(len(found) == 1 for found in verdicts.values())


def test_a_question_that_is_not_asked_changes_nothing() -> None:
    names = [control.id for control in CONTROLS]
    for ids, result in RESULTS.items():
        for hidden in NOT_ASKED.get(ids[0], ()):
            place = names.index(hidden)
            usual = (*ids[:place], CONTROLS[place].options[0].id, *ids[place + 1 :])
            assert result == RESULTS[usual]


def test_a_guess_always_says_what_would_settle_it() -> None:
    names = [control.id for control in CONTROLS]
    for ids, result in RESULTS.items():
        assert bool(result.missing) is not result.certain
        assert ("unknown" in result.verdicts or "guess" in result.verdicts) is not result.certain
        for control in result.missing:
            answer = ids[names.index(control)]
            assert answer.startswith("un"), f"{control} is already {answer}"


def test_customers_with_an_advisor_get_the_same_journey_and_steps() -> None:
    for ids, result in RESULTS.items():
        facts = facts_for(options(ids))
        made = parse_task_list(to_json(process(DEFINITION_TABLE, facts, "made-up", Channel.ADVISED)))
        picked = pick(TASKS, made, facts.today)
        assert (picked.journey.id, picked.certain, picked.next) == (
            result.task_list.journey,
            result.certain,
            result.steps,
        )


def test_it_tells_the_same_story_as_the_overview() -> None:
    def first(card: str, savings: str, match: str) -> tuple[str, str]:
        result: Result = RESULTS["working_32", "current", "within", card, savings, match]
        return result.task_list.journey, result.steps[0].task

    assert first("owes", "short", "part") == ("pay_off_expensive_debt", "maximize_employer_match")
    assert first("owes", "short", "full") == ("pay_off_expensive_debt", "pay_high_interest_debt")
    assert first("none", "short", "full") == ("build_a_safety_net", "build_emergency_savings")
    assert first("none", "enough", "full") == ("save_enough_for_retirement", "raise_retirement_savings")


@pytest.mark.parametrize("ids", [ids for _, ids in STARTS], ids=[name for name, _ in STARTS])
def test_every_starting_customer_is_one_the_page_can_show(ids: tuple[str, ...]) -> None:
    assert RESULTS[ids].steps
