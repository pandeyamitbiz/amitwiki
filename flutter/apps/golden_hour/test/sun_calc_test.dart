import 'package:flutter_test/flutter_test.dart';
import 'package:golden_hour/sun_calc.dart';

void main() {
  test('London 21 Jun 2027 matches the Python and web results (UTC 03:44 and 20:22)', () {
    // local noon in London (BST) is 11:00 UTC
    final t = sunTimes(DateTime.utc(2027, 6, 21, 11), 51.5085, -0.1257);
    expect(t['sunrise_rise']!.hour, 3);
    expect(t['sunrise_rise']!.minute, inInclusiveRange(43, 45));
    expect(t['sunrise_set']!.hour, 20);
    expect(t['sunrise_set']!.minute, inInclusiveRange(21, 23));
  });
  test('Tromso in midsummer: the sun never sets', () {
    final t = sunTimes(DateTime.utc(2027, 6, 21, 10), 69.65, 18.96);
    expect(t['sunrise_rise'], isNull);
  });
}
