"""docs/task-map.html always matches tasks.yaml."""

import re
import sys
from itertools import pairwise

from helpers import ROOT
from journey_engine.tasks import load_tasks

sys.path.insert(0, str(ROOT / "scripts"))
from build_task_map import PAGE, arrange, build, step_links, without_repeats

TABLE = load_tasks(ROOT / "tasks.yaml")


def test_the_map_is_up_to_date() -> None:
    assert PAGE.read_text() == build(TABLE), "run: uv run python scripts/build_task_map.py"


def test_every_task_that_is_not_a_question_is_on_the_page_and_every_link_is_listed() -> None:
    page = PAGE.read_text().replace("&#x27;", "'")
    names = {task.id: task.name for task in TABLE.tasks}
    boxes = set(re.findall(r'data-id="(\w+)"', page))
    for task in TABLE.tasks:
        if not TABLE.areas[task.area].intake:
            assert task.id in boxes or f"<li>{task.name}</li>" in page or f"<td>{task.name}</td>" in page
    needs = dict(re.findall(r"<tr><td>(.*?)</td><td>(.*?)</td></tr>", page))
    listed = {(first, then) for then, firsts in needs.items() for first in firsts.split("; ")}
    assert listed == {(names[a], names[b]) for a, b in step_links(TABLE)}


def test_a_line_is_left_out_only_when_a_longer_path_shows_it() -> None:
    assert without_repeats([("a", "b"), ("b", "c"), ("a", "c")]) == [("a", "b"), ("b", "c")]


def test_boxes_never_overlap_and_arrows_point_right() -> None:
    ids = [task.id for task in TABLE.in_needs_order if any(task.id in link for link in step_links(TABLE))]
    layout = arrange(ids, step_links(TABLE))
    assert all(layout.column[a] < layout.column[b] for a, b in step_links(TABLE))
    for column in set(layout.column.values()):
        heights = sorted(layout.y[name] for name in ids if layout.column[name] == column)
        assert all(low + 59 < high for low, high in pairwise(heights))
