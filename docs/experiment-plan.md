# Experiment plan

**Status:** draft, December 30, 2026. Nothing has been run on real customers yet. The targets are
proposals, so agree on them before seeing results.

## Summary

### What we're testing

Each customer sees a card with their next best financial step. Today's engine (the "old engine" in this plan) picks it
in two parts:

1. **A knowledge graph holds the order of financial planning steps.** A search goes through every subneed, such as
   saving for retirement or living in retirement, and finds the first open step in each.
2. **A recommendation engine ranks the steps the search found,** by how likely the customer is to click each one. This
   is the "click model". The top one becomes the card.

**We want to know if [the ladder](ladder.md) should pick the card instead.** The ladder is one list: 20 levels of
financial priorities, in the same order for everyone. It picks the first thing a customer still has open, and close
deadlines jump ahead. For example, getting the full employer match comes before paying off a credit card, and both
come before investing.

**So both follow an order. The difference is what chooses between subneeds:** clicks in the old engine, and the order
itself in the ladder.

There are three questions:

1. **Does it add value?** Do more customers improve their finances when they see a next step than when they see none?
2. **Can it replace the old engine?** Is the ladder about as good at getting important tasks finished?
3. **Does the journey help?** Do small steps, one after another, get more people to the finish than one card?

The marketing and compliance filter stays. The click model stays too, but only to pick the wording.

### Why

- **We don't know if cards make the difference.** Customers have finished steps after seeing a card, but some of them
  would have done it anyway.
- **The step people click most may not be the one that matters most.** The graph keeps the order within a
  subneed, but clicks choose between subneeds. So someone behind on payments could see something else first.
- **The ladder should be easier to explain.** The reason for a card is "this is the first thing you still have open",
  not a path through a graph and a score from a model. That's the main reason to switch.

### How

| | What happens | Steps |
|---|---|---|
| **1. Check the advice** | Advisors review the ladder, and we try it on real data. Then reviewers compare cards from both engines, without knowing which is which. No customer sees the ladder's cards yet | 1 to 4 |
| **2. Test it with customers** | We split customers at random into three groups: the ladder's card, the old engine's card, or no card. After 90 days, we compare how many started getting their full match or saving more of their pay, and how many finished an important task | 5 |
| **3. Decide** | We use rules agreed on before the test: switch to the ladder, keep the old engine, stop, or say we can't tell yet | 5 |
| **Later: test the small steps** | On hold until we know if enough customers choose emergency savings | 6 |

**Only the live tests can show value.** The first four steps make sure the advice makes sense and is safe to test.

**The biggest risk is not having enough customers.** Similar messages gained about 1 point. Going by our made-up data,
it could take about 92,000 customers to see that. So the first things to do are run the data script on real customers,
and [fill in our numbers](#fill-these-in-first).

## How this shows value

Some customers fix things on their own, so we can't credit the system with everyone who does. We split similar
customers at random, show a card to some and no card to others, and compare. **The difference is the value.**

For example, with customers who aren't getting their full employer match (made-up numbers):

| | Customers | Started getting their full match within 90 days |
|---|---|---|
| No card | 10,000 | 500 |
| Ladder's card | 10,000 | 600 |
| **Because of the card** | | **100** |

If both were 500, the system added nothing, however sensible its advice looked.

**What it's worth.** Work out each line on its own, because they don't compare the same things:

| Value | Compared with | How to work it out | In the example |
|---|---|---|---|
| To customers | No card | Extra people who start getting their full match × the average yearly match they were missing | 100 × $2,000 = **$200,000 a year** |
| To the business | No card | Extra money coming into accounts × what we earn on it, minus the cost to run the ladder | $400,000 × 0.5% = **$2,000 in the first year,** before costs |
| Of switching | The old engine | Staff hours saved × cost per hour, minus the cost to switch | Needs our numbers |

The $400,000 is $2,000 from each of the 100 people, and $2,000 from their employers. It would earn more each year
they keep going. People who only save more of their own pay count as new money for the business, but not as match.

**The match is good for customers, but may earn the business little at first.** If the business case matters most,
it may have to rest on staff hours, or on customers staying longer, which this plan doesn't measure.

**Before the test, agree how much value would make this worth keeping,** and write it in the
[table below](#fill-these-in-first).

**Don't expect a big gain.** Studies of similar messages found about 1 point
([Estonia](https://www.netspar.nl/wp-content/uploads/Reinson-et-al-Encouraging-pension-savings-E-mail-reminder-megastudy-08-10-2025.pdf),
[US trials](https://www.nber.org/papers/w27594)).

## What this can and can't prove

**If step 5 passes, we can say:**

- The ladder's cards get more people saving through work than no card does.
- The ladder isn't meaningfully worse than the old engine, on the important tasks we can see finished.

**Even then, we can't say:**

- **The 20-level order is right.** Advisors judge that in steps 1 and 4. No test shows that the order leads to better
  results.
- **Cards help with anything else,** such as debt, insurance, or income in retirement. The no-card comparison covers
  three tasks: joining the plan at work, getting the full match, and raising retirement savings.
- **Small steps help.** Only step 6 tests that, and it's on hold.
- **It works for advised clients.** This plan is for self-directed customers. Advised clients need their own, once
  these results are in.

## The six steps

Steps 1 to 3 can run at the same time, and don't change what any customer sees.

| # | Step | Who | Go on if | If not |
|---|---|---|---|---|
| 1 | [Ask advisors](#1-ask-advisors) | Three advisors | One approves the ladder, and people can explain it | Change it, and ask again |
| 2 | [Check levels](#2-check-levels-on-real-customers) | Data team | At least half have a step we know they need, and levels are mostly right | Ask customers for the missing facts first |
| 3 | [Check the old engine](#3-check-the-old-engine) | Data team, one advisor | Either way | Fix what it finds in the old engine now |
| 4 | [Blind review](#4-blind-review) | Two advisors, one from compliance | No harmful cards, and the old engine's aren't clearly preferred | Find out why before any live test |
| 5 | [Live test](#5-live-test) | Customers | The ladder beats no card by enough to be worth it, and isn't worse than the old engine | **Stop** only if we can rule out a gain worth having. Otherwise, we can't tell yet |
| 6 | [Journey test](#6-journey-test) (**on hold**) | Customers who choose emergency savings | Small steps beat one card by enough to be worth it | Show one card instead of small steps |

## Fill these in first

Otherwise, any result will look like a success.

| | Our number |
|---|---|
| **What makes this worth keeping:** value to customers, and to the business, each year | |
| Average yearly match missed by customers who aren't getting all of it | |
| What we earn a year on each new dollar in an account | |
| Yearly cost to run the ladder | |
| Cost to switch: feed cards from the ladder, and turn off the graph | |
| Staff hours a year spent explaining cards, changing the graph, and retraining the click model, and the cost per hour | |
| Smallest gain over no card that would be worth having. It should follow from the lines above | |
| If we can't tell whether the cards help: run a bigger test, or stop? | |
| Biggest drop from the old engine that would still be fine | |
| For the journey test: how much new money someone has to add in 12 months to count, such as $500. Keep it below the goals most people set | |
| For the journey test: smallest gain over one card that would justify small steps | |
| Customers who choose emergency savings in a year | |
| Share of customers who finish an important task with the old engine today | |
| Have today's cards ever been compared with a group, picked at random, who saw no card? If so, how many finished each step with a card, and without | |

## 1. Ask advisors

Send [the ladder](ladder.md) to three advisors separately, and ask what they would change. Its list of what
to check has the open questions.

**It passes when** every change is made or answered, nothing is left that could leave someone worse off, and
one advisor approves. Put their name and the date in `tasks.yaml` (`owner` and `approved_on`). **No customer
sees the ladder before that.**

**Then check that it's easy to explain.** Show 20 made-up customers and their first steps to three people who
explain cards today. Most should get the reason right for at least 18. This sheet isn't made yet.

## 2. Check levels on real customers

The ladder skips what it doesn't know, so **missing facts can place someone too high.** For example, if we can't
see debts, we may tell someone with an expensive credit card to name a beneficiary.

Run this on your own systems. It prints totals only, and the [README](../README.md#testing-on-real-data) has the
options:

```sh
uv run python scripts/check_customer_data.py FOLDER --today 2026-12-30
```

It counts customers with a step we know they need, how many may be too high, and what we'd have to ask.

**Then pick 100 customers who may be too high, and ask them what we couldn't answer.** At least 80 should turn
out to be on the right level. If fewer are, don't show anyone a level until we've asked.

**Trial run on 400 made-up customers.** Real ones will differ, and we guessed which facts our accounts show.
"Right" means the same level as with every fact:

| We know | Have an important step that counts in the live test | On the right level | Too high |
|---|---|---|---|
| Only what accounts with us show | 0 | 30 | 114 |
| That, plus three answers: are they still working, their debts, and any missed payments | 265 | 256 | 91 |
| Every fact | 304 | 369 | |

The rest are on no level, because we don't know of anything open. **So those three questions are the first to
ask.** Deadlines and missed payments don't count in the live test, because everyone is reminded of those.

**Some doubt never goes away.** Even with every fact, the script says 171 of those 369 may be too high. For 98,
the lowest question is whether they've checked for benefits, which we can only learn by asking. The other 73 are
couples, because we only have one partner's spending and savings. So look at couples separately.

## 3. Check the old engine

This doesn't depend on the ladder, so it can start now. Pick about 1,000 customers and one visit each. Use the
saved lists from before and after the filter.

| Count | Target | If it's worse |
|---|---|---|
| Customers with missed payments, or a deadline within 60 days, where it never made the list because an earlier step was still open | Under 1 in 10 | Let those tasks skip the order now |
| Visits where missed payments, or a deadline within 60 days, was on the list but the click model put something else first | Under 1 in 10 | Put those tasks ahead of the model now |
| Missed payments and close deadlines that a marketing rule removed | None | Change the rule now |
| Cards for something already done, or not for that customer | Under 5% | Use the task processor to remove them, whether or not we switch |

**The first one isn't a bug.** The old engine stops at the first open step in each subneed by design, and that makes
sense for most steps. But a deadline doesn't wait for the step before it. This counts how often that matters.

The first and last need each customer's facts from the same day. Check about 50 of each by hand, or all of them if
there are fewer, in case our facts are wrong.

If the old engine has no cards for missed payments or deadlines, the first three can't tell us anything.

## 4. Blind review

Show two advisors and someone from compliance the facts we have, and the card each engine would show. **Don't say
which engine picked it.** Nobody from step 1 can take part. They rate each card good, acceptable, poor, or
harmful, and say which is better.

| Customers | How many | Target |
|---|---|---|
| Picked at random | 80 | At least 80% good or acceptable |
| Hard cases, such as missed payments or heavy debt | 20 | None harmful, here or in the other groups |
| Ones where the two engines pick different cards | 60 | Most reviewers prefer the old engine's card for fewer than 39 |

In the last group, make half of them customers whose first step on the ladder is one we're unsure of. That's
where keeping the order could cost the most.

With no real preference, 39 or more of 60 would happen about 1 time in 70. If reviewers see no difference, don't count
that customer for either engine.

## 5. Live test

**Before it starts**

- [ ] Steps 1, 2, and 4 met their targets
- [ ] 150 steps we call `open` were checked against our records. No more than 2 were wrong, and none could do harm. If
      it's more, fix the cause and check 150 others
- [ ] Every step customers would see first has an approved card, including a general one for when we're unsure
- [ ] Five to eight people read the cards and level names, and none were misunderstood or insulting
- [ ] Both engines can pick from the same cards, including adding income and accounts
- [ ] The old engine's click model has had time to learn any new cards. If it hasn't, it may handle them badly, and the
      ladder would look better than it is. Ask the team that runs it how long that takes
- [ ] Compliance approved the cards, how customers are chosen for them, and leaving one group without any
- [ ] The messaging engine saves the level, the task list, and the card shown on every visit
- [ ] We know which tasks we can see finished in our own data

**How:** put customers into three groups at random, and keep partners in the same one.

| Group | Sees |
|---|---|
| Ladder | The card the ladder picks |
| Old engine | The card the old engine picks |
| No card | The same page without a next-step card |

**Everyone still gets deadline and missed-payment messages.** Leave those tasks out of the results. Change nothing
else, and don't show the level's name.

**What we count after 90 days**

| | Does it add value? | Is it as good as the old engine? |
|---|---|---|
| **Compare** | Ladder and no card | Ladder and old engine |
| **Count** | Customers who start getting their full match, or put a bigger share of their pay into the plan at work or an IRA with us | Customers who finish at least one important task ("top" or "high" in `tasks.yaml`) |
| **Out of** | Everyone the ladder would tell to join the plan, get the match, or raise retirement savings | Everyone with an important `open` task that we can see finished |
| **Passes if** | The ladder is clearly higher, and the gain we measure is at least the smallest one worth having | We can rule out a drop bigger than the one we agreed is fine |

The first one counts a result, not a task. Someone can open a savings goal and never save a dollar.

Decide who counts from each customer's first visit, the same way in all three groups. Count them whether or not
they noticed a card.

**How to read the gain over no card.** The result is a range, not one number. For example, if the smallest gain worth
having is 0.5 points:

| We measure | The real gain is probably between | So |
|---|---|---|
| 1 point | 0.3 and 1.7 | **Passes.** It's clearly above zero, and we measured at least 0.5 |
| 0.4 points | -0.3 and 1.1 | **Can't tell yet.** It could be nothing, or worth having |
| -0.4 points | -1.1 and 0.3 | **Ruled out.** Even the top of the range is below 0.5 |

Use the same rule for the old engine and no card.

**What we decide**

| Result | Decision |
|---|---|
| The ladder passes, and isn't worse than the old engine | Switch to the ladder |
| The ladder passes, but might be worse than the old engine | Keep the old engine |
| Only the old engine passes | Keep the old engine |
| **A gain worth having is ruled out for both** | **Stop.** Ask whether next-step cards are worth having at all |
| **Anything else** | **We can't tell yet.** Change nothing. Run a bigger test with new customers, or stop because the answer isn't worth the cost |

**"Can't tell yet" isn't a pass or a fail.** Agree before the test which of those two we'd do. Don't keep the first
test running until it passes, because that makes a false alarm more likely.

**Stopping could be the right call.** A [US study](https://clear.dol.gov/study/100-bills-sidewalk-suboptimal-investment-401k-plans-choi-et-al-2011)
found that telling workers about the match they were missing had no clear effect.

**How many customers it takes** is in [the last section](#customers-needed-for-the-live-tests).

- **"We saw no difference" isn't enough** to call the ladder as good as the old engine. A small test can miss a
  real drop.
- **Don't decide on clicks, or on "I've done this" taps.** The old engine is built to win clicks, and a tap is only
  what someone told us.
- **Set the end date first.** Stop early only if a card turns out to be false or harmful.
- **Check the emergency savings steps too,** because customers finish those with the old engine today.

**After 12 months,** keep a small no-card group and check three things. Decide how many before the test starts.

- **Are the extra people still getting their match?** Use this number for the final value, because people can stop.
- **Did customers who saw cards add more money to their accounts with us, after withdrawals?** This is a check, not a
  pass mark, because balances vary a lot. Limit very large deposits when you average.
- **Was it the right thing to work on?** Ask people who finished a task. At least 80% should say yes.

## 6. Journey test

**On hold.** At the gains we should expect, it may need more people than we have. First, get two numbers: how
many customers choose emergency savings in a year, and how many of them could be in the test. The script from step 2
counts the second one. Then compare them with [the table at the end](#customers-needed-for-the-live-tests).

Step 5 shows if one card leads to one result. This one shows if **a series of small steps** works better than a
single card.

**Keep the two tests apart.** Before either starts, split customers at random between them, and never move anyone
across. If this one comes off hold later, wait until step 5 ends. Keep partners in the same group here too.

**Why emergency savings:** only levels 6 and 7 are split into small steps. Level 6 is card debt, and we can't see
payments made at other banks. We'd use this result for both levels, but that's a guess: moving money into savings is
easier than getting a lower rate.

**Who is in it:** customers who choose emergency savings, and whose first card is about that. Many will see
something else first, such as joining the plan at work, because the ladder puts it earlier. Leave them out, along
with anyone we know already has a month of essentials saved.

If they have under $500, both card groups see "Save a small cushion" first, because that's level 3. Look at them
separately, since they start with the same card.

| Group | Sees |
|---|---|
| Small steps | Set a goal, pick an account, make saving automatic, save one month, reach the goal. The next card shows as each one is done |
| One card | "Build your emergency savings", every time |
| No card | The same page without a next-step card |

**What we count after 12 months:** the share who added new money in at least 6 of the 12 months, and at least the
amount we agreed in all. New money is what came into their cash and savings accounts from outside, minus what went
out. Leave out retirement accounts, or regular 401(k) contributions would count as emergency savings.

- **Moving money between their own accounts with us doesn't count.** One small step is to pick a separate account, so
  counting transfers would make the small steps look better than they are.
- **One big deposit isn't enough,** because it could be savings moved from another bank.
- **We can't use "has a month of essentials saved".** We'd only know that for people who answered our questions, and
  the no-card group is never asked.

| Result, with made-up numbers | No card | One card | Small steps | Decision |
|---|---|---|---|---|
| The journey works | 20% | 25% | 30% | Keep the small steps, and split more levels |
| Cards help, but the steps add less than we agreed | 20% | 25% | 25% | Use one card, which is simpler |
| The steps get in the way | 20% | 25% | 20% | Use one card |
| Nothing helps | 20% | 20% | 20% | Stop showing cards for this level |

Read these results as ranges too. Stop showing cards only if a gain worth having is ruled out.

**What we look at after 90 days:** where people in the small steps group stop. If many set a goal but few pick an
account, fix that step for the next test. **This isn't a pass mark.** People can finish every small step and save
no more than anyone else.

**Before it starts,** everything on the step 5 list, plus:

- [ ] We can tell when each small step is done. If we can't, the ladder keeps showing it, even after the money is
      saved. Customers enter the goal amount. For the account and automatic saving, the ladder accepts an "I've
      done this" tap, but the messaging engine still has to show the button and save the taps
- [ ] The messaging engine asks the ladder for one card (`--one-card`) for that group, on every visit
- [ ] "Build your emergency savings" has an approved card
- [ ] Enough customers choose emergency savings

**This only covers steps inside one level.** Climbing from level to level could take years. Watch it, but don't wait
for it.

## Ground rules

- **Real customer data stays in our own systems.** Reports show totals only.
- **Don't change the rules in the middle of a step.** Write down the version of `tasks.yaml` with every result.

## Results

| Date | Step | Version | What we found | What we decided |
|---|---|---|---|---|
| | | | | |

## Customers needed for the live tests

These are for each group, counting only the customers who count. The two tables count different people, so **turn
each number into total customers before you compare them:**

> customers per group × number of groups ÷ share of your customers who count

Step 5 needs the larger total. Step 6 only uses the first table.

To see a gain (80% chance of seeing a real one, 5% chance of a false alarm):

| Without it | With it | Customers per group |
|---|---|---|
| 2% | 3% | about 3,800 |
| 5% | 5.5% | about 31,200 |
| 5% | 6% | about 8,200 |
| 5% | 7% | about 2,200 |
| 10% | 11% | about 14,700 |
| 20% | 21% | about 25,600 |
| 20% | 22% | about 6,500 |
| 20% | 23% | about 2,900 |
| 20% | 25% | about 1,100 |
| 20% | 30% | about 300 |

**Plan for a gain above the smallest one worth having.** The 80% only holds if the smallest gain is no more than about
two-thirds of the real one. If the two are the same, the ladder passes half the time, however many customers there
are.

To rule out a drop from the old engine (80% chance of passing if the two are really the same, 2.5% if the drop is
as big as the limit):

| Finish a task with the old engine | Biggest drop that would be fine | Customers per group |
|---|---|---|
| 2% | 0.5 points | about 12,300 |
| 5% | 0.5 points | about 29,800 |
| 5% | 1 point | about 7,500 |
| 10% | 1 point | about 14,100 |
| 10% | 2 points | about 3,500 |

**Ruling out a gain takes about the same numbers.** Say 5% start getting their match without a card, and the cards
really add nothing. With 8,200 customers per group:

| Smallest gain worth having | We can rule it out | Customers per group for an 80% chance |
|---|---|---|
| 1 point | About 84% of the time | about 7,500 |
| 0.5 points | About 31% of the time | about 29,800 |

So with a small target, a system that does nothing would usually end in "can't tell yet".

**For step 5,** the script from step 2 gives both shares:

- **Does it add value?** Use `--can-see-finished join_workplace_plan maximize_employer_match raise_retirement_savings`.
  It was 107 of the 400 made-up customers, so three groups of 8,200 would take about 92,000 customers.
- **Is it as good as the old engine?** Use `--can-see-finished` with every task you can see finished.

**For step 6,** 37 of the 400 made-up customers could be in the test if they all chose emergency savings. At that
rate, this many customers would have to choose it:

| Real gain from small steps | Three groups | Small steps and one card only |
|---|---|---|
| 20% to 25% | about 35,000 | about 24,000 |
| 20% to 23% | about 95,000 | about 64,000 |
| 20% to 22% | about 211,000 | about 141,000 |
| 20% to 21% | about 830,000 | about 553,000 |

**Plan for a small gain.** Similar messages gained about 1 point over no message, and small steps only have to add to
what one card does. Also, 18 of those 37 start with the small cushion in both card groups, which makes a difference
harder to see.

**If there aren't enough for step 5,** drop the old engine group first, and let the blind review compare the
two engines. The no-card group has to stay.

**If there aren't enough for step 6,** drop the no-card group, and compare small steps with one card. That still tests
the journey, but not if either one beats doing nothing.
