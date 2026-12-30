"""Counts customers for docs/experiment-plan.md, and prints totals only.

uv run python scripts/check_customer_data.py FOLDER --today 2026-11-15

FOLDER holds one JSON file per customer, in the same format as examples/. The script
doesn't send anything anywhere, and leaves out any group small enough to identify someone.
"""

import argparse
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from hashlib import sha256
from pathlib import Path

import journey_engine.rules
import task_processor.rules
from journey_engine.ladder import pick, tasks_by_level
from journey_engine.task_list import TaskRow, parse_task_list
from journey_engine.tasks import Importance, Task, TaskTable, load_tasks
from task_processor.definitions import DefinitionTable, load_definitions
from task_processor.facts import FACT_TYPES, ClientFacts, load_facts
from task_processor.processor import Channel, missing_facts, process, to_json

TASKS_FILE = Path(__file__).parent.parent / "tasks.yaml"
FEWEST_CUSTOMERS = 100  # percentages of fewer would mislead
SMALLEST_GROUP = 10  # a smaller group could identify someone
OPEN_TARGET = 0.50  # customers with an open task
ALWAYS_REMINDED = "catch_up_payments"  # like a deadline, every group in a live test is told about it
JOURNEY = "emergency_savings"  # the area the journey test is about
# What load_facts and the checks raise when a file isn't in the right format.
BAD_FILE = (ValueError, TypeError, AttributeError, KeyError, ArithmeticError)


@dataclass
class Totals:
    customers: int = 0
    with_open: int = 0
    with_important: int = 0  # an open task that counts in the live test
    with_measurable: int = 0  # and that we can see finished
    with_nothing_left: int = 0
    open: Counter[str] = field(default_factory=Counter)  # by task
    unknown: Counter[str] = field(default_factory=Counter)  # by task
    asked: Counter[str] = field(default_factory=Counter)  # by question
    gaps: Counter[frozenset[str]] = field(default_factory=Counter)  # by the facts to collect
    levels: Counter[int] = field(default_factory=Counter)  # by level
    maybe_too_high: int = 0  # something below their level that we can't settle
    lowest_unsure: Counter[str] = field(default_factory=Counter)  # by task, for those customers
    in_journey: int = 0  # could be in the journey test, if they chose emergency savings
    in_journey_cushion: int = 0  # and would see the small cushion first in both card groups


@dataclass(frozen=True)
class Setup:
    table: TaskTable
    definitions: DefinitionTable
    order: tuple[str, ...]  # every task a message can be about, in the ladder's order
    measurable: frozenset[str]  # tasks we can see finished in our own data
    today: date


def message_tasks(table: TaskTable) -> list[Task]:
    """List the tasks a message can be about, in the ladder's order."""
    tasks = {task.id: task for task in table.tasks}
    return [
        task
        for task in (tasks[task_id] for level in table.levels for task_id in level.tasks)
        if task.phase <= table.self_directed_phase
        and not table.areas[task.area].intake
        and not task.calculates
    ]


def live_test_tasks(setup: Setup) -> set[str]:
    """List the tasks the live test counts: important, and not one we remind everyone of."""
    deadlines = {task.id for task in setup.definitions.definitions if task.due is not None}
    important = {task.id for task in setup.table.tasks if task.importance <= Importance.HIGH}
    return important - deadlines - {ALWAYS_REMINDED}


def add_customer(totals: Totals, facts: ClientFacts, setup: Setup) -> None:
    """Run both apps for one customer and count the results."""
    made = process(setup.definitions, facts, "customer", Channel.SELF_DIRECTED)
    task_list = parse_task_list(to_json(made))
    place = pick(setup.table, task_list, setup.today)
    steps = (*place.next, *place.meanwhile)
    missing = missing_facts(setup.definitions, facts, Channel.SELF_DIRECTED)
    unsure = unsure_below(setup, task_list.rows, place.number)
    chosen = pick(setup.table, task_list, setup.today, JOURNEY)
    first = next(iter((*chosen.next, *chosen.meanwhile)), None)
    has_month = task_list.rows["save_one_month"].completed is True

    # Nothing is counted until all of the above has worked, so a bad file is never half counted.
    totals.customers += 1
    open_tasks = {step.task for step in steps if step.is_open}
    totals.open.update(open_tasks)
    totals.unknown.update(step.task for step in steps if not step.is_open)
    totals.asked.update(step.task for step in place.questions)
    totals.with_open += bool(open_tasks)
    important = open_tasks & live_test_tasks(setup)
    totals.with_important += bool(important)
    totals.with_measurable += bool(important & setup.measurable)
    if not open_tasks:
        totals.gaps.update(facts_to_collect(missing, setup))

    totals.with_nothing_left += not steps
    if place.number:
        totals.levels[place.number] += 1
        totals.maybe_too_high += bool(unsure)
        totals.lowest_unsure.update(unsure[:1])
    if first and first.in_topic and not has_month:
        totals.in_journey += 1
        totals.in_journey_cushion += first.task == "save_small_cushion"


def unsure_below(setup: Setup, rows: dict[str, TaskRow], number: int | None) -> list[str]:
    """List the tasks below a customer's level that we can't settle, lowest first.

    If one of them is open, the customer belongs on a lower level. Small steps are left out,
    because the bigger task they lead to is already counted.
    """
    small = {task.id for task in setup.table.tasks if task.toward}
    return [
        task
        for on_level in tasks_by_level(setup.table, rows)[: (number or 1) - 1]
        for task in on_level
        if task in setup.order
        and task not in small
        and rows[task].applies is not False
        and not rows[task].completed
    ]


def facts_to_collect(missing: dict[str, frozenset[str]], setup: Setup) -> set[frozenset[str]]:
    """List each one or two facts that are all we need to answer another task.

    A task that is done once a decision is on file is left out when the decision is part of
    what's missing. Collecting it could show the task is done, but never that it is open.
    """
    decisions = {
        task.id: set() if task.done_when or task.self_directed_check else set(task.records)
        for task in setup.definitions.definitions
    }
    found = {
        missing[task]
        for task in setup.order
        if task in missing and 1 <= len(missing[task]) <= 2 and not missing[task] & decisions[task]
    }
    return {gap for gap in found if not any(other < gap for other in found)}


def share(count: int, total: int) -> str:
    """Write a count and percentage, unless it could point to a few people."""
    if count == 0:
        return "0"
    if 0 < count < SMALLEST_GROUP:
        return f"fewer than {SMALLEST_GROUP}"
    if 0 < total - count < SMALLEST_GROUP:
        return "nearly all"
    return f"{count:,} ({count / total:.1%})"


def report(totals: Totals, setup: Setup, bad_files: int) -> str:
    """Write the totals as Markdown, ready to paste into the plan."""
    n = totals.customers
    names = {task.id: task.name for task in setup.table.tasks}
    rules = (TASKS_FILE, journey_engine.rules.__file__, task_processor.rules.__file__)
    fingerprint = sha256(b"".join(Path(file).read_bytes() for file in rules)).hexdigest()[:8]
    is_met = totals.with_open >= OPEN_TARGET * n
    target = f"at least {OPEN_TARGET:.0%}, {'met' if is_met else 'not met'}"
    lines = [
        "# Customer data check",
        "",
        f"- Customers: {n:,}, as of {setup.today}",
        f"- Files that couldn't be read: {share(bad_files, n + bad_files)}",
        f"- Tasks: version {setup.table.version}, rules {fingerprint} (changes when a rule does)",
        f"- In a random sample, percentages of all customers are within {98 / n**0.5:.1f} points",
        "",
        "## Steps we know they need",
        "",
        f"**Customers with an `open` task: {share(totals.with_open, n)}.** Target: {target}.",
        "",
        f"- Nothing left to do: {share(totals.with_nothing_left, n)}",
        "- An important `open` task that isn't a deadline or a missed payment: "
        f"{share(totals.with_important, n)}",
    ]
    if setup.measurable:
        lines.append(f"- One of those that we can see finished: {share(totals.with_measurable, n)}")
    else:
        lines.append("- One of those that we can see finished: not counted (use --can-see-finished)")
    lines += [
        "",
        "Only the customers in the last line can be in the live test. Multiply that share by all",
        "your customers, and compare it with the last section of the plan.",
    ]
    without_open = n - totals.with_open
    on_level = sum(totals.levels.values())
    lines += [
        "",
        "Facts to collect. With just these, we could answer at least one more task for this many",
        "of the customers who have no `open` task. The answer could be open, done, or not for them.",
        "`specialist_answers` come from other engines, not from the customer.",
        "",
        *_table(
            ("Fact", "Customers"),
            (
                (" and ".join(sorted(gap)), share(count, without_open))
                for gap, count in _largest(totals.gaps, 10)
            ),
        ),
        "",
        "Every task, by how many customers would see it:",
        "",
        *_table(
            ("Task", "Importance", "Open", "Not sure"),
            (
                (task.name, task.importance.name.lower(), share(totals.open[task.id], n),
                 share(totals.unknown[task.id], n))
                for task in message_tasks(setup.table)
            ),
        ),
        "",
        "Questions we would ask. They don't count as `open` tasks:",
        "",
        *_table(
            ("Question", "Customers"),
            (
                (task.name, share(totals.asked[task.id], n))
                for task in setup.table.tasks
                if task.self_directed_ask
            ),
        ),
        "",
        "## Levels",
        "",
        f"**Customers on a level: {share(on_level, n)}.** The rest have nothing we know is open.",
        "",
        "A level may be too high when we can't answer something below it. If the answer turns out",
        "to be open, the customer belongs on that lower level.",
        "",
        f"**May be too high: {share(totals.maybe_too_high, on_level)}** of the customers on a level.",
        "The lowest task we couldn't answer for them:",
        "",
        *_table(
            ("Task", "Customers"),
            (
                (names[task], share(count, on_level))
                for task, count in _largest(totals.lowest_unsure, 10)
            ),
        ),
        "",
        "Where everyone is:",
        "",
        *_table(
            ("Level", "Customers"),
            (
                (_level_name(numbers, setup.table), share(count, n))
                for numbers, count in _pool_small(totals.levels)
            ),
        ),
        "",
        "## Journey test",
        "",
        f"**If they all chose emergency savings, {share(totals.in_journey, n)} could be in it.** Their",
        "first card would be about emergency savings, and we don't know of a month already saved.",
        "",
        "- Of those, start with the small cushion in both card groups: "
        f"{share(totals.in_journey_cushion, totals.in_journey)}",
        "",
        "For the real share, use a folder with only customers who chose emergency savings.",
    ]
    return "\n".join(lines) + "\n"


def _pool_small(levels: Counter[int]) -> list[tuple[tuple[int, ...], int]]:
    """Put small levels together, so nobody can work one out by subtracting the others."""
    smallest_first = sorted(levels, key=lambda number: (levels[number], number))
    pool: list[int] = []
    for number in smallest_first:
        if levels[number] >= SMALLEST_GROUP and (
            not pool or sum(levels[n] for n in pool) >= SMALLEST_GROUP
        ):
            break
        pool.append(number)
    rows = [((number,), levels[number]) for number in sorted(levels) if number not in pool]
    if pool:
        rows.append((tuple(sorted(pool)), sum(levels[number] for number in pool)))
    return rows


def _level_name(numbers: tuple[int, ...], table: TaskTable) -> str:
    if len(numbers) == 1:
        return f"{numbers[0]}. {table.levels[numbers[0] - 1].name}"
    return f"Levels {', '.join(map(str, numbers[:-1]))} and {numbers[-1]} together"


def _largest[T](counts: Counter[T], most: int) -> list[tuple[T, int]]:
    """The largest groups, without any that are too small to show."""
    return [(item, count) for item, count in counts.most_common(most) if count >= SMALLEST_GROUP]


def _table(heads: tuple[str, ...], rows: Iterable[tuple[str, ...]]) -> list[str]:
    return [f"| {' | '.join(row)} |" for row in (heads, ("---",) * len(heads), *rows)]


def main() -> None:
    """Check a folder of customer files and print the totals."""
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("folder", type=Path, help="one JSON file of facts per customer")
    parser.add_argument("--today", type=date.fromisoformat, default=date.today(),
                        help="the date the files were made")  # fmt: skip
    parser.add_argument("--leave-out", nargs="+", default=[], metavar="FACT",
                        help="facts we only partly know, such as cash_reserve")  # fmt: skip
    parser.add_argument("--can-see-finished", nargs="+", default=[], metavar="TASK",
                        help="tasks our own data shows being finished")  # fmt: skip
    parser.add_argument("--list-bad-files", type=Path, metavar="FILE",
                        help="write the names of files that can't be read here; "
                             "they may be customer IDs, so keep it private")  # fmt: skip
    args = parser.parse_args()

    if not args.folder.is_dir():
        parser.error(f"not a folder: {args.folder}")
    table = load_tasks(TASKS_FILE)
    order = tuple(task.id for task in message_tasks(table))
    if unknown := set(args.leave_out) - FACT_TYPES.keys():
        parser.error(f"not facts: {', '.join(sorted(unknown))}")
    if unknown := set(args.can_see_finished) - set(order):
        parser.error(f"not first-phase tasks: {', '.join(sorted(unknown))}")
    setup = Setup(
        table, load_definitions(TASKS_FILE), order, frozenset(args.can_see_finished), args.today
    )

    totals, bad_files = Totals(), []
    for path in sorted(args.folder.glob("*.json")):
        try:
            facts = load_facts(path, args.today)
            kept = {name: fact for name, fact in facts.facts.items() if name not in args.leave_out}
            add_customer(totals, ClientFacts(kept, args.today), setup)
        except BAD_FILE:  # the message could hold a customer's details, so don't print it
            bad_files.append(path.name)
    if args.list_bad_files:
        args.list_bad_files.write_text("".join(f"{name}\n" for name in bad_files))
    if totals.customers < FEWEST_CUSTOMERS:
        raise SystemExit(
            f"Read {totals.customers} files and couldn't read {len(bad_files)}. This needs at least "
            f"{FEWEST_CUSTOMERS} customers. To see what is wrong with a file, run task-processor on it."
        )
    print(report(totals, setup, len(bad_files)), end="")


if __name__ == "__main__":
    main()
