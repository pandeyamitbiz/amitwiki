import datetime as dt

from moon_import import build, phases


def test_2027_has_12_or_13_full_moons_and_one_harvest_moon():
    ph = phases(2027)
    fulls = [p for p in ph if p["phase"] == "full"]
    assert len(fulls) in (12, 13)
    assert sum(p["name"] == "Harvest Moon" for p in fulls) == 1
    assert fulls[0]["utc"].strftime("%Y-%m-%d") == "2027-01-22"


def test_phases_alternate_in_order():
    order = ["new", "first", "full", "last"]
    ph = phases(2027)
    for a, b in zip(ph, ph[1:]):
        assert order.index(b["phase"]) == (order.index(a["phase"]) + 1) % 4


def test_calendar_lists_cover_every_night_of_the_year():
    rows = [r for d in build(2027)["datasets"] if d["slug"].startswith("moon-phases-") for r in d["rows"].values()]
    news = [r["utc"] for r in rows if r["phase"] == "new"]
    assert len(news) == len(set(news))
    # A day of slack each side covers every time zone.
    assert min(news) < "2026-12-31" and max(news) > "2028-01-02"
    assert dt.date(2026, 12, 9).isoformat() in {n[:10] for n in news}
