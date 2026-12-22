/// Settings set per app in the admin (App settings), delivered in manifest.json.
/// Every value has a safe default so the app works before the first sync.
class RemoteSettings {
  RemoteSettings(Map<String, dynamic> manifest) : _c = Map<String, dynamic>.from(manifest['config'] ?? const {});
  final Map<String, dynamic> _c;

  /// Full-screen ads allowed per app session. 0 turns them off.
  int get interstitialCap => (_c['interstitial_cap'] as num?)?.toInt() ?? 1;

  /// Seconds before the first full-screen ad may show.
  int get interstitialDelaySeconds => (_c['interstitial_delay_s'] as num?)?.toInt() ?? 120;

  bool get bannersOn => _c['banners_on'] as bool? ?? true;

  /// Your other apps, shown when AdMob has nothing to fill: [{"name","package","tagline"}].
  List<Map<String, dynamic>> get houseAds => List<Map<String, dynamic>>.from(_c['house_ads'] ?? const []);

  /// Below this version the app asks the user to update.
  String? get minVersion => _c['min_version'] as String?;

  /// Shows a message and stops the app's main feature (for a broken data source or a policy issue).
  String? get killSwitchMessage => _c['kill_switch'] as String?;

  /// Sessions before the rating prompt may appear.
  int get ratePromptAfterSessions => (_c['rate_after_sessions'] as num?)?.toInt() ?? 4;

  static bool isOlder(String current, String min) {
    List<int> p(String v) => v.split('+').first.split('.').map((s) => int.tryParse(s) ?? 0).toList();
    final a = p(current), b = p(min);
    for (var i = 0; i < 3; i++) {
      final x = i < a.length ? a[i] : 0, y = i < b.length ? b[i] : 0;
      if (x != y) return x < y;
    }
    return false;
  }
}
