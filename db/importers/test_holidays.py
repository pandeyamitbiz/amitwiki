import datetime as dt

from holidays_import import best_breaks, build, long_weekends, national_holidays, to_sql


def test_uk_easter_2027_best_break():
    hol = {d for d, _ in national_holidays("GB", 2027)}
    top = best_breaks(2027, hol, 4, 1)[0]
    # Good Friday 26 Mar and Easter Monday 29 Mar 2027: 4 days of leave give 10 days off
    assert (top["start"], top["end"], top["days"], top["leave"]) == ("2027-03-20", "2027-03-29", 10, 4)


def test_breaks_run_over_new_year_only_when_the_next_year_is_known():
    one = {d for d, _ in national_holidays("GB", 2027)}
    both = one | {d for d, _ in national_holidays("GB", 2028)}
    assert best_breaks(2027, both, 3, 1)[0]["end"] == "2028-01-03"
    assert all(b["end"] <= "2027-12-31" for b in best_breaks(2027, one, 8, 5))


def test_long_weekends_need_a_holiday():
    hol = {d for d, _ in national_holidays("US", 2027)}
    for w in long_weekends(2027, hol):
        days = [dt.date.fromisoformat(w["start"]) + dt.timedelta(i) for i in range(w["days"])]
        assert any(d in hol for d in days) and w["days"] >= 3


def test_sql_creates_the_planner_page_and_app():
    sql = to_sql(build([2027]))
    assert any("into apps" in s and "'long-weekends'" in s for s in sql)
    assert any("into tools" in s and "'long-weekend-planner'" in s for s in sql)
    assert any("into tool_sources" in s and "'long-weekend-planner'" in s for s in sql)
