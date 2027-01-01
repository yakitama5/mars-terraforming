import 'dart:io';

import 'package:path_provider/path_provider.dart';

typedef TurnSandboxStorage = ({
  Future<String?> Function() read,
  Future<void> Function(String encoded) write,
});

/// The free building mode lives beside the `saves` directory, never inside
/// it. The directory is looked up on use, so a failure there cannot stop the
/// launch.
Future<TurnSandboxStorage> createTurnSandboxStorage() async => _storage(
  () async =>
      Directory('${(await getApplicationSupportDirectory()).path}/sandbox'),
);

/// The same storage below an explicit [directory], for tests.
TurnSandboxStorage createTurnSandboxStorageIn(Directory directory) =>
    _storage(() async => directory);

TurnSandboxStorage _storage(Future<Directory> Function() open) => (
  read: () async {
    final file = File('${(await open()).path}/turn_sandbox_v1.json');
    return await file.exists() ? file.readAsString() : null;
  },
  write: (encoded) async {
    final directory = await (await open()).create(recursive: true);
    // Renaming within one directory replaces the old file in a single step.
    final pending = File('${directory.path}/turn_sandbox_v1.pending.json');
    await pending.writeAsString(encoded, flush: true);
    await pending.rename('${directory.path}/turn_sandbox_v1.json');
  },
);
