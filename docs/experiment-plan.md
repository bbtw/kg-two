# Experiment plan

**Goal:** find out whether the engine's top three steps are right for real
clients, and whether showing them helps clients finish more of what matters.

**Status:** planned, nothing run yet. Written 2026-12-27, updated 2026-12-28.

There are two tracks. Experiments 1 to 10 are for **advised clients**. Experiments
S1 to S10 are for [self-directed customers](#self-directed-track), who see messages
instead of steps. **The self-directed track comes first**, starting with S1 and S2.

The targets below are proposals. Agree on them **before** seeing results, so the
results can't shape the targets.

| # | Experiment | Stage | Owner | Status |
|---|---|---|---|---|
| 1 | Missing facts | 1. Our data | | Not started |
| 2 | Accuracy check | 1. Our data | | Not started |
| 3 | Variety | 1. Our data | | Not started |
| 4 | Advisor load | 1. Our data | | Not started |
| 5 | Changing the rules | 1. Our data | | Not started |
| 6 | Stability | 1. Our data | | Not started |
| 7 | Agreement with advisors | 2. People | | Not started |
| 8 | Simple list comparison | 2. People | | Not started |
| 9 | Wording test | 2. People | | Not started |
| 10 | Live test | 3. Live | | Not started |

Run 1 and 2 first, because missing or wrong facts would make every other result
misleading. Then run 7 and 8, the best tests of whether the advice is any good
and whether we need the engine to give it. The others can fit around them.

## Ground rules

- **No client sees their own result before stage 3.** The wording test uses
  made-up clients.
- **Real client data stays in our own systems.** Reports show totals only, and
  leave out any group small enough to identify someone.
- **Don't change the rules in the middle of an experiment.** Record the version
  of `tasks.yaml` and any changes to `rules.py` with every result.
- **Look at couples separately.** Their household tasks go to an advisor, so
  their results will differ from single clients'.

## Stage 1: Our data

### 1. Missing facts

**Question:** can our customer data support the engine?

**How:** match our fields to `facts.py`, then run the task processor on every
client. Count how often each fact is missing or out of date, and how many tasks
each missing fact leaves blank or waiting.

**Proposed target:** for at least 80% of clients, one or more of the top three
steps is a real action, not a request for facts.

**If it falls short:** collect the facts that hold up the most tasks first. If a
fact can't be collected, rethink the tasks that need it.

### 2. Accuracy check

**Question:** are the 0s and 1s true?

**How:** pick about 50 clients at random. For each, compare every 0 and 1 with
what their advisor knows, or ask the client. Trace each mistake back to its
cause: a wrong fact, an old fact, or a wrong "done when" rule.

**Measure:** the share that are right, with wrong 1s and wrong 0s counted
separately. A wrong 1 is worse, because it hides a task the client still needs. A
wrong 0 only asks for something they've already done.

**Proposed target:** at least 95% are right, with no wrong 1s on tasks that have
a deadline.

**If it falls short:** fix the cause and check a new group of clients before
going on. Otherwise, we can't tell whether a disagreement in experiment 7 comes
from bad data or a bad engine.

### 3. Variety

**Question:** is the advice personal, or does everyone get the same thing?

**How:** count how often each task is the top step, and how often it is in the
top three. Repeat by age group, income group, and single or couple.

**Proposed target:** no single step is first for more than 25% of clients.

**If it falls short:** check for ties first. 35 of the 66 tasks have "high"
importance, and ties go to whichever comes first in the table. Estate tasks are
likely to show this, since a will, a power of attorney, and health care wishes
are for everyone.

### 4. Advisor load

**Question:** can advisors keep up with the tasks sent to them?

**How:** count advisor tasks per client, for couples and single clients. Multiply
by the time one review takes. The example couple in this repo creates nine.

**Proposed target:** set by the advisor team, in hours per week.

**If it falls short:** send advisors only the top few per couple, or put
household data ahead of the other work.

### 5. Changing the rules

**Question:** which of our numbers really matter?

**How:** change one at a time, and count how many clients get a different top
step or a different top three.

| Rule | Now | Also try |
|---|---|---|
| High-interest debt | 10% | 8%, 12% |
| Full emergency savings | 3 months | 6 months |
| Growth after inflation | 4% | 3%, 5% |
| Savings spent in first year of retirement | 4% | 3.5%, 4.5% |
| Life insurance need | 10 years of income | 7, 12 |
| Close deadline | 60 days | 30, 90 |
| Employer match or high-interest debt first | Match | Debt |

**How to use it:** a number that changes the top three for more than 5% of
clients needs a careful advisor decision. The rest can be settled quickly.

### 6. Stability

**Question:** does the advice jump around when nothing important changed?

**How:** if we have dated history, run several months of it day by day. Count
changes in the top step, and split them into those with a clear cause (a task
completed, a new fact, a deadline) and those without.

**Proposed target:** at least 95% of changes have a clear cause.

**If it falls short:** look first at balances that move slightly above and below
a limit, such as emergency savings.

## Stage 2: People, but not live

### 7. Agreement with advisors

**Question:** would our advisors give the same advice?

**How:**

1. Pick about 80 clients that cover ages, incomes, single clients, and couples.
   Add about 20 hard cases on purpose: a recent divorce, a job loss, a death in
   the family, or missed payments. Report these separately, since they aren't
   typical, but bad advice does the most harm here.
2. Two or three advisors each choose the top three steps for every client, from
   the same facts and the same 66 tasks. They don't see the engine's answer or
   each other's. They also note anything important that isn't in the 66.
3. Compare the engine with each advisor, and the advisors with each other.

**Measure:** how many of the three steps match, and whether the first step does.

**Proposed target:** the engine agrees with advisors as often as they agree with
each other.

**If it falls short:** go through the differences one by one. Each is a wrong
fact, a wrong rule, a missing task, or a real difference of opinion. If advisors
disagree with each other a lot, settle that before changing the engine.

**Also ask:** would any of the engine's top steps have been harmful? Even one
has to be understood before stage 3.

### 8. Simple list comparison

**Question:** does the engine beat a plain checklist?

**How:** before anyone sees the results of experiment 7, have an advisor put the
66 tasks in one fixed order for everyone. For each client in experiment 7, take
the first three that apply and aren't completed. Compare those with the
advisors' choices, the same way as the engine's. This needs no extra time from
the advisors who made the choices.

**Proposed target:** the engine matches the advisors' steps at least 10
percentage points more often than the list does.

**If it falls short:** use the list. We would still need the task processor for
the 0s and 1s, but not the engine's ranking.

### 9. Wording test

**Question:** do clients understand the steps?

**How:** show 5 to 8 clients the top three steps for a made-up client like them,
with the reasons. Ask them to say in their own words what they would do next,
and why. Don't explain or help. Cover the steps that came up most in
experiment 3.

**Proposed target:** no step is misunderstood by more than one person.

**If it falls short:** rewrite the step in `tasks.yaml`, get the new wording
approved, and test it with different people.

## Stage 3: Live test

### Before it starts

- [ ] Experiments 1, 2, 7, 8, and 9 met their targets
- [ ] Advisors approved the tasks, wording, and rules
- [ ] Compliance approved the test
- [ ] Task lists and the steps shown are being saved for every client (`--history`)
- [ ] The client screen shows only the client list, never the advisor list

### 10. Live test

**Question:** do clients finish more steps when they see the engine's top three?

**How:** put clients into two groups at random. One sees the engine's steps, and
the other gets what they get today. Run the engine for **both** groups and save
the results, but don't show them to the second group. That way both groups are
measured on the same thing.

**Main measure:** the share of clients who complete at least one of their first
top three steps within 90 days. Count a 0 that turns into a 1, not clicks.
Report answered questions separately from completed actions, since answering is
much easier.

**Also report completed steps by importance.** Easy steps are finished more
often, so the main measure alone could reward easy advice over important advice.

**Check again after 12 months:** are clients better off? Compare emergency
savings, high-interest debt, saving rate, and gaps in insurance. This only works
if some clients stay in the second group for the full 12 months, so decide that
before the test starts.

**Clients needed in each group** (80% chance of detecting a real change, 5%
chance of a false alarm):

| Completed today | With the engine | Clients per group |
|---|---|---|
| 10% | 15% | about 700 |
| 20% | 25% | about 1,100 |
| 20% | 30% | about 300 |

We don't know today's rate yet. Use saved task lists to measure it first.

**Also watch:** clients who opt out, complaints, advisor hours, and whether the
results hold across age and income groups.

**Rules for this test**

- **Everyone gets deadline reminders**, including required withdrawals and
  Medicare. Leave those two tasks out of the main measure.
- **Start with single clients.** Partners could land in different groups until
  household data is ready.
- **Decide the end date in advance**, and don't stop early because the results
  look good. Do stop early if clients could be harmed.

## Self-directed track

**Goal:** find out whether the engine picks better messages than we pick today, and
whether customers finish more of what matters because of it.

The engine returns a ranked list of tasks. The messaging engine then shows the
first message the customer is eligible for. A task is `open` when we know the
customer needs it, and `unknown` when we can't be sure.

### What we already know from outside

I found no study that tests our main claim: that choosing the right *next task* gets
people to finish more. Studies of similar messages suggest **small gains**:

| Study | Result |
|---|---|
| [Estonia, 128,000 people](https://www.netspar.nl/wp-content/uploads/Reinson-et-al-Encouraging-pension-savings-E-mail-reminder-megastudy-08-10-2025.pdf) | One reminder before a tax deadline raised contributors from 8.96% to 9.90%. Different wordings did about equally well |
| [Paraguay, 4,028 people](https://economia.uc.cl/wp-content/uploads/2026/08/1-s2.0-S0167268124001409-main.pdf) | Texts with a personal savings goal raised saving, and general texts did little. The gain faded once the texts stopped |
| [US employer match](https://clear.dol.gov/study/100-bills-sidewalk-suboptimal-investment-401k-plans-choi-et-al-2011) | Telling workers about the match they were missing had no significant effect |
| [126 US government trials](https://www.nber.org/papers/w27594) | Average gain of 1.4 points, against 8.7 in published studies |

The first two compare a message with *no* message. We would compare a better-chosen
message with today's, so expect less. The last two were read only in summary.

### What is it worth?

Agree on these before S1. Without them, we can't say what result is good enough.

| | Our number |
|---|---|
| Customers with an `open` task we can see finished | From S1 |
| What one finished task is worth to us | |
| Cost to build the connections, and to run it each year | |
| **Smallest gain that would pay for it** | |

> Yearly value = customers × gain in the share who finish × value of a finished task

For example, a half-point gain across 100,000 customers is 500 more finished tasks.

This number decides whether we build it. It must never decide which task a customer
sees.

### When to stop

Each step costs more than the one before, so stop at the first one that fails.

| Step | Go on if | If not |
|---|---|---|
| S1. Count | At least half of customers have an `open` task | Collect the one or two facts that would help most and count again, or stop |
| S2. One-task test | The gain is at least the smallest one worth having | **Stop.** Don't build the connections |
| S3 to S5, and S9 | Each meets its target | Fix it and check again |
| S10. Live test | The engine beats both other groups | Use the checklist, or keep today's approach |

### The experiments

| # | Experiment | Based on | Status |
|---|---|---|---|
| S1 | Missing facts | 1 | Not started |
| S2 | One-task test | New | Not started |
| S3 | Accuracy check | 2 | Not started |
| S4 | Message coverage | New | Not started |
| S5 | Harm and usefulness review | 7 | Not started |
| S6 | Variety | 3 | Not started |
| S7 | Changing the rules | 5 | Not started |
| S8 | Stability | 6 | Not started |
| S9 | Wording test | 9 | Not started |
| S10 | Live test | 8 and 10 | Not started |

The first phase covers 31 tasks: saving, retirement, and beneficiaries on accounts
held with us. Life events, health care, insurance, taxes, education, and the rest of
estate planning come later, with advisors.

Run S1 to S5 first, in that order. S6 to S9 can fit around S3 to S5, but S9 has to
finish before S10. There is no advisor load to measure. The ground rules above apply
here too, with two exceptions: the one about couples' advisor tasks, and S2, where
customers see one approved message before the live test.

### S1. Missing facts

**Question:** for how many customers do we know enough to be specific?

**How:** run both apps in self-directed mode on every customer. Leave out any fact
we only partly know, such as cash when they may bank elsewhere. Count the customers
with at least one `open` task, and which missing facts cause the most `unknown`s.

**Proposed target:** at least half of customers have one or more `open` tasks.

**If it falls short:** most customers will only get general messages. Look for the
one or two facts that would turn the most tasks from `unknown` to `open`. General
messages alone probably won't do much.

### S2. One-task test

**Question:** does one specific message get more customers to finish a task at all?

This needs no engine, only a list of customers and a message.

**Task:** add a missing beneficiary. Our own records show who needs it and who
finishes it, and the message is unlikely to do harm.

**Before it starts**

- [ ] Checked about 50 of the customers on the list, and all really have an account
      with no beneficiary that should have one
- [ ] Compliance approved the message and who gets it
- [ ] The message links straight to the form
- [ ] Agreed on the smallest gain worth having, and the end date

**How:** as each customer on the list first visits, put them into a group at random.

| Group | Sees |
|---|---|
| Specific | "Your IRA has no beneficiary", in a normal message slot |
| Today | What they would see now |
| General (only if there are enough customers) | "Do your accounts have a beneficiary?" |

The general group shows whether being specific matters. That tells us how much an
`open` task is worth over an `unknown` one.

**Main measure:** the share who add a missing beneficiary within 90 days. Count
everyone in the group, whether or not they noticed the message.

**Customers needed:** use the table in S10.

**If it falls short:** stop. This is one of the easier tasks to finish. If a clear
message with a direct link doesn't move it, choosing between messages won't help.

**If it works:** go on, but don't take it as proof. It shows that a message can help,
not that ranking does, or that harder tasks like saving more would move too. When the
test ends, send the message to everyone who still needs it.

### S3. Accuracy check

**Question:** when we say a task is `open`, are we right?

**How:** pick about 150 `open` tasks at random, across many customers and task
types. Check each against our own records, or ask the customer. Also check a smaller
group of tasks marked completed.

**Measure:** the share of `open` tasks that are wrong. For advised clients, a wrong 1
is the worst mistake. Here it is a wrong `open`, because we would tell a customer
something false about their own money.

**Proposed target:** none wrong out of 150, which means the true rate is probably
below 2%.

**If it falls short:** find the cause. If it is a fact we only partly know, stop
sending that fact, so the task becomes `unknown`.

### S4. Message coverage

**Question:** do we have an approved message for the tasks the engine ranks highest?

**How:** tag every message with its task, and whether it is specific (for `open`) or
general (for either). For each customer, find the highest-ranked task with a message
they are eligible for, and record its rank.

**Proposed target:** for at least 80% of customers, it is one of their top three
tasks.

**If it falls short:** write messages for the tasks skipped most often. If the
messaging engine usually ends up at the ninth task, our ranking isn't deciding much,
and S10 can't tell us whether it works.

### S5. Harm and usefulness review

**Question:** is each message useful and appropriate for the customer who would get it?

**How:** pick about 100 customers, including hard cases such as very low savings, heavy
debt, or missed payments. Show two or three reviewers, including
someone from compliance, only the facts we have and the message we would show. For
each one, they answer: is it useful, is it appropriate, and does it reveal something
the customer wouldn't expect us to know?

**Proposed target:** no harmful messages, and at least 80% rated useful.

**If it falls short:** fix the task, the rule, or the message, then review new
customers.

### S6. Variety

**Question:** do customers with few known facts all get the same message?

**How:** the same as experiment 3, on the message each customer would get. Count
customers with an `open` task separately from those with none.

**Proposed target:** no single task is first for more than 25% of customers in
either group.

**If it falls short:** rotate the general messages, or collect one more fact.

### S7. Changing the rules

**Question:** which ranking choices really matter?

**How:** the same as experiment 5, plus one more. The engine ranks tasks we know are
needed above tasks we're unsure about, even if they matter less. Try importance
first, and count how many customers would get a different message.

**How to use it:** if more than 5% would, have the reviewers in S5 compare both.

### S8. Stability

The same as experiment 6, on the top task at each page visit.

### S9. Wording test

**Question:** do customers read each message the way we meant it?

**How:** the same as experiment 9, with messages. For general messages, also ask:
"What does this say about you?" The right answer is "nothing". A customer who
answers "it says I don't have a retirement goal" has read a claim we didn't mean to make.

**Proposed target:** no message is misunderstood by more than one person.

### S10. Live test

**Question:** do customers finish more when the engine picks the message, and do we need
the engine to do it?

**Compare on paper first.** This needs no customers. Have an advisor put the first-phase
tasks in one fixed order. For every customer, compare the message this checklist would
pick with the engine's pick. **If they differ for fewer than 10% of customers, use the
checklist and skip the engine group.**

**Before it starts**

- [ ] S1 to S5 and S9 met their targets
- [ ] The checklist's order is fixed and won't change during the test
- [ ] Compliance approved the messages **and** how customers are chosen for them
- [ ] We listed which tasks we can see finished in our own data
- [ ] For all groups, the ranked list and the message shown are saved on every
      visit. `--history` doesn't cover this, so the messaging engine has to do it
- [ ] "Not interested" is kept in the messaging engine, not recorded as completed

**How:** put customers into three groups at random. Run the engine and the checklist for
everyone, so all groups are measured the same way, but use each only in its own group.

| Group | Who picks the message |
|---|---|
| Engine | The engine's ranking |
| Checklist | The fixed order, skipping tasks that are done or not for them |
| Today | The way it is done now |

- **Change only who picks.** All groups use the same messages, page slots, and
  repeat limits. Otherwise we would be testing the messages, not the engine.
- **Assign customers, not visits**, so nobody switches groups. Keep partners in the
  same group if we can link them.

**Main measure:** the share of customers who finish at least one task within 90 days
that was `open` on their first visit. Only include tasks we can see finished in our
own data, such as adding a beneficiary. Count everyone who had such a task on their
first visit, whether or not they noticed a message.

**Two comparisons, in this order**

1. Engine against today, using everyone in those groups.
2. Only if the engine wins, engine against checklist. Use only customers for whom the
   two would have picked different messages on their first visit. For everyone else,
   the groups saw the same thing.

**What we do with the result**

| Result | Decision |
|---|---|
| The engine beats today and the checklist | Use the engine |
| The engine beats today, but not clearly the checklist | Use the checklist. It is simpler |
| The engine doesn't beat today | Keep today's approach |

Beating today also means the gain is at least the smallest one worth having.

**Report separately**

- Finished tasks by importance, so easy tasks don't hide important ones.
- Clicks on messages about tasks we can't see finished, such as a card
  paid off at another bank. A click is interest, not progress.

**Customers needed in each group** (80% chance of detecting a real change, 5% chance
of a false alarm). Plan for the rows in bold. The outside studies found gains of about one
point against no message, so a half point against today's messages is more realistic:

| Finished today | With the engine | Customers per group |
|---|---|---|
| **2%** | **2.5%** | **about 13,800** |
| 2% | 3% | about 3,800 |
| **5%** | **5.5%** | **about 31,200** |
| 5% | 6% | about 8,200 |
| 5% | 7% | about 2,200 |

These are customers with an `open` task we can see finished, not all customers. S1
shows how many there are. With three groups, the total is three times the number shown,
and the checklist comparison needs that many customers whose messages would differ.
Measure today's rate before choosing a row. If we don't have
enough customers, run the test for longer or don't run it. A test that is too small
can't tell "no effect" from "a small one".

**Rules for this test**

- **Everyone gets deadline messages**, such as required withdrawals. Leave those
  tasks out of the main measure.
- **Decide the end date in advance**, and don't stop early because the results look
  good. Do stop if a message turns out to be false or harmful.

**Also watch:** opt-outs, complaints, "not interested" replies, and whether the
results hold across age and income groups.

**If the engine doesn't win:** the task processor can still help, by stopping messages
about tasks that are already done. The checklist needs it too.

## What won't prove it works

- **Past data alone.** Clients who finished tasks before may simply have been
  more motivated.
- **Clicks and time on the page.** They show interest, not progress.
- **More 1s overall.** Some tasks finish on their own, which is why the live test
  needs a second group.

## Results

Add a row for each run, including the ones that didn't work out.

| Date | # | Task table version | What we found | What we decided |
|---|---|---|---|---|
| | | | | |
