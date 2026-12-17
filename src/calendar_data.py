"""Read GitHub's signed-out contribution grid. No login or repository queries."""

import csv
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.request import Request, urlopen

OWNER = "Selene-Su"
LOCAL = timezone(timedelta(hours=8))
URL = f"https://github.com/users/{OWNER}/contributions"


def request(url):
    req = Request(url, headers={
        "User-Agent": "Selene-Su/profile-calendar",
        "Accept-Language": "en-US",
        "Cache-Control": "no-cache",
    })
    with urlopen(req, timeout=25) as response:
        return response.read().decode("utf-8")


def validate(days, total, *, year=None):
    days = sorted(days)
    if not 365 <= len(days) <= 372:
        raise ValueError("Incomplete calendar")
    if any((b[0] - a[0]).days != 1 for a, b in zip(days, days[1:])):
        raise ValueError("Calendar dates are duplicated or missing")
    if year is not None:
        if days[0][0] != date(year, 1, 1) or days[-1][0] != date(year, 12, 31):
            raise ValueError("Unexpected annual calendar")
    elif not 0 <= (datetime.now(LOCAL).date() - days[-1][0]).days <= 1:
        raise ValueError("Calendar is stale")
    if any(n < 0 or lv not in range(5) or bool(n) != bool(lv) for _, n, lv in days):
        raise ValueError("Invalid daily contribution count or intensity")
    if sum(n for _, n, _ in days) != total:
        raise ValueError("Daily contributions do not add up to the reported total")
    return days


class PublicCalendar(HTMLParser):
    """Keep only dates, numeric counts, and the native color levels."""

    def __init__(self):
        super().__init__()
        self.cells = {}
        self.counts = {}
        self.current = None
        self.total = None

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "td" and "data-date" in attrs:
            self.cells[attrs["id"]] = (date.fromisoformat(attrs["data-date"]), int(attrs["data-level"]))
        elif tag == "tool-tip" and "for" in attrs:
            self.current = attrs["for"]
        elif tag == "h2" and attrs.get("id") == "js-contribution-activity-description":
            self.current = "total"

    def handle_endtag(self, tag):
        if tag in ("h2", "tool-tip"):
            self.current = None

    def handle_data(self, data):
        if not self.current:
            return
        match = re.search(r"\b(No|[0-9,]+)\s+contributions?\b", data, re.IGNORECASE)
        if match:
            value = match.group(1).replace(",", "")
            count = 0 if value.lower() == "no" else int(value)
            if self.current == "total":
                self.total = count
            else:
                self.counts[self.current] = count

    def days(self, year=None):
        return validate([(dt, self.counts[key], level) for key, (dt, level) in self.cells.items()],
                        self.total, year=year)


def fetch(as_of=None):
    grid = PublicCalendar()
    query = f"?tab=overview&to={as_of}" if as_of else "?tab=overview"
    grid.feed(request(URL + query))
    grid.close()
    return grid.days(as_of.year if as_of else None)


def local_window(days, today):
    # Before 08:00 in China the public rolling view ends at yesterday (UTC).
    # The calendar-year view already includes today's real cell.
    if days[-1][0] == today:
        return days
    if days[-1][0] != today - timedelta(days=1):
        raise ValueError("No up-to-date rolling calendar")
    annual = fetch(today)
    day = next(item for item in annual if item[0] == today)
    start = today - timedelta(days=52 * 7 + (today.weekday() + 1) % 7)
    return [row for row in days if row[0] >= start] + [day]


def align_dates(days):
    # GitHub can group the same activity on adjacent dates in the owner and
    # signed-out grids. Keep only pairs observed in both views at setup.
    # New contributions are always taken from the live grid, not the reference.
    by_day = {dt: (count, level) for dt, count, level in days}
    with Path(__file__).with_name("date-alignment.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            a = date.fromisoformat(row["date"])
            b = a + timedelta(days=1)
            if a not in by_day or b not in by_day:
                continue
            public = int(row["visitor_a"]), int(row["visitor_b"])
            profile = int(row["owner_a"]), int(row["owner_b"])
            if sum(public) != sum(profile) or min(*public, *profile) < 1:
                raise ValueError("Date alignment must preserve totals and active days")
            (na, la), (nb, lb) = by_day[a], by_day[b]
            # If GitHub revises or hides activity, do not restore old counts.
            if na < public[0] or nb < public[1]:
                continue
            by_day[a] = (profile[0] + na - public[0], la)
            by_day[b] = (profile[1] + nb - public[1], lb)
    return validate([(dt, *values) for dt, values in by_day.items()], sum(n for _, n, _ in days))


def calendar():
    today = datetime.now(LOCAL).date()
    days = local_window(fetch(), today)
    print("Calendar source: GitHub's public contribution grid")
    return align_dates(days)
