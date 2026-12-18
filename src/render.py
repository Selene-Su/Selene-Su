"""Render the Selene profile as a self-contained animated SVG, using only Python's stdlib."""

from datetime import datetime, timedelta
from math import dist
from pathlib import Path
import re
from xml.etree import ElementTree

from calendar_data import LOCAL, calendar
from moon import moon_strip
from motion import motion, pct

ROOT = Path(__file__).resolve().parents[1]
# The original scene is the dark master. Remap SVG colors only, never the
# pixel art or the motion timeline. Both variants use a single calendar read.
DAYLIGHT = {
    # Paper, name, research line and dividers
    "#0d1117": "none", "#0e1117": "#ffffff", "#292d36": "none",
    "#f1f0f7": "#222236", "#b5b9c8": "#555c70", "#aa97c7": "#80669f",
    "#262a33": "#e1e3eb", "#acb2c1": "#51596b", "#f0f0f7": "#202335",
    "#949baa": "#636a7e", "#99a0ac": "#5e6577",
    # The light and shadow sides of the seven moons
    "#20232c": "#505672", "#454754": "#9699b4",
    "#f9f9ff": "#f5f4fc", "#a1a7ba": "#b2b5ce",
    "#100d1c": "#323453", "#393c58": "#575777",
    # Calendar and matching legend, from empty to busiest
    "#1a1e26": "#eff0f5", "#493568": "#d5c7ef", "#76539f": "#ac91d9",
    "#9b73d0": "#8765bf", "#bd96f6": "#593795", "#b9c4db": "#6e6585",
    # Keep the star cores bright against dark violet lines and rings
    "#d4c0ff": "#6844a5", "#ae8cde": "#9d82c9", "#38264c": "#6d4aae",
    "#e2d5ff": "#7953b5", "#dcbfff": "#a584e7", "#f5eaff": "#ffffff",
    "#dac7ff": "#f1eaff", "#c089ff": "#a579e5", "#a461fe": "#7744be",
    "#d6b5ff": "#b893f7", "#af73ff": "#885cca",
    "#c8b4ff": "#8275b3", "#dccafc": "#9275c0",
    "#bcabef": "#ac98d2", "#b998fb": "#c6b6e4", "#ad92fb": "#bda5e8",
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
SPARK = "M0-1.15C.12-.24.18-.11 1 0 .18.11.12.24 0 1.15-.12.24-.18.11-1 0-.18-.11-.12-.24 0-1.15Z"


def arrive(x):
    # Times are on the base lap. motion.pct accounts for both extra pauses.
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


def render(days, when):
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
    fields = {**motion(), "MOONS": moon_strip(when.astimezone(LOCAL)),
              "TOTAL": f"{total:,}", "DATES": f"{first} to {last}",
              "DAYS": "\n".join(cells), "STARS": "\n".join(stars), "LIGHTS": "\n".join(css)}
    for key, value in fields.items():
        text = text.replace("{{" + key + "}}", value)
    root = ElementTree.fromstring(text)
    dates = [n for n in root.iter() if "data-count" in n.attrib]
    if len(dates) != len(days) or sum(int(n.attrib["data-count"]) for n in dates) != total:
        raise ValueError("Rendering failed calendar checks")
    print(f"{first} to {last}: {len(days)} dates, {len(active)} active days, {total} contributions")
    return text


def daylight(scene):
    return re.sub(r"#[0-9a-f]{6}\b", lambda m: DAYLIGHT.get(m[0], m[0]), scene)


if __name__ == "__main__":
    dark = render(calendar(), datetime.now(LOCAL))
    light = daylight(dark)
    ElementTree.fromstring(light)
    target = ROOT / "assets"
    target.mkdir(exist_ok=True)
    (target / "selene.svg").write_bytes(dark.encode("utf-8"))
    (target / "selene-light.svg").write_bytes(light.encode("utf-8"))
