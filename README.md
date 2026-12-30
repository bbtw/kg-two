# Next best financial step

Start with [the ladder](docs/ladder.md): 20 financial priorities, in order, on one page.
To see what each task builds on, open [docs/task-map.html](docs/task-map.html) in a browser.

Two small apps that work out what a client should do next:

```
Client facts ──> Task processor ──> task list ──> Journey engine ──> level and next steps
                 Is it for them?    0s and 1s     Which level are they on,
                 Is it completed?                 and what is left on it?
```

Self-directed customers go through the same two apps, but the result is data
for a [messaging engine](#self-directed-customers) instead of words.

The apps share no code. Only the task list passes between them.

**Everything here is a draft.** The tasks, their levels, and the numbers in
both `rules.py` files come from general planning practice. Advisors need to
review them before any client sees a result.

## Try it

```sh
uv sync
uv run task-processor examples/starter_age_32.json --today 2026-11-15 > /tmp/list.json
uv run journey-engine /tmp/list.json --today 2026-11-15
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
  "version": "0.22-draft",
  "as_of": "2026-11-15",
  "channel": "advised",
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
| `tasks.yaml` | The 74 tasks and the 20 levels. Both apps read it, and each uses its own part |
| **`packages/task-processor`** | |
| `facts.py` | Every client fact the processor understands |
| `checks.py` | Who a task is for, when it is completed, and deadlines |
| `calculations.py` | Savings target, life insurance need, income gap |
| `processor.py` | Builds the task list |
| **`packages/journey-engine`** | |
| `task_list.py` | Reads and checks the task list |
| `ladder.py` | Finds a client's level, and lists what to do next |
| `history.py` | Saves each result for advised clients |
| `examples/*.json` | Seven made-up clients |
| `scripts/build_task_map.py` | Draws `docs/task-map.html` from `tasks.yaml` |
| `scripts/check_customer_data.py` | Counts real customers for the experiment plan, and prints totals only |

If the apps are deployed separately, ship the same `tasks.yaml` with both.

## The ladder

20 levels, in one order for everyone. A client is on the lowest level with something we know is open,
and that level's tasks are their next steps. [docs/ladder.md](docs/ladder.md) has the list and the rules.
Advised clients get words. Add `--json` for the same data self-directed customers get:

```sh
uv run task-processor examples/starter_age_32.json --today 2026-11-15 \
  | uv run journey-engine - --today 2026-11-15 --json | python3 -m json.tool
```

| In the result | Meaning |
|---|---|
| `level` | Their level's number, name, and reason, or null if nothing we know of is open |
| `next_tasks` | What jumps the line, then everything left on their level, in order |
| `meanwhile` | One step from each other level that doesn't have to wait. If the advisor has one there too, both are listed |
| `questions` | Facts to ask for. Nothing waits for them |

A task is `open` when we know they need it, and `unknown` when we can't be sure. In words, an unknown
one is a question, or starts with "See if you need to". Never show a client a task or question where
`advisor` is true.

## Self-directed customers

```sh
uv run task-processor examples/self_directed_age_75.json --self-directed --today 2026-11-15 \
  | uv run journey-engine - --today 2026-11-15
```

```json
{
  "client": "self_directed_age_75",
  "version": "0.22-draft",
  "level": {"number": 9, "of": 20, "name": "Put your wishes in writing", "why": "..."},
  "next_tasks": [
    {"task": "take_rmd", "level": 18, "state": "open", "due": "2026-12-31", "advisor": false, "done_button": false},
    {"task": "confirm_beneficiaries", "level": 9, "state": "open", "due": null, "advisor": false, "done_button": false}
  ],
  "meanwhile": [
    {"task": "save_small_cushion", "level": 3, "state": "unknown", "due": null, "advisor": false, "done_button": false}
  ],
  "questions": [{"task": "confirm_income", "advisor": false}]
}
```

This example is shortened: the real one has more under `meanwhile` and `questions`.

The messaging engine checks each message's task against this before showing the message:

| In the result as | What the message can say |
|---|---|
| `open` | We know the customer needs it, so the message can be specific |
| `unknown` | We can't be sure, so only a general message fits |
| One of the `questions` | We don't have this fact, or it's more than a year old, so the message can ask for it |
| Not there | Nothing: it is completed, not for them, waiting its turn, or in a later phase |

**Phases.** Every task in `tasks.yaml` has a `phase`. Phase 1 is 39 tasks,
plus the questions and calculations behind them: saving, retirement, and
beneficiaries on accounts held with you. Phase 2 is
what an advisor would have to ask about, such as life events and health care, along
with insurance, estate, taxes, and education. `self_directed_phase` sets how far
self-directed customers go. Advised clients always get every phase.

**Questions.** Customers can be asked for two facts: income (`confirm_income`) and accounts held
elsewhere (`list_accounts`).

- Income is answered once `income` is on file. Accounts are answered once `other_accounts` is,
  so send `{}` if the customer says they have none. Both are asked again after a year.
- When a customer adds accounts to an emergency savings goal, also send `cash_reserve` and
  `emergency_savings_goal`. Without them, "save for emergencies" stays `unknown`.
- "Set an emergency savings goal" is completed once `emergency_savings_goal` is on file, so the
  "open a goal" message stops there. "Save for emergencies" stays open until they reach the goal.
- To let customers be asked another question, add `self_directed_ask: true` to it in
  `tasks.yaml`, with a `self_directed_check` for when it has been answered.

**Letting customers pick an area.** Pass what they picked, and the result covers only that:

```sh
uv run task-processor examples/starter_age_32.json --self-directed --today 2026-11-15 \
  | uv run journey-engine - --today 2026-11-15 --topic emergency_savings
```

```json
"topic": "emergency_savings",
"level": {"number": 5, "of": 20, "name": "Get the full employer match", "why": "..."},
"next_tasks": [
  {"task": "maximize_employer_match", "level": 5, "state": "open", "due": null, "advisor": false, "done_button": false, "in_topic": false},
  {"task": "pay_high_interest_debt", "level": 6, "state": "open", "due": null, "advisor": false, "done_button": false, "in_topic": false},
  {"task": "choose_emergency_savings_account", "level": 7, "state": "unknown", "due": null, "advisor": false, "done_button": true, "in_topic": true},
  {"task": "automate_emergency_savings", "level": 7, "state": "unknown", "due": null, "advisor": false, "done_button": true, "in_topic": true},
  {"task": "save_one_month", "level": 7, "state": "open", "due": null, "advisor": false, "done_button": false, "in_topic": true},
  {"task": "build_emergency_savings", "level": 7, "state": "open", "due": null, "advisor": false, "done_button": false, "in_topic": true}
]
```

The areas are `emergency_savings` and `retirement`, under `topics` in `tasks.yaml`. Picking one
doesn't change their level. `next_tasks` starts at the lowest level in the area with an open step,
and `questions` has only the facts that would help. Two kinds of tasks from outside the area are
added, marked `"in_topic": false`:

- **Steps to finish first**, but only when we know they're needed: earlier steps that take money, and
  anything `tasks.yaml` says the area needs first. Word the message that way, such
  as "Before building up your savings, pay off this card."
- **Anything due within 60 days**, whatever they picked.

If `next_tasks` and `meanwhile` are both empty, nothing is left in that area. To add an area, list its
tasks and what it needs first under `topics`. No code changes.

**"I've done this".** Some steps are things only the customer can tell us, such as whether saving is automatic.
Those have `"done_button": true`, so their card can show the button. Without it, we'd keep asking about a step
they've finished.

When someone taps it, call `mark_done(definitions, facts, task)`, which adds the tap to their facts. **Save it
with their other facts,** because these apps store nothing:

```json
"marked_done": {
  "value": {"automate_emergency_savings": "2026-12-30"},
  "as_of": "2026-12-30",
  "source": "client"
}
```

- **The newest answer wins.** A tap beats an older "no". If a later fact says it isn't done, the step comes back.
- **It lasts 12 months,** and then we ask again.
- **To undo a tap,** remove the task from `marked_done`.
- **Five tasks have it:** the two "make it automatic" steps, looking for a lower rate, picking a savings account,
  and checking for benefits. To add another, put `done_button: true` on it in `tasks.yaml`.
- **Some can't have it.** A wrong tap could hide a deadline, such as a required withdrawal. For an amount, such as
  a savings goal, ask for the number and send that instead.

To see what a tap changes, without saving anything:

```sh
uv run task-processor examples/starter_age_32.json --self-directed --done automate_emergency_savings \
  | uv run journey-engine - --topic emergency_savings
```

**One card instead of small steps.** Two levels are split into small steps. For the
[journey test](docs/experiment-plan.md#6-journey-test), one group sees the big task as a single card instead.
Add `--one-card`, and the result has `"one_card": true`, so what you save shows which group they were in:

```sh
uv run task-processor examples/starter_age_32.json --self-directed \
  | uv run journey-engine - --topic emergency_savings --one-card
```

Only the small steps change. Their level, the questions, and every other step stay the same. These apps don't know
who is in which group, so the messaging engine has to ask for the same version on every visit.

**What differs from advised clients**

- Nothing goes to an advisor. If the customer has a partner, or we don't know, a
  "no" on a household task becomes `unknown`, because it rests on one person's facts.
- **Beneficiaries** depend only on `beneficiary_on_file`: true or false for each
  account held with you that should have one. Joint and trust accounts usually pass on
  another way, so leave them out. Accounts elsewhere, life insurance, and whether a
  named beneficiary is still right are left to advisors.

**What the messaging engine still has to do**

- Own the messages, their approval, opt-outs, and repeat limits. Don't record "not
  interested" in `declined`, because that marks the task completed.
- Show the "I've done this" button, and save each tap.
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
answer = ladder.to_json(tasks, task_list, ladder.pick(tasks, task_list, today))
```

If the customer picked an area, add it: `ladder.pick(tasks, task_list, today, topic)`. For the one-card group, add
`one_card=True`.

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
- **Small steps lead to a bigger task.** "Set a monthly debt payment", for example, is marked
  `toward: pay_high_interest_debt`. It's only for someone while that debt is open, and it goes away
  when the debt does. For couples, the advisor reviews the bigger task, so the small steps aren't shown.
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
- **A number we can't work out,** even with every fact, goes to the advisor. The client doesn't see the
  steps that build on it until it's settled.

## History

```sh
uv run task-processor examples/starter_age_32.json | uv run journey-engine - --history history/steps.jsonl
```

This adds one line of JSON to the file, with the client's level, the full task list, the exact
wording of everything shown to the client, and the steps sent to an advisor. Comparing two
lines for the same client shows which tasks went from 0 to 1, and whether that
came after we recommended them.

- **Saved first.** If the record can't be saved, no steps are shown.
- **Never overwritten.** Lines are only added. The file can still be edited or
  deleted by hand, so it isn't tamper-proof.
- **Private.** Only your user can read it, and git ignores the `history/` folder.
- **No facts or limits.** It doesn't hold the client facts behind each 0 and 1, or
  the numbers in `rules.py` at the time. Raise the version in `tasks.yaml` when you
  change those numbers too.
- **Words only.** It doesn't work with `--json`, because something else decides what those clients see.
- **For testing.** With many clients, save the same record in a database.

## Adding a task

Add one entry to `tasks.yaml`, put it on one of the `levels`, and raise the `version`. No other task
changes. If it needs a fact we don't have, add that to `facts.py`. If no existing check fits, add one
to `checks.py` with a test. Then redraw the map, or a test will fail:

```sh
uv run python scripts/build_task_map.py
```

Some tests state how many tasks there are or what a customer sees. Update those too if the new task
changes them.

## Testing on real data

The [experiment plan](docs/experiment-plan.md) has six steps. Nothing has been run on real data yet.

Step 2 has a script. It counts customers with a step we know they need, customers who may be placed too
high because we can't answer something on a lower level, and customers who could be in the journey test. Run it on your own systems, on a folder with one JSON
file of facts per customer, in the same format as `examples/`. A random sample of a few thousand is enough:

```sh
uv run python scripts/check_customer_data.py FOLDER --today 2026-11-15
```

| Option | Use it for |
|---|---|
| `--today` | The date the files were made |
| `--leave-out cash_reserve debts` | Facts we only partly know |
| `--can-see-finished TASK ...` | Tasks our own data shows being finished. Needed to see if there are enough customers for the live test |
| `--list-bad-files FILE` | Names of files it couldn't read. They may be customer IDs, so keep this private |

It sends nothing anywhere, needs at least 100 customers, and hides any group smaller than 10. Small levels are
shown together, so nobody can work one out by subtracting.

## Questions for advisors

- Are the tasks, their levels, and each `scope` right?
- Are the numbers in both `rules.py` files right?
- Are the new limits right? Benefits are checked below $40,000 of income, plus
  $10,000 per child. A single stock is too large above 10% of investments. Estate
  documents are reviewed every five years.
- "Get health coverage" has no deadline, because marketplace sign-up dates vary by
  state and year. Should we add them?
- The yearly Medicare plan review has a December 7 cutoff, but it isn't treated
  as a deadline, so it doesn't jump the line. Should it be?

## Not built yet

- Saving the client facts behind each task list, which compliance may also want.
- A report on which recommended steps get finished.
- Help finishing a step, such as links, reminders, and "not now".
- Blocking unapproved areas. The command line only prints a warning.
- The specialist engine for required withdrawals, and the connection to it. It must
  check each 401(k) separately, because only IRAs can be combined with each other.
- The richer saving and retirement tasks in the [draft list](docs/task-list-draft.md).
- Tasks for buying a home, owning a business, caring for a parent, a child with a
  disability, giving to charity, and applying for college aid.
