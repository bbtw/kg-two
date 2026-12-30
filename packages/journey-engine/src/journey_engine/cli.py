"""Command line: show where a client is on the ladder, and what to do next."""

import argparse
import sys
from collections.abc import Iterable
from datetime import UTC, date, datetime
from pathlib import Path

from journey_engine import history, ladder
from journey_engine.ladder import Place, Step
from journey_engine.task_list import Channel, TaskListError, parse_task_list
from journey_engine.tasks import TaskTable, TopicError, load_tasks


def main() -> None:
    """Print one client's level and next steps, as JSON if they are self-directed."""
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("task_list", help="JSON task list, or - to read it from a pipe")
    parser.add_argument("--tasks", type=Path, default=Path("tasks.yaml"))
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    parser.add_argument("--history", type=Path, help="file to add this result to")
    parser.add_argument("--topic", help="what a self-directed customer picked to explore")
    parser.add_argument(
        "--one-card", action="store_true",
        help="leave out the small steps, for a self-directed customer in the one-card group",
    )  # fmt: skip
    parser.add_argument("--json", action="store_true", help="print JSON for an advised client too")
    args = parser.parse_args()
    if args.json and args.history:
        parser.error("--json can't be used with --history, which saves the words shown")

    table = load_tasks(args.tasks)
    text = sys.stdin.read() if args.task_list == "-" else Path(args.task_list).read_text()
    try:
        task_list = parse_task_list(text)
        is_advised = task_list.channel is Channel.ADVISED
        if args.history and not is_advised:
            parser.error("--history is only for advised clients")
        if args.topic and is_advised:
            parser.error("--topic is only for self-directed customers")
        if args.one_card and is_advised:
            parser.error("--one-card is only for self-directed customers")
        place = ladder.pick(table, task_list, args.today, args.topic, args.one_card)
    except TaskListError as error:
        sys.exit(f"Can't use this task list: {error}")
    except TopicError as error:
        sys.exit(f"Can't use this topic: {error}")

    if args.json or not is_advised:
        print(ladder.to_json(table, task_list, place))
        return
    if args.history:  # save first, so nothing is shown without a record
        history.save(args.history, task_list, place, datetime.now(UTC))
    if any(area.approved_on is None for area in table.areas.values()):
        print(f"DRAFT: task table {table.version} is not fully approved for client use\n")
    _print_place(table, place)


def _print_place(table: TaskTable, place: Place) -> None:
    if place.level:
        print(f"Level {place.number} of {len(table.levels)}: {place.level.name}")
        print(f"Why: {place.level.why}")
    else:
        print("No level: nothing we know of is open")
    for title, steps in (
        ("Next steps", place.next),
        ("In the meantime", place.meanwhile),
        ("Questions", place.questions),
    ):
        if shown := [step for step in steps if not step.advisor]:
            print(f"\n{title}")
            _print_steps(shown)
    if place.for_advisor:
        print("\nFor the advisor only")
        _print_steps(place.for_advisor)


def _print_steps(steps: Iterable[Step]) -> None:
    for number, step in enumerate(steps, start=1):
        due = f" (due {step.due})" if step.due else ""
        print(f"  {number}. {step.message}{due}")
        print(f"     Why: {step.why}")
