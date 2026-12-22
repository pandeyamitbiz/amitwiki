import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:hub_core/hub_core.dart';
import 'package:hub_reminders/hub_reminders.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'planner.dart';
import 'reminders.dart';

final reminders = HubReminders('Reminders to book leave');

// Replace the app key (admin: Apps > Long Weekends > Make a new key) and the
// Google TEST ad unit IDs before release.
const config = HubConfig(
  appSlug: 'long-weekends',
  appKey: 'hk_replace_me',
  bannerUnitId: 'ca-app-pub-3940256099942544/6300978111',
  interstitialUnitId: 'ca-app-pub-3940256099942544/1033173712',
  // revenueCatKey: 'goog_...', // Pro: calendar export and reminders
);

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final hub = await Hub.start(config);
  runApp(LongWeekendsApp(hub: hub));
}

class LongWeekendsApp extends StatelessWidget {
  const LongWeekendsApp({super.key, required this.hub});
  final Hub hub;
  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Long Weekends',
        debugShowCheckedModeBanner: false,
        // Forest green with saffron: its own look, unlike the other hub apps.
        theme: hubTheme(main: HubPalette.forest, accent: HubPalette.saffron, brightness: Brightness.light),
        darkTheme: hubTheme(main: HubPalette.forest, accent: HubPalette.saffron),
        themeMode: ThemeMode.dark,
        home: hub.stopMessage != null
            ? Scaffold(body: Center(child: Padding(padding: const EdgeInsets.all(32), child: Text(hub.stopMessage!))))
            : PlannerScreen(hub: hub),
      );
}

class PlannerScreen extends StatefulWidget {
  const PlannerScreen({super.key, required this.hub});
  final Hub hub;
  @override
  State<PlannerScreen> createState() => _PlannerScreenState();
}

class _PlannerScreenState extends State<PlannerScreen> {
  Map<String, String> _countries = {}; // code -> name, from the wiki content
  String _cc = 'US';
  int _year = DateTime.now().year + (DateTime.now().month == 12 ? 1 : 0);
  int _leave = 4;
  Map<DateTime, String> _holidays = {};
  List<Break> _breaks = [];
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _init();
  }

  Future<void> _init() async {
    final prefs = await SharedPreferences.getInstance();
    final entities = await widget.hub.client.entities();
    _countries = {
      for (final e in entities)
        if (e['type'] == 'country-holidays')
          (e['facts']['country_code'] as String): (e['name'] as String).replaceAll(' public holidays', ''),
    };
    final guess = ui.PlatformDispatcher.instance.locale.countryCode ?? 'US';
    _cc = prefs.getString('lw_country') ?? (_countries.containsKey(guess) ? guess : 'US');
    _leave = prefs.getInt('lw_leave') ?? _leave;
    await _load();
  }

  Future<void> _load() async {
    setState(() => _loading = true);
    _holidays = await _holidaysFrom(_year);
    _breaks = _bestFor(_year, _holidays);
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('lw_country', _cc);
    await prefs.setInt('lw_leave', _leave);
    if (!mounted) return;
    setState(() => _loading = false);
    await reminders.plan(await _reminders());
  }

  /// The holidays of [year] and the next one, so a break can run over New Year.
  Future<Map<DateTime, String>> _holidaysFrom(int year) async => {
        for (final y in [year, year + 1])
          for (final r in await widget.hub.client.dataset('holidays-${_cc.toLowerCase()}-$y'))
            DateTime.parse('${r['date']}T00:00:00Z'): r['holiday'] as String,
      };

  /// No breaks for a year whose own holidays are not on the phone.
  List<Break> _bestFor(int year, Map<DateTime, String> holidays) =>
      holidays.keys.any((d) => d.year == year) ? bestBreaks(year, holidays.keys.toSet(), _leave) : [];

  Future<List<HubReminder>> _reminders() async {
    final now = DateTime.now().year;
    return [
      for (final y in [now, now + 1]) ...bookLeaveReminders(_bestFor(y, await _holidaysFrom(y)), _fmt),
    ];
  }

  String _fmt(DateTime d) {
    const wd = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    const mo = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    return '${wd[d.weekday - 1]} ${d.day} ${mo[d.month - 1]}';
  }

  @override
  Widget build(BuildContext context) {
    final hub = widget.hub;
    final t = Theme.of(context);
    return Scaffold(
      appBar: AppBar(title: const Text('Long Weekends'), actions: [
        IconButton(
          icon: const Icon(Icons.settings_outlined),
          tooltip: 'Settings',
          onPressed: () => HubSettingsPage.open(context, hub, extra: [
            HubReminderSwitch(
              reminders: reminders,
              title: 'Remind me to book leave',
              about: 'Eight weeks before each of the best breaks for $_leave day${_leave > 1 ? 's' : ''} of leave in ${_countries[_cc] ?? _cc}.',
              build: _reminders,
            ),
          ]),
        ),
      ]),
      body: Column(children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 8, 16, 8),
          child: Row(children: [
            Expanded(
                child: DropdownButton<String>(
              isExpanded: true,
              value: _countries.containsKey(_cc) ? _cc : null,
              hint: const Text('Country'),
              items: [
                for (final e in (_countries.entries.toList()..sort((a, b) => a.value.compareTo(b.value))))
                  DropdownMenuItem(value: e.key, child: Text(e.value)),
              ],
              onChanged: (v) {
                _cc = v!;
                _load();
              },
            )),
            const SizedBox(width: 16),
            DropdownButton<int>(
              value: _year,
              items: [for (final y in {DateTime.now().year, DateTime.now().year + 1, _year}) DropdownMenuItem(value: y, child: Text('$y'))],
              onChanged: (v) {
                _year = v!;
                _load();
              },
            ),
          ]),
        ),
        Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16),
          child: Row(children: [
            Text('Days of leave: $_leave', style: t.textTheme.titleMedium),
            Expanded(
              child: Slider(
                value: _leave.toDouble(), min: 1, max: 10, divisions: 9, label: '$_leave',
                onChanged: (v) => setState(() => _leave = v.round()),
                onChangeEnd: (_) => _load(),
              ),
            ),
          ]),
        ),
        Expanded(
          child: _loading
              ? const Center(child: CircularProgressIndicator())
              : _breaks.isEmpty
                  ? const Center(child: Text('No holiday data for this year yet. Pull down to refresh.'))
                  : RefreshIndicator(
                      onRefresh: () async {
                        await hub.client.sync();
                        await _load();
                      },
                      child: ListView(padding: const EdgeInsets.all(16), children: [
                        for (final b in _breaks)
                          Card(
                            child: Padding(
                              padding: const EdgeInsets.all(16),
                              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                                SizedBox(
                                  width: 72,
                                  child: Column(children: [
                                    Text('${b.days}', style: t.textTheme.headlineMedium?.copyWith(color: t.colorScheme.secondary)),
                                    Text('DAYS OFF', style: t.textTheme.labelSmall),
                                  ]),
                                ),
                                const SizedBox(width: 16),
                                Expanded(
                                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                                    Text('${_fmt(b.start)} to ${_fmt(b.end)}', style: t.textTheme.titleMedium),
                                    const SizedBox(height: 8),
                                    Text('Book ${b.leave} day${b.leave > 1 ? 's' : ''} off: ${b.leaveDays.map(_fmt).join(', ')}'),
                                    const SizedBox(height: 4),
                                    Text(
                                      _holidays.entries
                                          .where((h) => !h.key.isBefore(b.start) && !h.key.isAfter(b.end))
                                          .map((h) => h.value)
                                          .join(', '),
                                      style: t.textTheme.bodySmall,
                                    ),
                                  ]),
                                ),
                              ]),
                            ),
                          ),
                      ]),
                    ),
        ),
        hub.ads.banner(),
      ]),
    );
  }
}
