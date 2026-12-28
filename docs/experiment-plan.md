# Experiment plan

**Goal:** find out whether the engine's top three steps are right for real
clients, and whether showing them helps clients finish more of what matters.

**Status:** planned, nothing run yet. Written 2026-12-27.

There are two tracks. Experiments 1 to 10 are for **advised clients**. Experiments
S1 to S9 are for [self-directed customers](#self-directed-track), who see messages
instead of steps.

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

| # | Experiment | Based on | Status |
|---|---|---|---|
| S1 | Missing facts | 1 | Not started |
| S2 | Accuracy check | 2 | Not started |
| S3 | Message coverage | New | Not started |
| S4 | Harm and usefulness review | 7 | Not started |
| S5 | Variety | 3 | Not started |
| S6 | Changing the rules | 5 | Not started |
| S7 | Stability | 6 | Not started |
| S8 | Wording test | 9 | Not started |
| S9 | Live test | 8 and 10 | Not started |

The first phase covers 31 tasks: saving, retirement, and beneficiaries on accounts
held with us. Life events, health care, insurance, taxes, education, and the rest of
estate planning come later, with advisors.

Run S1 to S4 first, in that order. S5 to S8 can fit around them, but S8 has to
finish before S9. There is no advisor load to measure. The ground rules above apply
here too, except the one about couples' advisor tasks.

### S1. Missing facts

**Question:** for how many customers do we know enough to be specific?

**How:** run both apps in self-directed mode on every customer. Leave out any fact
we only partly know, such as cash when they may bank elsewhere. Count the customers
with at least one `open` task, and which missing facts cause the most `unknown`s.

**Proposed target:** at least half of customers have one or more `open` tasks.

**If it falls short:** most customers will only get general messages. Look for the
one or two facts that would turn the most tasks from `unknown` to `open`.

### S2. Accuracy check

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

### S3. Message coverage

**Question:** do we have an approved message for the tasks the engine ranks highest?

**How:** tag every message with its task, and whether it is specific (for `open`) or
general (for either). For each customer, find the highest-ranked task with a message
they are eligible for, and record its rank.

**Proposed target:** for at least 80% of customers, it is one of their top three
tasks.

**If it falls short:** write messages for the tasks skipped most often. If the
messaging engine usually ends up at the ninth task, our ranking isn't deciding much,
and S9 can't tell us whether it works.

### S4. Harm and usefulness review

**Question:** is each message useful and appropriate for the customer who would get it?

**How:** pick about 100 customers, including hard cases such as very low savings, heavy
debt, or missed payments. Show two or three reviewers, including
someone from compliance, only the facts we have and the message we would show. For
each one, they answer: is it useful, is it appropriate, and does it reveal something
the customer wouldn't expect us to know?

**Proposed target:** no harmful messages, and at least 80% rated useful.

**If it falls short:** fix the task, the rule, or the message, then review new
customers.

### S5. Variety

**Question:** do customers with few known facts all get the same message?

**How:** the same as experiment 3, on the message each customer would get. Count
customers with an `open` task separately from those with none.

**Proposed target:** no single task is first for more than 25% of customers in
either group.

**If it falls short:** rotate the general messages, or collect one more fact.

### S6. Changing the rules

**Question:** which ranking choices really matter?

**How:** the same as experiment 5, plus one more. The engine ranks tasks we know are
needed above tasks we're unsure about, even if they matter less. Try importance
first, and count how many customers would get a different message.

**How to use it:** if more than 5% would, have the reviewers in S4 compare both.

### S7. Stability

The same as experiment 6, on the top task at each page visit.

### S8. Wording test

**Question:** do customers read each message the way we meant it?

**How:** the same as experiment 9, with messages. For general messages, also ask:
"What does this say about you?" The right answer is "nothing". A customer who
answers "it says I don't have a retirement goal" has read a claim we didn't mean to make.

**Proposed target:** no message is misunderstood by more than one person.

### S9. Live test

**Question:** do customers finish more when the engine picks the message?

**Before it starts**

- [ ] S1, S2, S3, S4, and S8 met their targets
- [ ] Compliance approved the messages **and** how customers are chosen for them
- [ ] We listed which tasks we can see finished in our own data
- [ ] For both groups, the ranked list and the message shown are saved on every
      visit. `--history` doesn't cover this, so the messaging engine has to do it
- [ ] "Not interested" is kept in the messaging engine, not recorded as completed

**How:** put customers into two groups at random. In one, the engine's ranking picks
the message. In the other, messages are picked the way they are today. Run the
engine for both, but use its list in only the first group.

- **Change only who picks.** Both groups use the same messages, page slots, and
  repeat limits. Otherwise we would be testing the messages, not the engine.
- **Assign customers, not visits**, so nobody switches groups. Keep partners in the
  same group if we can link them.

**Main measure:** the share of customers who finish at least one task within 90 days
that was `open` on their first visit. Only include tasks we can see finished in our
own data, such as adding a beneficiary. Count everyone who had such a task on their
first visit, whether or not they noticed a message.

**Report separately**

- Finished tasks by importance, so easy tasks don't hide important ones.
- Clicks on messages about tasks we can't see finished, such as a card
  paid off at another bank. A click is interest, not progress.

**Customers needed in each group** (80% chance of detecting a real change, 5% chance
of a false alarm). A message does less than an advisor, so expect a smaller change
and plan for more people:

| Finished today | With the engine | Customers per group |
|---|---|---|
| 2% | 3% | about 3,800 |
| 5% | 6% | about 8,200 |
| 5% | 7% | about 2,200 |

These are customers with an `open` task we can see finished, not all customers. S1
shows how many there are. Measure today's rate before choosing a row.

**Rules for this test**

- **Everyone gets deadline messages**, such as required withdrawals. Leave those
  tasks out of the main measure.
- **Decide the end date in advance**, and don't stop early because the results look
  good. Do stop if a message turns out to be false or harmful.

**Also watch:** opt-outs, complaints, "not interested" replies, and whether the
results hold across age and income groups.

**If the engine doesn't win:** keep picking messages the way we do today. The task
processor can still help, by stopping messages about tasks that are already done.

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
