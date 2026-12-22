import 'package:flutter_test/flutter_test.dart';
import 'package:long_weekends/planner.dart';

void main() {
  test('UK Easter 2027: 4 days of leave give 10 days off', () {
    final hol = {
      DateTime.utc(2027, 1, 1), DateTime.utc(2027, 3, 26), DateTime.utc(2027, 3, 29), DateTime.utc(2027, 5, 3),
      DateTime.utc(2027, 5, 31), DateTime.utc(2027, 8, 30), DateTime.utc(2027, 12, 27), DateTime.utc(2027, 12, 28),
    };
    final top = bestBreaks(2027, hol, 4, top: 1).first;
    expect(top.start, DateTime.utc(2027, 3, 20));
    expect(top.end, DateTime.utc(2027, 3, 29));
    expect(top.days, 10);
  });
}
