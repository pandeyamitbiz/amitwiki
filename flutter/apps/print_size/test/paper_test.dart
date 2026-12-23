import 'package:flutter_test/flutter_test.dart';
import 'package:print_size/paper.dart';

// Same sizes and answers as db/importers/test_paper.py.
void main() {
  const a4 = Paper('a4', 'A4', 'ISO A series', 210, 297);
  const a3 = Paper('a3', 'A3', 'ISO A series', 297, 420);
  const letter = Paper('letter', 'US Letter', 'US sizes', 215.9, 279.4);

  test('known pixel sizes', () {
    expect((px(a4.wMm, 300), px(a4.hMm, 300)), (2480, 3508));
    expect((px(a4.wMm, 72), px(a4.hMm, 72)), (595, 842));
    expect((px(letter.wMm, 300), px(letter.hMm, 300)), (2550, 3300));
    expect(px(104.775, 300), 1238); // 1237.5 rounds up
  });
  test('orientation does not change the result', () {
    expect(dpiOn(a4, 3508, 2480), dpiOn(a4, 2480, 3508));
    expect(dpiOn(a4, 2480, 3508).round(), 300);
  });
  test('the largest size at a given DPI', () {
    expect(largestAt([a4, a3], 2480, 3508, 300)?.slug, 'a4');
    expect(largestAt([a4, a3], 2480, 3508, 200)?.slug, 'a3');
    const c4 = Paper('c4-envelope', 'C4 envelope', 'Envelopes', 229, 324);
    expect(largestAt([a4, c4], 4000, 3000, 300)?.slug, 'a4');
    expect(largestAt([a4, a3], 100, 100, 150), isNull);
  });
}
