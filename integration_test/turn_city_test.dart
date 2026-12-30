import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_scene/scene.dart' as fs;
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:mars_terraforming/application/turn/turn_game_controller.dart';
import 'package:mars_terraforming/application/turn/turn_hud_preferences_controller.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';
import 'package:mars_terraforming/infrastructure/file_save_store.dart';
import 'package:mars_terraforming/infrastructure/turn/turn_hud_preferences_storage_native.dart';
import 'package:mars_terraforming/presentation/mission_adviser.dart';
import 'package:mars_terraforming/presentation/turn/turn_app.dart';
import 'package:mars_terraforming/rendering/city_scene.dart';

import '../test/turn/turn_test_support.dart';

/// Plays the recorded route through the real screens and 3D scene. Only a
/// temporary directory is used; no slot of the installed app is opened.
void main() {
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();
  testWidgets('ターン制の街を開始から40ターン目まで進め、途中と終了後に復元する', (tester) async {
    await SystemChrome.setPreferredOrientations([
      DeviceOrientation.landscapeLeft,
      DeviceOrientation.landscapeRight,
    ]);
    final directory = await Directory.systemTemp.createTemp('mars-turn-m1-');
    addTearDown(() => directory.delete(recursive: true));
    FileSaveStore open() => FileSaveStore(directory, slot: 'turn_p1_test');
    // Display settings use their own directory, as in the installed app.
    final hudDirectory = await Directory.systemTemp.createTemp('mars-hud-');
    addTearDown(() => hudDirectory.delete(recursive: true));
    final hudStorage = createTurnHudPreferencesStorageIn(hudDirectory);
    // A fixed seed makes the offered doctrines match the recorded route.
    await open().save(newWorld().toJson());

    late TurnGameController controller;
    late TurnHudPreferencesController hud;
    var launches = 0;

    Finder key(String name) => find.byKey(Key(name));

    Future<void> settle() async {
      final wait = Stopwatch()..start();
      do {
        await tester.pump(const Duration(milliseconds: 50));
      } while (controller.busy && wait.elapsed.inSeconds < 30);
      expect(controller.busy, isFalse);
      expect(controller.error, isNull);
      await tester.pump(const Duration(milliseconds: 300));
      expect(tester.takeException(), isNull);
    }

    /// A process restart: nothing but the stored files survives.
    Future<void> launch() async {
      controller = TurnGameController(open());
      await controller.initialize();
      expect(controller.error, isNull);
      expect(controller.recovered, isFalse);
      hud = TurnHudPreferencesController(
        readRaw: hudStorage.read,
        writeRaw: hudStorage.write,
      );
      await hud.initialize();
      await tester.pumpWidget(
        TurnApp(
          key: ValueKey(launches++),
          controller: controller,
          hudPreferences: hud,
        ),
      );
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

    Future<void> relaunch() async {
      final before = controller.state!.toJson();
      final settings = hud.preferences;
      await tester.pumpWidget(const SizedBox.shrink());
      controller.dispose();
      hud.dispose();
      await launch();
      expect(controller.state!.toJson(), before);
      expect(hud.preferences, settings);
    }

    Future<void> tap(String name) async {
      await tester.ensureVisible(key(name));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.tap(key(name));
      await settle();
    }

    /// The rail's buttons also close, so an open panel is left alone.
    Future<void> openPopout(String name) async {
      if (key('turn-panel-$name').evaluate().isEmpty) {
        await tap(
          name == 'settings' ? 'turn-hud-settings-button' : 'turn-tab-$name',
        );
      }
      expect(key('turn-panel-$name'), findsOneWidget);
    }

    Future<void> closePopout() async {
      if (key('turn-popout-close').evaluate().isNotEmpty) {
        await tap('turn-popout-close');
      }
    }

    /// Taps the 3D scene itself, where the camera says the plot is.
    Future<void> tapTile(int plot) async {
      final scene = find.byType(CityScene);
      final projected = tester
          .widget<CityScene>(scene)
          .cameraController!
          .projectPlot(plot)!;
      expect(projected.viewportSize, tester.getSize(scene));
      await tester.tapAt(tester.getTopLeft(scene) + projected.center);
      await settle();
    }

    Future<void> selectPlot(int plot) async {
      await tap('turn-toggle-map');
      await tap('turn-map-plot-$plot');
      await tap('turn-toggle-map');
    }

    Future<void> shot(String name) async {
      await tester.pump(const Duration(seconds: 3));
      await binding.takeScreenshot('turn-$name');
    }

    const skip = 'city-construction-skip';
    bool building() => find
        .byType(fs.SceneView)
        .evaluate()
        .map((element) => (element.widget as fs.SceneView).scene!.root)
        .any((root) => root.children.any((n) => n.name == '建築中の動的な層'));

    /// Reads the report longer than a sequence lasts, then watches the
    /// confirmed building being built and the city coming to rest.
    Future<void> watchConstruction(String name) async {
      await tester.pump(const Duration(milliseconds: 100));
      for (var i = 0; i < 60; i++) {
        await tester.pump(const Duration(milliseconds: 50));
      }
      expect(key(skip), findsNothing);
      expect(building(), isTrue, reason: '報告の裏で演出が終わった');
      await tap('turn-report-acknowledge');
      expect(key(skip).hitTestable(), findsOneWidget);
      expect(building(), isTrue);
      await binding.takeScreenshot('turn-$name');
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

    await launch();
    addTearDown(() => controller.dispose());
    addTearDown(() => hud.dispose());
    await shot('01-opening');
    await tap('turn-opening-finish');
    // Luna guides from her one place, and the dial asks for the doctrine.
    expect(key('turn-luna-coach-bubble'), findsOneWidget);
    expect(find.byType(MinaAvatar), findsOneWidget);
    expect(key('turn-confirm-attention-badge'), findsOneWidget);
    await shot('02-doctrine');
    await tap('turn-popout-close');
    await shot('20-coach');
    await tap('turn-confirm');
    expect(controller.state!.turn, 25);
    expect(key('turn-panel-doctrine'), findsOneWidget);

    for (final (index, plan) in recordedRoute.indexed) {
      final turn = 25 + index;
      expect(controller.state!.turn, turn);
      if (plan.doctrineId case final doctrine?) {
        await openPopout('doctrine');
        await tap('turn-doctrine-${doctrine.name}');
        if (plan.compactCenter case final center?) {
          await selectPlot(center);
          await tap('turn-set-center');
        }
      }
      if (plan.construction case final construction?) {
        if (turn == 28) {
          // The same order, given directly on the city.
          await closePopout();
          await shot('12-fullscreen-city');
          await tapTile(construction.plotIndex);
          expect(key('turn-radial-close'), findsOneWidget);
          await shot('13-radial');
          await tap('turn-radial-build-${construction.type.name}');
          expect(key('turn-radial-close'), findsNothing);
        } else {
          await openPopout('plot');
          await selectPlot(construction.plotIndex);
          await tap('turn-build-${construction.type.name}');
        }
      }
      expect(controller.state!.plan, plan);
      final expected = TurnResolver.forecast(
        controller.state!,
        plan,
      ).projection!.nextState;

      if (turn == 25) {
        // Real fonts only: every figure fits without scrolling the bar.
        expect(
          tester.getRect(key('turn-chip-power')).right,
          lessThanOrEqualTo(tester.getRect(key('turn-status-scroll')).right),
        );
        await shot('03-planned');
        await closePopout();
        await tap('turn-chip-water');
        expect(key('turn-status-detail'), findsOneWidget);
        await shot('19-status-detail');
        await tap('turn-chip-water');
        expect(key('turn-status-detail'), findsNothing);
      }
      if (turn == 33) {
        await shot('05-planned-late');
        await tap('turn-toggle-map');
        await shot('06-doctrine-map');
        await tap('turn-toggle-map');
        await openPopout('balance');
        await shot('07-balance');
      }
      if (turn == 30) {
        await openPopout('settings');
        await tap('turn-hud-size-large');
        await tap('turn-hud-side-right');
        expect(key('turn-hud-coach-toggle'), findsOneWidget);
        await shot('14-large-right');
        expect(
          tester.getCenter(key('turn-edge-rail')).dx,
          greaterThan(tester.getCenter(key('turn-confirm')).dx),
        );
      }
      if (turn == 31) {
        expect(hud.size, TurnHudSize.large);
        expect(hud.side, TurnHudSide.right);
        await openPopout('settings');
        await tap('turn-hud-size-compact');
        await shot('15-compact-right');
        await tap('turn-hud-size-standard');
        await tap('turn-hud-side-left');
        await closePopout();
        await tap('turn-hud-luna-badge');
        await shot('16-luna-advice');
        await tap('turn-luna-advisor-close');
      }
      // A draft survives a restart as well as a confirmed turn does.
      if (turn == 30) await relaunch();
      if (turn == 36) await shot('08-rebuild');

      if (turn == 25) {
        await tap('turn-forecast');
        await shot('04-forecast');
        await tap('turn-forecast-confirm');
      } else {
        await tap('turn-confirm');
        if (plan.construction == null) await tap('turn-forecast-confirm');
      }
      expect(controller.state!.toJson(), expected.toJson());
      expect(
        controller.state!.city.toJson(),
        playRoute(index + 1).city.toJson(),
      );
      if (turn == 27) await relaunch();
      if (turn == 32) await shot('09-report');
      // A new district on turn 25 and a rebuilt one on turn 36.
      if (turn == 25) {
        await watchConstruction('17-construction');
      } else if (turn == 36) {
        await watchConstruction('18-rebuilding');
      } else {
        await tap('turn-report-acknowledge');
      }
    }

    expect(controller.state!.isEnded, isTrue);
    expect(controller.state!.goalFirstMetTurn, 32);
    expect(key('turn-result-restart'), findsOneWidget);
    await shot('10-result');
    await relaunch();
    expect(key('turn-result-restart'), findsOneWidget);
    await tap('turn-result-city');
    await shot('11-ended-city');
    // A new world replaces the old city without any construction.
    await openPopout('settings');
    await tap('turn-restart');
    await tap('turn-restart-confirm');
    expect(controller.state!.turn, 25);
    expect(key('turn-panel-doctrine'), findsOneWidget);
    expect(key(skip), findsNothing);
    expect(building(), isFalse);
    // The button and the opened panel come to rest first.
    await tester.pump(const Duration(milliseconds: 500));
    await tester.pump();
    expect(key(skip), findsNothing);
    expect(tester.hasRunningAnimations, isFalse);
    // Only this test's own slot exists below the temporary directory.
    expect(
      directory
          .listSync(recursive: true)
          .whereType<File>()
          .every((file) => file.uri.pathSegments.last.contains('turn_p1_test')),
      isTrue,
    );
    expect(hudDirectory.listSync().map((file) => file.uri.pathSegments.last), [
      'turn_hud_preferences.json',
    ]);
  }, timeout: const Timeout(Duration(minutes: 15)));
}
