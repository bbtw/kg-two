# Experiment plan

**What the system is for:** to do for self-directed customers what an advisor would. It looks
at their data and shows the next tasks they should work on, either overall or in an area they
pick: emergency savings or retirement.

**Goal:** find out whether the new engine can replace the old one. The main reason to replace it
is that it should be **easier to manage**. We don't expect customers to finish more. We need to
show that its next steps are at least as good, and that customers don't finish fewer.

**The old engine** already shows next best action cards to self-directed customers, and
customers have finished the steps on them. No advisor has seen steps from either engine.
In this plan, "the engine" means the new one.

**Status:** planned, nothing run on real data yet. Written 2026-12-27, updated 2026-12-28.

There are two tracks. Experiments 0 to 10 are for **advised clients**. Experiments S1 to S11
are for [self-directed customers](#self-directed-track), who see messages instead of steps.
**The self-directed track comes first**, starting with the [three
changes](#what-is-it-worth), then S1 and S2.

The targets below are proposals. Agree on them **before** seeing results, so the
results can't shape the targets.

| # | Experiment | Stage | Owner | Status |
|---|---|---|---|---|
| 0 | First look with advisors | Before the rest | | Not started |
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

Run 0 first. It's quick, and there's no point in the rest if advisors wouldn't use the
steps. Then run 1 and 2, because missing or wrong facts would make every other result
misleading. After that, run 7 and 8, the best tests of whether the advice is any good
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

## Before the rest

### 0. First look with advisors

**Question:** would advisors use a list of the top three actions for each client they manage?

Don't build a screen for this. Paper or a simple table is enough.

**How:** ask three to five advisors to each pick five of their own clients. Then:

1. They write down the top three actions for each client, **before** seeing ours.
2. Show them ours. For each action, ask: Would you act on it? Did you already know? What's
   missing?
3. Show all five clients in one list, with each one's top action and why it matters now. Ask
   which client they would call first, and why.

| Client | Top action | Why now |
|---|---|---|
| Client A | Take this year's required withdrawal | Due December 31 |
| Client B | Get the full employer match | Missing out on match money |
| Client C | Set a retirement goal | No deadline |

The engine ranks actions for one client, not clients against each other, so put the five in
order by hand: close deadlines first, then importance. An advisor with 100 clients would have
up to 300 actions, so what they say about step 3 decides whether we need to build that ranking.

**Proposed target:** most of the advisors say they would use the list, and most find at least
one action they would take and hadn't thought of.

**If it falls short:** don't build an advisor screen. Find out whether the actions were wrong,
already known, or not useful.

**What this doesn't show:** that the actions are right (experiment 7), or that clients finish
more (experiment 10). The rules aren't approved yet, so advisors shouldn't pass our actions on
to clients. If they spot something real, they handle it the way they normally would.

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
3. Then show each advisor three sets of steps for each client: the engine's, the simple
   method's from experiment 8, and another advisor's. **Don't say which is which.** They
   rate each set good, acceptable, poor, or harmful, and put the three in order, best first.

**Measure:** how often each set is rated poor or harmful. Also report how many of the
three steps match, but don't rely on it. 35 of the 66 tasks have "high" importance, so
two good advisors can pick different steps.

**Proposed target:** the engine's steps are rated poor or harmful no more often than
another advisor's.

**If it falls short:** go through the differences one by one. Each is a wrong
fact, a wrong rule, a missing task, or a real difference of opinion. If advisors
disagree with each other a lot, settle that before changing the engine.

**Any step rated harmful** has to be understood before stage 3.

### 8. Simple list comparison

**Question:** what is the simplest method that does as well as the engine?

**How:** before experiment 7 starts, have an advisor put the 66 tasks in one fixed order
for everyone. That advisor can't take part in experiment 7. Then pick each client's
first three steps four ways:

| Method | What it adds |
|---|---|
| 1. Fixed order | Skips tasks that are done or not for them |
| 2. Close deadlines first | Deadlines within 60 days go to the top |
| 3. Confirm again first | So do tasks a family change put in doubt |
| 4. The engine | Waits for earlier steps, and moves up what a deadline is waiting for |

In the blind rating, use method 3 as the simple method, since it has the most rules. Then
look **only at the clients where method 3 and the engine give different steps**. Including
the rest would hide the difference, because both get the same rating there.

**Proposed target:** for those clients, the engine's steps are rated poor or harmful less
often than method 3's, and most advisors put the engine's ahead of method 3's for at least
65% of them. This needs about 60 such clients. How often each method matches the advisors'
own steps is worth reporting, but it isn't a target, for the reason in experiment 7.

**If it falls short:** use the simplest method that does as well. We would still need
the task processor for the 0s and 1s, but not the engine's ranking. The engine should do
more for advised clients, because we know more facts and tasks wait for each other. In a
quick check on made-up clients with no recent family change, method 3 and the engine shared
only about 70% of their top three steps, often because the engine asks for missing facts
first. That shows they differ, not which is better.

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
- [ ] We have enough advisors for the gain we expect (see the table below)

### 10. Live test

**Question:** do clients finish more of what matters when they see their top three steps?

**How:** put **advisors** into two groups at random, and keep all of an advisor's clients
together. Otherwise, an advisor who sees the steps for one client will start using them
with the others. One group's clients see the steps from the method chosen in experiment
8, and the other's get what they get today. Run it for **both** groups and save the
results, but don't show them to the second group. That way both groups are measured on
the same thing.

**Main measure:** the share of clients who complete at least one **important** step
within 90 days that was open when they started. Important means "top" or "high" in
`tasks.yaml`. Count a 0 that turns into a 1, not clicks, and don't count answered
questions, because answering is much easier.

**Report separately**

- The share who complete any of their first three steps, and any answered questions.
- How many important steps each client completes in 90 days. This shows whether people
  keep going after the first step.
- Time advisors spend getting ready for meetings.

**Check again after 12 months:** are clients better off? Compare emergency
savings, high-interest debt, saving rate, and gaps in insurance. This only works
if some clients stay in the second group for the full 12 months, so decide that
before the test starts.

**Advisors needed in each group** (80% chance of detecting a real change, 5%
chance of a false alarm):

| Completed today | With the engine | Advisors per group, 50 clients each | Clients per group, if assigned one at a time |
|---|---|---|---|
| 10% | 15% | about 28 | about 700 |
| 20% | 25% | about 44 | about 1,100 |
| 20% | 30% | about 12 | about 300 |

Count only clients with an important step open. One advisor's clients tend to act alike, so
assigning advisors takes about twice as many clients. That assumes they are only slightly
alike (0.02), so measure it first. We don't know today's rate yet either. Use saved task
lists for both. Plan for a few spare advisors, since some will drop out.

**More clients can't make up for too few advisors.** The first row needs at least 14
advisors per group, however many clients each one has.

**If we don't have enough advisors:** show the steps only in the client portal, not to
advisors, and assign clients one at a time. That tests the portal, not how advisors use the
steps. Don't move advisors over in waves instead. Everyone would end up with the engine, so
there would be no second group left for the 12-month check.

**Also watch:** clients who opt out, complaints, advisor hours, and whether the
results hold across age and income groups.

**Rules for this test**

- **Everyone gets deadline reminders**, including required withdrawals and
  Medicare. Leave those tasks out of the main measure.
- **Start with single clients.** Partners could land in different groups until
  household data is ready.
- **Decide the end date in advance**, and don't stop early because the results
  look good. Do stop early if clients could be harmed.

## Self-directed track

**Goal:** find out whether the new engine is easier to manage, picks what an advisor would,
and loses nothing the old one does well.

The engine returns a ranked list of tasks. The messaging engine then shows the
first message the customer is eligible for. A task is `open` when we know the
customer needs it, and `unknown` when we can't be sure. A next best action card counts as a
message.

**If the old engine is no longer running,** S2, S6, and S7 can use its cards from the earlier
test, but S11 has to compare against whatever customers see now.

### What we already know from our own test

Self-directed customers finished next best action cards picked by the old engine. In the
emergency savings journey, they opened a goal, added their income, and added accounts to the
goal. So people will act on cards, and will keep going from one step to the next.

It doesn't show that they saved more. It also can't tell us how many would have done it
anyway, unless some customers saw no cards. Fill this in with totals only:

| Card | Saw it | Started | Finished |
|---|---|---|---|
| Open an emergency savings goal | | | |
| Add income | | | |
| Add accounts to the goal | | | |
| Each other card | | | |

- Dates of the test:
- Were some customers picked at random to see no cards? If so, how many finished anyway?

**The new engine can suggest all three.** Adding income and adding accounts are questions, not
tasks. It asks each one right after the first task the answer would help with, so "add your
accounts" comes after "save for emergencies". Questions never count as `open` tasks.

### What we already know from outside

I found no study that tests our main claim: that choosing the right *next task* gets
people to finish more. Studies of similar messages suggest **small gains**:

| Study | Result |
|---|---|
| [Estonia, 128,000 people](https://www.netspar.nl/wp-content/uploads/Reinson-et-al-Encouraging-pension-savings-E-mail-reminder-megastudy-08-10-2025.pdf) | One reminder before a tax deadline raised contributors from 8.96% to 9.90%. Different wordings did about equally well |
| [Paraguay, 4,028 people](https://economia.uc.cl/wp-content/uploads/2026/08/1-s2.0-S0167268124001409-main.pdf) | Texts with a personal savings goal raised saving, and general texts did little. The gain faded once the texts stopped |
| [US employer match](https://clear.dol.gov/study/100-bills-sidewalk-suboptimal-investment-401k-plans-choi-et-al-2011) | Telling workers about the match they were missing had no significant effect |
| [126 US government trials](https://www.nber.org/papers/w27594) | Average gain of 1.4 points, against 8.7 in published studies |

The first two compare a message with *no* message. We would compare the new engine's choice
with the old one's, so expect little or no gain. The last two were read only in summary.

### What is it worth?

**The main reason to switch is that the new engine is easier to manage** (decided December 28,
2026). Fewer wasted messages would be a bonus. We have to show three things:

| What we need to show | Where we find out | Pass mark |
|---|---|---|
| It's easier to manage | The three changes below | Changes take less than half the work |
| It picks what an advisor would, at least as well as the old engine | S7 | Reviewers don't prefer the old engine's cards |
| Customers don't finish fewer tasks | S11 | We can rule out a drop bigger than the one we agree is fine |

**To check "easier to manage"**, make the same three changes in both engines: add a task,
change a limit, and move a task earlier. Have the same people do both if possible. Record
the hours, how many places had to change, and whether anything else broke. **Do this first.**
It needs no customer data, and if it fails, there's no reason to switch.

This can't be a reason to choose the new engine over a checklist, because both follow written
rules and are easy to change. S6 and S7 settle that.

Fill these in **before S1**. Otherwise, something will always look like a success.

| | Our number |
|---|---|
| Biggest drop in finished tasks that would still be fine (pass mark for S11) | |
| Changes we make in a year, and hours each one takes in the old engine | |
| Cost to connect the new engine, run it each year, and switch the old one off | |

> Yearly saving = changes each year × hours saved on each one

These numbers decide whether we switch. They must never decide which task a customer sees.

### When to stop

The costly steps come last, so stop as soon as one says to.

| Step | Go on if | If not |
|---|---|---|
| The three changes | They take less than half the work | **Stop**, and keep the old engine |
| S1. Any `open` task | At least half of customers have one | Collect the one or two facts that would help most and count again, or stop |
| S1. Enough for S11 | Enough customers have an important one we can see finished | Collect facts that show more important tasks. If that isn't enough, see "If we don't have enough customers" in S11 |
| S2. The old engine's cards | Go on either way | At 5% or more, the task processor is worth having as a filter, whatever happens later |
| S4, S5, S7, and S10 | Each meets its target | Fix it and check again |
| S6. Compare methods | Always go on, with the simplest method that does as well | |
| S7. Old against new | Reviewers don't clearly prefer the old engine's cards | Find out why before any live test |
| S11. Live test | We can rule out a drop bigger than the one we agreed is fine | Keep the old engine |

### The experiments

| # | Experiment | Based on | Status |
|---|---|---|---|
| S1 | Missing facts | 1 | Trial run on made-up customers |
| S2 | Check the old engine's cards | New | Not started |
| S3 | One-task test | New | Not needed to switch engines |
| S4 | Accuracy check | 2 | Not started |
| S5 | Message coverage | New | Not started |
| S6 | Compare methods on paper | 5 and 8 | Trial run on made-up customers |
| S7 | Blind review | 7 | Not started |
| S8 | Variety | 3 | Not started |
| S9 | Stability | 6 | Not started |
| S10 | Wording test | 9 | Not started |
| S11 | Live test | 10 | Not started |

The first phase covers 31 tasks: saving, retirement, and beneficiaries on accounts
held with us. Life events, health care, insurance, taxes, education, and the rest of
estate planning come later, with advisors.

Make the three changes first. Then run S1, S2, and S4 to S7 in that order. S8 to S10 can fit
around S4 to S7, but S10 has to finish before S11. There is no advisor load to measure. The
ground rules above apply here too, with two exceptions: the one about couples' advisor
tasks, and S3 if we run it, where customers see one approved message before the live test.

### S1. Missing facts

**Question:** for how many customers do we know enough to be specific?

**How:** run both apps in self-directed mode on every customer. Leave out any fact
we only partly know, such as cash when they may bank elsewhere. Count the customers
with at least one `open` task, and which missing facts cause the most `unknown`s.

`scripts/check_customer_data.py` does this and S6 together, and prints totals only. The
[README](../README.md#testing-on-real-data) shows how to run it. Tell it which tasks we can
see finished (`--can-see-finished`), or it can't check the second target.

**Proposed targets**

1. At least half of customers have one or more `open` tasks.
2. Enough customers can be in the live test: about 25,000 to 60,000 in total to rule out a
   drop of half a point, or fewer if a bigger drop would be fine (see S11). They need an
   `open` task that is important ("top" or "high"), isn't a deadline, and that we can see
   finished.

The first can pass while the second fails. This is what the script found for 4,000 made-up
customers. Real customers will differ:

| Customers with | We see all their finances | We see only accounts with us |
|---|---|---|
| Any `open` task | 72.6% | 31.0% |
| An important one that isn't a deadline | 58.5% | 8.5% |
| One of those that we can see finished | 17.8% | 7.8% |

The last row assumes we can see customers join the plan, get the match, and raise their
savings. With only our own accounts, most of the drop is customers whose one `open` task is a
missing beneficiary, which is medium importance. At 7.8%, we would need about 320,000 to
760,000 customers in all to rule out a drop of half a point in S11.

**If the first falls short:** most customers will only get general messages. Look for the
one or two facts that would turn the most tasks from `unknown` to `open`. General
messages alone probably won't do much.

**If the second falls short:** look for facts that show more important tasks. **Don't rate a
task more important just to reach the number.** Importance is for advisors to decide.

### S2. Check the old engine's cards

**Question:** how many of the old engine's cards are for something already done, or not for
that customer?

This contacts no customers, and it could justify the task processor on its own.

**How:** take about 500 cards the old engine showed on one recent day, picked at random, with
the customer facts from that same day. We don't keep old facts, so choose a day we can still
get them for. Match each card to its task. Then run the task processor and count:

| Count | Why it matters |
|---|---|
| **Already done, or not for them** | The card was wasted |
| Says something specific that we can't back up (`unknown`) | It may be false |
| For a later step while an earlier one is `open` | It may be out of order. Report it, but **don't count it toward the target**, because our own rules would be the judge. The reviewers in S7 decide |

Check about 50 of the "already done" and "not for them" cards by hand, in case our facts are
the ones that are wrong. Also list the cards that match no task, and how often customers
finished them. Those are things the new engine would lose.

**Proposed target:** at least 5% are already done or not for them.

**If it falls short:** the old engine's cards are mostly fine, so the case rests on being
easier to manage.

**What this doesn't show:** that customers would do more. It only shows waste.

### S3. One-task test

**Question:** do cards get more customers to finish something than no card at all?

**We don't need this to choose between the engines.** Run it only if someone asks whether
cards are worth having at all, and the earlier test can't say. It can say if some customers
were picked at random to see no cards. It needs neither engine.

**Task:** set up emergency savings: open a goal, add income, and add accounts to the goal.
Customers have finished these steps before, saving for emergencies is high importance, and each
step gives us facts we're missing.

**Before it starts**

- [ ] Left out customers who already have a goal, using our own records
- [ ] Compliance approved the card and who gets it
- [ ] The card links straight to the first step
- [ ] Agreed on the smallest gain worth having, and the end date

**How:** as each customer first visits, put them into a group at random.

| Group | Sees |
|---|---|
| Card | "Set a goal for your emergency savings", then the next step as they finish each one |
| No card | The same page, with no next best action card. They still get deadline messages |

**Main measure:** the share who finish all three steps within 90 days. Count everyone in the
group, whether or not they noticed the card.

**Report separately**

- The share who finish each step, and where people stop.
- Emergency savings held with us after 90 days, for both groups. Finishing the setup isn't the
  same as saving more.

**Customers needed:** use the table for finding a gain in S11.

**If it falls short:** look at where people stopped.

- **Many started but few finished:** a form may be the problem. Fix it and run the test
  **once** more.
- **Anything else, or it falls short again:** customers would have done this without a card, so
  ask whether either engine is worth running.

**If it works:** don't take it as proof that ranking helps. When the test ends, show the card
to everyone who still needs it.

**A later test** could show whether being specific matters, using missing beneficiaries: "Your
IRA has no beneficiary" against "Do your accounts have a beneficiary?" That tells us how much
an `open` task is worth over an `unknown` one.

### S4. Accuracy check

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

### S5. Message coverage

**Question:** do we have an approved message for the tasks the engine ranks highest?

**How:** tag every message with its task, and whether it is specific (for `open`) or
general (for either). For each customer, find the highest-ranked task with a message
they are eligible for, and record its rank. The two questions, about income and accounts, need
a message too.

**Proposed target:** for at least 80% of customers, it is one of their top three
tasks.

**If it falls short:** write messages for the tasks skipped most often. If the
messaging engine usually ends up at the ninth task, our ranking isn't deciding much,
and S11 can't tell us whether it works.

### S6. Compare methods on paper

**Question:** how do the old and new engines differ, and what is the simplest method that
picks as well as the new one?

This contacts no customers. A live test can't answer it: if two methods differ for 25%
of customers, finding a half-point gap would take about 125,000 customers per group.

**How:** have an advisor put the first-phase tasks in one fixed order. Then pick each
customer's first message with each method below. Each one adds a single idea.

| Method | What it adds |
|---|---|
| 1. The old engine | What we do now |
| 2. Fixed checklist | Skips tasks that are done or not for them |
| 3. Known tasks first | Tasks we know are `open` come before ones we're unsure of |
| 4. Close deadlines first | Deadlines within 60 days go to the top |
| 5. The engine | Waits for earlier steps |

**Measure:** how often each method's first message differs from the new engine's. The script
compares tasks only, because the simpler methods don't ask questions. It covers the full list,
not the areas customers can pick.

The script from S1 covers methods 2 to 5. Run it twice: once with the advisor's order, and
once without. Without it, the checklist uses the same importance as the engine, so what
still differs comes from the engine's extra ideas, not from a different view of what matters.

The script can't run the old engine. Run it separately on the same customers and the same
day's facts, or use the cards from S2. Where the old and new engines pick something different,
count why:

| The old engine's card is | What it tells us |
|---|---|
| Already done, or not for them | The new engine is better here |
| About something the new engine doesn't cover | We may be missing a task |
| Also a good step, in a different order | Our own rules can't settle this. The reviewers in S7 do |

**How to use it:** of methods 2 to 5, take the simplest one that differs from the engine for
fewer than 10% of customers. Use it unless the reviewers in S7 clearly prefer the engine's messages.

**Trial run on 4,000 made-up customers.** Real customers will differ:

| Method | We see all their finances | We see only accounts with us |
|---|---|---|
| 2. Fixed checklist | 50% differ | 100% differ |
| 3. Known tasks first | 9% | 4% |
| 4. Close deadlines first | 5% | 3% |

Nearly all of that 5% is one rule: "join the plan" comes before "get the match". So
most of the value may be in the task processor. **Don't build more of the engine until
this has been run on real customers.**

### S7. Blind review

**Question:** is each message useful and appropriate for the customer who would get it,
and does it matter which method picked it?

**How:** pick five sets of customers, and report each one separately:

| Customers | How many | What they tell us |
|---|---|---|
| Picked at random | About 80 | How good the messages usually are |
| Hard cases, such as very low savings, heavy debt, or missed payments | About 20 | Whether a message could do harm |
| Ones where the method chosen in S6 and the new engine pick different first messages | About 60 | Which new method is better |
| Ones where the method chosen in S6 and the **old** engine pick different first messages | About 60 | Whether new is better than old |
| Ones who picked emergency savings or retirement | About 20 for each | Whether the steps we put first make sense for what they picked |

The sets where methods differ have to be picked on purpose. If the methods differ for 4% of
customers, a random 100 would include only about four of them, and the average would hide
them.

Show three reviewers, two advisors and someone from compliance, only the facts we have and
the message each method would show. **Don't say which method picked it.** Whoever wrote the
fixed order can't be a reviewer.

For each message, they answer:

- Is it good, acceptable, poor, or harmful?
- Is it what you would tell this customer to do next? If not, what would you say?
- Does it reveal something the customer wouldn't expect us to know?
- Where there are two messages, which one is better?

**Proposed target:** for the method we choose, no harmful messages in any set, and at least
80% good or acceptable in the random set.

**Is new better than old?** If most reviewers prefer the old engine's message for at least 39
of its 60 customers, don't run S11. Find out why first. Anything else is enough to go on,
because the new one only has to be as good.

**Which new method to use**

| Where the two differ | Use |
|---|---|
| Most reviewers prefer the engine's message for at least 39 of the 60 customers | The engine |
| Anything else | The simpler method |

If reviewers had no real preference, 39 or more would happen only about 1 time in 70. If S6
chose the engine itself, compare it with method 4. If we can't find 60 customers where they
differ, it is too rare to matter much, so use the simpler method.

**If it falls short:** fix the task, the rule, or the message, then review new
customers.

### S8. Variety

**Question:** do customers with few known facts all get the same message?

**How:** the same as experiment 3, on the message each customer would get. Count
customers with an `open` task separately from those with none.

**Proposed target:** no single task is first for more than 25% of customers in
either group.

**If it falls short:** rotate the general messages, or collect one more fact.

### S9. Stability

The same as experiment 6, on the top task at each page visit.

### S10. Wording test

**Question:** do customers read each message the way we meant it?

**How:** the same as experiment 9, with messages. For general messages, also ask:
"What does this say about you?" The right answer is "nothing". A customer who
answers "it says I don't have a retirement goal" has read a claim we didn't mean to make.

**Proposed target:** no message is misunderstood by more than one person.

### S11. Live test

**Question:** do customers finish about as much of what matters with the new method as with
the old engine?

**Before it starts**

- [ ] The three changes, S1, S4, S5, S7, and S10 met their targets
- [ ] Both engines can pick from the same cards, including adding income and accounts
- [ ] We chose one method in S6 and S7, and it won't change during the test
- [ ] Compliance approved the messages **and** how customers are chosen for them
- [ ] We listed which tasks we can see finished in our own data
- [ ] For both groups, the ranked list and the message shown are saved on every
      visit. `--history` doesn't cover this, so the messaging engine has to do it
- [ ] "Not interested" is kept in the messaging engine, not recorded as completed

**How:** put customers into two groups at random. Run the chosen method for everyone, so
both groups are measured the same way, but use it in only one.

| Group | Who picks the message |
|---|---|
| New | The method chosen in S6 and S7 |
| Old | The old engine |

- **Change only who picks.** Both groups use the same messages, page slots, and
  repeat limits. Otherwise we would be testing the messages, not the method. An old card
  with better wording could win for that reason alone.
- **Offer the same areas to pick in both groups**, or in neither.
- **Assign customers, not visits**, so nobody switches groups. Keep partners in the
  same group if we can link them.

**Main measure:** the share of customers who finish at least one **important** task within
90 days that was `open` on their first visit. Important means "top" or "high" in
`tasks.yaml`, as set by our advisors, never by what a task earns us. Only include tasks
we can see finished in our own data. Count everyone who had such a task on their first
visit, whether or not they noticed a message.

If too few customers have one, the test can't run yet. Don't fill the gap with easy
tasks, because a method that shows the easiest ones first would win.

**What we do with the result**

| Result | Decision |
|---|---|
| We can rule out a drop bigger than the one we agreed is fine | Use the new method |
| Anything else | Keep the old engine. If S2 met its target, use the task processor only to stop messages that are done or not for the customer |

"We saw no difference" isn't enough, because a small test can miss a real drop. The emergency
savings steps have to pass the same check, since customers finished those with the old engine.

**Report separately**

- The share who finish any task, including easy ones.
- The share who finish each emergency savings step: opening a goal, adding income, and adding
  accounts.
- How many important tasks each customer finishes in 90 days. This shows whether people
  keep going after the first step.
- Clicks on messages about tasks we can't see finished, such as a card
  paid off at another bank. A click is interest, not progress.

**Customers needed in each group, to rule out a drop** (80% chance of passing if the two are
really the same, 2.5% chance of passing if the drop is as big as the limit):

| Finished with the old engine | Biggest drop that would be fine | Customers per group |
|---|---|---|
| 2% | 0.5 points | about 12,300 |
| 5% | 0.5 points | about 29,800 |
| 5% | 1 point | about 7,500 |
| 10% | 1 point | about 14,100 |
| 10% | 2 points | about 3,500 |

Compare the drop with where we start. Losing one point out of 10% is 1 in 10 finished tasks, but
losing one point out of 2% is half of them.

**To find a gain instead** (80% chance of detecting a real change, 5% chance of a false alarm).
Only S3 needs this:

| Finished without | Finished with | Customers per group |
|---|---|---|
| 2% | 2.5% | about 13,800 |
| 2% | 3% | about 3,800 |
| 5% | 5.5% | about 31,200 |
| 5% | 6% | about 8,200 |
| 5% | 7% | about 2,200 |

These are customers with an important `open` task we can see finished, not all
customers. S1 shows how many there are. The total is twice the number shown. Get the old
engine's rate for important tasks from its records before choosing a row.

**If we don't have enough customers:** run the test for longer. If that still isn't enough, S7
and the three changes have to carry the decision. Then switch a small share of customers first,
keep the old engine ready, and watch the emergency savings steps, opt-outs, and complaints.
That could catch a big drop, but not a small one.

**Rules for this test**

- **Everyone gets deadline messages**, such as required withdrawals. Leave those
  tasks out of the main measure.
- **Decide the end date in advance**, and don't stop early because the results look
  good. Do stop if a message turns out to be false or harmful.

**Also watch:** opt-outs, complaints, "not interested" replies, and whether the
results hold across age and income groups.

## What won't prove it works

- **Past data alone.** Clients who finished tasks before may simply have been
  more motivated. That includes our earlier test, unless some customers saw no cards.
- **Clicks and time on the page.** They show interest, not progress.
- **Our own rules.** They can't show that our order is right. Advisors and reviewers have
  to judge that.
- **More 1s overall.** Some tasks finish on their own, which is why the live test
  needs a second group.

## Results

Add a row for each run, including the ones that didn't work out.

| Date | # | Task table version | What we found | What we decided |
|---|---|---|---|---|
| | | | | |
