"""Render the Selene profile as a self-contained animated SVG, using only Python's stdlib."""

from datetime import timedelta
from math import dist
from pathlib import Path
from xml.etree import ElementTree

from calendar_data import calendar

ROOT = Path(__file__).resolve().parents[1]
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
SPARK = "M0-1.15C.12-.24.18-.11 1 0 .18.11.12.24 0 1.15-.12.24-.18.11-1 0-.18-.11-.12-.24 0-1.15Z"


def pct(seconds):
    return f"{100 * seconds / 16:.3f}%"


def arrive(x):
    # The cat pauses at each end, crossing the calendar in 6.8 seconds.
    return max(.6, min(7.4, .6 + (x - 86) * 6.8 / 836))


def light_rule(column, x):
    t = arrive(x) + .05
    q = 16 - t
    return f"""@keyframes wake{column}{{
0%,{pct(t-.23)}{{opacity:.03}}{pct(t+.13)}{{opacity:1}}{pct(t+.62)}{{opacity:.49}}
{pct(q-.25)}{{opacity:.5}}{pct(q)}{{opacity:1}}{pct(q+.45)},100%{{opacity:.03}}}}
#map .lit{column}{{animation:wake{column} var(--period) ease-in-out infinite}}
@keyframes node{column}{{
0%,{pct(t-.28)}{{opacity:.24}}{pct(t+.09)}{{opacity:1}}
{pct(q+.15)}{{opacity:1}}{pct(q+.69)},100%{{opacity:.24}}}}
#map .on{column}{{animation:node{column} var(--period) ease-in-out infinite}}"""


def constellation(active):
    # Show every active day. Select spaced highlights so busy weeks stay legible.
    major = []
    for p in sorted(active, key=lambda p: -active[p][1]):
        if all(dist(p, q) >= 33 for q in major):
            major.append(p)
    # A short spanning forest keeps isolated dates separate and avoids long lines.
    groups = {p: p for p in major}
    edges = []
    for distance, a, b in sorted((dist(a, b), a, b) for a in major for b in major if a < b):
        if distance > 144:
            break
        if groups[a] != groups[b]:
            edges.append((a, b))
            old, new = groups[b], groups[a]
            groups = {p: new if g == old else g for p, g in groups.items()}
    return major, edges


def starlight(x, y, column, count, level, ring):
    radius = (8.5 if level < 4 else 9.6)
    tag = f'<g transform="translate({x} {y})"><g class="on{column}" style="--delay:-{(column*7+y)%31/10}s;--rate:{1.2+count%12/10:.1f}s">'
    if ring:
        tag += f'<circle class="aura" r="18" fill="url(#frost)"/><circle r="{radius}" fill="#38264c" fill-opacity=".32" stroke="#e2d5ff" opacity=".82"/>'
    size = (3.7 + level*.95) if ring else 1.5 + level*.63
    return tag + (
        f'<circle class="aura" r="{size*2.4:.2f}" fill="url(#sparkle)"/>'
        f'<circle r="{size*.37:.2f}" fill="white"/>'
        f'<g class="frost"><path transform="scale({size:.2f})" fill="#f5eaff" d="{SPARK}"/></g></g></g>'
    )


def render(days):
    first, last = days[0][0], days[-1][0]
    sunday = first - timedelta(days=(first.weekday() + 1) % 7)
    final_week = (last - sunday).days // 7
    step = 900 / final_week
    total = sum(count for _, count, _ in days)
    cells, stars, css = [], [], []
    active, lit_columns = {}, set()
    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        cells.append(f'<text x="0" y="{72+row*20}">{label}</text>')
    previous = None
    for week in range(final_week + 1):
        month = min(last, sunday + timedelta(days=week*7+6)).month
        if month != previous and week < final_week:
            cells.append(f'<text x="{45+step*week:.2f}" y="24">{MONTHS[month-1]}</text>')
        previous = month

    for dt, count, level in days:
        col, row = divmod((dt - sunday).days, 7)
        x, y = round(53 + col * step, 2), 67 + row * 20
        rect = f'x="{x-7:.2f}" y="{y-7}" width="14" height="14" rx="2.8"'
        cells.append(f'<rect class="cell c{level}" data-date="{dt}" data-count="{count}" {rect}/>')
        if not count:
            continue
        if col not in lit_columns:
            css.append(light_rule(col, x))
            lit_columns.add(col)
        cells.append(f'<g class="lit{col}"><rect {rect} fill="#dcbfff" opacity=".23"/>'
                     f'<circle cx="{x}" cy="{y}" r="{1.1+.56*level:.2f}" fill="#fcf7ff" opacity=".75"/></g>')
        active[x, y] = (col, count, level)

    major, edges = constellation(active)
    for i, ((x1, y1), (x2, y2)) in enumerate(edges):
        t = arrive(x1) + .1
        end = max(arrive(x2) + .15, t + .24)
        path = f"M{x1} {y1}L{x2} {y2}"
        stars.append(f'<path d="{path}" stroke="#ae8cde" opacity=".19"/>'
                     f'<path d="{path}" pathLength="1" class="wire line{i}"/>')
        css.append(f"""@keyframes link{i}{{
0%,{pct(t)}{{stroke-dashoffset:1;opacity:.16}}{pct(end)}{{stroke-dashoffset:0;opacity:.95}}
{pct(min(end+.4,7.98))},{pct(16-end)}{{stroke-dashoffset:0;opacity:.72}}
{pct(16-t+.14)},100%{{stroke-dashoffset:1;opacity:.18}}}}
#map .line{i}{{stroke-dasharray:1;animation:link{i} var(--period) ease-in-out infinite}}""")
    rings = []
    for p in major:
        if all(dist(p, other) >= 52 for other in rings):
            rings.append(p)
    for point, info in active.items():
        stars.append(starlight(*point, *info, point in rings))

    text = (ROOT / "src/scene.svg.in").read_text(encoding="utf-8")
    fields = {"TOTAL": f"{total:,}", "DATES": f"{first} to {last}",
              "DAYS": "\n".join(cells), "STARS": "\n".join(stars), "LIGHTS": "\n".join(css)}
    for key, value in fields.items():
        text = text.replace("{{" + key + "}}", value)
    root = ElementTree.fromstring(text)
    dates = [n for n in root.iter() if "data-count" in n.attrib]
    if len(dates) != len(days) or sum(int(n.attrib["data-count"]) for n in dates) != total:
        raise ValueError("Rendering failed calendar checks")
    print(f"{first} to {last}: {len(days)} dates, {len(active)} active days, {total} contributions")
    return text


if __name__ == "__main__":
    result = render(calendar())
    target = ROOT / "assets/selene.svg"
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(result.encode("utf-8"))
