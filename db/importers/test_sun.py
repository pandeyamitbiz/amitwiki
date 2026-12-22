import datetime as dt

from sun_calc import times


def test_london_midsummer():
    t = times(dt.date(2027, 6, 21), 51.5085, -0.1257, "Europe/London")
    assert t["sunrise_rise"].strftime("%H:%M") in ("04:43", "04:44", "04:45")
    assert t["sunrise_set"].strftime("%H:%M") in ("21:20", "21:21", "21:22")


def test_far_north_midsummer_has_no_blue_hour_end():
    # Above the Arctic Circle in June the sun never sets
    t = times(dt.date(2027, 6, 21), 69.65, 18.96, "Europe/Oslo")  # Tromsø
    assert t["sunrise_rise"] is None and t["sunrise_set"] is None
