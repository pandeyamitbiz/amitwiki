import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:meeting_time/main.dart';
import 'package:timezone/data/latest_all.dart' as tzdata;

import '../../../tool/app_test_kit.dart';

void main() {
  tzdata.initializeTimeZones();
  testWidgets('The app opens on its starter data and the settings open', (t) async {
    await startApp(t, config, (hub) => MeetingTimeApp(hub: hub));
    await shot(t, 'meeting_time');
    expect(find.textContaining('Tap an hour'), findsOneWidget);
    await t.tap(find.text('00:00').first);
    await settle(t);
    expect(find.textContaining('Copied'), findsOneWidget);
    await t.tap(find.byTooltip('Settings'));
    await settle(t);
    expect(find.text('Send feedback'), findsOneWidget);
    await shot(t, 'meeting_time_settings');
    expect(find.byType(Switch), findsNothing);
  });
}
