"""Moon phases topic: one wiki page per month with every new moon, first quarter, full moon
and last quarter, in UTC and in New York, London and Sydney time. Phase times from PyEphem
(LGPL, bundled astronomy, accurate to about a minute). No outside API.

  python moon_import.py --year 2027 --json out.json | --sql out.sql | --database-url <dev branch URL>
"""
import argparse
import datetime as dt
import json
from zoneinfo import ZoneInfo

import ephem

from holidays_import import q, sid

PHASES = [("new", "New moon", ephem.next_new_moon), ("first", "First quarter", ephem.next_first_quarter_moon),
          ("full", "Full moon", ephem.next_full_moon), ("last", "Last quarter", ephem.next_last_quarter_moon)]
# Traditional (North American / Old English) full moon names, by month.
NAMES = {1: "Wolf Moon", 2: "Snow Moon", 3: "Worm Moon", 4: "Pink Moon", 5: "Flower Moon", 6: "Strawberry Moon",
         7: "Buck Moon", 8: "Sturgeon Moon", 9: "Corn Moon", 10: "Hunter's Moon", 11: "Beaver Moon", 12: "Cold Moon"}
ZONES = {"utc": "UTC", "new_york": "America/New_York", "london": "Europe/London", "sydney": "Australia/Sydney"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]


def phases(year: int) -> list[dict]:
    """Every principal phase whose UTC time falls in the year, in order."""
    out = []
    for key, label, fn in PHASES:
        d = ephem.Date(f"{year - 1}/12/20")
        while True:
            d = fn(d)
            t = d.datetime().replace(tzinfo=dt.timezone.utc)
            if t.year > year:
                break
            if t.year == year:
                out.append({"phase": key, "label": label, "utc": t})
            d = ephem.Date(d + 1)
    out.sort(key=lambda p: p["utc"])
    # Names: the full moon nearest the September equinox is the Harvest Moon; a second full moon
    # in one calendar month (UTC) is a Blue Moon.
    equinox = ephem.next_autumnal_equinox(f"{year}/1/1").datetime().replace(tzinfo=dt.timezone.utc)
    fulls = [p for p in out if p["phase"] == "full"]
    harvest = min(fulls, key=lambda p: abs(p["utc"] - equinox))
    seen: dict[int, int] = {}
    for p in fulls:
        m = p["utc"].month
        seen[m] = seen.get(m, 0) + 1
        p["name"] = "Blue Moon" if seen[m] == 2 else NAMES[m]
        if p is harvest:
            p["name"] = "Harvest Moon"
    return out


def local(t: dt.datetime, zone: str) -> str:
    lt = t.astimezone(ZoneInfo(zone))
    return f"{lt.strftime('%a')} {lt.day} {lt.strftime('%b')}, {lt.strftime('%H:%M')}"


def build(year: int) -> dict:
    ph = phases(year)
    topic_id, type_id = sid("topic", "moon-phases"), sid("type", "moon-month")
    out = {
        "topic": {"id": topic_id, "slug": "moon-phases", "name": "Moon phases",
                  "intro_md": f"Every new moon, quarter and full moon in {year}, with its traditional name, "
                              "in UTC and in New York, London and Sydney time.",
                  "seo": {"title": f"Moon phases and full moon calendar {year}",
                          "description": f"Full moon, new moon and quarter dates and times for every month of {year}, with full moon names."}},
        "entity_type": {"id": type_id, "slug": "moon-month", "name": "Moon month",
                        "fields_schema": {"properties": {
                            "full_moon": {"title": "Full moon (UTC)"}, "full_moon_name": {"title": "Full moon name"},
                            "new_moon": {"title": "New moon (UTC)"}, "phases": {"title": "Main phases this month"}}}},
        "entities": [], "datasets": [],
    }
    for m in range(1, 13):
        mp = [p for p in ph if p["utc"].month == m]
        fulls = [p for p in mp if p["phase"] == "full"]
        news = [p for p in mp if p["phase"] == "new"]
        slug = f"{MONTHS[m - 1].lower()}-{year}"
        lines = []
        for f in fulls:
            lines.append(f"The **{f['name']}** is full on **{local(f['utc'], 'UTC')} UTC**: "
                         f"{local(f['utc'], ZONES['new_york'])} in New York, {local(f['utc'], ZONES['london'])} in London "
                         f"and {local(f['utc'], ZONES['sydney'])} in Sydney.")
        for n in news:
            lines.append(f"New moon is on {local(n['utc'], 'UTC')} UTC, the darkest nights of the month for stargazing.")
        if any(f["name"] == "Blue Moon" for f in fulls):
            lines.append("This month has two full moons, so the second is a Blue Moon.")
        lines.append("Times are when the phase is exact. The moon looks full for about a day either side.")
        eid = sid("moon-month", year, m)
        out["entities"].append({
            "id": eid, "slug": slug, "name": f"Moon phases {MONTHS[m - 1]} {year}",
            "summary": f"Full moon, new moon and quarter dates and times for {MONTHS[m - 1]} {year}"
                       + (f", including the {fulls[0]['name']}." if fulls else "."),
            "facts": {"full_moon": "; ".join(local(f["utc"], "UTC") for f in fulls) or "none this month",
                      "full_moon_name": ", ".join(f["name"] for f in fulls) or "none",
                      "new_moon": "; ".join(local(n["utc"], "UTC") for n in news) or "none this month",
                      "phases": len(mp)},
            "body_md": "\n\n".join(lines),
            "sources": [{"title": "PyEphem astronomy library", "url": "https://rhodesmill.org/pyephem/"}],
            "seo": {"title": f"Moon phases {MONTHS[m - 1]} {year}: full moon and new moon dates and times",
                    "description": f"When is the full moon in {MONTHS[m - 1]} {year}? Dates and times for every moon phase, with the full moon's name."},
        })
        out["datasets"].append({
            "id": sid("moon", year, m), "slug": f"moon-{slug}", "entity_id": eid,
            "name": f"Moon phases in {MONTHS[m - 1]} {year}", "columns": ["phase", "utc", "new_york", "london", "sydney"],
            "licence": "Computed with PyEphem (LGPL)", "source_url": "https://rhodesmill.org/pyephem/",
            "rows": {p["utc"].isoformat(): {"phase": p.get("name", p["label"]) if p["phase"] == "full" else p["label"],
                                            **{k: local(p["utc"], z) for k, z in ZONES.items()}} for p in mp},
        })
    # Whole years as machine-friendly lists, for the calendar tool and the app. A night's shape is placed
    # between the new moons around it, so the years either side are needed to cover January and December.
    for y in (year - 1, year, year + 1):
        out["datasets"].append({
            "id": sid("moon-all", y), "slug": f"moon-phases-{y}", "entity_id": None,
            "name": f"All moon phases {y}", "columns": ["utc", "phase", "name"],
            "licence": "Computed with PyEphem (LGPL)", "source_url": "https://rhodesmill.org/pyephem/",
            "rows": {p["utc"].isoformat(): {"utc": p["utc"].strftime("%Y-%m-%dT%H:%MZ"), "phase": p["phase"], "name": p.get("name", "")}
                     for p in (ph if y == year else phases(y))},
        })
    return out


def to_sql(d: dict) -> list[str]:
    from timezones_import import to_sql as tz_sql
    stmts = [s.replace("'time-zones'", "'moon-phases'").replace("'city-time'", "'moon-month'")
             for s in tz_sql(d) if "into apps" not in s and "into tools" not in s and "into tool_sources" not in s]
    stmts.append("insert into apps (slug, name, primary_topic_id, is_hero, status, listing) values ('moon-calendar','Moon Calendar',"
                 "(select id from topics where slug='moon-phases'), true, 'building', "
                 + q({"en": {"short": "Tonight's moon, the next full moon and every phase this year.",
                             "full": "See the moon's phase and brightness for any night, the next full and new moon in your own time, and the name of each full moon."}})
                 + ") on conflict (slug) do nothing")
    stmts.append("insert into tools (slug, name, app_id, config, status) values ('moon-phase-calendar','Moon phase calendar',"
                 "(select id from apps where slug='moon-calendar'), "
                 + q({"island": "moon-calendar",
                      "summary": "Pick a month. See the moon's phase every night and the exact times of the main phases in your time zone.",
                      "seo_title": "Moon phase calendar: tonight's moon and every phase this month",
                      "about_md": "Main phase times come from the hub's moon data; the nightly shape and brightness are worked out in your browser."})
                 + ", 'published') on conflict (slug) do update set config = excluded.config")
    stmts.append("insert into tool_sources (tool_id, topic_id) select t.id, tp.id from tools t, topics tp "
                 "where t.slug='moon-phase-calendar' and tp.slug='moon-phases' "
                 "and not exists (select 1 from tool_sources x where x.tool_id = t.id and x.topic_id = tp.id)")
    return stmts


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--year", type=int, default=dt.date.today().year + 1)
    ap.add_argument("--sql")
    ap.add_argument("--json")
    ap.add_argument("--database-url")
    a = ap.parse_args()
    data = build(a.year)
    if a.sql:
        open(a.sql, "w").write(";\n".join(to_sql(data)) + ";\n")
    if a.json:
        json.dump(data, open(a.json, "w"), ensure_ascii=False, indent=1, default=str)
    if a.database_url:
        import asyncio

        import asyncpg

        async def run():
            conn = await asyncpg.connect(a.database_url, statement_cache_size=0)
            async with conn.transaction():
                for stmt in to_sql(data):
                    await conn.execute(stmt)
            await conn.close()
        asyncio.run(run())
    print(f"{len(data['entities'])} months, {len(data['datasets'])} data tables")
