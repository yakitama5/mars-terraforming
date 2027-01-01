import 'dart:convert';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/application/turn/turn_game_controller.dart';
import 'package:mars_terraforming/application/turn/turn_sandbox_controller.dart';
import 'package:mars_terraforming/domain/turn/turn_sandbox_state.dart';
import 'package:mars_terraforming/presentation/turn/turn_app.dart';
import 'package:mars_terraforming/presentation/turn/turn_hud_theme.dart';
import 'package:mars_terraforming/rendering/city_scene.dart';

import 'turn_test_support.dart';

Finder key(String value) => find.byKey(Key(value));

const skip = 'city-construction-skip';
const selector = 'turn-scenario-selector';
const cards = ['turn-scenario-mars-frontier', 'turn-scenario-three-planets'];
const planets = [
  'turn-sandbox-planet-earth',
  'turn-sandbox-planet-moon',
  'turn-sandbox-planet-mars',
];
const actions = [
  'turn-sandbox-palette-toggle',
  'turn-sandbox-board-menu',
  'turn-sandbox-scenario-button',
];
const camera = [
  'turn-camera-zoom-in',
  'turn-camera-zoom-out',
  'turn-camera-menu',
];

typedef Shown = ({
  TurnGameController frontier,
  TurnSandboxController sandbox,
  MemoryRepository saves,
});

Future<Shown> show(
  WidgetTester tester, {
  Size size = const Size(1280, 800),
  EdgeInsets insets = EdgeInsets.zero,
  double scale = 1,
  bool reduceMotion = true,
  TurnScenarioMode? open = TurnScenarioMode.threePlanetsSandbox,
  TurnSandboxState? state,
  MemoryRepository? saves,
}) async {
  final padding = FakeViewPadding(
    left: insets.left,
    top: insets.top,
    right: insets.right,
    bottom: insets.bottom,
  );
  tester.view
    ..devicePixelRatio = 1
    ..physicalSize = size
    ..padding = padding
    ..viewPadding = padding;
  tester.platformDispatcher
    ..textScaleFactorTestValue = scale
    ..accessibilityFeaturesTestValue = FakeAccessibilityFeatures(
      disableAnimations: reduceMotion,
    );
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearAllTestValues);
  final repository =
      saves ??
      MemoryRepository(
        playRoute(2)
            .copyWith(openingSeen: true, reportAcknowledged: true)
            .toJson(),
      );
  final frontier = TurnGameController(repository);
  final sandbox = TurnSandboxController.inMemory(state);
  addTearDown(frontier.dispose);
  addTearDown(sandbox.dispose);
  await frontier.initialize();
  await tester.pumpWidget(
    TurnApp(
      controller: frontier,
      sandboxController: sandbox,
      showScenarioSelectorOnLaunch: open == null,
      initialScenario: open ?? TurnScenarioMode.marsFrontier,
      renderScene: false,
    ),
  );
  await tester.pump();
  return (frontier: frontier, sandbox: sandbox, saves: repository);
}

Future<void> tap(WidgetTester tester, String name) async {
  await tester.ensureVisible(key(name));
  await tester.pump();
  expect(key(name).hitTestable(), findsOneWidget, reason: name);
  await tester.tap(key(name));
  await tester.pump();
  await tester.pump();
}

Future<void> boardAction(WidgetTester tester, String name) async {
  await tap(tester, 'turn-sandbox-board-menu');
  await tester.pump(const Duration(seconds: 1));
  await tap(tester, 'turn-sandbox-action-$name');
  await tester.pump(const Duration(seconds: 1));
}

CityScene scene(WidgetTester tester) => tester.widget(find.byType(CityScene));

Future<void> tapTile(WidgetTester tester, int plot) async {
  await tester.tapAt(
    tester.getTopLeft(find.byType(CityScene)) +
        scene(tester).cameraController!.projectPlot(plot)!.center,
  );
  await tester.pump();
  // The menu grows in; its nodes are measured once it has settled.
  await tester.pump(const Duration(milliseconds: 200));
}

/// Every mounted node or card of one kind, by the start of its key.
List<String> named(WidgetTester tester, String prefix) => [
  for (final element in find.byWidgetPredicate((widget) {
    final key = widget.key;
    return key is ValueKey<String> && key.value.startsWith(prefix);
  }).evaluate())
    (element.widget.key! as ValueKey<String>).value,
];

/// At least 44 pixels each way, in the safe area, reachable and apart.
void expectUsable(
  WidgetTester tester,
  Iterable<String> names, {
  bool reachable = true,
}) {
  final safe = TurnHudLayout.resolveSafePadding(
    MediaQueryData.fromView(tester.view),
  ).deflateRect(Offset.zero & tester.view.physicalSize);
  final rects = <String, Rect>{};
  for (final name in names) {
    if (reachable) {
      expect(key(name).hitTestable(), findsOneWidget, reason: name);
    }
    final rect = tester.getRect(key(name));
    expect(rect.width, greaterThanOrEqualTo(44), reason: name);
    expect(rect.height, greaterThanOrEqualTo(44), reason: name);
    expect(rect.intersect(safe), rect, reason: '$name $rect / $safe');
    for (final MapEntry(key: other, value: otherRect) in rects.entries) {
      expect(
        rect.deflate(.01).overlaps(otherRect),
        isFalse,
        reason: '$name $rect / $other $otherRect',
      );
    }
    rects[name] = rect;
  }
}

void main() {
  group('シナリオの選択', () {
    testWidgets('既定では従来どおりM1が直接開く', (tester) async {
      await show(tester, open: TurnScenarioMode.marsFrontier);
      expect(key('turn-confirm'), findsOneWidget);
      expect(key(selector), findsNothing);
      expect(scene(tester).cityId, 'mars_arcadia');
    });

    testWidgets('M1の設定から選択画面とフリー開発を往復しても、M1の保存は変わらない', (tester) async {
      final shown = await show(tester, open: TurnScenarioMode.marsFrontier);
      final before = jsonEncode(shown.saves.data);
      final world = shown.frontier.state;
      await tap(tester, 'turn-hud-settings-button');
      expectUsable(tester, ['turn-open-scenario-selector']);
      await tap(tester, 'turn-open-scenario-selector');
      expect(key(selector), findsOneWidget);
      expect(find.byType(CityScene), findsNothing, reason: '3Dを二重に持たない');
      expect(find.text('T27/40'), findsOneWidget);

      await tap(tester, 'turn-scenario-three-planets');
      expect(find.byType(CityScene), findsOneWidget);
      expect(shown.sandbox.lastScenario, TurnScenarioMode.threePlanetsSandbox);
      await boardAction(tester, 'clear');
      await tap(tester, 'turn-sandbox-scenario-button');
      expect(find.text('前回'), findsOneWidget);
      expect(find.text('21区画開発中'), findsOneWidget);

      await tap(tester, 'turn-scenario-mars-frontier');
      expect(key('turn-confirm'), findsOneWidget);
      expect(shown.sandbox.lastScenario, TurnScenarioMode.marsFrontier);
      expect(shown.frontier.state, same(world));
      expect(shown.saves.saves, 0);
      expect(jsonEncode(shown.saves.data), before);
    });

    testWidgets('M1の保存を開けなくても、選択画面からフリー開発を遊べる', (tester) async {
      await show(
        tester,
        open: TurnScenarioMode.marsFrontier,
        saves: MemoryRepository({'broken': true}),
      );
      expect(key('turn-load-retry'), findsOneWidget);
      await tap(tester, 'turn-open-scenario-selector');
      expect(find.text('要確認'), findsOneWidget);
      await tap(tester, 'turn-scenario-three-planets');
      expect(key('turn-sandbox-planet-switcher'), findsOneWidget);
    });

    testWidgets('コントローラを渡さなくても遊べ、往復しても街が残る', (tester) async {
      final frontier = TurnGameController(
        MemoryRepository(newWorld().toJson()),
      );
      addTearDown(frontier.dispose);
      await frontier.initialize();
      await tester.pumpWidget(
        TurnApp(
          controller: frontier,
          showScenarioSelectorOnLaunch: true,
          renderScene: false,
        ),
      );
      expect(find.text('新規'), findsOneWidget);
      await tap(tester, 'turn-scenario-three-planets');
      await tap(tester, 'turn-sandbox-planet-moon');
      await tap(tester, 'turn-sandbox-scenario-button');
      await tap(tester, 'turn-scenario-three-planets');
      expect(scene(tester).cityId, 'moon_south_pole');
    });
  });

  group('3天体の街', () {
    testWidgets('ピルで地形と光を切り替え、同じCitySceneを使い続ける', (tester) async {
      final shown = await show(tester);
      final state = tester.state(find.byType(CityScene));
      for (final planet in [
        SandboxPlanet.moon,
        SandboxPlanet.mars,
        SandboxPlanet.earth,
      ]) {
        await tapTile(tester, 13);
        expect(key('turn-sandbox-radial-close'), findsOneWidget);
        final previous = scene(tester).sceneResetKey;
        await tap(tester, 'turn-sandbox-planet-${planet.name}');
        final city = scene(tester);
        expect(city.cityId, planet.cityId);
        expect((city.earth, city.moon), (planet.isEarth, planet.isMoon));
        expect(city.selectedPlot, 12);
        expect(city.sceneResetKey, isNot(previous));
        expect(tester.state(find.byType(CityScene)), same(state));
        expect(key('turn-sandbox-radial-close'), findsNothing);
        expect(
          find.text('${SandboxBoard.sample(planet).builtCount}/25'),
          findsOneWidget,
        );
        expect(shown.sandbox.activePlanet, planet);
      }
    });

    testWidgets('ラジアルから建設・レベルアップ・建て替え・更地化し、施設の一覧も開ける', (tester) async {
      final shown = await show(tester);
      SandboxPlotPlacement? plot() =>
          shown.sandbox.currentBoard.placementAt(18);
      Future<void> act(String name) async {
        await tapTile(tester, 18);
        await tap(tester, 'turn-sandbox-radial-$name');
        expect(key('turn-sandbox-radial-close'), findsNothing);
      }

      await tapTile(tester, 18);
      expect(key('turn-sandbox-radial-upgrade'), findsNothing);
      expect(key('turn-sandbox-radial-clear'), findsNothing);
      await tap(tester, 'turn-sandbox-radial-close');
      await act('build-earth_housing');
      expect(plot()!.toJson(), {'id': 'earth_housing', 'level': 1});
      await act('upgrade');
      await act('upgrade');
      expect(plot()!.level, 3);
      await tapTile(tester, 18);
      expect(key('turn-sandbox-radial-upgrade'), findsNothing);
      await tap(tester, 'turn-sandbox-radial-build-earth_campus');
      expect(plot()!.toJson(), {'id': 'earth_campus', 'level': 1});
      await act('clear');
      expect(plot(), isNull);
      await act('more');
      await tap(tester, 'turn-sandbox-build-earth_fac_r15');
      expect(plot()!.buildableId, 'earth_fac_r15');
    });

    testWidgets('パレットから3天体の全51種類を建てられる', (tester) async {
      final shown = await show(tester);
      await tap(tester, 'turn-sandbox-palette-toggle');
      for (final planet in SandboxPlanet.values) {
        await tap(tester, 'turn-sandbox-planet-${planet.name}');
        for (final kind in SandboxBuildKind.values) {
          await tap(tester, 'turn-sandbox-tab-${kind.name}');
          for (final item in SandboxCatalog.ofKind(planet, kind)) {
            if (shown.sandbox.currentBoard.placementAt(12)?.buildableId !=
                item.id) {
              await tap(tester, 'turn-sandbox-build-${item.id}');
            }
            expect(
              shown.sandbox.currentBoard.placementAt(12)!.buildableId,
              item.id,
            );
          }
        }
      }
    });

    testWidgets('パレットで別の区画を選び、レベルアップと更地化ができる', (tester) async {
      final shown = await show(tester);
      await tap(tester, 'turn-sandbox-palette-toggle');
      await tapTile(tester, 18);
      expect(key('turn-sandbox-radial-close'), findsNothing);
      expect(find.text('区画19 · 平地'), findsOneWidget);
      await tap(tester, 'turn-sandbox-build-earth_housing');
      await tap(tester, 'turn-sandbox-palette-upgrade');
      expect(shown.sandbox.currentBoard.placementAt(18)!.level, 2);
      await tap(tester, 'turn-sandbox-palette-clear');
      expect(shown.sandbox.currentBoard.placementAt(18), isNull);
      await tap(tester, 'turn-sandbox-palette-close');
      expect(key('turn-sandbox-palette'), findsNothing);
    });

    testWidgets('Escで、メニューとパレットを閉じる', (tester) async {
      await show(tester);
      await tapTile(tester, 18);
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      expect(key('turn-sandbox-radial-close'), findsNothing);
      await tap(tester, 'turn-sandbox-palette-toggle');
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      expect(key('turn-sandbox-palette'), findsNothing);
    });
  });

  group('建築の演出', () {
    Future<void> expectBuilding(
      WidgetTester tester, {
      bool skipIt = false,
    }) async {
      expect(key(skip).hitTestable(), findsOneWidget);
      expectUsable(tester, [...planets, ...actions, skip]);
      if (skipIt) {
        await tap(tester, skip);
      } else {
        for (var i = 0; i < 80 && key(skip).evaluate().isNotEmpty; i++) {
          await tester.pump(const Duration(milliseconds: 50));
        }
      }
      expect(key(skip), findsNothing);
    }

    testWidgets('新設・レベルアップ・建て替え・施設で出て、終わると消える', (tester) async {
      await show(tester, reduceMotion: false);
      await tester.pump(const Duration(seconds: 1));
      expect(key(skip), findsNothing);
      for (final (step, name) in [
        'build-earth_housing',
        'upgrade',
        'build-earth_industry',
      ].indexed) {
        await tapTile(tester, 18);
        await tap(tester, 'turn-sandbox-radial-$name');
        await expectBuilding(tester, skipIt: step == 1);
      }
      await tap(tester, 'turn-sandbox-palette-toggle');
      await tap(tester, 'turn-sandbox-tab-facility');
      await tester.pump(const Duration(milliseconds: 200));
      // A district becomes a facility, and that one becomes another.
      for (final id in ['earth_fac_m25', 'earth_fac_base_lab']) {
        await tap(tester, 'turn-sandbox-build-$id');
        expect(
          tester
              .getRect(key(skip))
              .overlaps(tester.getRect(key('turn-sandbox-palette'))),
          isFalse,
        );
        await expectBuilding(tester);
      }
      await tap(tester, 'turn-sandbox-palette-clear');
      expect(key(skip), findsNothing);
    });

    testWidgets('天体の切り替え・全更地・サンプル配置では出ない', (tester) async {
      final shown = await show(tester, reduceMotion: false);
      for (final planet in ['moon', 'mars', 'earth']) {
        await tap(tester, 'turn-sandbox-planet-$planet');
        expect(key(skip), findsNothing);
        await boardAction(tester, 'clear');
        expect(shown.sandbox.currentBoard.builtCount, 0);
        expect(find.text('0/25'), findsOneWidget);
        expect(key(skip), findsNothing);
        await boardAction(tester, 'sample');
        expect(
          shown.sandbox.currentBoard.toJson(),
          SandboxBoard.sample(shown.sandbox.activePlanet).toJson(),
        );
        expect(key(skip), findsNothing);
      }
    });

    testWidgets('工事の途中で天体を替えると、演出を残さない', (tester) async {
      await show(tester, reduceMotion: false);
      await tapTile(tester, 18);
      await tap(tester, 'turn-sandbox-radial-build-earth_housing');
      expect(key(skip), findsOneWidget);
      await tap(tester, 'turn-sandbox-planet-moon');
      expect(key(skip), findsNothing);
    });
  });

  group('画面の大きさ', () {
    for (final (name, size, insets) in [
      (
        'Pixel 8a 横',
        const Size(915, 412),
        const EdgeInsets.fromLTRB(48, 0, 24, 24),
      ),
      ('iPhone SE 横', const Size(667, 375), EdgeInsets.zero),
      ('iPad', const Size(1280, 800), EdgeInsets.zero),
      ('縦', const Size(390, 844), const EdgeInsets.only(top: 47, bottom: 34)),
      ('小さい縦', const Size(320, 568), EdgeInsets.zero),
    ]) {
      for (final scale in [1.0, 1.3, 2.0]) {
        testWidgets('$name・文字$scale倍で、選択画面が収まる', (tester) async {
          await show(
            tester,
            size: size,
            insets: insets,
            scale: scale,
            open: null,
            state: TurnSandboxState.initial(
              lastScenario: TurnScenarioMode.threePlanetsSandbox,
            ),
          );
          expect(tester.takeException(), isNull);
          final rects = [for (final card in cards) tester.getRect(key(card))];
          expect(rects.first.overlaps(rects.last), isFalse);
          for (final card in cards) {
            await tester.ensureVisible(key(card));
            await tester.pump();
            expect(key(card).hitTestable(), findsOneWidget);
            final rect = tester.getRect(key(card));
            expect(rect.shortestSide, greaterThanOrEqualTo(44));
            expect(rect.left, greaterThanOrEqualTo(insets.left));
            expect(rect.right, lessThanOrEqualTo(size.width - insets.right));
          }
          await tap(tester, cards.last);
          expect(key('turn-sandbox-planet-switcher'), findsOneWidget);
        });

        testWidgets('$name・文字$scale倍で、HUDが重ならず安全領域に収まる', (tester) async {
          await show(tester, size: size, insets: insets, scale: scale);
          for (final planet in SandboxPlanet.values) {
            await tap(tester, 'turn-sandbox-planet-${planet.name}');
            expectUsable(tester, [...planets, ...actions, ...camera]);

            // Tiles at every edge, empty and built, move their menu inward.
            var opened = 0;
            for (final plot in [0, 4, 12, 20, 24]) {
              final target = key('plot-${planet.cityId}-$plot');
              if (target.hitTestable().evaluate().isEmpty) continue;
              await tapTile(tester, plot);
              if (key('turn-sandbox-radial-close').evaluate().isEmpty) {
                continue; // Another part of the HUD covers its center.
              }
              expectUsable(tester, [
                ...planets,
                ...actions,
                ...named(tester, 'turn-sandbox-radial-build-'),
                for (final node in ['close', 'upgrade', 'clear', 'more'])
                  if (key('turn-sandbox-radial-$node').evaluate().isNotEmpty)
                    'turn-sandbox-radial-$node',
              ]);
              opened++;
              await tap(tester, 'turn-sandbox-radial-close');
            }
            expect(opened, greaterThanOrEqualTo(3), reason: planet.name);

            await tap(tester, 'turn-sandbox-palette-toggle');
            await tester.pump(const Duration(milliseconds: 200));
            expectUsable(tester, [
              ...planets,
              ...actions,
              'turn-sandbox-palette',
              if (key(camera.first).evaluate().isNotEmpty) ...camera,
            ]);
            for (final kind in SandboxBuildKind.values) {
              await tap(tester, 'turn-sandbox-tab-${kind.name}');
              final builds = named(tester, 'turn-sandbox-build-');
              expect(
                builds,
                hasLength(SandboxCatalog.ofKind(planet, kind).length),
              );
              for (final build in builds) {
                await tester.ensureVisible(key(build));
                await tester.pump();
                expectUsable(tester, [build]);
                expect(
                  tester.getSize(key(build)).height,
                  greaterThanOrEqualTo(48),
                );
              }
            }
            await tap(tester, 'turn-sandbox-palette-toggle');
            expect(tester.takeException(), isNull);
          }
        });
      }
    }

    testWidgets('画面を回転しても、ラジアルは同じ区画に付いていく', (tester) async {
      await show(tester, size: const Size(915, 412));
      await tapTile(tester, 18);
      tester.view.physicalSize = const Size(412, 915);
      await tester.pump();
      await tester.pump();
      expectUsable(tester, [
        ...planets,
        ...actions,
        ...named(tester, 'turn-sandbox-radial-build-'),
        'turn-sandbox-radial-close',
      ]);
    });
  });

  test('起動口はフリー開発の失敗をシナリオの起動から切り離す', () {
    // The entrypoint starts the engine, so its wiring is read as source.
    final source = File('lib/main_turn.dart').readAsStringSync();
    final sandbox = source.substring(source.indexOf('_openSandbox() async {'));
    expect(sandbox, contains('try {'));
    expect(
      sandbox.indexOf('createTurnSandboxStorage()'),
      greaterThan(sandbox.indexOf('try {')),
    );
    expect(
      sandbox.indexOf('controller.initialize()'),
      lessThan(sandbox.indexOf('catch')),
    );
    expect(sandbox, contains('return TurnSandboxController.inMemory();'));
    expect(source, contains('showScenarioSelectorOnLaunch: true'));
  });
}
