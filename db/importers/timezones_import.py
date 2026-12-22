"""Time zones topic: one wiki page per major city, computed from the IANA time zone
database that ships with Python (zoneinfo, public domain). No outside API.

  python timezones_import.py --year 2027 --sql out.sql
  python timezones_import.py --year 2027 --json out.json
  python timezones_import.py --year 2027 --database-url <dev branch URL>
"""
import argparse
import datetime as dt
import json
from zoneinfo import ZoneInfo

from holidays_import import q, sid

# city slug: (name, country, IANA zone). US, UK and Europe first, then the places they call most.
CITIES = {
    "new-york": ("New York", "United States", "America/New_York"),
    "los-angeles": ("Los Angeles", "United States", "America/Los_Angeles"),
    "chicago": ("Chicago", "United States", "America/Chicago"),
    "denver": ("Denver", "United States", "America/Denver"),
    "phoenix": ("Phoenix", "United States", "America/Phoenix"),
    "houston": ("Houston", "United States", "America/Chicago"),
    "miami": ("Miami", "United States", "America/New_York"),
    "seattle": ("Seattle", "United States", "America/Los_Angeles"),
    "honolulu": ("Honolulu", "United States", "Pacific/Honolulu"),
    "anchorage": ("Anchorage", "United States", "America/Anchorage"),
    "toronto": ("Toronto", "Canada", "America/Toronto"),
    "vancouver": ("Vancouver", "Canada", "America/Vancouver"),
    "mexico-city": ("Mexico City", "Mexico", "America/Mexico_City"),
    "sao-paulo": ("São Paulo", "Brazil", "America/Sao_Paulo"),
    "london": ("London", "United Kingdom", "Europe/London"),
    "dublin": ("Dublin", "Ireland", "Europe/Dublin"),
    "lisbon": ("Lisbon", "Portugal", "Europe/Lisbon"),
    "paris": ("Paris", "France", "Europe/Paris"),
    "berlin": ("Berlin", "Germany", "Europe/Berlin"),
    "madrid": ("Madrid", "Spain", "Europe/Madrid"),
    "rome": ("Rome", "Italy", "Europe/Rome"),
    "amsterdam": ("Amsterdam", "Netherlands", "Europe/Amsterdam"),
    "brussels": ("Brussels", "Belgium", "Europe/Brussels"),
    "zurich": ("Zurich", "Switzerland", "Europe/Zurich"),
    "vienna": ("Vienna", "Austria", "Europe/Vienna"),
    "stockholm": ("Stockholm", "Sweden", "Europe/Stockholm"),
    "oslo": ("Oslo", "Norway", "Europe/Oslo"),
    "copenhagen": ("Copenhagen", "Denmark", "Europe/Copenhagen"),
    "helsinki": ("Helsinki", "Finland", "Europe/Helsinki"),
    "warsaw": ("Warsaw", "Poland", "Europe/Warsaw"),
    "athens": ("Athens", "Greece", "Europe/Athens"),
    "istanbul": ("Istanbul", "Turkey", "Europe/Istanbul"),
    "kyiv": ("Kyiv", "Ukraine", "Europe/Kyiv"),
    "dubai": ("Dubai", "United Arab Emirates", "Asia/Dubai"),
    "riyadh": ("Riyadh", "Saudi Arabia", "Asia/Riyadh"),
    "johannesburg": ("Johannesburg", "South Africa", "Africa/Johannesburg"),
    "lagos": ("Lagos", "Nigeria", "Africa/Lagos"),
    "nairobi": ("Nairobi", "Kenya", "Africa/Nairobi"),
    "cairo": ("Cairo", "Egypt", "Africa/Cairo"),
    "karachi": ("Karachi", "Pakistan", "Asia/Karachi"),
    "mumbai": ("Mumbai", "India", "Asia/Kolkata"),
    "delhi": ("New Delhi", "India", "Asia/Kolkata"),
    "bangalore": ("Bengaluru", "India", "Asia/Kolkata"),
    "dhaka": ("Dhaka", "Bangladesh", "Asia/Dhaka"),
    "bangkok": ("Bangkok", "Thailand", "Asia/Bangkok"),
    "singapore": ("Singapore", "Singapore", "Asia/Singapore"),
    "manila": ("Manila", "Philippines", "Asia/Manila"),
    "hong-kong": ("Hong Kong", "China", "Asia/Hong_Kong"),
    "shanghai": ("Shanghai", "China", "Asia/Shanghai"),
    "tokyo": ("Tokyo", "Japan", "Asia/Tokyo"),
    "seoul": ("Seoul", "South Korea", "Asia/Seoul"),
    "sydney": ("Sydney", "Australia", "Australia/Sydney"),
    "melbourne": ("Melbourne", "Australia", "Australia/Melbourne"),
    "perth": ("Perth", "Australia", "Australia/Perth"),
    "auckland": ("Auckland", "New Zealand", "Pacific/Auckland"),
}
# Cities every page compares against (the busiest call routes for US/UK/EU users).
ANCHORS = ["new-york", "los-angeles", "london", "berlin", "dubai", "mumbai", "singapore", "tokyo", "sydney"]


def offset_h(zone: str, when: dt.datetime) -> float:
    return when.replace(tzinfo=dt.timezone.utc).astimezone(ZoneInfo(zone)).utcoffset().total_seconds() / 3600


def abbr(zone: str, when: dt.datetime) -> str:
    return when.replace(tzinfo=dt.timezone.utc).astimezone(ZoneInfo(zone)).tzname()


def utc_label(h: float) -> str:
    sign = "+" if h >= 0 else "-"
    h = abs(h)
    return f"UTC{sign}{int(h)}" + (f":{int(round((h % 1) * 60)):02d}" if h % 1 else "")


def dst_changes(zone: str, year: int) -> list[tuple[dt.datetime, float, float]]:
    """Moments in the year when the UTC offset changes, found hour by hour (exact to the hour)."""
    out, t = [], dt.datetime(year, 1, 1)
    prev = offset_h(zone, t)
    while t.year == year:
        t += dt.timedelta(hours=1)
        cur = offset_h(zone, t)
        if cur != prev:
            local = (t.replace(tzinfo=dt.timezone.utc)).astimezone(ZoneInfo(zone))
            out.append((local, prev, cur))
            prev = cur
    return out


def fmt_day(d: dt.datetime) -> str:
    return f"{d.strftime('%a')} {d.day} {d.strftime('%b')}"


def diff_label(h: float) -> str:
    if h == 0:
        return "same time"
    hrs = abs(h)
    s = f"{int(hrs)} h" + (f" {int(round((hrs % 1) * 60))} min" if hrs % 1 else "")
    return f"{s} ahead" if h > 0 else f"{s} behind"


def build(year: int) -> dict:
    jan, jul = dt.datetime(year, 1, 15, 12), dt.datetime(year, 7, 15, 12)
    topic_id, type_id = sid("topic", "time-zones"), sid("type", "city-time")
    out = {
        "topic": {"id": topic_id, "slug": "time-zones", "name": "Time zones",
                  "intro_md": "Local time, time zone and daylight saving dates for major cities, and the time difference to the places people call most. "
                              "Computed from the IANA time zone database.",
                  "seo": {"title": "Time zones and time differences by city",
                          "description": "Time zone, UTC offset, daylight saving dates and time differences for major cities worldwide."}},
        "entity_type": {"id": type_id, "slug": "city-time", "name": "City time",
                        "fields_schema": {"properties": {
                            "zone": {"title": "Time zone (IANA)"}, "country": {"title": "Country"},
                            "winter": {"title": f"January {year}"}, "summer": {"title": f"July {year}"},
                            "dst": {"title": f"Clocks change in {year}"}}}},
        "entities": [], "datasets": [],
    }
    for slug, (name, country, zone) in CITIES.items():
        w, s = offset_h(zone, jan), offset_h(zone, jul)
        changes = dst_changes(zone, year)
        if changes:
            dst_text = "; ".join(f"{'forward' if b > a else 'back'} on {fmt_day(t)}" for t, a, b in changes)
        else:
            dst_text = "No daylight saving time"
        lines = [f"{name} uses the **{zone}** time zone: **{abbr(zone, jan)} ({utc_label(w)})** in January"
                 + (f" and **{abbr(zone, jul)} ({utc_label(s)})** in July." if s != w else ", all year round.")]
        if changes:
            lines.append("")
            lines.append(f"In {year} the clocks go " + " and ".join(
                f"{'forward' if b > a else 'back'} one hour on {fmt_day(t)}" for t, a, b in changes) + ".")
        lines += ["", "## Time difference", ""]
        rows = {}
        for other in ANCHORS:
            if other == slug:
                continue
            oname, _, ozone = CITIES[other]
            dw, ds = offset_h(ozone, jan) - w, offset_h(ozone, jul) - s
            rows[other] = {"city": oname, "january": diff_label(dw), "july": diff_label(ds)}
        nine = dt.datetime(year, 1, 15, 9) - dt.timedelta(hours=w)
        ex = [f"{CITIES[o][0]} {(nine + dt.timedelta(hours=offset_h(CITIES[o][2], nine))).strftime('%H:%M')}"
              for o in ANCHORS[:4] if o != slug]
        lines.append(f"When it is 09:00 in {name} in January, it is " + ", ".join(ex) + ".")
        eid = sid("city", slug)
        out["entities"].append({
            "id": eid, "slug": slug, "name": f"Time in {name}",
            "summary": f"{name} time zone, UTC offset, daylight saving dates for {year} and the time difference to major cities.",
            "facts": {"zone": zone, "country": country, "winter": f"{abbr(zone, jan)}, {utc_label(w)}",
                      "summer": f"{abbr(zone, jul)}, {utc_label(s)}", "dst": dst_text},
            "body_md": "\n".join(lines),
            "sources": [{"title": "IANA time zone database", "url": "https://www.iana.org/time-zones"}],
            "seo": {"title": f"Time in {name}: time zone, UTC offset and time difference",
                    "description": f"{name} is on {abbr(zone, jan)} ({utc_label(w)}) in winter. Daylight saving dates for {year} and time differences to New York, London and more."},
        })
        out["datasets"].append({
            "id": sid("tzdiff", slug, year), "slug": f"tz-diff-{slug}-{year}", "entity_id": eid,
            "name": f"Time difference from {name}", "columns": ["city", "january", "july"],
            "licence": "Public domain (IANA tz database)", "source_url": "https://www.iana.org/time-zones",
            "rows": rows,
        })
    # One list of all cities and zones, for the meeting planner and the app.
    out["datasets"].append({
        "id": sid("tzcities", year), "slug": "tz-cities", "entity_id": None,
        "name": "Cities and time zones", "columns": ["slug", "city", "country", "zone"],
        "licence": "Public domain (IANA tz database)", "source_url": "https://www.iana.org/time-zones",
        "rows": {k: {"slug": k, "city": v[0], "country": v[1], "zone": v[2]} for k, v in CITIES.items()},
    })
    return out


def to_sql(d: dict) -> list[str]:
    t, et = d["topic"], d["entity_type"]
    s = [f"insert into topics (id, slug, name, intro_md, seo) values ({q(t['id'])},{q(t['slug'])},{q(t['name'])},{q(t['intro_md'])},{q(t['seo'])}) "
         "on conflict (slug) do update set name = excluded.name, intro_md = excluded.intro_md, seo = excluded.seo, updated_at = now()",
         f"insert into entity_types (id, slug, name, fields_schema) values ({q(et['id'])},{q(et['slug'])},{q(et['name'])},{q(et['fields_schema'])}) "
         "on conflict (slug) do update set fields_schema = excluded.fields_schema"]
    for e in d["entities"]:
        s.append(
            "insert into entities (id, type_id, topic_id, slug, name, summary, facts, body_md, sources, seo, status, published_at) values "
            f"({q(e['id'])},(select id from entity_types where slug='city-time'),(select id from topics where slug='time-zones'),"
            f"{q(e['slug'])},{q(e['name'])},{q(e['summary'])},{q(e['facts'])},{q(e['body_md'])},{q(e['sources'])},{q(e['seo'])},'published',now()) "
            "on conflict (topic_id, slug, locale) do update set name = excluded.name, summary = excluded.summary, facts = excluded.facts, "
            "body_md = excluded.body_md, sources = excluded.sources, seo = excluded.seo, version = entities.version + 1, updated_at = now()")
    for ds in d["datasets"]:
        ent = f"{q(ds['entity_id'])}" if ds["entity_id"] else "null"
        s.append(
            "insert into datasets (id, slug, name, topic_id, entity_id, columns, source_url, licence, refreshed_at) values "
            f"({q(ds['id'])},{q(ds['slug'])},{q(ds['name'])},(select id from topics where slug='time-zones'),{ent},"
            f"{q(ds['columns'])},{q(ds['source_url'])},{q(ds['licence'])},now()) "
            "on conflict (slug) do update set columns = excluded.columns, refreshed_at = now()")
        vals = ",".join(f"((select id from datasets where slug={q(ds['slug'])}),{q(k)},{q(v)})" for k, v in ds["rows"].items())
        s.append(f"insert into dataset_rows (dataset_id, row_key, data) values {vals} "
                 "on conflict (dataset_id, row_key) do update set data = excluded.data, updated_at = now()")
    s.append("insert into apps (slug, name, primary_topic_id, is_hero, status, listing) values ('meeting-time','Meeting Time',"
             "(select id from topics where slug='time-zones'), true, 'building', "
             + q({"en": {"short": "Find a meeting time that works in every city.",
                         "full": "Pick the cities on your call and see the hours when everyone is at work, with daylight saving handled for you."}})
             + ") on conflict (slug) do nothing")
    s.append("insert into tools (slug, name, app_id, config, status) values ('meeting-planner','Meeting planner',"
             "(select id from apps where slug='meeting-time'), "
             + q({"island": "meeting-planner",
                  "summary": "Pick up to four cities and a date. See the hours when everyone is between 9:00 and 17:00.",
                  "seo_title": "Meeting planner: find a time that works across time zones",
                  "about_md": "The planner uses your browser's copy of the IANA time zone database, so daylight saving changes are handled for the date you pick."})
             + ", 'published') on conflict (slug) do update set config = excluded.config")
    s.append("insert into tool_sources (tool_id, topic_id) select t.id, tp.id from tools t, topics tp "
             "where t.slug='meeting-planner' and tp.slug='time-zones' "
             "and not exists (select 1 from tool_sources x where x.tool_id = t.id and x.topic_id = tp.id)")
    return s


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
    print(f"{len(data['entities'])} cities, {len(data['datasets'])} data tables")
