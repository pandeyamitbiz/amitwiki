import 'package:flutter_test/flutter_test.dart';
import 'package:work_days/deadlines.dart';

void main() {
  test('The reminder skips weekends and holidays', () {
    final easter = {DateTime.utc(2027, 3, 26), DateTime.utc(2027, 3, 29)};
    final d = Deadline('Tax', DateTime.utc(2027, 3, 30), 'GB');
    final r = deadlineReminders([d], (cc) => cc == 'GB' ? easter : {}, (_) => 'x');
    expect([for (final x in r) x.at], [DateTime(2027, 3, 25, 9), DateTime(2027, 3, 30, 9)]);
  });
  test('Saved deadlines come back the same, soonest first', () {
    final all = [Deadline('B', DateTime.utc(2027, 5, 1), 'US'), Deadline('A', DateTime.utc(2027, 4, 1), 'GB')];
    final back = Deadline.decode(Deadline.encode(all));
    expect([for (final d in back) '${d.name} ${d.cc} ${d.date}'], ['A GB ${all[1].date}', 'B US ${all[0].date}']);
    expect(Deadline.decode(null), isEmpty);
  });
}
