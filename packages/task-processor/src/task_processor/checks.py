"""Named checks that the task table refers to.

Each check returns True, False, or None when the facts can't tell us. Unknown
is never treated as no, so the client is asked instead.

The table can also name a yes/no fact, such as will_signed, directly.
"""

from collections.abc import Callable, Iterable
from datetime import date, timedelta

from task_processor import rules
from task_processor.facts import ClientFacts, add_months

Check = Callable[[ClientFacts], bool | None]
DueDate = Callable[[ClientFacts], date | None]


# --- Helpers ---------------------------------------------------------------


def _all(results: Iterable[bool | None]) -> bool | None:
    found = list(results)
    if False in found:
        return False
    return None if None in found else True


def _any(results: Iterable[bool | None]) -> bool | None:
    found = list(results)
    if True in found:
        return True
    return None if None in found else False


def _not(result: bool | None) -> bool | None:
    return None if result is None else not result


def _at_least(actual: float | None, wanted: float | None) -> bool | None:
    return None if actual is None or wanted is None else bool(actual >= wanted)


def _has_reached_age(facts: ClientFacts, age: int) -> bool | None:
    birth_date = facts.value("birth_date")
    return None if birth_date is None else add_months(birth_date, age * 12) <= facts.today


def _retires_within(facts: ClientFacts, months: int) -> bool | None:
    """Already retired, or planning to retire within this many months."""
    retired = facts.value("retired")
    birth_date = facts.value("birth_date")
    goal_age = facts.value("retirement_age_goal")
    if retired:
        return True
    if retired is None or birth_date is None or goal_age is None:
        return None
    planned = add_months(birth_date, int(goal_age * 12))
    return bool(planned <= add_months(facts.today, months))


def _count_children(facts: ClientFacts) -> int | None:
    """How many children are under 18."""
    children = facts.value("children_birth_dates")
    if children is None:
        return None
    return sum(add_months(born, 18 * 12) > facts.today for born in children.values())


def _has_child(facts: ClientFacts) -> bool | None:
    count = _count_children(facts)
    return None if count is None else count > 0


def _family_change(facts: ClientFacts, kind: str) -> date | None:
    day: date | None = (facts.value("family_changes") or {}).get(kind)
    return day


def _had_change_within(facts: ClientFacts, kind: str, months: int) -> bool | None:
    if facts.value("family_changes") is None:
        return None
    day = _family_change(facts, kind)
    return day is not None and day > add_months(facts.today, -months)


def _yes_since(facts: ClientFacts, name: str, day: date | None) -> bool | None:
    """A yes counts only if it was given on or after this day. An older one is unknown."""
    fact = facts.get(name)
    if fact is None or (fact.value and day is not None and fact.as_of < day):
        return None
    return bool(fact.value)


def _last_family_change(facts: ClientFacts) -> date | None:
    return max((facts.value("family_changes") or {}).values(), default=None)


def _yes_since_family_change(facts: ClientFacts, name: str) -> bool | None:
    return _yes_since(facts, name, _last_family_change(facts))


def in_doubt_after_family_change(facts: ClientFacts, names: Iterable[str]) -> bool:
    """The family changed, and we haven't had an answer since.

    That covers an older yes, and a question never answered if the change is recent.
    """
    changed = _last_family_change(facts)
    if changed is None:
        return False
    is_recent = changed > add_months(facts.today, -rules.FAMILY_CHANGE_MONTHS)
    found = [facts.get(name) for name in names]
    return any(
        is_recent if fact is None else bool(fact.value) and fact.as_of < changed for fact in found
    )


def _assets_at_least(facts: ClientFacts, amount: float) -> bool | None:
    groups = [facts.value("retirement_accounts"), facts.value("other_accounts")]
    if None in groups:
        return None
    return bool(sum(sum(group.values()) for group in groups if group) >= amount)


def on_file(
    facts: ClientFacts, names: Iterable[str], good_for_months: int | None, yearly: bool
) -> bool | None:
    """Every fact is on file and still current. Missing is unknown, old is no."""

    def is_current(as_of: date) -> bool:
        if yearly:
            return as_of.year == facts.today.year
        return good_for_months is None or as_of > add_months(facts.today, -good_for_months)

    found = [facts.get(name) for name in names]
    return _all(None if fact is None else is_current(fact.as_of) for fact in found)


# --- Who a task is for -----------------------------------------------------


def everyone(facts: ClientFacts) -> bool | None:
    """Every client."""
    return True


def is_not_retired(facts: ClientFacts) -> bool | None:
    """Hasn't retired."""
    return _not(facts.value("retired"))


def is_retired(facts: ClientFacts) -> bool | None:
    """Has retired."""
    value: bool | None = facts.value("retired")
    return value


def is_near_retirement(facts: ClientFacts) -> bool | None:
    """Has retired, or plans to soon."""
    return _retires_within(facts, rules.NEAR_RETIREMENT_MONTHS)


def is_retiring_soon(facts: ClientFacts) -> bool | None:
    """Plans to retire soon, but hasn't yet."""
    return _all([is_not_retired(facts), is_near_retirement(facts)])


def retires_within_five_years(facts: ClientFacts) -> bool | None:
    """Plans to retire within five years, but hasn't yet."""
    months = rules.EARLY_RETIREMENT_PLANNING_MONTHS
    return _all([is_not_retired(facts), _retires_within(facts, months)])


def has_usual_retirement_age(facts: ClientFacts) -> bool | None:
    """Is old enough that they have probably retired."""
    return _has_reached_age(facts, rules.LIKELY_RETIRED_AGE)


def is_close_to_retirement_age(facts: ClientFacts) -> bool | None:
    """Is old enough that they probably plan to retire within a few years."""
    return _has_reached_age(facts, rules.LIKELY_NEAR_RETIREMENT_AGE)


def is_probably_short_on_savings(facts: ClientFacts) -> bool | None:
    """Their own cash falls short of their goal. A partner may have the rest, so it's a guess."""
    # Having enough isn't a no here, because an advisor still has to confirm it for a couple.
    return True if emergency_savings_built(facts) is False else None


def is_working(facts: ClientFacts) -> bool | None:
    """Has earned income and hasn't retired."""
    return _all([facts.value("has_earned_income"), is_not_retired(facts)])


def has_debts(facts: ClientFacts) -> bool | None:
    """Has debts, or is behind on a payment."""
    debts = facts.value("debts")
    return _any([None if debts is None else bool(debts), facts.value("behind_on_payments")])


def has_high_interest_debt(facts: ClientFacts) -> bool | None:
    """Has a high-interest debt on file, even if it is now paid off."""
    debts = facts.value("debts")
    if debts is None:
        return None
    return any(debt["rate_pct"] >= rules.HIGH_INTEREST_PCT for debt in debts.values())


def is_offered_workplace_plan(facts: ClientFacts) -> bool | None:
    """Works for an employer that has a retirement plan. A match means there is one."""
    has_plan = _any([facts.value("has_workplace_plan"), facts.value("match_offered")])
    return _all([facts.value("has_earned_income"), has_plan])


def is_offered_match(facts: ClientFacts) -> bool | None:
    """Works for an employer that matches contributions."""
    return _all([facts.value("has_earned_income"), facts.value("match_offered")])


def needs_benefit_estimates(facts: ClientFacts) -> bool | None:
    """Hasn't started Social Security, or hasn't retired."""
    return _any([is_not_retired(facts), _not(facts.value("social_security_claimed"))])


def may_contribute_to_ira(facts: ClientFacts) -> bool | None:
    """Only a specialist engine can say yes. No earned income, theirs or a partner's, is a no."""
    may_have_income = _any([facts.value("has_earned_income"), facts.value("has_partner")])
    return False if may_have_income is False else None


def can_use_automatic_increases(facts: ClientFacts) -> bool | None:
    """Already puts money into a plan at work, and saves less than the target."""
    return _all(
        [
            is_working(facts),
            is_offered_workplace_plan(facts),
            contributes_to_workplace_plan(facts),
            _not(savings_meet_target(facts)),
        ]
    )


def can_catch_up(facts: ClientFacts) -> bool | None:
    """Works, turns 50 or older this year, and saves less than the target."""
    birth_date = facts.value("birth_date")
    old_enough = (
        None if birth_date is None else birth_date.year + rules.CATCH_UP_AGE <= facts.today.year
    )
    return _all([is_working(facts), old_enough, _not(savings_meet_target(facts))])


def is_investing_for_retirement(facts: ClientFacts) -> bool | None:
    """Hasn't retired and has retirement accounts."""
    accounts = facts.value("retirement_accounts")
    return _all([is_not_retired(facts), None if accounts is None else bool(accounts)])


def has_old_plans(facts: ClientFacts) -> bool | None:
    """Has plans from past employers."""
    plans = facts.value("old_workplace_plans")
    return None if plans is None else bool(plans)


def can_use_hsa(facts: ClientFacts) -> bool | None:
    """Has an eligible health plan and isn't on Medicare."""
    coverage = facts.value("health_coverage")
    return _all([facts.value("hsa_eligible"), None if coverage is None else coverage != "medicare"])


def may_need_extra_liability(facts: ClientFacts) -> bool | None:
    """Has enough assets to be worth protecting from a lawsuit."""
    return _assets_at_least(facts, rules.EXTRA_LIABILITY_ASSETS)


def has_minor_children(facts: ClientFacts) -> bool | None:
    """Has a child under 18."""
    return _has_child(facts)


def may_need_trust(facts: ClientFacts) -> bool | None:
    """Has enough assets that a trust is worth discussing."""
    return _assets_at_least(facts, rules.TRUST_ASSETS)


def has_beneficiary_forms(facts: ClientFacts) -> bool | None:
    """Has a retirement account or life insurance."""
    accounts = facts.value("retirement_accounts")
    insurance = facts.value("life_insurance")
    return _any(
        [
            None if accounts is None else bool(accounts),
            None if insurance is None else insurance > 0,
        ]
    )


def retires_before_medicare(facts: ClientFacts) -> bool | None:
    """Is under 65, and is retired or plans to retire before 65 within a few years."""
    retired = facts.value("retired")
    goal_age = facts.value("retirement_age_goal")
    early = True if retired else (None if goal_age is None else goal_age < rules.MEDICARE_AGE)
    return _all(
        [
            _not(_has_reached_age(facts, rules.MEDICARE_AGE)),
            early,
            _retires_within(facts, rules.EARLY_RETIREMENT_PLANNING_MONTHS),
        ]
    )


def can_plan_social_security(facts: ClientFacts) -> bool | None:
    """Is near claiming age, can get Social Security, and may still have to claim it."""
    if facts.value("social_security_eligible") is False:
        return False
    # By the latest age, assume they have claimed unless we know otherwise. A partner may not have.
    is_unknown = facts.value("social_security_claimed") is None and not facts.value("has_partner")
    if is_unknown and _has_reached_age(facts, rules.SOCIAL_SECURITY_LATEST_AGE):
        return False
    return _has_reached_age(facts, rules.SOCIAL_SECURITY_PLANNING_AGE)


def has_pension_to_start(facts: ClientFacts) -> bool | None:
    """Is near retirement with a pension that hasn't started."""
    to_start = facts.value("pension_to_start")
    if to_start is None and facts.value("pension_estimate") == 0:
        to_start = False
    return _all([is_near_retirement(facts), to_start])


def is_medicare_age(facts: ClientFacts) -> bool | None:
    """The first Medicare sign-up window has opened."""
    birth_date = facts.value("birth_date")
    return None if birth_date is None else facts.today >= _medicare_window(birth_date)[0]


def can_review_medicare(facts: ClientFacts) -> bool | None:
    """Is on Medicare during the yearly window for changing plans."""
    coverage = facts.value("health_coverage")
    if coverage is not None:
        on_medicare: bool | None = coverage == "medicare"
    else:  # few people under 65 have it, so don't raise it unless we know they do
        on_medicare = False if _has_reached_age(facts, rules.MEDICARE_AGE) is False else None
    opens, closes = _medicare_review_window(facts.today.year)
    return _all([opens <= facts.today <= closes, on_medicare])


def has_first_required_withdrawal(facts: ClientFacts) -> bool | None:
    """Reached the starting age this year or last, with accounts that require withdrawals.

    The first withdrawal can wait until April 1 of the next year.
    """
    return _years_of_withdrawals(facts, lambda years: years in (0, 1))


def has_yearly_required_withdrawal(facts: ClientFacts) -> bool | None:
    """Reached the starting age before this year, with accounts that require withdrawals."""
    return _years_of_withdrawals(facts, lambda years: years >= 1)



def is_couple_near_retirement(facts: ClientFacts) -> bool | None:
    """Has a partner, and has retired or plans to soon."""
    return _all([facts.value("has_partner"), is_near_retirement(facts)])


def has_income(facts: ClientFacts) -> bool | None:
    """Has any income."""
    income = facts.value("income")
    return None if income is None else sum(income.values()) > 0


def helps_with_education(facts: ClientFacts) -> bool | None:
    """Has a child under 18 and plans to help pay for education."""
    return _all([_has_child(facts), facts.value("plans_education_help")])


def has_low_income(facts: ClientFacts) -> bool | None:
    """Has a low income for the number of children at home."""
    income = facts.value("income")
    children = _count_children(facts)
    if income is None or children is None:
        return None
    limit = rules.LOWER_INCOME + children * rules.LOWER_INCOME_PER_CHILD
    return bool(sum(income.values()) < limit)


def works_without_plan(facts: ClientFacts) -> bool | None:
    """Works, but has no retirement plan at work."""
    return _all([is_working(facts), _not(facts.value("has_workplace_plan"))])


def holds_single_stock(facts: ClientFacts) -> bool | None:
    """Holds stock in a single company."""
    share = facts.value("largest_stock_pct")
    return None if share is None else share > 0


def is_under_medicare_age(facts: ClientFacts) -> bool | None:
    """The first Medicare sign-up window hasn't opened."""
    return _not(is_medicare_age(facts))


def has_new_child(facts: ClientFacts) -> bool | None:
    """Had or adopted a child recently."""
    return _had_change_within(facts, "new_child", rules.NEW_CHILD_MONTHS)


def has_lost_partner(facts: ClientFacts) -> bool | None:
    """Lost a partner recently."""
    return _had_change_within(facts, "death_of_partner", rules.SURVIVOR_BENEFIT_MONTHS)


# --- When a task is done ---------------------------------------------------


def household_current(facts: ClientFacts) -> bool | None:
    """Household details were confirmed in the last year. A birth date doesn't expire."""
    names = ["retired", "has_partner", "others_rely_on_income", "children_birth_dates",
             "family_changes"]  # fmt: skip
    born = on_file(facts, ["birth_date"], good_for_months=None, yearly=False)
    return _all([born, on_file(facts, names, good_for_months=12, yearly=False)])


def income_current(facts: ClientFacts) -> bool | None:
    """Income is on file and recent. For retirees, so is their Social Security status."""
    names = ["income", "has_earned_income", "income_without_withholding"]
    if facts.value("retired"):
        names.append("social_security_claimed")
    return on_file(facts, names, good_for_months=12, yearly=False)


def income_added(facts: ClientFacts) -> bool | None:
    """Has told us their income in the last year. If it isn't on file, we know they haven't."""
    return bool(on_file(facts, ["income"], good_for_months=12, yearly=False))


def other_accounts_added(facts: ClientFacts) -> bool | None:
    """Has told us about accounts held elsewhere in the last year, or that they have none."""
    return bool(on_file(facts, ["other_accounts"], good_for_months=12, yearly=False))


def accounts_current(facts: ClientFacts) -> bool | None:
    """Accounts are on file and recent. For workers, so is the workplace plan."""
    names = [
        "retirement_accounts",
        "other_accounts",
        "cash_reserve",
        "has_pretax_accounts",
        "has_taxable_investments",
        "old_workplace_plans",
        "has_inherited_accounts",
        "largest_stock_pct",
    ]
    if facts.value("has_earned_income"):
        names += ["has_workplace_plan", "match_offered", "contribution_pct", "total_savings_pct"]
    if facts.value("match_offered"):
        names.append("match_limit_pct")
    return on_file(facts, names, good_for_months=12, yearly=False)


def insurance_current(facts: ClientFacts) -> bool | None:
    """Coverage is on file and recent. For workers, that includes disability."""
    names = ["health_coverage", "hsa_eligible", "life_insurance", "has_home_or_car"]
    if facts.value("has_earned_income"):
        names.append("disability_coverage_pct")
    return on_file(facts, names, good_for_months=12, yearly=False)


def payments_up_to_date(facts: ClientFacts) -> bool | None:
    """Isn't behind on any payments."""
    return _not(facts.value("behind_on_payments"))


def spending_within_take_home(facts: ClientFacts) -> bool | None:
    """Take-home pay covers spending."""
    essential = facts.value("essential_spending")
    optional = facts.value("optional_spending")
    spending = None if essential is None or optional is None else essential + optional
    return _at_least(facts.value("take_home_pay"), spending)


def high_interest_debt_paid(facts: ClientFacts) -> bool | None:
    """Carries no high-interest debt."""
    debts = facts.value("debts")
    if debts is None:
        return None
    return not any(
        debt["balance"] > 0 and debt["rate_pct"] >= rules.HIGH_INTEREST_PCT
        for debt in debts.values()
    )


def emergency_savings_built(facts: ClientFacts) -> bool | None:
    """Cash meets the client's goal, or covers a few months of essentials if they have none."""
    goal = facts.value("emergency_savings_goal")
    if goal is not None:
        return _at_least(facts.value("cash_reserve"), goal)
    spending = facts.value("essential_spending")
    needed = None if spending is None else spending * rules.EMERGENCY_SAVINGS_MONTHS / 12
    return _at_least(facts.value("cash_reserve"), needed)


def contributes_to_workplace_plan(facts: ClientFacts) -> bool | None:
    """Puts something into the plan at work."""
    contribution = facts.value("contribution_pct")
    return None if contribution is None else contribution > 0


def employer_match_captured(facts: ClientFacts) -> bool | None:
    """Contributes enough to get the full match."""
    return _at_least(facts.value("contribution_pct"), facts.value("match_limit_pct"))


def savings_meet_target(facts: ClientFacts) -> bool | None:
    """Total retirement saving meets the calculated target."""
    return _at_least(facts.value("total_savings_pct"), facts.value("target_savings_pct"))


def investment_mix_in_range(facts: ClientFacts) -> bool | None:
    """The share in stocks is within the agreed range."""
    stocks = facts.value("stock_pct")
    return _all(
        [
            _at_least(stocks, facts.value("stock_min_pct")),
            _at_least(facts.value("stock_max_pct"), stocks),
        ]
    )


def old_plans_decided(facts: ClientFacts) -> bool | None:
    """Every old employer plan has a decision."""
    plans = facts.value("old_workplace_plans")
    decisions = facts.value("old_plan_decisions")
    if plans is None or (plans and decisions is None):
        return None  # they may have decided without telling us
    return all(plan in (decisions or {}) for plan in plans)


def life_insurance_covers_need(facts: ClientFacts) -> bool | None:
    """Life insurance meets the calculated need."""
    return _at_least(facts.value("life_insurance"), facts.value("life_insurance_need"))


def disability_covers_pay(facts: ClientFacts) -> bool | None:
    """Disability insurance replaces the agreed share of pay."""
    return _at_least(facts.value("disability_coverage_pct"), rules.DISABILITY_COVERAGE_PCT)


def has_health_coverage(facts: ClientFacts) -> bool | None:
    """Has any health coverage."""
    coverage = facts.value("health_coverage")
    return None if coverage is None else coverage != "none"


def has_open_retirement_account(facts: ClientFacts) -> bool | None:
    """Has a retirement account other than a past employer's plan."""
    accounts = facts.value("retirement_accounts")
    old_plans = facts.value("old_workplace_plans")
    if accounts is None or old_plans is None:
        return None
    return any(name not in old_plans for name in accounts)


def single_stock_in_range(facts: ClientFacts) -> bool | None:
    """No company makes up too much of the client's investments."""
    return _at_least(rules.SINGLE_STOCK_PCT, facts.value("largest_stock_pct"))


def will_fits_family(facts: ClientFacts) -> bool | None:
    """Has a signed will, confirmed since the family last changed."""
    return _yes_since_family_change(facts, "will_signed")


def power_of_attorney_fits_family(facts: ClientFacts) -> bool | None:
    """Has a power of attorney, confirmed since the family last changed."""
    return _yes_since_family_change(facts, "power_of_attorney_signed")


def health_care_wishes_fit_family(facts: ClientFacts) -> bool | None:
    """Has signed health care wishes, confirmed since the family last changed."""
    return _yes_since_family_change(facts, "health_care_wishes_signed")


def guardians_named_in_will(facts: ClientFacts) -> bool | None:
    """Guardians are named in a signed will, confirmed since the family last changed."""
    names = ("will_signed", "guardians_named")
    return _all(_yes_since_family_change(facts, name) for name in names)


def estate_documents_recent(facts: ClientFacts) -> bool | None:
    """Estate documents were signed or reviewed in the last few years."""
    dated = facts.value("estate_documents_dated")
    if dated is None:
        return None
    return bool(dated > add_months(facts.today, -rules.ESTATE_REVIEW_MONTHS))


def survivor_benefits_done(facts: ClientFacts) -> bool | None:
    """Survivor benefits were claimed after the partner's death."""
    day = _family_change(facts, "death_of_partner")
    return _yes_since(facts, "survivor_benefits_claimed", day)


def child_coverage_done(facts: ClientFacts) -> bool | None:
    """The newest child was added to health coverage."""
    return _yes_since(facts, "child_coverage_added", _family_change(facts, "new_child"))


def estimated_taxes_current(facts: ClientFacts) -> bool | None:
    """Estimated taxes are paid, and the next payment isn't close."""
    if facts.value("estimated_tax_paid_through") is None:
        return None
    due = _next_estimated_tax(facts)
    return due > facts.today + timedelta(days=rules.ESTIMATED_TAX_NOTICE_DAYS)


def beneficiaries_all_confirmed(facts: ClientFacts) -> bool | None:
    """Beneficiaries are confirmed for every account and policy since the family changed."""
    if _yes_since_family_change(facts, "beneficiaries_confirmed") is None:
        return None
    confirmed = facts.value("beneficiaries_confirmed")
    accounts = facts.value("retirement_accounts")
    insurance = facts.value("life_insurance")
    if confirmed is None:
        return None
    wanted = [*(accounts or {}), *(["Life insurance"] if insurance else [])]
    if any(name not in confirmed for name in wanted):
        return False  # one is missing, whatever else they have
    return None if accounts is None or insurance is None else True


def our_accounts_have_beneficiaries(facts: ClientFacts) -> bool | None:
    """Every account held with us has a beneficiary on file. Whether it is still right is not known."""
    on_file = facts.value("beneficiary_on_file")
    return None if on_file is None else all(on_file.values())


def social_security_decided(facts: ClientFacts) -> bool | None:
    """Social Security is claimed, or planned for a later date."""
    claimed = facts.value("social_security_claimed")
    planned = facts.value("social_security_claim_date")
    if claimed or (planned is not None and planned > facts.today):
        return True
    return None if claimed is None else False


def has_medicare_or_can_delay(facts: ClientFacts) -> bool | None:
    """Is on Medicare, or has coverage from current work."""
    coverage = facts.value("health_coverage")
    return None if coverage is None else coverage in ("medicare", "employer")


def medicare_plan_reviewed(facts: ClientFacts) -> bool | None:
    """The plan was reviewed since this year's window opened."""
    review = facts.get("medicare_plan_review")
    opens, _ = _medicare_review_window(facts.today.year)
    return None if review is None else review.as_of >= opens


def money_lasts_confirmed(facts: ClientFacts) -> bool | None:
    """Savings passed this year's test. An old result has to be tested again."""
    test = facts.get("money_lasts")
    if test is None or test.as_of.year != facts.today.year:
        return None
    return bool(test.value)


def reserve_and_mix_in_range(facts: ClientFacts) -> bool | None:
    """The cash reserve meets its target and the investment mix is in range."""
    reserve = _at_least(facts.value("cash_reserve"), facts.value("cash_reserve_target"))
    return _all([reserve, investment_mix_in_range(facts)])


# --- Deadlines -------------------------------------------------------------


def medicare_deadline(facts: ClientFacts) -> date | None:
    """The end of the first Medicare sign-up window, while it is open."""
    birth_date = facts.value("birth_date")
    if birth_date is None:
        return None
    opens, closes = _medicare_window(birth_date)
    return closes if opens <= facts.today <= closes else None


def first_rmd_deadline(facts: ClientFacts) -> date | None:
    """April 1 of the year after the client reaches the starting age."""
    birth_date = facts.value("birth_date")
    return None if birth_date is None else date(_first_rmd_year(birth_date) + 1, 4, 1)


def child_coverage_deadline(facts: ClientFacts) -> date | None:
    """When a new child must be added by, while there is still time."""
    born = _family_change(facts, "new_child")
    if born is None or facts.today > born + timedelta(days=rules.NEW_CHILD_WINDOW_DAYS):
        return None
    return born + timedelta(days=rules.NEW_CHILD_DEADLINE_DAYS)


def end_of_year(facts: ClientFacts) -> date | None:
    """The end of this year."""
    return date(facts.today.year, 12, 31)


def estimated_tax_deadline(facts: ClientFacts) -> date | None:
    """The next estimated tax payment not yet made."""
    return _next_estimated_tax(facts)


def _next_estimated_tax(facts: ClientFacts) -> date:
    # If we don't know what was paid, look at the next one from today.
    paid_through = facts.value("estimated_tax_paid_through") or facts.today - timedelta(days=1)
    days = [
        date(year, month, day)
        for year in (paid_through.year, paid_through.year + 1)
        for month, day in rules.ESTIMATED_TAX_DATES
    ]
    return min(day for day in days if day > paid_through)


def _medicare_window(birth_date: date) -> tuple[date, date]:
    # Medicare treats someone born on the 1st as turning 65 the month before.
    birth_month = (birth_date - timedelta(days=1)).replace(day=1)
    turns_65 = add_months(birth_month, rules.MEDICARE_AGE * 12)
    return add_months(turns_65, -3), add_months(turns_65, 4) - timedelta(days=1)


def _medicare_review_window(year: int) -> tuple[date, date]:
    return date(year, *rules.MEDICARE_REVIEW_OPENS), date(year, *rules.MEDICARE_REVIEW_CLOSES)


def _first_rmd_year(birth_date: date) -> int:
    return birth_date.year + rules.rmd_start_age(birth_date.year)


def _years_of_withdrawals(facts: ClientFacts, fits: Callable[[int], bool]) -> bool | None:
    """Whether the number of years since the starting age fits."""
    birth_date = facts.value("birth_date")
    fits_age = (
        None if birth_date is None else fits(facts.today.year - _first_rmd_year(birth_date))
    )
    return _all([facts.value("has_pretax_accounts"), fits_age])


# --- Names the task table can use ------------------------------------------

CHECKS: dict[str, Check] = {
    check.__name__: check
    for check in (
        everyone,
        is_not_retired,
        is_retired,
        is_near_retirement,
        is_retiring_soon,
        retires_within_five_years,
        has_usual_retirement_age,
        is_close_to_retirement_age,
        is_probably_short_on_savings,
        is_working,
        has_debts,
        has_high_interest_debt,
        is_offered_workplace_plan,
        is_offered_match,
        needs_benefit_estimates,
        may_contribute_to_ira,
        can_use_automatic_increases,
        can_catch_up,
        is_investing_for_retirement,
        has_old_plans,
        can_use_hsa,
        may_need_extra_liability,
        has_minor_children,
        may_need_trust,
        has_beneficiary_forms,
        retires_before_medicare,
        can_plan_social_security,
        has_pension_to_start,
        is_medicare_age,
        can_review_medicare,
        has_first_required_withdrawal,
        has_yearly_required_withdrawal,
        is_couple_near_retirement,
        has_income,
        helps_with_education,
        has_low_income,
        works_without_plan,
        holds_single_stock,
        is_under_medicare_age,
        has_new_child,
        has_lost_partner,
        household_current,
        income_current,
        income_added,
        accounts_current,
        other_accounts_added,
        insurance_current,
        payments_up_to_date,
        spending_within_take_home,
        high_interest_debt_paid,
        emergency_savings_built,
        contributes_to_workplace_plan,
        employer_match_captured,
        savings_meet_target,
        investment_mix_in_range,
        old_plans_decided,
        life_insurance_covers_need,
        disability_covers_pay,
        has_health_coverage,
        has_open_retirement_account,
        single_stock_in_range,
        will_fits_family,
        power_of_attorney_fits_family,
        health_care_wishes_fit_family,
        guardians_named_in_will,
        estate_documents_recent,
        survivor_benefits_done,
        child_coverage_done,
        estimated_taxes_current,
        beneficiaries_all_confirmed,
        our_accounts_have_beneficiaries,
        social_security_decided,
        has_medicare_or_can_delay,
        medicare_plan_reviewed,
        money_lasts_confirmed,
        reserve_and_mix_in_range,
    )
}

DUE_DATES: dict[str, DueDate] = {
    due_date.__name__: due_date
    for due_date in (
        medicare_deadline,
        first_rmd_deadline,
        child_coverage_deadline,
        end_of_year,
        estimated_tax_deadline,
    )
}
