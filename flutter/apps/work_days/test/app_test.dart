import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:work_days/main.dart';

import '../../../tool/app_test_kit.dart';

void main() {
  testWidgets('The app opens on its starter data and the settings open', (t) async {
    await startApp(t, config, (hub) => WorkDaysApp(hub: hub));
    await shot(t, 'work_days');
    expect(find.textContaining('Week '), findsWidgets);
    await t.tap(find.byTooltip('Settings'));
    await settle(t);
    expect(find.text('Send feedback'), findsOneWidget);
    await shot(t, 'work_days_settings');
    expect(find.byType(Switch), findsOneWidget);
  });

  testWidgets('A saved deadline shows in the list and can be removed', (t) async {
    await startApp(t, config, (hub) => WorkDaysApp(hub: hub), size: const Size(400, 1800));
    await t.tap(find.text('Save this deadline'));
    await settle(t);
    await t.enterText(find.byType(TextField), 'Tax return');
    await t.tap(find.text('Save'));
    await settle(t);
    expect(find.textContaining('Saved, without reminders'), findsOneWidget); // no reminder system here
    expect(find.text('Tax return'), findsOneWidget);
    expect(find.textContaining('10 working days left'), findsOneWidget);
    await shot(t, 'work_days_deadline');
    await t.tap(find.byTooltip('Remove Tax return'));
    await settle(t);
    expect(find.text('My deadlines'), findsNothing);
  });
}
