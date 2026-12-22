"""Paper sizes topic: one wiki page per paper, envelope and photo size, with its size in mm, cm, inches
and points, and the pixels needed at common print resolutions. The sizes are fixed by published
standards such as ISO 216 and ASME Y14.1, or by long use, so there is no outside data and nothing to refresh.

  python paper_import.py --json out.json | --sql out.sql | --database-url <dev branch URL>
"""
import argparse
import json
import math

from holidays_import import q, sid

IN = 25.4
DPIS = [72, 96, 150, 200, 300, 600]
A = [(841, 1189), (594, 841), (420, 594), (297, 420), (210, 297), (148, 210), (105, 148), (74, 105), (52, 74), (37, 52), (26, 37)]
B = [(1000, 1414), (707, 1000), (500, 707), (353, 500), (250, 353), (176, 250), (125, 176), (88, 125)]
C = {3: (324, 458), 4: (229, 324), 5: (162, 229), 6: (114, 162), 7: (81, 114)}
GROUPS = {"iso-a": "ISO A series", "iso-b": "ISO B series", "envelope": "Envelopes", "us": "US sizes",
          "arch": "US architectural sizes", "photo": "Photo prints"}
SOURCES = {
    "iso": {"title": "ISO 216 paper sizes", "url": "https://www.iso.org/standard/36631.html"},
    "us": {"title": "ASME Y14.1 drawing sheet sizes", "url": "https://www.asme.org/codes-standards/find-codes-standards/y14-1-drawing-sheet-size-format"},
}


def inch(slug, name, group, w, h, note):
    return {"slug": slug, "name": name, "group": group, "w_mm": round(w * IN, 4), "h_mm": round(h * IN, 4), "native": "in", "note": note}


def sizes() -> list[dict]:
    mm = lambda slug, name, group, wh, note: {"slug": slug, "name": name, "group": group, "w_mm": wh[0], "h_mm": wh[1], "native": "mm", "note": note}
    uses = {0: "Used for posters and technical drawings.", 1: "Used for posters and flip charts.", 2: "Used for posters and drawings.",
            3: "Used for drawings, menus and spreadsheets that need more room than A4.", 4: "The standard page for letters and documents in most of the world outside North America.",
            5: "Used for notebooks, booklets and flyers.", 6: "Used for postcards and small flyers.", 7: "Used for pocket diaries and tickets.",
            8: "Close to the size of a playing card.", 9: "Used for labels and small tickets.", 10: "Used for small labels."}
    out = [mm(f"a{n}", f"A{n}", "iso-a", wh, uses[n] + (f" Two A{n} sheets side by side make an A{n - 1}." if n else " It has an area of one square metre.")) for n, wh in enumerate(A)]
    out += [mm(f"b{n}", f"B{n}", "iso-b", wh, "This is the ISO size. Japan's JIS B series uses slightly larger sheets with the same names.") for n, wh in enumerate(B)]
    out += [mm(f"c{n}-envelope", f"C{n} envelope", "envelope", wh, f"Holds a flat A{n} sheet, or an A{n - 1} sheet folded in half.") for n, wh in C.items()]
    out += [mm("dl-envelope", "DL envelope", "envelope", (110, 220), "Holds an A4 sheet folded into thirds."),
            inch("no-10-envelope", "No. 10 envelope", "envelope", 4.125, 9.5, "The standard US business envelope. Holds a Letter sheet folded into thirds."),
            inch("letter", "US Letter", "us", 8.5, 11, "The standard page for letters and documents in the US and Canada."),
            inch("legal", "US Legal", "us", 8.5, 14, "The same width as Letter but 3 inches longer. Used for contracts and legal papers."),
            inch("tabloid", "US Tabloid (Ledger)", "us", 11, 17, "Two Letter sheets side by side. Called Ledger when used in landscape."),
            inch("half-letter", "US Half Letter", "us", 5.5, 8.5, "A Letter sheet cut in half. Used for booklets and planners."),
            inch("executive", "US Executive", "us", 7.25, 10.5, "A little smaller than Letter. Used for personal stationery."),
            inch("ansi-c", "ANSI C", "us", 17, 22, "Two Tabloid sheets side by side. Used for engineering drawings."),
            inch("ansi-d", "ANSI D", "us", 22, 34, "Two ANSI C sheets side by side. Used for engineering drawings."),
            inch("ansi-e", "ANSI E", "us", 34, 44, "Two ANSI D sheets side by side. Used for engineering drawings.")]
    out += [inch(f"arch-{n.lower()}", f"Arch {n}", "arch", w, h, "Used for building plans in the US.") for n, w, h in
            [("A", 9, 12), ("B", 12, 18), ("C", 18, 24), ("D", 24, 36), ("E", 36, 48)]]
    out += [inch(f"photo-{w}x{h}", f"{w} x {h} inch photo", "photo", w, h, "A common photo print and frame size.") for w, h in
            [(4, 6), (5, 7), (8, 10), (11, 14), (16, 20)]]
    return out


def px(mm: float, dpi: float) -> int:
    """Pixels for a length, rounded to the nearest whole pixel. The site and the app round the same way."""
    return math.floor(mm / IN * dpi + 0.5 + 1e-6)


def num(v: float, places: int = 2) -> str:
    return f"{v:.{places}f}".rstrip("0").rstrip(".") if places else str(round(v))


def nearest(s: dict, all_: list[dict]) -> dict | None:
    """The closest size from the other measuring system, by the total difference in width and height.
    Envelopes are only compared with envelopes. None when nothing is within 15%."""
    def off(o):
        return abs(o["w_mm"] - s["w_mm"]) + abs(o["h_mm"] - s["h_mm"])
    others = [o for o in all_ if o["native"] != s["native"] and o["group"] != "photo"
              and (o["group"] == "envelope") == (s["group"] == "envelope")]
    best = min(others, key=off)
    return best if off(best) <= 0.15 * (s["w_mm"] + s["h_mm"]) else None


def build() -> dict:
    all_ = sizes()
    out = {
        "topic": {"id": sid("topic", "paper-sizes"), "slug": "paper-sizes", "name": "Paper sizes",
                  "intro_md": "Every common paper, envelope and photo size in millimetres, inches and points, "
                              "with the pixels you need to print it sharply.",
                  "seo": {"title": "Paper sizes in mm, inches and pixels: A4, Letter and more",
                          "description": "Paper size chart for the A and B series, envelopes, US Letter, Legal and Tabloid, architectural sheets and photos, in mm, inches and pixels."}},
        "entity_type": {"id": sid("type", "paper-size"), "slug": "paper-size", "name": "Paper size",
                        "fields_schema": {"properties": {
                            "series": {"title": "Series"}, "mm": {"title": "Millimetres"}, "inches": {"title": "Inches"},
                            "points": {"title": "Points (72 per inch)"}, "ratio": {"title": "Height to width"},
                            "pixels_300": {"title": "Pixels at 300 DPI"}}}},
        "entities": [], "datasets": [], "links": [],
    }
    for s in all_:
        w, h, name = s["w_mm"], s["h_mm"], s["name"]
        mm = f"{num(w, 1)} × {num(h, 1)} mm"
        # US sizes are defined in inches, so show them exactly; ISO sizes in inches are rounded.
        inches = f"{num(w / IN, 3 if s['native'] == 'in' else 2)} × {num(h / IN, 3 if s['native'] == 'in' else 2)} in"
        p300 = f"{px(w, 300)} × {px(h, 300)}"
        near, closest = nearest(s, all_), ""
        if near:
            dw, dh = near["w_mm"] - w, near["h_mm"] - h
            closest = (f"\n\nThe closest {'US' if s['native'] == 'mm' else 'metric'} size is {near['name']}, which is "
                       f"{num(abs(dw), 1)} mm {'wider' if dw > 0 else 'narrower'} and {num(abs(dh), 1)} mm {'taller' if dh > 0 else 'shorter'}.")
        eid = sid("paper", s["slug"])
        first = f"**{name} is {mm}**, which is {inches}." if s["native"] == "mm" else f"**{name} is {inches}**, which is {mm}."
        out["entities"].append({
            "id": eid, "slug": s["slug"], "name": f"{name} size", "summary": f"{mm}, or {inches}. Pixels at every common print resolution.",
            "facts": {"series": GROUPS[s["group"]], "mm": mm, "inches": inches,
                      "points": f"{px(w, 72)} × {px(h, 72)}", "ratio": num(h / w, 3), "pixels_300": p300},
            "body_md": f"{first} {s['note']}\n\n"
                       f"To print it sharply at 300 DPI you need an image of **{p300} pixels**, about {num(px(w, 300) * px(h, 300) / 1e6, 1)} megapixels. "
                       "For large prints seen from further away, 150 DPI is often enough." + closest,
            "sources": [SOURCES["iso"]] if s["group"] in ("iso-a", "iso-b")
            else [SOURCES["us"]] if s["slug"] in ("letter", "tabloid", "ansi-c", "ansi-d", "ansi-e") else [],
            "seo": {"title": f"{name} size in mm, inches and pixels",
                    "description": f"{name} is {mm} ({inches}). See its size in pixels at 72, 96, 150, 200, 300 and 600 DPI."},
        })
        out["datasets"].append({
            "id": sid("paper-px", s["slug"]), "slug": f"paper-pixels-{s['slug']}", "entity_id": eid,
            "name": f"{name} in pixels", "columns": ["dpi", "width", "height"],
            "licence": "Computed from the paper size", "source_url": None,
            "rows": {f"{d:03d}": {"dpi": d, "width": px(w, d), "height": px(h, d)} for d in DPIS},
        })
        same = [o for o in all_ if o["group"] == s["group"]]
        i = same.index(s)
        out["links"] += [(s["slug"], o["slug"], n) for n, o in enumerate([*([near] if near else []), *same[max(0, i - 1):i], *same[i + 1:i + 2]])]
    # Every size in one list, for the calculator and the app.
    out["datasets"].append({
        "id": sid("paper-all"), "slug": "paper-sizes", "entity_id": None, "name": "All paper sizes",
        "columns": ["slug", "name", "group", "w_mm", "h_mm"], "licence": "Published standard sizes", "source_url": None,
        "rows": {f"{i:03d}": {"slug": s["slug"], "name": s["name"], "group": GROUPS[s["group"]], "w_mm": s["w_mm"], "h_mm": s["h_mm"]}
                 for i, s in enumerate(all_)},
    })
    return out


def to_sql(d: dict) -> list[str]:
    from timezones_import import to_sql as tz_sql
    stmts = [s.replace("'time-zones'", "'paper-sizes'").replace("'city-time'", "'paper-size'")
             for s in tz_sql(d) if "into apps" not in s and "into tools" not in s and "into tool_sources" not in s]
    vals = ",".join(f"({q(a)},{q(b)},{n})" for a, b, n in d["links"])
    stmts.append("insert into entity_links (from_id, to_id, relation, sort_order) select a.id, b.id, 'similar-size', v.n "
                 f"from (values {vals}) as v(a, b, n) join topics t on t.slug = 'paper-sizes' "
                 "join entities a on a.topic_id = t.id and a.slug = v.a and a.locale = 'en' "
                 "join entities b on b.topic_id = t.id and b.slug = v.b and b.locale = 'en' on conflict do nothing")
    stmts.append("insert into apps (slug, name, primary_topic_id, is_hero, status, listing) values ('print-size','Print Size',"
                 "(select id from topics where slug='paper-sizes'), true, 'building', "
                 + q({"en": {"short": "Will your photo print sharply? Check any paper size.",
                             "full": "Pick a paper size and see the pixels you need, or enter your image's pixels and see how sharp it will print."}})
                 + ") on conflict (slug) do nothing")
    stmts.append("insert into tools (slug, name, app_id, config, status) values ('print-size-calculator','Print size calculator',"
                 "(select id from apps where slug='print-size'), "
                 + q({"island": "print-size",
                      "summary": "Find the pixels you need for any paper size, or check how sharply your image will print.",
                      "seo_title": "Print size calculator: pixels, DPI and paper sizes",
                      "about_md": "Pixels are the paper size in inches times the DPI. The image check assumes the picture fills the sheet, "
                                  "with any extra cropped off, and turns the sheet to match your picture."})
                 + ", 'published') on conflict (slug) do update set config = excluded.config")
    stmts.append("insert into tool_sources (tool_id, topic_id) select t.id, tp.id from tools t, topics tp "
                 "where t.slug='print-size-calculator' and tp.slug='paper-sizes' "
                 "and not exists (select 1 from tool_sources x where x.tool_id = t.id and x.topic_id = tp.id)")
    return stmts


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sql")
    ap.add_argument("--json")
    ap.add_argument("--database-url")
    a = ap.parse_args()
    data = build()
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
    print(f"{len(data['entities'])} sizes, {len(data['datasets'])} data tables")
