"""Rechecks the figures written in the guides against the hub's own calculators."""
import datetime as dt
import re
from pathlib import Path
from zoneinfo import ZoneInfo

import content_import as c
from holidays_import import best_breaks, long_weekends, national_holidays
from moon_import import phases
from sun_calc import times

PAGES = {p["slug"]: p for p in c.build()}


def table(slug: str, first: str) -> list[list[str]]:
    """Rows of the table whose heading starts with `first`."""
    lines = PAGES[slug]["body"].splitlines()
    i = next(n for n, x in enumerate(lines) if x.startswith(f"| {first} |"))
    rows = []
    for x in lines[i + 2:]:
        if not x.startswith("|"):
            break
        rows.append([v.strip() for v in x.strip("|").split("|")])
    return rows


def off(cc):
    return {d for y in (2027, 2028) for d, _ in national_holidays(cc, y)}


def test_every_page_is_complete():
    assert {"about", "contact", "privacy", "terms"} <= set(PAGES)
    assert sum(p["kind"] == "guide" for p in PAGES.values()) == 6
    for p in PAGES.values():
        assert 50 <= len(p["description"].replace("{{site}}", "The hub")) <= 170, p["slug"]
        assert "\u2014" not in p["body"]
        assert set(re.findall(r"{{(\w+)}}", p["body"])) <= {"site", "developer", "contact"}


def test_links_go_to_pages_that_exist():
    topics = {"public-holidays", "time-zones", "sunrise-sunset", "moon-phases", "working-days", "paper-sizes"}
    known = {f"/{t}" for t in topics} | {"/contact", "/apps", "/working-days/week-numbers-2027",
                                         "/public-holidays/united-states", "/public-holidays/united-kingdom"}
    known |= {f"/tools/{t}" for t in ("long-weekend-planner", "meeting-planner", "golden-hour-calculator",
                                      "moon-phase-calendar", "working-days-calculator", "print-size-calculator")}
    for p in PAGES.values():
        for url in re.findall(r"\]\((/[^)]*)\)", p["body"]):
            assert url in known, (p["slug"], url)


def test_moon_table():
    f = lambda t: f"{t.day} {t:%b}, {t:%H:%M}"
    want = [[p["name"], f(p["utc"]), f(p["utc"].astimezone(ZoneInfo("America/New_York"))),
             f(p["utc"].astimezone(ZoneInfo("Australia/Sydney")))] for p in phases(2027) if p["phase"] == "full"]
    assert table("full-moons-2027", "Name") == want
    full = [p["utc"] for y in range(2026, 2029) for p in phases(y) if p["phase"] == "full"]
    second = [b.date() for a, b in zip(full, full[1:]) if (a.year, a.month) == (b.year, b.month)]
    assert second == [dt.date(2026, 5, 31), dt.date(2028, 12, 31)]


def test_golden_hour_table():
    where = {"Singapore": (1.2897, 103.8501, "Asia/Singapore"), "New York": (40.7143, -74.006, "America/New_York"),
             "London": (51.5085, -0.1257, "Europe/London"), "Oslo": (59.9127, 10.7461, "Europe/Oslo"),
             "Sydney": (-33.8678, 151.2073, "Australia/Sydney")}
    for city, *cells in table("golden-hour-by-latitude", "City"):
        for day, cell in zip((dt.date(2027, 3, 20), dt.date(2027, 6, 21), dt.date(2027, 12, 21)), cells):
            t = times(day, *where[city])
            assert abs((t["golden_low_set"] - t["golden_end_set"]).total_seconds() / 60 - int(cell)) <= 1, (city, day)


def test_new_york_and_london_gap():
    noon = lambda d: dt.datetime(2027, d[0], d[1], 12, tzinfo=dt.timezone.utc)
    gap = lambda d: (noon(d).astimezone(ZoneInfo("Europe/London")).utcoffset()
                     - noon(d).astimezone(ZoneInfo("America/New_York")).utcoffset()).total_seconds() / 3600
    assert [gap(d) for d in ((3, 13), (3, 14), (3, 27), (3, 28), (10, 30), (10, 31), (11, 6), (11, 7))] == [5, 4, 4, 5, 5, 4, 4, 5]


def test_long_weekends():
    assert {cc: len(long_weekends(2027, off(cc))) for cc in ("US", "GB", "IE", "DE")} == {"US": 9, "GB": 6, "IE": 7, "DE": 3}
    best = lambda cc, n, top=1: [(b["start"], b["end"], b["days"]) for b in best_breaks(2027, off(cc), n, top)]
    assert best("US", 4) == [("2027-12-24", "2028-01-02", 10)] and best("US", 8) == [("2027-12-18", "2028-01-02", 16)]
    assert best("GB", 3) == [("2027-12-25", "2028-01-03", 10)]
    assert best("GB", 4, 2) == [("2027-12-24", "2028-01-03", 11), ("2027-03-20", "2027-03-29", 10)]
    assert best("GB", 8, 2) == [("2027-12-18", "2028-01-03", 17), ("2027-03-20", "2027-04-04", 16)]
    assert best("DE", 4)[0][2] == best("AU", 4)[0][2] == 10 and best("DE", 8)[0][2] == 16
    assert best("CA", 4, 3)[0] == ("2027-12-25", "2028-01-03", 10) and ("2027-06-26", "2027-07-04", 9) in best("CA", 4, 3)
    assert best("IE", 8)[0][2] == 14 and ("2027-03-13", "2027-03-21", 9) in best("IE", 4, 5)


def test_week_numbers():
    us = lambda d: (d - dt.timedelta((d.weekday() + 1) % 7) - (dt.date(d.year, 1, 1) - dt.timedelta((dt.date(d.year, 1, 1).weekday() + 1) % 7))).days // 7 + 1
    assert (dt.date(2027, 5, 17).isocalendar()[:2], us(dt.date(2027, 5, 17))) == ((2027, 20), 21)
    assert (dt.date(2027, 1, 1).isocalendar()[:2], us(dt.date(2027, 1, 1))) == ((2026, 53), 1)
    for n in range(4, 365):
        d = dt.date(2027, 1, 1) + dt.timedelta(n - 1)
        assert d.weekday() == 6 or us(d) == d.isocalendar()[1] + 1
    assert [y for y in range(2026, 2034) if dt.date(y, 12, 28).isocalendar()[1] == 53] == [2026, 2032]


def test_sql_leaves_edited_pages_alone():
    sql = c.to_sql(c.build())
    assert sum("where pages.version = 1" in s for s in sql) == len(PAGES)
    gradle = (Path(__file__).parents[2] / "flutter/apps/work_days/android/app/build.gradle.kts").read_text()
    assert "com.ameetpandey.work_days" in gradle and any("com.ameetpandey.work_days" in s for s in sql)
