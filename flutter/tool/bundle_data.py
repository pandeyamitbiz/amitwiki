"""Writes each app's starter data into its assets/hub folder, so the app works on first launch and offline.
Same file layout as api/app/publish.py; files downloaded from the CDN later take over. Run it again after
changing an importer, and once a year:

  pip install holidays geonamescache ephem
  python flutter/tool/bundle_data.py --years 2027 2028 2026

The first year is the one the facts are about. Put the running year last, so the apps also work until 1 January.
"""
import argparse
import datetime as dt
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "db" / "importers"))

import holidays_import  # noqa: E402
import moon_import  # noqa: E402
import paper_import  # noqa: E402
import sun_import  # noqa: E402
import timezones_import  # noqa: E402
import workdays_import  # noqa: E402


def write(app: str, datasets: list[dict], entities: list[dict] = ()) -> None:
    out = ROOT / "flutter" / "apps" / app / "assets" / "hub"
    if out.exists():
        shutil.rmtree(out)  # only this script's own output lives here
    files = {"content/en.json": {"entities": list(entities)}}
    for d in datasets:
        files[f"datasets/{d['slug']}.json"] = {"rows": [{"key": k, **v} for k, v in sorted(d["rows"].items())]}
    for path, data in files.items():
        f = out / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{app}: {len(files)} files, {sum((out / p).stat().st_size for p in files) // 1024} KB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", nargs="+", type=int, default=[dt.date.today().year + 1])
    years = ap.parse_args().years
    y = years[0]

    def named(data: dict, start: str) -> list[dict]:
        return [d for d in data["datasets"] if d["slug"].startswith(start)]

    hol = holidays_import.build(years)
    write("long_weekends", hol["datasets"],
          [{"type": hol["entity_type"]["slug"], "slug": e["slug"], "name": e["name"], "facts": e["facts"]} for e in hol["entities"]])
    write("meeting_time", named(timezones_import.build(y), "tz-cities"))
    write("golden_hour", named(sun_import.build(y), "sun-cities"))
    write("moon_calendar", named(moon_import.build(y), "moon-phases-"))
    write("work_days", named(workdays_import.build(years), "workdays-holidays"))
    write("print_size", named(paper_import.build(), "paper-sizes"))
