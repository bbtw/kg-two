# Experiment plan

> **Written before the ladder.** On December 30, 2026, [the ladder](ladder.md) replaced the six
> journeys this plan was written to test.
>
> - **Still useful:** the checks on the old engine (S2), and what we know from outside studies. In S2, read
>   "journey" as "level". Its targets don't depend on either one.
> - **Needs updating first:** J1 and J2, which test the journeys themselves, and the parts of the
>   comparisons and live tests that use them. The script for S1 and S6 already
>   measures the ladder.
> - **No longer here:** the journeys draft, the review and explaining sheets, the three changes test,
>   and `check_journeys.py`. They are in git, in commit `fa8a91c`.

## Start here

We want to replace the old engine's knowledge graph with six journeys, because
the graph has too many paths to explain, and most of them don't matter. Three steps come first, and
they can run at the same time. None of them contacts a customer. **Everything else in this plan can
wait for the results.**

| | 1. Place real customers | 2. Ask advisors | 3. Check the old engine's logs |
|---|---|---|---|
| **Question** | Do we know enough to tell which journey each customer is on? | What would advisors change about the journeys? | Are customers missing urgent tasks today? |
| **Who** | The data team | Three advisors who didn't work on the journeys | The data team runs it. An advisor checks which task each card is for |
| **What they need** | Customer facts from the financial profile and our accounts | The review sheet. It's drafted | The saved lists from before and after the marketing and compliance filter, and the names of all the cards |
| **Steps** | [J1](#j1-can-we-place-real-customers) | [J2](#j2-do-advisors-agree-with-the-journeys) | [Checks 2 and 3 in S2](#s2-check-the-old-engines-cards) |

**What we decide**

| If we find | Then |
|---|---|
| At least half of customers are placed from facts, and advisors agree with the journeys | Build the second stage, and go on to [S1](#s1-missing-facts) |
| Fewer than half are placed from facts | Collect the one fact that would place the most, and count again. Don't show journeys that are mostly guesses |
| Advisors agree with each other, but not with a journey | Change the journey, and ask again |
| The click model passes over missed payments or close deadlines at least 1 time in 10 | Put those tasks ahead of the model in the old engine now, whether or not we switch |
| Marketing rules remove any of them | Change those rules now, whether or not we switch |

**One thing to find out first:** does the financial profile say whether someone is behind on
payments? If it doesn't, almost nobody can be placed from facts, and J1 fails for that reason alone.

## About this plan

**What the system is for:** to give a customer the next steps an advisor would recommend for their
situation. It looks at their data, finds the journey that fits, and returns every step left, in order.
Turning steps into cards happens afterward.

**Goal:** find out whether the journeys can replace the old engine's graph and its ranking by clicks.
The main reason to replace them is that journeys are **easier to explain**. We don't expect customers
to finish more. We need to show that the next steps are at least as good, and that customers don't
finish fewer.

**The three ways to order tasks**

| | How it works | Who has seen it |
|---|---|---|
| **The old engine** | A knowledge graph finds the tasks a customer is ready for, a filter applies marketing and compliance rules, and a model (XGBoost) ranks what's left by how likely a click is | Self-directed customers, who have finished steps on its cards |
| **The links** | Our first replacement. Tasks wait for each other through links, and importance ranks the rest. It has been removed from the code | Nobody |
| **The journeys** | Six straight lines of steps, chosen by situation. The filter stays, and the click model only picks the wording | Nobody |

No advisor has seen steps from any of them.

**"Top three"** in this plan means the first three things a customer would see: close deadlines, then
the steps left in their journey, then single cards.

**Status:** planned, nothing run on real data yet. The journeys are built, but only run when asked
for. Written 2026-12-27, updated 2026-12-29.

Both groups get the same journeys. J1 and J2 cover both. After that there are two tracks:
experiments 0 to 10 are for **advised clients**, and S1 to S11 are for
[self-directed customers](#self-directed-track), who see cards instead of a list. **The
self-directed track comes first.**

The targets below are proposals. Agree on them **before** seeing results, so the
results can't shape the targets.

| # | Experiment | Stage | Owner | Status |
|---|---|---|---|---|
| J1 | Can we place real customers? | First, for both groups | | Script ready. Not run on real data |
| J2 | Do advisors agree with the journeys? | First, for both groups | | Review sheet drafted. Not sent |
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

Run J1 and J2 first. Then, for advised clients, run 0. It's quick, and there's no point in the rest
if advisors wouldn't use the steps. Then run 1 and 2, because missing or wrong facts would make every
other result misleading. After that, run 7 and 8, the best tests of whether the advice is any good
and whether we need the journeys to give it. The others can fit around them.

## Ground rules

- **No client sees their own result before stage 3.** The wording test uses
  made-up clients.
- **Real client data stays in our own systems.** Reports show totals only, and
  leave out any group small enough to identify someone.
- **Don't change the rules in the middle of an experiment.** Record the version
  of `tasks.yaml` and any changes to `rules.py` with every result.
- **Look at couples separately.** Their household tasks go to an advisor, so
  their results will differ from single clients'. Their journey is often a guess too, until an
  advisor confirms their spending and savings.

## First: the journeys

### J1. Can we place real customers?

**Question:** for how many customers do we know enough to tell which journey they're on?

**How:** run this on our own systems, once for self-directed customers and once for advised clients
(add `--advised`). It prints totals only:

```sh
uv run python scripts/check_journeys.py FOLDER --today 2026-11-15
```

It counts customers placed from facts and placed by a guess. It also shows how many are on
each journey, how many answers are over a year old, and which missing facts would make us sure.
Single customers and couples are shown apart.

**Proposed target:** at least half are placed from facts. Set it for each group separately, and set a
lower one for couples. If one partner is overspending or short on savings, the couple stays a guess even
when we have every fact, because the other partner could make up the difference. No fact we can collect
from one partner fixes that.

**If it falls short:** collect the one fact that would place the most people, then count again. If
it's `behind_on_payments`, decide whether to ask customers, or to stop letting it cast doubt.

**What this doesn't show:** that the facts are true (experiments 2 and S4), or that the journeys are
right (J2).

### J2. Do advisors agree with the journeys?

**Question:** what would advisors change about the journeys, their order, and our limits?

**How:** ask three advisors who didn't work on the journeys to review them directly. There are only six,
with a few steps each, so they can read all of it. Send each of them
the review sheet, separately. It asks what they'd change about:

1. **Which journey comes first** when someone fits two, and whether a situation is missing.
2. **The steps in each journey,** and whether any of it could leave someone worse off.
3. **Where to draw the line.** These are the open questions for
   advisors, such as what interest rate makes a debt expensive. Five made-up customers show what our
   answers do today. One retires in two years, has a 24% credit card, and sees nothing about retirement
   until it's paid.

The code always follows the journeys, and tests cover that, so advisors don't need to check it customer
by customer. How to run it has the steps and a table for the results.

**It passes when**

1. All three have reviewed the order, all six journeys, and every question.
2. Every change they asked for is made, or we wrote down why not.
3. Nothing is left that an advisor said could leave someone worse off.
4. One of them approves the final version.

**If they ask for changes:** where at least two ask for the same one, make it. Where they disagree, there
may be no single right order. Have one advisor decide, and write down why.

**When it passes,** put the advisor's name and the date in `tasks.yaml` (`owner` and `approved_on`).
**No customer sees a journey before that.**

**Then check that people can explain it.** Being easier to explain is the main reason to switch. Give three
people who explain cards today the explaining sheet. It has 20 made-up
customers, each with their first step and the journey's reason. Can they say in one sentence why the
customer got it? Wait for the advisor's approval first, because changes to the journeys change this sheet.

**Proposed target:** most of them get the reason right for at least 18 of the 20.

**If it falls short:** reword the journey's reason, or simplify the journey, and try it on different people.
A new order needs an advisor's approval again.

**What this doesn't show:**

- What advisors would have said without seeing ours first. People tend to agree with a finished list, so
  the sheet asks what they'd change, not whether it's right. S7 is the blind test.
- Anything about real customers' data.

## Before the rest

### 0. First look with advisors

**Question:** would advisors use a list of the top three actions for each client they manage? J2 asks
whether the steps are right. This asks whether anyone would use them.

Don't build a screen for this. Paper or a simple table is enough.

**How:** ask three to five advisors to each pick five of their own clients. Then:

1. They write down the top three actions for each client, **before** seeing ours.
2. Show them ours, with the client's journey and its reason. For each action, ask: Would you act on
   it? Did you already know? What's missing? Is this the journey you'd put them on?
3. Show all five clients in one list, with each one's top action and why it matters now. Ask
   which client they would call first, and why.

| Client | Top action | Why now |
|---|---|---|
| Client A | Take this year's required withdrawal | Due December 31 |
| Client B | Get the full employer match | Missing out on match money |
| Client C | Set a retirement goal | No deadline |

Journeys put one client's actions in order, not clients against each other, so put the five in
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

**Question:** can our customer data support specific steps? J1 shows if we can pick the journey. This
looks at the steps themselves.

**How:** match our fields to `facts.py`, then run the task processor on every
client. Count how often each fact is missing or out of date, and how many tasks
each missing fact leaves `unknown`.

**Proposed target:** for at least 80% of clients, one or more of the top three
is `open`, so we can be specific instead of saying "check whether".

**If it falls short:** collect the facts that leave the most steps `unknown` first. If a
fact can't be collected, rethink the tasks that need it.

### 2. Accuracy check

**Question:** are the 0s and 1s true, and is the client on the right journey?

**How:** pick about 50 clients at random. For each, compare every 0 and 1, and their journey, with
what their advisor knows, or ask the client. Trace each mistake back to its
cause: a wrong fact, an old fact, or a wrong "done when" rule.

**Measure:** the share that are right, with wrong 1s and wrong 0s counted
separately. A wrong 1 is worse, because it hides a task the client still needs. A
wrong 0 only asks for something they've already done. Count wrong journeys on their own, and
separately for guesses. One wrong fact about debt or savings changes every step they see.

**Proposed target:** at least 95% are right, with no wrong 1s on tasks that have
a deadline. For clients placed from facts, at least 95% are on the right journey.

**If it falls short:** fix the cause and check a new group of clients before
going on. Otherwise, we can't tell whether a disagreement in experiment 7 comes
from bad data or a bad journey.

### 3. Variety

**Question:** is the advice personal, or does everyone get the same thing?

**How:** count clients on each journey, how often each task is the top step, and how often it is in the
top three. Repeat by age group, income group, and single or couple. Split top steps into `open` and
`unknown`.

People in the same situation get the same steps on purpose, so a common first step isn't a problem if we
know they need it. It's a problem when we don't know, because then it's only a general message.

**Proposed target:** no single `unknown` step is first for more than 25% of clients.

**If it falls short:** collect the fact behind that step. For single cards, check for ties too. 35 of
the 66 tasks have "high" importance, and ties go to whichever comes first in the table. Estate tasks
are likely to show this, since a will, a power of attorney, and health care wishes are for everyone.

### 4. Advisor load

**Question:** can advisors keep up with the tasks sent to them?

**How:** count advisor tasks per client, for couples and single clients. Multiply
by the time one review takes. The example couple in this repo creates eight with the journeys, against
nine with the links.

**Proposed target:** set by the advisor team, in hours per week.

**If it falls short:** send advisors only the top few per couple, or put
household data ahead of the other work.

### 5. Changing the rules

**Question:** which of our numbers really matter?

**How:** change one at a time, and count how many clients get a different journey, a different top
step, or a different top three.

| Rule | Now | Also try |
|---|---|---|
| High-interest debt | 10% | 8%, 12% |
| Full emergency savings | 3 months | 6 months |
| Growth after inflation | 4% | 3%, 5% |
| Savings spent in first year of retirement | 4% | 3.5%, 4.5% |
| Life insurance need | 10 years of income | 7, 12 |
| Close deadline | 60 days | 30, 90 |
| Employer match or high-interest debt first | Match | Debt |
| "Retiring soon" | Within 5 years | 2, 10 |
| Guess that they've retired, if we don't know | 65 | 62, 67 |
| Guess that they're retiring soon, if we don't know | 60 | 55, 62 |
| Which situation wins, for someone retiring soon with expensive debt | Debt | Retiring soon |

**How to use it:** a number that changes the journey or the top three for more than 5% of
clients needs a careful advisor decision. The rest can be settled quickly.

### 6. Stability

**Question:** does the advice jump around when nothing important changed?

**How:** if we have dated history, run several months of it day by day. Count
changes in the journey and in the top step, and split them into those with a clear cause (a task
completed, a new fact, a deadline) and those without.

**Proposed target:** at least 95% of changes have a clear cause.

**If it falls short:** look first at balances that move slightly above and below
a limit, such as emergency savings. This matters more with journeys, because crossing the limit
changes the whole list, not one task. If it happens often, only move someone back when they fall well
short, such as 10% below their goal.

## Stage 2: People, but not live

### 7. Agreement with advisors

**Question:** would our advisors give the same advice?

**How:**

1. Pick about 80 clients that cover ages, incomes, single clients, and couples.
   Add about 20 hard cases on purpose: a recent divorce, a job loss, a death in
   the family, or missed payments. Report these separately, since they aren't
   typical, but bad advice does the most harm here.
2. Two or three advisors each choose the top three steps for every client, from
   the same facts and the same 66 tasks. They don't see our answer or
   each other's. They also note anything important that isn't in the 66.
3. Then show each advisor three sets of steps for each client: the journeys', the simple
   method's from experiment 8, and another advisor's. **Don't say which is which.** They
   rate each set good, acceptable, poor, or harmful, and put the three in order, best first.

**Measure:** how often each set is rated poor or harmful. Also report how many of the
three steps match, but don't rely on it. 35 of the 66 tasks have "high" importance, so
two good advisors can pick different steps.

**Proposed target:** the journeys' steps are rated poor or harmful no more often than
another advisor's.

**If it falls short:** go through the differences one by one. Each is a wrong
fact, a wrong rule, a missing task, or a real difference of opinion. If advisors
disagree with each other a lot, settle that before changing the journeys.

**Any step rated harmful** has to be understood before stage 3.

### 8. Simple list comparison

**Question:** what is the simplest method that does as well as the journeys?

**How:** before experiment 7 starts, have an advisor put the 66 tasks in one fixed order
for everyone. That advisor can't take part in experiment 7. Then pick each client's
first three steps five ways:

| Method | What it adds |
|---|---|
| 1. Fixed order | Skips tasks that are done or not for them |
| 2. Close deadlines first | Deadlines within 60 days go to the top |
| 3. Confirm again first | So do tasks a family change put in doubt |
| 4. The links | Waits for earlier steps, and moves up what a deadline is waiting for |
| 5. The journeys | Starts from the client's situation, not from the list of tasks |

In the blind rating, use method 3 as the simple method, since it has the most rules without links or
journeys. Then look **only at the clients where method 3 and the journeys give different steps**.
Including the rest would hide the difference, because both get the same rating there.

**Proposed target:** for those clients, the journeys' steps are rated poor or harmful less
often than method 3's, and most advisors put the journeys' ahead of method 3's for at least
65% of them. This needs about 60 such clients. How often each method matches the advisors'
own steps is worth reporting, but it isn't a target, for the reason in experiment 7.

**If it falls short:** use the simplest method that does as well. One fixed order is even easier to
explain than six journeys. We would still need the task processor for the 0s and 1s.

**Before we remove the links,** list the clients where methods 4 and 5 start with a different step, and
have an advisor look at about 30 of them. It shows whether a link was doing something the journeys miss.

### 9. Wording test

**Question:** do clients understand the steps?

**How:** show 5 to 8 clients the journey and the top three steps for a made-up client like them,
with the reasons. Ask them to say in their own words what they would do next,
and why. Don't explain or help. Cover the steps that came up most in
experiment 3.

Ask about the journey's name too. "Get back on track" and "Pay off expensive debt" could sound like a
judgment. How do they feel about seeing it?

**Proposed target:** no step or journey name is misunderstood or found insulting by more than one
person.

**If it falls short:** rewrite the step in `tasks.yaml`, get the new wording
approved, and test it with different people.

## Stage 3: Live test

### Before it starts

- [ ] J1, J2, and experiments 1, 2, 7, 8, and 9 met their targets
- [ ] Advisors approved the journeys, tasks, wording, and rules
- [ ] The second stage of the journeys is built
- [ ] Compliance approved the test
- [ ] The journey, task list, and steps shown are being saved for every client. `--history` doesn't
      save journeys yet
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
questions, because answering is much easier. Report the small version of a long step, such as
setting a monthly payoff amount, on its own. It's quick, so counting it here would make the new
method look better than it is.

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

| Completed today | With the journeys | Advisors per group, 50 clients each | Clients per group, if assigned one at a time |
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
steps. Don't move advisors over in waves instead. Everyone would end up with the journeys, so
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

**Goal:** find out whether the journeys pick what an advisor would, and lose nothing the old engine does
well.

The system returns every step left in the customer's journey, in order, then single cards. Each one is
mapped to a card, the filter removes any the customer can't see, and the first one left is shown. A
task is `open` when we know the customer needs it, and `unknown` when we can't be sure. An `unknown`
step keeps its place, and its card says "check" instead. "Message" and "card" mean the same thing here.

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

**The journeys can't suggest all three yet.** "Save for emergencies" is a step, but adding income and
adding accounts are questions, and journeys don't ask questions until the second stage is built. The
old engine does ask them, so **build this before S11**, or customers would lose steps they finish today.

### What we already know from outside

I found no study that tests our main claim: that choosing the right *next task* gets
people to finish more. Studies of similar messages suggest **small gains**:

| Study | Result |
|---|---|
| [Estonia, 128,000 people](https://www.netspar.nl/wp-content/uploads/Reinson-et-al-Encouraging-pension-savings-E-mail-reminder-megastudy-08-10-2025.pdf) | One reminder before a tax deadline raised contributors from 8.96% to 9.90%. Different wordings did about equally well |
| [Paraguay, 4,028 people](https://economia.uc.cl/wp-content/uploads/2026/08/1-s2.0-S0167268124001409-main.pdf) | Texts with a personal savings goal raised saving, and general texts did little. The gain faded once the texts stopped |
| [US employer match](https://clear.dol.gov/study/100-bills-sidewalk-suboptimal-investment-401k-plans-choi-et-al-2011) | Telling workers about the match they were missing had no significant effect |
| [126 US government trials](https://www.nber.org/papers/w27594) | Average gain of 1.4 points, against 8.7 in published studies |

The first two compare a message with *no* message. We would compare the journeys' choice
with the old one's, so expect little or no gain. The last two were read only in summary.

### What is it worth?

**The main reason to switch is that the journeys are easier to explain** (decided December 29, 2026).
The graph has too many paths, and explaining them takes up people's time and attention. Fewer wasted
cards would be a bonus, and so would fewer urgent tasks passed over (both in S2). We have to show three
things:

| What we need to show | Where we find out | Pass mark |
|---|---|---|
| It's easier to explain | J2, once an advisor approves the journeys | People who explain cards today get the reason right from one sentence |
| It picks what an advisor would, at least as well as the old engine | J2 and S7 | Advisors approve the journeys, and reviewers don't prefer the old engine's cards |
| Customers don't finish fewer tasks | S11 | We can rule out a drop bigger than the one we agree is fine |

**The three changes test no longer decides this.** It times edits to each
engine, and the problem is explaining, not editing. Run it only if someone also needs to know how much
editing time the switch would save.

This can't be a reason to choose the journeys over one fixed checklist, which is even easier to explain.
S6 and S7 settle that.

Fill these in **before S1**. Otherwise, something will always look like a success.

| | Our number |
|---|---|
| Biggest drop in finished tasks that would still be fine (pass mark for S11) | |
| Hours a year spent explaining cards and paths in the old engine | |
| Hours a year spent changing the graph | |
| Hours a year spent retraining and checking the click model that would go away. It still picks wording, so not all of them | |
| Cost to feed the cards from the journeys, run it each year, and switch off the graph | |

> Yearly saving = the hours in the middle three rows that would go away

These numbers decide whether we switch. They must never decide which task a customer sees.

### When to stop

The costly steps come last, so stop as soon as one says to.

| Step | Go on if | If not |
|---|---|---|
| J1. Place real customers | At least half are placed from facts | Collect the fact that would place the most and count again. **Stop** if nothing we can collect would get us there |
| J2. Ask advisors | Their changes are settled, nothing is left that could leave someone worse off, and one of them approves. Then people can explain at least 18 of 20 first steps | Keep changing the journeys, or the reasons, until both are true |
| S1. Any `open` task | At least half of customers have one | Collect the one or two facts that would help most and count again, or stop |
| S1. Enough for S11 | Enough customers have an important one we can see finished | Collect facts that show more important tasks. If that isn't enough, see "If we don't have enough customers" in S11 |
| S2. Wasted cards | Go on either way | At 5% or more, the task processor is worth having as a filter, whatever happens later |
| S2. Urgent tasks passed over | Go on either way | At 1 in 10 or more, we have a second reason to switch. Fix the old engine now either way |
| S2. Urgent tasks the filter removes | Go on either way | Change the marketing rule now. The filter stays with the journeys too |
| S4, S5, S7, and S10 | Each meets its target | Fix it and check again |
| S6. Compare methods | Always go on, with the simplest method that does as well | |
| S7. Old against new | Reviewers don't clearly prefer the old engine's cards | Find out why before any live test |
| S11. Live test | We can rule out a drop bigger than the one we agreed is fine | Keep the old engine |

### The experiments

| # | Experiment | Based on | Status |
|---|---|---|---|
| J1 | [Place real customers](#j1-can-we-place-real-customers) | New | Script ready. Not run on real data |
| J2 | [Ask advisors](#j2-do-advisors-agree-with-the-journeys) | New | Review sheet drafted. Not sent |
| S1 | Missing facts | 1 | Trial run on made-up customers |
| S2 | Check the old engine's cards | New | Not started |
| S3 | One-task test | New | Not needed to switch |
| S4 | Accuracy check | 2 | Not started |
| S5 | Message coverage | New | Not started |
| S6 | Compare methods on paper | 5 and 8 | Trial run on made-up customers, before the journeys |
| S7 | Blind review | 7 | Not started |
| S8 | Variety | 3 | Not started |
| S9 | Stability | 6 | Not started |
| S10 | Wording test | 9 | Not started |
| S11 | Live test | 10 | Not started |

The first phase covers 31 tasks: saving, retirement, and beneficiaries on accounts held with us. The
journeys add one more, health coverage before Medicare, because retiring before 65 depends on it. Life
events, the rest of health care, insurance, taxes, education, and the rest of estate planning come later,
with advisors. **So the journeys don't cover everything an advisor would raise,** such as life insurance
for a parent. What these six leave out has the list.

Run J1, J2, and checks 2 and 3 of S2 first. If J1 and J2 pass, build the second stage, then run S1, the
rest of S2, and S4 to S7 in that order. S8 to S10 can fit around S4 to S7, but S10 has to
finish before S11. There is no advisor load to measure. The ground rules above apply here too,
with two exceptions: the one about couples' advisor tasks, and S3 if we run it, where customers
see one approved message before the live test.

### S1. Missing facts

**Question:** for how many customers do we know enough to be specific? J1 shows if we can pick the
journey. This shows if we can say something definite once they're on it.

**How:** run both apps in self-directed mode on every customer. Leave out any fact
we only partly know, such as cash when they may bank elsewhere. Count the customers
with at least one `open` task, and which missing facts cause the most `unknown`s.

`scripts/check_customer_data.py` does this and S6 together, and prints totals only. The
[README](../README.md#testing-on-real-data) shows how to run it. Tell it which tasks we can
see finished (`--can-see-finished`), or it can't check the second target.

**It counts what a customer would see on the ladder,** not every `open` task: close deadlines, the steps
on their own level, and one from each other level that doesn't have to wait.

**Proposed targets**

1. At least half of customers have one or more `open` tasks.
2. Enough customers can be in the live test: about 25,000 to 60,000 in total to rule out a
   drop of half a point, or fewer if a bigger drop would be fine (see S11). They need an
   `open` task that is important ("top" or "high"), isn't a deadline, and that we can see
   finished.

The first can pass while the second fails. This is what the script found for 4,000 made-up
customers, before the journeys. Real customers will differ:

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

**Questions:** how many of the old engine's cards are for something already done, or not for
that customer? Does ranking by clicks pass over something urgent? And does the filter remove it?

This contacts no customers. There are three checks.

#### Check 1: wasted cards

This one could justify the task processor on its own.

**How:** take about 500 cards the old engine showed on one recent day, picked at random, with
the customer facts from that same day. We don't keep old facts, so choose a day we can still
get them for. Match each card to its task. Then run the task processor and count:

| Count | Why it matters |
|---|---|
| **Already done, or not for them** | The card was wasted |
| Says something specific that we can't back up (`unknown`) | It may be false |
| For a step outside their journey, or ahead of an earlier `open` step | It may be out of order. Report it, but **don't count it toward the target**, because our own rules would be the judge. The reviewers in S7 decide |

Check about 50 of the "already done" and "not for them" cards by hand, in case our facts are
the ones that are wrong. Also list the cards that match no task, and how often customers
finished them. Those are things the journeys would lose.

**Proposed target:** at least 5% are already done or not for them.

**If it falls short:** few cards are wasted, so the case rests on check 2 and on being easier
to explain.

**What this doesn't show:** that customers would do more. It only shows waste.

#### Check 2: urgent tasks passed over

This needs only the old engine's logs and a list of which task each card is for.

**How:** pick about 1,000 customers at random, and one visit for each, so frequent visitors
don't count more. For each visit, get the list that went into the click model, after the
marketing and compliance filter, and the card the model put first. Then count:

| On the list, but not first | How to treat it |
|---|---|
| **Missed payments, or a deadline within 60 days,** when the first card was neither | Counts toward the target. Few advisors would disagree |
| The next step in their journey, when the first card was something else | Report it, but **don't count it**, because our own draft journeys would be the judge. The reviewers in S7 decide |

The old engine saves these lists, so there's nothing new to collect.

**Proposed target:** of the visits with something urgent on the list, it was passed over in at
least 1 in 10. If fewer than 100 visits had something urgent, look at more customers.

**If it meets the target:** that's a second reason to switch. It could also be fixed in the old
engine today, by putting these tasks ahead of the click model. Do that either way, because
customers are missing them now.

**If it falls short:** ranking by clicks does little harm here, so this gives us no extra reason
to switch.

**If nothing urgent ever shows up,** check whether the old engine has cards for missed payments
and deadlines at all. If it doesn't, this check can't tell us anything.

#### Check 3: urgent tasks the filter removes

Check 2 starts after the marketing and compliance filter, so it can't see what the filter took
out. If a marketing rule removes "catch up on missed payments", the customer never sees it,
however well we rank it.

**How:** use the same visits as check 2, but the list from **before** the filter. If that list
isn't saved, start saving it now. For each urgent task that was removed (missed payments, or a
deadline within 60 days), write down the rule that removed it:

| Removed by | How to treat it |
|---|---|
| A marketing rule | Counts toward the target |
| A compliance rule | Report it. Ask compliance for wording they would approve, or another way to tell the customer |
| A repeat limit, because they've seen it enough | Report it |

Also report every journey step that marketing rules remove. When a step is removed, the customer sees
the one after it instead. So a rule that removes "pay off high-interest debt" would quietly take the
main step out of that journey.

**Proposed target:** marketing rules remove no urgent tasks.

**If it falls short:** change the rule now. **This isn't a reason to switch or not,** because the filter
stays either way.

### S3. One-task test

**Question:** do cards get more customers to finish something than no card at all?

**We don't need this to decide whether to switch.** Run it only if someone asks whether
cards are worth having at all, and the earlier test can't say. It can say if some customers
were picked at random to see no cards. It needs neither the old engine nor the journeys.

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
  ask whether choosing the next step is worth doing at all.

**If it works:** don't take it as proof that ranking helps. When the test ends, show the card
to everyone who still needs it.

**A later test** could show whether being specific matters, using missing beneficiaries: "Your
IRA has no beneficiary" against "Do your accounts have a beneficiary?" That tells us how much
an `open` task is worth over an `unknown` one.

### S4. Accuracy check

**Question:** when we say a task is `open`, are we right? And is the customer on the right journey?

**How:** pick about 150 `open` tasks at random, across many customers and task
types. Check each against our own records, or ask the customer. Also check a smaller
group of tasks marked completed.

**Measure:** the share of `open` tasks that are wrong. For advised clients, a wrong 1
is the worst mistake. Here it is a wrong `open`, because we would tell a customer
something false about their own money.

**Check the journeys the same way:** about 100 customers placed from facts, and 100 placed by a guess.
Ask them whether the situation we picked is theirs. A journey's name is a claim too: "Pay off expensive
debt" says they have some.

**Proposed targets:** no `open` task is wrong out of 150, which means the true rate is probably below
2%. No more than 2 of the 100 placed from facts are on the wrong journey. For guesses, at least 80 of
the 100 are right.

**If it falls short:** find the cause. If it is a fact we only partly know, stop
sending that fact, so the task becomes `unknown`. If the guesses fall short, don't show the journey's
name to customers we guessed about, and change the ages we guess from.

**After launch:** the "I've already done this" button (see S11) keeps checking this for us. Look
into any task where it's used often.

### S5. Message coverage

**Question:** do we have an approved message for the steps customers would see first?

**How:** tag every message with its task, and whether it is specific (for `open`) or general (for
either). The six journeys have 20 different steps, and each needs both kinds. For each customer, find
the first task in their list with a message they are eligible for, and record its place. The two
questions, about income and accounts, need a message too.

**Proposed targets**

1. For at least 80% of customers, it is one of their top three tasks.
2. Every journey step has at least one approved general message.

The second matters because a step without a message is skipped. The customer then sees step 2 first, and
the order no longer matches what an advisor would say.

**If it falls short:** write messages for the steps skipped most often. If customers usually end up at
the ninth task, the journeys aren't deciding much, and S11 can't tell us whether they work.

### S6. Compare methods on paper

**Question:** how do the old engine and the journeys differ, and what is the simplest method that
picks as well as the journeys?

This contacts no customers. A live test can't answer it: if two methods differ for 25%
of customers, finding a half-point gap would take about 125,000 customers per group.

**How:** have an advisor put the first-phase tasks in one fixed order. Then pick each
customer's first message with each method below.

| Method | What it adds |
|---|---|
| 1. The old engine | What we do now: ranks by how likely a click is |
| 2. Fixed checklist | Skips tasks that are done or not for them |
| 3. Known tasks first | Tasks we know are `open` come before ones we're unsure of |
| 4. Close deadlines first | Deadlines within 60 days go to the top |
| 5. The links | Waits for earlier steps |
| 6. The journeys | Starts from the customer's situation, and keeps steps in order even when we're unsure |

**Measure:** how often each method's first message differs from the journeys'. The script
compares tasks only, because the simpler methods don't ask questions.

**The script compares methods 2 to 4 with the ladder,** which replaced method 6. Run it twice: once with
the advisor's order, and once without. Without it, the checklist uses the ladder's order.

The script can't run the old engine. Run it separately on the same customers and the same
day's facts, or use the cards from S2. Where the old engine and the journeys pick something different,
count why:

| The old engine's card is | What it tells us |
|---|---|
| Already done, or not for them | The journeys are better here |
| About something the journeys don't cover | We may be missing a task |
| Also a good step, in a different order | Our own rules can't settle this. The reviewers in S7 do |

**How to use it:** of methods 2 to 4, take the simplest one that differs from the journeys for
fewer than 10% of customers. Use it unless the reviewers in S7 clearly prefer the journeys' messages. If
none comes that close, use the journeys. The links aren't a choice, because they are what's hard to
explain.

**Two trial runs on made-up customers.** Real customers will differ, and the two runs used different
made-up customers, so don't compare them. Both came before version 0.18 of `tasks.yaml`, which changed
the journey for couples who are short on savings.

How often each simpler method differed from **the links** (4,000 customers, before the journeys):

| Method | We see all their finances | We see only accounts with us |
|---|---|---|
| 2. Fixed checklist | 50% differ | 100% differ |
| 3. Known tasks first | 9% | 4% |
| 4. Close deadlines first | 5% | 3% |

How often **the journeys** started with a different task from the links (1,000 customers):

| We know | First task differs | Links start with one we know they need, journeys with one we're unsure of | Both are unsure, but pick different ones | Other |
|---|---|---|---|---|
| Every fact | 30% | 11% | 10% | 9% |
| About 85% of facts | 46% | 21% | 20% | 5% |
| About half | 79% | 25% | 53% | 1% |

**The third column matters most.** The links put known tasks first, while the journeys keep every step in
its place, even one we're unsure of. So for these customers, we'd say "check whether" about one thing while
knowing they need another. That's the price of an order that's easy to explain, and S7 has to show it's
worth paying.

### S7. Blind review

**Question:** is each message useful and appropriate for the customer who would get it,
and does it matter which method picked it?

**How:** pick five sets of customers, and report each one separately:

| Customers | How many | What they tell us |
|---|---|---|
| Picked at random | About 80 | How good the messages usually are |
| Hard cases, such as very low savings, heavy debt, or missed payments | About 20 | Whether a message could do harm |
| Ones where the journeys and the simplest close method from S6 pick different first messages | About 60 | Which new method is better |
| Ones where the method chosen in S6 and the **old** engine pick different first messages | About 60 | Whether new is better than old |
| Ones on each journey, half of them guesses | About 10 for each | Whether it's the right journey for them |

The sets where methods differ have to be picked on purpose. If the methods differ for only a few
customers, a random 100 would hardly include them, and the average would hide them.

In the sets that compare two methods, make about half of them customers where the journeys start with an
`unknown` step while the other method starts with an `open` one. Report those separately, because that's
where keeping the order could cost the most.

Show three reviewers, two advisors and someone from compliance, only the facts we have and
the message each method would show. **Don't say which method picked it,** and leave out the journey's
name, which would give it away. Show the name only for the last set. Whoever wrote the fixed order, or
took part in J2, can't be a reviewer.

For each message, they answer:

- Is it good, acceptable, poor, or harmful?
- Is it what you would tell this customer to do next? If not, what would you say?
- Does it reveal something the customer wouldn't expect us to know?
- Where there are two messages, which one is better?
- For the last set, is this the journey you would put them on?

**Proposed target:** for the method we choose, no harmful messages in any set, and at least
80% good or acceptable in the random set.

**Is new better than old?** If most reviewers prefer the old engine's message for at least 39
of its 60 customers, don't run S11. Find out why first. Anything else is enough to go on,
because the new one only has to be as good.

**Which new method to use**

| Where the two differ | Use |
|---|---|
| Most reviewers prefer the journeys' message for at least 39 of the 60 customers | The journeys |
| Anything else | The simpler method |

If reviewers had no real preference, 39 or more would happen only about 1 time in 70. If no simpler method
came within 10% in S6, compare the journeys with method 4 anyway. If we can't find 60 customers where they
differ, it is too rare to matter much, so use the simpler method.

**If it falls short:** fix the task, the rule, or the message, then review new
customers.

### S8. Variety

**Question:** do customers with few known facts all get the same message?

**How:** the same as experiment 3, on the message each customer would get. Count customers on each
journey, and split first messages into `open` and `unknown`.

**Proposed target:** no single `unknown` task is first for more than 25% of customers.

**If it falls short:** collect the fact behind that step, or use more than one general message for it.
**Don't rotate the steps,** because the order is the point.

### S9. Stability

The same as experiment 6, on the journey and the top task at each page visit.

### S10. Wording test

**Question:** do customers read each message the way we meant it?

**How:** the same as experiment 9, with messages. For general messages, also ask:
"What does this say about you?" The right answer is "nothing". A customer who
answers "it says I don't have a retirement goal" has read a claim we didn't mean to make.

If customers will see the journey's name, test all six. "Get back on track" tells someone they're off
track, so ask how it feels to read it.

**Proposed target:** no message or journey name is misunderstood or found insulting by more than one
person.

### S11. Live test

**Question:** do customers finish about as much of what matters with the new method as with
the old engine?

**Before it starts**

- [ ] J1, J2, S1, S4, S5, S7, and S10 met their targets
- [ ] The second stage of the journeys is built, including the questions
- [ ] Both methods can pick from the same cards, including adding income and accounts
- [ ] We chose one method in S6 and S7, and it won't change during the test
- [ ] Compliance approved the messages **and** how customers are chosen for them
- [ ] We listed which tasks we can see finished in our own data
- [ ] For both groups, the journey, the list of tasks, and the message shown are saved on every
      visit. `--history` doesn't cover this, so the messaging engine has to do it
- [ ] Every card has the two feedback buttons below, in both groups
- [ ] Compliance approved the question we ask afterward, and we chose how many customers stay in
      their group for 12 months

**How:** put customers into two groups at random. Run the chosen method for everyone, so
both groups are measured the same way, but use it in only one.

| Group | Who picks the message |
|---|---|
| New | The method chosen in S6 and S7 |
| Old | The old engine |

- **Change only who picks the task.** Both groups use the same messages, page slots, and
  repeat limits. Otherwise we would be testing the messages, not the method. An old card
  with better wording could win for that reason alone.
- **Choose the wording the same way in both groups.** With the journeys, the click model picks only
  between approved messages for the same step. Once the old engine has picked a task, let it do the
  same there.
- **Don't show the journey's name in this test,** or we couldn't tell whether the name or the step made
  the difference.
- **Assign customers, not visits**, so nobody switches groups. Keep partners in the
  same group if we can link them.

**Two feedback buttons on every card.** The messaging engine keeps the answers and hides the card.
Neither one marks a task as completed or counts as a finish.

| Button | What it tells us |
|---|---|
| I've already done this | Our facts may be wrong or out of date. Check them |
| Not for me | The card was a poor choice for them, or they don't want it. A click followed by this isn't interest |

**Main measure:** the share of customers who finish at least one **important** task within
90 days that was `open` on their first visit. Important means "top" or "high" in
`tasks.yaml`, as set by our advisors, never by what a task earns us. Only include tasks
we can see finished in our own data. Count everyone who had such a task on their first
visit, whether or not they noticed a message.

If too few customers have one, the test can't run yet. Don't fill the gap with easy
tasks, because a method that shows the easiest ones first would win. For the same reason, report the
small version of a long step, such as setting a monthly payoff amount, on its own.

**What we do with the result**

| Result | Decision |
|---|---|
| We can rule out a drop bigger than the one we agreed is fine | Use the new method |
| Anything else | Keep the old engine. If check 1 in S2 met its target, use the task processor only to stop messages that are done or not for the customer |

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
- How often each feedback button is used, by task.
- Results for each journey, and for customers placed from facts and by a guess. If guesses do worse, only
  show journeys to customers we can place.
- Clicks overall. The old engine is built to win clicks, so it probably will. **Don't choose
  between them on clicks.**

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

**If we don't have enough customers:** run the test for longer. If that still isn't enough, J2
and S7 have to carry the decision. Then switch a small share of customers first,
keep the old engine ready, and watch the emergency savings steps, opt-outs, and complaints.
That could catch a big drop, but not a small one.

**Rules for this test**

- **Everyone gets deadline messages**, such as required withdrawals. Leave those
  tasks out of the main measure.
- **Decide the end date in advance**, and don't stop early because the results look
  good. Do stop if a message turns out to be false or harmful.

**Also watch:** opt-outs, complaints, "not for me" replies, and whether the
results hold across age and income groups.

#### Afterward: was it worth it?

A finished task isn't always a better-off customer. Someone can open a savings goal and never
save a dollar. Check two ways, for both groups.

**1. Ask them.** About 90 days after a customer finishes a task, ask one question: "Looking back,
was this the right thing to work on?" (yes, no, not sure). If they say no, ask what would have
been better.

- Also ask some customers who saw a card and didn't finish: "Was this worth suggesting to you?"
  People who finish are more likely to be happy with it.
- Get at least 100 answers in each group, and report how many people didn't answer.

**Proposed target:** at least 80% of those who finished say yes, and the new group isn't clearly
lower than the old one.

**2. Check after 12 months.** Are customers at least as well off as those with the old engine? Use
only what we can see:

- Emergency savings held with us, for everyone in the group, and then for those who opened a goal
- The share of pay going into the plan at work
- Whether required withdrawals were taken on time

If S11 passes, switch everyone except a small group who stay on the old engine for the full 12
months. Decide how many before the test starts, and add the cost of keeping it running to
"What is it worth?". If that costs too much, skip the comparison. We could still see whether
customers saved more, but not whether the journeys are the reason.

**If either falls short:** find the tasks behind it, and change what counts as done, or where the step
comes in its journey.

## What won't prove it works

- **Past data alone.** Clients who finished tasks before may simply have been
  more motivated. That includes our earlier test, unless some customers saw no cards.
- **Clicks and time on the page.** They show interest, not progress.
- **A clear explanation.** Journeys are easy to explain, but an easy reason can still come with the wrong
  step.
- **Our own rules.** They can't show that our order is right. Advisors and reviewers have
  to judge that.
- **More 1s overall.** Some tasks finish on their own, which is why the live test
  needs a second group.

## Results

Add a row for each run, including the ones that didn't work out.

| Date | # | Task table version | What we found | What we decided |
|---|---|---|---|---|
| | | | | |
