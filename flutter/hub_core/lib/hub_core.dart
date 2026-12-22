/// Shared plumbing for every app on the hub. Each app adds its own function,
/// screens and theme on top; this package never decides how an app looks.
library hub_core;

export 'src/hub_config.dart';
export 'src/hub.dart';
export 'src/hub_client.dart';
export 'src/remote_settings.dart';
export 'src/ads.dart';
export 'src/pro.dart';
export 'src/feedback.dart';
export 'src/analytics.dart';
export 'src/legal.dart';
export 'src/hub_theme.dart';
export 'src/settings_page.dart';
