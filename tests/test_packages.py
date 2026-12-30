"""The two apps stay separate, and only the task list passes between them."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from helpers import ROOT


@pytest.mark.parametrize(
    ("package", "other"),
    [("task-processor", "journey_engine"), ("journey-engine", "task_processor")],
)
def test_neither_app_uses_the_others_code(package: str, other: str) -> None:
    files = [*(ROOT / "packages" / package).rglob("*.py")]
    assert files
    assert [path.name for path in files if other in path.read_text()] == []


def run(app: str, *args: str, text: str = "") -> subprocess.CompletedProcess[str]:
    code = f"from {app}.cli import main; main()"
    return subprocess.run(
        [sys.executable, "-c", code, *args],
        input=text,
        capture_output=True,
        text=True,
        cwd=ROOT,
        check=False,
    )


def test_command_lines_work_together() -> None:
    today = ("--today", "2026-11-15")
    made = run("task_processor", "examples/retiree_age_74.json", *today)
    shown = run("journey_engine", "-", *today, text=made.stdout)
    assert "1. Take the rest of this year's required withdrawal. (due 2026-12-31)" in shown.stdout

    late = run("journey_engine", "-", "--today", "2026-12-20", text=made.stdout)
    assert late.returncode == 1
    assert late.stderr.startswith("Can't use this task list: it is dated 2026-11-15")


# --- History ---


def run_day(history: Path, today: str, facts: dict[str, Any], folder: Path) -> str:
    client = folder / "client.json"
    client.write_text(json.dumps(facts))
    made = run("task_processor", str(client), "--client-id", "c-17", "--today", today)
    shown = run("journey_engine", "-", "--today", today, "--history", str(history), text=made.stdout)
    assert shown.returncode == 0, shown.stderr
    return shown.stdout


def test_history_shows_what_was_recommended_and_then_completed(tmp_path: Path) -> None:
    history = tmp_path / "private" / "steps.jsonl"
    facts = json.loads((ROOT / "examples" / "starter_age_32.json").read_text())
    first_screen = run_day(history, "2026-11-15", facts, tmp_path)
    facts["contribution_pct"] = {"value": 5, "as_of": "2026-12-01", "source": "client"}
    run_day(history, "2026-12-01", facts, tmp_path)

    before, after = (json.loads(line) for line in history.read_text().splitlines())
    assert [before["client"], before["as_of"], after["as_of"]] == ["c-17", "2026-11-15", "2026-12-01"]
    assert [before["level"]["number"], after["level"]["number"]] == [5, 6]
    for step in before["shown_to_client"]:
        assert step["message"] in first_screen and step["why"] in first_screen
    # And nothing was shown that isn't in the record.
    assert first_screen.count("     Why: ") == len(before["shown_to_client"])

    finished = [
        task
        for task, row in after["tasks"].items()
        if row["completed"] == 1 and before["tasks"][task]["completed"] == 0
    ]
    assert finished == ["maximize_employer_match"]
    assert finished[0] == before["shown_to_client"][0]["task"]


def test_history_is_private_and_never_overwritten(tmp_path: Path) -> None:
    history = tmp_path / "steps.jsonl"
    facts = json.loads((ROOT / "examples" / "couple_age_58.json").read_text())
    run_day(history, "2026-11-15", facts, tmp_path)
    first = history.read_text()
    run_day(history, "2026-11-15", facts, tmp_path)
    assert history.stat().st_mode & 0o077 == 0
    assert history.read_text().startswith(first)
    assert len(history.read_text().splitlines()) == 2
    assert json.loads(first)["sent_to_advisor"]


def test_nothing_is_shown_if_the_history_cannot_be_saved(tmp_path: Path) -> None:
    made = run("task_processor", "examples/saver_age_45.json", "--today", "2026-11-15")
    shown = run("journey_engine", "-", "--today", "2026-11-15", "--history", str(tmp_path), text=made.stdout)
    assert shown.returncode != 0
    assert shown.stdout == ""
