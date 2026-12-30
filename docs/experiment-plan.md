# Experiment plan

**Status:** draft, December 30, 2026. Nothing has been run on real customers yet. The targets are
proposals, so agree on them before seeing results.

**Question:** can [the ladder](ladder.md) replace the old engine's knowledge graph and its ranking by clicks?

The main reason to switch is that the ladder is **easier to explain**. We don't expect customers to finish
more. Studies of similar messages found gains of about 1 point
([Estonia](https://www.netspar.nl/wp-content/uploads/Reinson-et-al-Encouraging-pension-savings-E-mail-reminder-megastudy-08-10-2025.pdf),
[US trials](https://www.nber.org/papers/w27594)), and we're only changing which message people get. We need to
show that the next steps are at least as good, and that customers don't finish fewer.

The marketing and compliance filter stays. The click model stays too, but only to pick the wording.

This plan is for self-directed customers. Advised clients need their own, once these results are in.

## The five steps

Steps 1 to 3 can run at the same time, and don't change what any customer sees.

| # | Step | Who | Go on if | If not |
|---|---|---|---|---|
| 1 | [Ask advisors](#1-ask-advisors) | Three advisors | One approves the ladder, and people can explain it | Change it, and ask again |
| 2 | [Check levels](#2-check-levels-on-real-customers) | Data team | At least half have a step we know they need, and levels are mostly right | Ask customers for the missing facts first |
| 3 | [Check the old engine](#3-check-the-old-engine) | Data team, one advisor | Either way | Fix what it finds in the old engine now |
| 4 | [Blind review](#4-blind-review) | Two advisors, one from compliance | No harmful cards, and the old engine's aren't clearly preferred | Find out why before any live test |
| 5 | [Live test](#5-live-test) | Customers | We can rule out a drop bigger than the one we agreed is fine | Keep the old engine |

## Fill these in first

Otherwise, any result will look like a success.

| | Our number |
|---|---|
| Biggest drop in finished tasks that would still be fine | |
| Share of customers who finish an important task with the old engine today | |
| Hours a year spent explaining cards, changing the graph, and retraining the click model | |
| Cost to feed cards from the ladder and switch off the graph | |
| In the earlier test, how many saw, started, and finished each emergency savings card | |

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

| We know | Have an important step we know they need | On the right level | Too high |
|---|---|---|---|
| Only what accounts with us show | 0 | 30 | 114 |
| That, plus three answers: are they still working, their debts, and any missed payments | 309 | 256 | 91 |
| Every fact | 338 | 369 | |

The rest are on no level, because we don't know of anything open. **So those three questions are the first to
ask,** and customers without an important known step can't be in the live test.

**Some doubt never goes away.** Even with every fact, the script says 171 of those 369 may be too high. For 98,
the lowest question is whether they've checked for benefits, which we can only learn by asking. The other 73 are
couples, because we only have one partner's spending and savings. So look at couples separately.

## 3. Check the old engine

This doesn't depend on the ladder, so it can start now. Pick about 1,000 customers and one visit each. Use the
saved lists from before and after the filter.

| Count | Target | If it's worse |
|---|---|---|
| Visits where missed payments, or a deadline within 60 days, was on the list but the click model put something else first | Under 1 in 10 | Put those tasks ahead of the model now |
| Missed payments and close deadlines that a marketing rule removed | None | Change the rule now |
| Cards for something already done, or not for that customer | Under 5% | Use the task processor to remove them, whether or not we switch |

The last one needs each customer's facts from the same day. Check about 50 of those cards by hand, in case our
facts are wrong.

If the old engine has no cards for missed payments or deadlines, the first two can't tell us anything.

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

With no real preference, 39 or more of 60 would happen about 1 time in 70.

## 5. Live test

**Before it starts**

- [ ] Steps 1, 2, and 4 met their targets
- [ ] 150 steps we call `open` were checked against our records, and none were wrong
- [ ] Every step customers would see first has an approved card, including a general one for when we're unsure
- [ ] Five to eight people read the cards and level names, and none were misunderstood or insulting
- [ ] Both engines can pick from the same cards, including adding income and accounts
- [ ] Compliance approved the cards, and how customers are chosen for them
- [ ] The messaging engine saves the level, the task list, and the card shown on every visit
- [ ] We know which tasks we can see finished in our own data

**How:** put customers into two groups at random. The ladder picks cards for one, and the old engine for the
other. Change nothing else, and don't show the level's name. Everyone still gets deadline reminders.

**Main measure:** the share who finish at least one important task within 90 days that was `open` on their first
visit. Important means "top" or "high" in `tasks.yaml`. Leave out deadlines and tasks we can't see finished.
Report small steps, such as setting a monthly amount, on their own, because they're quick.

**Customers needed in each group,** counting only those with a task like that (80% chance of passing if the two
engines are really the same, and 2.5% if the drop is as big as the limit):

| Finish one with the old engine | Biggest drop that would be fine | Customers per group |
|---|---|---|
| 2% | 0.5 points | about 12,300 |
| 5% | 0.5 points | about 29,800 |
| 5% | 1 point | about 7,500 |
| 10% | 1 point | about 14,100 |
| 10% | 2 points | about 3,500 |

- **"We saw no difference" isn't enough.** A small test can miss a real drop.
- **Don't decide on clicks.** The old engine is built to win them.
- **Set the end date first.** Stop early only if a card turns out to be false or harmful.
- **Check the emergency savings steps too,** because customers finish those with the old engine today.
- **If there aren't enough customers,** run it for longer. If that isn't enough, switch a small share first and
  watch for complaints.

**Afterward,** ask people who finished a task if it was the right thing to work on. At least 80% should say yes.
Keep a small group on the old engine for 12 months, to see if customers are at least as well off.

## Ground rules

- **Real customer data stays in our own systems.** Reports show totals only.
- **Don't change the rules in the middle of a step.** Write down the version of `tasks.yaml` with every result.

## Results

| Date | Step | Version | What we found | What we decided |
|---|---|---|---|---|
| | | | | |
