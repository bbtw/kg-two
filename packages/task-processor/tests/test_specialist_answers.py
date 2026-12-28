"""Some tasks are too complicated to judge here, so another engine answers for them."""

from datetime import date, timedelta
from typing import Any

import pytest
from processor_helpers import TABLE, TODAY, make_facts, row, with_facts
from task_processor.facts import ClientFacts, FactError
from task_processor.processor import Channel, process

RETIRED = {"birth_date": date(1951, 3, 1), "has_pretax_accounts": True}
YEAR_END = date(2026, 12, 31)


def answered(
    applies: bool | None, completed: bool | None, due: date | None, as_of: date = TODAY
) -> ClientFacts:
    answer = {"take_rmd": {"applies": applies, "completed": completed, "due": due}}
    return with_facts(make_facts(**RETIRED), as_of=as_of, specialist_answers=answer)


def result(facts: ClientFacts) -> tuple[Any, ...]:
    found = row(facts, "take_rmd")
    return found.applies, found.completed, found.due


def test_the_answer_is_passed_on_as_given() -> None:
    assert result(answered(True, False, date(2027, 4, 1))) == (True, False, date(2027, 4, 1))
    assert result(answered(True, True, YEAR_END)) == (True, True, None)
    assert result(answered(False, None, None)) == (False, None, None)
    assert result(answered(None, None, None)) == (None, None, None)


def test_without_an_answer_it_is_unknown_with_a_deadline_based_on_age() -> None:
    assert result(make_facts(**RETIRED)) == (True, None, YEAR_END)


@pytest.mark.parametrize(("days_old", "is_used"), [(0, True), (1, True), (2, False), (-1, False)])
def test_an_old_answer_is_ignored(days_old: int, is_used: bool) -> None:
    facts = answered(True, True, None, as_of=TODAY - timedelta(days=days_old))
    assert (result(facts)[1] is True) == is_used


@pytest.mark.parametrize("channel", list(Channel))
def test_both_channels_use_it(channel: Channel) -> None:
    rows = process(TABLE, answered(True, False, YEAR_END), "c1", channel).rows
    found = next(item for item in rows if item.task == "take_rmd")
    assert (found.completed, found.due) == (False, YEAR_END)


@pytest.mark.parametrize("task_id", ["sign_will", "take_rdm"])
def test_an_answer_for_any_other_task_is_refused(task_id: str) -> None:
    answer = {task_id: {"applies": True, "completed": True, "due": None}}
    with pytest.raises(FactError, match=f"not specialist tasks: {task_id}"):
        process(TABLE, make_facts(specialist_answers=answer), "c1")
