import 'package:flutter/material.dart';
import 'package:hub_core/hub_core.dart';

// Per-app values. The app key comes from the admin (Apps > Make a new key).
// Ad unit IDs below are Google's public TEST units: replace them before release.
const config = HubConfig(
  appSlug: 'flight-delay',
  appKey: 'hk_replace_me',
  bannerUnitId: 'ca-app-pub-3940256099942544/6300978111',
  interstitialUnitId: 'ca-app-pub-3940256099942544/1033173712',
  // revenueCatKey: 'goog_...', // hero apps only
);

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final hub = await Hub.start(config);
  runApp(TemplateApp(hub: hub));
}

class TemplateApp extends StatelessWidget {
  const TemplateApp({super.key, required this.hub});
  final Hub hub;

  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Flight Delay Check',
        // Each app picks its own main colour and accent so no two apps look alike.
        theme: hubTheme(main: HubPalette.terracotta, accent: HubPalette.saffron, brightness: Brightness.light),
        darkTheme: hubTheme(main: HubPalette.terracotta, accent: HubPalette.saffron),
        themeMode: ThemeMode.dark,
        home: hub.stopMessage != null ? _Stopped(message: hub.stopMessage!) : HomeScreen(hub: hub),
      );
}

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key, required this.hub});
  final Hub hub;
  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  List<Map<String, dynamic>> _items = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final items = await widget.hub.client.entities();
    if (mounted) setState(() => _items = items);
  }

  @override
  Widget build(BuildContext context) {
    final hub = widget.hub;
    return Scaffold(
      appBar: AppBar(
        title: const Text('Flight Delay Check'),
        actions: [
          IconButton(
            icon: const Icon(Icons.settings_outlined),
            onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => SettingsScreen(hub: hub))),
          ),
        ],
      ),
      body: Column(children: [
        if (hub.needsUpdate)
          const MaterialBanner(content: Text('A newer version is available.'), actions: [SizedBox.shrink()]),
        Expanded(
          child: RefreshIndicator(
            onRefresh: () async {
              await hub.client.sync();
              await _load();
            },
            child: ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: _items.length,
              itemBuilder: (_, i) {
                final e = _items[i];
                return Card(
                  child: ListTile(
                    title: Text(e['name'] ?? ''),
                    subtitle: Text(e['summary'] ?? ''),
                    onTap: () {
                      // This is where the app's own function goes. Then a natural break:
                      hub.analytics.toolUsed('lookup');
                      hub.ads.maybeShowInterstitial();
                      hub.feedback.maybeAsk(context);
                    },
                  ),
                );
              },
            ),
          ),
        ),
        hub.ads.banner(),
      ]),
    );
  }
}

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key, required this.hub});
  final Hub hub;
  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Settings')),
        body: ListView(children: [
          ListTile(
            leading: const Icon(Icons.chat_bubble_outline),
            title: const Text('Send feedback'),
            onTap: () => hub.feedback.open(context),
          ),
          HubLegalTiles(config: hub.config, onPrivacyChoices: hub.ads.showPrivacyOptions),
        ]),
      );
}

class _Stopped extends StatelessWidget {
  const _Stopped({required this.message});
  final String message;
  @override
  Widget build(BuildContext context) =>
      Scaffold(body: Center(child: Padding(padding: const EdgeInsets.all(32), child: Text(message))));
}
