import 'dart:ui' show SemanticsHitTestBehavior;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/application/turn/turn_game_controller.dart';
import 'package:mars_terraforming/application/turn/turn_hud_preferences_controller.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';
import 'package:mars_terraforming/presentation/mission_adviser.dart';
import 'package:mars_terraforming/presentation/turn/turn_app.dart';
import 'package:mars_terraforming/presentation/turn/turn_coach_tutorial.dart';
import 'package:mars_terraforming/presentation/turn/turn_confirm_dial.dart';
import 'package:mars_terraforming/presentation/turn/turn_format.dart';
import 'package:mars_terraforming/presentation/turn/turn_hud_slots.dart';
import 'package:mars_terraforming/presentation/turn/turn_hud_theme.dart';
import 'package:mars_terraforming/presentation/turn/turn_iconic_widgets.dart';
import 'package:mars_terraforming/presentation/turn/turn_panels.dart';
import 'package:mars_terraforming/presentation/turn/turn_top_status_strip.dart';
import 'package:mars_terraforming/rendering/city_scene.dart';

import 'turn_test_support.dart';

Finder key(String value) => find.byKey(Key(value));

const rail = ['turn-tab-plot', 'turn-tab-doctrine', 'turn-tab-balance'];
const controls = ['turn-toggle-map', 'turn-hud-settings-button'];
const luna = 'turn-hud-luna-badge';

/// Every resident part, as a whole.
const parts = [
  'turn-edge-rail',
  'turn-status-scroll',
  'turn-status-expand-toggle',
  'turn-top-right-controls',
  luna,
  'turn-forecast',
  'turn-confirm',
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

/// What a device reports about its edges.
class Insets {
  const Insets({
    this.padding = EdgeInsets.zero,
    this.viewPadding = EdgeInsets.zero,
    this.gestures = EdgeInsets.zero,
  });
  final EdgeInsets padding, viewPadding, gestures;
}

FakeViewPadding fake(EdgeInsets insets) => FakeViewPadding(
  left: insets.left,
  top: insets.top,
  right: insets.right,
  bottom: insets.bottom,
);

/// Where controls may be on the current screen.
Rect safeRect(WidgetTester tester) =>
    TurnHudLayout.resolveSafePadding(MediaQueryData.fromView(tester.view))
        .deflateRect(Offset.zero & tester.view.physicalSize);

void expectSafe(WidgetTester tester, Finder finder) {
  final safe = safeRect(tester), rect = tester.getRect(finder);
  expect(rect.intersect(safe), rect, reason: '$finder $rect / $safe');
}

/// The recorded route's third turn needs no doctrine and has no plan yet.
Future<TurnGameController> show(
  WidgetTester tester, {
  required Size size,
  TurnHudPreferences preferences = TurnHudPreferences.defaults,
  double scale = 1,
  TurnGameState? state,
  Insets insets = const Insets(),
}) async {
  tester.view
    ..devicePixelRatio = 1
    ..physicalSize = size
    ..padding = fake(insets.padding)
    ..viewPadding = fake(insets.viewPadding)
    ..systemGestureInsets = fake(insets.gestures);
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
  final screen = safeRect(tester);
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
  final resident = [...rail, ...controls, ...dock, ...camera, luna];
  expect(tester.getRect(find.byType(CityScene)), Offset.zero & size);
  expect(key('turn-popout'), findsNothing);
  expectUsable(tester, resident);
  expectChips(tester);
  expectApart(tester, parts);
  for (final part in parts) {
    expectSafe(tester, key(part));
  }
  expectSafe(tester, find.byType(TurnPlanSummary));
  final dial = tester.getCenter(key('turn-confirm'));
  final railCenter = tester.getCenter(key('turn-edge-rail'));
  expect(dial.dx > railCenter.dx, side == TurnHudSide.left);

  for (final name in rail) {
    await tap(tester, name);
    expectUsable(tester, [
      ...rail,
      ...controls,
      ...dock,
      luna,
      'turn-popout-close',
    ]);
    expectApart(tester, ['turn-popout', ...parts]);
    expectSafe(tester, key('turn-popout'));
    await tap(tester, name);
    expect(key('turn-popout'), findsNothing);
  }

  // Both panels at the top leave the button that opened them in reach.
  for (final (button, panel, close) in [
    (
      'turn-status-expand-toggle',
      'turn-status-detail',
      'turn-status-detail-close',
    ),
    ('turn-hud-settings-button', 'turn-settings-popover', 'turn-popout-close'),
  ]) {
    await tap(tester, button);
    expectSafe(tester, key(panel));
    expectUsable(tester, {button, ...controls, close});
    expectApart(tester, [
      panel,
      'turn-top-right-controls',
      'turn-status-scroll',
    ]);
    await tap(tester, button);
    expect(key(panel), findsNothing);
  }
  await tap(tester, 'turn-forecast');
  expectUsable(tester, ['turn-forecast-close', 'turn-forecast-confirm']);
  expectSafe(tester, key('turn-dialog-scroll'));
  await tap(tester, 'turn-forecast-close');

  // A tile's menu closes by tapping the background, by Escape and by moving
  // the city.
  Future<void> open() async {
    await tapFreeTile(tester);
    expectUsable(tester, radialNodes);
    expectUsable(tester, [...rail, ...controls, ...dock, luna]);
    for (final node in radialNodes) {
      expectApart(tester, [node, ...parts]);
    }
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
              ...controls,
              ...dock,
              ...camera,
              luna,
              skip,
            ]);
            expectApart(tester, [skip, 'turn-scene-plan', ...parts]);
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

  test('どの幅でも、HUDの各部は重ならず安全領域に収まる', () {
    for (final size in TurnHudSize.values) {
      final metrics = TurnHudMetrics.of(size);
      for (final side in TurnHudSide.values) {
        for (final padding in const [
          EdgeInsets.zero,
          EdgeInsets.fromLTRB(47, 0, 47, 21),
        ]) {
          for (final scaler in const [
            TextScaler.noScaling,
            TextScaler.linear(2),
          ]) {
            for (var width = 320.0; width <= 1400; width++) {
              final layout = TurnHudLayout(
                viewport: Size(width, 390),
                padding: padding,
                textScaler: scaler,
                size: size,
                side: side,
                popoutOpen: true,
                futureSlots: width.toInt().isEven,
              );
              final reason =
                  '${size.name} ${side.name} $width $padding $scaler';
              final areas = {
                'topBar': layout.topBar,
                'topRight': layout.topRightControls,
                'rail': layout.rail,
                'luna': layout.lunaSlot,
                'dock': layout.dock,
                'forecast': layout.forecast,
                'popout': layout.popout,
                if (!layout.planInPopout) 'pill': layout.pill,
                if (layout.showsCamera) 'camera': layout.camera,
                if (layout.free.width > 0) 'free': layout.free,
              }.entries.toList();
              for (final (index, area) in areas.indexed) {
                expect(
                  area.value.expandToInclude(layout.safeRect),
                  layout.safeRect,
                  reason: '${area.key} $reason',
                );
                for (final other in areas.skip(index + 1)) {
                  expect(
                    area.value.deflate(.01).overlaps(other.value),
                    isFalse,
                    reason: '${area.key} / ${other.key} $reason',
                  );
                }
              }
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
    }
  });

  for (final side in TurnHudSide.values) {
    testWidgets('460×390の「大」${side.name}では、パネルを下に開いて確定ドックを空ける', (tester) async {
      await show(
        tester,
        size: const Size(460, 390),
        preferences: TurnHudPreferences(size: TurnHudSize.large, side: side),
      );
      for (final name in ['plot', 'doctrine', 'balance']) {
        await tap(tester, 'turn-tab-$name');
        final panel = tester.getRect(key('turn-popout'));
        expect(panel.width, 460 - 16, reason: 'シートは画面の幅を使う');
        expectApart(tester, ['turn-popout', ...parts]);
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
      'turn-hud-coach-toggle',
      'turn-hud-future-toggle',
      'turn-restart',
    ]);
    await tap(tester, 'turn-restart');
    expectUsable(tester, ['turn-restart-cancel', 'turn-restart-confirm']);
    await tap(tester, 'turn-restart-cancel');
    // The center is still missing, so Luna guides first and advises on request.
    await tap(tester, luna);
    expect(key('turn-luna-coach-bubble'), findsOneWidget);
    await tap(tester, 'turn-luna-coach-toggle-tips');
    large(['turn-luna-coach-open-advisor']);
    await tap(tester, 'turn-luna-coach-open-advisor');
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

  // Flutter Web lays out the label of a button without child nodes as text,
  // which runs out below a small button and takes the clicks there.
  testWidgets('Webではボタンに無言の子ノードを足し、名前と操作はボタンに残す', (tester) async {
    final semantics = tester.ensureSemantics();
    for (final childNode in [true, false]) {
      var taps = 0;
      await tester.pumpWidget(
        MaterialApp(
          home: Center(
            child: OutlinedButton(
              onPressed: () => taps++,
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  HudSilentSemantics(
                    childNode: childNode,
                    child: const Icon(Icons.add, semanticLabel: '読まない'),
                  ),
                  const Text('予測'),
                ],
              ),
            ),
          ),
        ),
      );
      final button = tester.getSemantics(find.byType(OutlinedButton));
      expect(button, isSemantics(isButton: true, hasTapAction: true));
      expect(button.label, '予測');
      final children = <SemanticsNode>[];
      button.visitChildren((node) {
        children.add(node);
        return true;
      });
      expect(children, hasLength(childNode ? 1 : 0));
      for (final child in children) {
        final data = child.getSemanticsData();
        expect(data.label, isEmpty);
        expect(data.actions, 0);
        expect(data.hitTestBehavior, SemanticsHitTestBehavior.transparent);
      }
      await tester.tap(find.byIcon(Icons.add));
      expect(taps, 1);
    }
    semantics.dispose();
  });

  // Android reports a cutout in both `padding` and `viewPadding`, also in
  // immersive mode. They differ only while something covers the edge.
  const pixel = Size(915, 412), iphone = Size(844, 390);
  const leftHole = EdgeInsets.only(left: 48);
  const rightHole = EdgeInsets.only(right: 48);
  const uneven = EdgeInsets.only(left: 48, right: 24);
  const bars = EdgeInsets.fromLTRB(48, 24, 24, 24);
  const notch = EdgeInsets.fromLTRB(47, 0, 47, 21);
  const devices = <String, (Size, Insets, EdgeInsets)>{
    'Pixel 8a 左カットアウト': (
      pixel,
      Insets(
        padding: leftHole,
        viewPadding: leftHole,
        gestures: EdgeInsets.fromLTRB(48, 0, 24, 24),
      ),
      EdgeInsets.fromLTRB(48, 0, 12, 12),
    ),
    'Pixel 8a 右カットアウト': (
      pixel,
      Insets(
        padding: rightHole,
        viewPadding: rightHole,
        gestures: EdgeInsets.fromLTRB(24, 0, 48, 24),
      ),
      EdgeInsets.fromLTRB(12, 0, 48, 12),
    ),
    'Pixel 8a 非対称 左48右24': (
      pixel,
      Insets(padding: uneven, viewPadding: uneven),
      uneven,
    ),
    'Pixel 8a paddingだけ0（防御）': (pixel, Insets(viewPadding: leftHole), leftHole),
    'Pixel 8a システムバー表示': (
      pixel,
      Insets(padding: bars, viewPadding: bars),
      bars,
    ),
    'iPhone 横画面ノッチ': (
      iphone,
      Insets(padding: notch, viewPadding: notch),
      notch,
    ),
  };
  group('端末の安全領域', () {
    for (final MapEntry(key: device, value: (size, insets, expected))
        in devices.entries) {
      for (final hudSize in TurnHudSize.values) {
        for (final side in TurnHudSide.values) {
          for (final scale in [1.0, 1.3, 2.0]) {
            testWidgets('$device ${hudSize.name} ${side.name} 文字$scale倍', (
              tester,
            ) async {
              final controller = await show(
                tester,
                size: size,
                scale: scale,
                insets: insets,
                preferences: TurnHudPreferences(size: hudSize, side: side),
              );
              expect(
                safeRect(tester),
                expected.deflateRect(Offset.zero & size),
              );
              await checkEverything(tester, controller, size, side);
              await tap(tester, 'turn-hud-luna-badge');
              expectUsable(tester, ['turn-luna-advisor-close']);
            });
          }
        }
      }
    }
  });

  group('アイコン中心の画面と「?」', () {
    const speech = 'mission-dialogue-scroll', toggle = 'turn-info-toggle-';
    const sizes = <(Size, Insets)>[
      (
        pixel,
        Insets(
          padding: leftHole,
          viewPadding: leftHole,
          gestures: EdgeInsets.fromLTRB(48, 0, 24, 24),
        ),
      ),
      (Size(667, 375), Insets()),
      (Size(844, 390), Insets()),
      (Size(1280, 800), Insets()),
    ];

    /// No chip or diagram sticks out of the panel beside its scroll direction.
    void expectInside(WidgetTester tester, String reason) {
      expect(tester.takeException(), isNull, reason: reason);
      expectSafe(tester, key('turn-popout'));
      final panel = tester.getRect(key('turn-popout'));
      for (final type in [
        DoctrineHexDiagram,
        TurnResourceDeltaChip,
        TurnResourceChip,
        TurnTagChip,
        TurnInfoToggleButton,
        TurnExpandableDetail,
      ]) {
        final parts = find.descendant(
          of: key('turn-popout'),
          matching: find.byType(type),
        );
        for (final element in parts.evaluate()) {
          final box = element.renderObject! as RenderBox;
          final rect = box.localToGlobal(Offset.zero) & box.size;
          expect(
            rect.left >= panel.left && rect.right <= panel.right,
            isTrue,
            reason: '$reason $type $rect / $panel',
          );
        }
      }
    }

    /// Opens and closes every `?`, which stays a full target.
    Future<void> expectToggles(
      WidgetTester tester,
      Iterable<String> ids,
      String reason,
    ) async {
      for (final expanded in [true, false]) {
        for (final id in ids) {
          await tester.ensureVisible(key('$toggle$id'));
          await tester.pump();
          expectUsable(tester, ['$toggle$id']);
          await tap(tester, '$toggle$id');
          expect(
            key('turn-info-detail-$id'),
            expanded ? findsOneWidget : findsNothing,
            reason: '$reason $id',
          );
        }
        expectInside(tester, '$reason 展開:$expanded');
      }
    }

    testWidgets('667×375の文字2倍でも、「?」を開けば詳細の1行目がすぐ見える', (tester) async {
      for (final (state, button) in [
        (newWorld(), null),
        (playRoute(1).copyWith(openingSeen: true), null),
        (
          playRoute(16).copyWith(openingSeen: true, reportAcknowledged: true),
          null,
        ),
        (
          playRoute(1).copyWith(openingSeen: true, reportAcknowledged: true),
          luna,
        ),
      ]) {
        await tester.pumpWidget(const SizedBox.shrink());
        await show(tester, size: const Size(667, 375), scale: 2, state: state);
        if (button != null) await tap(tester, button);
        final overlay = tester.widget<TurnLunaOverlay>(
          find.byType(TurnLunaOverlay),
        );
        await tap(tester, '${toggle}overlay');
        final text = find.byKey(const Key('mission-dialogue-text'));
        final paragraph = tester.renderObject<RenderParagraph>(
          find.descendant(of: text, matching: find.byType(RichText)),
        );
        final shown = paragraph.text.toPlainText();
        expect(shown, overlay.detailText, reason: '掛け声は繰り返さない');
        final line = paragraph
            .getBoxesForSelection(
              const TextSelection(baseOffset: 0, extentOffset: 1),
            )
            .first
            .toRect()
            .shift(paragraph.localToGlobal(Offset.zero));
        final view = tester.getRect(key(speech));
        expect(
          line.top >= view.top && line.bottom <= view.bottom,
          isTrue,
          reason: '${overlay.title} $line / $view',
        );
        expect(tester.takeException(), isNull);
      }
    });

    for (final (size, insets) in sizes) {
      for (final hudSize in TurnHudSize.values) {
        for (final scale in [1.0, 1.3, 2.0]) {
          final name =
              '${size.width.toInt()}×${size.height.toInt()} '
              '${hudSize.name} 文字$scale倍';
          Future<TurnGameController> open(
            WidgetTester tester,
            TurnGameState state,
          ) async {
            await tester.pumpWidget(const SizedBox.shrink());
            return show(
              tester,
              size: size,
              insets: insets,
              scale: scale,
              preferences: TurnHudPreferences(size: hudSize),
              state: state,
            );
          }

          testWidgets('$name: パネルは「?」の開閉でもあふれず、選択も変えない', (tester) async {
            // Three candidates with the compact core, and an owned doctrine.
            final choosing = playRoute(4)
                .copyWith(openingSeen: true, reportAcknowledged: true);
            var controller = await open(tester, choosing);
            await tap(tester, 'turn-tab-doctrine');
            final candidates = TurnResolver.doctrineCandidates(choosing);
            expect(
              find.byType(DoctrineHexDiagram),
              findsNWidgets(candidates.length + 1),
            );
            expectInside(tester, name);
            await expectToggles(tester, [
              'doctrine-rule',
              for (final id in candidates) 'doctrine-${id.name}',
              for (final owned in choosing.city.doctrines)
                'owned-${owned.id.name}',
            ], name);
            expect(controller.state!.plan, TurnPlan.empty);

            // A planned building, five candidates and shortages.
            final plan = build(10, residence, doctrine: DoctrineId.greenBelt);
            controller = await open(
              tester,
              newWorld().copyWith(openingSeen: true, plan: plan),
            );
            await tap(tester, 'turn-tab-plot');
            expect(
              find.byType(TurnResourceDeltaChip),
              findsAtLeast(TurnDistrictType.values.length),
            );
            expectInside(tester, name);
            await expectToggles(tester, [
              'plot-detail',
              'plan',
              'build-legend',
              for (final type in TurnDistrictType.values) 'build-${type.name}',
            ], name);
            expect(controller.state!.plan, plan);
          });

          testWidgets('$name: 導入と報告は、「?」を開いても本文の場所を残す', (tester) async {
            for (final (state, button) in [
              (newWorld(), 'turn-opening-finish'),
              (
                playRoute(1).copyWith(openingSeen: true),
                'turn-report-acknowledge',
              ),
            ]) {
              await open(tester, state);
              for (final expanded in [false, true, false]) {
                final reason = '$name $button 展開:$expanded';
                expect(
                  tester.widget(find.byType(TurnInfoToggleButton)),
                  isA<TurnInfoToggleButton>().having(
                    (toggle) => toggle.expanded,
                    'expanded',
                    expanded,
                  ),
                  reason: reason,
                );
                expect(
                  tester.getSize(key(speech)).height,
                  greaterThanOrEqualTo(40),
                  reason: reason,
                );
                expectUsable(tester, ['${toggle}overlay', button]);
                expectSafe(tester, key('turn-overlay-summary'));
                expect(
                  tester.getSize(key('turn-overlay-summary')).height,
                  greaterThan(20),
                  reason: reason,
                );
                expect(tester.takeException(), isNull, reason: reason);
                await tap(tester, '${toggle}overlay');
              }
            }
          });
        }
      }
    }
  });

  group('数値バー', () {
    const detail = 'turn-status-detail';
    const size = Size(915, 412);

    Iterable<String> visibleTexts(WidgetTester tester) => tester
        .widgetList<RichText>(
          find.descendant(
            of: find.byType(TurnTopStatusStrip),
            matching: find.byType(RichText),
          ),
        )
        .map((text) => text.text.toPlainText());

    // Short of power, with shrinking stocks, supplied, and ended.
    final states = {
      '計画中': playRoute(2),
      '不足': withCity(newWorld(), districts: {7: residence, 11: workshop}),
      '目標達成': playRoute(9),
      '終了': playRoute(16),
    };
    for (final MapEntry(key: name, value: state) in states.entries) {
      testWidgets('折りたたみはアイコンと現在値だけを見せ、読み上げは詳しいまま（$name）', (tester) async {
        final semantics = tester.ensureSemantics();
        final current = state.copyWith(
          openingSeen: true,
          reportAcknowledged: true,
        );
        await show(tester, size: size, state: current);
        if (current.isEnded) await tap(tester, 'turn-result-city');
        final ledger =
            TurnResolver.forecast(current, current.plan).report?.ledger ??
            TurnResolver.outlook(current.city);
        final texts = visibleTexts(tester);
        expect(texts, isNotEmpty);
        for (final text in texts) {
          expect(
            text,
            isNot(matches(RegExp('住民|水|食料|機材|電力|目標|残|定員|不足|[＋−±]'))),
          );
        }
        final stocks = current.city.stocks;
        expect(
          texts,
          containsAll([
            formatTenths(stocks.water),
            formatTenths(stocks.food),
            formatTenths(stocks.equipment),
            formatTenths(ledger.powerGenerated),
          ]),
        );
        String label(String chip) =>
            tester.getSemantics(key('turn-chip-$chip')).label;
        for (final (chip, name, amount, balance) in [
          ('water', '水', stocks.water, ledger.waterBalance),
          ('food', '食料', stocks.food, ledger.foodBalance),
          ('equipment', '機材', stocks.equipment, ledger.equipmentBalance),
          ('power', '電力', ledger.powerGenerated, ledger.powerBalance),
        ]) {
          expect(
            label(chip),
            allOf(
              startsWith(name),
              contains(formatTenths(amount)),
              contains('収支${formatBalance(balance)}'),
              contains('ステータス詳細を開く'),
            ),
          );
        }
        expect(
          label('power'),
          contains('必要${formatTenths(ledger.powerDemand)}'),
        );
        expect(
          label('residents'),
          allOf(
            contains('住民'),
            contains(formatPeople(current.city.residents)),
            contains('定員'),
          ),
        );
        expect(label('idleResidents'), contains('手の空いた住民'));
        expect(
          label('goal'),
          allOf(
            contains(goalText),
            contains(current.goalFirstMetTurn == null ? '未達' : 'に達成'),
          ),
        );
        expect(label('turn'), contains(current.isEnded ? '終了' : '残り'));
        final attention =
            ledger.shortages.isNotEmpty || !ledger.isSelfSufficient;
        if (name == '不足') expect(ledger.shortages, isNotEmpty);
        expect(
          tester.getSemantics(key('turn-status-expand-toggle')).label,
          attention ? contains('不足か赤字') : isNot(contains('不足')),
        );
        expect(
          find.descendant(
            of: key('turn-status-expand-toggle'),
            matching: find.byType(HudBadge),
          ),
          attention ? findsOneWidget : findsNothing,
        );
        // The dot, not only the color, tells which figure is in trouble.
        for (final slot in turnStatusBadges(current, ledger)) {
          final chip = key('turn-chip-${slot.id.name}');
          Finder inChip(Finder matching) =>
              find.descendant(of: chip, matching: matching);
          final warning = slot.tone == HudMetricTone.warning;
          expect(inChip(find.byIcon(slot.icon)), findsOneWidget);
          expect(
            inChip(find.byType(HudBadge)),
            warning ? findsOneWidget : findsNothing,
            reason: slot.id.name,
          );
          if (warning) {
            final mark = tester.getRect(inChip(find.byType(HudBadge)));
            expect(tester.getRect(chip).intersect(mark), mark);
            expect(
              mark.overlaps(tester.getRect(inChip(find.byType(Text)))),
              isFalse,
            );
          }
        }
        if (name == '不足') {
          expect(
            find.descendant(
              of: key('turn-status-scroll'),
              matching: find.byType(HudBadge),
            ),
            findsWidgets,
          );
        }
        semantics.dispose();
      });
    }

    testWidgets('どの数値からも開き、再タップ・背景・閉じる・Escで閉じる', (tester) async {
      final semantics = tester.ensureSemantics();
      final controller = await show(tester, size: size);
      final before = controller.state!.toJson();
      for (final chip in chips) {
        await tap(tester, 'turn-chip-$chip');
        expect(key(detail), findsOneWidget, reason: chip);
        await tap(tester, 'turn-chip-$chip');
        expect(key(detail), findsNothing, reason: chip);
      }
      final closing = <String, Future<void> Function()>{
        '展開ボタン': () => tap(tester, 'turn-status-expand-toggle'),
        '背景': () => tester.tapAt(const Offset(700, 300)),
        '閉じる': () => tap(tester, 'turn-status-detail-close'),
        'Esc': () => tester.sendKeyEvent(LogicalKeyboardKey.escape),
      };
      for (final MapEntry(key: name, value: close) in closing.entries) {
        await tap(tester, 'turn-status-expand-toggle');
        expect(key(detail), findsOneWidget);
        expect(key('turn-status-scrim'), findsOneWidget);
        expect(
          tester.getSemantics(key('turn-status-expand-toggle')),
          isSemantics(isButton: true, isToggled: true, hasTapAction: true),
        );
        expect(
          tester.getSemantics(key('turn-chip-water')).label,
          contains('ステータス詳細を閉じる'),
        );
        await close();
        await tester.pump();
        expect(key(detail), findsNothing, reason: name);
        expect(key('turn-status-scrim'), findsNothing, reason: name);
        expect(key('turn-radial-close'), findsNothing, reason: name);
      }
      expect(controller.state!.toJson(), before);
      semantics.dispose();
    });

    testWidgets('詳細には項目名・備蓄・収支・不足を出し、収支と目標へ進める', (tester) async {
      final semantics = tester.ensureSemantics();
      final state = withCity(
        newWorld(),
        districts: {7: residence, 11: workshop},
      ).copyWith(openingSeen: true);
      await show(
        tester,
        size: const Size(667, 375),
        scale: 2,
        state: state,
        preferences: const TurnHudPreferences(size: TurnHudSize.large),
      );
      final ledger = TurnResolver.outlook(state.city);
      await tap(tester, 'turn-chip-water');
      Finder inside(String text) =>
          find.descendant(of: key(detail), matching: find.textContaining(text));
      // Icons and figures at first, named for a screen reader.
      expect(inside('T25 残16T'), findsOneWidget);
      expect(
        find.descendant(
          of: key(detail),
          matching: find.byType(TurnGoalGaugeChip),
        ),
        findsOneWidget,
      );
      for (final kind in TurnResourceKind.values) {
        if (kind == TurnResourceKind.capacity) continue;
        expect(
          find.descendant(
            of: key(detail),
            matching: find.byWidgetPredicate(
              (widget) => widget is TurnResourceChip && widget.kind == kind,
            ),
          ),
          findsWidgets,
          reason: kind.name,
        );
      }
      for (final label in [
        goalText,
        '住民 ${formatPeople(state.city.residents)}',
        '働き手 必要',
        '水 備蓄 ${formatTenths(state.city.stocks.water)}、'
            '収支 ${formatBalance(ledger.waterBalance)}',
        '食料 備蓄',
        '機材 備蓄',
        '電力 発電 ${formatTenths(ledger.powerGenerated)}、'
            '必要 ${formatTenths(ledger.powerDemand)}',
      ]) {
        expect(inside(label), findsNothing, reason: label);
        expect(
          find.semantics.byLabel(RegExp(RegExp.escape(label))),
          findsAtLeast(1),
          reason: label,
        );
      }
      expect(ledger.shortages, isNotEmpty);
      for (final shortage in ledger.shortages) {
        expect(inside(shortShortageTag(shortage)), findsOneWidget);
        expect(find.semantics.byLabel(shortageText(shortage)), findsOne);
      }
      await tap(tester, 'turn-info-toggle-status-detail');
      for (final text in [
        '残り',
        goalText,
        '住民',
        '働き手',
        '食料',
        '機材',
        '備蓄 ${formatTenths(state.city.stocks.water)}',
        '収支 ${formatBalance(ledger.waterBalance)}',
        '発電 ${formatTenths(ledger.powerGenerated)}',
        '必要 ${formatTenths(ledger.powerDemand)}',
        for (final shortage in ledger.shortages) shortageText(shortage),
      ]) {
        expect(inside(text), findsWidgets, reason: text);
      }
      await tap(tester, 'turn-status-open-balance');
      expect(key(detail), findsNothing);
      expect(key('turn-panel-balance'), findsOneWidget);
      expect(tester.takeException(), isNull);
      semantics.dispose();
    });

    testWidgets('詳細・設定・ポップアウト・区画メニューは同時に開かない', (tester) async {
      await show(tester, size: size);
      const settings = 'turn-settings-popover', popout = 'turn-popout';
      void only(String? open) {
        for (final name in [detail, settings, popout, 'turn-radial-close']) {
          expect(
            key(name),
            name == open ? findsOneWidget : findsNothing,
            reason: '$name / $open',
          );
        }
      }

      await tap(tester, 'turn-tab-plot');
      only(popout);
      await tap(tester, 'turn-chip-water');
      only(detail);
      await tap(tester, 'turn-hud-settings-button');
      only(settings);
      await tap(tester, 'turn-chip-water');
      only(detail);
      await tap(tester, 'turn-chip-water');
      only(null);
      await tapFreeTile(tester);
      only('turn-radial-close');
      await tap(tester, 'turn-hud-settings-button');
      only(settings);
      await tester.tapAt(const Offset(300, 300));
      await tester.pump();
      only(null);
      await tap(tester, 'turn-hud-settings-button');
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      only(null);
      await tapFreeTile(tester);
      await tap(tester, 'turn-chip-water');
      only(detail);
      // The flat map would be hidden behind an open panel.
      await tap(tester, 'turn-toggle-map');
      only(null);
      await tap(tester, 'turn-hud-settings-button');
      await tap(tester, 'turn-restart');
      expect(key('turn-restart-cancel'), findsOneWidget);
      await tap(tester, 'turn-restart-cancel');
      only(null);
    });
  });

  for (final (button, panel) in [
    ('turn-status-expand-toggle', 'turn-status-detail'),
    ('turn-hud-settings-button', 'turn-settings-popover'),
  ]) {
    testWidgets('$panelの表示中は、Tabでも背面の操作へ移らない', (tester) async {
      // A plan is ready, so the dial would confirm at once.
      final controller = await show(
        tester,
        size: pixel,
        state: playRoute(2).copyWith(
          openingSeen: true,
          reportAcknowledged: true,
          plan: recordedRoute[2],
        ),
      );
      bool focusedIn(String name) {
        final focused = FocusManager.instance.primaryFocus?.context;
        final target = key(name).evaluate().single;
        var found = identical(focused, target);
        focused?.visitAncestorElements((element) {
          found = found || identical(element, target);
          return !found;
        });
        return found;
      }

      Future<Set<String>> visited(List<String> names) async {
        final seen = <String>{};
        for (var i = 0; i < 60; i++) {
          await tester.sendKeyEvent(LogicalKeyboardKey.tab);
          await tester.pump();
          seen.addAll(names.where(focusedIn));
        }
        return seen;
      }

      const behind = [...rail, ...dock, ...camera, luna, 'turn-clear-plan'];
      expect(
        await visited(behind),
        containsAll(dock),
        reason: 'パネルがなければ Tab で届く',
      );

      // The dial still holds the focus when the panel opens.
      while (!focusedIn('turn-confirm')) {
        await tester.sendKeyEvent(LogicalKeyboardKey.tab);
        await tester.pump();
      }
      await tap(tester, button);
      expect(key(panel), findsOneWidget);
      final before = controller.state!.toJson();
      expect(focusedIn('turn-confirm'), isFalse);
      await tester.sendKeyEvent(LogicalKeyboardKey.enter);
      await tester.pump();
      expect(controller.state!.toJson(), before);
      expect(await visited([...behind, panel]), {panel});
      expect(key(panel), findsOneWidget);

      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      expect(key(panel), findsNothing);
      expect(await visited(behind), containsAll(dock));
    });
  }

  testWidgets('ダイアログの裏のパネルはぼかさず、スクロール位置も保つ', (tester) async {
    await show(tester, size: const Size(667, 375));
    tester.platformDispatcher.accessibilityFeaturesTestValue =
        const FakeAccessibilityFeatures();
    await tester.pump();
    final blurs = find.byType(BackdropFilter);
    Finder blurIn(String name) =>
        find.descendant(of: key(name), matching: blurs);
    expect(blurs, findsNothing);

    await tap(tester, 'turn-tab-balance');
    await tester.pumpAndSettle();
    expect(blurs, findsOneWidget);
    expect(blurIn('turn-popout'), findsOneWidget);
    double offset() => tester
        .state<ScrollableState>(
          find.descendant(
            of: key('turn-panel-balance'),
            matching: find.byType(Scrollable),
          ),
        )
        .position
        .pixels;
    await tester.drag(key('turn-panel-balance'), const Offset(0, -80));
    await tester.pumpAndSettle();
    final scrolled = offset();
    expect(scrolled, greaterThan(0));

    await tap(tester, 'turn-forecast');
    await tester.pumpAndSettle();
    expect(key('turn-popout'), findsOneWidget);
    expect(blurs, findsOneWidget);
    expect(blurIn('turn-popout'), findsNothing);
    await tap(tester, 'turn-forecast-close');
    await tester.pumpAndSettle();
    expect(blurIn('turn-popout'), findsOneWidget);
    expect(offset(), scrolled);

    for (final button in [
      'turn-status-expand-toggle',
      'turn-hud-settings-button',
    ]) {
      await tap(tester, button);
      await tester.pumpAndSettle();
      expect(blurs, findsOneWidget);
    }
  });

  testWidgets('設定は常に右上、予測は確定から離し、ルナの隅を空けておく', (tester) async {
    for (final hudSize in TurnHudSize.values) {
      for (final side in TurnHudSide.values) {
        final reason = '${hudSize.name} ${side.name}';
        await show(
          tester,
          size: pixel,
          insets: devices.values.first.$2,
          preferences: TurnHudPreferences(size: hudSize, side: side),
        );
        final safe = safeRect(tester);
        final metrics = TurnHudMetrics.of(hudSize);
        Rect at(String name) => tester.getRect(key(name));
        for (final name in controls) {
          expect(at(name).left, greaterThan(safe.center.dx), reason: reason);
          expect(at(name).bottom, lessThan(safe.center.dy), reason: reason);
        }
        final corner = at('turn-top-right-controls');
        expect(corner.right, safe.right - metrics.edgeMargin, reason: reason);
        expect(corner.top, safe.top + metrics.edgeMargin, reason: reason);

        final dial = at('turn-confirm'), forecast = at('turn-forecast');
        expect(dial.size, Size.square(metrics.dialSize), reason: reason);
        expect(dial.top - forecast.bottom, greaterThan(44), reason: reason);
        // On the rail's side, in the lower corner.
        final badge = at(luna);
        expect(badge.center.dy, greaterThan(at('turn-edge-rail').bottom));
        expect(badge.bottom, safe.bottom - metrics.edgeMargin, reason: reason);
        expect(
          badge.center.dx < safe.center.dx,
          side == TurnHudSide.left,
          reason: reason,
        );
        expect(dial.center.dx > safe.center.dx, side == TurnHudSide.left);
        final pill = tester.getRect(find.byType(TurnPlanSummary));
        for (final name in parts) {
          expect(pill.overlaps(at(name)), isFalse, reason: '$name $reason');
        }
        await tester.pumpWidget(const SizedBox.shrink());
      }
    }
  });

  group('ルナの案内とHUDの統合', () {
    const bubble = 'turn-luna-coach-bubble';
    final frame = find.byKey(TurnCoachKeys.coachStaticFrame);
    final pointer = find.byKey(TurnCoachKeys.coachPointer);
    final badge = find.byKey(TurnCoachKeys.confirmAttentionBadge);

    /// Everything resident together with the guide, inside the safe area.
    void expectCoexists(WidgetTester tester, String reason) {
      expect(find.byType(MinaAvatar), findsOneWidget, reason: reason);
      expect(
        tester.getRect(find.byKey(TurnCoachKeys.avatar)),
        tester.getRect(key(luna)),
        reason: reason,
      );
      expectUsable(tester, [...controls, luna, ...dock]);
      final shown = [
        ...parts,
        for (final name in [
          bubble,
          'turn-popout',
          'turn-camera-zoom-in',
          'turn-camera-zoom-out',
          'turn-camera-menu',
        ])
          if (key(name).evaluate().isNotEmpty) name,
      ];
      final inline = find
          .descendant(of: key('turn-popout'), matching: key(bubble))
          .evaluate()
          .isNotEmpty;
      if (inline) shown.remove(bubble);
      expectApart(tester, shown);
      for (final name in shown) {
        expectSafe(tester, key(name));
      }
      final pill = find.byType(TurnPlanSummary);
      if (key('turn-popout').evaluate().isEmpty) {
        expectSafe(tester, pill);
        for (final name in shown) {
          expect(
            tester.getRect(pill).overlaps(tester.getRect(key(name))),
            isFalse,
            reason: '計画の要約と$name $reason',
          );
        }
      }
      for (final mark in [frame, pointer]) {
        if (mark.evaluate().isNotEmpty) expectSafe(tester, mark);
      }
      if (pointer.evaluate().isNotEmpty) {
        for (final name in shown) {
          expect(
            tester.getRect(pointer).overlaps(tester.getRect(key(name))),
            isFalse,
            reason: '矢印と$name $reason',
          );
        }
      }
      expect(tester.takeException(), isNull, reason: reason);
    }

    for (final MapEntry(key: device, value: (size, insets, _))
        in devices.entries) {
      testWidgets('$device: 吹き出し・「!」・右上の設定・予測が重ならず共存する', (tester) async {
        for (final hudSize in TurnHudSize.values) {
          for (final side in TurnHudSide.values) {
            for (final scale in [1.0, 2.0]) {
              final reason = '$device ${hudSize.name} ${side.name} x$scale';
              final controller = await show(
                tester,
                size: size,
                insets: insets,
                scale: scale,
                preferences: TurnHudPreferences(size: hudSize, side: side),
                state: newWorld(),
              );
              Future<void> step(String name) async {
                await tap(tester, name);
                await tester.pump();
                expectCoexists(tester, '$reason $name');
              }

              await step('turn-opening-finish');
              expect(key(bubble), findsOneWidget, reason: reason);
              expect(badge, findsOneWidget);
              await step('turn-popout-close');
              expect(key(bubble), findsOneWidget, reason: reason);
              expect(frame, findsOneWidget, reason: reason);
              expectSafe(tester, find.byType(TurnTopStatusStrip));

              // The dial opens the panel instead of ending the turn.
              await step('turn-confirm');
              expect(controller.state!.turn, 25);
              expect(key('turn-panel-doctrine'), findsOneWidget);
              expect(find.byKey(TurnCoachKeys.tips), findsOneWidget);
              await step('turn-popout-close');
              expect(find.byKey(TurnCoachKeys.tips), findsOneWidget);

              await controller.updatePlan(
                expectedTurn: 25,
                plan: TurnPlan(
                  doctrineId: TurnResolver.doctrineCandidates(controller.state!)
                      .firstWhere((id) => id != DoctrineId.compactCore),
                ),
              );
              await tester.pump();
              await step('turn-confirm');
              expect(frame, findsOneWidget, reason: '$reason 空き区画');
              await tap(tester, 'turn-luna-coach-skip-build');
              await tester.pump();
              expectCoexists(tester, '$reason 確定の案内');
              expect(badge, findsNothing);
              expect(
                tester.getCenter(frame),
                tester.getCenter(key('turn-confirm')),
              );
              await tester.pumpWidget(const SizedBox.shrink());
            }
          }
        }
      });
    }

    testWidgets('詳細と設定の表示中は、案内も幕の下に入り、強調表示も操作も止まる', (tester) async {
      final semantics = tester.ensureSemantics();
      final coach = RegExp('^(操作ガイドのルナ|吹き出しを閉じる|Tipsを)');
      for (final (button, panel, scrim) in [
        (
          'turn-status-expand-toggle',
          'turn-status-detail',
          'turn-status-scrim',
        ),
        (
          'turn-hud-settings-button',
          'turn-settings-popover',
          'turn-settings-scrim',
        ),
      ]) {
        await show(
          tester,
          size: pixel,
          insets: devices.values.first.$2,
          state: newWorld().copyWith(openingSeen: true),
        );
        tester.platformDispatcher.accessibilityFeaturesTestValue =
            const FakeAccessibilityFeatures();
        await tester.pump();
        await tap(tester, luna);
        await tester.pumpAndSettle();
        expect(find.byKey(TurnCoachKeys.coachFrame), findsOneWidget);
        expect(find.semantics.byLabel(coach), findsNWidgets(3));

        await tap(tester, button);
        await tester.pumpAndSettle();
        expect(key(panel), findsOneWidget);
        expect(find.byType(BackdropFilter), findsOneWidget);
        expect(find.byKey(TurnCoachKeys.coachOverlay), findsNothing);
        expect(key(bubble).hitTestable(), findsNothing);
        expect(key(luna).hitTestable(), findsNothing);
        expect(find.semantics.byLabel(coach), findsNothing);
        expect(
          tester
              .element(key(bubble))
              .findAncestorWidgetOfExactType<ExcludeFocus>()!
              .excluding,
          isTrue,
        );
        // Between the two places where a panel opens.
        expect(key(scrim), findsOneWidget);
        await tester.tapAt(const Offset(550, 300));
        await tester.pumpAndSettle();
        expect(key(panel), findsNothing);
        expect(key(bubble).hitTestable(), findsOneWidget);
        expect(find.byKey(TurnCoachKeys.coachFrame), findsOneWidget);
        await tester.pumpWidget(const SizedBox.shrink());
      }
      semantics.dispose();
    });

    testWidgets('案内がないときのルナは助言を開き、そこから操作ガイドも開ける', (tester) async {
      // Giving up a power plant leaves the districts without enough power.
      final state = playRoute(9).copyWith(
        openingSeen: true,
        reportAcknowledged: true,
        plan: build(19, residence),
      );
      await show(
        tester,
        size: pixel,
        insets: devices.values.first.$2,
        state: state,
      );
      expect(find.byKey(TurnCoachKeys.avatar), findsNothing);
      await tap(tester, luna);
      expectUsable(tester, [
        'turn-luna-advisor-guide',
        'turn-luna-advisor-close',
      ]);
      await tap(tester, 'turn-luna-advisor-guide');
      await tester.pump();
      expect(key('turn-luna-advisor-close'), findsNothing);
      expectCoexists(tester, '不足の案内');
      expect(key(bubble), findsOneWidget);
      expect(
        tester
            .getRect(frame)
            .contains(tester.getCenter(key('turn-tab-balance'))),
        isTrue,
      );
      await tap(tester, luna);
      expect(key(bubble), findsNothing);
      expect(find.byKey(TurnCoachKeys.avatar), findsNothing);
      expect(key(luna).hitTestable(), findsOneWidget);
    });
  });
}
