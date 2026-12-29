"""Builds the review sheet and the explaining sheet for J2 in docs/experiment-plan.md.

uv run python scripts/build_advisor_packet.py

Advisors correct the journeys on 3-journeys.html. Once they approve them, people who explain cards
today use 4-explain.html. The customers come from docs/advisor-packet/customers.yaml, and their steps
from the code, so the pages always match it. A page you've already sent out doesn't change, so keep a
copy of what you sent.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from html import escape
from pathlib import Path
from string import ascii_uppercase
from typing import Any

import yaml
from journey_engine.journeys import pick
from journey_engine.rules import DEADLINE_WINDOW_DAYS
from journey_engine.task_list import parse_task_list
from journey_engine.tasks import Journey, TaskTable, load_tasks
from task_processor import rules
from task_processor.definitions import DefinitionTable, load_definitions
from task_processor.facts import ClientFacts, add_months, parse_facts
from task_processor.processor import Channel, process, to_json

ROOT = Path(__file__).parent.parent
FOLDER = ROOT / "docs" / "advisor-packet"
TASKS_FILE = ROOT / "tasks.yaml"
STEPS_SHOWN = 3

SITUATIONS = {
    "back_on_track": "Behind on payments, or spending more than they take home",
    "pay_off_expensive_debt": f"Has debt at {rules.HIGH_INTEREST_PCT}% interest or more",
    "make_the_money_last": "Retired",
    "get_ready_to_retire": "Plans to retire within 5 years",
    "build_a_safety_net": "Emergency savings are below their goal",
    "save_enough_for_retirement": "Everyone else",
}
PLANNED = {  # steps we want to add, which aren't in the code yet
    "pay_off_expensive_debt": "Save a small cushion, as the first step",
    "get_ready_to_retire": "Draft a withdrawal plan, as the last step",
    "build_a_safety_net": "Save a small cushion, as the first step",
}
COVERAGE = {
    "medicare": "Medicare.",
    "employer": "Through work.",
    "other": "Buys their own.",
    "none": "None.",
}


@dataclass(frozen=True)
class Question:
    text: str
    now: str  # what we do today
    options: tuple[str, ...]
    examples: tuple[str, ...] = ()  # customers to show with it, by id


QUESTIONS = (
    Question(
        "How big should the small cushion be, before the match and the debt?",
        "We plan to use $500.",
        ("$500", "$1,000", "A month of essentials", "No cushion first"),
    ),
    Question(
        "What interest rate makes a debt expensive?",
        f"Now: {rules.HIGH_INTEREST_PCT}% or more. Published cutoffs run from 5% to 10%.",
        ("5%", "8%", "10%"),
    ),
    Question(
        "How much card balance should put someone on the debt journey?",
        "Now: any amount, even $20.",
        ("Any amount", "More than $500", "More than a month of pay"),
        ("twenty_dollars_left",),
    ),
    Question(
        "How far over their take-home pay should someone be before spending comes first?",
        "Now: any amount, even $1.",
        ("Any amount", "5% or more", "10% or more"),
        ("one_dollar_over", "overspending_parent"),
    ),
    Question(
        "Should someone who is overspending still be told about a match they're missing?",
        "Now: no. It doesn't show until spending is fixed. Both customers in the question above are "
        "missing one.",
        ("Yes, first", "Yes, second", "No"),
    ),
    Question(
        "Someone retires within 5 years and has a 24% card. Which comes first?",
        "Now: the debt, and nothing about retirement shows until it's paid.",
        ("The debt", "Getting ready to retire", "Both together"),
        ("debt_near_retirement",),
    ),
    Question(
        "Someone retires within 5 years and has little emergency savings. Should saving be a step?",
        "Now: no.",
        ("Yes, early on", "Yes, later", "No"),
        ("retiring_without_savings",),
    ),
)
EXAMPLES = tuple(customer for question in QUESTIONS for customer in question.examples)


@dataclass(frozen=True)
class Customer:
    number: int
    id: str
    tests: str  # why they are here
    expected: str  # the journey we expect
    facts: ClientFacts


@dataclass(frozen=True)
class Step:
    name: str
    is_sure: bool  # False when they may not need it
    due: date | None


@dataclass(frozen=True)
class Result:
    customer: Customer
    journey: Journey
    certain: bool
    steps: tuple[Step, ...]  # the first few they'd see


def load_customers(path: Path) -> list[Customer]:
    """Read the made-up customers, filling in what they have in common."""
    raw: dict[str, Any] = yaml.safe_load(path.read_text())
    today = date.fromisoformat(raw["today"])
    customers = []
    for number, item in enumerate(raw["customers"], start=1):
        usual = {} if item.get("only_these_facts") else raw["usual"]
        facts = {
            name: {"value": value, "as_of": raw["today"], "source": "made up"}
            for name, value in {**usual, **item["facts"]}.items()
            if value is not None
        }
        customers.append(
            Customer(number, item["id"], item["tests"], item["journey"], parse_facts(facts, today))
        )
    return customers


def run(customers: list[Customer], table: TaskTable, definitions: DefinitionTable) -> list[Result]:
    """Find each customer's journey and first steps."""
    names = {task.id: task.name for task in table.tasks}
    results = []
    for customer in customers:
        today = customer.facts.today
        made = process(definitions, customer.facts, customer.id, Channel.SELF_DIRECTED)
        picked = pick(table, parse_task_list(to_json(made)), today)
        steps = [Step(names[t.task], t.is_open, t.due) for t in (*picked.next, *picked.others)]
        results.append(Result(customer, picked.journey, picked.certain, tuple(steps[:STEPS_SHOWN])))
    return results


# --- What we know about a customer, in words --------------------------------


def describe(facts: ClientFacts) -> list[tuple[str, str]]:
    """List every fact an advisor needs, and what we don't know."""
    get = facts.value
    rows = [
        ("About them", _about(facts)),
        ("Work", _work(facts)),
        ("Income", _income(facts)),
        ("Spending", _spending(facts)),
        ("Emergency savings", _emergency_savings(facts)),
        ("Debts", _debts(facts)),
        ("Plan at work", _workplace_plan(facts)),
        ("Retirement savings", _retirement_savings(facts)),
        ("Social Security", _social_security(facts)),
        ("Pension", _pension(facts)),
        ("Health coverage", COVERAGE.get(get("health_coverage"), "") if _is_near(facts) else ""),
        ("We don't know", _unknowns(facts)),
    ]
    return [(label, text) for label, text in rows if text]


def _age(facts: ClientFacts) -> int:
    return _years(facts.value("birth_date"), facts.today)


def _years(born: date, today: date) -> int:
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def _is_near(facts: ClientFacts) -> bool:
    return bool(facts.value("retired")) or _age(facts) >= 60


def _money(amount: float) -> str:
    return f"${amount:,.0f}"


def _about(facts: ClientFacts) -> str:
    partner = {True: "Has a partner.", False: "Single."}.get(facts.value("has_partner"), "")
    ages = [_years(born, facts.today) for born in (facts.value("children_birth_dates") or {}).values()]
    children = f"{'Children' if len(ages) > 1 else 'Child'} aged {' and '.join(map(str, ages))}." if ages else ""
    return " ".join(filter(None, (f"Age {_age(facts)}.", partner, children)))


def _work(facts: ClientFacts) -> str:
    retired, goal_age = facts.value("retired"), facts.value("retirement_age_goal")
    if retired is None:
        return ""
    if retired:
        return "Retired."
    job = "Works for themselves." if facts.value("income_without_withholding") else "Works."
    if goal_age is None:
        return job
    planned = add_months(facts.value("birth_date"), int(goal_age * 12))
    return f"{job} Plans to retire at {goal_age}, in {planned:%B %Y}."


def _income(facts: ClientFacts) -> str:
    income, take_home = facts.value("income"), facts.value("take_home_pay")
    if income is None:
        return ""
    listed = ", ".join(f"{name}: {_money(amount)} a year" for name, amount in income.items())
    after = f" Takes home {_money(take_home)}." if take_home is not None else ""
    return f"{listed[0].upper()}{listed[1:]}.{after}"


def _spending(facts: ClientFacts) -> str:
    essential, optional = facts.value("essential_spending"), facts.value("optional_spending")
    if essential is None or optional is None:
        return ""
    return (
        f"{_money(essential + optional)} a year: {_money(essential)} on essentials and "
        f"{_money(optional)} on everything else."
    )


def _emergency_savings(facts: ClientFacts) -> str:
    cash, goal = facts.value("cash_reserve"), facts.value("emergency_savings_goal")
    return "" if cash is None else f"{_money(cash)}. Their goal is {_money(goal)}."


def _debts(facts: ClientFacts) -> str:
    debts = facts.value("debts")
    if debts is None:
        return ""
    if not debts:
        return "None."
    listed = ". ".join(
        f"{name}: {_money(debt['balance'])} at {debt['rate_pct']}%" for name, debt in debts.items()
    )
    behind = facts.value("behind_on_payments")
    return f"{listed}. {'Behind on payments.' if behind else 'Up to date on payments.'}"


def _workplace_plan(facts: ClientFacts) -> str:
    has_plan, contribution = facts.value("has_workplace_plan"), facts.value("contribution_pct")
    if has_plan is None or facts.value("retired"):
        return ""
    if not has_plan:
        return "None."
    joined = f"Puts in {contribution}% of pay." if contribution else "Hasn't joined."
    return f"{joined} The employer matches up to {facts.value('match_limit_pct')}%."


def _retirement_savings(facts: ClientFacts) -> str:
    accounts = facts.value("retirement_accounts")
    listed = [f"{name}: {_money(balance)}." for name, balance in accounts.items()] or ["None."]
    if saved := facts.value("total_savings_pct"):
        listed.append(f"Saves {saved}% of pay in all, including any match.")
    if spending := facts.value("retirement_spending_goal"):
        listed.append(f"Wants to spend {_money(spending)} a year in retirement.")
    for name, is_named in (facts.value("beneficiary_on_file") or {}).items():
        listed.append(f"The {name} has {'a' if is_named else 'no'} beneficiary on file.")
    withdrawal = (facts.value("specialist_answers") or {}).get("take_rmd")
    if withdrawal and withdrawal["completed"] is False:
        listed.append("Hasn't finished taking this year's required withdrawal.")
    return " ".join(listed)


def _social_security(facts: ClientFacts) -> str:
    estimate, claimed = facts.value("social_security_estimate"), facts.value("social_security_claimed")
    expected = f"Expects {_money(estimate)} a year." if estimate else ""
    status = {True: "Already claimed.", False: "Hasn't claimed yet."}.get(claimed, "")
    return " ".join(filter(None, (expected, status)))


def _pension(facts: ClientFacts) -> str:
    amount, to_start = facts.value("pension_estimate"), facts.value("pension_to_start")
    if amount is None:
        return ""
    if not amount:
        return "None."
    return f"{_money(amount)} a year. {'Not started yet.' if to_start else 'Already started.'}"


def _unknowns(facts: ClientFacts) -> str:
    get = facts.value
    retired = get("retired")
    asked = [
        (retired is None, "whether they've retired"),
        (get("has_partner") is None, "whether they have a partner"),
        (bool(get("has_partner")), "their partner's pay, savings, and debts"),
        (get("income") is None, "their income and spending"),
        (get("cash_reserve") is None, "their emergency savings"),
        (get("debts") is None, "their debts"),
        (get("pension_estimate") is None, "whether they have a pension"),
        (retired is False and get("retirement_age_goal") is None, "when they plan to retire"),
        (
            retired is False and get("retirement_spending_goal") is None,
            "how much they want to spend in retirement",
        ),
        (
            retired is False and get("social_security_estimate") is None,
            "their Social Security estimate",
        ),
        (retired is False, "whether they've chosen pre-tax or Roth, or an investment mix"),
        (bool(get("has_student_loans")), "which student loan plan they're on"),
        (
            bool(get("retirement_accounts")) and get("beneficiary_on_file") is None,
            "whether their accounts have a beneficiary",
        ),
        (retired is not False, "whether they have a withdrawal plan"),
    ]
    listed = [text for is_missing, text in asked if is_missing]
    words = "; ".join(listed)
    return f"{words[0].upper()}{words[1:]}."


# --- The sheets --------------------------------------------------------------

STYLE = """
:root { color-scheme: light; --ink: #1b2430; --soft: #55606e; --deep: #173a80; --pale: #eef3fc; --line: #b9c5d8; }
* { box-sizing: border-box; }
body { margin: 0 auto; max-width: 860px; padding: 32px 24px 64px; background: #fff; color: var(--ink); font: 16px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }
h1 { break-after: avoid; margin: 0 0 12px; font-size: 30px; line-height: 1.2; color: var(--deep); }
h2 { margin: 0 0 10px; font-size: 20px; line-height: 1.3; color: var(--deep); }
h3 { margin: 0 0 6px; font-size: 16px; }
p { margin: 0 0 12px; max-width: 42em; }
.intro { margin-bottom: 28px; padding: 18px 20px; background: var(--pale); border-radius: 8px; }
.intro ol, .intro ul { margin: 0 0 12px; padding-left: 22px; } .intro > :last-child { margin-bottom: 0; }
article { margin-bottom: 28px; padding-top: 18px; border-top: 2px solid var(--deep); break-inside: avoid; }
dl { display: grid; grid-template-columns: 160px minmax(0, 1fr); gap: 3px 16px; margin: 0 0 14px; font-size: 15px; }
dt { color: var(--soft); } dd { margin: 0; }
table { width: 100%; border-collapse: collapse; margin-bottom: 12px; font-size: 15px; }
th, td { padding: 7px 10px; border: 1px solid var(--line); text-align: left; vertical-align: top; }
thead th { background: var(--pale); }
.unsure { display: block; color: var(--soft); font-size: 14px; }
.choices { display: flex; flex-wrap: wrap; gap: 4px 22px; margin: 0 0 10px; } .choices b { flex-basis: 100%; }
.write { height: 34px; margin: 0 0 12px; border-bottom: 1px solid var(--line); }
.order th:first-child { width: 36px; } .order th:last-child { width: 110px; }
.example { break-inside: avoid; margin: 0 0 14px; padding: 12px 14px; border: 1px solid var(--line); border-radius: 8px; }
.example ol { margin: 0; padding-left: 22px; } .example p { margin-bottom: 4px; }
.why { margin-bottom: 14px; padding: 10px 14px; background: var(--pale); border-radius: 8px; } .why p { margin-bottom: 4px; }
@media (max-width: 560px) { dl { grid-template-columns: 1fr; } dd { margin-bottom: 6px; } }
@media print { body { max-width: none; padding: 0; font-size: 13px; } .intro, .why, thead th { print-color-adjust: exact; } }
"""


def _page(title: str, intro: str, body: Iterable[str]) -> str:
    return (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{escape(title)}</title>\n<style>{STYLE}</style>\n</head>\n<body>\n"
        f'<h1>{escape(title)}</h1>\n<div class="intro">\n{intro}\n</div>\n' + "\n".join(body) + "\n</body>\n</html>\n"
    )


def _facts(customer: Customer) -> str:
    return f"<h2>Customer {customer.number}</h2>\n{_fact_list(customer)}"


def _fact_list(customer: Customer) -> str:
    rows = "".join(
        f"<dt>{escape(label)}</dt><dd>{escape(text)}</dd>" for label, text in describe(customer.facts)
    )
    return f"<dl>{rows}</dl>"


def _choices(question: str, options: Iterable[str]) -> str:
    boxes = "".join(f"<span>☐ {escape(option)}</span>" for option in options)
    return f'<p class="choices"><b>{escape(question)}</b>{boxes}</p>'


def _step(step: Step) -> str:
    due = f", due {step.due:%B} {step.due.day}" if step.due else ""
    unsure = "" if step.is_sure else '<span class="unsure">We aren’t sure they need this</span>'
    return f"{escape(step.name)}{due}{unsure}"


WRITE = '<div class="write"></div>'
ABOUT_THE_CUSTOMERS = (
    "<p>The customers are made up. Pretend today is <b>{today}</b>. They manage their own money, and use us "
    "without an advisor. For someone with a partner, we have only their own facts, not their partner’s.</p>"
)


def _today(results: list[Result]) -> str:
    day = results[0].customer.facts.today
    return f"{day:%B} {day.day}, {day.year}"


def review_sheet(results: list[Result], table: TaskTable) -> str:
    """Advisors correct the journeys, their order, and the limits. It needs no other sheet."""
    names = {task.id: task.name for task in table.tasks}
    intro = (
        "<p>We’re building something that gives a customer the next steps an advisor would recommend. It "
        "puts each customer on one of six “journeys”, and each journey is a short list of steps in order. "
        "This is our draft, and no advisor has approved it. <b>Please tell us what you’d change.</b> No "
        "customer sees a journey until an advisor approves it.</p>"
        "<p>There are three parts: which journey comes first, the steps in each one, and some questions "
        "about where to draw the line.</p>"
        "<ul><li>Steps that are done, or aren’t for that customer, are skipped.</li>"
        f"<li>A deadline within {DEADLINE_WINDOW_DAYS} days always goes first.</li>"
        "<li>Steps from other journeys don’t show until the customer moves on.</li>"
        "<li>After their journey’s steps, they see single suggestions, such as naming a beneficiary.</li>"
        "<li>We’re keeping to saving, debt, and retirement. For now, we’re leaving out life and disability "
        "insurance, wills, taxes, and paying for education.</li>"
        "<li>Please work alone, so we get your own view.</li></ul>"
        "<p>Print this or save it as a PDF, and write on it. Your name: ______________________</p>"
    )
    situations = "".join(
        f"<tr><td>{n}</td><td>{escape(SITUATIONS[j.id])}</td><td>{escape(j.name)}</td><td></td></tr>"
        for n, j in enumerate(table.journeys, start=1)
    )
    body = [
        "<h1>Part 1: Which journey comes first</h1>",
        ("<article>\n<p>We check these from top to bottom, and <b>the first one that fits is theirs</b>. "
        "Someone who fits two gets the higher one.</p>\n"
        '<table class="order"><thead><tr><th></th><th>Situation</th><th>Journey</th><th>Your order</th></tr>'
        f"</thead><tbody>{situations}</tbody></table>\n"
        "<p><b>What order would you put them in, and why? Is a situation missing?</b></p>\n"
        f"{WRITE}{WRITE}\n</article>"),
        "<h1>Part 2: The steps in each journey</h1>",
    ]
    for number, journey in enumerate(table.journeys, start=1):
        steps = "".join(f"<li>{escape(names[step])}</li>" for step in journey.steps)
        planned = (
            f"<p><b>We also plan to add:</b> {escape(PLANNED[journey.id])}.</p>\n"
            if journey.id in PLANNED
            else ""
        )
        change = _choices(
            "What would you change?", ("Nothing", "Add a step", "Remove a step", "Move a step", "Something else")
        )
        harm = _choices("Could this leave anyone worse off?", ("No", "Yes. Who, and how?"))
        body.append(
            f"<article>\n<h2>{number}. {escape(journey.name)}</h2>\n"
            f"<p><b>Who it’s for:</b> {escape(SITUATIONS[journey.id])}</p>\n<ol>{steps}</ol>\n{planned}"
            f"<p><b>Why this order:</b> {escape(journey.why)}.</p>\n"
            f"{change}\n{WRITE}\n{harm}\n{WRITE}\n</article>"
        )
    body += [
        "<h1>Part 3: Where to draw the line</h1>",
        (f"{ABOUT_THE_CUSTOMERS.format(today=_today(results))}"
        "<p>Some questions come with a customer, and the first steps they’d see now. “We aren’t sure they need "
        "this” means a fact is missing, so they’d see something like “check whether”.</p>"),
    ]
    by_id = {result.customer.id: result for result in results}
    letters = dict(zip(EXAMPLES, ascii_uppercase, strict=False))
    for question in QUESTIONS:
        shown = "\n".join(_example(letters[name], by_id[name]) for name in question.examples)
        body.append(
            f"<article>\n<h2>{escape(question.text)}</h2>\n<p>{escape(question.now)}</p>\n{shown}\n"
            f"{_choices('Your answer', (*question.options, 'Something else'))}\n{WRITE}\n</article>"
        )
    body.append(f"<article>\n<h2>Is there anything else you’d change?</h2>\n{WRITE}{WRITE}\n</article>")
    return _page("What would you change about these six journeys?", intro, body)


def _example(letter: str, result: Result) -> str:
    steps = "".join(f"<li>{_step(step)}</li>" for step in result.steps)
    return (
        f'<div class="example"><h3>Customer {letter}</h3>\n{_fact_list(result.customer)}\n'
        f"<p><b>What they’d see now</b> ({escape(result.journey.name)}):</p><ol>{steps}</ol></div>"
    )


def explain_sheet(results: list[Result]) -> str:
    """People who explain cards today say why a customer got their first step."""
    intro = (
        "<p>This one is for people who explain our cards today, not for the advisors.</p>"
        f"{ABOUT_THE_CUSTOMERS.format(today=_today(results))}"
        "<p>Each customer is on a “journey”, which comes with a reason. <b>In one sentence of your own, tell "
        "the customer why they got this first step.</b> If you can’t tell, say so. That’s useful too.</p>"
        "<p>Your name: ______________________</p>"
    )
    body = (
        f"<article>\n{_facts(result.customer)}\n"
        f'<div class="why"><p><b>First step:</b> {_step(result.steps[0])}</p>'
        f"<p><b>Journey:</b> {escape(result.journey.name)}</p>"
        f"<p><b>Reason:</b> {escape(result.journey.why)}.</p></div>\n"
        f"<p><b>Why did they get this step?</b></p>\n{WRITE}{WRITE}\n</article>"
        for result in results
    )
    return _page("Can you explain the first step?", intro, body)


def key(results: list[Result], table: TaskTable) -> str:
    """Write how to run both parts of J2, and when each one passes."""
    names = {journey.id: journey.name for journey in table.journeys}
    by_id = {result.customer.id: result.customer for result in results}
    reviewed = [
        "The order of the six situations",
        *(f"Steps: {journey.name}" for journey in table.journeys),
        *(question.text for question in QUESTIONS),
        "Anything else",
    ]
    lines = [
        "# How to run the advisor review and the explaining test",
        "",
        "> **Don't send this page to anyone taking part.** It has the answers for the second part.",
        "",
        "This is step J2 in the [experiment plan](../experiment-plan.md#j2-do-advisors-agree-with-the-journeys).",
        f"Built from version {table.version} of `tasks.yaml` by `scripts/build_advisor_packet.py`, so don't edit",
        "this page or the two sheets by hand. The customers are in [customers.yaml](customers.yaml).",
        "",
        "## First: advisors review the journeys",
        "",
        "1. Pick **three advisors who didn't work on the journeys**. They can't be reviewers in S7 later.",
        "2. Send each of them [the review sheet](3-journeys.html), separately. It needs nothing else.",
        "3. Wait until all three are back. Until then, don't change `tasks.yaml` or either `rules.py`.",
        "4. Copy this page somewhere else, and fill in the table below. Rebuilding would erase your notes here.",
        "5. Start with anything they said could leave someone worse off. Then settle the rest: where at least two",
        "   ask for the same change, make it. Where they disagree, have one advisor decide, and write down why.",
        "6. Rebuild the sheet with the changes, and have one of the advisors approve that version.",
        "",
        "**It passes when**",
        "",
        "- All three reviewed the order, all six journeys, and every question.",
        "- Every change they asked for is made, or we wrote down why not.",
        "- Nothing is left that an advisor said could leave someone worse off.",
        "- One advisor approved the final version, with their name and the date in `tasks.yaml`.",
        "",
        "### Results",
        "",
        "| What they reviewed | Advisor 1 | Advisor 2 | Advisor 3 | What we decided, and why |",
        "|---|---|---|---|---|",
        *(f"| {item} | | | | |" for item in reviewed),
        "",
        "### The customers on the review sheet",
        "",
        "| Customer | Why they're here |",
        "|---|---|",
        *(
            f"| {letter} | {by_id[name].tests} |"
            for name, letter in zip(EXAMPLES, ascii_uppercase, strict=False)
        ),
        "",
        "## Then: can people explain it?",
        "",
        "Wait until an advisor has approved the journeys, because their changes can change the steps and the",
        "reasons. Rebuild the sheet first.",
        "",
        "1. Give [the explaining sheet](4-explain.html) to three people who explain cards today, separately.",
        "2. For each customer, they get it right if they give the situation behind the journey, and why this",
        "   step comes first. Match the meaning, not the words.",
        "3. A customer counts if at least two of the three get it right.",
        "",
        "**It passes when** at least 18 of the 20 customers count. Report the hard cases on their own too.",
        "",
        "| # | Why they're here | Journey | First step | Explained: person 1, 2, 3 |",
        "|---|---|---|---|---|",
        *(
            f"| {r.customer.number} | {r.customer.tests} | {names[r.journey.id]}{'' if r.certain else ' (a guess)'} "
            f"| {r.steps[0].name} | |"
            for r in results
        ),
        "",
        "### The situation behind each journey",
        "",
        "| Journey | Situation | Reason |",
        "|---|---|---|",
        *(f"| {journey.name} | {SITUATIONS[journey.id]} | {journey.why} |" for journey in table.journeys),
    ]
    return "\n".join(lines) + "\n"


def build() -> dict[str, str]:
    """Build every page, by file name."""
    table, definitions = load_tasks(TASKS_FILE), load_definitions(TASKS_FILE)
    results = run(load_customers(FOLDER / "customers.yaml"), table, definitions)
    return {
        "3-journeys.html": review_sheet(results, table),
        "4-explain.html": explain_sheet(results),
        "key.md": key(results, table),
    }


def main() -> None:
    """Write every page of the packet."""
    for name, text in build().items():
        (FOLDER / name).write_text(text)
        print(f"wrote {(FOLDER / name).relative_to(ROOT)}")


if __name__ == "__main__":
    main()
