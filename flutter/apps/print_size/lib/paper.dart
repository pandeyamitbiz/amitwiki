import 'dart:math' as math;

/// Same rounding as db/importers/paper_import.py and the web calculator.
class Paper {
  const Paper(this.slug, this.name, this.group, this.wMm, this.hMm);
  final String slug, name, group;
  final double wMm, hMm; // portrait: width is the shorter side
}

const mmPerInch = 25.4;

/// Pixels for a length, rounded to the nearest whole pixel.
int px(double mm, num dpi) => (mm / mmPerInch * dpi + 0.5 + 1e-6).floor();

/// DPI when a [w] by [h] picture fills the sheet: the sheet is turned to match, and any extra is cropped.
double dpiOn(Paper p, int w, int h) =>
    math.min(math.max(w, h) / (p.hMm / mmPerInch), math.min(w, h) / (p.wMm / mmPerInch));

/// The largest size, leaving out envelopes, that still prints at [minDpi] or better, or null.
Paper? largestAt(List<Paper> all, int w, int h, int minDpi) {
  Paper? best;
  for (final p in all) {
    if (p.group == 'Envelopes' || dpiOn(p, w, h).round() < minDpi) continue;
    if (best == null || p.wMm * p.hMm > best.wMm * best.hMm) best = p;
  }
  return best;
}

({String title, String text}) verdict(int dpi) => switch (dpi) {
      >= 300 => (title: 'Sharp', text: 'Good even when held close.'),
      >= 200 => (title: 'Good', text: 'Most people will not see any softness.'),
      >= 150 => (title: 'Fine from a distance', text: 'Good for a poster or a frame on the wall, a little soft up close.'),
      _ => (title: 'Soft', text: 'Expect blur or visible pixels. Pick a smaller size or a larger image.'),
    };
