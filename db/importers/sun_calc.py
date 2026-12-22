"""Sunrise, sunset and golden hour from standard solar position formulas (the same method as
the widely used SunCalc library). The site's calculator and the Golden Hour app use the same
maths in JavaScript and Dart, so all three give the same times. Within a few minutes of
full ephemeris results, which is the norm for sunrise tables (refraction varies more than that)."""
import datetime as dt
import math
from zoneinfo import ZoneInfo

RAD = math.pi / 180
DAY_S = 86400
J1970, J2000 = 2440588, 2451545
E = RAD * 23.4397
J0 = 0.0009

ANGLES = {"sunrise": -0.833, "golden_end": 6.0, "golden_low": -4.0, "blue_low": -6.0}


def _to_days(t: dt.datetime) -> float:
    return t.timestamp() / DAY_S - 0.5 + J1970 - J2000


def _from_julian(j: float) -> dt.datetime:
    return dt.datetime.fromtimestamp((j + 0.5 - J1970) * DAY_S, dt.timezone.utc)


def _mean_anomaly(d: float) -> float:
    return RAD * (357.5291 + 0.98560028 * d)


def _ecliptic_longitude(m: float) -> float:
    c = RAD * (1.9148 * math.sin(m) + 0.02 * math.sin(2 * m) + 0.0003 * math.sin(3 * m))
    return m + c + RAD * 102.9372 + math.pi


def times(date: dt.date, lat: float, lon: float, zone: str) -> dict[str, dt.datetime | None]:
    """Local times for one calendar day. A value is None when the sun never reaches that angle."""
    tz = ZoneInfo(zone)
    noon_local = dt.datetime(date.year, date.month, date.day, 12, tzinfo=tz)
    lw, phi = RAD * -lon, RAD * lat
    d = _to_days(noon_local)
    n = round(d - J0 - lw / (2 * math.pi))
    ds = J0 + lw / (2 * math.pi) + n
    m = _mean_anomaly(ds)
    lng = _ecliptic_longitude(m)
    dec = math.asin(math.sin(E) * math.sin(lng))
    j_noon = J2000 + ds + 0.0053 * math.sin(m) - 0.0069 * math.sin(2 * lng)
    out: dict[str, dt.datetime | None] = {"noon": _from_julian(j_noon).astimezone(tz)}
    for name, angle in ANGLES.items():
        x = (math.sin(angle * RAD) - math.sin(phi) * math.sin(dec)) / (math.cos(phi) * math.cos(dec))
        if x < -1 or x > 1:
            out[name + "_rise"] = out[name + "_set"] = None
            continue
        w = math.acos(x)
        a = J0 + (w + lw) / (2 * math.pi) + n
        j_set = J2000 + a + 0.0053 * math.sin(m) - 0.0069 * math.sin(2 * lng)
        out[name + "_set"] = _from_julian(j_set).astimezone(tz)
        out[name + "_rise"] = _from_julian(j_noon - (j_set - j_noon)).astimezone(tz)
    return out
