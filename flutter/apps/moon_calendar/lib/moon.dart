import 'dart:math' as math;

/// One main phase from the hub's moon data (UTC).
class Phase {
  Phase(this.utc, this.kind, this.name);
  final DateTime utc;
  final String kind; // new, first, full, last
  final String name; // full moon name, or empty
  String get label => kind == 'full' && name.isNotEmpty
      ? name
      : const {'new': 'New moon', 'first': 'First quarter', 'full': 'Full moon', 'last': 'Last quarter'}[kind]!;
}

/// 0 = new, 0.5 = full: placed between the new moons around [t], the same way as the web calendar,
/// so the app always agrees with the phase times. Null outside the data.
double? moonAge(DateTime t, List<Phase> phases) {
  final news = phases.where((p) => p.kind == 'new').map((p) => p.utc).toList()..sort();
  final i = news.indexWhere((n) => n.isAfter(t));
  if (i <= 0) return null;
  return t.difference(news[i - 1]).inSeconds / news[i].difference(news[i - 1]).inSeconds;
}

/// Share of the disc that is lit, 0 to 1.
double illumination(double age) => (1 - math.cos(2 * math.pi * age)) / 2;
