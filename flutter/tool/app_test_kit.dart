// Starts a real app in a widget test, on its own starter data, as on a phone with no network.
// Used by each app's test/app_test.dart.
import 'dart:convert';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:hub_core/hub_core.dart';
import 'package:shared_preferences/shared_preferences.dart';

Future<void> startApp(WidgetTester t, HubConfig config, Widget Function(Hub) app, {Size size = const Size(360, 740)}) async {
  t.view.physicalSize = size * 2;
  t.view.devicePixelRatio = 2;
  addTearDown(t.view.reset);
  SharedPreferences.setMockInitialValues({});
  rootBundle.clear(); // or a second test waits for files the first one asked for
  final dir = Directory.systemTemp.createTempSync('hub_test');
  addTearDown(() => dir.deleteSync(recursive: true));
  t.binding.defaultBinaryMessenger.setMockMethodCallHandler(
      const MethodChannel('plugins.flutter.io/path_provider'), (_) async => dir.path);
  // Ads: consent can't be asked here, as on a phone without Google Play. The app must open anyway.
  t.binding.defaultBinaryMessenger.setMockMessageHandler('plugins.flutter.io/google_mobile_ads/ump',
      (_) async => const StandardMethodCodec().encodeErrorEnvelope(code: '1'));
  await t.runAsync(_loadFonts);
  final hub = (await t.runAsync(() => Hub.start(config)))!;
  await t.pumpWidget(RepaintBoundary(key: _shot, child: app(hub)));
  await settle(t);
}

/// Lets real file reads finish, then draws the result.
Future<void> settle(WidgetTester t) async {
  for (var i = 0; i < 10; i++) {
    await t.runAsync(() => Future<void>.delayed(const Duration(milliseconds: 30)));
    await t.pump(const Duration(milliseconds: 100));
  }
}

final _shot = GlobalKey();

/// The fonts the app ships with; tests otherwise draw every letter as a box.
Future<void> _loadFonts() async {
  for (final f in jsonDecode(await rootBundle.loadString('FontManifest.json')) as List) {
    final loader = FontLoader(f['family'] as String);
    for (final a in f['fonts'] as List) {
      loader.addFont(rootBundle.load(a['asset'] as String));
    }
    await loader.load();
  }
}

/// Saves a picture of the screen when the SHOTS environment variable names a folder.
Future<void> shot(WidgetTester t, String name) async {
  final dir = Platform.environment['SHOTS'];
  if (dir == null) return;
  await t.runAsync(() async {
    final image = await (_shot.currentContext!.findRenderObject()! as RenderRepaintBoundary).toImage(pixelRatio: 2);
    final png = await image.toByteData(format: ui.ImageByteFormat.png);
    await File('$dir/$name.png').writeAsBytes(png!.buffer.asUint8List());
  });
}
