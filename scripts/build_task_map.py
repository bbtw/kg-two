"""Draws docs/task-map.html from tasks.yaml. Run it after changing a task:

uv run python scripts/build_task_map.py
"""

from collections.abc import Iterable
from dataclasses import dataclass
from html import escape
from itertools import pairwise
from pathlib import Path
from statistics import mean
from textwrap import wrap

from journey_engine.tasks import Task, TaskTable, load_tasks

ROOT = Path(__file__).parent.parent
PAGE = ROOT / "docs" / "task-map.html"
WIDTH, GAP, ROW, LINE = 180, 56, 60, 17  # box width, space between columns, row height, line height
Link = tuple[str, str]


@dataclass(frozen=True)
class Layout:
    column: dict[str, int]
    y: dict[str, float]  # the middle of each box
    routes: dict[Link, tuple[str, ...]]  # every stop a line makes, including empty ones


def step_links(table: TaskTable) -> list[Link]:
    """List every (first, then) pair, leaving out tasks that only collect facts."""
    return [
        (giver.id, task.id)
        for task in table.tasks
        for giver in (table.givers[need] for need in task.needs)
        if not table.areas[giver.area].intake
    ]


def without_repeats(links: list[Link]) -> list[Link]:
    """Drop A to C when A to B to C already says it."""

    def reaches(start: str, end: str) -> bool:
        return any(b == end or reaches(b, end) for a, b in links if a == start)

    return [
        (a, c) for a, c in links if not any(reaches(b, c) for start, b in links if start == a)
    ]


def arrange(ids: list[str], links: list[Link]) -> Layout:
    """Place each task to the right of what it needs, with few crossing lines.

    The ids must come in an order where each one follows everything it needs.
    """
    column = _columns(ids, links)
    routes: dict[Link, tuple[str, ...]] = {}
    columns: list[list[str]] = [[] for _ in range(max(column.values()) + 1)]
    for task in ids:
        columns[column[task]].append(task)
    for a, b in links:
        stops = {number: f"{a}>{b}@{number}" for number in range(column[a] + 1, column[b])}
        routes[a, b] = (a, *stops.values(), b)
        for number, stop in stops.items():
            columns[number].append(stop)
    pieces = [pair for route in routes.values() for pair in pairwise(route)]
    near: dict[str, list[str]] = {name: [] for names in columns for name in names}
    for a, b in pieces:
        near[a].append(b)
        near[b].append(a)

    best = min(_orders(columns, near), key=lambda order: _crossings(order, pieces))
    y = {name: float(row * ROW) for names in best for row, name in enumerate(names)}
    for _ in range(60):
        for names in best:
            wanted = [mean(y[other] for other in near[name]) for name in names]
            y |= dict(zip(names, _spread(wanted), strict=True))
    top = min(y.values())
    return Layout(column, {name: value - top for name, value in y.items()}, routes)


def _columns(ids: list[str], links: list[Link]) -> dict[str, int]:
    """Choose columns that keep the lines short."""
    earliest: dict[str, int] = {}
    for task in ids:
        earliest[task] = max((earliest[a] + 1 for a, b in links if b == task), default=0)

    def place(last_steps: dict[str, int]) -> dict[str, int]:
        """Put every other task just before the first step that needs it."""
        column = dict(last_steps)
        for task in reversed(ids):
            if task not in last_steps:
                column[task] = min(column[b] - 1 for a, b in links if a == task)
        return column

    def length(column: dict[str, int]) -> int:
        return sum(column[b] - column[a] for a, b in links)

    needed = {a for a, _ in links}
    last_steps = {task: earliest[task] for task in ids if task not in needed}
    for task in last_steps:
        options = range(earliest[task], max(earliest.values()) + 1)
        choices = [last_steps | {task: number} for number in options]
        last_steps = min(choices, key=lambda choice: length(place(choice)))
    return place(last_steps)


def _orders(columns: list[list[str]], near: dict[str, list[str]]) -> Iterable[list[list[str]]]:
    """Try orders that pull each box toward the ones it connects to."""
    order = [list(names) for names in columns]
    for sweep in range(40):
        yield [list(names) for names in order]
        for names in order if sweep % 2 else reversed(order):
            place = {
                name: row / len(others) for others in order for row, name in enumerate(others)
            }
            names.sort(key=lambda name: mean(place[other] for other in near[name]))


def _crossings(order: list[list[str]], pieces: list[Link]) -> int:
    place = {name: (number, row) for number, names in enumerate(order) for row, name in enumerate(names)}
    ends = sorted((place[a], place[b]) for a, b in pieces)
    return sum(
        a[0] == c[0] and a[1] < c[1] and b[1] > d[1]
        for number, (a, b) in enumerate(ends)
        for c, d in ends[number + 1 :]
    )


def _spread(wanted: list[float]) -> list[float]:
    """Stay as close as possible to the wanted heights, at least one row apart."""
    blocks: list[list[float]] = []
    for row, height in enumerate(wanted):
        blocks.append([height - row * ROW])
        while len(blocks) > 1 and mean(blocks[-2]) >= mean(blocks[-1]):
            last = blocks.pop()
            blocks[-1] += last
    starts = [mean(block) for block in blocks for _ in block]
    return [start + row * ROW for row, start in enumerate(starts)]


def draw(tasks: dict[str, Task], layout: Layout) -> str:
    """Draw the boxes and lines as SVG."""
    labels = {name: wrap(tasks[name].name, 22) for name in layout.column}
    height = max(len(lines) for lines in labels.values()) * LINE + 14
    middle = {name: value + height / 2 + 2 for name, value in layout.y.items()}
    shapes: list[str] = []
    for (a, b), route in layout.routes.items():
        first = layout.column[a]
        x, path = first * (WIDTH + GAP) + WIDTH, f"M{first * (WIDTH + GAP) + WIDTH} {middle[a]:.0f}"
        for number, stop in enumerate(route[1:], start=first + 1):
            left, before = number * (WIDTH + GAP), middle[route[number - first - 1]]
            is_end = stop == b
            end = left - 6 if is_end else left
            path += f" C{x + GAP / 2:.0f} {before:.0f} {left - GAP / 2:.0f} {middle[stop]:.0f} {end} {middle[stop]:.0f}"
            if not is_end:
                x = left + WIDTH
                path += f" H{x}"
        tip_x, tip_y = layout.column[b] * (WIDTH + GAP), middle[b]
        tip = f"M{tip_x - 8} {tip_y - 4.5:.1f} L{tip_x - 1} {tip_y:.1f} L{tip_x - 8} {tip_y + 4.5:.1f}Z"
        shapes.append(
            f'<g class="link" data-from="{a}" data-to="{b}"><path class="line" d="{path}"/>'
            f'<path class="tip" d="{tip}"/></g>'
        )
    for name, number in layout.column.items():
        x, y, lines = number * (WIDTH + GAP), middle[name], labels[name]
        first_line = y - (len(lines) - 1) * LINE / 2 + 5
        text = "".join(
            f'<tspan x="{x + 12}" y="{first_line + row * LINE:.1f}">{escape(line)}</tspan>'
            for row, line in enumerate(lines)
        )
        kind = "task sum" if tasks[name].calculates else "task"
        shapes.append(
            f'<g class="{kind}" data-id="{name}" tabindex="0">'
            f'<rect x="{x + 1}" y="{y - height / 2:.1f}" width="{WIDTH - 2}" height="{height}" rx="7"/>'
            f"<text>{text}</text></g>"
        )
    wide = (max(layout.column.values()) + 1) * (WIDTH + GAP) - GAP
    tall = max(middle.values()) + height / 2 + 2
    return (
        f'<svg viewBox="0 0 {wide} {tall:.0f}" width="{wide}" role="group" '
        f'aria-label="Map of tasks. The same links are listed as text below.">\n'
        f"{chr(10).join(shapes)}\n</svg>"
    )


def build(table: TaskTable) -> str:
    """Write the whole page."""
    steps = [task for task in table.in_needs_order if not table.areas[task.area].intake]
    tasks = {task.id: task for task in steps}
    links = step_links(table)
    linked = {name for link in links for name in link}
    is_first = {task.id: task.phase <= table.self_directed_phase for task in steps}
    first_links = [(a, b) for a, b in links if is_first[a] and is_first[b]]
    drawn = without_repeats(first_links)
    on_map = {name for link in drawn for name in link}
    layout = arrange([task.id for task in steps if task.id in on_map], drawn)

    def needs(name: str) -> str:
        return "; ".join(escape(tasks[a].name) for a, b in links if b == name)

    def rows(first: bool) -> str:
        waiting = [t for t in table.tasks if t.id in linked and is_first.get(t.id) is first and needs(t.id)]
        return "\n".join(f"<tr><td>{escape(t.name)}</td><td>{needs(t.id)}</td></tr>" for t in waiting)

    def lists(first: bool) -> str:
        groups = []
        for area_id, area in table.areas.items():
            free = [
                task.name
                for task in table.tasks
                if task.area == area_id and is_first.get(task.id) is first
                and not any(b == task.id for _, b in links)
                and not (first and task.id in on_map)
            ]  # fmt: skip
            if free:
                items = "".join(f"<li>{escape(name)}</li>" for name in free)
                groups.append(f"<div><h3>{escape(area.name)}</h3><ul>{items}</ul></div>")
        return "\n".join(groups)

    questions = len(table.tasks) - len(steps)
    return (
        PAGE_TEMPLATE.replace("{{version}}", escape(table.version))
        .replace("{{total}}", str(len(table.tasks)))
        .replace("{{questions}}", str(questions))
        .replace("{{links}}", str(len(links)))
        .replace("{{map}}", draw(tasks, layout))
        .replace("{{first_rows}}", rows(first=True))
        .replace("{{first_free}}", lists(first=True))
        .replace("{{later_rows}}", rows(first=False))
        .replace("{{later_free}}", lists(first=False))
    )


PAGE_TEMPLATE = """<!DOCTYPE html>
<!-- Made by scripts/build_task_map.py from tasks.yaml. Change those, not this file. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Task map</title>
<style>
:root { color-scheme: light; --ink: #1b2430; --soft: #55606e; --blue: #1f55c9; --deep: #173a80; --pale: #eef3fc; --line: #d3dcea; }
* { box-sizing: border-box; min-width: 0; }
body { margin: 0; background: #fff; color: var(--ink); font: 17px/1.55 system-ui, -apple-system, "Segoe UI", sans-serif; }
header, section { padding: 36px max(20px, calc(50vw - 562px)); }
header { background: var(--deep); color: #fff; }
header a { color: #fff; }
section.tint { background: var(--pale); }
h1 { font-size: clamp(28px, 5vw, 38px); line-height: 1.15; margin: 0 0 12px; }
h2 { font-size: 25px; line-height: 1.2; margin: 0 0 10px; color: var(--deep); }
h3 { font-size: 16px; line-height: 1.3; margin: 0 0 6px; color: var(--deep); }
p { margin: 0 0 14px; max-width: 46em; }
header p:last-child { margin: 0; }
.scroll { overflow-x: auto; margin: 22px 0 14px; }
svg { display: block; height: auto; }
svg text { font: 14px system-ui, -apple-system, "Segoe UI", sans-serif; fill: var(--ink); }
.task { cursor: pointer; outline: none; }
.task rect { fill: #fff; stroke: #8fa6cc; stroke-width: 1.5; }
.sum rect { fill: var(--pale); stroke-dasharray: 5 4; }
.line { fill: none; stroke: #9aabc6; stroke-width: 1.5; }
.tip { fill: #7f93b3; }
.picking .task:not(.on), .picking .link:not(.on) { opacity: .18; }
.on .line { stroke: var(--blue); stroke-width: 2; } .on .tip { fill: var(--blue); }
.task.picked rect { fill: var(--blue); stroke: var(--blue); stroke-dasharray: none; } .task.picked text { fill: #fff; }
.key { display: inline-block; width: 26px; height: 15px; vertical-align: -2px; border: 1.5px dashed #8fa6cc; border-radius: 4px; background: var(--pale); }
.groups { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 20px 28px; margin-top: 16px; font-size: 16px; }
.groups ul { margin: 0; padding-left: 18px; }
h2 + .table { margin-top: 16px; }
table { width: 100%; border-collapse: collapse; font-size: 16px; }
th, td { padding: 9px 16px 9px 0; border-top: 1px solid var(--line); text-align: left; vertical-align: top; }
th { border: 0; color: var(--soft); font-size: 14px; } td:first-child { width: 42%; font-weight: 600; }
details { margin-top: 18px; } summary { font-weight: 600; color: var(--blue); cursor: pointer; }
.later-free { margin-top: 28px; }
</style>
</head>
<body>

<header>
<h1>Task map</h1>
<p>Which tasks have to come before others. Every line comes from what a task says it needs.</p>
<p>Version {{version}}, with {{total}} tasks and {{links}} links between steps. See also the <a href="overview.html">overview</a>.</p>
</header>

<section>
<h2>First phase: saving and retirement</h2>
<p>Read left to right: an arrow means "finish this first". Point to a task, or tap it, to see everything before and after it.</p>
<div class="scroll">
{{map}}
</div>
<p><span class="key"></span> A number we work out, not a step for the customer.</p>
<p>A customer only sees the tasks that apply to them. A task they've finished, or that isn't for them, holds nothing back.</p>
<details><summary>The same links as a list</summary>
<div class="table"><table><tr><th>Task</th><th>Finish first</th></tr>
{{first_rows}}
</table></div></details>
</section>

<section class="tint">
<h2>First phase: tasks that wait for nothing</h2>
<p>No other step has to come first, so only their importance and deadlines decide when they show.</p>
<div class="groups">
{{first_free}}
</div>
</section>

<section>
<h2>Later, with advisors</h2>
<p>Few of these wait for another step:</p>
<div class="table"><table><tr><th>Task</th><th>Finish first</th></tr>
{{later_rows}}
</table></div>
<p class="later-free">These wait for nothing:</p>
<div class="groups">
{{later_free}}
</div>
</section>

<section class="tint">
<h2>What isn't drawn</h2>
<p>The {{questions}} tasks that only collect facts, such as income and debts. Nearly every task needs at least one of them, so drawing them would hide everything else. Advised clients are asked for those facts first. Self-directed customers never wait for them.</p>
<p>On the picture, a direct line is left out when a longer path already shows the same order. The list has every link.</p>
</section>

<script>
const map = document.querySelector("svg");
const links = [...map.querySelectorAll(".link")];
function follow(id, from, to, found) {
  for (const link of links) if (link.dataset[from] === id) {
    found.add(link);
    follow(link.dataset[to], from, to, found);
  }
  return found;
}
function pick(task) {
  map.querySelectorAll(".on, .picked").forEach(item => item.classList.remove("on", "picked"));
  map.classList.toggle("picking", Boolean(task));
  if (!task) return;
  const id = task.dataset.id;
  const found = new Set([...follow(id, "from", "to", new Set()), ...follow(id, "to", "from", new Set())]);
  const ids = new Set([id]);
  for (const link of found) { link.classList.add("on"); ids.add(link.dataset.from); ids.add(link.dataset.to); }
  map.querySelectorAll(".task").forEach(item => item.classList.toggle("on", ids.has(item.dataset.id)));
  task.classList.add("picked");
}
for (const task of map.querySelectorAll(".task")) {
  task.addEventListener("pointerenter", () => pick(task));
  task.addEventListener("focus", () => pick(task));
  task.addEventListener("click", () => pick(task));
  task.addEventListener("blur", () => pick(null));
}
map.addEventListener("pointerleave", () => pick(null));
</script>

</body>
</html>
"""


if __name__ == "__main__":
    PAGE.write_text(build(load_tasks(ROOT / "tasks.yaml")))
    print(f"wrote {PAGE.relative_to(ROOT)}")
