"""Week numbers and working days topic: one wiki page per country with the working days in each month,
and one page per year with every ISO week. Holidays come from the same open-source `holidays` library
as the Public holidays topic. No outside API.

  python workdays_import.py --years 2027 2028 --json out.json | --sql out.sql | --database-url <dev branch URL>
"""
import argparse
import datetime as dt
import json

from holidays_import import COUNTRIES, national_holidays, q, sid

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
# Places where states, provinces, cantons or regions add public holidays of their own.
REGIONAL = {"AU": "states and territories", "CA": "provinces and territories", "CH": "cantons", "DE": "states", "ES": "regions"}
SOURCE = "https://github.com/vacanza/holidays"
DAY = dt.timedelta(1)


def working_days(start: dt.date, end: dt.date, hol: set[dt.date]) -> int:
    """Monday to Friday, not a public holiday, counting both the first and the last day.
    The site and the app run the same logic so the answers match."""
    return sum(1 for i in range((end - start).days + 1)
               if (d := start + DAY * i).weekday() < 5 and d not in hol)


def add_working_days(start: dt.date, n: int, hol: set[dt.date]) -> dt.date:
    """The date n working days after start. Start itself is not counted."""
    d = start
    while n > 0:
        d += DAY
        if d.weekday() < 5 and d not in hol:
            n -= 1
    return d


def months(year: int, hol: set[dt.date]) -> list[dict]:
    out = []
    for m in range(1, 13):
        first = dt.date(year, m, 1)
        last = (dt.date(year, m, 28) + DAY * 4).replace(day=1) - DAY
        weekdays, work = working_days(first, last, set()), working_days(first, last, hol)
        out.append({"month": MONTHS[m - 1], "weekdays": weekdays, "public_holidays": weekdays - work, "working_days": work})
    return out


def iso_weeks(year: int) -> list[dict]:
    d, out = dt.date.fromisocalendar(year, 1, 1), []
    while d.isocalendar().year == year:
        out.append({"week": d.isocalendar().week, "monday": d, "sunday": d + DAY * 6})
        d += DAY * 7
    return out


def long(d: dt.date) -> str:
    return f"{d.strftime('%A')} {d.day} {MONTHS[d.month - 1]} {d.year}"


def names(rows: list[dict]) -> str:
    ms = [r["month"] for r in rows]
    return ms[0] if len(ms) == 1 else ", ".join(ms[:-1]) + " and " + ms[-1]


def build(years: list[int]) -> dict:
    y0 = years[0]
    out = {
        "topic": {"id": sid("topic", "working-days"), "slug": "working-days", "name": "Week numbers and working days",
                  "intro_md": "How many working days there are in each month, country by country, with public holidays taken out, "
                              "and the dates of every ISO week.",
                  "seo": {"title": f"Working days and week numbers {y0} by country",
                          "description": f"Working days per month in {y0} for the US, UK, Ireland, Europe and more, plus every ISO week number with its dates."}},
        "types": {
            "country-working-days": {"id": sid("type", "country-working-days"), "slug": "country-working-days", "name": "Country working days",
                                     "fields_schema": {"properties": {
                                         "country_code": {"title": "Country code"},
                                         "working_days": {"title": f"Working days in {y0}"},
                                         "holidays_on_weekdays": {"title": "Public holidays on weekdays"},
                                         "most": {"title": "Most working days"}, "fewest": {"title": "Fewest working days"}}}},
            "week-numbers": {"id": sid("type", "week-numbers"), "slug": "week-numbers", "name": "Week numbers",
                             "fields_schema": {"properties": {
                                 "weeks": {"title": "ISO weeks"}, "first": {"title": "Week 1 starts"}, "last": {"title": "Last week ends"}}}},
        },
        "entities": [], "datasets": [],
    }
    for cc, (name, slug) in COUNTRIES.items():
        the = f"the {name}" if cc in ("US", "GB", "NL") else name
        eid = sid("workdays", cc)
        for y in years:
            ms = months(y, {d for d, _ in national_holidays(cc, y)})
            total = {"month": f"All of {y}", **{k: sum(r[k] for r in ms) for k in ("weekdays", "public_holidays", "working_days")}}
            if y == y0:
                hi, lo = max(r["working_days"] for r in ms), min(r["working_days"] for r in ms)
                most, fewest = [r for r in ms if r["working_days"] == hi], [r for r in ms if r["working_days"] == lo]
                head = total
            out["datasets"].append({
                "id": sid("workdays", cc, y), "slug": f"workdays-{cc.lower()}-{y}", "entity_id": eid,
                "name": f"Working days per month in {y}", "columns": ["month", "weekdays", "public_holidays", "working_days"],
                "licence": "Computed with the holidays library (MIT)", "source_url": SOURCE,
                "rows": {f"{i:02d}": r for i, r in enumerate([*ms, total], 1)},
            })
        out["entities"].append({
            "id": eid, "type": "country-working-days", "slug": slug, "name": f"Working days in {the}",
            "summary": f"{head['working_days']} working days in {y0}, month by month, with public holidays taken out.",
            "facts": {"country_code": cc, "working_days": head["working_days"], "holidays_on_weekdays": head["public_holidays"],
                      "most": f"{names(most)} ({hi})", "fewest": f"{names(fewest)} ({lo})"},
            "body_md": f"There are **{head['working_days']} working days in {the} in {y0}**: {head['weekdays']} weekdays, "
                       f"minus {head['public_holidays']} public holidays that fall on a weekday.\n\n"
                       f"The most working days in a month is {hi}, in {names(most)}. The fewest is {lo}, in {names(fewest)}.\n\n"
                       "Working days here are Monday to Friday, without national public holidays. Regional holidays, "
                       "company days off and your own leave are not taken out, and not every employer closes on every public holiday."
                       + (f"\n\n**Check your region:** in {name}, {REGIONAL[cc]} set extra public holidays, "
                          "so most people have fewer working days than this national count." if cc in REGIONAL else ""),
            "sources": [{"title": "holidays library (open source)", "url": SOURCE}],
            "seo": {"title": f"Working days in {the} {y0}: how many in each month",
                    "description": f"How many working days are there in {the} in {y0}? {head['working_days']}, with a count for every month and public holidays taken out."},
        })
    for y in years:
        ws = iso_weeks(y)
        first, last, eid = ws[0]["monday"], ws[-1]["sunday"], sid("weeks", y)
        out["entities"].append({
            "id": eid, "type": "week-numbers", "slug": f"week-numbers-{y}", "name": f"Week numbers {y}",
            "summary": f"All {len(ws)} ISO weeks of {y}, with the Monday and Sunday of each.",
            "facts": {"weeks": len(ws), "first": long(first), "last": long(last)},
            "body_md": f"**{y} has {len(ws)} ISO weeks.** Week 1 starts on {long(first)} and week {len(ws)} ends on {long(last)}.\n\n"
                       "ISO weeks run Monday to Sunday, and week 1 is the week with the year's first Thursday. "
                       "So the first days of January can belong to the last week of the year before.\n\n"
                       "This is the numbering used across Europe. Many calendars in the US and Canada start weeks on Sunday "
                       "and count the week with 1 January as week 1, so their numbers can differ.",
            "sources": [{"title": "ISO 8601 date and time format", "url": "https://www.iso.org/iso-8601-date-and-time-format.html"}],
            "seo": {"title": f"Week numbers {y}: every ISO week with dates",
                    "description": f"{y} has {len(ws)} ISO weeks. See the start and end date of every week number in {y}."},
        })
        out["datasets"].append({
            "id": sid("weeks-table", y), "slug": f"week-numbers-{y}", "entity_id": eid,
            "name": f"ISO weeks in {y}", "columns": ["week", "monday", "sunday"],
            "licence": "Computed from the calendar", "source_url": None,
            "rows": {f"{w['week']:02d}": {"week": w["week"], **{k: f"{w[k].day} {w[k].strftime('%b')} {w[k].year}" for k in ("monday", "sunday")}} for w in ws},
        })
    # Holiday dates for the calculator and the app, one row per country and year. The year before is
    # included so that dates around today work before the first page year begins.
    out["datasets"].append({
        "id": sid("workdays-holidays"), "slug": "workdays-holidays", "entity_id": None,
        "name": "Public holidays for working day counts", "columns": ["cc", "country", "year", "holidays"],
        "licence": "MIT (holidays library)", "source_url": SOURCE,
        "rows": {f"{cc}-{y}": {"cc": cc, "country": name, "year": y,
                               "holidays": [[d.isoformat(), n] for d, n in national_holidays(cc, y)]}
                 for cc, (name, _) in COUNTRIES.items() for y in sorted({min(years) - 1, *years})},
    })
    return out


def to_sql(d: dict) -> list[str]:
    from timezones_import import to_sql as tz_sql
    stmts = []
    # The shared writer takes one page type at a time; data tables go last, once every page exists.
    for slug, et in d["types"].items():
        part = {"topic": d["topic"], "entity_type": et, "entities": [e for e in d["entities"] if e["type"] == slug],
                "datasets": d["datasets"] if slug == list(d["types"])[-1] else []}
        stmts += [s.replace("'time-zones'", "'working-days'").replace("'city-time'", q(slug))
                  for s in tz_sql(part) if "into apps" not in s and "into tools" not in s and "into tool_sources" not in s]
    # Each country's working days page and public holidays page point to each other.
    stmts.append("insert into entity_links (from_id, to_id, relation) select a.id, b.id, 'see-also' from entities a "
                 "join entities b on b.slug = a.slug and b.locale = a.locale and b.topic_id <> a.topic_id "
                 "join topics ta on ta.id = a.topic_id join topics tb on tb.id = b.topic_id "
                 "where ta.slug in ('working-days','public-holidays') and tb.slug in ('working-days','public-holidays') "
                 "on conflict do nothing")
    stmts.append("insert into apps (slug, name, primary_topic_id, is_hero, status, listing) values ('work-days','Work Days',"
                 "(select id from topics where slug='working-days'), true, 'building', "
                 + q({"en": {"short": "Count working days, find deadlines and see this week's number.",
                             "full": "Count the working days between two dates, find the date a number of working days from now, and see the week number, with your country's public holidays taken out."}})
                 + ") on conflict (slug) do nothing")
    stmts.append("insert into tools (slug, name, app_id, config, status) values ('working-days-calculator','Working days calculator',"
                 "(select id from apps where slug='work-days'), "
                 + q({"island": "working-days",
                      "summary": "Count the working days between two dates, or find the date a number of working days away, with public holidays taken out.",
                      "seo_title": "Working days calculator: count business days between two dates",
                      "about_md": "Working days are Monday to Friday, without the national public holidays of the country you pick. "
                                  "Regional holidays are not included. Week numbers follow ISO 8601, where weeks start on Monday."})
                 + ", 'published') on conflict (slug) do update set config = excluded.config")
    stmts.append("insert into tool_sources (tool_id, topic_id) select t.id, tp.id from tools t, topics tp "
                 "where t.slug='working-days-calculator' and tp.slug='working-days' "
                 "and not exists (select 1 from tool_sources x where x.tool_id = t.id and x.topic_id = tp.id)")
    return stmts


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs="+", type=int, default=[dt.date.today().year + 1])
    ap.add_argument("--sql")
    ap.add_argument("--json")
    ap.add_argument("--database-url")
    a = ap.parse_args()
    data = build(a.years)
    if a.sql:
        open(a.sql, "w").write(";\n".join(to_sql(data)) + ";\n")
    if a.json:
        json.dump(data, open(a.json, "w"), ensure_ascii=False, indent=1)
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
    print(f"{len(data['entities'])} pages, {len(data['datasets'])} data tables")
