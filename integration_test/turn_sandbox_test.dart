import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_scene/scene.dart' as fs;
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:mars_terraforming/application/turn/turn_game_controller.dart';
import 'package:mars_terraforming/application/turn/turn_sandbox_controller.dart';
import 'package:mars_terraforming/domain/turn/turn_sandbox_state.dart';
import 'package:mars_terraforming/infrastructure/file_save_store.dart';
import 'package:mars_terraforming/infrastructure/turn/turn_sandbox_storage_native.dart';
import 'package:mars_terraforming/presentation/turn/turn_app.dart';
import 'package:mars_terraforming/rendering/city_scene.dart';

import '../test/turn/turn_test_support.dart';

/// Visits the three bodies with the real 3D scene. Only temporary directories
/// are used; no save of the installed app is opened.
void main() {
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('シナリオ選択から3天体を建て、再起動後に復元してM1へ戻る', (tester) async {
    await SystemChrome.setPreferredOrientations([
      DeviceOrientation.landscapeLeft,
      DeviceOrientation.landscapeRight,
    ]);
    final root = await Directory.systemTemp.createTemp('mars-sandbox-');
    addTearDown(() => root.delete(recursive: true));
    final saves = Directory('${root.path}/saves');
    FileSaveStore openSave() => FileSaveStore(saves, slot: 'turn_p1_test');
    await openSave().save(newWorld().toJson());
    Map<String, List<int>> savedWorlds() => {
      for (final file in saves.listSync().whereType<File>())
        file.uri.pathSegments.last: file.readAsBytesSync(),
    };
    final worldsBefore = savedWorlds();
    final storage = createTurnSandboxStorageIn(
      Directory('${root.path}/sandbox'),
    );

    late TurnGameController frontier;
    late TurnSandboxController sandbox;
    var launches = 0;
    const skip = 'city-construction-skip';
    Finder key(String name) => find.byKey(Key(name));

    Future<void> settle() async {
      await tester.pump(const Duration(milliseconds: 50));
      await tester.pump(const Duration(milliseconds: 400));
      expect(tester.takeException(), isNull);
    }

    Future<void> tap(String name) async {
      await tester.ensureVisible(key(name));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.tap(key(name));
      await settle();
    }

    /// A process restart: nothing but the stored files survives.
    Future<void> launch() async {
      frontier = TurnGameController(openSave());
      sandbox = TurnSandboxController(
        readRaw: storage.read,
        writeRaw: storage.write,
      );
      await sandbox.initialize();
      await tester.pumpWidget(
        TurnApp(
          key: ValueKey(launches++),
          controller: frontier,
          sandboxController: sandbox,
          showScenarioSelectorOnLaunch: true,
        ),
      );
      await frontier.initialize();
      expect(frontier.error, isNull);
      await settle();
      expect(key('turn-scenario-selector'), findsOneWidget);
      expect(find.byType(fs.SceneView), findsNothing);
    }

    Future<void> waitForScene() async {
      for (
        var i = 0;
        i < 100 && find.byType(fs.SceneView).evaluate().isEmpty;
        i++
      ) {
        await tester.pump(const Duration(milliseconds: 200));
      }
      expect(find.byType(fs.SceneView), findsOneWidget);
      expect(find.textContaining('3Dを開始できない'), findsNothing);
      await settle();
    }

    Future<void> shot(String name) async {
      try {
        await binding.takeScreenshot('sandbox-$name');
      } on MissingPluginException {
        // Some targets cannot take pictures; every other check still counts.
        debugPrint('No screenshot support: sandbox-$name');
      }
    }

    /// The models of a newly shown body arrive within a few seconds.
    Future<void> restingShot(String name) async {
      await tester.pump(const Duration(seconds: 3));
      await tester.pump(const Duration(seconds: 1));
      await shot(name);
    }

    Future<void> tapTile(int plot) async {
      final scene = find.byType(CityScene);
      final projected = tester
          .widget<CityScene>(scene)
          .cameraController!
          .projectPlot(plot)!;
      await tester.tapAt(tester.getTopLeft(scene) + projected.center);
      await settle();
      expect(key('turn-sandbox-radial-close'), findsOneWidget);
    }

    bool building() => find
        .byType(fs.SceneView)
        .evaluate()
        .map((element) => (element.widget as fs.SceneView).scene!.root)
        .any((root) => root.children.any((n) => n.name == '建築中の動的な層'));

    /// Gives one order on a tile and watches the whole sequence.
    Future<void> build(int plot, String action, {String? name}) async {
      await tapTile(plot);
      await tester.tap(key('turn-sandbox-radial-$action'));
      await tester.pump(const Duration(milliseconds: 50));
      await tester.pump(const Duration(milliseconds: 50));
      expect(key('turn-sandbox-radial-close'), findsNothing);
      expect(key(skip).hitTestable(), findsOneWidget);
      expect(building(), isTrue);
      if (name != null) {
        for (var i = 0; i < 22; i++) {
          await tester.pump(const Duration(milliseconds: 50));
        }
        await shot(name);
      }
      final wait = Stopwatch()..start();
      while (key(skip).evaluate().isNotEmpty && wait.elapsed.inSeconds < 30) {
        await tester.pump(const Duration(milliseconds: 40));
      }
      expect(key(skip), findsNothing);
      expect(building(), isFalse);
      await tester.pump(const Duration(milliseconds: 500));
      expect(tester.hasRunningAnimations, isFalse);
      expect(tester.takeException(), isNull);
    }

    Future<void> visit(SandboxPlanet planet) async {
      await tap('turn-sandbox-planet-${planet.name}');
      expect(
        tester.widget<CityScene>(find.byType(CityScene)).cityId,
        planet.cityId,
      );
      expect(key(skip), findsNothing);
      expect(building(), isFalse);
      await waitForScene();
    }

    Future<void> boardAction(String name) async {
      await tap('turn-sandbox-board-menu');
      await tap('turn-sandbox-action-$name');
      await tester.pump(const Duration(milliseconds: 500));
      expect(key(skip), findsNothing);
      expect(building(), isFalse);
    }

    SandboxPlotPlacement at(int plot) =>
        sandbox.currentBoard.placementAt(plot)!;

    await launch();
    addTearDown(() => frontier.dispose());
    addTearDown(() => sandbox.dispose());
    await shot('01-selector');
    await tap('turn-scenario-three-planets');
    await waitForScene();
    await restingShot('02-earth');
    await build(18, 'build-earth_housing', name: '03-earth-build');
    expect(at(18).buildableId, 'earth_housing');

    await visit(SandboxPlanet.moon);
    await restingShot('04-moon');
    await build(17, 'build-moon_fac_m13', name: '05-moon-build');
    expect(at(17).buildableId, 'moon_fac_m13');

    await visit(SandboxPlanet.mars);
    await restingShot('06-mars');
    await tapTile(13);
    await restingShot('07-mars-radial');
    await tap('turn-sandbox-radial-close');
    await build(13, 'upgrade', name: '08-mars-upgrade');
    expect(at(13).level, 3);
    await build(6, 'build-mars_hab_ug', name: '09-mars-rebuild');
    expect(at(6).buildableId, 'mars_hab_ug');

    await tapTile(13);
    await tap('turn-sandbox-radial-more');
    expect(key('turn-sandbox-palette'), findsOneWidget);
    await restingShot('10-palette');
    await tap('turn-sandbox-palette-close');

    await boardAction('clear');
    expect(sandbox.currentBoard.builtCount, 0);
    await restingShot('11-mars-cleared');
    await boardAction('sample');
    expect(
      sandbox.currentBoard.toJson(),
      SandboxBoard.sample(SandboxPlanet.mars).toJson(),
    );

    final before = sandbox.state.toJson();
    await tester.pumpWidget(const SizedBox.shrink());
    frontier.dispose();
    sandbox.dispose();
    await launch();
    expect(sandbox.state.toJson(), before);
    expect(find.text('前回'), findsOneWidget);
    await tap('turn-scenario-three-planets');
    await waitForScene();
    expect(
      tester.widget<CityScene>(find.byType(CityScene)).cityId,
      'mars_arcadia',
    );
    await restingShot('12-restored');

    await tap('turn-sandbox-scenario-button');
    expect(find.byType(fs.SceneView), findsNothing);
    await tap('turn-scenario-mars-frontier');
    await waitForScene();
    expect(key('turn-opening-finish'), findsOneWidget);
    expect(frontier.state!.turn, 25);
    await restingShot('13-frontier');
    expect(savedWorlds(), worldsBefore);
  }, timeout: const Timeout(Duration(minutes: 10)));
}
