import 'package:hub_reminders/hub_reminders.dart';

import 'planner.dart';

/// Eight weeks before each break, at 9:00: early enough to ask for the days off.
List<HubReminder> bookLeaveReminders(List<Break> breaks, String Function(DateTime) fmt) => [
      for (final b in breaks)
        HubReminder(DateTime(b.start.year, b.start.month, b.start.day - 56, 9), 'Time to book leave for a ${b.days}-day break',
            '${fmt(b.start)} to ${fmt(b.end)}. Book ${b.leaveDays.map(fmt).join(', ')} off.'),
    ];
