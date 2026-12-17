"""Read the public GitHub contribution calendar. No personal token is needed."""

from datetime import date, datetime, timezone
from html.parser import HTMLParser
import json
import os
import re
from urllib.request import Request, urlopen

OWNER = "Selene-Su"
LEVELS = ("NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE")
QUERY = """
query Calendar($owner: String!) {
  user(login: $owner) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount contributionLevel } }
      }
    }
  }
}
"""


def request(url, data=None, headers=None):
    extra = {"User-Agent": "Selene-Su/profile-calendar", "Accept-Language": "en-US"}
    req = Request(url, data=data, headers={**extra, **(headers or {})})
    with urlopen(req, timeout=25) as response:
        return response.read().decode("utf-8")


def validate(days, total):
    days = sorted(days)
    if not 365 <= len(days) <= 372:
        raise ValueError("Incomplete calendar")
    if any((b[0] - a[0]).days != 1 for a, b in zip(days, days[1:])):
        raise ValueError("Calendar dates are duplicated or missing")
    today = datetime.now(timezone.utc).date()
    if not -1 <= (today - days[-1][0]).days <= 1:
        raise ValueError("Calendar is stale")
    if any(n < 0 or lv not in range(5) or bool(n) != bool(lv) for _, n, lv in days):
        raise ValueError("Invalid daily contribution count or intensity")
    if sum(n for _, n, _ in days) != total:
        raise ValueError("Daily contributions do not add up to the reported total")
    return days


def graphql_calendar(token):
    payload = json.dumps({"query": QUERY, "variables": {"owner": OWNER}}).encode()
    result = json.loads(request("https://api.github.com/graphql", payload, {
        "Authorization": f"Bearer {token}", "Content-Type": "application/json"
    }))
    if result.get("errors"):
        raise ValueError("GitHub could not return a complete contribution calendar")
    graph = result["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [
        (date.fromisoformat(d["date"]), d["contributionCount"], LEVELS.index(d["contributionLevel"]))
        for week in graph["weeks"] for d in week["contributionDays"]
    ]
    return validate(days, graph["totalContributions"])


class PublicCalendar(HTMLParser):
    """GitHub's signed-out calendar is also available without a GraphQL token."""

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

    def days(self):
        return validate([(dt, self.counts[key], level) for key, (dt, level) in self.cells.items()], self.total)


def calendar():
    # Only use the repository's ephemeral GitHub Actions token, never a developer's login.
    token = os.getenv("ACTIONS_CALENDAR_TOKEN")
    if token and os.getenv("GITHUB_ACTIONS") == "true":
        try:
            data = graphql_calendar(token)
            print("Calendar source: GitHub GraphQL")
            return data
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print(f"GraphQL unavailable ({type(exc).__name__}), trying the public calendar.")
    parser = PublicCalendar()
    parser.feed(request(f"https://github.com/users/{OWNER}/contributions"))
    parser.close()
    data = parser.days()
    print("Calendar source: public github.com calendar")
    return data
