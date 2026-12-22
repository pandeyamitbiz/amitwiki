"""Sunrise and sunset topic: one wiki page per city with sunrise, sunset, day length and
golden hour through the year. Sun times from sun_calc.py (standard solar formulas, the same
maths as the site tool and the app); city coordinates from GeoNames (CC BY 4.0) through
geonamescache. No outside API.

  python sun_import.py --year 2027 --json out.json | --sql out.sql | --database-url <dev branch URL>
"""
import argparse
import datetime as dt
import json

import geonamescache

from holidays_import import q, sid
from sun_calc import times
from timezones_import import CITIES

COUNTRY_CODES = {
    "United States": "US", "Canada": "CA", "Mexico": "MX", "Brazil": "BR", "United Kingdom": "GB", "Ireland": "IE",
    "Portugal": "PT", "France": "FR", "Germany": "DE", "Spain": "ES", "Italy": "IT", "Netherlands": "NL",
    "Belgium": "BE", "Switzerland": "CH", "Austria": "AT", "Sweden": "SE", "Norway": "NO", "Denmark": "DK",
    "Finland": "FI", "Poland": "PL", "Greece": "GR", "Turkey": "TR", "Ukraine": "UA", "United Arab Emirates": "AE",
    "Saudi Arabia": "SA", "South Africa": "ZA", "Nigeria": "NG", "Kenya": "KE", "Egypt": "EG", "Pakistan": "PK",
    "India": "IN", "Bangladesh": "BD", "Thailand": "TH", "Singapore": "SG", "Philippines": "PH", "China": "CN",
    "Japan": "JP", "South Korea": "KR", "Australia": "AU", "New Zealand": "NZ",
}
# GeoNames spells a few cities differently from our page names.
GEONAMES_NAME = {"New Delhi": "New Delhi", "Bengaluru": "Bengaluru", "Kyiv": "Kyiv", "São Paulo": "São Paulo",
                 "Hong Kong": "Hong Kong", "Mexico City": "Mexico City"}


def coordinates() -> dict[str, tuple[float, float, int]]:
    gc = geonamescache.GeonamesCache()
    cities = list(gc.get_cities().values())
    out = {}
    for slug, (name, country, zone) in CITIES.items():
        cc = {"hong-kong": "HK"}.get(slug, COUNTRY_CODES[country])
        want = GEONAMES_NAME.get(name, name).lower()
        hits = [c for c in cities if c["countrycode"] == cc and
                (c["name"].lower() == want or want in [a.lower() for a in c.get("alternatenames", [])])]
        if not hits:
            raise LookupError(f"no GeoNames match for {name}, {cc}")
        best = max(hits, key=lambda c: c["population"])  # the big city, not a namesake district
        out[slug] = (round(best["latitude"], 4), round(best["longitude"], 4), best["population"])
    return out


def hm(t: dt.datetime | None) -> str:
    return t.strftime("%H:%M") if t else "none"


def length(a: dt.datetime, b: dt.datetime) -> str:
    m = round((b - a).total_seconds() / 60)
    return f"{m // 60} h {m % 60:02d} min"


def build(year: int) -> dict:
    coords = coordinates()
    topic_id, type_id = sid("topic", "sunrise-sunset"), sid("type", "city-sun")
    out = {
        "topic": {"id": topic_id, "slug": "sunrise-sunset", "name": "Sunrise and sunset",
                  "intro_md": "Sunrise, sunset, day length and golden hour through the year for major cities, "
                              "computed from each city's coordinates.",
                  "seo": {"title": "Sunrise and sunset times by city",
                          "description": "Sunrise, sunset, day length and golden hour times through the year for major cities."}},
        "entity_type": {"id": type_id, "slug": "city-sun", "name": "City sun times",
                        "fields_schema": {"properties": {
                            "coordinates": {"title": "Coordinates"}, "zone": {"title": "Time zone"},
                            "longest_day": {"title": f"Longest day {year}"}, "shortest_day": {"title": f"Shortest day {year}"}}}},
        "entities": [], "datasets": [],
    }
    for slug, (name, country, zone) in CITIES.items():
        lat, lon, _ = coords[slug]
        days = []
        d = dt.date(year, 1, 1)
        while d.year == year:
            t = times(d, lat, lon, zone)
            days.append((d, t["sunrise_rise"], t["sunrise_set"]))
            d += dt.timedelta(1)
        longest = max(days, key=lambda x: x[2] - x[1])
        shortest = min(days, key=lambda x: x[2] - x[1])
        rows = {}
        for month in range(1, 13):
            for day in (1, 15):
                dd = dt.date(year, month, day)
                t = times(dd, lat, lon, zone)
                up, down = t["sunrise_rise"], t["sunrise_set"]
                gh = (f"{hm(t['golden_end_set'])} to {hm(t['golden_low_set'])}" if t["golden_low_set"]
                      else f"from {hm(t['golden_end_set'])}, lasts all night")  # far north in midsummer
                rows[dd.isoformat()] = {"date": dd.strftime("%-d %b"), "sunrise": hm(up), "sunset": hm(down),
                                        "day_length": length(up, down), "golden_hour": gh}
        ld, sd = longest, shortest
        body = [f"{name} gets its longest day on **{ld[0].strftime('%-d %B')}**, with {length(ld[1], ld[2])} of daylight "
                f"(sunrise {hm(ld[1])}, sunset {hm(ld[2])}), and its shortest on **{sd[0].strftime('%-d %B')}**, "
                f"with {length(sd[1], sd[2])} (sunrise {hm(sd[1])}, sunset {hm(sd[2])}).", "",
                "Times are local, include daylight saving where it applies, and are for sea level at the city centre. "
                "Golden hour here is the evening window when the sun is between 6° above and 4° below the horizon."]
        eid = sid("sun-city", slug)
        out["entities"].append({
            "id": eid, "slug": slug, "name": f"Sunrise and sunset in {name}",
            "summary": f"Sunrise, sunset, day length and golden hour in {name} through {year}.",
            "facts": {"coordinates": f"{lat}, {lon}", "zone": zone,
                      "longest_day": f"{ld[0].strftime('%-d %b')}, {length(ld[1], ld[2])}",
                      "shortest_day": f"{sd[0].strftime('%-d %b')}, {length(sd[1], sd[2])}"},
            "body_md": "\n".join(body),
            "sources": [{"title": "GeoNames (city coordinates)", "url": "https://www.geonames.org"},
                        {"title": "NOAA solar calculation method", "url": "https://gml.noaa.gov/grad/solcalc/calcdetails.html"}],
            "seo": {"title": f"Sunrise and sunset in {name} {year}: times, day length and golden hour",
                    "description": f"Sunrise and sunset times in {name} for every month of {year}, with day length and evening golden hour."},
        })
        out["datasets"].append({
            "id": sid("sun", slug, year), "slug": f"sun-{slug}-{year}", "entity_id": eid,
            "name": f"Sun times in {year}", "columns": ["date", "sunrise", "sunset", "day_length", "golden_hour"],
            "licence": "Computed; coordinates from GeoNames (CC BY 4.0)",
            "source_url": "https://www.geonames.org", "rows": rows,
        })
    out["datasets"].append({
        "id": sid("suncities", year), "slug": "sun-cities", "entity_id": None,
        "name": "Cities with coordinates", "columns": ["slug", "city", "zone", "lat", "lon"],
        "licence": "GeoNames (CC BY 4.0)", "source_url": "https://www.geonames.org",
        "rows": {k: {"slug": k, "city": v[0], "zone": v[2], "lat": coords[k][0], "lon": coords[k][1]} for k, v in CITIES.items()},
    })
    return out


def to_sql(d: dict) -> list[str]:
    from timezones_import import to_sql as tz_sql
    stmts = tz_sql({**d, "entities": d["entities"], "datasets": d["datasets"]})
    # reuse the time zones writer, pointed at this topic and type, without its app rows
    stmts = [s.replace("'time-zones'", "'sunrise-sunset'").replace("'city-time'", "'city-sun'")
             for s in stmts if "into apps" not in s and "into tools" not in s and "into tool_sources" not in s]
    stmts.append("insert into apps (slug, name, primary_topic_id, is_hero, status, listing) values ('golden-hour','Golden Hour',"
                 "(select id from topics where slug='sunrise-sunset'), true, 'building', "
                 + q({"en": {"short": "Golden hour, blue hour, sunrise and sunset wherever you shoot.",
                             "full": "Plan photos and walks around the light: golden hour, blue hour, sunrise and sunset for any city and date."}})
                 + ") on conflict (slug) do nothing")
    stmts.append("insert into tools (slug, name, app_id, config, status) values ('golden-hour-calculator','Golden hour calculator',"
                 "(select id from apps where slug='golden-hour'), "
                 + q({"island": "golden-hour",
                      "summary": "Pick a city and a date. See sunrise, sunset, golden hour and blue hour.",
                      "seo_title": "Golden hour calculator: golden and blue hour times for any date",
                      "about_md": "Times are worked out in your browser from the city's coordinates with the standard solar position formulas. "
                                  "Golden hour is when the sun is between 6° above and 4° below the horizon; blue hour between 4° and 6° below."})
                 + ", 'published') on conflict (slug) do update set config = excluded.config")
    stmts.append("insert into tool_sources (tool_id, topic_id) select t.id, tp.id from tools t, topics tp "
                 "where t.slug='golden-hour-calculator' and tp.slug='sunrise-sunset' "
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
