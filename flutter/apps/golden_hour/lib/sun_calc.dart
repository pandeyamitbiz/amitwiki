import 'dart:math' as math;

/// Same maths as db/importers/sun_calc.py and the site's golden hour calculator.
/// Returns UTC instants; null when the sun never reaches that height that day.
const _rad = math.pi / 180;
const _dayMs = 86400000;
const _j1970 = 2440588;
const _j2000 = 2451545;
const _e = _rad * 23.4397;
const _j0 = 0.0009;
const angles = {'sunrise': -0.833, 'golden_end': 6.0, 'golden_low': -4.0, 'blue_low': -6.0};

Map<String, DateTime?> sunTimes(DateTime noonUtc, double lat, double lon) {
  final lw = _rad * -lon, phi = _rad * lat;
  final d = noonUtc.millisecondsSinceEpoch / _dayMs - 0.5 + _j1970 - _j2000;
  final n = (d - _j0 - lw / (2 * math.pi)).roundToDouble();
  final ds = _j0 + lw / (2 * math.pi) + n;
  final m = _rad * (357.5291 + 0.98560028 * ds);
  final l = m + _rad * (1.9148 * math.sin(m) + 0.02 * math.sin(2 * m) + 0.0003 * math.sin(3 * m)) + _rad * 102.9372 + math.pi;
  final dec = math.asin(math.sin(_e) * math.sin(l));
  final jNoon = _j2000 + ds + 0.0053 * math.sin(m) - 0.0069 * math.sin(2 * l);
  DateTime fromJ(double j) => DateTime.fromMillisecondsSinceEpoch(((j + 0.5 - _j1970) * _dayMs).round(), isUtc: true);
  final out = <String, DateTime?>{'noon': fromJ(jNoon)};
  angles.forEach((k, a) {
    final x = (math.sin(a * _rad) - math.sin(phi) * math.sin(dec)) / (math.cos(phi) * math.cos(dec));
    if (x < -1 || x > 1) {
      out['${k}_rise'] = null;
      out['${k}_set'] = null;
      return;
    }
    final jSet = _j2000 + _j0 + (math.acos(x) + lw) / (2 * math.pi) + n + 0.0053 * math.sin(m) - 0.0069 * math.sin(2 * l);
    out['${k}_set'] = fromJ(jSet);
    out['${k}_rise'] = fromJ(jNoon - (jSet - jNoon));
  });
  return out;
}
