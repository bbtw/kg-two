"""Command line: show a client's next best steps."""

import argparse
import sys
from collections.abc import Iterable
from datetime import UTC, date, datetime
from pathlib import Path

from journey_engine import history, journeys, messaging
from journey_engine.engine import Plan, Recommendation, Status, make_plan
from journey_engine.task_list import Channel, TaskListError, parse_task_list
from journey_engine.tasks import TaskTable, load_tasks


def main() -> None:
    """Print one client's next best steps, or ranked tasks as JSON if they are self-directed."""
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("task_list", help="JSON task list, or - to read it from a pipe")
    parser.add_argument("--tasks", type=Path, default=Path("tasks.yaml"))
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    parser.add_argument("--history", type=Path, help="file to add this result to")
    parser.add_argument("--topic", help="what a self-directed customer picked to explore")
    parser.add_argument("--journey", action="store_true",
                        help="print next tasks from their journey as JSON, for either kind of client")  # fmt: skip
    parser.add_argument("--all", action="store_true", help="also show how every task was sorted")
    args = parser.parse_args()

    table = load_tasks(args.tasks)
    text = sys.stdin.read() if args.task_list == "-" else Path(args.task_list).read_text()
    try:
        task_list = parse_task_list(text)
        if args.journey:
            if args.history or args.all or args.topic:
                parser.error("--journey can't be used with --history, --all, or --topic")
            print(journeys.to_json(task_list, journeys.pick(table, task_list, args.today)))
            return
        if task_list.channel is Channel.SELF_DIRECTED:
            if args.history or args.all:
                parser.error("--history and --all are only for advised clients")
            ranked = messaging.rank_tasks(table, task_list, args.today, args.topic)
            print(messaging.to_json(task_list, ranked, args.topic))
            return
        if args.topic:
            parser.error("--topic is only for self-directed customers")
        plan = make_plan(table, task_list, args.today)
    except TaskListError as error:
        sys.exit(f"Can't use this task list: {error}")
    except messaging.TopicError as error:
        sys.exit(f"Can't use this topic: {error}")

    if args.history:  # save first, so nothing is shown without a record
        history.save(args.history, task_list, plan, datetime.now(UTC))
    if any(area.approved_on is None for area in table.areas.values()):
        print(f"DRAFT: task table {table.version} is not fully approved for client use\n")
    print("Next best steps")
    _print_steps(plan.next_steps)
    if plan.for_advisor:
        print("\nFor the advisor only")
        _print_steps(plan.for_advisor)
    print("\nProgress")
    _print_progress(table, plan)
    if args.all:
        print("\nEvery task")
        _print_every_task(plan)


def _print_steps(steps: Iterable[Recommendation]) -> None:
    for number, step in enumerate(steps, start=1):
        due = f" (due {step.due})" if step.due else ""
        print(f"  {number}. {step.message}{due}")
        print(f"     Why: {step.why}")


def _print_progress(table: TaskTable, plan: Plan) -> None:
    for area_id, area in table.areas.items():
        known = [item for item in plan.results if item.task.area == area_id and item.applies]
        if known:
            done = sum(item.status is Status.DONE for item in known)
            print(f"  {area.name:<26} {done} of {len(known)} done")


def _print_every_task(plan: Plan) -> None:
    for number, result in enumerate(plan.results, start=1):
        waiting = f"  (needs {', '.join(result.waiting_for)})" if result.waiting_for else ""
        print(f"  {number:>2}. {result.status:<8} {result.task.name}{waiting}")
