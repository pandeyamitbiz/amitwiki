import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:print_size/main.dart';

import '../../../tool/app_test_kit.dart';

void main() {
  testWidgets('The app opens on its starter data and the settings open', (t) async {
    await startApp(t, config, (hub) => PrintSizeApp(hub: hub));
    await shot(t, 'print_size');
    expect(find.text('2480 × 3508'), findsOneWidget);
    await t.tap(find.byTooltip('Copy this size'));
    await settle(t);
    expect(find.text('Copied.'), findsOneWidget);
    await t.tap(find.byTooltip('Settings'));
    await settle(t);
    expect(find.text('Send feedback'), findsOneWidget);
    await shot(t, 'print_size_settings');
    expect(find.byType(Switch), findsNothing);
  });
}
