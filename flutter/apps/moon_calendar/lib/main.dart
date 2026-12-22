import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:hub_core/hub_core.dart';

import 'moon.dart';

// Replace the app key (admin: Apps > Moon Calendar > Make a new key) and the
// Google TEST ad unit IDs before release.
const config = HubConfig(
  appSlug: 'moon-calendar',
  appKey: 'hk_replace_me',
  bannerUnitId: 'ca-app-pub-3940256099942544/6300978111',
  interstitialUnitId: 'ca-app-pub-3940256099942544/1033173712',
  // revenueCatKey: 'goog_...', // Pro: full moon reminders and a home screen widget
);

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final hub = await Hub.start(config);
  runApp(MoonApp(hub: hub));
}

class MoonApp extends StatelessWidget {
  const MoonApp({super.key, required this.hub});
  final Hub hub;
  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Moon Calendar',
        debugShowCheckedModeBanner: false,
        // Deep navy with off-white: a night look, unlike the other hub apps.
        theme: hubTheme(main: HubPalette.navy, accent: HubPalette.saffron, brightness: Brightness.light, heading: HubHeadingFont.plusJakartaSans),
        darkTheme: hubTheme(main: HubPalette.offWhite, accent: HubPalette.saffron, heading: HubHeadingFont.plusJakartaSans),
        themeMode: ThemeMode.dark,
        home: hub.stopMessage != null
            ? Scaffold(body: Center(child: Padding(padding: const EdgeInsets.all(32), child: Text(hub.stopMessage!))))
            : MoonScreen(hub: hub),
      );
}

class MoonScreen extends StatefulWidget {
  const MoonScreen({super.key, required this.hub});
  final Hub hub;
  @override
  State<MoonScreen> createState() => _MoonScreenState();
}

class _MoonScreenState extends State<MoonScreen> {
  List<Phase> _phases = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final y = DateTime.now().year;
    // Last year's list holds the new moon before 1 January, next year's the one after 31 December.
    final rows = [
      ...await widget.hub.client.dataset('moon-phases-${y - 1}'),
      ...await widget.hub.client.dataset('moon-phases-$y'),
      ...await widget.hub.client.dataset('moon-phases-${y + 1}'),
    ];
    setState(() => _phases = [
          for (final r in rows) Phase(DateTime.parse(r['utc'] as String), r['phase'] as String, (r['name'] ?? '') as String),
        ]..sort((a, b) => a.utc.compareTo(b.utc)));
  }

  String _when(DateTime utc) {
    final t = utc.toLocal();
    const wd = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    const mo = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    return '${wd[t.weekday - 1]} ${t.day} ${mo[t.month - 1]}, ${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';
  }

  @override
  Widget build(BuildContext context) {
    final hub = widget.hub;
    final th = Theme.of(context);
    final now = DateTime.now().toUtc();
    final age = moonAge(now, _phases);
    final upcoming = _phases.where((p) => p.utc.isAfter(now)).take(8).toList();
    final nextFull = upcoming.where((p) => p.kind == 'full').firstOrNull;
    return Scaffold(
      appBar: AppBar(title: const Text('Moon Calendar'), actions: [
        IconButton(
          icon: const Icon(Icons.settings_outlined),
          onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => _Settings(hub: hub))),
        ),
      ]),
      body: RefreshIndicator(
        onRefresh: () async {
          await hub.client.sync();
          await _load();
        },
        child: ListView(padding: const EdgeInsets.all(24), children: [
          if (age == null)
            const Text('Moon data for this year is not on the phone yet. Pull down to refresh.')
          else ...[
            Center(child: SizedBox(width: 200, height: 200, child: CustomPaint(painter: MoonPainter(age)))),
            const SizedBox(height: 24),
            Center(child: Text('${(illumination(age) * 100).round()}% lit tonight', style: th.textTheme.headlineSmall)),
          ],
          if (nextFull != null) ...[
            const SizedBox(height: 24),
            Card(
              child: ListTile(
                title: Text('Next full moon: ${nextFull.label}'),
                subtitle: Text(_when(nextFull.utc)),
              ),
            ),
          ],
          const SizedBox(height: 16),
          Text('Coming up', style: th.textTheme.titleLarge),
          for (final p in upcoming)
            ListTile(contentPadding: EdgeInsets.zero, title: Text(p.label), trailing: Text(_when(p.utc))),
          Text('Times are in your phone\'s time zone.', style: th.textTheme.bodySmall),
        ]),
      ),
      bottomNavigationBar: hub.ads.banner(),
    );
  }
}

/// Lit part of the disc drawn from the age: flat shapes, no images.
class MoonPainter extends CustomPainter {
  MoonPainter(this.age);
  final double age;
  @override
  void paint(Canvas canvas, Size size) {
    final r = size.width / 2, c = Offset(r, r);
    canvas.drawCircle(c, r, Paint()..color = const Color(0xFF2B3B57));
    final k = math.cos(2 * math.pi * age), waxing = age < 0.5;
    final path = Path()..moveTo(r, 0);
    // outer edge: the lit limb (right side when waxing, left when waning)
    path.arcToPoint(Offset(r, 2 * r), radius: Radius.circular(r), clockwise: waxing);
    // inner edge: the terminator, an ellipse half
    path.arcToPoint(Offset(r, 0), radius: Radius.elliptical(k.abs() * r + 0.01, r), clockwise: (k > 0) != waxing);
    canvas.drawPath(path, Paint()..color = const Color(0xFFF3E9D2));
  }

  @override
  bool shouldRepaint(MoonPainter old) => old.age != age;
}

class _Settings extends StatelessWidget {
  const _Settings({required this.hub});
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
