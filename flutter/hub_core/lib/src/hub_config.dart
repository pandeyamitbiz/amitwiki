/// Everything that differs between apps, passed in once at start-up.
class HubConfig {
  const HubConfig({
    required this.appSlug,
    required this.appKey,
    this.apiBase = 'https://api.yourhub.com',
    this.cdnBase = 'https://cdn.yourhub.com',
    this.siteBase = 'https://yourhub.com',
    this.revenueCatKey,
    this.bannerUnitId,
    this.interstitialUnitId,
    this.proEntitlement = 'pro',
  });

  /// Matches apps.slug in the database and the CDN folder v1/<slug>/.
  final String appSlug;

  /// From the admin (Apps > Make a new key). Identifies the app; not a secret.
  final String appKey;
  final String apiBase;
  final String cdnBase;
  final String siteBase;

  /// Only hero apps with a paid tier set this.
  final String? revenueCatKey;
  final String? bannerUnitId;
  final String? interstitialUnitId;
  final String proEntitlement;

  /// False while the addresses above are still the placeholders. The app then runs on its bundled
  /// data and sends nothing, because yourhub.com is not ours.
  bool get isLive => ![apiBase, cdnBase, siteBase].any((u) => u.contains('yourhub.com'));

  String get manifestUrl => '$cdnBase/v1/$appSlug/manifest.json';
  String fileUrl(String path) => '$cdnBase/v1/$appSlug/$path';
  String get privacyUrl => '$siteBase/apps/$appSlug/privacy';
  String get termsUrl => '$siteBase/apps/$appSlug/terms';
  String get appPageUrl => '$siteBase/apps/$appSlug';
}
