import datetime as dt

from holidays_import import national_holidays
from workdays_import import add_working_days, build, iso_weeks, months, to_sql, working_days

D = dt.date


def hol(cc, *years):
    return {d for y in years for d, _ in national_holidays(cc, y)}


# The Dart tests use the same dates and answers.
def test_uk_easter_week_2027():
    h = hol("GB", 2027)
    assert working_days(D(2027, 3, 22), D(2027, 4, 2), h) == 8  # Good Friday and Easter Monday out
    assert add_working_days(D(2027, 3, 25), 1, h) == D(2027, 3, 30)


def test_us_new_year_2028_is_observed_on_31_december_2027():
    assert D(2027, 12, 31) in hol("US", 2027)


def test_month_totals_add_up_to_the_year():
    for cc in ("US", "GB", "DE", "SE"):
        h = hol(cc, 2027)
        ms = months(2027, h)
        assert sum(m["weekdays"] for m in ms) == 261
        assert sum(m["working_days"] for m in ms) == working_days(D(2027, 1, 1), D(2027, 12, 31), h)


def test_iso_weeks():
    assert [len(iso_weeks(y)) for y in (2026, 2027, 2028)] == [53, 52, 52]
    assert iso_weeks(2027)[0]["monday"] == D(2027, 1, 4)


def test_build_and_sql():
    d = build([2027, 2028])
    assert len(d["entities"]) == 22
    assert len({(e["slug"]) for e in d["entities"]}) == 22
    assert len({x["slug"] for x in d["datasets"]}) == len(d["datasets"]) == 43
    sql = to_sql(d)
    assert not any("'time-zones'" in s or "'city-time'" in s for s in sql)
    assert sum("into entities " in s and "'week-numbers')" in s for s in sql) == 2
