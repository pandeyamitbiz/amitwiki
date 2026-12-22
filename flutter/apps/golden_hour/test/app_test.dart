import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:golden_hour/main.dart';
import 'package:timezone/data/latest_all.dart' as tzdata;

import '../../../tool/app_test_kit.dart';

void main() {
  tzdata.initializeTimeZones();
  testWidgets('The app opens on its starter data and the settings open', (t) async {
    await startApp(t, config, (hub) => GoldenHourApp(hub: hub));
    await shot(t, 'golden_hour');
    expect(find.text('Evening golden hour'), findsOneWidget);
    expect(find.textContaining('London'), findsWidgets);
    await t.tap(find.byTooltip('Settings'));
    await settle(t);
    expect(find.text('Send feedback'), findsOneWidget);
    await shot(t, 'golden_hour_settings');
    expect(find.byType(Switch), findsOneWidget);
  });
}
