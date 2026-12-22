import 'package:flutter_test/flutter_test.dart';
import 'package:long_weekends/planner.dart';
import 'package:long_weekends/reminders.dart';

void main() {
  test('Eight weeks before the break, at 9:00', () {
    final b = Break(DateTime.utc(2027, 3, 20), DateTime.utc(2027, 3, 29), 10, [DateTime.utc(2027, 3, 22), DateTime.utc(2027, 3, 23)]);
    final r = bookLeaveReminders([b], (d) => '${d.day}/${d.month}').single;
    expect(r.at, DateTime(2027, 1, 23, 9));
    expect(r.body, '20/3 to 29/3. Book 22/3, 23/3 off.');
  });
}
