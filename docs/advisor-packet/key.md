# How to run the advisor review and the explaining test

> **Don't send this page to anyone taking part.** It has the answers for the second part.

This is step J2 in the [experiment plan](../experiment-plan.md#j2-do-advisors-agree-with-the-journeys).
Built from version 0.19-draft of `tasks.yaml` by `scripts/build_advisor_packet.py`, so don't edit
this page or the two sheets by hand. The customers are in [customers.yaml](customers.yaml).

## First: advisors review the journeys

1. Pick **three advisors who didn't work on the journeys**. They can't be reviewers in S7 later.
2. Send each of them [the review sheet](3-journeys.html), separately. It needs nothing else.
3. Wait until all three are back. Until then, don't change `tasks.yaml` or either `rules.py`.
4. Copy this page somewhere else, and fill in the table below. Rebuilding would erase your notes here.
5. Start with anything they said could leave someone worse off. Then settle the rest: where at least two
   ask for the same change, make it. Where they disagree, have one advisor decide, and write down why.
6. Rebuild the sheet with the changes, and have one of the advisors approve that version.

**It passes when**

- All three reviewed the order, all six journeys, and every question.
- Every change they asked for is made, or we wrote down why not.
- Nothing is left that an advisor said could leave someone worse off.
- One advisor approved the final version, with their name and the date in `tasks.yaml`.

### Results

| What they reviewed | Advisor 1 | Advisor 2 | Advisor 3 | What we decided, and why |
|---|---|---|---|---|
| The order of the six situations | | | | |
| Steps: Get back on track | | | | |
| Steps: Pay off expensive debt | | | | |
| Steps: Make the money last | | | | |
| Steps: Get ready to retire | | | | |
| Steps: Build a safety net | | | | |
| Steps: Save enough for retirement | | | | |
| How big should the small cushion be, before the match and the debt? | | | | |
| What interest rate makes a debt expensive? | | | | |
| How much card balance should put someone on the debt journey? | | | | |
| How far over their take-home pay should someone be before spending comes first? | | | | |
| Should someone who is overspending still be told about a match they're missing? | | | | |
| Someone retires within 5 years and has a 24% card. Which comes first? | | | | |
| Someone retires within 5 years and has little emergency savings. Should saving be a step? | | | | |
| Anything else | | | | |

### The customers on the review sheet

| Customer | Why they're here |
|---|---|
| A | Hard case. $20 left on a card puts them on the debt journey |
| B | Hard case. Spends $1 more than they take home, so the match and the 24% card are hidden |
| C | Overspends by $8,000 with no expensive debt, and is missing the match |
| D | Hard case. Retires in two years with a 24% card. Nothing about retirement shows until it's paid |
| E | Hard case. Retires in three years with almost no emergency savings, which their journey never mentions |

## Then: can people explain it?

Wait until an advisor has approved the journeys, because their changes can change the steps and the
reasons. Rebuild the sheet first.

1. Give [the explaining sheet](4-explain.html) to three people who explain cards today, separately.
2. For each customer, they get it right if they give the situation behind the journey, and why this
   step comes first. Match the meaning, not the words.
3. A customer counts if at least two of the three get it right.

**It passes when** at least 18 of the 20 customers count. Report the hard cases on their own too.

| # | Why they're here | Journey | First step | Explained: person 1, 2, 3 |
|---|---|---|---|---|
| 1 | The usual case. Everything is in place except the match | Save enough for retirement | Get the full employer match | |
| 2 | A close deadline goes first | Make the money last | Take this year's required withdrawal | |
| 3 | Missed payments come before everything, even a match they aren't getting | Get back on track | Catch up on missed payments | |
| 4 | A good saver with Social Security and a pension to settle | Get ready to retire | Decide when to claim Social Security | |
| 5 | Hard case. Spends $1 more than they take home, so the match and the 24% card are hidden | Get back on track | Keep spending within take-home pay | |
| 6 | No debt and almost no savings. Hasn't joined the plan at work | Build a safety net | Join your employer's plan | |
| 7 | A couple with a large card balance, who already get the match | Pay off expensive debt | Pay off high-interest debt | |
| 8 | Retired before Medicare, and hasn't claimed Social Security | Make the money last | Decide when to claim Social Security | |
| 9 | A couple with the basics in place | Save enough for retirement | Set retirement goal | |
| 10 | Hard case. Retires in two years with a 24% card. Nothing about retirement shows until it's paid | Pay off expensive debt | Pay off high-interest debt | |
| 11 | Overspends by $8,000 with no expensive debt, and is missing the match | Get back on track | Keep spending within take-home pay | |
| 12 | A couple where this partner is short on savings, so the journey is a guess | Build a safety net (a guess) | Get the full employer match | |
| 13 | No plan at work and no retirement account | Save enough for retirement | Open a retirement account | |
| 14 | Retires in four years, and is missing the match | Get ready to retire | Get the full employer match | |
| 15 | Hard case. $20 left on a card puts them on the debt journey | Pay off expensive debt | Pay off high-interest debt | |
| 16 | A couple who just retired, with Social Security and a pension to settle | Make the money last | Decide when to claim Social Security | |
| 17 | The usual debt case. The match comes before the card | Pay off expensive debt | Get the full employer match | |
| 18 | Hard case. We know only their age and their account with us, so the journey is a guess | Make the money last (a guess) | Take this year's required withdrawal | |
| 19 | Hard case. Retires in three years with almost no emergency savings, which their journey never mentions | Get ready to retire | Decide when to claim Social Security | |
| 20 | Works for themselves with no plan or match, so savings come first | Build a safety net | Save for emergencies | |

### The situation behind each journey

| Journey | Situation | Reason |
|---|---|---|
| Get back on track | Behind on payments, or spending more than they take home | Missed payments cost more every month, and nothing else works until there is money left over |
| Pay off expensive debt | Has debt at 10% interest or more | The match is money you would otherwise lose, and then the debt costs more than savings are likely to earn |
| Make the money last | Retired | A missed required withdrawal can mean a tax penalty, and the rest depends on how much you take out |
| Get ready to retire | Plans to retire within 5 years | The match is money you would otherwise lose. Then Social Security and any pension set how much your own savings have to cover |
| Build a safety net | Emergency savings are below their goal | The match can't be claimed later, and then savings cover a lost job or a surprise bill |
| Save enough for retirement | Everyone else | Start with an account and any match, because that's money you'd otherwise lose. Then set a goal, so you can tell how much is enough |
