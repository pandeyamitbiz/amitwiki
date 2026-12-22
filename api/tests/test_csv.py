import pytest

from app.csv_import import parse_csv


def test_parse_keeps_numbers_and_keys():
    cols, rows = parse_csv("\ufeffcode,name,avg_min\nLHR,Heathrow,12\nJFK,JFK,9.5\n,blank,1\n", "code")
    assert cols == ["code", "name", "avg_min"]
    assert rows["LHR"] == {"code": "LHR", "name": "Heathrow", "avg_min": 12}
    assert rows["JFK"]["avg_min"] == 9.5
    assert len(rows) == 2  # row with an empty key is skipped


def test_missing_key_column():
    with pytest.raises(ValueError):
        parse_csv("a,b\n1,2\n", "code")
