import 'package:flutter_test/flutter_test.dart';
import 'package:golden_hour/reminders.dart';
import 'package:timezone/data/latest_all.dart' as tzdata;

void main() {
  tzdata.initializeTimeZones();
  test('One a day, 45 minutes before, across the clock change', () {
    final r = goldenHourReminders('London', 'Europe/London', 51.5074, -0.1278, DateTime.utc(2027, 3, 20));
    expect(r.length, 30);
    for (var i = 1; i < r.length; i++) {
      final gap = r[i].at.difference(r[i - 1].at).inMinutes;
      expect(gap, inInclusiveRange(1438, 1445));
    }
    expect(r.first.body, startsWith('London: golden hour 17:'));
  });
  test('No reminder on days without a golden hour', () {
    expect(goldenHourReminders('Longyearbyen', 'Europe/Oslo', 78.22, 15.65, DateTime.utc(2027, 6, 21)), isEmpty);
  });
}
