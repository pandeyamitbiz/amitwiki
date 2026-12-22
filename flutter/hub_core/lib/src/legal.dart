import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

import 'hub_config.dart';

/// Settings rows that open this app's own privacy and terms pages on the hub.
/// Play requires a privacy policy that names the app and the developer; the hub makes one per app.
class HubLegalTiles extends StatelessWidget {
  const HubLegalTiles({super.key, required this.config, this.onPrivacyChoices});
  final HubConfig config;
  final VoidCallback? onPrivacyChoices;

  @override
  Widget build(BuildContext context) {
    // The pages live on the hub site, so there is nothing to open until it has its real address.
    final soon = config.isLive ? null : const Text('Opens once the hub site is live');
    return Column(children: [
        ListTile(
          leading: const Icon(Icons.policy_outlined),
          title: const Text('Privacy policy'),
          subtitle: soon,
          enabled: config.isLive,
          onTap: () => launchUrl(Uri.parse(config.privacyUrl)),
        ),
        ListTile(
          leading: const Icon(Icons.description_outlined),
          title: const Text('Terms of use'),
          subtitle: soon,
          enabled: config.isLive,
          onTap: () => launchUrl(Uri.parse(config.termsUrl)),
        ),
        if (onPrivacyChoices != null)
          ListTile(
            leading: const Icon(Icons.tune_outlined),
            title: const Text('Ad privacy choices'),
            onTap: onPrivacyChoices,
          ),
      ]);
  }
}
