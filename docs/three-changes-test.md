# The three changes test

> **No longer the first step (2026-12-29).** The reason to switch is now that the graph is too hard to
> explain, not to edit, so this doesn't decide anything. It was also written for the links between tasks,
> not the [journeys](journeys-draft.md). Run it only if you need to know how much editing time a switch
> would save. The [experiment plan](experiment-plan.md) has the new first steps.

**Question:** is the new engine easier to manage than the old one?

That's the main reason to switch, so this comes first. It uses no customer data, and no customer
sees anything. Make the same three changes in both engines, in a test copy of each, and compare
the work.

## Before you start

- [ ] **Agree on the pass mark:** the new engine takes less than half the total hours, and
      nothing changes that shouldn't.
- [ ] **Have the old engine's owner check the three changes.** They were chosen by the people
      building the new engine. Swap any that are unfair, that the old engine already has, or
      that you would never make. A change you really made last year is a good replacement.
- [ ] **Pick one or two people** to do all three in both engines, but not anyone who built the
      new one. If they know the old engine better, that's fine. It makes a win for the new
      engine more convincing.
- [ ] **Give them the notes for both engines,** and let them use the same tools for both,
      including any AI assistant.

## The customer

Use the same made-up customer in both. In the new engine, it's `examples/starter_age_32.json`.

| | |
|---|---|
| Age, pay | 32, single, earns $68,000, takes home $52,000, spends $50,000 |
| Emergency savings | Has $1,200, and the goal is $9,000 |
| Plan at work | Puts in 3%. The employer matches up to 5% |
| Debt | Credit card: $7,500 at 24%. Student loan: $18,000 at 5% |

Today, the new engine's list starts with: get the full employer match, pay off the card, save for
emergencies. Write down what the old engine shows before you change anything.

**The old engine ranks with a click model, so judge it on two lists.** For "it works when", check
the list that goes *into* the model, since the graph only decides which tasks are on it. Also
write down where the model then ranks them. If the task on test ends up low, that isn't a
failure here, but note it.

## The three changes

Start each one from a clean copy, not on top of the last one.

### 1. Add a task: "Set up automatic saving"

It's for anyone who hasn't reached their emergency savings goal. It's done when a regular transfer
into savings is on. It comes right after "save for emergencies", in the full list and when
someone picks emergency savings.

**It works when** the customer sees it right after "save for emergencies", and it goes away once
the transfer is on.

### 2. Change a limit: high-interest debt starts at 8%, not 10%

**To check it,** change the customer: the card is paid off, they put in 5%, and the student loan is
at 9%.

**It works when** "pay off high-interest debt" is first in the list. Before the change, it isn't
there.

### 3. Move a task earlier: pay off high-interest debt before saving for emergencies

Today the new engine shows both, with the card first. After the change, "save for emergencies" has
to wait until the card is paid off.

**It works when** "save for emergencies" is gone from the customer's list, and comes back once the
card is paid.

## For each change

1. Save every test customer's list before you start. For the new engine:

   ```sh
   for file in examples/*.json; do
     uv run task-processor "$file" --self-directed --today 2026-11-15 \
       | uv run journey-engine - --today 2026-11-15 | python3 -m json.tool
   done > before.txt
   ```

2. Start the clock. Make the change, along with any tests and documents that need it, and any
   retraining (see below).
3. Save the lists again as `after.txt` and compare: `diff before.txt after.txt`. The version number
   will differ. Anything else you didn't expect is a mistake, so fix it.
4. Stop the clock when it's ready for someone to review.

Do changes 1 and 3 in the old engine first, and change 2 in the new one first. The second try is
always easier, so this keeps it fair.

**Retraining the click model:**

- Count it only if you would normally retrain for a change like this. If you retrain on a
  schedule anyway, count only the extra work.
- Count the hours people spend: preparing the data, starting the retraining, and checking the
  new model before it goes live.
- Don't count the hours it runs by itself, or the time spent waiting for enough clicks on a new
  card. Write those down separately.
- The new engine has no model, so this is always zero for it.

**Where things are in the new engine:** tasks are in `tasks.yaml`, limits in each package's
`rules.py`, and the rules for "done" in `checks.py`. Tests that state the old answer will fail
until you update them, and so might the examples in `docs/overview.html`. That's part of the work,
so count it. See [Adding a task](../README.md#adding-a-task).

## Results

Count working hours only. "Waiting" is time for approvals, a release, a model to train, or clicks
to come in.

| Change | Engine | Hours, with retraining | Of those, retraining | Waiting | Places changed | Surprises in other customers' lists | Help needed |
|---|---|---|---|---|---|---|---|
| 1. Add a task | Old | | | | | | |
| | New | | 0 | | | | |
| 2. Change a limit | Old | | | | | | |
| | New | | 0 | | | | |
| 3. Move a task earlier | Old | | | | | | |
| | New | | 0 | | | | |
| **Total** | **Old** | | | | | | |
| | **New** | | 0 | | | | |

| Result | What to do |
|---|---|
| The new engine took less than half the hours, with no surprises left | Go on to [S1](experiment-plan.md#s1-missing-facts) |
| Anything else | Stop, and keep the old engine |

Then put the hours saved into [What is it worth?](experiment-plan.md#what-is-it-worth) in the plan,
with how many changes you make in a year, and the hours spent on routine retraining. If both are
small, even a big win here may not pay for the switch.
