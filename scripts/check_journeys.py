"""Counts how many real customers we can place on a journey, and prints totals only.

uv run python scripts/check_journeys.py FOLDER --today 2026-11-15

This is the first check in docs/journeys-draft.md. FOLDER holds one JSON file per customer, in
the same format as examples/. The script doesn't send anything anywhere, and leaves out any
group small enough to identify someone.
"""

import argparse
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from hashlib import sha256
from pathlib import Path

import journey_engine.rules
import task_processor.rules
from check_customer_data import (
    BAD_FILE,
    FEWEST_CUSTOMERS,
    SMALLEST_GROUP,
    TASKS_FILE,
    _largest,
    _table,
    share,
)
from journey_engine.journeys import pick
from journey_engine.task_list import parse_task_list
from journey_engine.tasks import TaskTable, load_tasks
from task_processor.definitions import DefinitionTable, load_definitions
from task_processor.facts import FACT_TYPES, ClientFacts, add_months, load_facts
from task_processor.processor import Channel, missing_for_journey, process, to_json

PLACED_TARGET = 0.50  # customers placed from facts, not a guess
OLD_ANSWER_MONTHS = 12
PARTNER = "Their partner's facts, or an advisor's confirmation"
HOUSEHOLDS = {False: "Single", True: "Has a partner", None: "We don't know"}


@dataclass
class Placed:
    customers: int = 0
    certain: Counter[str] = field(default_factory=Counter)  # by journey
    guessed: Counter[str] = field(default_factory=Counter)  # by journey
    households: Counter[bool | None] = field(default_factory=Counter)  # by whether they have a partner
    households_certain: Counter[bool | None] = field(default_factory=Counter)
    finished: int = 0  # no step left
    old_answers: int = 0  # certain, but not without an answer over a year old
    gaps: Counter[str] = field(default_factory=Counter)  # all that is missing to be sure
    missing: Counter[str] = field(default_factory=Counter)  # each fact, whatever else is missing


def add_customer(
    totals: Placed, facts: ClientFacts, table: TaskTable, definitions: DefinitionTable, channel: Channel
) -> None:
    """Place one customer and count the result."""
    made = process(definitions, facts, "customer", channel)
    picked = pick(table, parse_task_list(to_json(made)), facts.today)
    missing = missing_for_journey(definitions, facts, channel)
    oldest = add_months(facts.today, -OLD_ANSWER_MONTHS)
    recent = {k: v for k, v in facts.facts.items() if v.as_of > oldest or k == "birth_date"}
    without_old = process(definitions, ClientFacts(recent, facts.today), "customer", channel)

    # Nothing is counted until all of the above has worked, so a bad file is never half counted.
    has_partner = facts.value("has_partner")
    totals.customers += 1
    totals.households[has_partner] += 1
    totals.households_certain[has_partner] += made.journey_certain
    totals.finished += not any(item.in_journey for item in picked.next)
    if made.journey_certain:
        totals.certain[made.journey] += 1
        totals.old_answers += not without_old.journey_certain
        return
    totals.guessed[made.journey] += 1
    totals.missing.update(missing or {PARTNER})
    if len(missing) <= 2:
        totals.gaps[" and ".join(sorted(missing)) or PARTNER] += 1


def report(totals: Placed, table: TaskTable, today: date, channel: Channel, bad_files: int) -> str:
    """Write the totals as Markdown."""
    n = totals.customers
    certain, not_sure = totals.certain.total(), totals.guessed.total()
    rules = (TASKS_FILE, journey_engine.rules.__file__, task_processor.rules.__file__)
    fingerprint = sha256(b"".join(Path(file).read_bytes() for file in rules)).hexdigest()[:8]
    met = "met" if certain >= PLACED_TARGET * n else "not met"
    lines = [
        "# Can we place real customers?",
        "",
        f"- Customers: {n:,} {channel.replace('_', '-')}, as of {today}",
        f"- Files that couldn't be read: {share(bad_files, n + bad_files)}",
        f"- Tasks: version {table.version}, rules {fingerprint} (changes when a rule does)",
        f"- In a random sample, percentages of all customers are within {98 / n**0.5:.1f} points",
        "",
        f"**Placed from facts: {share(certain, n)}.** Target: at least {PLACED_TARGET:.0%}, {met}.",
        "",
        f"- A guess, because a missing fact could change it: {share(not_sure, n)}",
        f"- Placed from facts, but only with an answer over a year old: {share(totals.old_answers, n)}",
        f"- On a journey with no step left: {share(totals.finished, n)}",
        "",
        "## Customers on each journey",
        "",
        *_table(
            ("Journey", "From facts", "A guess"),
            (
                (journey.name, share(totals.certain[journey.id], n), share(totals.guessed[journey.id], n))
                for journey in table.journeys
            ),
        ),
        "",
        "## Single customers and couples",
        "",
        "Fewer couples can be placed from facts, however much we collect, because we have only one",
        "partner's facts.",
        "",
        *_table(
            ("Do they have a partner?", "Customers", "Placed from facts, out of these"),
            (
                (name, share(size, n), share(totals.households_certain[has_partner], size))
                for has_partner, name in HOUSEHOLDS.items()
                if (size := totals.households[has_partner]) >= SMALLEST_GROUP
            ),
        ),
    ]
    if not_sure:
        lines += [
            "",
            "## What would make us sure",
            "",
            f"For the {share(not_sure, n)} we aren't sure about. An answer can raise one more",
            "question, such as when someone who hasn't retired plans to.",
            "",
            *_table(
                ("All that's missing now", "Customers"),
                ((gap, share(count, not_sure)) for gap, count in _largest(totals.gaps, 10)),
            ),
            "",
            "Every fact that's missing, even if others are too:",
            "",
            *_table(
                ("Fact", "Customers"),
                ((fact, share(count, not_sure)) for fact, count in _largest(totals.missing, 10)),
            ),
        ]
    return "\n".join(lines) + "\n"


def main() -> None:
    """Place every customer in a folder and print the totals."""
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("folder", type=Path, help="one JSON file of facts per customer")
    parser.add_argument("--today", type=date.fromisoformat, default=date.today(),
                        help="the date the files were made")  # fmt: skip
    parser.add_argument("--advised", action="store_true",
                        help="these customers have an advisor; run them separately")  # fmt: skip
    parser.add_argument("--leave-out", nargs="+", default=[], metavar="FACT",
                        help="facts we only partly know, such as cash_reserve")  # fmt: skip
    parser.add_argument("--list-bad-files", type=Path, metavar="FILE",
                        help="write the names of files that can't be read here; "
                             "they may be customer IDs, so keep it private")  # fmt: skip
    args = parser.parse_args()
    if not args.folder.is_dir():
        parser.error(f"not a folder: {args.folder}")
    if unknown := set(args.leave_out) - FACT_TYPES.keys():
        parser.error(f"not facts: {', '.join(sorted(unknown))}")

    table, definitions = load_tasks(TASKS_FILE), load_definitions(TASKS_FILE)
    channel = Channel.ADVISED if args.advised else Channel.SELF_DIRECTED
    totals, bad_files = Placed(), []
    for path in sorted(args.folder.glob("*.json")):
        try:
            facts = load_facts(path, args.today)
            kept = {name: fact for name, fact in facts.facts.items() if name not in args.leave_out}
            add_customer(totals, ClientFacts(kept, args.today), table, definitions, channel)
        except BAD_FILE:  # the message could hold a customer's details, so don't print it
            bad_files.append(path.name)
    if args.list_bad_files:
        args.list_bad_files.write_text("".join(f"{name}\n" for name in bad_files))
    if totals.customers < FEWEST_CUSTOMERS:
        raise SystemExit(
            f"Read {totals.customers} files and couldn't read {len(bad_files)}. This needs at least "
            f"{FEWEST_CUSTOMERS} customers. To see what is wrong with a file, run task-processor on it."
        )
    print(report(totals, table, args.today, channel, len(bad_files)), end="")


if __name__ == "__main__":
    main()
