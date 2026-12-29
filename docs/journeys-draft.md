# Draft: saving and retirement journeys

**Status:** first pass, written 2026-12-29 from general planning practice. No advisor has
approved it. Stage one is built, but only runs when asked for (see [Stages](#stages)), so nothing a
client sees has changed. The [experiment plan](experiment-plan.md) says how we'll test it.

**Why:** explaining every path through the graph is too much work, and most paths don't matter.
A journey is one short, straight line of steps that an advisor would recommend for someone in
that situation. Each customer is on **one journey at a time**.

**Who it's for:** advised clients and self-directed customers, with the same journeys and the same
code (decided 2026-12-29). An advisor's recommendation shouldn't depend on which one someone is.
See [Advised clients](#advised-clients) for what differs.

## The six journeys

Check the situations from top to bottom. The first one that fits is the customer's journey.

| | Situation | Journey | Steps, in order |
|---|---|---|---|
| 1 | Behind on payments, or spending more than they take home | **Get back on track** | Catch up on missed payments → spend within take-home pay |
| 2 | Has high-interest debt | **Pay off expensive debt** | Save a small cushion\* → join the plan at work → get the full match → pay off the debt |
| 3 | Retired | **Make the money last** | Take the required withdrawal → decide when to claim Social Security → choose a pension payout → plan health coverage until Medicare → set a withdrawal plan → set aside a cash reserve → check the money lasts |
| 4 | Retiring within 5 years | **Get ready to retire** | Join the plan at work → get the full match → set a retirement goal → get a Social Security estimate → decide when to claim → choose a pension payout → test the budget → plan health coverage until Medicare, if retiring before 65 → draft a withdrawal plan\* |
| 5 | Emergency savings below their goal | **Build a safety net** | Save a small cushion\* → join the plan at work → get the full match → save for emergencies |
| 6 | Everyone else | **Save enough for retirement** | Join the plan at work, or open an account → get the full match → set a retirement goal → raise savings → choose an investment mix |

\* Not built yet. It comes in stage two.

- **Skip** any step that's done or not for them.
- **When a journey is finished, or their situation changes,** check the situations again.
- **If no step is left,** they're on track. Show single cards, and check again after a year.
- **A deadline within 60 days still goes first,** whatever journey they're on.
- **The other 12 first-phase tasks are single cards,** not journey steps. Examples: naming
  beneficiaries, checking for benefits, and old employer plans. They come by importance, and ones
  we're sure about go first when it's a tie.
- **Steps from other journeys don't show,** so nobody sees them out of order.

**A few tasks wait for others.** One short list in `tasks.yaml`, `wait_for`, replaces the links between
tasks. Until everything a task waits for is done, or not for them, a single card isn't shown. A journey
step keeps its place, but can only say "see if":

| Task | Waits until we know |
|---|---|
| Raise savings (the only journey step), IRA contribution, automatic increases, catch-up contributions, which accounts to save in, pre-tax or Roth, education savings | There are no missed payments, overspending, high-interest debt or savings shortfall |
| Bring investments back to your mix | They've chosen a mix |
| Review estate documents | They've signed a will |
| Education savings, as well as the above | They've set an education goal |

## Advised clients

They get the same six journeys, in the same order. What differs:

- **Some tasks go to the advisor,** such as a couple's household tasks. The result marks them, and
  they must never be shown to the client.
- **They also get 25 later tasks as single cards,** such as insurance, wills and Medicare.
- **A couple's journey is a guess until an advisor confirms** their spending and emergency savings,
  because one partner's facts aren't enough. Self-directed couples have the same limit when one
  partner's facts show a shortfall.
- **If one partner is short on emergency savings,** we guess "Build a safety net", for both groups
  (changed 2026-12-29). Before, they skipped to "Save enough for retirement", and saving for
  emergencies never showed. **Overspending doesn't work this way,** because the other partner's pay may
  cover it, and "Get back on track" would hide every other step.
- **Missing facts don't hold anything back.** Today, an advised client's task waits until we have the
  facts it needs. On a journey, the step keeps its place and is marked `unknown`.

## What these six leave out

**Decided 2026-12-29:** keep to saving and retirement. An advisor would also raise the things below,
so don't describe the six as everything an advisor would recommend.

| Situation | What an advisor would raise |
|---|---|
| Someone relies on their pay | Life and disability insurance, a will, guardians for the children |
| New child | Adding them to the health plan, often within 30 days |
| Divorced | Updating beneficiaries and the will |
| Lost a partner | Survivor benefits |

Taxes and paying for education are left out too.

## Steps a customer can finish

**Decided 2026-12-29:** a step is something they can finish in one sitting, so nobody sees the same
card for two years.

| Long step | Becomes | New fact we need | |
|---|---|---|---|
| Pay off the debt | Set a monthly payoff amount | A payoff plan is set | Already proposed in the [task list draft](task-list-draft.md) |
| Save for emergencies | Set up automatic saving | A regular transfer is on | Already proposed there |
| Raise savings | Raise your savings by 1% | Date of the last increase | Already proposed there |
| Spend within take-home pay | Make a spending plan | A plan is made | New |

**While the long goal is still open,** steps that need spare money wait. For example, someone paying
off a 24% card isn't told to raise retirement savings. They see single cards that cost nothing, such
as naming beneficiaries.

## When we don't know enough

Most facts come from the **customer financial profile**, which customers fill in themselves. A card
can also ask for a missing fact and save the answer, as it does for income today. The profile has
fields for debts with interest rates, retirement status or age, cash savings and a goal, and
take-home pay and spending (confirmed 2026-12-29). We don't know yet how many customers fill
them in.

**Decided 2026-12-29:** where the profile is blank, use age to pick a likely journey, then ask the
one question most likely to change it.

| What we don't know | Age | Start on | First question |
|---|---|---|---|
| Whether they've retired | 65 or older | Make the money last | Are you retired, or when do you plan to be? |
| When they plan to retire | 60 to 64 | Get ready to retire | Same question |
| Debts or missed payments | Under 60 | Whichever later journey fits | Do you carry a credit card balance, or are you behind on any bills? |

A wrong guess costs little under 60, because journeys 2, 5, and 6 all include the employer match
early on. The ages are proposals.

Stage one guesses from age, but doesn't ask the question yet.

**From 70, we assume they've claimed Social Security,** because waiting longer doesn't raise the payment.
The step still shows if we know they haven't claimed, or if they have a partner, who may still have to
decide.

**Asking needs a change.** In `tasks.yaml`, `list_debts` and `confirm_household` don't have
`self_directed_ask` turned on, so these customers are never asked either question. Both also bundle
several questions into one, so they'd need a shorter version.

## What the system returns

**Decided 2026-12-29:** every step left in the journey, in order. Mapping tasks to cards, the filter,
and the wording all happen afterward, in what we already have.

```
Customer facts ──> what's for them, what's done ──> journey ──> next tasks ──> cards
                   (task processor, exists)         (new)
```

For the 45-year-old, that looks like this:

| Order | Task | State | What the card could say |
|---|---|---|---|
| 1 | Get the full match | `open` | "Get the rest of your employer match" |
| 2 | Set a retirement goal | `unknown` | "Set a retirement goal" |
| 3 | Raise savings | `unknown` | "See if you're saving enough" |
| 4 | Choose an investment mix | `unknown` | "Check your investment mix" |

- **A step we're unsure of keeps its place** (decided 2026-12-29). Only the wording changes, so it's
  still true if they've already done it. Today the new engine puts known tasks first instead.
- **Expect many unknowns.** On the seven example customers, 18 of 25 steps were unknown, but the
  first step was known for six of the seven.
- **If the filter removes a step,** the next one shows. Check 3 in S2 of the
  [experiment plan](experiment-plan.md) still matters, because it finds important steps that
  marketing rules remove.
- **The journey's name and reason come with the result.** "You're on Pay off expensive debt" is what
  lets anyone explain a card in one sentence.
- **Single cards come in a separate list,** for when no step is left or the filter removes them all.

To see it, for either kind of client:

```sh
uv run task-processor examples/starter_age_32.json --today 2026-11-15 \
  | uv run journey-engine - --today 2026-11-15 --journey | python3 -m json.tool
```

## Who decides what

**Decided 2026-12-29:** the journey picks the step. The click model only chooses the wording.

| Part | Decides |
|---|---|
| Journey | Which step the customer sees next |
| Marketing and compliance filter | Whether they can see it. Same as today |
| Click model | Which approved message to use for that step. It never changes the order |

## Why each one is in this order

| Journey | Reason, in one sentence |
|---|---|
| Get back on track | Missed payments cost more every month, and nothing else works until there's money left over |
| Pay off expensive debt | A small cushion keeps a surprise bill off the card, the match is money you'd otherwise lose, and then the debt costs more than savings are likely to earn |
| Make the money last | A missed required withdrawal can mean a tax penalty, and the rest depends on how much you take out |
| Get ready to retire | The match is money you'd otherwise lose. Then Social Security and any pension set how much your own savings have to cover |
| Build a safety net | A small cushion covers a surprise bill, the match can't be claimed later, and then full savings cover a lost job |
| Save enough for retirement | Start with an account and any match, because that's money you'd otherwise lose. Then set a goal, so you can tell how much is enough |

Never state a fact we don't have. "You're on step 2 of 4" is fine. "You have no emergency
savings" isn't, unless we know it.

## What would change from today

| Change | Why |
|---|---|
| New step: save a small cushion | Today there's only the full emergency goal, which can take a year |
| "Raise savings" stops waiting for the Social Security and pension estimates | Someone aged 32 shouldn't need a pension estimate before saving more |
| "Set a withdrawal plan" starts before retirement, not after | The U.S. Bank checklist puts it in the last 5 years before |
| Health coverage before Medicare moves into the first phase | It's marked phase 2 today, and a test keeps health care out of phase 1. The U.S. Bank checklist puts it about 5 years before retiring |
| Self-directed customers can be asked about debts and retirement | The age rule needs both answers |
| The order comes from the journey, not from `needs` links | Six lines to explain instead of 46 paths |

## Tried on the example customers

| Customer | Journey | First step | Same first step as the engine today? |
|---|---|---|---|
| `starter_age_32` | Pay off expensive debt | Get the full match | Yes |
| `divorced_age_41` | Save enough for retirement | Open an account | Yes |
| `saver_age_45` | Save enough for retirement | Get the full match | Yes |
| `couple_age_58` | Save enough for retirement | Set a retirement goal | No. The engine starts with spending, which we don't know about |
| `pre_retiree_age_63` | Get ready to retire | Decide when to claim | Yes |
| `retiree_age_74` | Make the money last | Take the required withdrawal | Yes |
| `self_directed_age_75` | Make the money last (by age) | Take the required withdrawal | Yes |

The last one matters most. We know only that customer's age and accounts with us, and many real
self-directed customers may look like this. Without the age rule, they landed on "save enough for
retirement".

## First check: can we place real customers?

**Decided 2026-12-29:** this comes before anything else, in place of the three changes test. That
test times edits, but the reason to switch is that the graph is too hard to explain. It's J1 in the
[experiment plan](experiment-plan.md#j1-can-we-place-real-customers), and can run at the same time as J2,
which asks advisors about the journeys.

**How:** run the six situations on real customers, inside our own systems. Report totals only, and
leave out any group small enough to identify someone. It contacts no customers.

Use what's in the customer financial profile, plus the accounts we hold. Customers enter the profile
themselves, so also report how old the answers are.

```sh
uv run python scripts/check_journeys.py FOLDER --today 2026-11-15
```

`FOLDER` holds one JSON file per customer, like the ones in `examples/`. Run advised clients
separately, with `--advised`.

| Placed | What it means |
|---|---|
| From facts | We know enough to be sure of their journey |
| A guess | A missing fact could change it, or we only have their age to go on. If we don't even know that, they get "Save enough for retirement" |

It also counts customers on each journey, and which missing facts would make us sure. Single customers
and couples are counted apart, because a couple can stay a guess even when we have every fact.

**Find out about missed payments first.** If the profile doesn't say whether someone is behind, almost
nobody can be placed from facts, because we can't rule out "Get back on track". The report will show
`behind_on_payments` as the reason.

**Proposed target:** at least half are placed from facts.

**If it falls short:** collect the one fact that would place the most people, then count again.
Don't show journeys that are mostly guesses.

## Stages

| Stage | What | When |
|---|---|---|
| **One** (built 2026-12-29) | The journeys for both groups, next to today's ordering, and the script for the first check. Nothing was removed | Now |
| **Two** | Remove the old ordering and the links between tasks. Add the small cushion, the withdrawal plan before retirement, the steps customers can finish, and the questions | After the first check passes and an advisor approves the journeys |

Before stage two removes anything, compare the old and new order on the same customers, to see
whether a link was doing something we missed. `--history` doesn't save journeys yet, so stage two
has to add that before any advised client sees one.

**Three fixes made while building.** Running made-up customers through the first version showed that
some tasks would never appear:

- Checking for benefits was a step in one journey, so people on the other five never saw it. It's now
  a single card.
- Retired people who hadn't claimed Social Security never saw that decision, their pension payout, or
  health coverage before Medicare. All three are now steps.
- People retiring soon never saw that they were missing the employer match. It now comes first.

## Questions to settle

We use the default until someone decides. The ones for advisors are on
[the review sheet](advisor-packet/3-journeys.html).

| Question | Who decides | Default |
|---|---|---|
| Does the profile say whether someone is behind on payments? If not, can a card ask? | Data team, compliance | Treat it as unknown |
| Can cards ask self-directed customers about debts and retirement? | Compliance | Use only what's in the profile |
| How big is the small cushion? Others say $1,000, or a month of essentials | Advisor | $500, from the CFPB booklet |
| What counts as high-interest? Published cutoffs run from 5% to 10% | Advisor | 10%, as today |
| How much card balance puts someone on "Pay off expensive debt"? | Advisor | Any amount, even $20 |
| How far over take-home pay puts someone on "Get back on track"? | Advisor | Any amount, even $1 |
| Should someone who is overspending still be told about a match they're missing? | Advisor | No |
| Retiring within 5 years, with card debt: which journey? | Advisor | Pay off expensive debt |
| Someone retiring soon with low emergency savings sees only retirement steps. Should savings be one of them? | Advisor | No |
| Are the six journeys and their order right? | Advisor | As written. No customer sees them until an advisor approves |

## Not now

- **Letting customers choose their journey** (decided 2026-12-29). There's no screen for it. The
  advisor-facing chat could support it later.

## Sources

**Read directly:**

- [CFPB savings booklet](https://files.consumerfinance.gov/f/documents/cfpb_ymyg-savings-booklet.pdf):
  start with $500.
- [CFPB emergency fund guide](https://www.consumerfinance.gov/an-essential-guide-to-building-an-emergency-fund/):
  the right amount depends on your situation. It doesn't say whether saving or debt comes first.
- [U.S. Bank retirement checklist](https://www.usbank.com/retirement-planning/financial-perspectives/retirement-planning-checklist.html):
  when to claim Social Security and a withdrawal strategy both belong in the last 5 years.

**Seen only in search summaries, because the pages wouldn't load. Check them before relying on
them:**

- [Money Crashers](https://www.moneycrashers.com/financial-order-of-operations/): small cushion,
  match, high-interest debt, then full emergency savings. High-interest is about 8%.
- [Schwab](https://www.schwab.com/learn/story/how-to-prioritize-your-savings): debt before full
  emergency savings. High-interest is over 5%.
- [Human Interest](https://humaninterest.com/learn/articles/paying-off-debt-vs-saving-how-to-prioritize/):
  high-interest is above 10%.

The order inside journeys 1 and 6 comes from general practice, not from a source above.
