import 'package:flutter_test/flutter_test.dart';
import 'package:meeting_time/overlap.dart';
import 'package:timezone/data/latest.dart' as tzdata;

void main() {
  setUpAll(tzdata.initializeTimeZones);
  test('New York, London, Berlin on 30 Mar 2027: two shared work hours from 09:00 New York', () {
    final rows = dayGrid(['America/New_York', 'Europe/London', 'Europe/Berlin'], DateTime(2027, 3, 30));
    final shared = rows.where((r) => r.allAtWork).toList();
    expect(shared.length, 2);
    expect(shared.first.times.first.hour, 9);
  });
}
