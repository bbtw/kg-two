"""Run a client's facts through both apps, passing JSON between them as in real use."""

from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any

from journey_engine.ladder import Place, pick
from journey_engine.task_list import TaskList, parse_task_list
from journey_engine.tasks import load_tasks
from task_processor.definitions import load_definitions
from task_processor.facts import ClientFacts, Fact, load_facts
from task_processor.processor import Channel, process, to_json

ROOT = Path(__file__).parents[1]
TODAY = date(2026, 11, 15)
TASKS = load_tasks(ROOT / "tasks.yaml")
DEFINITION_TABLE = load_definitions(ROOT / "tasks.yaml")
DEFINITIONS = {task.id: task for task in DEFINITION_TABLE.definitions}


def place(
    facts: ClientFacts,
    channel: Channel = Channel.ADVISED,
    topic: str | None = None,
    one_card: bool = False,
) -> tuple[TaskList, Place]:
    made = to_json(process(DEFINITION_TABLE, facts, "client-1", channel))
    task_list = parse_task_list(made)
    return task_list, pick(TASKS, task_list, facts.today, topic, one_card)


def example(name: str) -> ClientFacts:
    return load_facts(ROOT / "examples" / f"{name}.json", TODAY)


def make_facts(**values: Any) -> ClientFacts:
    return with_facts(ClientFacts({}, TODAY), **values)


def with_facts(facts: ClientFacts, **values: Any) -> ClientFacts:
    changed = {name: Fact(value, facts.today, "test") for name, value in values.items()}
    return replace(facts, facts={**facts.facts, **changed})
