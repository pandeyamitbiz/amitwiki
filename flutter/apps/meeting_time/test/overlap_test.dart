import 'package:flutter_test/flutter_test.dart';
import 'package:meeting_time/overlap.dart';
import 'package:timezone/data/latest_all.dart' as tzdata;

void main() {
  setUpAll(tzdata.initializeTimeZones);
  test('New York, London, Berlin on 30 Mar 2027: two shared work hours from 09:00 New York', () {
    final rows = dayGrid(['America/New_York', 'Europe/London', 'Europe/Berlin'], DateTime(2027, 3, 30));
    final shared = rows.where((r) => r.allAtWork).toList();
    expect(shared.length, 2);
    expect(shared.first.times.first.hour, 9);
  });

  test('The copied text gives each city its own day', () {
    final row = dayGrid(['America/New_York', 'Asia/Tokyo'], DateTime(2027, 1, 4))[20];
    expect(meetingText(['New York', 'Tokyo'], row), 'New York: Mon 4 Jan, 20:00\nTokyo: Tue 5 Jan, 10:00');
  });
}
