import 'dart:convert';
import 'dart:io';
import 'dart:ui' as ui;

import 'package:flutter/services.dart' show rootBundle;
import 'package:http/http.dart' as http;
import 'package:package_info_plus/package_info_plus.dart';
import 'package:path_provider/path_provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:uuid/uuid.dart';

import 'hub_config.dart';

/// Talks to the hub: content files from the CDN (cached on the phone, works
/// offline) and the few API calls that send something back. Until the first download, content comes
/// from the starter files in the app's own assets/hub folder (made by flutter/tool/bundle_data.py).
class HubClient {
  HubClient(this.config, {http.Client? httpClient}) : _http = httpClient ?? http.Client();

  final HubConfig config;
  final http.Client _http;
  late final String installId;
  late final Directory _cacheDir;
  Map<String, dynamic> manifest = const {};

  Map<String, String> get _headers => {'X-App-Key': config.appKey, 'Content-Type': 'application/json'};

  Future<void> init() async {
    final prefs = await SharedPreferences.getInstance();
    installId = prefs.getString('hub_install_id') ?? const Uuid().v4();
    await prefs.setString('hub_install_id', installId);
    _cacheDir = Directory('${(await getApplicationSupportDirectory()).path}/hub');
    await _cacheDir.create(recursive: true);
    manifest = await _readJson('manifest.json') ?? const {};
  }

  /// Downloads the manifest, then only the files whose checksum changed.
  /// Returns true when something new arrived. Never throws: offline is normal.
  Future<bool> sync() async {
    if (!config.isLive) return false;
    try {
      final res = await _http.get(Uri.parse(config.manifestUrl)).timeout(const Duration(seconds: 8));
      if (res.statusCode != 200) return false;
      final fresh = jsonDecode(res.body) as Map<String, dynamic>;
      if (fresh['version'] == manifest['version']) return false;
      final old = {for (final f in (manifest['files'] as List? ?? [])) f['path']: f['sha']};
      for (final f in (fresh['files'] as List)) {
        if (old[f['path']] == f['sha'] && await _file(f['path']).exists()) continue;
        final body = await _http.get(Uri.parse(config.fileUrl(f['path']))).timeout(const Duration(seconds: 20));
        if (body.statusCode != 200) return false; // keep the old manifest; try again next launch
        await _file(f['path']).create(recursive: true);
        await _file(f['path']).writeAsBytes(body.bodyBytes);
      }
      await _file('manifest.json').writeAsString(res.body); // last, so the cache is never half-updated
      manifest = fresh;
      return true;
    } catch (_) {
      return false;
    }
  }

  /// Wiki content for one language, falling back to English.
  Future<List<Map<String, dynamic>>> entities({String? locale}) async {
    final lang = locale ?? ui.PlatformDispatcher.instance.locale.languageCode;
    final data = await _content('content/$lang.json') ?? await _content('content/en.json');
    return List<Map<String, dynamic>>.from(data?['entities'] ?? const []);
  }

  Future<List<Map<String, dynamic>>> dataset(String slug) async {
    final data = await _content('datasets/$slug.json');
    return List<Map<String, dynamic>>.from(data?['rows'] ?? const []);
  }

  Future<void> registerInstall() async {
    if (!config.isLive) return;
    final info = await PackageInfo.fromPlatform();
    final locale = ui.PlatformDispatcher.instance.locale;
    await _post('/v1/installs', {
      'install_id': installId,
      'platform': Platform.isIOS ? 'ios' : 'android',
      'country': locale.countryCode,
      'locale': locale.toLanguageTag(),
      'app_version': info.version,
    });
  }

  Future<bool> sendFeedback({int? rating, String? message}) async {
    final info = await PackageInfo.fromPlatform();
    return _post('/v1/feedback',
        {'install_id': installId, 'rating': rating, 'message': message, 'app_version': info.version});
  }

  /// Data that changes within minutes. Prefer [dataset] for everything else.
  Future<List<Map<String, dynamic>>> live(String slug) async {
    if (!config.isLive) return const [];
    try {
      final res = await _http.get(Uri.parse('${config.apiBase}/v1/live/$slug'), headers: _headers);
      if (res.statusCode != 200) return const [];
      return List<Map<String, dynamic>>.from(jsonDecode(res.body)['rows']);
    } catch (_) {
      return const [];
    }
  }

  Future<bool> _post(String path, Map<String, dynamic> body) async {
    if (!config.isLive) return false;
    try {
      final res = await _http
          .post(Uri.parse('${config.apiBase}$path'), headers: _headers, body: jsonEncode(body))
          .timeout(const Duration(seconds: 8));
      return res.statusCode < 300;
    } catch (_) {
      return false;
    }
  }

  File _file(String path) => File('${_cacheDir.path}/$path');

  /// The downloaded file if there is one, or else the starter file that came with the app.
  Future<Map<String, dynamic>?> _content(String path) async {
    final downloaded = await _readJson(path);
    if (downloaded != null) return downloaded;
    try {
      return jsonDecode(await rootBundle.loadString('assets/hub/$path')) as Map<String, dynamic>;
    } catch (_) {
      return null; // not every app or language has a starter file
    }
  }

  Future<Map<String, dynamic>?> _readJson(String path) async {
    final f = _file(path);
    if (!await f.exists()) return null;
    try {
      return jsonDecode(await f.readAsString()) as Map<String, dynamic>;
    } catch (_) {
      return null;
    }
  }
}
