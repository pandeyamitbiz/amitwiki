import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:hub_core/hub_core.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:timezone/data/latest_all.dart' as tzdata;

import 'overlap.dart';

// Replace the app key (admin: Apps > Meeting Time > Make a new key) and the
// Google TEST ad unit IDs before release.
const config = HubConfig(
  appSlug: 'meeting-time',
  appKey: 'hk_replace_me',
  bannerUnitId: 'ca-app-pub-3940256099942544/6300978111',
  interstitialUnitId: 'ca-app-pub-3940256099942544/1033173712',
  // revenueCatKey: 'goog_...', // Pro: saved teams and calendar invites
);

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  tzdata.initializeTimeZones();
  final hub = await Hub.start(config);
  runApp(MeetingTimeApp(hub: hub));
}

class MeetingTimeApp extends StatelessWidget {
  const MeetingTimeApp({super.key, required this.hub});
  final Hub hub;
  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Meeting Time',
        debugShowCheckedModeBanner: false,
        // Deep navy with terracotta: its own look, unlike Long Weekends.
        theme: hubTheme(main: HubPalette.navy, accent: HubPalette.terracotta, brightness: Brightness.light, heading: HubHeadingFont.plusJakartaSans),
        darkTheme: hubTheme(main: HubPalette.terracotta, accent: HubPalette.saffron, heading: HubHeadingFont.plusJakartaSans),
        themeMode: ThemeMode.dark,
        home: hub.stopMessage != null
            ? Scaffold(body: Center(child: Padding(padding: const EdgeInsets.all(32), child: Text(hub.stopMessage!))))
            : PlannerScreen(hub: hub),
      );
}

class City {
  City(this.slug, this.name, this.zone);
  final String slug, name, zone;
}

class PlannerScreen extends StatefulWidget {
  const PlannerScreen({super.key, required this.hub});
  final Hub hub;
  @override
  State<PlannerScreen> createState() => _PlannerScreenState();
}

class _PlannerScreenState extends State<PlannerScreen> {
  List<City> _all = [];
  List<City> _picked = [];
  DateTime _day = DateTime.now();

  @override
  void initState() {
    super.initState();
    _init();
  }

  Future<void> _init() async {
    final rows = await widget.hub.client.dataset('tz-cities');
    _all = [for (final r in rows) City(r['slug'], r['city'], r['zone'])]..sort((a, b) => a.name.compareTo(b.name));
    final saved = (await SharedPreferences.getInstance()).getStringList('mt_cities') ?? ['new-york', 'london', 'berlin'];
    setState(() => _picked = [for (final s in saved) ..._all.where((c) => c.slug == s)]);
  }

  Future<void> _save() async =>
      (await SharedPreferences.getInstance()).setStringList('mt_cities', _picked.map((c) => c.slug).toList());

  Future<void> _addCity() async {
    final c = await showSearch<City?>(context: context, delegate: _CitySearch(_all));
    if (c != null && !_picked.contains(c) && _picked.length < 5) {
      setState(() => _picked.add(c));
      _save();
      widget.hub.analytics.toolUsed('add_city');
    }
  }

  Future<void> _copy(HourRow r) async {
    await Clipboard.setData(ClipboardData(text: meetingText([for (final c in _picked) c.name], r)));
    widget.hub.analytics.toolUsed('copy_time');
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Copied. Paste it into your message.')));
  }

  String _hm(DateTime t) => '${t.hour.toString().padLeft(2, '0')}:${t.minute.toString().padLeft(2, '0')}';

  @override
  Widget build(BuildContext context) {
    final hub = widget.hub;
    final t = Theme.of(context);
    final rows = _picked.isEmpty ? <HourRow>[] : dayGrid(_picked.map((c) => c.zone).toList(), _day);
    final shared = rows.where((r) => r.allAtWork).length;
    return Scaffold(
      appBar: AppBar(title: const Text('Meeting Time'), actions: [
        IconButton(
          icon: const Icon(Icons.calendar_today_outlined),
          onPressed: () async {
            final d = await showDatePicker(context: context, initialDate: _day,
                firstDate: DateTime(_day.year - 1), lastDate: DateTime(_day.year + 2));
            if (d != null) setState(() => _day = d);
          },
        ),
        IconButton(
          icon: const Icon(Icons.settings_outlined),
          tooltip: 'Settings',
          onPressed: () => HubSettingsPage.open(context, hub),
        ),
      ]),
      floatingActionButton: FloatingActionButton.extended(
        onPressed: _addCity, icon: const Icon(Icons.add), label: const Text('Add city')),
      body: Column(children: [
        Padding(
          padding: const EdgeInsets.all(16),
          child: Text(
            _picked.length < 2
                ? 'Add at least two cities.'
                : shared > 0
                    ? '$shared hour${shared > 1 ? 's' : ''} work for everyone on this day.'
                    : 'No shared working hour on this day.',
            style: t.textTheme.titleLarge,
          ),
        ),
        if (_picked.length > 1)
          Padding(
            padding: const EdgeInsets.fromLTRB(16, 0, 16, 8),
            child: Align(alignment: Alignment.centerLeft, child: Text('Tap an hour to copy it for everyone.', style: t.textTheme.bodySmall)),
          ),
        SizedBox(
          height: 48,
          child: ListView(scrollDirection: Axis.horizontal, padding: const EdgeInsets.symmetric(horizontal: 16), children: [
            for (final c in _picked)
              Padding(
                padding: const EdgeInsets.only(right: 8),
                child: InputChip(label: Text(c.name), onDeleted: () {
                  setState(() => _picked.remove(c));
                  _save();
                }),
              ),
          ]),
        ),
        Expanded(
          child: ListView.builder(
            padding: const EdgeInsets.fromLTRB(16, 8, 16, 96),
            itemCount: rows.length,
            itemBuilder: (_, i) {
              final r = rows[i];
              return InkWell(
                onTap: () => _copy(r),
                child: Container(
                margin: const EdgeInsets.only(bottom: 4),
                decoration: BoxDecoration(
                  borderRadius: BorderRadius.circular(8),
                  color: r.allAtWork ? t.colorScheme.secondary.withValues(alpha: 0.25) : null,
                ),
                padding: const EdgeInsets.symmetric(vertical: 8),
                child: Row(children: [
                  for (final time in r.times)
                    Expanded(
                      child: Text(_hm(time),
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontWeight: r.allAtWork ? FontWeight.w700 : FontWeight.w400,
                            color: atWork(time) ? null : t.colorScheme.onSurface.withValues(alpha: 0.5),
                          )),
                    ),
                ]),
              ));
            },
          ),
        ),
        hub.ads.banner(),
      ]),
    );
  }
}

class _CitySearch extends SearchDelegate<City?> {
  _CitySearch(this.cities);
  final List<City> cities;
  @override
  List<Widget> buildActions(BuildContext context) => [IconButton(icon: const Icon(Icons.clear), onPressed: () => query = '')];
  @override
  Widget buildLeading(BuildContext context) => IconButton(icon: const Icon(Icons.arrow_back), onPressed: () => close(context, null));
  @override
  Widget buildResults(BuildContext context) => buildSuggestions(context);
  @override
  Widget buildSuggestions(BuildContext context) {
    final hits = cities.where((c) => c.name.toLowerCase().contains(query.toLowerCase())).toList();
    return ListView(children: [
      for (final c in hits) ListTile(title: Text(c.name), subtitle: Text(c.zone), onTap: () => close(context, c)),
    ]);
  }
}
