"""The journey check counts correctly and never prints a customer's details."""

import subprocess
import sys
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from helpers import DEFINITION_TABLE, ROOT, TASKS, TODAY, make_facts, with_facts
from task_processor.facts import ClientFacts
from task_processor.processor import Channel
from test_check_customer_data import write

sys.path.insert(0, str(ROOT / "scripts"))
from check_journeys import PARTNER, Placed, add_customer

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


def count(*people: ClientFacts) -> Placed:
    totals = Placed()
    for facts in people:
        add_customer(totals, facts, TASKS, DEFINITION_TABLE, Channel.SELF_DIRECTED)
    return totals


def leave_out(*names: str) -> ClientFacts:
    return make_facts(**{name: value for name, value in STEADY.items() if name not in names})


def test_customers_are_placed_from_facts_or_guessed() -> None:
    totals = count(make_facts(**STEADY), leave_out("debts"))
    assert totals.customers == 2
    assert totals.certain == {"save_enough_for_retirement": 1}
    assert totals.guessed == {"save_enough_for_retirement": 1}


def test_it_says_which_facts_would_help() -> None:
    couple = make_facts(**{**STEADY, "has_partner": True, "cash_reserve": 0})
    totals = count(leave_out("debts"), leave_out("behind_on_payments"), couple, make_facts())
    assert totals.gaps == {"debts": 1, "behind_on_payments": 1, PARTNER: 1}
    assert totals.missing["debts"] == 2  # the last customer is missing it too


def test_couples_are_counted_apart_from_single_customers() -> None:
    couple = {**STEADY, "has_partner": True}
    totals = count(
        make_facts(**STEADY),
        make_facts(**couple),
        make_facts(**{**couple, "cash_reserve": 0}),
        leave_out("has_partner", "debts"),
    )
    assert totals.households == {False: 1, True: 2, None: 1}
    assert +totals.households_certain == {False: 1, True: 1}


def test_old_answers_are_counted_but_a_birth_date_never_gets_old() -> None:
    facts = make_facts(**STEADY)
    long_ago = make_facts(birth_date=STEADY["birth_date"]).facts["birth_date"]
    old_birth_date = ClientFacts(
        {**facts.facts, "birth_date": type(long_ago)(long_ago.value, date(2020, 1, 1), "test")}, TODAY
    )
    old_debts = ClientFacts(
        {**facts.facts, "debts": type(long_ago)({}, date(2025, 11, 15), "test")}, TODAY
    )
    assert count(facts, old_birth_date).old_answers == 0
    assert count(old_debts).old_answers == 1


def test_finished_means_no_step_is_left() -> None:
    done = with_facts(
        make_facts(**STEADY),
        has_earned_income=False,
        match_offered=False,
        has_workplace_plan=False,
        retirement_spending_goal=40_000,
        retirement_accounts={},
        stock_min_pct=50,
        stock_max_pct=70,
    )
    assert count(done).finished == 1
    assert count(make_facts(**STEADY)).finished == 0


@pytest.fixture(scope="module")
def folder(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """120 customers we can place, 77 without debts, and 3 whose files can't be read.

    Of the 120, 40 have a partner. Of the 77, 5 may have one.
    """
    customers = tmp_path_factory.mktemp("customers")
    known = {k: v.isoformat() if isinstance(v, date) else v for k, v in STEADY.items()}
    for number in range(120):
        write(customers, f"known-{number}", **{**known, "has_partner": number < 40})
    for number in range(77):
        unknown = {"debts", "has_partner"} if number < 5 else {"debts"}
        write(customers, f"gap-{number}", **{k: v for k, v in known.items() if k not in unknown})
    for number in range(3):
        write(customers, f"secret-{number}", secret_fact=1)
    return customers


def check(folder: Path, *options: str) -> subprocess.CompletedProcess[str]:
    script = ROOT / "scripts" / "check_journeys.py"
    command = [sys.executable, str(script), str(folder), "--today", TODAY.isoformat(), *options]
    return subprocess.run(command, check=False, capture_output=True, text=True)


def test_the_report_shows_the_totals_and_hides_small_groups(folder: Path) -> None:
    shown = check(folder).stdout
    assert "**Placed from facts: 120 (60.9%).** Target: at least 50%, met." in shown
    assert "| Save enough for retirement | 120 (60.9%) | 77 (39.1%) |" in shown
    assert "| debts | 77 (100.0%) |" in shown
    assert "| Single | 152 (77.2%) | 80 (52.6%) |" in shown
    assert "| Has a partner | 40 (20.3%) | 40 (100.0%) |" in shown
    assert "| We don't know |" not in shown  # only 5 of them
    assert "Files that couldn't be read: fewer than 10" in shown
    assert "secret" not in shown


def test_a_fact_can_be_left_out(folder: Path) -> None:
    assert "**Placed from facts: 0.** Target: at least 50%, not met." in check(
        folder, "--leave-out", "behind_on_payments"
    ).stdout
    assert check(folder, "--leave-out", "magic").returncode == 2


def test_advised_customers_are_counted_separately(folder: Path) -> None:
    assert "- Customers: 197 advised, as of" in check(folder, "--advised").stdout


def test_too_few_customers_are_refused(tmp_path: Path) -> None:
    refused = check(tmp_path)
    assert refused.returncode == 1
    assert "at least 100 customers" in refused.stderr
