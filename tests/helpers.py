"""Run a client's facts through both apps, passing JSON between them as in real use."""

from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any

from journey_engine.engine import Plan, Status, TaskResult, make_plan
from journey_engine.task_list import parse_task_list
from journey_engine.tasks import load_tasks
from task_processor.definitions import load_definitions
from task_processor.facts import ClientFacts, Fact, load_facts
from task_processor.processor import process, to_json

ROOT = Path(__file__).parents[1]
TODAY = date(2026, 11, 15)
TASKS = load_tasks(ROOT / "tasks.yaml")
DEFINITION_TABLE = load_definitions(ROOT / "tasks.yaml")
DEFINITIONS = {task.id: task for task in DEFINITION_TABLE.definitions}


def plan_for(facts: ClientFacts) -> Plan:
    task_list = to_json(process(DEFINITION_TABLE, facts, "client-1"))
    return make_plan(TASKS, parse_task_list(task_list), facts.today)


def example(name: str) -> ClientFacts:
    return load_facts(ROOT / "examples" / f"{name}.json", TODAY)


def make_facts(**values: Any) -> ClientFacts:
    return with_facts(ClientFacts({}, TODAY), **values)


def with_facts(facts: ClientFacts, **values: Any) -> ClientFacts:
    changed = {name: Fact(value, facts.today, "test") for name, value in values.items()}
    return replace(facts, facts={**facts.facts, **changed})


def result(facts: ClientFacts, task_id: str) -> TaskResult:
    return next(item for item in plan_for(facts).results if item.task.id == task_id)


def status(facts: ClientFacts, task_id: str) -> Status:
    return result(facts, task_id).status


def client_ids(plan: Plan) -> list[str]:
    return [step.task_id for step in plan.for_client]


def advisor_ids(plan: Plan) -> list[str]:
    return [step.task_id for step in plan.for_advisor]
