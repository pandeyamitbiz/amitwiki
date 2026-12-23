/// Reminders set on the phone itself. They work offline, and nothing is sent from a server.
/// The app plans the next ones every time it opens, so changed data or a new city is picked up.
library hub_reminders;

import 'package:flutter/material.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:timezone/timezone.dart' as tz;

class HubReminder {
  const HubReminder(this.at, this.title, this.body);
  final DateTime at;
  final String title, body;
}

/// The next [max] reminders after [now], soonest first. Android limits how many an app may hold.
List<HubReminder> upcoming(List<HubReminder> all, DateTime now, {int max = 60}) =>
    (all.where((r) => r.at.isAfter(now)).toList()..sort((a, b) => a.at.compareTo(b.at))).take(max).toList();

class HubReminders {
  HubReminders(this.channelName);

  /// What the phone's own notification settings call them, for example "Full moon reminders".
  final String channelName;
  final _plugin = FlutterLocalNotificationsPlugin();
  bool _ready = false;
  Future<void> _last = Future.value();

  Future<void> _init() async {
    if (_ready) return;
    await _plugin.initialize(
        settings: const InitializationSettings(android: AndroidInitializationSettings('ic_reminder')));
    _ready = true;
  }

  Future<bool> isOn() async => (await SharedPreferences.getInstance()).getBool('hub_reminders') ?? false;

  /// Asks for permission the first time. False when the user, or the phone's settings, say no.
  Future<bool> turnOn() async {
    var ok = false;
    try {
      await _init();
      ok = await _plugin
              .resolvePlatformSpecificImplementation<AndroidFlutterLocalNotificationsPlugin>()
              ?.requestNotificationsPermission() ??
          false;
    } catch (e) {
      debugPrint('Reminders are not available: $e');
    }
    await (await SharedPreferences.getInstance()).setBool('hub_reminders', ok);
    return ok;
  }

  Future<void> turnOff() async {
    await (await SharedPreferences.getInstance()).setBool('hub_reminders', false);
    await _replace(const []);
  }

  /// Replaces every planned reminder with these. Does nothing while reminders are off.
  Future<void> plan(List<HubReminder> all) async {
    if (await isOn()) await _replace(all);
  }

  // One at a time: a quick second change must not mix with the first.
  // A reminder that fails must never stop the app itself.
  Future<void> _replace(List<HubReminder> all) => _last = _last.then((_) async {
        await _init();
        await _plugin.cancelAllPendingNotifications();
        for (final r in upcoming(all, DateTime.now())) {
          await _plugin.zonedSchedule(
            id: r.at.millisecondsSinceEpoch ~/ 60000,
            title: r.title,
            body: r.body,
            scheduledDate: tz.TZDateTime.from(r.at, tz.UTC),
            notificationDetails: NotificationDetails(
              android: AndroidNotificationDetails('reminders', channelName, styleInformation: BigTextStyleInformation(r.body)),
            ),
            // Not exact: Android may show it some minutes late, and the app needs no alarm permission.
            androidScheduleMode: AndroidScheduleMode.inexactAllowWhileIdle,
          );
        }
      }).catchError((Object e) => debugPrint('Reminders were not planned: $e'));
}

/// The settings row that turns an app's reminders on and off.
class HubReminderSwitch extends StatefulWidget {
  const HubReminderSwitch({super.key, required this.reminders, required this.title, required this.about, required this.build});
  final HubReminders reminders;
  final String title, about;
  final Future<List<HubReminder>> Function() build;
  @override
  State<HubReminderSwitch> createState() => _HubReminderSwitchState();
}

class _HubReminderSwitchState extends State<HubReminderSwitch> {
  bool _on = false, _refused = false;

  @override
  void initState() {
    super.initState();
    widget.reminders.isOn().then((v) {
      if (mounted) setState(() => _on = v);
    });
  }

  Future<void> _set(bool want) async {
    var on = false;
    if (want) {
      on = await widget.reminders.turnOn();
      if (on) await widget.reminders.plan(await widget.build());
    } else {
      await widget.reminders.turnOff();
    }
    if (mounted) {
      setState(() {
        _on = on;
        _refused = want && !on;
      });
    }
  }

  @override
  Widget build(BuildContext context) => SwitchListTile(
        secondary: const Icon(Icons.notifications_outlined),
        title: Text(widget.title),
        subtitle: Text(_refused ? 'Notifications are off for this app. Allow them in the phone\'s settings, then try again.' : widget.about),
        value: _on,
        onChanged: _set,
      );
}
