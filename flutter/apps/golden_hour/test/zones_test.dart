import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:timezone/data/latest_all.dart' as tzdata;
import 'package:timezone/timezone.dart' as tz;

void main() {
  test('Every city has a time zone the app knows', () {
    tzdata.initializeTimeZones();
    final rows = jsonDecode(File('assets/hub/datasets/sun-cities.json').readAsStringSync())['rows'] as List;
    expect([for (final r in rows) if (!tz.timeZoneDatabase.locations.containsKey(r['zone'])) r['city']], isEmpty);
  });
}
