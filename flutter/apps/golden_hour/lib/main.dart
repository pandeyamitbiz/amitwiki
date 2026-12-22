import 'package:flutter/material.dart';
import 'package:hub_core/hub_core.dart';
import 'package:hub_reminders/hub_reminders.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:timezone/data/latest_all.dart' as tzdata;
import 'package:timezone/timezone.dart' as tz;

import 'reminders.dart';
import 'sun_calc.dart';

final reminders = HubReminders('Golden hour reminders');

// Replace the app key (admin: Apps > Golden Hour > Make a new key) and the
// Google TEST ad unit IDs before release.
const config = HubConfig(
  appSlug: 'golden-hour',
  appKey: 'hk_replace_me',
  bannerUnitId: 'ca-app-pub-3940256099942544/6300978111',
  interstitialUnitId: 'ca-app-pub-3940256099942544/1033173712',
  // revenueCatKey: 'goog_...', // Pro: reminders before golden hour, any location by GPS
);

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  tzdata.initializeTimeZones();
  final hub = await Hub.start(config);
  runApp(GoldenHourApp(hub: hub));
}

class GoldenHourApp extends StatelessWidget {
  const GoldenHourApp({super.key, required this.hub});
  final Hub hub;
  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Golden Hour',
        debugShowCheckedModeBanner: false,
        // Saffron with terracotta: warm light, unlike the other hub apps.
        theme: hubTheme(main: HubPalette.saffron, accent: HubPalette.terracotta, brightness: Brightness.light),
        darkTheme: hubTheme(main: HubPalette.saffron, accent: HubPalette.terracotta),
        themeMode: ThemeMode.dark,
        home: hub.stopMessage != null
            ? Scaffold(body: Center(child: Padding(padding: const EdgeInsets.all(32), child: Text(hub.stopMessage!))))
            : SunScreen(hub: hub),
      );
}

class Place {
  Place(this.slug, this.name, this.zone, this.lat, this.lon);
  final String slug, name, zone;
  final double lat, lon;
}

class SunScreen extends StatefulWidget {
  const SunScreen({super.key, required this.hub});
  final Hub hub;
  @override
  State<SunScreen> createState() => _SunScreenState();
}

class _SunScreenState extends State<SunScreen> {
  List<Place> _places = [];
  Place? _place;
  DateTime _day = DateTime.now();

  @override
  void initState() {
    super.initState();
    _init();
  }

  Future<void> _init() async {
    final rows = await widget.hub.client.dataset('sun-cities');
    _places = [
      for (final r in rows) Place(r['slug'], r['city'], r['zone'], (r['lat'] as num).toDouble(), (r['lon'] as num).toDouble()),
    ]..sort((a, b) => a.name.compareTo(b.name));
    final saved = (await SharedPreferences.getInstance()).getString('gh_city') ?? 'london';
    if (!mounted) return;
    setState(() => _place = _places.where((p) => p.slug == saved).firstOrNull ?? _places.firstOrNull);
    await reminders.plan(_reminders());
  }

  List<HubReminder> _reminders() {
    final p = _place;
    return p == null ? const [] : goldenHourReminders(p.name, p.zone, p.lat, p.lon, DateTime.now());
  }

  Map<String, DateTime?> _times() {
    final p = _place!;
    final loc = tz.getLocation(p.zone);
    final noon = tz.TZDateTime(loc, _day.year, _day.month, _day.day, 12).toUtc();
    return sunTimes(noon, p.lat, p.lon).map((k, v) => MapEntry(k, v == null ? null : tz.TZDateTime.from(v, loc)));
  }

  String _hm(DateTime? t) => t == null ? 'none' : '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';
  String _span(DateTime? a, DateTime? b) => (a == null || b == null) ? 'none' : '${_hm(a)} to ${_hm(b)}';

  @override
  Widget build(BuildContext context) {
    final hub = widget.hub;
    final th = Theme.of(context);
    if (_place == null) {
      return const Scaffold(body: Center(child: Text('Pull the latest city list by opening the app online once.')));
    }
    final t = _times();
    final tiles = [
      ('Evening golden hour', _span(t['golden_end_set'], t['golden_low_set'])),
      ('Sunset', _hm(t['sunrise_set'])),
      ('Evening blue hour', _span(t['golden_low_set'], t['blue_low_set'])),
      ('Sunrise', _hm(t['sunrise_rise'])),
      ('Morning golden hour', _span(t['golden_low_rise'], t['golden_end_rise'])),
      ('Morning blue hour', _span(t['blue_low_rise'], t['golden_low_rise'])),
    ];
    return Scaffold(
      appBar: AppBar(title: const Text('Golden Hour'), actions: [
        IconButton(
          icon: const Icon(Icons.settings_outlined),
          tooltip: 'Settings',
          onPressed: () => HubSettingsPage.open(context, hub, extra: [
            HubReminderSwitch(
              reminders: reminders,
              title: 'Remind me before golden hour',
              about: 'About 45 minutes before the evening golden hour in ${_place!.name}. Set 30 days ahead each time you open the app.',
              build: () async => _reminders(),
            ),
          ]),
        ),
      ]),
      body: Column(children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 0),
          child: Row(children: [
            Expanded(
              child: DropdownButton<Place>(
                isExpanded: true,
                value: _place,
                items: [for (final p in _places) DropdownMenuItem(value: p, child: Text(p.name))],
                onChanged: (p) async {
                  setState(() => _place = p);
                  (await SharedPreferences.getInstance()).setString('gh_city', p!.slug);
                  hub.analytics.toolUsed('city');
                  await reminders.plan(_reminders());
                },
              ),
            ),
            const SizedBox(width: 16),
            OutlinedButton.icon(
              icon: const Icon(Icons.calendar_today_outlined, size: 18),
              label: Text('${_day.day}/${_day.month}/${_day.year}'),
              onPressed: () async {
                final d = await showDatePicker(context: context, initialDate: _day,
                    firstDate: DateTime(_day.year - 1), lastDate: DateTime(_day.year + 2));
                if (d != null) setState(() => _day = d);
              },
            ),
          ]),
        ),
        Expanded(
          child: ListView(padding: const EdgeInsets.all(16), children: [
            for (final (label, value) in tiles)
              Card(
                child: ListTile(
                  title: Text(label, style: th.textTheme.bodyMedium),
                  subtitle: Text(value, style: th.textTheme.titleLarge),
                ),
              ),
            const SizedBox(height: 8),
            Text('Local time in ${_place!.name} (${_place!.zone}). Golden hour: sun 6° above to 4° below the horizon.',
                style: th.textTheme.bodySmall),
          ]),
        ),
        hub.ads.banner(),
      ]),
    );
  }
}
