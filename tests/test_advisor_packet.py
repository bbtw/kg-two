"""The advisor pages match the code and show every fact, and the review sheet stands on its own."""

import re
import sys
from collections import Counter
from html import unescape

import pytest
from helpers import DEFINITION_TABLE, ROOT, TASKS

sys.path.insert(0, str(ROOT / "scripts"))
from build_advisor_packet import (
    EXAMPLES,
    FOLDER,
    PLANNED,
    QUESTIONS,
    SITUATIONS,
    Result,
    build,
    describe,
    load_customers,
    run,
)

PAGES = build()
RESULTS = run(load_customers(FOLDER / "customers.yaml"), TASKS, DEFINITION_TABLE)
JOURNEYS = {journey.id for journey in TASKS.journeys}


@pytest.mark.parametrize("name", PAGES)
def test_the_packet_is_up_to_date(name: str) -> None:
    assert (FOLDER / name).read_text() == PAGES[name], (
        "run: uv run python scripts/build_advisor_packet.py (keep a copy of any sheet you already sent)"
    )


@pytest.mark.parametrize("result", RESULTS, ids=lambda result: result.customer.id)
def test_each_customer_is_on_the_journey_they_are_meant_to_test(result: Result) -> None:
    assert result.journey.id == result.customer.expected


def test_there_are_twenty_customers_and_at_least_two_for_each_journey() -> None:
    assert len(RESULTS) == 20
    counts = Counter(result.journey.id for result in RESULTS)
    assert counts.keys() == JOURNEYS == SITUATIONS.keys()
    assert min(counts.values()) >= 2
    assert PLANNED.keys() <= JOURNEYS


@pytest.mark.parametrize("result", RESULTS, ids=lambda result: result.customer.id)
def test_an_advisor_sees_every_amount_we_used(result: Result) -> None:
    shown = " ".join(text for _, text in describe(result.customer.facts))
    for name, fact in result.customer.facts.facts.items():
        amounts = [fact.value]
        if isinstance(fact.value, dict):
            amounts = [*fact.value.values()]
            amounts += [n for item in amounts if isinstance(item, dict) for n in item.values()]
        for amount in amounts:
            if isinstance(amount, int | float) and not isinstance(amount, bool) and amount:
                assert f"{amount:,}" in shown, f"{name}: {amount}"


def test_the_review_sheet_needs_no_other_sheet() -> None:
    page = unescape(PAGES["3-journeys.html"])
    assert not re.search(r"\bsheet\b|two methods|lists you compared|customers? \d", page, re.IGNORECASE)


def test_the_review_sheet_shows_every_journey_in_order_with_its_steps() -> None:
    page = unescape(PAGES["3-journeys.html"])
    names = {task.id: task.name for task in TASKS.tasks}
    sections = re.findall(r"<h2>\d\. (.+?)</h2>.*?<ol>(.*?)</ol>", page, re.DOTALL)
    shown = [(name, re.findall(r"<li>(.+?)</li>", steps)) for name, steps in sections]
    assert shown == [(j.name, [names[step] for step in j.steps]) for j in TASKS.journeys]


def test_the_review_sheet_shows_each_example_once_with_all_their_facts() -> None:
    page = unescape(PAGES["3-journeys.html"])
    by_id = {result.customer.id: result for result in RESULTS}
    assert len(set(EXAMPLES)) == len(EXAMPLES) == page.count('<div class="example">')
    for name in EXAMPLES:
        for _, text in describe(by_id[name].customer.facts):
            assert text in page
    assert all(question.text in page for question in QUESTIONS)


def test_only_the_key_says_why_each_customer_is_there() -> None:
    for result in RESULTS:
        assert result.customer.tests in PAGES["key.md"]
        assert not any(result.customer.tests in unescape(PAGES[name]) for name in PAGES if name != "key.md")
