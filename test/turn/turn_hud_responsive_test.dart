import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/application/turn/turn_game_controller.dart';
import 'package:mars_terraforming/application/turn/turn_hud_preferences_controller.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';
import 'package:mars_terraforming/presentation/turn/turn_app.dart';
import 'package:mars_terraforming/presentation/turn/turn_hud_theme.dart';
import 'package:mars_terraforming/rendering/city_scene.dart';

import 'turn_test_support.dart';

Finder key(String value) => find.byKey(Key(value));

const rail = [
  'turn-tab-plot',
  'turn-tab-doctrine',
  'turn-tab-balance',
  'turn-toggle-map',
  'turn-hud-settings-button',
];
const dock = ['turn-forecast', 'turn-confirm'];
const camera = [
  'turn-camera-zoom-in',
  'turn-camera-zoom-out',
  'turn-camera-menu',
];
const chips = [
  'turn',
  'goal',
  'residents',
  'idleResidents',
  'water',
  'food',
  'equipment',
  'power',
];
const radialNodes = [
  'turn-radial-close',
  'turn-radial-build-residence',
  'turn-radial-build-iceMine',
  'turn-radial-build-greenhouse',
  'turn-radial-build-workshop',
  'turn-radial-build-powerPlant',
  'turn-radial-detail',
];

/// The recorded route's third turn needs no doctrine and has no plan yet.
Future<TurnGameController> show(
  WidgetTester tester, {
  required Size size,
  TurnHudPreferences preferences = TurnHudPreferences.defaults,
  double scale = 1,
  TurnGameState? state,
}) async {
  tester.view
    ..devicePixelRatio = 1
    ..physicalSize = size;
  tester.platformDispatcher
    ..textScaleFactorTestValue = scale
    ..accessibilityFeaturesTestValue = const FakeAccessibilityFeatures(
      disableAnimations: true,
    );
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearAllTestValues);
  final controller = TurnGameController(
    MemoryRepository(
      (state ??
              playRoute(2)
                  .copyWith(openingSeen: true, reportAcknowledged: true))
          .toJson(),
    ),
  );
  final hud = TurnHudPreferencesController.inMemory(preferences);
  addTearDown(controller.dispose);
  addTearDown(hud.dispose);
  await controller.initialize();
  await tester.pumpWidget(
    TurnApp(controller: controller, hudPreferences: hud, renderScene: false),
  );
  await tester.pump();
  return controller;
}

/// At least 44 pixels each way, on the screen, reachable and never overlapping.
void expectUsable(WidgetTester tester, Iterable<String> names) {
  final screen =
      Offset.zero & tester.view.physicalSize / tester.view.devicePixelRatio;
  final rects = <String, Rect>{};
  for (final name in names) {
    expect(key(name).hitTestable(), findsOneWidget, reason: name);
    final rect = tester.getRect(key(name));
    expect(rect.width, greaterThanOrEqualTo(44), reason: name);
    expect(rect.height, greaterThanOrEqualTo(44), reason: name);
    expect(rect.intersect(screen), rect, reason: '$name $rect');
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

/// Chips may be scrolled out of view, but none is smaller than its target.
void expectChips(WidgetTester tester) {
  for (final chip in chips) {
    final size = tester.getSize(key('turn-chip-$chip'));
    expect(size.width, greaterThanOrEqualTo(44), reason: chip);
    expect(size.height, greaterThanOrEqualTo(44), reason: chip);
  }
}

void expectApart(WidgetTester tester, List<String> names) {
  for (final (index, name) in names.indexed) {
    for (final other in names.skip(index + 1)) {
      expect(
        tester
            .getRect(key(name))
            .deflate(.01)
            .overlaps(tester.getRect(key(other))),
        isFalse,
        reason: '$name / $other',
      );
    }
  }
}

/// Taps the center of the first tile that no HUD part covers.
Future<int> tapFreeTile(WidgetTester tester) async {
  for (var plot = 0; plot < 25; plot++) {
    final target = key('plot-mars_arcadia-$plot');
    if (target.hitTestable().evaluate().isEmpty) continue;
    await tester.tapAt(tester.getCenter(target));
    await tester.pump();
    return plot;
  }
  fail('no tile is reachable');
}

Future<void> tap(WidgetTester tester, String name) async {
  await tester.ensureVisible(key(name));
  await tester.pump();
  await tester.tap(key(name));
  await tester.pump();
  await tester.pump();
}

Future<void> checkEverything(
  WidgetTester tester,
  TurnGameController controller,
  Size size,
  TurnHudSide side,
) async {
  final resident = [...rail, ...dock, ...camera, 'turn-hud-luna-badge'];
  expect(tester.getRect(find.byType(CityScene)), Offset.zero & size);
  expect(key('turn-popout'), findsNothing);
  expectUsable(tester, resident);
  expectChips(tester);
  expectApart(tester, [
    'turn-edge-rail',
    'turn-status-scroll',
    'turn-hud-luna-badge',
    'turn-forecast',
    'turn-confirm',
  ]);
  final dial = tester.getCenter(key('turn-confirm'));
  final railCenter = tester.getCenter(key('turn-edge-rail'));
  expect(dial.dx > railCenter.dx, side == TurnHudSide.left);

  for (final name in [
    'turn-tab-plot',
    'turn-tab-doctrine',
    'turn-tab-balance',
    'turn-hud-settings-button',
  ]) {
    await tap(tester, name);
    expectUsable(tester, [
      ...rail,
      ...dock,
      'turn-hud-luna-badge',
      'turn-popout-close',
    ]);
    expectApart(tester, [
      'turn-popout',
      'turn-edge-rail',
      'turn-forecast',
      'turn-confirm',
    ]);
    await tap(tester, name);
    expect(key('turn-popout'), findsNothing);
  }

  // A tile's menu closes by tapping the background, by Escape and by moving
  // the city.
  Future<void> open() async {
    await tapFreeTile(tester);
    expectUsable(tester, radialNodes);
    expectUsable(tester, [...rail, ...dock, 'turn-hud-luna-badge']);
    expectApart(tester, [
      'turn-radial-detail',
      ...rail,
      ...dock,
      'turn-status-scroll',
    ]);
  }

  await open();
  await tester.sendKeyEvent(LogicalKeyboardKey.escape);
  await tester.pump();
  expect(key('turn-radial-close'), findsNothing);
  await open();
  tester.widget<CityScene>(find.byType(CityScene)).onBackgroundTap!();
  await tester.pump();
  expect(key('turn-radial-close'), findsNothing);

  var built = false;
  for (var plot = 0; plot < 25 && !built; plot++) {
    if (controller.state!.city.districts.containsKey(plot)) continue;
    final target = key('plot-mars_arcadia-$plot');
    if (target.hitTestable().evaluate().isEmpty) continue;
    await tester.tapAt(tester.getCenter(target));
    await tester.pump();
    await tester.tap(key('turn-radial-build-residence'));
    await tester.pump();
    await tester.pump();
    expect(controller.state!.plan, build(plot, residence));
    built = true;
  }
  expect(built, isTrue);
  expect(key('turn-radial-close'), findsNothing);
  expectUsable(tester, [...resident, 'turn-clear-plan']);
  await tap(tester, 'turn-tab-plot');
  expectUsable(tester, [...rail, ...dock, 'turn-clear-plan']);
  expect(tester.takeException(), isNull);
}

void main() {
  for (final size in const [Size(667, 375), Size(844, 390), Size(1280, 800)]) {
    for (final hudSize in TurnHudSize.values) {
      for (final side in TurnHudSide.values) {
        final name =
            '${size.width.toInt()}×${size.height.toInt()} '
            '${hudSize.name} ${side.name}';
        testWidgets(name, (tester) async {
          final controller = await show(
            tester,
            size: size,
            preferences: TurnHudPreferences(size: hudSize, side: side),
          );
          await checkEverything(tester, controller, size, side);
        });
      }
    }
  }

  for (final hudSize in TurnHudSize.values) {
    for (final side in TurnHudSide.values) {
      for (final scale in [1.3, 2.0]) {
        testWidgets('文字$scale倍 667×375 ${hudSize.name} ${side.name}', (
          tester,
        ) async {
          const size = Size(667, 375);
          final controller = await show(
            tester,
            size: size,
            scale: scale,
            preferences: TurnHudPreferences(size: hudSize, side: side),
          );
          await checkEverything(tester, controller, size, side);
        });
      }
      for (final scale in [1.0, 1.3, 2.0]) {
        testWidgets('縦向き 390×844 文字$scale倍 ${hudSize.name} ${side.name}', (
          tester,
        ) async {
          const size = Size(390, 844);
          final controller = await show(
            tester,
            size: size,
            scale: scale,
            preferences: TurnHudPreferences(size: hudSize, side: side),
          );
          await checkEverything(tester, controller, size, side);
        });
      }
    }
  }

  for (final size in const [
    Size(667, 375),
    Size(844, 390),
    Size(1280, 800),
    Size(390, 844),
  ]) {
    testWidgets('建築の演出のスキップは、$sizeのどの設定でもHUDに重ならない', (tester) async {
      for (final hudSize in TurnHudSize.values) {
        for (final side in TurnHudSide.values) {
          for (final scale in [1.0, 1.3, 2.0]) {
            final controller = await show(
              tester,
              size: size,
              scale: scale,
              preferences: TurnHudPreferences(size: hudSize, side: side),
            );
            tester.platformDispatcher.accessibilityFeaturesTestValue =
                const FakeAccessibilityFeatures();
            await tester.pump();
            final turn = controller.state!.turn;
            await controller.updatePlan(
              expectedTurn: turn,
              plan: recordedRoute[2],
            );
            await controller.confirmTurn(expectedTurn: turn);
            await tester.pump();
            await tap(tester, 'turn-report-acknowledge');
            // The next plan adds its own line above the button.
            await controller.updatePlan(
              expectedTurn: turn + 1,
              plan: recordedRoute[3],
            );
            await tester.pump();
            const skip = 'city-construction-skip';
            expectUsable(tester, [
              ...rail,
              ...dock,
              ...camera,
              'turn-hud-luna-badge',
              skip,
            ]);
            expectApart(tester, [
              skip,
              'turn-scene-plan',
              'turn-status-scroll',
              'turn-edge-rail',
            ]);
            await tap(tester, skip);
            expect(key(skip), findsNothing);
            expect(key('turn-radial-close'), findsNothing);
            await tester.pumpWidget(const SizedBox.shrink());
            expect(tester.takeException(), isNull);
          }
        }
      }
    });
  }

  group('建築の演出', () {
    const skip = 'city-construction-skip';

    // The animator limits one step to 0.1 seconds, so one long pump would
    // hide a sequence that runs unseen.
    Future<void> pass(WidgetTester tester, int seconds) async {
      for (var i = 0; i < seconds * 20; i++) {
        await tester.pump(const Duration(milliseconds: 50));
      }
    }

    Future<TurnGameController> showAnimated(WidgetTester tester) async {
      final controller = await show(tester, size: const Size(844, 390));
      tester.platformDispatcher.accessibilityFeaturesTestValue =
          const FakeAccessibilityFeatures();
      await tester.pump();
      return controller;
    }

    Future<void> confirm(
      WidgetTester tester,
      TurnGameController controller,
      TurnPlan plan,
    ) async {
      await controller.updatePlan(
        expectedTurn: controller.state!.turn,
        plan: plan,
      );
      await tester.pump();
      await tap(tester, 'turn-confirm');
      expect(key('turn-report-acknowledge'), findsOneWidget);
    }

    testWidgets('報告を読む間は待ち、閉じてから再生して止まる', (tester) async {
      final controller = await showAnimated(tester);
      await confirm(tester, controller, recordedRoute[2]);
      await pass(tester, 5);
      expect(key(skip), findsNothing);
      await tap(tester, 'turn-report-acknowledge');
      expect(key(skip).hitTestable(), findsOneWidget);
      await pass(tester, 1);
      expect(key(skip), findsOneWidget);
      // Another notice over the city holds the sequence as well.
      await tap(tester, 'turn-hud-luna-badge');
      await pass(tester, 5);
      expect(key(skip), findsNothing);
      await tap(tester, 'turn-luna-advisor-close');
      expect(key(skip), findsOneWidget);
      await pass(tester, 2);
      expect(key(skip), findsNothing);
      expect(tester.hasRunningAnimations, isFalse);

      await confirm(tester, controller, recordedRoute[3]);
      await pass(tester, 5);
      await tap(tester, 'turn-report-acknowledge');
      await tap(tester, skip);
      expect(key(skip), findsNothing);
      await tester.pumpAndSettle();
      expect(tester.hasRunningAnimations, isFalse);
      expect(tester.takeException(), isNull);
    });

    testWidgets('はじめからやり直しても、初期地区への建て替えとして再生しない', (tester) async {
      final controller = await showAnimated(tester);
      final initial = newWorld().city.districts;
      const plot = 7;
      expect(initial[plot], residence);
      await confirm(tester, controller, build(plot, powerPlant));
      await tap(tester, 'turn-report-acknowledge');
      await tap(tester, skip);
      expect(controller.state!.city.districts[plot], powerPlant);

      await tap(tester, 'turn-hud-settings-button');
      await tap(tester, 'turn-restart');
      await tap(tester, 'turn-restart-confirm');
      expect(controller.state!.city.districts, initial);
      // Nothing covers the city any more, so nothing holds a sequence either.
      expect(find.byType(ModalBarrier).hitTestable(), findsNothing);
      expect(key(skip), findsNothing);
      await tester.pumpAndSettle();
      expect(tester.hasRunningAnimations, isFalse);

      // The new world still shows its own construction.
      // Its seed is new, so the doctrine comes from the actual offer.
      await confirm(
        tester,
        controller,
        build(
          10,
          residence,
          doctrine: TurnResolver.doctrineCandidates(controller.state!)
              .firstWhere((id) => id != DoctrineId.compactCore),
        ),
      );
      await tap(tester, 'turn-report-acknowledge');
      expect(key(skip), findsOneWidget);
      await tester.pumpAndSettle();
      expect(key(skip), findsNothing);
      expect(tester.takeException(), isNull);
    });
  });

  test('ポップアウトは、どの幅でも確定ドックに重ならない', () {
    for (final size in TurnHudSize.values) {
      final metrics = TurnHudMetrics.of(size);
      for (final side in TurnHudSide.values) {
        for (final padding in const [
          EdgeInsets.zero,
          EdgeInsets.fromLTRB(47, 0, 47, 21),
        ]) {
          for (var width = 320.0; width <= 1400; width++) {
            final layout = TurnHudLayout(
              viewport: Size(width, 390),
              padding: padding,
              textScaler: TextScaler.noScaling,
              size: size,
              side: side,
              popoutOpen: true,
            );
            final reason = '${size.name} ${side.name} $width $padding';
            expect(
              layout.popout.overlaps(layout.dock),
              isFalse,
              reason: reason,
            );
            expect(
              layout.popout.overlaps(layout.rail),
              isFalse,
              reason: reason,
            );
            if (!layout.isSheet) {
              expect(
                layout.popout.width,
                greaterThanOrEqualTo(metrics.popoutMinWidth),
                reason: reason,
              );
            }
          }
        }
      }
    }
  });

  for (final side in TurnHudSide.values) {
    testWidgets('530×390の「大」${side.name}では、パネルを下に開いて確定ドックを空ける', (tester) async {
      await show(
        tester,
        size: const Size(530, 390),
        preferences: TurnHudPreferences(size: TurnHudSize.large, side: side),
      );
      for (final name in ['plot', 'doctrine', 'balance']) {
        await tap(tester, 'turn-tab-$name');
        final panel = tester.getRect(key('turn-popout'));
        expect(panel.width, 530 - 16, reason: 'シートは画面の幅を使う');
        expectApart(tester, [
          'turn-popout',
          'turn-edge-rail',
          'turn-forecast',
          'turn-confirm',
        ]);
        expectUsable(tester, [...dock, 'turn-popout-close']);
        await tap(tester, 'turn-popout-close');
      }
    });

    testWidgets('667×375の「大」${side.name}に拡張枠を足しても重ならない', (tester) async {
      await show(
        tester,
        size: const Size(667, 375),
        preferences: TurnHudPreferences(
          size: TurnHudSize.large,
          side: side,
          showFutureSlots: true,
        ),
      );
      const parts = [
        'turn-edge-rail',
        'turn-status-scroll',
        'turn-hud-luna-badge',
        'turn-forecast',
        'turn-confirm',
      ];
      expectApart(tester, [...parts, ...camera]);
      expectUsable(tester, [...dock, ...camera, 'turn-hud-luna-badge']);
      for (final name in [
        ...rail,
        'turn-future-research',
        'turn-future-diplomacy',
        'turn-future-transport',
        'turn-future-planets',
      ]) {
        await tester.ensureVisible(key(name));
        await tester.pump();
        expectUsable(tester, [name, ...dock]);
      }
      await tap(tester, 'turn-tab-plot');
      expectApart(tester, [...parts, 'turn-popout']);
      await tap(tester, 'turn-popout-close');
      await tapFreeTile(tester);
      expectUsable(tester, [...radialNodes, ...dock]);
      expectApart(tester, ['turn-radial-close', ...parts]);
    });
  }

  testWidgets('端のタイルのメニューも画面内に収まり、線でタイルを示す', (tester) async {
    await show(tester, size: const Size(667, 375));
    // Zooming in moves border tiles close to the HUD.
    await tap(tester, 'turn-camera-zoom-in');
    await tap(tester, 'turn-camera-zoom-in');
    var leaders = 0;
    for (var plot = 0; plot < 25; plot++) {
      final target = key('plot-mars_arcadia-$plot');
      if (target.hitTestable().evaluate().isEmpty) continue;
      await tester.tapAt(tester.getCenter(target));
      await tester.pump();
      expectUsable(tester, radialNodes);
      leaders += key('turn-radial-leader').evaluate().length;
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
    }
    expect(leaders, greaterThan(0));
  });

  testWidgets('メニューを開いたまま画面の大きさが変わっても、タイルに付いて収まる', (tester) async {
    await show(tester, size: const Size(1280, 800));
    await tester.tapAt(tester.getCenter(key('plot-mars_arcadia-14')));
    await tester.pump();
    final opened = tester.getCenter(key('turn-radial-close'));
    for (final size in const [
      Size(667, 375),
      Size(390, 844),
      Size(844, 390),
      Size(1280, 800),
    ]) {
      tester.view.physicalSize = size;
      await tester.pump();
      expectUsable(tester, radialNodes);
      await tester.pump();
      expectUsable(tester, radialNodes);
    }
    // Back at the first size, the menu is over its own tile again.
    expect(
      (tester.getCenter(key('turn-radial-close')) - opened).distance,
      lessThan(.001),
    );
  });

  testWidgets('地図を動かすとメニューが閉じ、Escはポップアウトも閉じる', (tester) async {
    await show(tester, size: const Size(844, 390));
    await tapFreeTile(tester);
    expect(key('turn-radial-close'), findsOneWidget);
    await tester.dragFrom(const Offset(420, 330), const Offset(40, -30));
    await tester.pump();
    expect(key('turn-radial-close'), findsNothing);
    await tap(tester, 'turn-tab-balance');
    await tester.sendKeyEvent(LogicalKeyboardKey.escape);
    await tester.pump();
    expect(key('turn-popout'), findsNothing);
    await tap(tester, 'turn-forecast');
    expect(key('turn-forecast-close'), findsOneWidget);
    await tester.sendKeyEvent(LogicalKeyboardKey.escape);
    await tester.pump();
    expect(key('turn-forecast-close'), findsNothing);
  });

  testWidgets('小さいメニューでも、パネル内の選択肢とダイアログのボタンは44以上', (tester) async {
    await show(
      tester,
      size: const Size(667, 375),
      preferences: const TurnHudPreferences(size: TurnHudSize.compact),
      state: playRoute(4).copyWith(
        openingSeen: true,
        reportAcknowledged: true,
        plan: const TurnPlan(
          doctrineId: DoctrineId.compactCore,
          construction: TurnConstruction(plotIndex: 7, type: workshop),
        ),
      ),
    );
    void large(List<String> names) {
      for (final name in names) {
        final size = tester.getSize(key(name));
        expect(size.width, greaterThanOrEqualTo(44), reason: name);
        expect(size.height, greaterThanOrEqualTo(44), reason: name);
      }
    }

    large(['turn-plan-issue', 'turn-clear-plan']);
    await tap(tester, 'turn-tab-plot');
    large([
      for (final type in TurnDistrictType.values) 'turn-build-${type.name}',
      'turn-remove-construction',
    ]);
    await tap(tester, 'turn-tab-doctrine');
    large(['turn-doctrine-compactCore', 'turn-set-center']);
    await tap(tester, 'turn-hud-settings-button');
    large([
      for (final size in TurnHudSize.values) 'turn-hud-size-${size.name}',
      for (final side in TurnHudSide.values) 'turn-hud-side-${side.name}',
      'turn-hud-radial-toggle',
      'turn-hud-future-toggle',
      'turn-restart',
    ]);
    await tap(tester, 'turn-restart');
    expectUsable(tester, ['turn-restart-cancel', 'turn-restart-confirm']);
    await tap(tester, 'turn-restart-cancel');
    await tap(tester, 'turn-hud-luna-badge');
    expectUsable(tester, ['turn-luna-advisor-close']);
  });

  testWidgets('ドクトリンを選ぶターンは、中心の指定を含む7項目でも重ならない', (tester) async {
    for (final hudSize in TurnHudSize.values) {
      await show(
        tester,
        size: const Size(667, 375),
        preferences: TurnHudPreferences(size: hudSize),
        state: playRoute(4).copyWith(
          openingSeen: true,
          reportAcknowledged: true,
          plan: const TurnPlan(doctrineId: DoctrineId.compactCore),
        ),
      );
      await tapFreeTile(tester);
      expectUsable(tester, [...radialNodes, 'turn-radial-set-center']);
      await tester.pumpWidget(const SizedBox.shrink());
    }
  });

  testWidgets('読み上げからもメニューを操作でき、状態が伝わる', (tester) async {
    final semantics = tester.ensureSemantics();
    final controller = await show(tester, size: const Size(844, 390));
    final plotTab = tester.getSemantics(key('turn-tab-plot'));
    expect(
      plotTab,
      isSemantics(isButton: true, hasTapAction: true, isSelected: false),
    );
    tester.semantics.tap(find.semantics.byLabel('区画と建設'));
    await tester.pump();
    expect(key('turn-panel-plot'), findsOneWidget);
    expect(
      tester.getSemantics(key('turn-tab-plot')),
      isSemantics(isButton: true, isSelected: true),
    );
    expect(
      tester.getSemantics(key('turn-chip-water')).label,
      allOf(contains('水'), contains('収支'), contains('詳細を開く')),
    );
    expect(controller.state!.plan, TurnPlan.empty);
    semantics.dispose();
  });
}
