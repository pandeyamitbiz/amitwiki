import 'dart:convert';

import 'package:hub_reminders/hub_reminders.dart';

import 'workdays.dart';

/// A date the user saved. It keeps its country, so the reminder skips the right holidays.
class Deadline {
  const Deadline(this.name, this.date, this.cc);
  final String name, cc;
  final DateTime date;

  static List<Deadline> decode(String? json) => [
        for (final d in jsonDecode(json ?? '[]') as List) Deadline(d['name'] as String, DateTime.parse(d['date'] as String), d['cc'] as String),
      ]..sort((a, b) => a.date.compareTo(b.date));

  static String encode(List<Deadline> all) =>
      jsonEncode([for (final d in all) {'name': d.name, 'date': d.date.toIso8601String(), 'cc': d.cc}]);
}

DateTime workingDayBefore(DateTime d, Set<DateTime> holidays) {
  var t = day(d).subtract(const Duration(days: 1));
  while (!isWorkingDay(t, holidays)) {
    t = t.subtract(const Duration(days: 1));
  }
  return t;
}

/// 9:00 on the last working day before, and 9:00 on the day.
List<HubReminder> deadlineReminders(List<Deadline> all, Set<DateTime> Function(String cc) holidays, String Function(DateTime) fmt) {
  DateTime nine(DateTime d) => DateTime(d.year, d.month, d.day, 9);
  return [
    for (final d in all) ...[
      HubReminder(nine(workingDayBefore(d.date, holidays(d.cc))), '${d.name}: one working day left', 'Due ${fmt(d.date)}.'),
      HubReminder(nine(d.date), '${d.name} is due today', fmt(d.date)),
    ],
  ];
}
