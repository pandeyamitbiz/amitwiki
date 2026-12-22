from moon_import import phases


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
