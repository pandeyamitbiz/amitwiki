import 'dart:async';

import 'package:flutter/material.dart';
import 'package:google_mobile_ads/google_mobile_ads.dart';
import 'package:url_launcher/url_launcher.dart';

import 'remote_settings.dart';

/// AdMob with consent first (EEA/UK through Google's UMP form), a banner widget,
/// and at most [RemoteSettings.interstitialCap] full-screen ads per session.
class HubAds {
  HubAds({required this.settings, this.bannerUnitId, this.interstitialUnitId});

  RemoteSettings settings;
  final String? bannerUnitId;
  final String? interstitialUnitId;
  bool disabled = false; // set true when the user has Pro
  int _shown = 0;
  final DateTime _sessionStart = DateTime.now();
  InterstitialAd? _interstitial;
  final _ready = ValueNotifier(false);

  /// Ask for consent where required, then start the SDK. Safe to call once at launch.
  Future<void> init() async {
    try {
      await _start();
    } catch (_) {
      // No ads this session; the app itself must keep working.
    }
  }

  Future<void> _start() async {
    final done = Completer<void>();
    ConsentInformation.instance.requestConsentInfoUpdate(
      ConsentRequestParameters(),
      () => ConsentForm.loadAndShowConsentFormIfRequired((_) => done.complete()),
      (_) => done.complete(),
    );
    await done.future.timeout(const Duration(seconds: 15), onTimeout: () {});
    if (!await ConsentInformation.instance.canRequestAds()) return;
    await MobileAds.instance.initialize();
    _ready.value = true;
    _loadInterstitial();
  }

  /// Lets users change their choice later (required in the EEA/UK); put it in Settings.
  Future<void> showPrivacyOptions() async {
    ConsentForm.showPrivacyOptionsForm((_) {});
  }

  void _loadInterstitial() {
    if (!_ready.value || disabled || interstitialUnitId == null || settings.interstitialCap == 0) return;
    InterstitialAd.load(
      adUnitId: interstitialUnitId!,
      request: const AdRequest(),
      adLoadCallback: InterstitialAdLoadCallback(
        onAdLoaded: (ad) => _interstitial = ad,
        onAdFailedToLoad: (_) => _interstitial = null,
      ),
    );
  }

  /// Call at a natural break (after a result, never mid-task). Shows only if the cap and delay allow.
  void maybeShowInterstitial() {
    final waited = DateTime.now().difference(_sessionStart).inSeconds >= settings.interstitialDelaySeconds;
    if (disabled || !waited || _shown >= settings.interstitialCap || _interstitial == null) return;
    _interstitial!.fullScreenContentCallback = FullScreenContentCallback(
      onAdDismissedFullScreenContent: (ad) {
        ad.dispose();
        _interstitial = null;
        _loadInterstitial();
      },
    );
    _interstitial!.show();
    _shown++;
  }

  Widget banner() {
    if (disabled || !settings.bannersOn || bannerUnitId == null) return const SizedBox.shrink();
    // Built again once ads are ready, which can be after the first screen shows.
    return ValueListenableBuilder(
      valueListenable: _ready,
      builder: (_, ready, __) =>
          _HubBanner(key: ValueKey(ready), unitId: bannerUnitId!, ready: ready, houseAds: settings.houseAds),
    );
  }
}

class _HubBanner extends StatefulWidget {
  const _HubBanner({super.key, required this.unitId, required this.ready, required this.houseAds});
  final String unitId;
  final bool ready;
  final List<Map<String, dynamic>> houseAds;
  @override
  State<_HubBanner> createState() => _HubBannerState();
}

class _HubBannerState extends State<_HubBanner> {
  BannerAd? _ad;
  bool _failed = false;

  @override
  void initState() {
    super.initState();
    if (!widget.ready) {
      _failed = true;
      return;
    }
    _ad = BannerAd(
      adUnitId: widget.unitId,
      size: AdSize.banner,
      request: const AdRequest(),
      listener: BannerAdListener(
        onAdLoaded: (_) => setState(() {}),
        onAdFailedToLoad: (ad, _) {
          ad.dispose();
          setState(() => _failed = true);
        },
      ),
    )..load();
  }

  @override
  void dispose() {
    _ad?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    // House ad for one of your own apps when AdMob has nothing to show.
    if (_failed) {
      if (widget.houseAds.isEmpty) return const SizedBox(height: 50);
      final h = widget.houseAds[DateTime.now().minute % widget.houseAds.length];
      return SizedBox(
        height: 50,
        child: ListTile(
          dense: true,
          title: Text(h['name'] ?? ''),
          subtitle: Text(h['tagline'] ?? ''),
          trailing: const Icon(Icons.open_in_new, size: 18),
          onTap: () => launchUrl(Uri.parse('https://play.google.com/store/apps/details?id=${h['package']}'),
              mode: LaunchMode.externalApplication),
        ),
      );
    }
    return SizedBox(height: 50, child: _ad == null ? null : AdWidget(ad: _ad!));
  }
}
