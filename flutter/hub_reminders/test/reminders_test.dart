import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_local_notifications/flutter_local_notifications.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:hub_reminders/hub_reminders.dart';
import 'package:shared_preferences/shared_preferences.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  final calls = <MethodCall>[];
  var allow = true;

  setUp(() {
    calls.clear();
    SharedPreferences.setMockInitialValues({});
    AndroidFlutterLocalNotificationsPlugin.registerWith();
    TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(const MethodChannel('dexterous.com/flutter/local_notifications'), (c) async {
      calls.add(c);
      return switch (c.method) { 'initialize' => true, 'requestNotificationsPermission' => allow, _ => null };
    });
  });

  final soon = DateTime.now().add(const Duration(days: 2));
  final list = [
    HubReminder(soon.add(const Duration(days: 1)), 'Second', 'b'),
    HubReminder(soon, 'First', 'a'),
    HubReminder(DateTime.now().subtract(const Duration(days: 1)), 'Past', 'c'),
  ];
  List<String> planned() => [for (final c in calls) if (c.method == 'zonedSchedule') c.arguments['title'] as String];

  test('Only future reminders, soonest first, up to the limit', () {
    expect([for (final r in upcoming(list, DateTime.now())) r.title], ['First', 'Second']);
    expect(upcoming(list, DateTime.now(), max: 1).single.title, 'First');
  });

  test('Nothing is planned until the user turns reminders on', () async {
    final r = HubReminders('Test');
    await r.plan(list);
    expect(calls, isEmpty);
    allow = true;
    expect(await r.turnOn(), true);
    await r.plan(list);
    expect(planned(), ['First', 'Second']);
    expect(calls.lastWhere((c) => c.method == 'zonedSchedule').arguments['timeZoneName'], 'Etc/UTC');
  });

  testWidgets('The switch stays off and says why when permission is refused', (t) async {
    allow = false;
    await t.pumpWidget(MaterialApp(
        home: Scaffold(body: HubReminderSwitch(reminders: HubReminders('Test'), title: 'Remind me', about: 'About', build: () async => list))));
    await t.tap(find.byType(Switch));
    await t.pumpAndSettle();
    expect(t.widget<Switch>(find.byType(Switch)).value, false);
    expect(find.textContaining('Notifications are off'), findsOneWidget);
    expect(planned(), isEmpty);
  });
}
