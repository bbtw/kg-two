# The ladder

**Status:** draft, December 29, 2026. No advisor has approved it, and no customer sees it.

Everyone climbs the same 20 levels. **You're on the lowest level you haven't finished,** and that
level's tasks are your next steps. Levels that aren't for you are skipped. For example, a retiree has no
employer match to get. For someone still working without a match, joining the plan at work moves to level 12.

The [README](../README.md) says how to run it.

| # | Level | Why it comes here |
|---|---|---|
| 1 | Know where you stand | Every other level depends on these answers |
| 2 | Keep up with bills | Missed payments cost more every month, and nothing else works until there is money left over |
| 3 | Save a small cushion | It keeps a surprise bill off a credit card |
| 4 | Insure health, home, and car | One illness or accident could undo everything after this |
| 5 | Get the full employer match | It is money you would otherwise lose |
| 6 | Pay off high-interest debt | It costs more than savings are likely to earn |
| 7 | Build full emergency savings | It covers you if you lose your income |
| 8 | Protect your income and family | The rest of the plan depends on your pay |
| 9 | Put your wishes in writing | Otherwise state law and old forms decide for you |
| 10 | Pay the right tax on time | It avoids a surprise bill or a penalty |
| 11 | Set a retirement goal | You need a goal to know how much is enough |
| 12 | Save enough to reach it | Saving enough each year keeps the goal on track |
| 13 | Invest it well | The mix should fit your goal and how long you have |
| 14 | Handle lower-interest debt | It costs less than expensive debt, so it can wait until saving is on track |
| 15 | Save for other goals | You can borrow for school, but not for retirement |
| 16 | Get ready to retire | Some of these choices can't be changed later |
| 17 | Plan health care in retirement | Signing up late can leave a gap and raise your costs for life |
| 18 | Turn savings into income | How much you take out decides how long it lasts |
| 19 | Lower lifetime taxes | It helps most once income and withdrawals are settled |
| 20 | Protect and pass on what you have | It keeps what you built, and gets it to the right people |

`tasks.yaml` has the tasks on each level. The two that take longest are split into small steps:

- **Level 6:** look for a lower rate, set a monthly amount, make it automatic, pay it off.
- **Level 7:** set a goal, pick an account, make it automatic, save one month, reach the goal.

## Three rules

1. **Dates jump the line.** A deadline within 60 days comes first, such as a required withdrawal. So do
   retirement choices, once we know someone is close enough to need them.
2. **Only steps that need money wait.** Paying off debt can take two years, but naming a beneficiary is
   free, so it can be done in the meantime.
3. **Missing facts hold nobody back.** If we don't know something, we say "see if", and move on.

**Picking an area:** a self-directed customer can choose emergency savings or retirement. Their level
stays the same, but they only see that area, close deadlines, and open steps that should come first.

## Where the example customers are

| Customer | Level | First step |
|---|---|---|
| 32, with a credit card balance | 5 | Get the full match |
| 41, recently divorced | 8 | Make an overdue tax payment, then add life insurance |
| 45, saving | 5 | Get the full match |
| 63, retiring next year | 16 | Decide when to claim Social Security |
| 74, retired | 18 | Take the required withdrawal |

**Couples:** we only have one partner's facts, so shared steps go to their advisor and don't hold them
back.

## What advisors should check

- **The order.** Most published lists agree on roughly levels 1 to 7. The rest is our judgment.
- **The match before debt.** Ramsey says to pause even the match until debts are paid.
- **How big is the small cushion?** We use $500. Others say $1,000, or a month of essentials.
- **What rate makes a debt expensive?** We use 10%. Published cutoffs run from 5% to 10%.
- **Can we say "compare cheaper loans"?** Compliance should check if it counts as recommending a product.
- **Should a small step come first when we're unsure of it?** "Look for a lower rate" shows before "pay off the
  debt", even when we know about the debt and not whether they've looked.
- **How much puts someone on a level?** Today, $20 left on a card or $1 of overspending is enough.
- **Retiring soon, with card debt:** they see retirement choices first, then the debt.

## Not built yet

- Paying down lower-interest loans. Level 14 only has student loan plans today.

## Check these in today's live engine, whatever happens here

- **Does the click model pass over missed payments or close deadlines?** If so, put them ahead of the model.
- **Do marketing rules remove them?** If so, change those rules.
