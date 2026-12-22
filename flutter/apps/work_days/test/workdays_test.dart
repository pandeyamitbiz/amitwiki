import 'package:flutter_test/flutter_test.dart';
import 'package:work_days/workdays.dart';

// Same dates and answers as db/importers/test_workdays.py.
void main() {
  final uk = {DateTime.utc(2027, 3, 26), DateTime.utc(2027, 3, 29)};

  test('UK Easter 2027 takes out Good Friday and Easter Monday', () {
    expect(workingDays(DateTime.utc(2027, 3, 22), DateTime.utc(2027, 4, 2), uk), 8);
    expect(addWorkingDays(DateTime.utc(2027, 3, 25), 1, uk), DateTime.utc(2027, 3, 30));
  });
  test('a full year without holidays has 261 weekdays in 2027', () {
    expect(workingDays(DateTime(2027, 1, 1), DateTime(2027, 12, 31), const {}), 261);
  });
  test('ISO weeks around the new year', () {
    expect(isoWeek(DateTime(2026, 12, 28)), 53);
    expect(isoWeek(DateTime(2027, 1, 3)), 53);
    expect(isoWeek(DateTime(2027, 1, 4)), 1);
    expect(isoWeek(DateTime(2028, 12, 31)), 52);
  });
}
