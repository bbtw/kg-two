"""Numbers that advisors or tax law may change, kept in one place.

Everything here is a draft for advisors to approve.
"""

CONFIRMATION_MONTHS = 12  # how long an advisor's confirmation or a "no thanks" lasts

SPECIALIST_ANSWER_MAX_AGE_DAYS = 1  # an older answer from another engine is ignored

# --- Foundation ---
HIGH_INTEREST_PCT = 10  # above usual mortgage rates, so a mortgage doesn't count
EMERGENCY_SAVINGS_MONTHS = 3  # used when the client has no goal on file
LOWER_INCOME = 40_000  # below this, benefits and tax credits are worth checking
LOWER_INCOME_PER_CHILD = 10_000  # added for each child under 18

# --- Protection and estate ---
LIFE_INSURANCE_INCOME_YEARS = 10
DISABILITY_COVERAGE_PCT = 60  # share of pay
EXTRA_LIABILITY_ASSETS = 500_000
TRUST_ASSETS = 1_000_000
SINGLE_STOCK_PCT = 10  # most of a client's investments to hold in one company
ESTATE_REVIEW_MONTHS = 60
FAMILY_CHANGE_MONTHS = 24  # how long a change makes a never-answered question urgent
SURVIVOR_BENEFIT_MONTHS = 24  # how long to remind a client who lost a partner
NEW_CHILD_MONTHS = 12  # how long to remind a client to cover a new child
NEW_CHILD_DEADLINE_DAYS = 30  # many employer plans; the marketplace allows 60
NEW_CHILD_WINDOW_DAYS = 60

# --- Taxes ---
ESTIMATED_TAX_DATES = ((1, 15), (4, 15), (6, 15), (9, 15))  # month, day
ESTIMATED_TAX_NOTICE_DAYS = 45

# --- Retirement ---
REAL_RETURN_PCT = 4  # yearly growth after inflation
WITHDRAWAL_RATE_PCT = 4  # share of savings spent in the first year of retirement
REALISTIC_SAVINGS_PCT = 50  # a target above this share of pay goes to an advisor
NEAR_RETIREMENT_MONTHS = 24
EARLY_RETIREMENT_PLANNING_MONTHS = 60
LIKELY_RETIRED_AGE = 65  # to guess a journey when we don't know if they have retired
LIKELY_NEAR_RETIREMENT_AGE = 60  # or when they plan to
CATCH_UP_AGE = 50
SOCIAL_SECURITY_PLANNING_AGE = 60
SOCIAL_SECURITY_LATEST_AGE = 70  # waiting longer doesn't raise the payment
MEDICARE_AGE = 65
MEDICARE_REVIEW_OPENS = (10, 15)  # month, day
MEDICARE_REVIEW_CLOSES = (12, 7)


def rmd_start_age(birth_year: int) -> int:
    """Return the age when required withdrawals start.

    Covers dates from 2026 on. People born before 1951 started under older
    rules, but they are all well past their first year, so 73 works for them.
    """
    return 75 if birth_year >= 1960 else 73
