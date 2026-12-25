import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

import '../../tools/check_architecture.dart';

void main() {
  late Directory root;
  setUp(() async {
    root = await Directory.systemTemp.createTemp('mars architecture ');
  });
  tearDown(() => root.delete(recursive: true));

  List<String> check(String path, String directive) {
    final file = File('${root.path}/lib/$path')
      ..createSync(recursive: true)
      ..writeAsStringSync('// header\n$directive\nclass A {}\n');
    final result = findArchitectureViolations(root);
    file.deleteSync();
    return result;
  }

  test('this repository has no violation, from relative or absolute roots', () {
    expect(findArchitectureViolations(Directory('.')), isEmpty);
    expect(findArchitectureViolations(Directory.current), isEmpty);
  });

  test('a root without lib is an error instead of an empty success', () {
    expect(findArchitectureViolations(root), hasLength(1));
  });

  const forbidden = <(String, String)>[
    // Existing layer rules, in both import styles.
    ('domain/a.dart', "import '../application/b.dart';"),
    ('domain/a.dart', "import 'package:mars_terraforming/application/b.dart';"),
    ('domain/a.dart', "import 'package:flutter/material.dart';"),
    ('domain/a.dart', "import 'dart:io';"),
    ('domain/deep/er/a.dart', "import '../../../rendering/b.dart';"),
    ('application/a.dart', "import 'package:flutter_scene/scene.dart';"),
    ('infrastructure/a.dart', "export '../presentation/b.dart';"),
    ('rendering/a.dart', "part '../domain/b.dart';"),
    ('presentation/a.dart', 'import "../infrastructure/b.dart";'),
    ('widgets/a.dart', "import '../infrastructure/b.dart';"),
    // Conditional and multi-line directives.
    (
      'presentation/a.dart',
      "import 'b.dart'\n    if (dart.library.io) '../infrastructure/c.dart';",
    ),
    // Turn-based code reaching the original game.
    ('domain/turn/a.dart', "import '../game_state.dart';"),
    ('domain/turn/a.dart', "import '../game_engine.dart';"),
    (
      'domain/turn/a.dart',
      "import 'package:mars_terraforming/domain/game_state.dart';",
    ),
    ('application/turn/a.dart', "import '../game_controller.dart';"),
    ('application/turn/a.dart', "export '../../domain/game_engine.dart';"),
    ('presentation/turn/a.dart', "import '../game_screen.dart';"),
    ('presentation/turn/a.dart', "import '../../main.dart';"),
    ('presentation/turn/a.dart', "import '../../infrastructure/x.dart';"),
    // Screen helpers are for turn screens only.
    ('application/turn/a.dart', "import '../../presentation/mars_theme.dart';"),
    // The original game reaching turn-based code.
    ('domain/a.dart', "import 'turn/turn_resolver.dart';"),
    ('main.dart', "import 'presentation/turn/turn_app.dart';"),
    (
      'presentation/a.dart',
      "import 'package:mars_terraforming/domain/turn/turn_resolver.dart';",
    ),
    ('domain/game_content.dart', "export 'turn/turn_resolver.dart';"),
    // The turn-based entrypoint must not start the original game.
    ('main_turn.dart', "import 'main.dart';"),
    ('main_turn.dart', "import 'application/game_controller.dart';"),
    (
      'main_turn.dart',
      "import 'package:mars_terraforming/presentation/game_screen.dart';",
    ),
    ('main_turn.dart', "import 'domain/game_engine.dart';"),
    ('main_turn.dart', "import 'domain/game_state.dart';"),
    ('main_turn.dart', "import 'turn_helper.dart';"),
    ('main_turn.dart', "import 'infrastructure/file_save_store.dart';"),
    ('domain/turn/a.dart', "import '../../turn_helper.dart';"),
    // A layerless helper cannot carry turn-based code to the original game.
    ('turn_helper.dart', "export 'domain/turn/turn_resolver.dart';"),
    // Shared files must not bring the original game along.
    (
      'presentation/strategy_widgets.dart',
      "export '../application/game_controller.dart';",
    ),
    (
      'presentation/mission_dialogue.dart',
      "import 'package:mars_terraforming/domain/game_state.dart';",
    ),
    ('presentation/mars_theme.dart', "import 'game_screen.dart';"),
    ('domain/game_content.dart', "export 'game_engine.dart';"),
    // Formatting does not hide a directive.
    ('domain/turn/a.dart', "  import '../game_state.dart';"),
    ('domain/turn/a.dart', "\timport'../game_state.dart';"),
    ('domain/turn/a.dart', "import 'b.dart'; import '../game_state.dart';"),
  ];
  for (final (path, directive) in forbidden) {
    test('forbids $path: $directive', () {
      expect(check(path, directive), [contains('lib/$path')]);
    });
  }

  test('finds the original game behind a chain of helpers', () {
    void write(String path, String directive) => File('${root.path}/lib/$path')
      ..createSync(recursive: true)
      ..writeAsStringSync('$directive\n');
    write('main_turn.dart', "import 'presentation/turn/a.dart';");
    write(
      'presentation/turn/a.dart',
      "import '../../rendering/city_scene.dart';",
    );
    write('rendering/city_scene.dart', "export '../widgets/b.dart';");
    write('widgets/b.dart', "export '../application/game_controller.dart';");
    write('application/game_controller.dart', "import 'other.dart';");
    // An unrelated widget of the original game stays allowed.
    write('widgets/c.dart', "import '../application/game_controller.dart';");
    expect(findArchitectureViolations(root), [
      "lib/widgets/b.dart: forbidden dependency "
          "export '../application/game_controller.dart';",
    ]);
  });

  test('ordinary code named like a directive is ignored', () {
    expect(
      check('domain/turn/a.dart', "final part = f('../game_state.dart');"),
      isEmpty,
    );
  });

  const allowed = <(String, String)>[
    ('domain/turn/a.dart', "import '../game_content.dart';"),
    ('domain/turn/a.dart', "import 'b.dart';"),
    ('domain/turn/a.dart', "import 'package:crypto/crypto.dart';"),
    ('application/turn/a.dart', "import '../../domain/save_repository.dart';"),
    ('application/turn/a.dart', "import '../../domain/turn/b.dart';"),
    ('presentation/turn/a.dart', "import '../mars_theme.dart';"),
    ('presentation/turn/a.dart', "import '../../rendering/city_scene.dart';"),
    ('presentation/turn/a.dart', "import '../../application/turn/b.dart';"),
    ('main_turn.dart', "import 'presentation/turn/turn_app.dart';"),
    ('main_turn.dart', "import 'infrastructure/save_factory.dart';"),
    ('main.dart', "import 'application/game_controller.dart';"),
    ('presentation/a.dart', "import '../domain/game_state.dart';"),
  ];
  for (final (path, directive) in allowed) {
    test('allows $path: $directive', () {
      expect(check(path, directive), isEmpty);
    });
  }
}
