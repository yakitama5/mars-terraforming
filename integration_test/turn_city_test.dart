import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_scene/scene.dart' as fs;
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:mars_terraforming/application/turn/turn_game_controller.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';
import 'package:mars_terraforming/infrastructure/file_save_store.dart';
import 'package:mars_terraforming/presentation/turn/turn_app.dart';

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
    // A fixed seed makes the offered doctrines match the recorded route.
    await open().save(newWorld().toJson());

    late TurnGameController controller;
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
      await tester.pumpWidget(
        TurnApp(key: ValueKey(launches++), controller: controller),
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
      await tester.pumpWidget(const SizedBox.shrink());
      controller.dispose();
      await launch();
      expect(controller.state!.toJson(), before);
    }

    Future<void> tap(String name) async {
      await tester.ensureVisible(key(name));
      await tester.pump(const Duration(milliseconds: 100));
      await tester.tap(key(name));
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

    await launch();
    addTearDown(() => controller.dispose());
    await shot('01-opening');
    await tap('turn-opening-finish');
    await shot('02-doctrine');

    for (final (index, plan) in recordedRoute.indexed) {
      final turn = 25 + index;
      expect(controller.state!.turn, turn);
      if (plan.doctrineId case final doctrine?) {
        await tap('turn-tab-doctrine');
        await tap('turn-doctrine-${doctrine.name}');
        if (plan.compactCenter case final center?) {
          await selectPlot(center);
          await tap('turn-set-center');
        }
      }
      if (plan.construction case final construction?) {
        await tap('turn-tab-plot');
        await selectPlot(construction.plotIndex);
        await tap('turn-build-${construction.type.name}');
      }
      expect(controller.state!.plan, plan);
      final expected = TurnResolver.forecast(
        controller.state!,
        plan,
      ).projection!.nextState;

      if (turn == 25) {
        // Real fonts only: all four balances fit without scrolling the bar,
        // even while the widest warnings are shown.
        final power = find.descendant(
          of: key('turn-status-scroll'),
          matching: find.textContaining('電力'),
        );
        expect(
          tester.getRect(power).right,
          lessThanOrEqualTo(tester.getRect(key('turn-status-scroll')).right),
        );
        await shot('03-planned');
      }
      if (turn == 33) {
        await shot('05-planned-late');
        await tap('turn-toggle-map');
        await shot('06-doctrine-map');
        await tap('turn-toggle-map');
        await tap('turn-tab-balance');
        await shot('07-balance');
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
      await tap('turn-report-acknowledge');
    }

    expect(controller.state!.isEnded, isTrue);
    expect(controller.state!.goalFirstMetTurn, 32);
    expect(key('turn-result-restart'), findsOneWidget);
    await shot('10-result');
    await relaunch();
    expect(key('turn-result-restart'), findsOneWidget);
    await tap('turn-result-city');
    await shot('11-ended-city');
    // Only this test's own slot exists below the temporary directory.
    expect(
      directory
          .listSync(recursive: true)
          .whereType<File>()
          .every((file) => file.uri.pathSegments.last.contains('turn_p1_test')),
      isTrue,
    );
  }, timeout: const Timeout(Duration(minutes: 15)));
}
