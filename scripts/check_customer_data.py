"""Runs steps S1 and S6 of docs/experiment-plan.md on customer files, and prints totals only.

uv run python scripts/check_customer_data.py FOLDER --today 2026-11-15

FOLDER holds one JSON file per customer, in the same format as examples/. The script
doesn't send anything anywhere, and leaves out any group small enough to identify someone.
"""

import argparse
from collections import Counter
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import date
from hashlib import sha256
from pathlib import Path

import journey_engine.rules
import task_processor.rules
from journey_engine.messaging import State, rank_tasks
from journey_engine.task_list import TaskRow, parse_task_list
from journey_engine.tasks import Importance, Task, TaskTable, load_tasks
from task_processor.definitions import DefinitionTable, load_definitions
from task_processor.facts import FACT_TYPES, ClientFacts, load_facts
from task_processor.processor import Channel, missing_facts, process, to_json

TASKS_FILE = Path(__file__).parent.parent / "tasks.yaml"
FEWEST_CUSTOMERS = 100  # percentages of fewer would mislead
SMALLEST_GROUP = 10  # a smaller group could identify someone
OPEN_TARGET = 0.50  # S1: customers with an open task
DIFFER_LIMIT = 0.10  # S6: how often a simpler method can differ from the engine
ENGINE = "The engine"
SIMPLER_METHODS = ("Fixed checklist", "Known tasks first", "Close deadlines first")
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
    first_differs: Counter[str] = field(default_factory=Counter)  # by method
    top_three_differ: Counter[str] = field(default_factory=Counter)  # by method
    swaps: Counter[tuple[str, str]] = field(default_factory=Counter)  # last simple method, engine


@dataclass(frozen=True)
class Setup:
    table: TaskTable
    definitions: DefinitionTable
    order: tuple[str, ...]  # every task a message can be about, in the checklist's order
    measurable: frozenset[str]  # tasks we can see finished in our own data
    today: date


def message_tasks(table: TaskTable) -> list[Task]:
    """List the tasks a message can be about, most important first."""
    found = [
        task
        for task in table.tasks
        if task.phase <= table.self_directed_phase
        and not table.areas[task.area].intake
        and not task.calculates
    ]
    return sorted(found, key=lambda task: task.importance)


def live_test_tasks(setup: Setup) -> set[str]:
    """List the tasks S11 counts: important ones, without deadlines everyone is reminded of."""
    deadlines = {task.id for task in setup.definitions.definitions if task.due is not None}
    important = {task.id for task in setup.table.tasks if task.importance <= Importance.HIGH}
    return important - deadlines


def add_customer(totals: Totals, facts: ClientFacts, setup: Setup) -> None:
    """Run both apps for one customer and count the results."""
    made = process(setup.definitions, facts, "customer", Channel.SELF_DIRECTED)
    task_list = parse_task_list(to_json(made))
    ranked = rank_tasks(setup.table, task_list, setup.today)
    missing = missing_facts(setup.definitions, facts, Channel.SELF_DIRECTED)
    picks = simple_picks(setup.order, task_list.rows, setup.today)

    # Nothing is counted until all of the above has worked, so a bad file is never half counted.
    totals.customers += 1
    open_tasks = {item.task for item in ranked if item.state is State.OPEN}
    totals.open.update(open_tasks)
    totals.unknown.update(item.task for item in ranked if item.state is State.UNKNOWN)
    totals.asked.update(item.task for item in ranked if item.state is State.ASK)
    totals.with_open += bool(open_tasks)
    important = open_tasks & live_test_tasks(setup)
    totals.with_important += bool(important)
    totals.with_measurable += bool(important & setup.measurable)
    if not open_tasks:
        totals.gaps.update(facts_to_collect(missing, setup))

    # The simpler methods don't ask questions, so compare tasks only.
    engine = [item.task for item in ranked if item.state is not State.ASK]
    if not engine:
        totals.with_nothing_left += 1
        return
    for method, tasks in picks.items():
        totals.first_differs[method] += tasks[:1] != engine[:1]
        totals.top_three_differ[method] += tasks[:3] != engine[:3]
    last = picks[SIMPLER_METHODS[-1]]
    if last[0] != engine[0]:
        totals.swaps[last[0], engine[0]] += 1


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


def simple_picks(
    order: tuple[str, ...], rows: dict[str, TaskRow], today: date
) -> dict[str, list[str]]:
    """Rank a customer's tasks with each simpler method. Each adds one idea to the last."""
    left = [t for t in order if rows[t].applies is not False and not rows[t].completed]

    def certainty(task: str) -> int:
        row = rows[task]
        if not row.applies:
            return 2  # it may not be for them
        return 0 if row.completed is False else 1

    def is_later(task: str) -> bool:
        due = rows[task].due
        window = journey_engine.rules.DEADLINE_WINDOW_DAYS
        return due is None or (due - today).days > window

    # Sorting keeps ties in the checklist's order.
    keys: tuple[Callable[[str], tuple[int, ...]], ...] = (
        lambda task: (),
        lambda task: (certainty(task),),
        lambda task: (is_later(task), certainty(task)),
    )
    return {name: sorted(left, key=key) for name, key in zip(SIMPLER_METHODS, keys, strict=True)}


def share(count: int, total: int) -> str:
    """Write a count and percentage, unless it could point to a few people."""
    if count == 0:
        return "0"
    if 0 < count < SMALLEST_GROUP:
        return f"fewer than {SMALLEST_GROUP}"
    if 0 < total - count < SMALLEST_GROUP:
        return "nearly all"
    return f"{count:,} ({count / total:.1%})"


def report(totals: Totals, setup: Setup, bad_files: int, order_name: str) -> str:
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
        "## S1. Missing facts",
        "",
        f"**Customers with an `open` task: {share(totals.with_open, n)}.** Target: {target}.",
        "",
        f"- Nothing left to do: {share(totals.with_nothing_left, n)}",
        f"- An important `open` task that isn't a deadline: {share(totals.with_important, n)}",
    ]
    if setup.measurable:
        lines.append(f"- One of those that we can see finished: {share(totals.with_measurable, n)}")
    else:
        lines.append("- One of those that we can see finished: not counted (use --can-see-finished)")
    lines += [
        "",
        "Only the customers in the last line can be in the live test. Multiply that share by all",
        "your customers, and compare it with the table in S11.",
    ]
    without_open = n - totals.with_open
    with_message = n - totals.with_nothing_left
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
        "## S6. Compare methods on paper",
        "",
        f"Checklist order: {order_name}. How often each method differs from the engine, for the",
        f"{with_message:,} customers with something left to do:",
        "",
        *_table(
            ("Method", "First message", "Top three"),
            (
                (method, share(totals.first_differs[method], with_message),
                 share(totals.top_three_differ[method], with_message))
                for method in SIMPLER_METHODS
            ),
        ),
        "",
        f"**Simplest method that differs for fewer than {DIFFER_LIMIT:.0%}: {_simplest(totals)}.**",
    ]  # fmt: skip
    if swaps := _largest(totals.swaps, 5):
        lines += [
            "",
            f'Where "{SIMPLER_METHODS[-1]}" still differs:',
            "",
            *_table(
                ("It picks", "The engine picks", "Customers"),
                ((names[a], names[b], share(count, with_message)) for (a, b), count in swaps),
            ),
        ]
    return "\n".join(lines) + "\n"


def _simplest(totals: Totals) -> str:
    with_message = totals.customers - totals.with_nothing_left
    for method in SIMPLER_METHODS:
        if totals.first_differs[method] < DIFFER_LIMIT * with_message:
            return method
    return ENGINE


def _largest[T](counts: Counter[T], most: int) -> list[tuple[T, int]]:
    """The largest groups, without any that are too small to show."""
    return [(item, count) for item, count in counts.most_common(most) if count >= SMALLEST_GROUP]


def _table(heads: tuple[str, ...], rows: Iterable[tuple[str, ...]]) -> list[str]:
    return [f"| {' | '.join(row)} |" for row in (heads, ("---",) * len(heads), *rows)]


def _read_order(path: Path | None, table: TaskTable) -> tuple[str, ...]:
    expected = [task.id for task in message_tasks(table)]
    if path is None:
        return tuple(expected)
    order = path.read_text().split()
    if sorted(order) != sorted(expected):
        wrong = Counter(order)
        wrong.subtract(expected)
        listed = ", ".join(sorted(task for task, count in wrong.items() if count))
        raise SystemExit(f"{path.name} should list each first-phase task once. Check: {listed}")
    return tuple(order)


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
    parser.add_argument("--order", type=Path,
                        help="the checklist: one task id per line; default: by importance")  # fmt: skip
    parser.add_argument("--list-bad-files", type=Path, metavar="FILE",
                        help="write the names of files that can't be read here; "
                             "they may be customer IDs, so keep it private")  # fmt: skip
    args = parser.parse_args()

    if not args.folder.is_dir():
        parser.error(f"not a folder: {args.folder}")
    table = load_tasks(TASKS_FILE)
    order = _read_order(args.order, table)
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
    order_name = f"from {args.order.name}" if args.order else "importance, then tasks.yaml"
    print(report(totals, setup, len(bad_files), order_name), end="")


if __name__ == "__main__":
    main()
