/// Same logic as db/importers/holidays_import.py best_breaks() and the web planner,
/// so the app, the site and the wiki pages always agree.
class Break {
  Break(this.start, this.end, this.days, this.leaveDays);
  final DateTime start;
  final DateTime end;
  final int days;
  final List<DateTime> leaveDays;
  int get leave => leaveDays.length;
}

DateTime _d(DateTime t) => DateTime.utc(t.year, t.month, t.day);

bool isOff(DateTime d, Set<DateTime> holidays) =>
    d.weekday == DateTime.saturday || d.weekday == DateTime.sunday || holidays.contains(_d(d));

/// A break starts in [year]. It may run up to 14 days into the next one, if [holidays] has that year's too.
List<Break> bestBreaks(int year, Set<DateTime> holidays, int leave, {int top = 5}) {
  final hol = holidays.map(_d).toSet();
  final days = <DateTime>[];
  final end = hol.any((d) => d.year == year + 1) ? DateTime.utc(year + 1, 1, 14) : DateTime.utc(year, 12, 31);
  for (var t = DateTime.utc(year, 1, 1); !t.isAfter(end); t = t.add(const Duration(days: 1))) {
    days.add(t);
  }
  final cands = <Break>[];
  for (var i = 0; i < days.length && days[i].year == year; i++) {
    if (i > 0 && isOff(days[i - 1], hol)) continue; // a break starts on its first day
    var used = 0, j = i;
    final taken = <DateTime>[];
    while (j < days.length) {
      if (!isOff(days[j], hol)) {
        if (used == leave) break;
        used++;
        taken.add(days[j]);
      }
      j++;
    }
    final len = j - i;
    final hasHoliday = days.sublist(i, j).any(hol.contains);
    if (len >= 3 && used > 0 && hasHoliday) cands.add(Break(days[i], days[j - 1], len, taken));
  }
  cands.sort((a, b) {
    if (a.days != b.days) return b.days - a.days;
    if (a.leave != b.leave) return a.leave - b.leave;
    return a.start.compareTo(b.start);
  });
  final chosen = <Break>[];
  for (final c in cands) {
    if (chosen.every((x) => c.end.isBefore(x.start) || c.start.isAfter(x.end))) chosen.add(c);
    if (chosen.length == top) break;
  }
  return chosen;
}
