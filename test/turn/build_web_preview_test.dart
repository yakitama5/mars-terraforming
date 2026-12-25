import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

/// Runs the real script with a stand-in Flutter that records its arguments and
/// then stops the script, so nothing is built or replaced.
void main() {
  late Directory temporary;
  setUp(() => temporary = Directory.systemTemp.createTempSync('mars-web-'));
  tearDown(() => temporary.deleteSync(recursive: true));

  (int, List<String>?) run({String? entrypoint}) {
    final record = File('${temporary.path}/arguments');
    final flutter = File('${temporary.path}/flutter')
      ..writeAsStringSync(
        '#!/bin/bash\nprintf "%s\\n" "\$@" > "${record.path}"\nexit 42\n',
      );
    Process.runSync('chmod', ['+x', flutter.path]);
    final environment = Map.of(Platform.environment)
      ..remove('MARS_ENTRYPOINT')
      ..['FLUTTER_BIN'] = flutter.path;
    if (entrypoint != null) environment['MARS_ENTRYPOINT'] = entrypoint;
    // The system Bash of macOS is 3.2, the oldest one that must work.
    final result = Process.runSync(
      '/bin/bash',
      ['tools/build_web_preview.sh'],
      environment: environment,
      includeParentEnvironment: false,
    );
    return (
      result.exitCode,
      record.existsSync() ? record.readAsLinesSync() : null,
    );
  }

  test('未指定と空文字では --target を渡さない', () {
    for (final entrypoint in [null, '']) {
      final (code, arguments) = run(entrypoint: entrypoint);
      expect(code, 42);
      expect(arguments, containsAllInOrder(['build', 'web', '--release']));
      expect(
        arguments!.where((argument) => argument.contains('--target')),
        isEmpty,
      );
    }
  });

  test('lib 以下の起動口を1つだけ渡す', () {
    final (code, arguments) = run(entrypoint: 'lib/main_turn.dart');
    expect(code, 42);
    expect(arguments!.where((argument) => argument.startsWith('--target')), [
      '--target=lib/main_turn.dart',
    ]);
    expect(arguments, contains('--dart-define=DEV_TOOLS=true'));
  });

  for (final entrypoint in [
    'lib/missing.dart',
    'lib/../tools/check_architecture.dart',
    'tools/check_architecture.dart',
    './lib/main_turn.dart',
    '/tmp/main.dart',
    'lib/domain',
    'lib/main_turn.dart --wasm',
  ]) {
    test('不正な起動口を拒む: $entrypoint', () {
      final (code, arguments) = run(entrypoint: entrypoint);
      expect(code, 1);
      expect(arguments, isNull, reason: 'ビルドを始めない');
    });
  }
}
