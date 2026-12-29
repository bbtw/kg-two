# Next best financial step

For a plain-language summary, open [docs/overview.html](docs/overview.html) in a browser.
To see which tasks come before others, open [docs/task-map.html](docs/task-map.html).
To change a customer's facts and watch their steps change, open
[docs/try-a-customer.html](docs/try-a-customer.html). Don't show that one to anyone before they take the
explaining test in `docs/advisor-packet/`, or you won't know if the journeys explain themselves.

Two small apps that work out what a client should do next:

```
Client facts ──> Task processor ──> task list ──> Journey engine ──> top three steps
                 Is it for them?    0s and 1s     What is ready, and
                 Is it completed?                 what matters most?
```

Self-directed customers go through the same two apps, but the result is a ranked
list of tasks for a [messaging engine](#self-directed-customers) instead of steps.

The apps share no code. Only the task list passes between them.

**Everything here is a draft.** The tasks, their importance, and the numbers in
both `rules.py` files come from general planning practice. Advisors need to
review them before any client sees a result.

## Try it

```sh
uv sync
uv run task-processor examples/starter_age_32.json --today 2026-11-15 > /tmp/list.json
uv run journey-engine /tmp/list.json --today 2026-11-15 --all
uv run pytest
```

Or pass the list straight through:

```sh
uv run task-processor examples/couple_age_58.json | uv run journey-engine -
```

## The task list

```json
{
  "client": "c-1042",
  "version": "0.19-draft",
  "as_of": "2026-11-15",
  "channel": "advised",
  "journey": "make_the_money_last",
  "journey_certain": 1,
  "tasks": [
    {"task": "take_rmd", "applies": 1, "completed": 0, "advisor": 0, "reconfirm": 0, "due": "2026-12-31"}
  ]
}
```

| Field | Meaning |
|---|---|
| `applies` | 1 if the task is for this client, 0 if not, null if we don't know |
| `completed` | 1 if completed, 0 if not, null if we don't know or it isn't for them |
| `advisor` | 1 if an advisor has to do it, because one partner's facts aren't enough or it is a calculation |
| `reconfirm` | 1 if a family change put it in doubt, so the client should be asked soon |
| `due` | Its deadline, if we know the task is for this client and it isn't completed, or null |

`journey` is the [journey](#journeys) that fits them.
`journey_certain` is 1 if we're sure, and 0 if a missing fact could change it.

`channel` is `advised` or `self_directed`. The engine refuses a list made for the
other channel.

`client` is an internal ID, not a name. The command line uses the file name unless
you pass `--client-id`.

Every task must be in the list. The engine refuses a list that is missing tasks,
was made with a different version of `tasks.yaml`, or is more than a day old.

The list has no amounts or birth dates, but it is still private. A 1 for paying
off high-interest debt, for example, says something about the client.

## Where things are

| Path | What it holds |
|---|---|
| `tasks.yaml` | The 66 tasks. Both apps read it, and each uses its own part |
| **`packages/task-processor`** | |
| `facts.py` | Every client fact the processor understands |
| `checks.py` | Who a task is for, when it is completed, and deadlines |
| `calculations.py` | Savings target, life insurance need, income gap |
| `processor.py` | Builds the task list |
| **`packages/journey-engine`** | |
| `task_list.py` | Reads and checks the task list |
| `engine.py` | Sorts and ranks |
| `messaging.py` | Ranks tasks for the messaging engine |
| `journeys.py` | Lists next tasks from a client's journey |
| `history.py` | Saves each result for advised clients |
| `examples/*.json` | Seven made-up clients |
| `scripts/build_task_map.py` | Draws `docs/task-map.html` from `tasks.yaml` |
| `scripts/build_try_a_customer.py` | Builds `docs/try-a-customer.html` by running both apps on every combination of facts it offers |
| `scripts/check_customer_data.py` | Runs the first paper checks on real customer files, and prints totals only |
| `scripts/check_journeys.py` | Counts how many real customers we can place on a journey, and prints totals only |
| `scripts/build_advisor_packet.py` | Builds the two sheets in `docs/advisor-packet/`: one for advisors to review the journeys, and one to test whether people can explain them |

If the apps are deployed separately, ship the same `tasks.yaml` with both.

## Journeys

A simpler way to order tasks, meant to replace both rankings below. **It's a draft, and only runs
with `--journey`.** A client is on one of six journeys, such as "Pay off expensive debt". Each one is a
straight line of steps, listed in `tasks.yaml`, and works the same for advised and self-directed
clients:

```sh
uv run task-processor examples/starter_age_32.json --today 2026-11-15 \
  | uv run journey-engine - --today 2026-11-15 --journey
```

```json
{
  "client": "starter_age_32",
  "version": "0.19-draft",
  "journey": {"id": "pay_off_expensive_debt", "name": "Pay off expensive debt", "why": "..."},
  "journey_certain": true,
  "next_tasks": [
    {"task": "maximize_employer_match", "state": "open", "due": null, "in_journey": true, "advisor": false},
    {"task": "pay_high_interest_debt", "state": "open", "due": null, "in_journey": true, "advisor": false}
  ],
  "other_tasks": []
}
```

`next_tasks` has any close deadlines, then every step left, in order. `other_tasks` has the tasks that
are in no journey (left out of this example). Never show a client a task where `advisor` is true.
The [journeys draft](docs/journeys-draft.md) has the reasons, and what has to happen before anyone
sees one.

## Self-directed customers

```sh
uv run task-processor examples/self_directed_age_75.json --self-directed --today 2026-11-15 \
  | uv run journey-engine - --today 2026-11-15
```

```json
{
  "client": "self_directed_age_75",
  "version": "0.19-draft",
  "tasks": [
    {"rank": 1, "task": "take_rmd", "state": "open", "due": "2026-12-31"},
    {"rank": 2, "task": "confirm_beneficiaries", "state": "open", "due": null},
    {"rank": 3, "task": "build_emergency_savings", "state": "unknown", "due": null}
  ]
}
```

The list holds every task that still matters, best first. The messaging engine
checks each message's task against it before showing the message:

| In the list as | What the message can say |
|---|---|
| `open` | We know the customer needs it, so the message can be specific |
| `unknown` | We can't be sure, so only a general message fits |
| `ask` | We don't have this fact, or it's more than a year old, so the message can ask for it |
| Not in the list | Nothing: it is completed, not for them, behind an open step, or in a later phase |

**Phases.** Every task in `tasks.yaml` has a `phase`. Phase 1 is 31 tasks,
plus the questions and calculations behind them: saving, retirement, and
beneficiaries on accounts held with you. Phase 2 is
what an advisor would have to ask about, such as life events and health care, along
with insurance, estate, taxes, and education. `self_directed_phase` sets how far
self-directed customers go. Advised clients always get every phase.

**Ranking.** Deadlines within 60 days (or past) come first. Then tasks we know need
attention, including any a family change put in doubt, then tasks we're unsure are
completed, then tasks that may not be for this customer. Within each group:
importance, due date, table order.

**Questions.** Two questions can be in the list: income (`confirm_income`) and accounts held
elsewhere (`list_accounts`). Each comes right after the first task its answer would help with,
so the customer has a reason to answer. Usually that puts "add your accounts" after "save for
emergencies". If no task would use the answer, it isn't asked.

- Income is answered once `income` is on file. Accounts are answered once `other_accounts` is,
  so send `{}` if the customer says they have none. Both are asked again after a year.
- When a customer adds accounts to an emergency savings goal, also send `cash_reserve` and
  `emergency_savings_goal`. Without them, "save for emergencies" stays `unknown`.
- "Save for emergencies" stays in the list until the goal is reached, not just opened. Once the
  goal is open, the messaging engine should stop showing the "open a goal" message.
- To let customers be asked another question, add `self_directed_ask: true` to it in
  `tasks.yaml`, with a `self_directed_check` for when it has been answered.

**Letting customers pick an area.** Pass what they picked, and the list covers only that:

```sh
uv run task-processor examples/starter_age_32.json --self-directed --today 2026-11-15 \
  | uv run journey-engine - --today 2026-11-15 --topic emergency_savings
```

```json
"topic": "emergency_savings",
"tasks": [
  {"rank": 1, "task": "pay_high_interest_debt", "state": "open", "due": null, "in_topic": false},
  {"rank": 2, "task": "build_emergency_savings", "state": "open", "due": null, "in_topic": true}
]
```

The areas are `emergency_savings` and `retirement`, under `topics` in `tasks.yaml`. The order is
the same as in the full list. Two kinds of tasks from outside the area are added, marked
`"in_topic": false`:

- **Steps to finish first**, but only when we know they're needed. Word the message that way, such
  as "Before building up your savings, pay off this card."
- **Anything due within 60 days**, whatever they picked.

An empty list means nothing is left in that area. To add an area, list its tasks and what it
needs first under `topics`. No code changes.

**What differs from advised clients**

- Tasks don't wait for questions, and calculations are never in the list.
- Nothing goes to an advisor. If the customer has a partner, or we don't know, a
  "no" on a household task becomes `unknown`, because it rests on one person's facts.
- Only a step we know is `open` holds back the tasks that build on it.
- **Beneficiaries** depend only on `beneficiary_on_file`: true or false for each
  account held with you that should have one. Joint and trust accounts usually pass on
  another way, so leave them out. Accounts elsewhere, life insurance, and whether a
  named beneficiary is still right are left to advisors.

**What the messaging engine still has to do**

- Own the messages, their approval, opt-outs, and repeat limits. Don't record "not
  interested" in `declined`, because that marks the task completed.
- Save what it showed. `--history` is only for advised clients.

**Leave out a fact you only partly know.** Don't send a zero or a partial total. If
cash, debts, insurance, savings rate, or the share in one stock covers only the
accounts held with you, `open` would claim more than you know. Withdrawals from IRAs
have a similar gap: the customer may have taken this year's from an IRA elsewhere,
so the message should ask.

**On each page visit**, load both tables once at startup, then:

```python
made = to_json(process(definitions, facts, client_id, Channel.SELF_DIRECTED))  # task processor
task_list = parse_task_list(made)  # journey engine
answer = messaging.to_json(task_list, messaging.rank_tasks(tasks, task_list, today))
```

If the customer picked an area, pass it to both: `rank_tasks(tasks, task_list, today, topic)` and
`to_json(task_list, ranked, topic)`.

## What is decided here, and what isn't

These apps decide **what is next**. **How** to do it, such as which account to withdraw
from, belongs to an engine built for that subject.

| | Decided by | Example |
|---|---|---|
| Simple: a yes or no, a date, or comparing two numbers | The task processor | Does the contribution reach the employer match? |
| Complicated: tax rules, projections, or choosing between accounts | A specialist engine | Have all the required withdrawals been taken? |

A task marked `specialist: true` in `tasks.yaml` takes its answer from the
`specialist_answers` fact. Today that is `take_first_rmd`, `take_rmd`,
`take_inherited_withdrawal`, and `make_ira_contribution`:

```json
"specialist_answers": {
  "value": {"take_rmd": {"applies": true, "completed": false, "due": "2026-12-31"}},
  "as_of": "2026-11-15",
  "source": "withdrawal engine"
}
```

- Any of the three can be `null` for "don't know".
- With no answer, or one more than a day old, `completed` is unknown. Until then,
  `applies` and `due` are a rough guide based on age and account type.
- An answer for a task that isn't marked `specialist` is refused.
- **The IRA contribution has no deadline here**, so a date sent for it is ignored. Its
  April 15 cutoff is for something optional. As a deadline, it would also be passed
  back to the steps before it, such as paying off debt. The message can mention it.
- **Send the first withdrawal and this year's separately.** The first can wait until
  April 1 of the next year, so both can be open at once.

**One task, however many accounts.** A task is `open` if any account still needs it. The
system that owns those accounts knows which ones, so the list doesn't say.

## How the processor decides

- **Unknown is never no.** If a fact is missing, the answer is null and the
  client is asked.
- **A 1 can go back to 0.** Nothing is stored, so a task reopens when a fact
  changes or gets too old. Run the processor again whenever facts change, and at
  least once a day.
- **Emergency savings** is done when `cash_reserve` reaches `emergency_savings_goal`,
  in dollars. With no goal on file, we use three months of essential spending. Paying
  off high-interest debt ranks ahead of it, even for someone with little saved.
- **Family changes reopen tasks.** Household details are asked for every year,
  including any marriage, divorce, new child, or death (`family_changes`). The
  will, guardians, power of attorney, health care wishes, and beneficiaries then
  become unknown again until the client confirms them. For this to work, a fact's
  `as_of` must be the date the client confirmed it, not the date the data was
  copied.
- **Couples.** Tasks marked `household` need both partners' facts, so for couples
  only an advisor can complete them, by adding the task ID and date to
  `advisor_confirmed`. That lasts 12 months, or until a fact it builds on
  changes. By default, any new date on a fact counts as a change. If a data feed
  refreshes balances often, set `changed_on` to the last change that matters.
- **Whether a household task applies** is still judged from this customer's
  facts. If only the partner is retired, the retirement tasks are skipped.
- **Calculations** are simple estimates for clients without a partner, using the
  assumptions in its `rules.py`. A savings target above 50% of pay is left for
  an advisor.

## How the engine decides

Tasks are never linked to each other. Each one says what it needs and gives, and
the engine works out the order.

1. **Sort.** A task is skipped, done, waiting for something it needs, or ready.
2. **Rank the ready tasks.** Deadlines within 60 days (or past) go first, then
   importance, then due date, then table order. A task marked `reconfirm` counts
   as "top" importance until the client answers. A deadline or `reconfirm` also
   moves up any task it is waiting for. So does a "top" task, except for questions:
   joining the plan at work comes before paying off a credit card, but only if there
   is an employer match to get.
3. **Show the top three.** Advisor tasks are kept in a separate list.

## History

```sh
uv run task-processor examples/starter_age_32.json | uv run journey-engine - --history history/steps.jsonl
```

This adds one line of JSON to the file, with the full task list, the exact wording
of the steps shown to the client, and the steps sent to an advisor. Comparing two
lines for the same client shows which tasks went from 0 to 1, and whether that
came after we recommended them.

- **Saved first.** If the record can't be saved, no steps are shown.
- **Never overwritten.** Lines are only added. The file can still be edited or
  deleted by hand, so it isn't tamper-proof.
- **Private.** Only your user can read it, and git ignores the `history/` folder.
- **No facts or limits.** It doesn't hold the client facts behind each 0 and 1, or
  the numbers in `rules.py` at the time. Raise the version in `tasks.yaml` when you
  change those numbers too.
- **For testing.** With many clients, save the same record in a database.

## Adding a task

Add one entry to `tasks.yaml` and raise its `version`. No other task changes. If it needs
a fact we don't have, add that to `facts.py`. If no existing check fits, add one to
`checks.py` with a test. Then redraw the map and rebuild the advisor packet, or a test will fail:

```sh
uv run python scripts/build_task_map.py
uv run python scripts/build_advisor_packet.py
```

Some tests and `docs/overview.html` state how many tasks there are or what a customer sees.
Update those too if the new task changes them.

## Testing on real data

See the [experiment plan](docs/experiment-plan.md). Nothing has been run on real data yet.

**First, count how many customers we can place on a [journey](#journeys)** (J1 in the plan). Add
`--advised` for clients who have an advisor:

```sh
uv run python scripts/check_journeys.py FOLDER --today 2026-11-15
```

**At the same time, ask three advisors to review the journeys** (J2).
[This page](docs/advisor-packet/key.md) says how to run it. After changing `tasks.yaml`, a limit in
`rules.py`, or a made-up customer, rebuild the sheets, or a test will fail:

```sh
uv run python scripts/build_advisor_packet.py
```

Steps S1 and S6 have a script too. Run it on your own systems, on a folder with one JSON file
of facts per customer, in the same format as `examples/`. A random sample of a few
thousand is enough:

```sh
uv run python scripts/check_customer_data.py FOLDER --today 2026-11-15
```

| Option | Use it for |
|---|---|
| `--today` | The date the files were made |
| `--leave-out cash_reserve debts` | Facts we only partly know |
| `--can-see-finished TASK ...` | Tasks our own data shows being finished. Needed to see if there are enough customers for the live test |
| `--order FILE` | The advisor's checklist, with one task id per line |
| `--list-bad-files FILE` | Names of files it couldn't read. They may be customer IDs, so keep this private |

It sends nothing anywhere, needs at least 100 customers, and hides any group smaller than 10.

## Questions for advisors

- Are the tasks, their importance, and each `scope` right?
- Are the numbers in both `rules.py` files right?
- Are the new limits right? Benefits are checked below $40,000 of income, plus
  $10,000 per child. A single stock is too large above 10% of investments. Estate
  documents are reviewed every five years.
- "Get health coverage" has no deadline, because marketplace sign-up dates vary by
  state and year. Should we add them?
- The yearly Medicare plan review has a December 7 cutoff, but it isn't treated
  as a deadline, so it can fall below the top three. Should it be?

## Not built yet

- Saving the client facts behind each task list, which compliance may also want.
- A report on which recommended steps get finished.
- Help finishing a step, such as links, reminders, and "not now".
- Ranking by dollar value within each importance level.
- Blocking unapproved areas. The command line only prints a warning.
- The specialist engine for required withdrawals, and the connection to it. It must
  check each 401(k) separately, because only IRAs can be combined with each other.
- The richer saving and retirement tasks in the [draft list](docs/task-list-draft.md).
- Tasks for buying a home, owning a business, caring for a parent, a child with a
  disability, giving to charity, and applying for college aid.
