"""Builds docs/try-a-customer.html, where you change a customer's facts and see their next steps.

uv run python scripts/build_try_a_customer.py

It runs both apps on every combination of the choices below and saves the results in the page. The
page only looks results up, so it can't disagree with the apps. Run it again after changing a rule,
a task, or a journey.
"""

import json
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import date
from html import escape
from itertools import product
from pathlib import Path
from typing import Any

from build_advisor_packet import SITUATIONS
from journey_engine.journeys import NextTask, pick
from journey_engine.task_list import TaskList, parse_task_list
from journey_engine.tasks import TaskTable, load_tasks
from task_processor.definitions import DefinitionTable, load_definitions
from task_processor.facts import ClientFacts, parse_facts
from task_processor.processor import Channel, missing_for_journey, process, to_json

ROOT = Path(__file__).parent.parent
PAGE = ROOT / "docs" / "try-a-customer.html"
TASKS_FILE = ROOT / "tasks.yaml"
TODAY = date(2026, 11, 15)
SUGGESTIONS_SHOWN = 3

Facts = dict[str, Any]


@dataclass(frozen=True)
class Option:
    id: str
    label: str
    says: str  # a full sentence, for explaining why a situation fits or doesn't
    facts: Facts = field(default_factory=dict)  # none of them when we don't know


@dataclass(frozen=True)
class Control:
    id: str
    label: str
    unknown: str  # what we'd need to know about, to be sure
    options: tuple[Option, ...]


# Everyone is single, because we only have one partner's facts for a couple.
USUAL: Facts = {
    "has_partner": False,
    "others_rely_on_income": False,
    "children_birth_dates": {},
    "family_changes": {},
    "has_inherited_accounts": False,
    "has_taxable_investments": False,
    "largest_stock_pct": 0,
    "old_workplace_plans": [],
}
WORKING: Facts = {
    "retired": False,
    "has_earned_income": True,
    "income_without_withholding": False,
    "income": {"pay": 68000},
}
WITHDRAWAL_DUE: Facts = {
    "retirement_accounts": {"IRA": 400000},
    "has_pretax_accounts": True,
    "specialist_answers": {"take_rmd": {"applies": True, "completed": False, "due": "2026-12-31"}},
}
AGE_63: Facts = {
    **WORKING,
    "birth_date": "1963-06-02",
    "retirement_accounts": {"IRA": 300000},
    "has_pretax_accounts": True,
    "social_security_claimed": False,
    "social_security_eligible": True,
    "social_security_estimate": 30000,
    "pension_estimate": 0,
}

WHO = Control("who", "Who they are", "their retirement plans", (
    Option("working_32", "32, working", "They plan to retire at 67.", {
        **WORKING,
        "birth_date": "1994-08-19",
        "retirement_age_goal": 67,
        "retirement_spending_goal": 45000,
        "social_security_estimate": 24000,
        "pension_estimate": 0,
    }),
    Option("retiring_63", "63, retiring next year", "They plan to retire at 64, next year.", {
        **AGE_63, "retirement_age_goal": 64, "retirement_spending_goal": 50000,
    }),
    Option("unsure_63", "63, no retirement date",
           "They’re 63 and working, but we don’t know when they plan to retire.", AGE_63),
    Option("retired_75", "75, retired", "They’ve retired.", {
        **WITHDRAWAL_DUE,
        "birth_date": "1951-03-01",
        "retired": True,
        "has_earned_income": False,
        "income_without_withholding": False,
        "income": {"Social Security": 31000},
        "social_security_claimed": True,
        "pension_estimate": 0,
        "health_coverage": "medicare",
    }),
    Option("unsure_75", "75, may have retired",
           "They’re 75, but we don’t know if they’ve retired.",
           {**WITHDRAWAL_DUE, "birth_date": "1951-03-01"}),
))  # fmt: skip

PAYMENTS = Control("payments", "Bills and loan payments", "any missed payments", (
    Option("current", "Up to date", "They’re up to date on payments.", {"behind_on_payments": False}),
    Option("behind", "Behind", "They’re behind on payments.", {"behind_on_payments": True}),
    Option("unknown", "Don’t know", "We don’t know if they’re behind on payments."),
))  # fmt: skip

TAKE_HOME: Facts = {"take_home_pay": 52000, "essential_spending": 36000}
SPENDING = Control("spending", "Spending, with $52,000 a year in take-home pay",
                   "their spending", (
    Option("within", "$50,000", "They spend less than they take home.",
           {**TAKE_HOME, "optional_spending": 14000}),
    Option("over", "$56,000", "They spend more than they take home.",
           {**TAKE_HOME, "optional_spending": 20000}),
    Option("unknown", "Don’t know", "We don’t know if they spend more than they take home."),
))  # fmt: skip

CARD = Control("card", "Credit card debt", "any debts", (
    Option("none", "None", "They have no debts.", {"debts": {}, "has_student_loans": False}),
    Option("owes", "$7,500 at 24%", "They owe $7,500 on a card, at 24%.", {
        "debts": {"Credit card": {"balance": 7500, "rate_pct": 24}}, "has_student_loans": False,
    }),
    Option("unknown", "Don’t know", "We don’t know if they have debts."),
))  # fmt: skip

SAVINGS = Control("savings", "Emergency savings, with a goal of $9,000",
                  "their emergency savings", (
    Option("enough", "$9,000", "They’ve reached their savings goal.",
           {"cash_reserve": 9000, "emergency_savings_goal": 9000, "other_accounts": {"Savings": 9000}}),
    Option("short", "$1,200", "They have $1,200, and their goal is $9,000.",
           {"cash_reserve": 1200, "emergency_savings_goal": 9000, "other_accounts": {"Savings": 1200}}),
    Option("unknown", "Don’t know", "We don’t know how much they’ve saved."),
))  # fmt: skip

OFFERED: Facts = {"has_workplace_plan": True, "match_offered": True, "match_limit_pct": 5}
IN_PLAN: Facts = {**OFFERED, "has_pretax_accounts": True, "retirement_accounts": {"401(k)": 14000}}
NO_ACCOUNT: Facts = {"retirement_accounts": {}}
MATCH = Control("match", "Employer match, up to 5% of pay", "their employer match", (
    Option("full", "Puts in 5%", "They get the full match.",
           {**IN_PLAN, "contribution_pct": 5, "total_savings_pct": 7.5}),
    Option("part", "Puts in 3%", "They miss part of the match.",
           {**IN_PLAN, "contribution_pct": 3, "total_savings_pct": 4.5}),
    Option("not_joined", "Hasn’t joined", "They haven’t joined the plan.",
           {**OFFERED, **NO_ACCOUNT, "contribution_pct": 0, "total_savings_pct": 0}),
    Option("no_plan", "No plan at work", "They have no plan at work.", {
        **NO_ACCOUNT, "has_workplace_plan": False, "match_offered": False,
        "contribution_pct": 0, "total_savings_pct": 0,
    }),
    Option("unknown", "Don’t know", "We don’t know about a plan at work."),
))  # fmt: skip

CONTROLS = (WHO, PAYMENTS, SPENDING, CARD, SAVINGS, MATCH)

# Questions that make no sense for someone, so the page doesn't ask them.
NOT_ASKED = {"retired_75": ("spending", "match"), "unsure_75": ("match",)}
NO_PLAN_FOR_RETIREES: Facts = {"has_workplace_plan": False, "match_offered": False}

# Which answers decide each situation. A test checks that nothing else does.
DECIDED_BY = {
    "back_on_track": ("payments", "spending"),
    "pay_off_expensive_debt": ("card",),
    "make_the_money_last": ("who",),
    "get_ready_to_retire": ("who",),
    "build_a_safety_net": ("savings",),
    "save_enough_for_retirement": (),
}
ANSWERED_BY = {  # the choice that would supply a missing fact
    "retired": "who",
    "retirement_age_goal": "who",
    "behind_on_payments": "payments",
    "take_home_pay": "spending",
    "essential_spending": "spending",
    "optional_spending": "spending",
    "debts": "card",
    "cash_reserve": "savings",
}

# Where to start: a name, then one option for each control.
STARTS = (
    ("Owes on a card", ("working_32", "current", "within", "owes", "short", "part")),
    ("Doing well", ("working_32", "current", "within", "none", "enough", "full")),
    ("Retiring next year", ("retiring_63", "current", "within", "none", "enough", "part")),
    ("Retired", ("retired_75", "current", "within", "none", "enough", "full")),
    ("We know almost nothing", ("unsure_75", "unknown", "unknown", "unknown", "unknown", "unknown")),
)


@dataclass(frozen=True)
class Result:
    task_list: TaskList
    certain: bool
    steps: tuple[NextTask, ...]  # what they'd see, in order
    suggestions: tuple[NextTask, ...]  # single tasks that come after the steps
    skipped: tuple[tuple[str, str], ...]  # steps of their journey they don't need, and why
    verdicts: tuple[str, ...]  # one for each situation we checked, ending with theirs
    missing: tuple[str, ...]  # the choices that would make us sure


def choices() -> Iterator[tuple[Option, ...]]:
    """List every combination, in the order the page looks them up."""
    return product(*(control.options for control in CONTROLS))


def facts_for(chosen: tuple[Option, ...]) -> ClientFacts:
    """Put together the facts behind one combination."""
    who = chosen[0]
    not_asked = NOT_ASKED.get(who.id, ())
    found = {**USUAL, **who.facts}
    for control, option in zip(CONTROLS[1:], chosen[1:], strict=True):
        if control.id not in not_asked:
            accounts = {
                **found.get("retirement_accounts", {}),
                **option.facts.get("retirement_accounts", {}),
            }
            found |= option.facts
            if "retirement_accounts" in found:
                found["retirement_accounts"] = accounts
    if who.id == "retired_75":
        found |= NO_PLAN_FOR_RETIREES
    dated = {
        name: {"value": value, "as_of": TODAY.isoformat(), "source": "made up"}
        for name, value in found.items()
    }
    return parse_facts(dated, TODAY)


def run(
    facts: ClientFacts,
    table: TaskTable,
    definitions: DefinitionTable,
    channel: Channel = Channel.SELF_DIRECTED,
) -> Result:
    """Run both apps on one customer, and find out how each situation was judged."""
    made = parse_task_list(to_json(process(definitions, facts, "made-up", channel)))
    picked = pick(table, made, facts.today)
    rows = made.rows
    listed = {item.task for item in picked.next}
    skipped = tuple(
        (step, "not for them" if rows[step].applies is False else "done")
        for step in picked.journey.steps
        if step not in listed
    )
    missing = {ANSWERED_BY[name] for name in missing_for_journey(definitions, facts, channel)}
    return Result(
        made,
        picked.certain,
        picked.next,
        picked.others[:SUGGESTIONS_SHOWN],
        skipped,
        tuple(_verdicts(facts, definitions, made.journey, channel)),
        tuple(control.id for control in CONTROLS if control.id in missing),
    )


def _verdicts(
    facts: ClientFacts, definitions: DefinitionTable, theirs: str, channel: Channel
) -> Iterator[str]:
    """Judge each situation down to theirs, by asking the processor about one at a time."""
    *situations, everyone_else = definitions.journeys
    for journey in situations:
        alone = replace(definitions, journeys=(journey, everyone_else))
        made = process(alone, facts, "made-up", channel)
        if made.journey == journey.id:
            yield "fits" if made.journey_certain else "guess"
        else:
            yield "no" if made.journey_certain else "unknown"
        if journey.id == theirs:
            return
    yield "fits"


# --- The page ----------------------------------------------------------------


def page_data(table: TaskTable, definitions: DefinitionTable) -> dict[str, Any]:
    """Everything the page looks up. Many combinations share a result, so each is saved once."""
    journeys = [journey.id for journey in table.journeys]
    names = {task.id: _curly(task.name) for task in table.tasks}

    def step(item: NextTask) -> list[Any]:
        due = f"{item.due:%B} {item.due.day}" if item.due else ""
        return [names[item.task], int(item.is_open), due]

    results: dict[str, int] = {}
    lookup = []
    for chosen in choices():
        result = run(facts_for(chosen), table, definitions)
        saved = {
            "journey": journeys.index(result.task_list.journey),
            "certain": result.certain,
            "steps": [step(item) for item in result.steps],
            "suggestions": [step(item) for item in result.suggestions],
            "skipped": [[names[task], why] for task, why in result.skipped],
            "verdicts": result.verdicts,
            "missing": result.missing,
        }
        text = json.dumps(saved, ensure_ascii=False, separators=(",", ":"))
        lookup.append(results.setdefault(text, len(results)))
    return {
        "controls": [
            {
                "id": control.id,
                "unknown": control.unknown,
                "options": [{"id": option.id, "says": option.says} for option in control.options],
            }
            for control in CONTROLS
        ],
        "journeys": [
            {
                "name": journey.name,
                "why": _curly(journey.why),
                "situation": SITUATIONS[journey.id],
                "decidedBy": DECIDED_BY[journey.id],
            }
            for journey in table.journeys
        ],
        "notAsked": NOT_ASKED,
        "starts": [chosen for _, chosen in STARTS],
        "results": [json.loads(text) for text in results],
        "lookup": lookup,
    }


def _curly(text: str) -> str:
    return text.replace("'", "’")


def build() -> str:
    """Build the whole page."""
    table, definitions = load_tasks(TASKS_FILE), load_definitions(TASKS_FILE)
    data = json.dumps(page_data(table, definitions), ensure_ascii=False, separators=(",", ":"))
    starts = "".join(
        f'<button type="button" data-start="{number}">{escape(name)}</button>'
        for number, (name, _) in enumerate(STARTS)
    )
    return (
        TEMPLATE.replace("{{today}}", f"{TODAY:%B} {TODAY.day}, {TODAY.year}")
        .replace("{{version}}", escape(table.version))
        .replace("{{starts}}", starts)
        .replace("{{controls}}", "\n".join(_fieldset(control) for control in CONTROLS))
        .replace("{{data}}", data.replace("</", "<\\/"))
    )


def _fieldset(control: Control) -> str:
    options = "".join(
        f'<label><input type="radio" name="{control.id}" value="{option.id}">'
        f"<span>{escape(option.label)}</span></label>"
        for option in control.options
    )
    return f'<fieldset id="{control.id}"><legend>{escape(control.label)}</legend>{options}</fieldset>'


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Try a customer</title>
<!-- Made by scripts/build_try_a_customer.py, so don't edit this page by hand. -->
<style>
:root { color-scheme: light; --ink: #1b2430; --soft: #55606e; --blue: #1f55c9; --deep: #173a80; --pale: #eef3fc; --line: #d3dcea; }
* { box-sizing: border-box; min-width: 0; }
[hidden] { display: none !important; }
body { margin: 0; background: #fff; color: var(--ink); font: 17px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }
header, main, footer { padding: 28px max(20px, calc(50vw - 560px)); }
header { background: var(--deep); color: #fff; }
h1 { margin: 0 0 6px; font-size: 32px; line-height: 1.15; }
header p { margin: 0; max-width: 46em; }
header .draft { margin-top: 8px; font-size: 15px; color: #d5e0f7; }
main { display: grid; grid-template-columns: 370px 1fr; gap: 28px 44px; align-items: start; }
h2 { margin: 0 0 12px; font-size: 20px; line-height: 1.3; color: var(--deep); }
.starts { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 24px; }
button { padding: 6px 12px; border: 1px solid var(--blue); border-radius: 6px; background: #fff; color: var(--blue); font: inherit; font-size: 15px; cursor: pointer; }
button:hover { background: var(--pale); }
fieldset { margin: 0 0 18px; padding: 0; border: 0; }
legend { margin-bottom: 6px; padding: 0; font-size: 15px; font-weight: 600; }
fieldset label { display: inline-block; margin: 0 6px 6px 0; cursor: pointer; }
fieldset input { position: absolute; opacity: 0; }
fieldset span { display: block; padding: 6px 12px; border: 1px solid var(--line); border-radius: 6px; font-size: 15px; line-height: 1.35; }
fieldset label:hover span { border-color: var(--blue); }
fieldset input:checked + span { border-color: var(--blue); background: var(--blue); color: #fff; }
fieldset input:focus-visible + span, button:focus-visible, a:focus-visible { outline: 3px solid #8fb0f5; outline-offset: 2px; }
.changed { min-height: 3em; margin: 0 0 18px; padding: 10px 14px; border-radius: 6px; background: var(--pale); }
.label { margin: 0; color: var(--soft); font-size: 15px; }
.journey { margin: 0 0 4px; font-size: 30px; font-weight: 700; line-height: 1.2; color: var(--deep); }
.why { margin: 0 0 14px; max-width: 38em; }
.guess { margin: 0 0 16px; padding: 10px 14px; border: 1px dashed var(--blue); border-radius: 6px; }
.steps { margin: 0 0 14px; padding: 0; list-style: none; counter-reset: step; }
.steps li { display: grid; grid-template-columns: 32px 1fr; gap: 0 14px; padding: 11px 0; border-top: 1px solid var(--line); counter-increment: step; }
.steps li::before { content: counter(step); display: grid; place-items: center; grid-row: span 2; width: 32px; height: 32px; border-radius: 50%; background: var(--blue); color: #fff; font-weight: 700; }
.steps li.unsure::before { border: 1.5px dashed var(--blue); background: #fff; color: var(--blue); }
.steps b { align-self: center; font-size: 18px; line-height: 1.35; }
.steps small { grid-column: 2; color: var(--soft); font-size: 15px; }
.after { margin: 0 0 6px; color: var(--soft); font-size: 15px; }
.checks { margin-top: 30px; }
.checks > p { margin: 0 0 12px; }
table { width: 100%; border-collapse: collapse; font-size: 15px; line-height: 1.4; }
th, td { padding: 9px 14px 9px 0; border-top: 1px solid var(--line); text-align: left; vertical-align: top; }
thead th { border-top: 0; color: var(--soft); font-weight: 600; }
tbody th { width: 34%; font-weight: 400; }
td:nth-child(2) { width: 112px; font-weight: 600; }
tr.theirs th, tr.theirs td { background: var(--pale); }
tr.theirs th { padding-left: 10px; font-weight: 600; }
tr.later { color: var(--soft); } tr.later td { font-weight: 400; }
footer { border-top: 1px solid var(--line); color: var(--soft); font-size: 15px; }
footer p { margin: 0 0 8px; max-width: 52em; }
a { color: var(--blue); }
.strip { display: none; }
@media (max-width: 860px) {
  main { grid-template-columns: 1fr; }
  main, footer { padding-bottom: 90px; } main { padding-bottom: 28px; }
  .strip { display: block; position: fixed; inset: auto 0 0; padding: 10px 20px; background: var(--deep); color: #fff; font-size: 15px; line-height: 1.35; }
  .strip a { color: #fff; }
}
@media (max-width: 560px) {
  thead { display: none; }
  tbody tr { display: block; padding: 10px 0; border-top: 1px solid var(--line); }
  tbody th, tbody td, td:nth-child(2) { display: block; width: auto; padding: 0; border: 0; }
  tr.theirs { padding: 10px; background: var(--pale); } tr.theirs th { padding: 0; }
}
</style>
</head>
<body>

<header>
<h1>Try a customer</h1>
<p>Change what we know about a customer, and see which steps they’d get next, and why. Every result comes from the working system.</p>
<p class="draft">Draft. The customers are made up, and no advisor has approved the journeys. Pretend today is {{today}}.</p>
</header>

<main>
<section aria-label="What we know about the customer">
<h2>Start with someone</h2>
<div class="starts">{{starts}}</div>
<h2>Then change a fact</h2>
{{controls}}
</section>

<section id="result" aria-label="What they get">
<p class="changed" aria-live="polite"></p>
<p class="label">Their journey</p>
<p class="journey"></p>
<p class="why"></p>
<p class="guess"></p>
<h2>Their next steps</h2>
<ol class="steps"></ol>
<p class="after" id="unsure">When we aren’t sure, a card could only say “see if”, such as “See if you’re saving enough”.</p>
<p class="after" id="skipped"></p>
<p class="after" id="suggestions"></p>
<div class="checks">
<h2>Why this journey?</h2>
<p>We check six situations from top to bottom. The first one that fits decides the journey.</p>
<table>
<thead><tr><th scope="col">Situation</th><th scope="col">Does it fit?</th><th scope="col">What we know</th></tr></thead>
<tbody></tbody>
</table>
</div>
</section>
</main>

<footer>
<p>Everyone here is single and manages their own money. For a couple, we have only one partner’s facts, so more of it would be a guess.</p>
<p>A deadline within 60 days goes first, whatever journey they’re on. Version {{version}}. <a href="overview.html">Read the overview</a></p>
</footer>

<div class="strip" aria-hidden="true"></div>
<noscript><p style="padding: 20px">This page needs JavaScript. The <a href="overview.html">overview</a> doesn’t.</p></noscript>

<script type="application/json" id="data">{{data}}</script>
<script>
const data = JSON.parse(document.getElementById("data").textContent);
const find = selector => document.querySelector(selector);
const quote = name => `“${name}”`;
const lowerFirst = text => text[0].toLowerCase() + text.slice(1);
const join = (items, word) => items.length < 3 ? items.join(` ${word} `) : `${items.slice(0, -1).join(", ")}, ${word} ${items.at(-1)}`;
let shown = null;

function chosen() {
  return Object.fromEntries(data.controls.map(control =>
    [control.id, find(`input[name="${control.id}"]:checked`).value]));
}
function look(facts) {
  const row = data.controls.reduce((total, control) =>
    total * control.options.length + control.options.findIndex(option => option.id === facts[control.id]), 0);
  return data.results[data.lookup[row]];
}
function says(id, facts) {
  if ((data.notAsked[facts.who] || []).includes(id)) return "";
  return data.controls.find(control => control.id === id).options.find(option => option.id === facts[id]).says;
}

function whatChanged(before, after, control) {
  const name = data.journeys[after.journey].name;
  const same = key => JSON.stringify(before[key]) === JSON.stringify(after[key]);
  const first = after.steps[0];
  if (before.journey !== after.journey)
    return `That moved them from ${quote(data.journeys[before.journey].name)} to ${quote(name)}.`;
  if (before.certain !== after.certain)
    return after.certain ? "Same journey, and now we’re sure of it." : "Same journey, but now it’s a guess.";
  if (!same("steps")) {
    if (!first) return "Same journey, and now they’ve finished every step.";
    if (!before.steps[0] || before.steps[0][0] !== first[0]) return `Same journey, but the first step is now ${quote(first[0])}.`;
    return "Same journey and same first step, but the steps aren’t all the same.";
  }
  const affects = data.journeys.flatMap((journey, number) => journey.decidedBy.includes(control) ? [number] : []);
  if (affects.length && affects.every(number => number > after.journey))
    return `Nothing changed. They still fit ${quote(name)}, which we check first.`;
  if (!same("missing")) return "Same journey and same steps. What would make us sure has changed.";
  if (!same("suggestions")) return "Same journey and same steps. Only the suggestions after them changed.";
  return "Nothing changed for this customer.";
}

function add(parent, tag, text, className) {
  const item = parent.appendChild(document.createElement(tag));
  if (text) item.textContent = text;
  if (className) item.className = className;
  return item;
}

function guessText(result) {
  const others = result.verdicts.slice(0, -1).flatMap((verdict, number) =>
    verdict === "no" ? [] : [quote(data.journeys[number].name)]);
  const missing = result.missing.map(id => data.controls.find(control => control.id === id).unknown);
  const isFromAge = result.verdicts.at(-1) === "guess";
  if (isFromAge) others.push("a later one");  // if they don't fit this one, the check goes on
  return `This is a guess${isFromAge ? " from their age" : ""}. They could belong on ${join(others, "or")} instead. To be sure, we’d need to know about ${join(missing, "and")}.`;
}

function checksTable(result, facts) {
  const body = find("tbody");
  body.replaceChildren();
  const words = { fits: "Yes", guess: "Probably", no: "No", unknown: "Don’t know" };
  data.journeys.forEach((journey, number) => {
    const isLater = number > result.journey;
    const row = add(body, "tr", "", number === result.journey ? "theirs" : isLater ? "later" : "");
    add(row, "th", journey.situation).scope = "row";
    add(row, "td", isLater ? "Not checked" : words[result.verdicts[number]]);
    const why = journey.decidedBy.map(id => says(id, facts)).filter(Boolean).join(" ");
    add(row, "td", isLater ? "" : why || "None of the others fit.");
  });
}

function show(message) {
  const facts = chosen(), result = look(facts), journey = data.journeys[result.journey];
  const skip = data.notAsked[facts.who] || [];
  for (const control of data.controls) document.getElementById(control.id).hidden = skip.includes(control.id);

  find(".changed").textContent = message(result);
  find(".journey").textContent = journey.name;
  find(".why").textContent = `${journey.why}.`;
  find(".guess").hidden = result.certain;
  find(".guess").textContent = result.certain ? "" : guessText(result);

  const steps = find(".steps");
  steps.replaceChildren();
  for (const [name, isOpen, due] of result.steps) {
    const item = add(steps, "li", "", isOpen ? "" : "unsure");
    add(item, "b", name);
    const notes = [due && `Due ${due}, so it goes first.`, !isOpen && "We aren’t sure they need this."];
    if (notes.some(Boolean)) add(item, "small", notes.filter(Boolean).join(" "));
  }
  find("#unsure").hidden = result.steps.every(([, isOpen]) => isOpen);
  find("#skipped").textContent = result.skipped.length
    ? `Skipped: ${result.skipped.map(([name, why]) => `${name} (${why})`).join(", ")}.` : "";
  const suggestions = result.suggestions.map(([name]) => lowerFirst(name));
  find("#suggestions").textContent = suggestions.length
    ? `${result.steps.length ? "After that" : "No steps are left, so they’d see"}, single suggestions: ${suggestions.join(", ")}.`.replace("see, ", "see ") : "";

  checksTable(result, facts);
  find(".strip").textContent = `${journey.name}${result.certain ? "" : " (a guess)"}. First: ${result.steps[0]?.[0] ?? "no steps left"}`;
  shown = result;
}

function start(number, message) {
  data.starts[number].forEach((option, place) => {
    find(`input[name="${data.controls[place].id}"][value="${option}"]`).checked = true;
  });
  show(() => message);
}

document.addEventListener("change", event => {
  const before = shown;
  show(after => whatChanged(before, after, event.target.name));
});
for (const button of document.querySelectorAll("[data-start]"))
  button.addEventListener("click", () => start(Number(button.dataset.start), `Showing ${quote(button.textContent)}. Now change one fact.`));
start(0, "Change one fact, and what it did will show here. Try setting credit card debt to “None”.");
</script>

</body>
</html>
"""


def main() -> None:
    """Write the page."""
    PAGE.write_text(build())
    print(f"wrote {PAGE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
