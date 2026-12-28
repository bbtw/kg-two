"""Command line: turn a client's facts into a task list."""

import argparse
from datetime import date
from pathlib import Path

from task_processor.definitions import load_definitions
from task_processor.facts import load_facts
from task_processor.processor import Channel, process, to_json


def main() -> None:
    """Print a client's task list as JSON."""
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("client", type=Path, help="JSON file of client facts")
    parser.add_argument("--client-id", help="internal ID, not a name; default: the file name")
    parser.add_argument(
        "--self-directed", action="store_true", help="the client has no advisor, and gets messages"
    )
    parser.add_argument("--tasks", type=Path, default=Path("tasks.yaml"))
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    args = parser.parse_args()
    facts = load_facts(args.client, args.today)
    client = args.client_id or args.client.stem
    channel = Channel.SELF_DIRECTED if args.self_directed else Channel.ADVISED
    print(to_json(process(load_definitions(args.tasks), facts, client, channel)), end="")
