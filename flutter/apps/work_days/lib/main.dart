import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:hub_core/hub_core.dart';
import 'package:hub_reminders/hub_reminders.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'deadlines.dart';
import 'workdays.dart';

final reminders = HubReminders('Deadline reminders');

// Replace the app key (admin: Apps > Work Days > Make a new key) and the
// Google TEST ad unit IDs before release.
const config = HubConfig(
  appSlug: 'work-days',
  appKey: 'hk_replace_me',
  bannerUnitId: 'ca-app-pub-3940256099942544/6300978111',
  interstitialUnitId: 'ca-app-pub-3940256099942544/1033173712',
  // revenueCatKey: 'goog_...', // Pro: saved deadlines and a week number widget
);

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final hub = await Hub.start(config);
  runApp(WorkDaysApp(hub: hub));
}

class WorkDaysApp extends StatelessWidget {
  const WorkDaysApp({super.key, required this.hub});
  final Hub hub;
  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Work Days',
        debugShowCheckedModeBanner: false,
        // Terracotta with forest green: its own look, unlike the other hub apps.
        theme: hubTheme(main: HubPalette.terracotta, accent: HubPalette.forest, brightness: Brightness.light),
        darkTheme: hubTheme(main: HubPalette.terracotta, accent: HubPalette.forest),
        themeMode: ThemeMode.dark,
        home: hub.stopMessage != null
            ? Scaffold(body: Center(child: Padding(padding: const EdgeInsets.all(32), child: Text(hub.stopMessage!))))
            : WorkDaysScreen(hub: hub),
      );
}

class WorkDaysScreen extends StatefulWidget {
  const WorkDaysScreen({super.key, required this.hub});
  final Hub hub;
  @override
  State<WorkDaysScreen> createState() => _WorkDaysScreenState();
}

class _WorkDaysScreenState extends State<WorkDaysScreen> {
  final Map<String, String> _countries = {}; // code -> name
  final Map<String, Map<DateTime, String>> _holidays = {}; // code -> date -> name
  int _firstYear = 0, _lastYear = 0;
  String _cc = 'US';
  DateTime _start = day(DateTime.now());
  DateTime _end = day(DateTime.now()).add(const Duration(days: 30));
  int _n = 10;
  bool _loading = true;
  List<Deadline> _saved = [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  Future<void> _load() async {
    final rows = await widget.hub.client.dataset('workdays-holidays');
    final prefs = await SharedPreferences.getInstance();
    if (!mounted) return;
    _countries.clear();
    _holidays.clear();
    for (final r in rows) {
      final cc = r['cc'] as String;
      _countries[cc] = r['country'] as String;
      final days = _holidays.putIfAbsent(cc, () => {});
      for (final h in r['holidays'] as List) {
        days[DateTime.parse('${h[0]}T00:00:00Z')] = h[1] as String;
      }
    }
    final years = [for (final r in rows) r['year'] as int]..sort();
    final guess = ui.PlatformDispatcher.instance.locale.countryCode ?? 'US';
    setState(() {
      if (years.isNotEmpty) {
        _firstYear = years.first;
        _lastYear = years.last;
      }
      final saved = prefs.getString('wd_country');
      _cc = [saved, guess, 'US'].firstWhere((c) => _countries.containsKey(c), orElse: () => 'US')!;
      _saved = Deadline.decode(prefs.getString('wd_deadlines'));
      _loading = false;
    });
    await reminders.plan(_reminders());
  }

  Set<DateTime> _off(String cc) => _holidays[cc]?.keys.toSet() ?? {};

  List<HubReminder> _reminders() => deadlineReminders(_saved, _off, _fmt);

  Future<void> _store(List<Deadline> all) async {
    setState(() => _saved = all..sort((a, b) => a.date.compareTo(b.date)));
    await (await SharedPreferences.getInstance()).setString('wd_deadlines', Deadline.encode(_saved));
    await reminders.plan(_reminders());
  }

  Future<void> _saveDeadline(DateTime date) async {
    final field = TextEditingController();
    final name = await showDialog<String>(
      context: context,
      builder: (c) => AlertDialog(
        title: Text(_fmt(date)),
        content: TextField(
          controller: field,
          autofocus: true,
          maxLength: 60,
          decoration: const InputDecoration(labelText: 'What is due?'),
          onSubmitted: (v) => Navigator.pop(c, v),
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(c), child: const Text('Cancel')),
          FilledButton(onPressed: () => Navigator.pop(c, field.text), child: const Text('Save')),
        ],
      ),
    );
    if (name == null || !mounted) return;
    await _store([..._saved, Deadline(name.trim().isEmpty ? 'Deadline' : name.trim(), date, _cc)]);
    var on = await reminders.isOn();
    if (!on && (on = await reminders.turnOn())) await reminders.plan(_reminders());
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(
        content: Text(on ? 'Saved. You get a reminder the working day before, and on the day.' : 'Saved, without reminders. Turn them on in Settings.')));
  }

  String _left(Deadline d, DateTime today) {
    if (d.date.isBefore(today)) return 'passed';
    if (d.date == today) return 'due today';
    return '${_days(workingDays(today.add(const Duration(days: 1)), d.date, _off(d.cc)))} left';
  }

  String _fmt(DateTime d) {
    const wd = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
    const mo = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    return '${wd[d.weekday - 1]} ${d.day} ${mo[d.month - 1]} ${d.year}';
  }

  String _days(int n) => '$n working day${n == 1 ? '' : 's'}';

  bool _covered(DateTime d) => d.year >= _firstYear && d.year <= _lastYear;

  Future<void> _pick(DateTime current, ValueChanged<DateTime> set) async {
    final first = DateTime(_firstYear), last = DateTime(_lastYear, 12, 31);
    final local = DateTime(current.year, current.month, current.day);
    final picked = await showDatePicker(
      context: context,
      initialDate: local.isBefore(first) ? first : (local.isAfter(last) ? last : local),
      firstDate: first,
      lastDate: last,
    );
    if (picked != null && mounted) setState(() => set(day(picked)));
  }

  Widget _dateButton(String label, DateTime value, ValueChanged<DateTime> set) => OutlinedButton(
        onPressed: () => _pick(value, set),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text(label, style: Theme.of(context).textTheme.labelSmall),
          Text(_fmt(value)),
        ]),
      );

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Work Days'), actions: [
          IconButton(
            tooltip: 'Settings',
            icon: const Icon(Icons.settings_outlined),
            onPressed: () => HubSettingsPage.open(context, widget.hub, extra: [
              HubReminderSwitch(
                reminders: reminders,
                title: 'Remind me of my deadlines',
                about: 'At about 9:00 on the last working day before, and on the day.',
                build: () async => _reminders(),
              ),
            ]),
          ),
        ]),
        body: _loading
            ? const Center(child: CircularProgressIndicator())
            : RefreshIndicator(
                onRefresh: () async {
                  await widget.hub.client.sync();
                  await _load();
                },
                child: ListView(padding: const EdgeInsets.all(16), children: _content(context)),
              ),
        bottomNavigationBar: widget.hub.ads.banner(),
      );

  List<Widget> _content(BuildContext context) {
    final t = Theme.of(context);
    final big = t.textTheme.headlineMedium;
    final today = day(DateTime.now());
    final week = Text('Week ${isoWeek(today)}', style: t.textTheme.displaySmall);
    if (_countries.isEmpty) {
      return [week, const SizedBox(height: 16), const Text('Holiday data is not on the phone yet. Pull down to refresh.')];
    }
    final names = _holidays[_cc]!;
    final hol = names.keys.toSet();
    final monthEnd = DateTime.utc(today.year, today.month + 1, 0);
    final deadline = addWorkingDays(_start, _n, hol);
    final outside = 'Holiday dates cover $_firstYear to $_lastYear. Pick dates in that range.';
    final off = names.entries
        .where((h) => h.key.weekday <= DateTime.friday && !h.key.isBefore(_start) && !h.key.isAfter(_end))
        .toList()
      ..sort((a, b) => a.key.compareTo(b.key));
    return [
      week,
      Text(_covered(today)
          ? '${_fmt(today)}. ${_days(workingDays(today, monthEnd, hol))} left this month, counting today.'
          : '${_fmt(today)}.'),
      const SizedBox(height: 16),
      DropdownButton<String>(
        value: _cc,
        isExpanded: true,
        items: [
          for (final e in (_countries.entries.toList()..sort((a, b) => a.value.compareTo(b.value))))
            DropdownMenuItem(value: e.key, child: Text(e.value)),
        ],
        onChanged: (v) async {
          setState(() => _cc = v!);
          (await SharedPreferences.getInstance()).setString('wd_country', v!);
        },
      ),
      const SizedBox(height: 8),
      Wrap(spacing: 8, runSpacing: 8, children: [
        _dateButton('First day', _start, (d) {
          _start = d;
          if (_end.isBefore(d)) _end = d;
        }),
        _dateButton('Last day', _end, (d) {
          _end = d;
          if (_start.isAfter(d)) _start = d;
        }),
      ]),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: !_covered(_start) || !_covered(_end)
              ? Text(outside)
              : Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                  Text(_days(workingDays(_start, _end, hol)), style: big),
                  const SizedBox(height: 8),
                  Text('Counting the first and the last day. Week ${isoWeek(_start)} to week ${isoWeek(_end)}.'),
                  for (final h in off)
                    Padding(
                      padding: const EdgeInsets.only(top: 8),
                      child: Text('${_fmt(h.key)}: ${h.value}', style: t.textTheme.bodySmall),
                    ),
                ]),
        ),
      ),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('${_days(_n)} after ${_fmt(_start)}', style: t.textTheme.titleMedium),
            Slider(
              value: _n.toDouble(), min: 1, max: 90, divisions: 89, label: '$_n',
              onChanged: (v) => setState(() => _n = v.round()),
            ),
            if (_covered(_start) && _covered(deadline)) ...[
              Text(_fmt(deadline), style: big),
              Text('Week ${isoWeek(deadline)}. The first day is not counted.'),
              const SizedBox(height: 8),
              OutlinedButton.icon(
                icon: const Icon(Icons.notification_add_outlined, size: 18),
                label: const Text('Save this deadline'),
                onPressed: () => _saveDeadline(deadline),
              ),
            ] else
              Text(outside),
          ]),
        ),
      ),
      if (_saved.isNotEmpty)
        Card(
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Padding(padding: const EdgeInsets.fromLTRB(16, 16, 16, 0), child: Text('My deadlines', style: t.textTheme.titleMedium)),
            for (final d in _saved)
              ListTile(
                title: Text(d.name),
                subtitle: Text('${_fmt(d.date)}, ${_left(d, today)}'),
                trailing: IconButton(
                  tooltip: 'Remove ${d.name}',
                  icon: const Icon(Icons.close),
                  onPressed: () => _store([..._saved]..remove(d)),
                ),
              ),
          ]),
        ),
      Text('Monday to Friday, without national public holidays. Regional holidays are not included.', style: t.textTheme.bodySmall),
    ];
  }
}
