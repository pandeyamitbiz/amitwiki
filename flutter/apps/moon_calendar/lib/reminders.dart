import 'package:hub_reminders/hub_reminders.dart';

import 'moon.dart';

/// 18:00 on the evening nearest each full moon. One before noon is best seen the evening before.
List<HubReminder> fullMoonReminders(List<Phase> phases, String Function(DateTime utc) when) => [
      for (final p in phases)
        if (p.kind == 'full') HubReminder(evening(p.utc.toLocal()), '${p.label} tonight', 'The moon is exactly full on ${when(p.utc)}.'),
    ];

DateTime evening(DateTime local) => DateTime(local.year, local.month, local.hour < 12 ? local.day - 1 : local.day, 18);
