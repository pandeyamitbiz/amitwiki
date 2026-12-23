import 'package:hub_reminders/hub_reminders.dart';
import 'package:timezone/timezone.dart' as tz;

import 'sun_calc.dart';

const _lead = Duration(minutes: 45);

/// Before the evening golden hour on each of the next 30 days, in the chosen city.
List<HubReminder> goldenHourReminders(String city, String zone, double lat, double lon, DateTime now, {int days = 30}) {
  final loc = tz.getLocation(zone);
  final today = tz.TZDateTime.from(now, loc);
  String hm(DateTime utc) {
    final t = tz.TZDateTime.from(utc, loc);
    return '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';
  }

  final out = <HubReminder>[];
  for (var i = 0; i < days; i++) {
    final t = sunTimes(tz.TZDateTime(loc, today.year, today.month, today.day + i, 12).toUtc(), lat, lon);
    final start = t['golden_end_set'], end = t['golden_low_set'], sunset = t['sunrise_set'];
    if (start == null || end == null || sunset == null) continue; // far north or south: no golden hour that day
    out.add(HubReminder(start.subtract(_lead), 'Golden hour starts at ${hm(start)}',
        '$city: golden hour ${hm(start)} to ${hm(end)}, sunset ${hm(sunset)}.'));
  }
  return out;
}
