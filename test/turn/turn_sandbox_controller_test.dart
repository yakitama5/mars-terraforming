import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/application/turn/turn_game_controller.dart';
import 'package:mars_terraforming/application/turn/turn_sandbox_controller.dart';
import 'package:mars_terraforming/domain/game_state.dart';
import 'package:mars_terraforming/domain/turn/turn_sandbox_state.dart';
import 'package:mars_terraforming/infrastructure/file_save_store.dart';
import 'package:mars_terraforming/infrastructure/turn/turn_sandbox_storage_native.dart';

import 'turn_test_support.dart';

const earth = SandboxPlanet.earth, moon = SandboxPlanet.moon;
const mars = SandboxPlanet.mars;

Map<String, dynamic> initial() => TurnSandboxState.initial().toJson();

void main() {
  test('個別の工事ではsceneResetKeyを保ち、街ごとの入れ替えだけで変える', () async {
    final controller = TurnSandboxController.inMemory();
    addTearDown(controller.dispose);
    final key = controller.sceneResetKey;
    await controller.placeOnPlot(1, 'earth_housing');
    await controller.upgradePlot(1);
    await controller.placeOnPlot(1, 'earth_campus');
    await controller.placeOnPlot(1, 'earth_fac_m25');
    await controller.downgradePlot(0);
    await controller.clearPlot(1);
    await controller.recordScenario(TurnScenarioMode.threePlanetsSandbox);
    expect(controller.sceneResetKey, key);

    final keys = {key};
    await controller.selectPlanet(moon);
    expect(keys.add(controller.sceneResetKey), isTrue);
    await controller.clearAllPlots();
    expect(keys.add(controller.sceneResetKey), isTrue);
    await controller.resetToSample();
    expect(keys.add(controller.sceneResetKey), isTrue);
    await controller.selectPlanet(earth);
    expect(keys.add(controller.sceneResetKey), isTrue);
  });

  test('操作は今の天体だけを変え、変化がなければ通知も保存もしない', () async {
    var writes = 0, notified = 0;
    final controller = TurnSandboxController(writeRaw: (_) async => writes++);
    addTearDown(controller.dispose);
    controller.addListener(() => notified++);
    await controller.selectPlanet(mars);
    await controller.placeOnPlot(0, 'mars_lab');
    expect(controller.currentBoard.placementAt(0)!.buildableId, 'mars_lab');
    for (final planet in [earth, moon]) {
      expect(
        controller.state.boards[planet]!.toJson(),
        SandboxBoard.sample(planet).toJson(),
      );
    }
    expect((writes, notified), (2, 2));
    await controller.selectPlanet(mars);
    await controller.placeOnPlot(0, 'mars_lab');
    await controller.placeOnPlot(99, 'mars_lab');
    await controller.placeOnPlot(0, 'earth_housing');
    await controller.clearPlot(2);
    await controller.upgradePlot(2);
    expect((writes, notified), (2, 2));
  });

  test('再起動後に3天体・選択・前回のモードを復元し、ほかの保存を1バイトも変えない', () async {
    final root = await Directory.systemTemp.createTemp('turn_sandbox_');
    addTearDown(() => root.delete(recursive: true));
    final saves = await Directory('${root.path}/saves').create();
    await FileSaveStore(
      saves,
      slot: 'normal',
    ).save(GameState.initial(DateTime.utc(2026, 10)).toJson());
    final frontier = TurnGameController(
      FileSaveStore(saves, slot: 'turn_p1_normal'),
    );
    await frontier.initialize();
    addTearDown(frontier.dispose);
    Map<String, List<int>> contents() => {
      for (final file in saves.listSync().whereType<File>())
        file.uri.pathSegments.last: file.readAsBytesSync(),
    };
    final before = contents();
    expect(before.keys, containsAll(['normal.json', 'turn_p1_normal.json']));

    TurnSandboxController open() {
      final storage = createTurnSandboxStorageIn(
        Directory('${root.path}/sandbox'),
      );
      return TurnSandboxController(
        readRaw: storage.read,
        writeRaw: storage.write,
      );
    }

    final first = open();
    await first.initialize();
    await first.recordScenario(TurnScenarioMode.threePlanetsSandbox);
    await first.placeOnPlot(2, 'earth_housing', level: 3);
    await first.selectPlanet(moon);
    await first.clearAllPlots();
    await first.selectPlanet(mars);
    await first.placeOnPlot(0, 'mars_fac_e13');
    final saved = first.state.toJson();
    first.dispose();

    final second = open();
    addTearDown(second.dispose);
    await second.initialize();
    expect(second.state.toJson(), saved);
    expect(second.activePlanet, mars);
    expect(second.lastScenario, TurnScenarioMode.threePlanetsSandbox);
    expect(second.state.boards[moon]!.builtCount, 0);

    expect(contents(), before);
    expect(
      Directory('${root.path}/sandbox')
          .listSync()
          .map((file) => file.uri.pathSegments.last),
      ['turn_sandbox_v1.json'],
    );
  });

  for (final raw in [null, '', '{', '[]', 'null', '"text"', '{"boards":3}']) {
    test('読めない保存内容 $raw でもサンプル都市で始まる', () async {
      final controller = TurnSandboxController(readRaw: () async => raw);
      addTearDown(controller.dispose);
      await controller.initialize();
      expect(controller.state.toJson(), initial());
    });
  }

  test('読み書きが失敗しても例外を出さず、操作を続けられる', () async {
    final controller = TurnSandboxController(
      readRaw: () async => throw const FileSystemException('denied'),
      writeRaw: (_) async => throw const FileSystemException('full'),
    );
    addTearDown(controller.dispose);
    await controller.initialize();
    await controller.placeOnPlot(1, 'earth_housing');
    await controller.upgradePlot(1);
    expect(controller.currentBoard.placementAt(1)!.level, 2);
  });

  test('変更はすぐ反映し、書き込みは順番どおりに1件ずつ行う', () async {
    final gate = Completer<void>();
    final written = <String>[];
    final controller = TurnSandboxController(
      writeRaw: (value) async {
        if (written.isEmpty) await gate.future;
        written.add((jsonDecode(value) as Map)['activePlanet'] as String);
      },
    );
    addTearDown(controller.dispose);
    final first = controller.selectPlanet(moon);
    final second = controller.selectPlanet(mars);
    expect(controller.activePlanet, mars);
    expect(written, isEmpty);
    gate.complete();
    await Future.wait([first, second]);
    expect(written, ['moon', 'mars']);
  });

  test('読み込み中の操作は、古い保存内容で上書きしない', () async {
    final gate = Completer<String?>();
    final controller = TurnSandboxController(readRaw: () => gate.future);
    addTearDown(controller.dispose);
    final loading = controller.initialize();
    await controller.selectPlanet(mars);
    gate.complete(jsonEncode(initial()));
    await loading;
    expect(controller.activePlanet, mars);
  });

  test('破棄した後は、読み込みや書き込みが終わっても通知しない', () async {
    final read = Completer<String?>(), write = Completer<void>();
    final loading = TurnSandboxController(readRaw: () => read.future);
    final writing = TurnSandboxController(writeRaw: (_) => write.future);
    var notified = 0;
    writing.addListener(() => notified++);
    final loaded = loading.initialize();
    final written = writing.selectPlanet(moon);
    expect(notified, 1);
    loading.dispose();
    writing.dispose();
    read.complete(
      jsonEncode(TurnSandboxState.initial(activePlanet: mars).toJson()),
    );
    write.complete();
    await loaded;
    await written;
    await writing.selectPlanet(mars);
    expect(notified, 1);
    expect(loading.activePlanet, earth);
    expect(writing.activePlanet, moon);
  });

  test('フリー開発の保存が読めなくても、シナリオは開く', () async {
    final sandbox = TurnSandboxController(
      readRaw: () async => throw const FileSystemException('denied'),
    );
    addTearDown(sandbox.dispose);
    await sandbox.initialize();
    final frontier = TurnGameController(MemoryRepository(newWorld().toJson()));
    addTearDown(frontier.dispose);
    await frontier.initialize();
    expect(frontier.state!.turn, 25);
  });
}
