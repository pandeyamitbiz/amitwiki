import 'package:firebase_core/firebase_core.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart' show rootBundle;
import 'package:package_info_plus/package_info_plus.dart';

import 'ads.dart';
import 'analytics.dart';
import 'feedback.dart';
import 'hub_client.dart';
import 'hub_config.dart';
import 'pro.dart';
import 'remote_settings.dart';

/// One call at start-up wires everything. Usage:
///   final hub = await Hub.start(const HubConfig(appSlug: 'flight-delay', appKey: 'hk_...'));
class Hub {
  Hub._(this.config, this.client, this.settings, this.ads, this.pro, this.feedback, this.analytics);

  final HubConfig config;
  final HubClient client;
  RemoteSettings settings;
  final HubAds ads;
  final HubPro? pro;
  final HubFeedback feedback;
  final HubAnalytics analytics;

  bool needsUpdate = false;
  String? get stopMessage => settings.killSwitchMessage;

  static Future<Hub> start(HubConfig config) async {
    LicenseRegistry.addLicense(() async* {
      for (final font in ['Inter', 'SpaceGrotesk', 'PlusJakartaSans']) {
        yield LicenseEntryWithLineBreaks([font], await rootBundle.loadString('packages/hub_core/fonts/OFL-$font.txt'));
      }
    });
    // Needs the app's own google-services.json. Without it (test builds) the app runs with no analytics.
    var firebase = true;
    try {
      await Firebase.initializeApp();
    } catch (_) {
      firebase = false;
    }
    final client = HubClient(config);
    await client.init();
    final settings = RemoteSettings(client.manifest);
    final pro = config.revenueCatKey == null
        ? null
        : HubPro(apiKey: config.revenueCatKey!, entitlement: config.proEntitlement);
    final hub = Hub._(
      config,
      client,
      settings,
      HubAds(settings: settings, bannerUnitId: config.bannerUnitId, interstitialUnitId: config.interstitialUnitId),
      pro,
      HubFeedback(client, askAfterSessions: settings.ratePromptAfterSessions),
      HubAnalytics(config.appSlug, enabled: firebase),
    );
    await pro?.init(client.installId);
    hub.ads.disabled = pro?.isPro ?? false;
    await hub.feedback.countSession();
    await hub._checkVersion();
    // Network work, and the ad consent form, wait until the first frame can draw: the content on the
    // phone is already usable, and a slow connection must not leave a blank screen.
    hub._background();
    hub.ads.init();
    return hub;
  }

  Future<void> _checkVersion() async {
    final min = settings.minVersion;
    if (min == null) return;
    final v = (await PackageInfo.fromPlatform()).version;
    needsUpdate = RemoteSettings.isOlder(v, min);
  }

  Future<void> _background() async {
    client.registerInstall();
    if (await client.sync()) {
      settings = RemoteSettings(client.manifest);
      ads.settings = settings;
      await _checkVersion();
    }
  }
}
