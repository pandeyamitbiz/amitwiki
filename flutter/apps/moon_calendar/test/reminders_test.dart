import 'package:flutter_test/flutter_test.dart';
import 'package:moon_calendar/moon.dart';
import 'package:moon_calendar/reminders.dart';

void main() {
  test('A full moon before noon is best seen the evening before', () {
    expect(evening(DateTime(2027, 9, 15, 23, 3)), DateTime(2027, 9, 15, 18));
    expect(evening(DateTime(2027, 3, 1, 4)), DateTime(2027, 2, 28, 18));
  });
  test('Only full moons get a reminder', () {
    final r = fullMoonReminders([Phase(DateTime.utc(2027, 9, 8), 'new', ''), Phase(DateTime.utc(2027, 9, 15, 23), 'full', 'Harvest Moon')], (_) => 'x');
    expect(r.single.title, 'Harvest Moon tonight');
  });
}
