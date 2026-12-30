import json
from pathlib import Path
from typing import Any

import pytest
import yaml
from journey_engine.task_list import TaskListError, parse_task_list
from journey_engine.tasks import TaskError, load_tasks

ROOT = Path(__file__).parents[3]
ROW = {"task": "a", "applies": 1, "completed": None, "advisor": 0, "reconfirm": 0, "due": "2026-12-31"}


def text(*rows: dict[str, Any], **changes: Any) -> str:
    whole = {"client": "c1", "version": "v1", "as_of": "2026-11-15", "channel": "advised"}
    return json.dumps({**whole, "tasks": list(rows), **changes})


def test_reads_1_0_and_null() -> None:
    row = parse_task_list(text(ROW)).rows["a"]
    assert (row.applies, row.completed, row.advisor) == (True, None, False)
    assert row.due is not None


@pytest.mark.parametrize(
    ("bad", "message"),
    [
        ("not json", "not a task list"),
        ("[]", "not a task list"),
        (text(ROW, as_of="May"), "Invalid isoformat"),
        (text(ROW, ROW), "listed twice"),
        (text({**ROW, "completed": 2}), "completed must be 0, 1, or null, got 2"),
        (text({**ROW, "completed": True}), "got True"),
        (text({**ROW, "completed": "1"}), "got '1'"),
        (text({**ROW, "advisor": None}), "advisor and reconfirm must be 0 or 1"),
        (text(ROW, client=""), "client must be an ID"),
        (text(ROW, client=7), "client must be an ID"),
        (text(ROW, channel="email"), "not a valid Channel"),
        (text(ROW).replace("channel", "chanel"), "channel"),
        (text({"task": "a", "applies": 1, "completed": 1}), "missing or unexpected fields: advisor, due, reconfirm"),
        (text({**ROW, "income": 5}), "unexpected fields: income"),
    ],
)
def test_bad_lists_are_rejected(bad: str, message: str) -> None:
    with pytest.raises(TaskListError, match=message):
        parse_task_list(bad)


@pytest.mark.parametrize(
    ("task", "shared", "own", "message"),
    [
        (0, {"needs": ["magic"]}, {}, "nothing gives magic"),
        (0, {"needs": ["goal"]}, {}, "need each other in a loop"),
        (1, {"id": "confirm_household"}, {}, "listed twice"),
        (1, {"gives": "household"}, {}, "given by two tasks"),
        (0, {"typo": 1}, {}, "typo"),
        (0, {"toward": "magic"}, {}, "confirm_household: unknown task magic"),
        (0, {}, {"area": "nowhere"}, "unknown area nowhere"),
        (0, {}, {"importance": "urgent"}, "URGENT"),
        (0, {}, {"typo": 1}, "typo"),
        (0, {}, {"phase": 0}, "confirm_household: phase must be 1 or more"),
        (0, {}, {"phase": "one"}, "confirm_household: phase must be 1 or more"),
        (0, {}, {"phase": 2}, "needs household from a later phase"),
        (6, {}, {"self_directed_ask": True}, "only for intake tasks that give a result"),
    ],
)
def test_bad_tables_are_rejected(
    tmp_path: Path, task: int, shared: dict[str, object], own: dict[str, object], message: str
) -> None:
    raw = yaml.safe_load((ROOT / "tasks.yaml").read_text())
    raw["tasks"][task].update(shared)
    raw["tasks"][task]["engine"].update(own)
    refuse(raw, tmp_path, message)


@pytest.mark.parametrize(
    ("topic", "message"),
    [
        ({"tasks": ["magic"]}, "retirement: unknown task magic"),
        ({"areas": ["nowhere"]}, "retirement: unknown area nowhere"),
        ({"needs": ["magic"]}, "retirement: nothing gives magic"),
        ({"areas": []}, "retirement: covers no task"),
        ({"areas": ["taxes"]}, "retirement: covers no task"),  # only in a later phase
        ({"typo": []}, "typo"),
    ],
)
def test_bad_topics_are_rejected(tmp_path: Path, topic: dict[str, object], message: str) -> None:
    raw = yaml.safe_load((ROOT / "tasks.yaml").read_text())
    raw["topics"]["retirement"].update(topic)
    refuse(raw, tmp_path, message)


@pytest.mark.parametrize(
    ("wait_for", "wrong"),
    [
        ({"magic": []}, "magic"),
        ({"sign_will": ["magic"]}, "magic"),
        ({"sign_will": ["list_debts"]}, "list_debts"),  # a question
        ({"sign_will": ["calculate_savings_gap"]}, "calculate_savings_gap"),
    ],
)
def test_bad_waiting_rules_are_rejected(
    tmp_path: Path, wait_for: dict[str, list[str]], wrong: str
) -> None:
    raw = yaml.safe_load((ROOT / "tasks.yaml").read_text())
    refuse({**raw, "wait_for": wait_for}, tmp_path, f"wait_for: {wrong} is not a step")


@pytest.mark.parametrize(
    ("moves", "message"),
    [
        ({"magic": {"unless": "sign_will", "level": "save_enough"}}, "moves: unknown task magic"),
        ({"sign_will": {"unless": "magic", "level": "save_enough"}}, "moves: unknown task magic"),
        ({"sign_will": {"unless": "sign_will", "level": "magic"}}, "moves: unknown level magic"),
        ({"sign_will": {"unless": "sign_will"}}, "level"),
    ],
)
def test_bad_moves_are_rejected(tmp_path: Path, moves: dict[str, dict[str, str]], message: str) -> None:
    raw = yaml.safe_load((ROOT / "tasks.yaml").read_text())
    refuse({**raw, "moves": moves}, tmp_path, message)


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"tasks": ["magic"]}, "know_where_you_stand: unknown task magic"),
        ({"tasks": []}, "know_where_you_stand: has no tasks"),
        ({"tasks": ["confirm_income"]}, "confirm_household is on no level"),
        ({"tasks": ["sign_will"]}, "sign_will is on two levels"),
        ({"typo": 1}, "typo"),
    ],
)
def test_bad_levels_are_rejected(tmp_path: Path, change: dict[str, object], message: str) -> None:
    raw = yaml.safe_load((ROOT / "tasks.yaml").read_text())
    raw["levels"][0].update(change)
    refuse(raw, tmp_path, message)


def refuse(raw: dict[str, Any], folder: Path, message: str) -> None:
    path = folder / "tasks.yaml"
    path.write_text(yaml.safe_dump(raw))
    with pytest.raises(TaskError, match=message):
        load_tasks(path)
