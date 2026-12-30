"""A tap on "I've done this" finishes a task, unless we have newer facts that say otherwise."""

import subprocess
import sys
from dataclasses import replace
from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml
from processor_helpers import ROOT, TABLE, TODAY, example, make_facts, with_facts, without
from task_processor.definitions import DefinitionError, load_definitions
from task_processor.facts import ClientFacts, Fact, FactError, parse_facts
from task_processor.processor import Channel, mark_done, missing_facts, process

ACCOUNT = "choose_emergency_savings_account"
APART = "emergency_savings_kept_apart"
BUTTONS = [task.id for task in TABLE.definitions if task.done_button]
# On a low income, with an expensive debt and little saved, so every button task is for them.
SAVER = make_facts(
    birth_date=date(1990, 1, 1), has_partner=False, retired=False, children_birth_dates={},
    income={"Job": 30_000}, cash_reserve=600, essential_spending=24_000,
    debts={"Card": {"balance": 4_000, "rate_pct": 24}}, behind_on_payments=False,
)  # fmt: skip


def completed(
    facts: ClientFacts, task_id: str, channel: Channel = Channel.SELF_DIRECTED
) -> bool | None:
    return next(r.completed for r in process(TABLE, facts, "c", channel).rows if r.task == task_id)


def tapped(facts: ClientFacts, day: date, task_id: str = ACCOUNT) -> ClientFacts:
    return with_facts(facts, marked_done={task_id: day})


def said(facts: ClientFacts, name: str, value: bool, day: date) -> ClientFacts:
    return replace(facts, facts={**facts.facts, name: Fact(value, day, "test")})


def test_the_tasks_with_a_button() -> None:
    assert set(BUTTONS) == {
        "look_for_lower_rate", "automate_debt_payment", ACCOUNT, "automate_emergency_savings",
        "check_benefits",
    }  # fmt: skip


@pytest.mark.parametrize("task_id", BUTTONS)
@pytest.mark.parametrize("channel", Channel)
def test_a_tap_finishes_only_that_task(task_id: str, channel: Channel) -> None:
    before = {row.task: row for row in process(TABLE, SAVER, "c", channel).rows}
    after = {
        row.task: row for row in process(TABLE, mark_done(TABLE, SAVER, task_id), "c", channel).rows
    }
    assert before[task_id].applies is True and before[task_id].completed is None
    assert after[task_id].completed is True
    assert {task for task in before if before[task] != after[task]} == {task_id}


@pytest.mark.parametrize(
    ("learned", "done"),
    [(TODAY - timedelta(days=11), True),  # an older no, before they did it
     (TODAY - timedelta(days=10), True),  # the same day
     (TODAY - timedelta(days=9), False)],  # they stopped since
)  # fmt: skip
def test_the_newest_answer_wins(learned: date, done: bool) -> None:
    facts = tapped(said(SAVER, APART, False, learned), TODAY - timedelta(days=10))
    assert completed(facts, ACCOUNT) is done


@pytest.mark.parametrize(
    ("day", "done"),
    [(date(2025, 11, 16), True), (date(2025, 11, 15), None), (TODAY + timedelta(days=1), None)],
)
def test_a_tap_lasts_a_year_and_cant_be_in_the_future(day: date, done: bool | None) -> None:
    assert completed(tapped(SAVER, day), ACCOUNT) is done


def test_a_tap_is_never_needed_when_the_facts_already_say_yes() -> None:
    facts = tapped(said(SAVER, APART, True, TODAY), TODAY - timedelta(days=10))
    assert completed(facts, ACCOUNT) is True


def test_taps_add_up_and_the_facts_passed_in_dont_change() -> None:
    first = mark_done(TABLE, SAVER, ACCOUNT)
    both = mark_done(TABLE, first, "check_benefits")
    assert SAVER.value("marked_done") is None
    assert both.value("marked_done") == {ACCOUNT: TODAY, "check_benefits": TODAY}


@pytest.mark.parametrize("task_id", ["take_rmd", "save_one_month", "set_emergency_savings_goal", "x"])
def test_other_tasks_refuse_a_tap(task_id: str) -> None:
    with pytest.raises(FactError, match="doesn't have a done button"):
        mark_done(TABLE, SAVER, task_id)


def test_a_saved_tap_on_a_task_without_a_button_is_ignored() -> None:
    retiree = without(example("retiree_age_74"), "specialist_answers")
    assert completed(retiree, "take_rmd") is None
    assert completed(tapped(retiree, TODAY, "take_rmd"), "take_rmd") is None
    assert completed(tapped(SAVER, TODAY, "save_one_month"), "save_one_month") is False
    assert completed(tapped(SAVER, TODAY, "no_longer_a_task"), ACCOUNT) is None


def test_one_partners_tap_isnt_enough_for_an_advised_couple() -> None:
    couple = mark_done(TABLE, with_facts(SAVER, has_partner=True), "check_benefits")
    assert completed(couple, "check_benefits", Channel.ADVISED) is False
    assert completed(couple, "check_benefits") is True


def test_a_tap_isnt_listed_as_a_missing_fact() -> None:
    missing = missing_facts(TABLE, SAVER, Channel.SELF_DIRECTED)
    assert missing[ACCOUNT] == {APART}
    assert ACCOUNT not in missing_facts(TABLE, mark_done(TABLE, SAVER, ACCOUNT), Channel.SELF_DIRECTED)


def test_taps_are_read_from_a_file() -> None:
    raw = {"value": {ACCOUNT: "2026-11-01"}, "as_of": "2026-11-01", "source": "button"}
    assert parse_facts({"marked_done": raw}, TODAY).value("marked_done") == {ACCOUNT: date(2026, 11, 1)}
    with pytest.raises(FactError, match="bad date"):
        parse_facts({"marked_done": {**raw, "value": {ACCOUNT: "yes"}}}, TODAY)


@pytest.mark.parametrize(
    ("task_id", "problem"),
    [("cover_new_child", "can't finish a deadline"),
     ("take_rmd", "can't finish a deadline"),
     ("make_ira_contribution", "can't finish a deadline, a calculation, or a specialist task"),
     ("save_one_month", "needs records"),
     ("set_emergency_savings_goal", "none can be an amount")],
)  # fmt: skip
def test_a_button_is_refused_where_a_wrong_tap_could_do_harm(
    task_id: str, problem: str, tmp_path: Path
) -> None:
    raw = yaml.safe_load((ROOT / "tasks.yaml").read_text())
    next(task for task in raw["tasks"] if task["id"] == task_id)["done_button"] = True
    path = tmp_path / "tasks.yaml"
    path.write_text(yaml.safe_dump(raw))
    with pytest.raises(DefinitionError, match=f"{task_id}: a done button.*{problem}"):
        load_definitions(path)


def test_the_command_line_shows_what_a_tap_does_without_saving_it() -> None:
    file = ROOT / "examples" / "starter_age_32.json"
    before = file.read_bytes()

    def run(*options: str) -> subprocess.CompletedProcess[str]:
        command = [sys.executable, "-c", "from task_processor.cli import main; main()", str(file)]
        options = ("--self-directed", "--today", TODAY.isoformat(), *options)
        return subprocess.run([*command, *options], check=False, capture_output=True, text=True, cwd=ROOT)

    row = f'{{"task": "{ACCOUNT}", "applies": 1, "completed": '
    assert f"{row}null" in run().stdout
    assert f"{row}1" in run("--done", ACCOUNT, "automate_emergency_savings").stdout
    assert file.read_bytes() == before
    refused = run("--done", "take_rmd")
    assert refused.returncode != 0 and "take_rmd doesn't have a done button" in refused.stderr
