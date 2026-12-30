import json
from dataclasses import replace
from datetime import date, timedelta

import pytest
from processor_helpers import TABLE, TODAY, example, make_facts, row, with_facts, without
from task_processor.facts import ClientFacts, Fact
from task_processor.processor import _answer, process, to_json


def test_every_task_gets_a_row_even_with_no_facts() -> None:
    rows = process(TABLE, make_facts(), "client-1").rows
    assert [item.task for item in rows] == [task.id for task in TABLE.definitions]


def test_json_uses_1_0_and_null() -> None:
    raw = json.loads(to_json(process(TABLE, example("retiree_age_74"), "client-1")))
    rows = {item.pop("task"): item for item in raw["tasks"]}
    assert (raw["client"], raw["version"], raw["as_of"]) == ("client-1", TABLE.version, "2026-11-15")
    assert rows["confirm_income"] == {"applies": 1, "completed": 1, "advisor": 0, "reconfirm": 0, "due": None}
    assert rows["take_rmd"] == {"applies": 1, "completed": 0, "advisor": 0, "reconfirm": 0, "due": "2026-12-31"}
    assert rows["name_guardians"]["applies"] == 0
    assert rows["name_guardians"]["completed"] is None
    assert rows["plan_long_term_care"]["completed"] is None


def test_client_facts_are_not_in_the_list() -> None:
    text = to_json(process(TABLE, example("retiree_age_74"), "client-1"))
    for private in ("460000", "31000", "1952", "Brokerage"):
        assert private not in text


def test_deadline_is_dropped_once_completed() -> None:
    done = {"applies": True, "completed": True, "due": date(2026, 12, 31)}
    facts = with_facts(example("retiree_age_74"), specialist_answers={"take_rmd": done})
    assert (row(facts, "take_rmd").completed, row(facts, "take_rmd").due) == (True, None)


def test_declining_lasts_a_year_and_only_where_allowed() -> None:
    def declined(task_id: str, days_ago: int) -> bool | None:
        day = TODAY - timedelta(days=days_ago)
        facts = with_facts(example("retiree_age_74"), declined={task_id: day}, retired=False,
                           has_earned_income=True, disability_coverage_pct=0)  # fmt: skip
        return row(facts, task_id).completed

    assert declined("close_disability_gap", 300) is True
    assert declined("close_disability_gap", 400) is False
    assert declined("take_rmd", 0) is False


# --- Couples ---


def test_household_tasks_go_to_an_advisor_only_for_couples() -> None:
    single = example("starter_age_32")
    couple = with_facts(single, has_partner=True)
    assert row(single, "build_emergency_savings").advisor is False
    assert row(couple, "build_emergency_savings").advisor is True
    assert row(couple, "maximize_employer_match").advisor is False


def test_one_partners_facts_cannot_complete_a_household_task() -> None:
    rich = with_facts(example("starter_age_32"), cash_reserve=100_000)
    unknown = without(rich, "has_partner")
    assert row(rich, "build_emergency_savings").completed is True
    assert row(with_facts(rich, has_partner=True), "build_emergency_savings").completed is False
    assert row(unknown, "build_emergency_savings").completed is None


@pytest.mark.parametrize(("day", "expected"), [(date(2025, 11, 16), True), (date(2025, 11, 15), False)])
def test_confirmation_lasts_twelve_months(day: date, expected: bool) -> None:
    facts = make_facts(as_of=date(2025, 1, 1), birth_date=date(1980, 1, 1), has_partner=True)
    facts = with_facts(facts, advisor_confirmed={"confirm_spending": day})
    assert row(facts, "confirm_spending").completed is expected


def test_confirmation_reopens_when_something_it_builds_on_changes() -> None:
    day = date(2026, 10, 20)
    couple = with_facts(
        example("couple_age_58"),
        advisor_confirmed={"confirm_spending": day, "set_retirement_goal": day},
    )
    income = Fact({"salary": 90000}, TODAY, "test")
    refreshed = replace(income, changed_on=date(2026, 10, 1))  # confirmed again, not changed

    def with_income(fact: Fact) -> ClientFacts:
        return replace(couple, facts={**couple.facts, "income": fact})

    assert row(couple, "set_retirement_goal").completed is True
    assert row(with_income(income), "set_retirement_goal").completed is False
    assert row(with_income(refreshed), "set_retirement_goal").completed is True
    assert row(with_income(income), "confirm_spending").completed is True  # doesn't need income


# --- The table itself ---


class Recorder(ClientFacts):
    """Remembers which facts a check reads."""

    def get(self, name: str) -> Fact | None:
        SEEN.add(name)
        return super().get(name)


SEEN: set[str] = set()


def test_every_task_needs_the_facts_it_reads_to_decide_who_it_is_for() -> None:
    by_id = {task.id: task for task in TABLE.definitions}

    def upstream(task_id: str) -> set[str]:
        task = by_id[task_id]
        found = set(task.records) | ({task.calculates} if task.calculates else set())
        return found.union(*(upstream(TABLE.givers[need].id) for need in task.needs))

    names = ["starter_age_32", "divorced_age_41", "saver_age_45", "couple_age_58", "retiree_age_74"]
    clients = [example(name) for name in names]
    clients += [without(client, "retired", "retirement_age_goal") for client in clients]
    for task in TABLE.definitions:
        SEEN.clear()
        for client in clients:
            if task.applies_to:  # a small step takes its answer from the task it leads to
                _answer(task.applies_to, Recorder(client.facts, client.today))
        assert SEEN <= upstream(task.id), task.id
