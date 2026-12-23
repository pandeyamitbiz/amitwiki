import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:long_weekends/main.dart';

import '../../../tool/app_test_kit.dart';

void main() {
  testWidgets('The app opens on its starter data and the settings open', (t) async {
    await startApp(t, config, (hub) => LongWeekendsApp(hub: hub));
    await shot(t, 'long_weekends');
    expect(find.text('DAYS OFF'), findsWidgets);
    await t.tap(find.byTooltip('Settings'));
    await settle(t);
    expect(find.text('Send feedback'), findsOneWidget);
    await shot(t, 'long_weekends_settings');
    expect(find.byType(Switch), findsOneWidget);
  });
}
