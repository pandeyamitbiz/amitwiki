"""Public holidays topic: builds wiki pages and data tables from the open-source
`holidays` library (MIT, https://github.com/vacanza/holidays), computed offline.

  python holidays_import.py --years 2027 2028 --sql out.sql     # SQL to load into Neon
  python holidays_import.py --years 2027 2028 --json out.json   # same data as JSON (site fixtures, tests)

Rows are upserted by slug, so the script can run again every year.
"""
import argparse
import datetime as dt
import json
import uuid

import holidays

# US, UK and Europe first (higher ad rates), then other English-speaking markets.
COUNTRIES = {
    "US": ("United States", "united-states"), "GB": ("UK (England and Wales)", "united-kingdom"),
    "IE": ("Ireland", "ireland"), "CA": ("Canada", "canada"), "AU": ("Australia", "australia"),
    "NZ": ("New Zealand", "new-zealand"), "DE": ("Germany", "germany"), "FR": ("France", "france"),
    "ES": ("Spain", "spain"), "IT": ("Italy", "italy"), "NL": ("Netherlands", "netherlands"),
    "BE": ("Belgium", "belgium"), "AT": ("Austria", "austria"), "CH": ("Switzerland", "switzerland"),
    "SE": ("Sweden", "sweden"), "NO": ("Norway", "norway"), "DK": ("Denmark", "denmark"),
    "FI": ("Finland", "finland"), "PT": ("Portugal", "portugal"), "PL": ("Poland", "poland"),
}
SUBDIV = {"GB": "ENG"}  # national lists leave out England's bank holidays such as Easter Monday
NS = uuid.UUID("6f0c1c1e-2a8e-4f7e-9a51-1e0b8c7d0a11")  # stable ids, so re-runs update rows


def sid(*parts) -> str:
    return str(uuid.uuid5(NS, "/".join(map(str, parts))))


def national_holidays(cc: str, year: int) -> list[tuple[dt.date, str]]:
    h = holidays.country_holidays(cc, subdiv=SUBDIV.get(cc), years=year, language="en_US")
    return sorted((d, n) for d, n in h.items() if d.year == year)


def is_off(d: dt.date, hol: set[dt.date]) -> bool:
    return d.weekday() >= 5 or d in hol


def long_weekends(year: int, hol: set[dt.date]) -> list[dict]:
    """Runs of 3+ days off that include at least one public holiday, with no leave taken."""
    out, d, end = [], dt.date(year, 1, 1), dt.date(year, 12, 31)
    while d <= end:
        if is_off(d, hol):
            start = d
            while d + dt.timedelta(1) <= end and is_off(d + dt.timedelta(1), hol):
                d += dt.timedelta(1)
            length = (d - start).days + 1
            if length >= 3 and any(start + dt.timedelta(i) in hol for i in range(length)):
                out.append({"start": start.isoformat(), "end": d.isoformat(), "days": length})
        d += dt.timedelta(1)
    return out


def best_breaks(year: int, hol: set[dt.date], leave: int, top: int = 5) -> list[dict]:
    """Longest breaks you can make with at most `leave` days of leave, best value first.
    A break starts in `year`. It may run up to 14 days into the next one, if `hol` has that year's holidays too.
    The site and the app run the same logic so the answers match."""
    last = dt.date(year + 1, 1, 14) if any(d.year == year + 1 for d in hol) else dt.date(year, 12, 31)
    days = [dt.date(year, 1, 1) + dt.timedelta(i) for i in range((last - dt.date(year, 1, 1)).days + 1)]
    cands = []
    for i, s in enumerate(days):
        if s.year > year:
            break
        if i > 0 and is_off(days[i - 1], hol):
            continue  # a break starts on the first day off or leave day
        used, j, taken = 0, i, []
        while j < len(days):
            if not is_off(days[j], hol):
                if used == leave:
                    break
                used += 1
                taken.append(days[j].isoformat())
            j += 1
        length = j - i
        if length >= 3 and used > 0 and any(days[k] in hol for k in range(i, j)):
            cands.append({"start": days[i].isoformat(), "end": days[j - 1].isoformat(),
                          "days": length, "leave": used, "leave_days": taken})
    cands.sort(key=lambda c: (-c["days"], c["leave"], c["start"]))
    chosen: list[dict] = []
    for c in cands:  # keep non-overlapping breaks
        if all(c["end"] < x["start"] or c["start"] > x["end"] for x in chosen):
            chosen.append(c)
        if len(chosen) == top:
            break
    return chosen


def build(years: list[int]) -> dict:
    topic_id = sid("topic", "public-holidays")
    type_id = sid("type", "country-holidays")
    out = {
        "topic": {"id": topic_id, "slug": "public-holidays", "name": "Public holidays",
                  "intro_md": "Every public holiday, long weekend and bridge day, country by country, "
                              "computed from the open-source holidays library and checked each year.",
                  "seo": {"title": "Public holidays and long weekends by country",
                          "description": "Public holidays, long weekends and the best days to take off, for the US, UK, Ireland and Europe."}},
        "entity_type": {"id": type_id, "slug": "country-holidays", "name": "Country holidays",
                        "fields_schema": {"properties": {
                            "country_code": {"title": "Country code"},
                            "holidays_count": {"title": f"Public holidays in {years[0]}"},
                            "weekday_holidays": {"title": "Weekdays off"},
                            "long_weekends": {"title": "Long weekends"}}}},
        "entities": [], "datasets": [],
    }
    for cc, (name, slug) in COUNTRIES.items():
        y0 = years[0]
        hol0 = national_holidays(cc, y0)
        set0 = {d for d, _ in hol0}
        lw = long_weekends(y0, set0)
        both = set0 | {d for d, _ in national_holidays(cc, y0 + 1)}
        b1, b4 = best_breaks(y0, both, 1, 3), best_breaks(y0, both, 4, 3)
        named = [n for _, n in hol0 if "observed" not in n.lower() and "substitute" not in n.lower()]
        weekday_off = sum(1 for d in set0 if d.weekday() < 5)
        lines = [f"{name} has **{len(named)} national public holidays in {y0}**, "
                 f"which give **{weekday_off} weekdays off**, counting holidays moved off a weekend, "
                 f"and **{len(lw)} long weekends** without taking any leave.", ""]
        if b1:
            c = b1[0]
            lines.append(f"The best single day to book off is {fmt(c['leave_days'][0])}: it gives you "
                         f"{c['days']} days off in a row, {fmt(c['start'])} to {fmt(c['end'])}.")
        if b4:
            c = b4[0]
            lines.append(f"With {c['leave']} days of leave ({', '.join(fmt(x) for x in c['leave_days'])}), "
                         f"you get {c['days']} days off, {fmt(c['start'])} to {fmt(c['end'])}.")
        lines += ["", "Regional holidays (for example in one state or province) are not included here."]
        eid = sid("entity", cc)
        out["entities"].append({
            "id": eid, "slug": slug, "name": f"{name} public holidays",
            "summary": f"All {len(named)} public holidays in {name} for {y0}, plus long weekends and the best days to take off.",
            "facts": {"country_code": cc, "holidays_count": len(named),
                      "weekday_holidays": weekday_off,
                      "long_weekends": len(lw)},
            "body_md": "\n".join(lines),
            "sources": [{"title": "holidays library (open source)", "url": "https://github.com/vacanza/holidays"}],
            "seo": {"title": f"{name} public holidays {y0}: dates, long weekends and bridge days",
                    "description": f"All {name} public holidays for {y0}, which fall on weekdays, every long weekend and the best days to book off."},
        })
        for y in years:
            hs = national_holidays(cc, y)
            out["datasets"].append({
                "id": sid("dataset", cc, y), "slug": f"holidays-{cc.lower()}-{y}", "entity_id": eid,
                "name": f"Public holidays in {y}", "columns": ["date", "day", "holiday"],
                "licence": "MIT (holidays library)", "source_url": "https://github.com/vacanza/holidays",
                "rows": {d.isoformat(): {"date": d.isoformat(), "day": d.strftime("%A"), "holiday": n} for d, n in hs},
            })
    return out


def fmt(iso: str) -> str:
    d = dt.date.fromisoformat(iso)
    return f"{d.strftime('%a')} {d.day} {d.strftime('%b')}"


def q(v) -> str:
    if v is None:
        return "null"
    if isinstance(v, (dict, list)):
        v = json.dumps(v, ensure_ascii=False)
    return "'" + str(v).replace("'", "''") + "'"


def to_sql(d: dict) -> list[str]:
    t, et = d["topic"], d["entity_type"]
    s = [f"insert into topics (id, slug, name, intro_md, seo) values ({q(t['id'])},{q(t['slug'])},{q(t['name'])},{q(t['intro_md'])},{q(t['seo'])}) "
         "on conflict (slug) do update set name = excluded.name, intro_md = excluded.intro_md, seo = excluded.seo, updated_at = now()",
         f"insert into entity_types (id, slug, name, fields_schema) values ({q(et['id'])},{q(et['slug'])},{q(et['name'])},{q(et['fields_schema'])}) "
         "on conflict (slug) do update set fields_schema = excluded.fields_schema"]
    for e in d["entities"]:
        s.append(
            "insert into entities (id, type_id, topic_id, slug, name, summary, facts, body_md, sources, seo, status, published_at) values "
            f"({q(e['id'])},(select id from entity_types where slug='country-holidays'),(select id from topics where slug='public-holidays'),"
            f"{q(e['slug'])},{q(e['name'])},{q(e['summary'])},{q(e['facts'])},{q(e['body_md'])},{q(e['sources'])},{q(e['seo'])},'published',now()) "
            "on conflict (topic_id, slug, locale) do update set name = excluded.name, summary = excluded.summary, facts = excluded.facts, "
            "body_md = excluded.body_md, sources = excluded.sources, seo = excluded.seo, version = entities.version + 1, updated_at = now()")
    for ds in d["datasets"]:
        s.append(
            "insert into datasets (id, slug, name, topic_id, entity_id, columns, source_url, licence, refreshed_at) values "
            f"({q(ds['id'])},{q(ds['slug'])},{q(ds['name'])},(select id from topics where slug='public-holidays'),{q(ds['entity_id'])},"
            f"{q(ds['columns'])},{q(ds['source_url'])},{q(ds['licence'])},now()) "
            "on conflict (slug) do update set columns = excluded.columns, refreshed_at = now()")
        vals = ",".join(f"((select id from datasets where slug={q(ds['slug'])}),{q(k)},{q(v)})" for k, v in ds["rows"].items())
        s.append(f"insert into dataset_rows (dataset_id, row_key, data) values {vals} "
                 "on conflict (dataset_id, row_key) do update set data = excluded.data, updated_at = now()")
    s.append("insert into apps (slug, name, primary_topic_id, is_hero, status, listing) values ('long-weekends','Long Weekends',"
             "(select id from topics where slug='public-holidays'), true, 'building', "
             + q({"en": {"short": "Turn your leave into the longest breaks of the year.",
                         "full": "Pick your country and how many days of leave you have, and see the longest breaks you can take around public holidays."}})
             + ") on conflict (slug) do nothing")
    s.append("insert into tools (slug, name, app_id, config, status) values ('long-weekend-planner','Long weekend planner',"
             "(select id from apps where slug='long-weekends'), "
             + q({"island": "long-weekend-planner",
                  "summary": "Pick a country, a year and your days of leave. See the longest breaks you can take around public holidays.",
                  "seo_title": "Long weekend planner: the best days to take off work",
                  "about_md": "The planner runs in your browser, using the same public holiday dates as the country pages. "
                              "Regional holidays are not included."})
             + ", 'published') on conflict (slug) do update set config = excluded.config")
    s.append("insert into tool_sources (tool_id, topic_id) select t.id, tp.id from tools t, topics tp "
             "where t.slug='long-weekend-planner' and tp.slug='public-holidays' "
             "and not exists (select 1 from tool_sources x where x.tool_id = t.id and x.topic_id = tp.id)")
    return s


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs="+", type=int, default=[dt.date.today().year + 1])
    ap.add_argument("--sql")
    ap.add_argument("--json")
    ap.add_argument("--database-url", help="write straight to Neon (use a dev branch first)")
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
    print(f"{len(data['entities'])} countries, {len(data['datasets'])} data tables")
