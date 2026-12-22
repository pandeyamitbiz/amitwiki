import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'hub_client.dart';

/// Counts sessions and offers a short feedback sheet after a good moment.
/// Low ratings stay private (sent to the admin inbox); it never asks for a Play rating first.
class HubFeedback {
  HubFeedback(this.client, {required this.askAfterSessions});
  final HubClient client;
  final int askAfterSessions;

  Future<void> countSession() async {
    final p = await SharedPreferences.getInstance();
    await p.setInt('hub_sessions', (p.getInt('hub_sessions') ?? 0) + 1);
  }

  /// Call after the user got a good result. Shows at most once.
  Future<void> maybeAsk(BuildContext context) async {
    final p = await SharedPreferences.getInstance();
    if ((p.getBool('hub_asked') ?? false) || (p.getInt('hub_sessions') ?? 0) < askAfterSessions) return;
    await p.setBool('hub_asked', true);
    if (context.mounted) await open(context);
  }

  Future<void> open(BuildContext context) => showModalBottomSheet(
        context: context,
        isScrollControlled: true,
        builder: (_) => _FeedbackSheet(client: client),
      );
}

class _FeedbackSheet extends StatefulWidget {
  const _FeedbackSheet({required this.client});
  final HubClient client;
  @override
  State<_FeedbackSheet> createState() => _FeedbackSheetState();
}

class _FeedbackSheetState extends State<_FeedbackSheet> {
  int _rating = 0;
  final _text = TextEditingController();
  bool _sent = false, _failed = false;

  @override
  Widget build(BuildContext context) {
    final t = Theme.of(context).textTheme;
    return Padding(
      padding: EdgeInsets.fromLTRB(24, 24, 24, 24 + MediaQuery.of(context).viewInsets.bottom),
      child: _sent
          ? Text('Thanks, we read every message.', style: t.titleMedium)
          : Column(mainAxisSize: MainAxisSize.min, crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('How is the app working for you?', style: t.titleLarge),
              const SizedBox(height: 16),
              Row(children: [
                for (var i = 1; i <= 5; i++)
                  IconButton(
                    icon: Icon(i <= _rating ? Icons.star : Icons.star_border),
                    onPressed: () => setState(() => _rating = i),
                  ),
              ]),
              TextField(controller: _text, maxLines: 3, decoration: const InputDecoration(hintText: 'What should we improve?')),
              if (_failed)
                const Padding(
                  padding: EdgeInsets.only(top: 8),
                  child: Text('Could not send. Check your connection and try again later.'),
                ),
              const SizedBox(height: 16),
              FilledButton(
                onPressed: _rating == 0 && _text.text.isEmpty
                    ? null
                    : () async {
                        final ok = await widget.client.sendFeedback(rating: _rating == 0 ? null : _rating, message: _text.text);
                        if (!mounted) return;
                        setState(() {
                          _sent = ok;
                          _failed = !ok;
                        });
                      },
                child: const Text('Send'),
              ),
            ]),
    );
  }
}
