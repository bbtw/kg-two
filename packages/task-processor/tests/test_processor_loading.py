import json
from pathlib import Path

import pytest
import yaml
from processor_helpers import ROOT, TODAY
from task_processor.definitions import DefinitionError, load_definitions
from task_processor.facts import FactError, load_facts


@pytest.mark.parametrize(
    ("task", "shared", "own", "message"),
    [
        (0, {}, {"applies_to": "not_a_check"}, "not a check or a yes/no fact"),
        (0, {}, {"done_when": "income"}, "not a check or a yes/no fact"),
        (0, {}, {"records": ["incme"]}, "unknown fact incme"),
        (2, {}, {"records": []}, "nothing says when it is completed"),
        (0, {}, {"due": "not_a_deadline"}, "unknown deadline"),
        (0, {}, {"scope": "couple"}, "COUPLE"),
        (0, {"typo": 1}, {}, "typo"),
        (0, {}, {"self_directed_check": "guess"}, "guess is not a check"),
        (0, {}, {"specialist": True}, "a specialist task can't also have its own rule"),
        (1, {}, {"scope": "household"}, "must need household"),
        (0, {"calculates": "income"}, {}, "nothing calculates income"),
        (0, {"needs": ["magic"]}, {}, "nothing gives magic"),
        (0, {"needs": ["goal"]}, {}, "need each other in a loop"),
    ],
)
def test_bad_tables_are_rejected(
    tmp_path: Path, task: int, shared: dict[str, object], own: dict[str, object], message: str
) -> None:
    raw = yaml.safe_load((ROOT / "tasks.yaml").read_text())
    raw["tasks"][task].update(shared)
    raw["tasks"][task]["processor"].update(own)
    path = tmp_path / "tasks.yaml"
    path.write_text(yaml.safe_dump(raw))
    with pytest.raises(DefinitionError, match=message):
        load_definitions(path)


@pytest.mark.parametrize(
    ("journey", "own", "message"),
    [
        (0, {"any_open": ["magic"]}, "back_on_track: unknown task magic"),
        (2, {"when": "guess"}, "guess is not a check or a yes/no fact"),
        (2, {"when": "is_retired", "likely_when": "guess"}, "guess is not a check"),
        (0, {"typo": 1}, "typo"),
    ],
)
def test_bad_journeys_are_rejected(
    tmp_path: Path, journey: int, own: dict[str, object], message: str
) -> None:
    raw = yaml.safe_load((ROOT / "tasks.yaml").read_text())
    raw["journeys"][journey]["processor"] = own
    path = tmp_path / "tasks.yaml"
    path.write_text(yaml.safe_dump(raw))
    with pytest.raises(DefinitionError, match=message):
        load_definitions(path)


@pytest.mark.parametrize(
    ("name", "value", "message"),
    [
        ("incme", {}, "Unknown fact: incme"),
        ("contribution_pct", "3%", "should be float"),
        ("contribution_pct", True, "should be float"),
        ("birth_date", "May 2", "bad date"),
        ("health_coverage", "cobra", "should be one of"),
        ("debts", {"Card": {"balance": 500}}, "needs a balance and a rate_pct"),
        ("advisor_confirmed", {"confirm_spending": "May"}, "bad date"),
        ("family_changes", {"divorced": "2026-01-01"}, "unknown kinds: divorced"),
        ("beneficiary_on_file", {"IRA": "no"}, "IRA should be true or false"),
        ("beneficiary_on_file", {"IRA": None}, "IRA should be true or false"),
        ("specialist_answers", {"take_rmd": True}, "take_rmd needs applies, completed, and due"),
        ("specialist_answers", {"take_rmd": {"completed": True}}, "needs applies, completed, and due"),
        ("specialist_answers", {"take_rmd": {"applies": 1, "completed": None, "due": None}},
         "applies should be true, false, or null"),
        ("specialist_answers", {"take_rmd": {"applies": True, "completed": False, "due": "soon"}}, "bad date"),
        ("target_savings_pct", 10, "calculated by the processor"),
    ],
)
def test_bad_facts_are_rejected(tmp_path: Path, name: str, value: object, message: str) -> None:
    path = tmp_path / "client.json"
    path.write_text(json.dumps({name: {"value": value, "as_of": "2026-10-01", "source": "test"}}))
    with pytest.raises(FactError, match=message):
        load_facts(path, TODAY)
