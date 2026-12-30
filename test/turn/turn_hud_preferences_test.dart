import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/application/turn/turn_hud_preferences_controller.dart';
import 'package:mars_terraforming/infrastructure/turn/turn_hud_preferences_storage_native.dart';

const changed = TurnHudPreferences(
  size: TurnHudSize.large,
  side: TurnHudSide.right,
  radialMenuEnabled: false,
  showFutureSlots: true,
  coachTutorialDismissed: true,
);

void main() {
  test('値が同じ設定は等しく、JSONを往復しても変わらない', () {
    final copy = TurnHudPreferences.fromJson(
      jsonDecode(jsonEncode(changed.toJson())) as Map<String, dynamic>,
    );
    expect(copy, changed);
    expect(copy.hashCode, changed.hashCode);
    expect(TurnHudPreferences.defaults.copyWith(), TurnHudPreferences.defaults);
    for (final other in [
      changed.copyWith(size: TurnHudSize.compact),
      changed.copyWith(side: TurnHudSide.left),
      changed.copyWith(radialMenuEnabled: true),
      changed.copyWith(showFutureSlots: false),
      changed.copyWith(coachTutorialDismissed: false),
    ]) {
      expect(other, isNot(changed));
    }
  });

  test('未知・欠損・型違いの値は、その項目だけ既定に戻す', () {
    expect(TurnHudPreferences.fromJson({}), TurnHudPreferences.defaults);
    expect(
      TurnHudPreferences.fromJson({
        'schemaVersion': 9,
        'size': 'huge',
        'side': 'right',
        'radialMenuEnabled': 'no',
        'showFutureSlots': 1,
        'coachTutorialDismissed': 'yes',
      }),
      const TurnHudPreferences(side: TurnHudSide.right),
    );
  });

  test('操作ガイドの項目がない以前の保存内容も読み、ほかの項目を保つ', () async {
    final old = changed.toJson()..remove('coachTutorialDismissed');
    expect(old['schemaVersion'], 1);
    final loaded = TurnHudPreferences.fromJson(old);
    expect(loaded, changed.copyWith(coachTutorialDismissed: false));

    String? stored = jsonEncode(old);
    final controller = TurnHudPreferencesController(
      readRaw: () async => stored,
      writeRaw: (value) async => stored = value,
    );
    addTearDown(controller.dispose);
    await controller.initialize();
    expect(controller.coachTutorialDismissed, isFalse);
    await controller.setCoachTutorialDismissed(true);
    expect(controller.coachTutorialDismissed, isTrue);
    expect(jsonDecode(stored!), changed.toJson());
  });

  for (final raw in [null, '', '{', '[]', '"text"', 'null']) {
    test('読めない保存内容 $raw でも既定で起動する', () async {
      final controller = TurnHudPreferencesController(readRaw: () async => raw);
      addTearDown(controller.dispose);
      await controller.initialize();
      expect(controller.preferences, TurnHudPreferences.defaults);
    });
  }

  test('読み書きが失敗しても例外を出さず、画面には反映する', () async {
    final controller = TurnHudPreferencesController(
      readRaw: () async => throw const FileSystemException('denied'),
      writeRaw: (_) async => throw const FileSystemException('full'),
    );
    addTearDown(controller.dispose);
    await controller.initialize();
    await controller.setSize(TurnHudSize.large);
    await controller.setSide(TurnHudSide.right);
    expect(controller.size, TurnHudSize.large);
    expect(controller.side, TurnHudSide.right);
  });

  test('変更はすぐ通知し、書き込みは順番どおりに1件ずつ行う', () async {
    final gate = Completer<void>();
    final written = <String>[];
    final controller = TurnHudPreferencesController(
      writeRaw: (value) async {
        if (written.isEmpty) await gate.future;
        written.add((jsonDecode(value) as Map)['size'] as String);
      },
    );
    addTearDown(controller.dispose);
    var notified = 0;
    controller.addListener(() => notified++);
    final first = controller.setSize(TurnHudSize.large);
    final second = controller.setSize(TurnHudSize.compact);
    await controller.setSize(TurnHudSize.compact);
    expect(notified, 2, reason: '同じ値では通知しない');
    expect(written, isEmpty);
    gate.complete();
    await Future.wait([first, second]);
    expect(written, ['large', 'compact']);
  });

  test('読み込み中の変更は、古い保存内容で上書きしない', () async {
    final gate = Completer<String?>();
    final controller = TurnHudPreferencesController(readRaw: () => gate.future);
    addTearDown(controller.dispose);
    final loading = controller.initialize();
    await controller.setSide(TurnHudSide.right);
    gate.complete(jsonEncode(TurnHudPreferences.defaults.toJson()));
    await loading;
    expect(controller.side, TurnHudSide.right);
  });

  test('破棄した後に読み込みが終わっても通知しない', () async {
    final gate = Completer<String?>();
    final controller = TurnHudPreferencesController(readRaw: () => gate.future);
    final loading = controller.initialize();
    controller.dispose();
    gate.complete(jsonEncode(changed.toJson()));
    await loading;
    expect(controller.preferences, TurnHudPreferences.defaults);
  });

  test('端末のファイルから再起動後に復元し、savesには触れない', () async {
    final root = await Directory.systemTemp.createTemp('turn_hud_');
    addTearDown(() => root.delete(recursive: true));
    final saves = await Directory('${root.path}/saves').create();
    await File('${saves.path}/turn_p1_normal.json').writeAsString('world');
    TurnHudPreferencesController open() {
      final storage = createTurnHudPreferencesStorageIn(
        Directory('${root.path}/preferences'),
      );
      return TurnHudPreferencesController(
        readRaw: storage.read,
        writeRaw: storage.write,
      );
    }

    final first = open();
    addTearDown(first.dispose);
    await first.initialize();
    expect(first.preferences, TurnHudPreferences.defaults);
    await first.setSize(TurnHudSize.large);
    await first.update(changed);

    final second = open();
    addTearDown(second.dispose);
    await second.initialize();
    expect(second.preferences, changed);
    // No unfinished file is left, and the saved world is untouched.
    expect(
      {
        for (final file in root.listSync(recursive: true).whereType<File>())
          file.path.substring(root.path.length),
      },
      {'/saves/turn_p1_normal.json', '/preferences/turn_hud_preferences.json'},
    );
    expect(
      File('${saves.path}/turn_p1_normal.json').readAsStringSync(),
      'world',
    );
  });
}
