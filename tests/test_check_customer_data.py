"""The customer data check counts correctly and never prints a customer's details."""

import json
import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from helpers import ROOT, TODAY, example, make_facts
from journey_engine.tasks import load_tasks
from task_processor.definitions import load_definitions

sys.path.insert(0, str(ROOT / "scripts"))
from check_customer_data import Setup, Totals, add_customer, message_tasks, share

TABLE = load_tasks(ROOT / "tasks.yaml")
ORDER = tuple(task.id for task in message_tasks(TABLE))
NO_BENEFICIARY = {"beneficiary_on_file": {"IRA": False}}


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
    behind = {"behind_on_payments": True}
    can_see = ("catch_up_payments", "confirm_beneficiaries")
    assert count(behind, NO_BENEFICIARY, measurable=can_see).with_measurable == 1
    assert count(behind, measurable=("confirm_beneficiaries",)).with_measurable == 0


def test_deadlines_and_less_important_tasks_dont_count_toward_the_live_test() -> None:
    answer = {"applies": True, "completed": False, "due": date(TODAY.year, 12, 31)}
    withdrawal = {"specialist_answers": {"take_rmd": answer}}
    totals = count(withdrawal, NO_BENEFICIARY, measurable=("take_rmd", "confirm_beneficiaries"))
    assert totals.with_open == 2
    assert (totals.with_important, totals.with_measurable) == (0, 0)
    assert count(withdrawal | {"behind_on_payments": True}).with_important == 1


def test_the_report_sizes_the_live_test(folder: Path) -> None:
    for number in range(40):
        write(folder, f"behind-{number}", behind_on_payments=True)
    seen = "- One of those that we can see finished: "
    result = check(folder)
    assert "- An important `open` task that isn't a deadline: 40 (16.7%)" in result.stdout
    assert f"{seen}not counted (use --can-see-finished)" in result.stdout
    assert f"{seen}40 (16.7%)" in check(folder, "--can-see-finished", "catch_up_payments").stdout
    assert f"{seen}0\n" in check(folder, "--can-see-finished", "confirm_beneficiaries").stdout


def test_facts_to_collect_leave_out_decisions_and_extra_facts() -> None:
    gaps = set(count({"retired": False, "has_earned_income": True, "has_partner": False}).gaps)
    assert frozenset({"beneficiary_on_file"}) in gaps
    assert frozenset({"debts"}) in gaps  # enough alone, so no pair with it is listed
    assert not any(gap > {"debts"} for gap in gaps)
    assert not any("pretax_or_roth" in gap for gap in gaps)  # could only show it is done


def test_nothing_to_collect_is_counted_for_customers_who_have_an_open_task() -> None:
    assert not count(NO_BENEFICIARY).gaps


def test_each_method_adds_one_idea() -> None:
    known_first = count(NO_BENEFICIARY)  # everything on a lower level is unknown
    assert known_first.first_differs["Fixed checklist"] == 1
    assert known_first.first_differs["Known tasks first"] == 0

    answer = {"applies": True, "completed": False, "due": date(TODAY.year, 12, 31)}
    behind = {"behind_on_payments": True, "specialist_answers": {"take_rmd": answer}}
    deadline = count(behind)
    assert deadline.first_differs["Known tasks first"] == 1
    assert deadline.first_differs["Close deadlines first"] == 0

    retiring = {name: fact.value for name, fact in example("pre_retiree_age_63").facts.items()}
    retiring["debts"] = {"Card": {"balance": 5_000, "rate_pct": 24}}
    jumps = count(retiring)  # only the ladder puts retirement choices first
    assert jumps.first_differs["Close deadlines first"] == 1
    assert jumps.swaps == {("pay_high_interest_debt", "decide_social_security"): 1}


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


def test_a_checklist_has_to_list_every_task_once(folder: Path, tmp_path: Path) -> None:
    order = tmp_path / "order.txt"
    order.write_text("\n".join(ORDER[1:] + (ORDER[1],)))
    result = check(folder, "--order", str(order))
    assert result.returncode != 0
    assert ORDER[0] in result.stderr and ORDER[1] in result.stderr

    first = "confirm_beneficiaries"
    order.write_text("\n".join([first, *(task for task in ORDER if task != first)]))
    result = check(folder, "--order", str(order))
    assert "Checklist order: from order.txt" in result.stdout
    assert "| Fixed checklist | 80 (40.0%) |" in result.stdout  # the 120 now match the ladder


@pytest.mark.parametrize("options", [("--leave-out", "cash"), ("--can-see-finished", "cash")])
def test_misspelled_names_are_refused(folder: Path, options: tuple[str, str]) -> None:
    result = check(folder, *options)
    assert result.returncode != 0 and "cash" in result.stderr
