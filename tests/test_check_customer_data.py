"""The customer data check counts correctly and never prints a customer's details."""

import json
import subprocess
import sys
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from helpers import ROOT, TODAY, make_facts
from journey_engine.task_list import parse_task_list
from journey_engine.tasks import load_tasks
from task_processor.definitions import load_definitions
from task_processor.processor import Channel, process, to_json

sys.path.insert(0, str(ROOT / "scripts"))
from check_customer_data import (
    Setup,
    Totals,
    _pool_small,
    add_customer,
    message_tasks,
    share,
    unsure_below,
)

TABLE = load_tasks(ROOT / "tasks.yaml")
ORDER = tuple(task.id for task in message_tasks(TABLE))
NO_BENEFICIARY = {"beneficiary_on_file": {"IRA": False}}
IN_DEBT = {"debts": {"Card": {"balance": 5_000, "rate_pct": 24}}}


def setup(*measurable: str) -> Setup:
    definitions = load_definitions(ROOT / "tasks.yaml")
    return Setup(TABLE, definitions, ORDER, frozenset(measurable), TODAY)


def count(*people: dict[str, Any], measurable: tuple[str, ...] = ()) -> Totals:
    totals = Totals()
    for person in people:
        add_customer(totals, make_facts(**person), setup(*measurable))
    return totals


def write(folder: Path, name: str, **values: Any) -> None:
    facts = {
        key: {"value": value, "as_of": TODAY.isoformat(), "source": "test"}
        for key, value in values.items()
    }
    (folder / f"{name}.json").write_text(json.dumps(facts))


def check(folder: Path, *options: str) -> subprocess.CompletedProcess[str]:
    script = ROOT / "scripts" / "check_customer_data.py"
    command = [sys.executable, str(script), str(folder), "--today", TODAY.isoformat(), *options]
    return subprocess.run(command, check=False, capture_output=True, text=True)


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    """120 customers with no beneficiary, and 80 we know nothing about."""
    customers = tmp_path / "customers"
    customers.mkdir()
    for number in range(120):
        write(customers, f"known-{number}", **NO_BENEFICIARY)
    for number in range(80):
        write(customers, f"unknown-{number}")
    return customers


def test_open_and_unsure_tasks_are_counted() -> None:
    totals = count(NO_BENEFICIARY, {"beneficiary_on_file": {"IRA": True}}, {})
    assert (totals.customers, totals.with_open) == (3, 1)
    assert totals.open["confirm_beneficiaries"] == 1
    assert totals.unknown["confirm_beneficiaries"] == 1  # done for one, unknown for the other


def test_only_important_tasks_we_can_see_finished_are_measurable() -> None:
    can_see = ("pay_high_interest_debt", "confirm_beneficiaries")
    assert count(IN_DEBT, NO_BENEFICIARY, measurable=can_see).with_measurable == 1
    assert count(IN_DEBT, measurable=("confirm_beneficiaries",)).with_measurable == 0


def test_what_everyone_is_reminded_of_doesnt_count_toward_the_live_test() -> None:
    answer = {"applies": True, "completed": False, "due": date(TODAY.year, 12, 31)}
    withdrawal = {"specialist_answers": {"take_rmd": answer}}
    behind = {"behind_on_payments": True}
    can_see = ("take_rmd", "catch_up_payments", "confirm_beneficiaries")
    totals = count(withdrawal, behind, NO_BENEFICIARY, measurable=can_see)
    assert totals.with_open == 3
    assert (totals.with_important, totals.with_measurable) == (0, 0)
    assert count(withdrawal | IN_DEBT).with_important == 1


def test_the_report_sizes_the_live_test(folder: Path) -> None:
    for number in range(40):
        write(folder, f"debt-{number}", **IN_DEBT)
    seen = "- One of those that we can see finished: "
    result = check(folder)
    assert "isn't a deadline or a missed payment: 40 (16.7%)" in result.stdout
    assert f"{seen}not counted (use --can-see-finished)" in result.stdout
    assert f"{seen}40 (16.7%)" in check(folder, "--can-see-finished", "pay_high_interest_debt").stdout
    assert f"{seen}0\n" in check(folder, "--can-see-finished", "confirm_beneficiaries").stdout


SAVER = {"has_partner": False, "essential_spending": 24_000.0, "behind_on_payments": False, "debts": {}}


@pytest.mark.parametrize(
    ("person", "counts"),
    [(SAVER | {"cash_reserve": 600.0}, (1, 0)),  # past the cushion, and under a month
     (SAVER | {"cash_reserve": 100.0}, (1, 1)),  # the cushion comes first in both card groups
     (SAVER | {"cash_reserve": 2_000.0}, (0, 0)),  # already has a month
     (SAVER | {"cash_reserve": 600.0, "behind_on_payments": True}, (0, 0)),  # something else first
     (SAVER | {"cash_reserve": 90_000.0}, (0, 0)),  # nothing left to save
     ({}, (1, 1))],  # we know nothing, so they could be in it
)  # fmt: skip
def test_who_could_be_in_the_journey_test(person: dict[str, Any], counts: tuple[int, int]) -> None:
    totals = count(person)
    assert (totals.in_journey, totals.in_journey_cushion) == counts


def test_the_report_sizes_the_journey_test(folder: Path) -> None:
    for number in range(50):
        write(folder, f"saver-{number}", **SAVER, cash_reserve=2_000)
    shown = check(folder).stdout
    assert "**If they all chose emergency savings, 200 (80.0%) could be in it.**" in shown
    assert "small cushion in both card groups: 200 (100.0%)" in shown


def test_facts_to_collect_leave_out_decisions_and_extra_facts() -> None:
    gaps = set(count({"retired": False, "has_earned_income": True, "has_partner": False}).gaps)
    assert frozenset({"beneficiary_on_file"}) in gaps
    assert frozenset({"debts"}) in gaps  # enough alone, so no pair with it is listed
    assert not any(gap > {"debts"} for gap in gaps)
    assert not any("pretax_or_roth" in gap for gap in gaps)  # could only show it is done


def test_nothing_to_collect_is_counted_for_customers_who_have_an_open_task() -> None:
    assert not count(NO_BENEFICIARY).gaps


def test_a_level_may_be_too_high_when_something_below_it_is_unanswered() -> None:
    unsure = count(NO_BENEFICIARY)  # level 9, and we know nothing about levels 1 to 8
    assert unsure.levels == {9: 1}
    assert unsure.maybe_too_high == 1
    assert unsure.lowest_unsure == {"catch_up_payments": 1}

    lowest = count({"behind_on_payments": True})  # nothing below it is left to answer
    assert lowest.levels == {2: 1}
    assert (lowest.maybe_too_high, lowest.lowest_unsure) == (0, {})


def test_answering_the_question_can_move_someone_down() -> None:
    assert count(NO_BENEFICIARY | {"behind_on_payments": True}).levels == {2: 1}
    answered = count(NO_BENEFICIARY | {"behind_on_payments": False})
    assert answered.levels == {9: 1}
    assert "catch_up_payments" not in answered.lowest_unsure


def test_small_steps_arent_counted_apart_from_the_task_they_lead_to() -> None:
    facts = make_facts(**NO_BENEFICIARY, cash_reserve=5_000)  # enough for a cushion, maybe not more
    made = process(load_definitions(ROOT / "tasks.yaml"), facts, "customer", Channel.SELF_DIRECTED)
    unsure = unsure_below(setup(), parse_task_list(to_json(made)).rows, 9)
    assert "build_emergency_savings" in unsure
    assert not {task.id for task in TABLE.tasks if task.toward} & set(unsure)


def test_customers_on_no_level_arent_called_too_high() -> None:
    totals = count({})
    assert (totals.levels, totals.maybe_too_high) == ({}, 0)


@pytest.mark.parametrize(
    ("levels", "rows"),
    [({2: 30, 5: 40}, [((2,), 30), ((5,), 40)]),
     ({2: 30, 5: 40, 9: 9}, [((5,), 40), ((2, 9), 39)]),  # or 9 could be worked out
     ({2: 30, 5: 6, 9: 7}, [((2,), 30), ((5, 9), 13)]),
     ({9: 3}, [((9,), 3)]),
     ({}, [])],
)  # fmt: skip
def test_small_levels_are_put_together(levels: dict[int, int], rows: list[Any]) -> None:
    assert _pool_small(Counter(levels)) == rows


def test_the_report_shows_levels(folder: Path) -> None:
    for number in range(9):
        write(folder, f"behind-{number}", behind_on_payments=True)
    shown = check(folder).stdout
    assert "**Customers on a level: 129 (61.7%).**" in shown
    assert "**May be too high: nearly all** of the customers on a level." in shown
    assert "| Catch up on missed payments | nearly all |" in shown
    assert "| Levels 2 and 9 together | 129 (61.7%) |" in shown


@pytest.mark.parametrize(
    ("number", "shown"),
    [(0, "0"), (9, "fewer than 10"), (10, "10 (5.0%)"), (190, "190 (95.0%)"), (191, "nearly all"),
     (200, "200 (100.0%)")],
)  # fmt: skip
def test_small_groups_are_hidden_from_both_sides(number: int, shown: str) -> None:
    assert share(number, 200) == shown


def test_the_report_shows_the_totals(folder: Path) -> None:
    result = check(folder)
    assert result.returncode == 0, result.stderr
    assert "Customers: 200" in result.stdout
    assert "`open` task: 120 (60.0%).** Target: at least 50%, met." in result.stdout
    assert "| Confirm beneficiaries | medium | 120 (60.0%) | 80 (40.0%) |" in result.stdout


def test_questions_are_counted_apart_from_open_tasks(folder: Path) -> None:
    totals = count({}, {"income": {"Salary": 1}, "other_accounts": {}})
    assert totals.asked == {"confirm_income": 1, "list_accounts": 1}
    assert totals.with_open == 0
    assert "| Confirm income | 200 (100.0%) |" in check(folder).stdout


def test_leaving_a_fact_out_is_the_same_as_not_having_it(folder: Path) -> None:
    result = check(folder, "--leave-out", "beneficiary_on_file")
    assert "`open` task: 0.** Target: at least 50%, not met." in result.stdout


def test_no_customer_details_are_printed(folder: Path, tmp_path: Path) -> None:
    write(folder, "SECRET-id-1", beneficiary_on_file={"SECRET-account": False})
    write(folder, "SECRET-id-2", debts={"SECRET-card": {"balance": "SECRET-amount"}})
    write(folder, "SECRET-id-3", health_coverage="SECRET-plan")
    write(folder, "SECRET-id-4", income={"SECRET-job": "SECRET-pay"}, children_birth_dates={})
    (folder / "SECRET-id-5.json").write_text('["SECRET-list"]')
    (folder / "SECRET-id-6.json").write_text("SECRET, not JSON")
    bad = tmp_path / "bad.txt"
    result = check(folder, "--list-bad-files", str(bad))
    assert result.returncode == 0, result.stderr
    assert "SECRET" not in result.stdout + result.stderr
    assert "couldn't be read: fewer than 10" in result.stdout
    assert bad.read_text().split() == [f"SECRET-id-{number}.json" for number in range(2, 7)]


def test_too_few_customers_are_refused(tmp_path: Path) -> None:
    for number in range(99):
        write(tmp_path, f"{number}", **NO_BENEFICIARY)
    result = check(tmp_path)
    assert result.returncode != 0 and not result.stdout
    assert "at least 100 customers" in result.stderr


@pytest.mark.parametrize("options", [("--leave-out", "cash"), ("--can-see-finished", "cash")])
def test_misspelled_names_are_refused(folder: Path, options: tuple[str, str]) -> None:
    result = check(folder, *options)
    assert result.returncode != 0 and "cash" in result.stderr
