import 'dart:io';

import 'package:path_provider/path_provider.dart';

typedef TurnHudPreferencesStorage = ({
  Future<String?> Function() read,
  Future<void> Function(String encoded) write,
});

/// Display settings live beside the `saves` directory, never inside it. The
/// directory is looked up on use, so a failure there cannot stop the launch.
Future<TurnHudPreferencesStorage> createTurnHudPreferencesStorage() async =>
    _storage(
      () async => Directory(
        '${(await getApplicationSupportDirectory()).path}/preferences',
      ),
    );

/// The same storage below an explicit [directory], for tests.
TurnHudPreferencesStorage createTurnHudPreferencesStorageIn(
  Directory directory,
) => _storage(() async => directory);

TurnHudPreferencesStorage _storage(Future<Directory> Function() open) => (
  read: () async {
    final file = File('${(await open()).path}/turn_hud_preferences.json');
    return await file.exists() ? file.readAsString() : null;
  },
  write: (encoded) async {
    final directory = await (await open()).create(recursive: true);
    // Renaming within one directory replaces the old file in a single step.
    final pending = File('${directory.path}/turn_hud_preferences.pending.json');
    await pending.writeAsString(encoded, flush: true);
    await pending.rename('${directory.path}/turn_hud_preferences.json');
  },
);
