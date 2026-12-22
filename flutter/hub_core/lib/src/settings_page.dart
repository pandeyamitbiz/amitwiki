import 'package:flutter/material.dart';

import 'hub.dart';
import 'legal.dart';

/// Every app's settings screen. [extra] holds the app's own rows, shown first.
class HubSettingsPage extends StatelessWidget {
  const HubSettingsPage({super.key, required this.hub, this.extra = const []});
  final Hub hub;
  final List<Widget> extra;

  static Future<void> open(BuildContext context, Hub hub, {List<Widget> extra = const []}) =>
      Navigator.push(context, MaterialPageRoute(builder: (_) => HubSettingsPage(hub: hub, extra: extra)));

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Settings')),
        body: ListView(children: [
          ...extra,
          ListTile(
            leading: const Icon(Icons.chat_bubble_outline),
            title: const Text('Send feedback'),
            onTap: () => hub.feedback.open(context),
          ),
          HubLegalTiles(config: hub.config, onPrivacyChoices: hub.ads.showPrivacyOptions),
          ListTile(
            leading: const Icon(Icons.article_outlined),
            title: const Text('Open-source licences'),
            onTap: () => showLicensePage(context: context),
          ),
        ]),
      );
}
