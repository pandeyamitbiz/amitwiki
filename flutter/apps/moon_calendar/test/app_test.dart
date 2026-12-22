import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:moon_calendar/main.dart';

import '../../../tool/app_test_kit.dart';

void main() {
  testWidgets('The app opens on its starter data and the settings open', (t) async {
    await startApp(t, config, (hub) => MoonApp(hub: hub));
    await shot(t, 'moon_calendar');
    expect(find.text('Coming up'), findsOneWidget);
    expect(find.textContaining('Next full moon'), findsOneWidget);
    await t.tap(find.byTooltip('Settings'));
    await settle(t);
    expect(find.text('Send feedback'), findsOneWidget);
    await shot(t, 'moon_calendar_settings');
    expect(find.byType(Switch), findsOneWidget);
  });
}
