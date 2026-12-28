from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any

from task_processor.definitions import load_definitions
from task_processor.facts import ClientFacts, Fact, load_facts
from task_processor.processor import TaskRow, process

ROOT = Path(__file__).parents[3]
TODAY = date(2026, 11, 15)
TABLE = load_definitions(ROOT / "tasks.yaml")


def example(name: str, today: date = TODAY) -> ClientFacts:
    return load_facts(ROOT / "examples" / f"{name}.json", today)


def make_facts(today: date = TODAY, as_of: date | None = None, **values: Any) -> ClientFacts:
    """Build facts that all share one date, today unless given."""
    return with_facts(ClientFacts({}, today), as_of, **values)


def with_facts(facts: ClientFacts, as_of: date | None = None, **values: Any) -> ClientFacts:
    """Add or change facts, dated today unless given."""
    changed = {name: Fact(value, as_of or facts.today, "test") for name, value in values.items()}
    return replace(facts, facts={**facts.facts, **changed})


def without(facts: ClientFacts, *names: str) -> ClientFacts:
    return replace(facts, facts={k: v for k, v in facts.facts.items() if k not in names})


def row(facts: ClientFacts, task_id: str) -> TaskRow:
    return next(item for item in process(TABLE, facts, "client-1").rows if item.task == task_id)
