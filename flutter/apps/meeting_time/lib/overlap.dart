import 'package:timezone/timezone.dart' as tz;

/// One hour of the chosen day, shown in every city. Same rule as the web planner:
/// a city is "at work" from 9:00 to 17:00 local time on Monday to Friday.
class HourRow {
  HourRow(this.times);
  final List<tz.TZDateTime> times;
  bool get allAtWork => times.every(atWork);
}

bool atWork(tz.TZDateTime t) => t.hour >= 9 && t.hour < 17 && t.weekday <= DateTime.friday;

/// 24 rows starting at midnight of [day] in the first city.
List<HourRow> dayGrid(List<String> zones, DateTime day) {
  final first = tz.getLocation(zones.first);
  final start = tz.TZDateTime(first, day.year, day.month, day.day);
  return [
    for (var h = 0; h < 24; h++)
      HourRow([
        for (final z in zones) tz.TZDateTime.from(start.add(Duration(hours: h)), tz.getLocation(z)),
      ]),
  ];
}
