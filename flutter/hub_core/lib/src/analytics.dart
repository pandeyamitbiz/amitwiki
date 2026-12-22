import 'package:firebase_analytics/firebase_analytics.dart';

/// Firebase Analytics with one shared naming scheme across all apps,
/// so your Google numbers dashboard can compare them.
/// Events: tool_used(tool), result_shown(tool), pro_viewed, pro_bought, feedback_sent.
class HubAnalytics {
  HubAnalytics(this.appSlug);
  final String appSlug;
  final _fa = FirebaseAnalytics.instance;

  Future<void> log(String name, [Map<String, Object>? params]) =>
      _fa.logEvent(name: name, parameters: {'hub_app': appSlug, ...?params});

  Future<void> toolUsed(String tool) => log('tool_used', {'tool': tool});
  Future<void> resultShown(String tool) => log('result_shown', {'tool': tool});
}
