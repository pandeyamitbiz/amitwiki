/// Same logic as db/importers/workdays_import.py and the web calculator,
/// so the app, the site and the wiki pages always agree. Every date is midnight UTC.
DateTime day(DateTime t) => DateTime.utc(t.year, t.month, t.day);

DateTime _next(DateTime t) => t.add(const Duration(days: 1));

bool isWorkingDay(DateTime d, Set<DateTime> holidays) => d.weekday <= DateTime.friday && !holidays.contains(d);

/// Monday to Friday, not a public holiday, counting both [start] and [end].
int workingDays(DateTime start, DateTime end, Set<DateTime> holidays) {
  var n = 0;
  for (var d = day(start); !d.isAfter(day(end)); d = _next(d)) {
    if (isWorkingDay(d, holidays)) n++;
  }
  return n;
}

/// The date [n] working days after [start]. The start day itself is not counted.
DateTime addWorkingDays(DateTime start, int n, Set<DateTime> holidays) {
  var d = day(start);
  while (n > 0) {
    d = _next(d);
    if (isWorkingDay(d, holidays)) n--;
  }
  return d;
}

/// ISO 8601 week number: the week belongs to the year its Thursday falls in.
int isoWeek(DateTime t) {
  final d = day(t);
  final thursday = d.add(Duration(days: DateTime.thursday - d.weekday));
  return thursday.difference(DateTime.utc(thursday.year)).inDays ~/ 7 + 1;
}
