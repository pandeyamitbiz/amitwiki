import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:hub_core/hub_core.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'paper.dart';

// Replace the app key (admin: Apps > Print Size > Make a new key) and the
// Google TEST ad unit IDs before release.
const config = HubConfig(
  appSlug: 'print-size',
  appKey: 'hk_replace_me',
  bannerUnitId: 'ca-app-pub-3940256099942544/6300978111',
  interstitialUnitId: 'ca-app-pub-3940256099942544/1033173712',
  // revenueCatKey: 'goog_...', // Pro: custom sizes and saved projects
);

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  final hub = await Hub.start(config);
  runApp(PrintSizeApp(hub: hub));
}

class PrintSizeApp extends StatelessWidget {
  const PrintSizeApp({super.key, required this.hub});
  final Hub hub;
  @override
  Widget build(BuildContext context) => MaterialApp(
        title: 'Print Size',
        debugShowCheckedModeBanner: false,
        // Forest green with terracotta, light by default like a sheet of paper: its own look.
        theme: hubTheme(main: HubPalette.forest, accent: HubPalette.terracotta, brightness: Brightness.light, heading: HubHeadingFont.plusJakartaSans),
        darkTheme: hubTheme(main: HubPalette.forest, accent: HubPalette.terracotta, heading: HubHeadingFont.plusJakartaSans),
        themeMode: ThemeMode.light,
        home: hub.stopMessage != null
            ? Scaffold(body: Center(child: Padding(padding: const EdgeInsets.all(32), child: Text(hub.stopMessage!))))
            : PrintScreen(hub: hub),
      );
}

class PrintScreen extends StatefulWidget {
  const PrintScreen({super.key, required this.hub});
  final Hub hub;
  @override
  State<PrintScreen> createState() => _PrintScreenState();
}

class _PrintScreenState extends State<PrintScreen> {
  List<Paper> _all = [];
  Paper? _paper;
  int _dpi = 300;
  final _w = TextEditingController(text: '4000'), _h = TextEditingController(text: '3000');
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _w.dispose();
    _h.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    final rows = await widget.hub.client.dataset('paper-sizes');
    final saved = (await SharedPreferences.getInstance()).getString('ps_size') ?? 'a4';
    if (!mounted) return;
    setState(() {
      _all = [
        for (final r in rows)
          Paper(r['slug'] as String, r['name'] as String, r['group'] as String, (r['w_mm'] as num).toDouble(), (r['h_mm'] as num).toDouble()),
      ];
      _paper = _all.where((p) => p.slug == saved).firstOrNull ?? _all.firstOrNull;
      _loading = false;
    });
  }

  String _num(double v, int places) => v.toStringAsFixed(places).replaceFirst(RegExp(r'\.?0+$'), '');

  Widget _pixelField(String label, TextEditingController c) => Expanded(
        child: TextField(
          controller: c,
          keyboardType: TextInputType.number,
          inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(6)],
          decoration: InputDecoration(labelText: label, border: const OutlineInputBorder()),
          onChanged: (_) => setState(() {}),
        ),
      );

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(title: const Text('Print Size'), actions: [
          IconButton(
            tooltip: 'Settings',
            icon: const Icon(Icons.settings_outlined),
            onPressed: () => Navigator.push(context, MaterialPageRoute(builder: (_) => _Settings(hub: widget.hub))),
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
    final p = _paper;
    if (p == null) return const [Text('Paper sizes are not on the phone yet. Pull down to refresh.')];
    final big = t.textTheme.headlineSmall;
    final w = int.tryParse(_w.text) ?? 0, h = int.tryParse(_h.text) ?? 0;
    return [
      DropdownButton<Paper>(
        value: p,
        isExpanded: true,
        items: [for (final s in _all) DropdownMenuItem(value: s, child: Text(s.name))],
        onChanged: (v) async {
          setState(() => _paper = v);
          (await SharedPreferences.getInstance()).setString('ps_size', v!.slug);
        },
      ),
      const SizedBox(height: 16),
      SizedBox(height: 180, child: CustomPaint(painter: SheetPainter(p, t.colorScheme.outline, t.colorScheme.primary), size: Size.infinite)),
      const SizedBox(height: 8),
      Text('${_num(p.wMm, 1)} × ${_num(p.hMm, 1)} mm, or ${_num(p.wMm / mmPerInch, 2)} × ${_num(p.hMm / mmPerInch, 2)} inches. The outline is A4, for scale.',
          style: t.textTheme.bodySmall),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('Pixels you need', style: t.textTheme.titleMedium),
            const SizedBox(height: 8),
            Wrap(spacing: 8, children: [
              for (final d in const [72, 150, 300, 600])
                ChoiceChip(label: Text('$d DPI'), selected: _dpi == d, onSelected: (_) => setState(() => _dpi = d)),
            ]),
            const SizedBox(height: 8),
            Text('${px(p.wMm, _dpi)} × ${px(p.hMm, _dpi)}', style: big),
          ]),
        ),
      ),
      Card(
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text('Will my image print sharply?', style: t.textTheme.titleMedium),
            const SizedBox(height: 16),
            Row(children: [_pixelField('Width in pixels', _w), const SizedBox(width: 16), _pixelField('Height in pixels', _h)]),
            const SizedBox(height: 16),
            if (w == 0 || h == 0) const Text('Enter the width and height in pixels.') else ..._check(p, w, h, big),
          ]),
        ),
      ),
    ];
  }

  List<Widget> _check(Paper p, int w, int h, TextStyle? big) {
    final dpi = dpiOn(p, w, h).round();
    final v = verdict(dpi);
    return [
      Text('${v.title}: $dpi DPI', style: big),
      const SizedBox(height: 8),
      Text(v.text),
      const SizedBox(height: 8),
      Text('Largest size at 300 DPI: ${largestAt(_all, w, h, 300)?.name ?? 'none of these'}. '
          'At 150 DPI: ${largestAt(_all, w, h, 150)?.name ?? 'none of these'}.'),
    ];
  }
}

/// The chosen sheet drawn to scale over an A4 outline.
class SheetPainter extends CustomPainter {
  SheetPainter(this.paper, this.outline, this.fill);
  final Paper paper;
  final Color outline, fill;
  @override
  void paint(Canvas canvas, Size size) {
    final scale = math.min(size.height / math.max(paper.hMm, 297), size.width / math.max(paper.wMm, 210));
    Rect sheet(double w, double h) => Rect.fromLTWH((size.width - w * scale) / 2, size.height - h * scale, w * scale, h * scale);
    canvas.drawRect(sheet(paper.wMm, paper.hMm), Paint()..color = fill);
    canvas.drawRect(
        sheet(210, 297),
        Paint()
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2
          ..color = outline);
  }

  @override
  bool shouldRepaint(SheetPainter old) => old.paper != paper || old.outline != outline || old.fill != fill;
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
