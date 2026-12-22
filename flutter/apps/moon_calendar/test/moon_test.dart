import 'package:flutter_test/flutter_test.dart';
import 'package:moon_calendar/moon.dart';

void main() {
  final phases = [
    Phase(DateTime.utc(2027, 1, 7, 20, 24), 'new', ''),
    Phase(DateTime.utc(2027, 1, 22, 12, 17), 'full', 'Wolf Moon'),
    Phase(DateTime.utc(2027, 2, 6, 15, 56), 'new', ''),
  ];
  test('at the full moon the disc is almost fully lit', () {
    final a = moonAge(DateTime.utc(2027, 1, 22, 12, 17), phases)!;
    expect(illumination(a), greaterThan(0.98));
  });
  test('outside the data there is no answer', () {
    expect(moonAge(DateTime.utc(2027, 1, 1), phases), isNull);
  });
}
