import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/application/turn/turn_game_controller.dart';
import 'package:mars_terraforming/application/turn/turn_hud_preferences_controller.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/save_repository.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';
import 'package:mars_terraforming/presentation/mission_adviser.dart';
import 'package:mars_terraforming/presentation/turn/turn_app.dart';
import 'package:mars_terraforming/presentation/turn/turn_coach_tutorial.dart';
import 'package:mars_terraforming/presentation/turn/turn_confirm_dial.dart';
import 'package:mars_terraforming/presentation/turn/turn_hud_slots.dart';
import 'package:mars_terraforming/presentation/turn/turn_hud_theme.dart';
import 'package:mars_terraforming/presentation/turn/turn_top_status_strip.dart';
import 'package:mars_terraforming/rendering/city_scene.dart';

import 'turn_test_support.dart';

Finder key(String value) => find.byKey(Key(value));
final avatar = find.byKey(TurnCoachKeys.avatar);
final bubble = find.byKey(TurnCoachKeys.bubble);
final tips = find.byKey(TurnCoachKeys.tips);
final overlay = find.byKey(TurnCoachKeys.coachOverlay);
final frame = find.byKey(TurnCoachKeys.coachFrame);
final staticFrame = find.byKey(TurnCoachKeys.coachStaticFrame);
final pointer = find.byKey(TurnCoachKeys.coachPointer);
final inlineCard = find.descendant(of: key('turn-popout'), matching: bubble);
final attentionBadge = find.byKey(TurnCoachKeys.confirmAttentionBadge);

const sizes = [
  Size(667, 375),
  Size(844, 390),
  Size(1280, 800),
  Size(390, 844),
  Size(530, 390),
];

TurnGameState planning([TurnPlan plan = TurnPlan.empty]) =>
    newWorld().copyWith(openingSeen: true, plan: plan);
const doctrineOnly = TurnPlan(doctrineId: DoctrineId.greenBelt);
const compactOnly = TurnPlan(doctrineId: DoctrineId.compactCore);

class _RecoveredRepository extends MemoryRepository {
  _RecoveredRepository(super.data);
  @override
  Future<SaveLoadResult> load() async =>
      SaveLoadResult(data: data, recovered: true, generation: 1);
}

Future<TurnGameController> show(
  WidgetTester tester,
  TurnGameState state, {
  Size size = const Size(1280, 800),
  double scale = 1,
  bool still = true,
  EdgeInsets notch = EdgeInsets.zero,
  TurnHudPreferencesController? hud,
  MemoryRepository? saves,
}) async {
  tester.view
    ..devicePixelRatio = 1
    ..physicalSize = size
    ..padding = FakeViewPadding(
      left: notch.left,
      top: notch.top,
      right: notch.right,
      bottom: notch.bottom,
    );
  tester.platformDispatcher
    ..textScaleFactorTestValue = scale
    ..accessibilityFeaturesTestValue = FakeAccessibilityFeatures(
      disableAnimations: still,
    );
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearAllTestValues);
  final controller = TurnGameController(
    saves ?? MemoryRepository(state.toJson()),
  );
  addTearDown(controller.dispose);
  await controller.initialize();
  await tester.pumpWidget(
    TurnApp(controller: controller, hudPreferences: hud, renderScene: false),
  );
  await tester.pump();
  await tester.pump();
  return controller;
}

/// Two more frames: one for the command, one for the measured highlight.
Future<void> settle(WidgetTester tester) async {
  await tester.pump();
  await tester.pump();
  await tester.pump();
}

Future<void> press(WidgetTester tester, Finder finder) async {
  await tester.ensureVisible(finder);
  await tester.pump();
  await tester.tap(finder);
  await settle(tester);
}

/// Options may be taller than their panel, so their top is tapped.
Future<void> pressOption(WidgetTester tester, String name) async {
  await tester.ensureVisible(key(name));
  await tester.pump();
  await tester.tapAt(tester.getTopLeft(key(name)) + const Offset(22, 24));
  await settle(tester);
}

Future<void> tapTile(WidgetTester tester, int plot) async {
  await tester.tapAt(tester.getCenter(key('plot-mars_arcadia-$plot')));
  await settle(tester);
}

/// Where the marked frame of a tile belongs.
Offset plotCenter(WidgetTester tester, int plot, {bool map = false}) => map
    ? tester.getCenter(key('turn-map-plot-$plot'))
    : tester
          .widget<CityScene>(find.byType(CityScene, skipOffstage: false))
          .cameraController!
          .projectPlot(plot)!
          .center;

/// The Tips are there, name [text], and start in sight of the player.
void expectTips(WidgetTester tester, String text, {String? reason}) {
  expect(bubble, findsOneWidget, reason: reason);
  expect(tips, findsOneWidget, reason: reason);
  final first = find.descendant(of: tips, matching: find.textContaining(text));
  expect(first, findsOneWidget, reason: reason);
  final view = find.ancestor(of: tips, matching: find.byType(Scrollable)).first;
  expect(
    tester.getRect(view).contains(tester.getTopLeft(first)),
    isTrue,
    reason: '$reason Tipsの先頭が見えている',
  );
  expect(tester.takeException(), isNull, reason: reason);
}

/// The arrow, if any, covers no part of the HUD.
bool expectPointerClear(WidgetTester tester, String reason) {
  if (pointer.evaluate().isEmpty) return false;
  final arrow = tester.getRect(pointer);
  for (final (name, part) in [
    ('カメラ', find.byType(TurnCameraControls)),
    ('ドック', find.byType(TurnConfirmDock)),
    ('予測', key('turn-forecast')),
    ('右上の操作', key('turn-top-right-controls')),
    ('ルナ', avatar),
    ('レール', key('turn-edge-rail')),
    ('上部の帯', find.byType(TurnTopStatusStrip)),
    ('吹き出し', bubble),
    ('パネル', key('turn-popout')),
  ]) {
    if (part.evaluate().isEmpty) continue;
    expect(
      arrow.overlaps(tester.getRect(part)),
      isFalse,
      reason: '$reason 矢印と$name',
    );
  }
  return true;
}

DoctrineId offered(TurnGameController controller) =>
    TurnResolver.doctrineCandidates(controller.state!)
        .firstWhere((id) => id != DoctrineId.compactCore);

void main() {
  TurnTutorialStep step(
    TurnGameState state,
    TurnPlanIssue? issue, {
    bool dismissed = false,
    bool skip = false,
  }) => resolveTurnTutorialStep(
    state: state,
    issue: issue,
    tutorialDismissed: dismissed,
    skipFirstBuildPrompt: skip,
  );

  List<TurnAttentionKind> kinds(
    TurnGameState state,
    TurnPlanIssue? issue, {
    bool dismissed = false,
    bool skip = false,
  }) => [
    for (final action in resolveTurnAttentionActions(
      state: state,
      issue: issue,
      tutorialDismissed: dismissed,
      skipFirstBuildPrompt: skip,
    ))
      action.kind,
  ];

  TurnCoachGuide guide(
    TurnGameState state, {
    TurnHudPopout popout = TurnHudPopout.none,
    bool radial = true,
    bool dismissed = false,
    bool skip = false,
  }) {
    final forecast = TurnResolver.forecast(state, state.plan);
    return buildTurnCoachGuide(
      state: state,
      issue: forecast.issue,
      ledger: forecast.report?.ledger ?? TurnResolver.outlook(state.city),
      popout: popout,
      radialMenuEnabled: radial,
      tutorialDismissed: dismissed,
      skipFirstBuildPrompt: skip,
    );
  }

  final later = playRoute(2)
      .copyWith(openingSeen: true, reportAcknowledged: true);
  final ended = playRoute(16)
      .copyWith(openingSeen: true, reportAcknowledged: true);

  // The compact core is offered on turn 29 of the recorded route.
  final compactTurn = playRoute(4)
      .copyWith(openingSeen: true, reportAcknowledged: true, plan: compactOnly);

  group('手順と要対応の判定', () {
    test('手順は、街の状態だけから順に決まる', () {
      const required = TurnPlanIssue.doctrineRequired;
      const center = TurnPlanIssue.compactCenterRequired;
      expect(step(planning(), required), TurnTutorialStep.selectDoctrine);
      expect(
        step(planning(compactOnly), center),
        TurnTutorialStep.selectCompactCenter,
      );
      expect(
        step(planning(doctrineOnly), null),
        TurnTutorialStep.planFirstConstruction,
      );
      expect(
        step(planning(doctrineOnly), null, skip: true),
        TurnTutorialStep.confirmFirstTurn,
      );
      expect(
        step(planning(recordedRoute.first), null),
        TurnTutorialStep.confirmFirstTurn,
      );
      for (final done in [
        step(later, null),
        step(playRoute(4), required),
        step(ended, TurnPlanIssue.gameEnded),
        step(planning(), required, dismissed: true),
      ]) {
        expect(done, TurnTutorialStep.completed);
      }
    });

    test('要対応は、報告・ドクトリン・中心・最初の建設の順に並ぶ', () {
      const report = TurnAttentionKind.unreadReport;
      const doctrine = TurnAttentionKind.doctrineRequired;
      const center = TurnAttentionKind.compactCenterRequired;
      const build = TurnAttentionKind.tutorialFirstConstruction;
      expect(kinds(planning(), TurnPlanIssue.doctrineRequired), [doctrine]);
      expect(
        kinds(planning(compactOnly), TurnPlanIssue.compactCenterRequired),
        [center],
      );
      expect(kinds(planning(doctrineOnly), null), [build]);
      expect(kinds(planning(doctrineOnly), null, skip: true), isEmpty);
      expect(kinds(planning(doctrineOnly), null, dismissed: true), isEmpty);
      expect(kinds(planning(recordedRoute.first), null), isEmpty);
      // Building nothing is only questioned on the first turn.
      expect(kinds(later, null), isEmpty);
      final unread = playRoute(4).copyWith(openingSeen: true);
      expect(kinds(unread, null), [report]);
      expect(kinds(unread, TurnPlanIssue.doctrineRequired), [report, doctrine]);
      expect(kinds(unread, TurnPlanIssue.compactCenterRequired), [
        report,
        center,
      ]);
      // What the rules require stays, even without the tutorial.
      expect(
        kinds(planning(), TurnPlanIssue.doctrineRequired, dismissed: true),
        [doctrine],
      );
      expect(kinds(ended, TurnPlanIssue.gameEnded), isEmpty);
    });

    test('印の場所は、開いているパネルとメニューの設定に合わせる', () {
      TurnCoachTarget target(
        TurnPlan plan, [
        TurnHudPopout popout = TurnHudPopout.none,
        bool radial = true,
      ]) => guide(planning(plan), popout: popout, radial: radial).target;
      const doctrine = TurnHudPopout.doctrine, plot = TurnHudPopout.plot;
      expect(target(TurnPlan.empty), TurnCoachTarget.doctrineTab);
      expect(target(TurnPlan.empty, doctrine), TurnCoachTarget.doctrinePanel);
      expect(guide(compactTurn).target, TurnCoachTarget.doctrineTab);
      expect(
        guide(compactTurn, popout: doctrine).target,
        TurnCoachTarget.compactCenterButton,
      );
      expect(target(doctrineOnly), TurnCoachTarget.cityMapPlot);
      expect(target(doctrineOnly, plot), TurnCoachTarget.none);
      expect(
        target(doctrineOnly, TurnHudPopout.none, false),
        TurnCoachTarget.plotTab,
      );
      expect(target(doctrineOnly, plot, false), TurnCoachTarget.none);
      expect(target(recordedRoute.first), TurnCoachTarget.confirmDial);
    });

    test('案内は手順の番号・ボタン・表情を伝える', () {
      expect(guide(planning()).badgeTitle, 'ガイド 1/3');
      expect(guide(planning(), dismissed: true).badgeTitle, '要対応 !');
      final build = guide(planning(doctrineOnly));
      expect(build.badgeTitle, 'ガイド 2/3');
      expect(build.canSkipBuild, isTrue);
      expect(build.suggestedPlot, 11);
      final confirm = guide(planning(recordedRoute.first));
      expect(confirm.badgeTitle, 'ガイド 3/3');
      expect(confirm.topAttention, isNull);
      expect(confirm.canSkipBuild, isFalse);

      final short = withCity(
        later,
        districts: {
          for (final MapEntry(key: plot, value: type)
              in later.city.districts.entries)
            if (type != powerPlant) plot: type,
        },
      );
      final warning = guide(short);
      expect(warning.expression, MinaExpression.sorrow);
      expect(warning.target, TurnCoachTarget.balanceTab);
      expect(warning.attentions, isEmpty, reason: '不足だけでは確定を止めない');
      expect(
        guide(short, popout: TurnHudPopout.balance).target,
        TurnCoachTarget.none,
      );

      final met = guide(
        playRoute(9).copyWith(openingSeen: true, reportAcknowledged: true),
      );
      expect(met.expression, MinaExpression.delight);
      expect(met.target, TurnCoachTarget.none);
      expect(guide(ended).target, TurnCoachTarget.none);
      for (final all in [build, confirm, warning, met, guide(ended)]) {
        expect(all.tips.length, inInclusiveRange(1, 2));
      }
    });

    test('勧める区画は空き地から選び、なければ勧めない', () {
      final world = newWorld();
      expect(resolveSuggestedPlot(world), 11);
      expect(
        resolveSuggestedPlot(
          withCity(world, districts: {...world.city.districts, 11: residence}),
        ),
        10,
      );
      final all25 = all(List.generate(25, (i) => i), residence);
      expect(
        resolveSuggestedPlot(
          withCity(world, districts: {...all25}..remove(24)),
        ),
        24,
      );
      expect(resolveSuggestedPlot(withCity(world, districts: all25)), isNull);
    });
  });

  group('配置', () {
    test('どの画面・設定・文字倍率でも、ほかのHUDと重ならず画面に収まる', () {
      var bubbles = 0;
      for (final viewport in sizes) {
        for (final size in TurnHudSize.values) {
          for (final side in TurnHudSide.values) {
            for (final popoutOpen in [false, true]) {
              for (final future in [false, true]) {
                for (final scale in [1.0, 1.3, 2.0]) {
                  for (final padding in const [
                    EdgeInsets.zero,
                    EdgeInsets.fromLTRB(47, 0, 47, 21),
                    EdgeInsets.fromLTRB(0, 47, 0, 34),
                  ]) {
                    for (final expanded in [false, true]) {
                      final layout = TurnHudLayout(
                        viewport: viewport,
                        padding: padding,
                        textScaler: TextScaler.linear(scale),
                        size: size,
                        side: side,
                        popoutOpen: popoutOpen,
                        futureSlots: future,
                      );
                      final coach = TurnLunaCoachLayout(
                        layout: layout,
                        popoutOpen: popoutOpen,
                        radialOpen: false,
                        bubbleExpanded: true,
                        tipsExpanded: expanded,
                      );
                      final reason =
                          '$viewport ${size.name} ${side.name} popout:$popoutOpen '
                          'future:$future x$scale $padding tips:$expanded';
                      final safe = padding
                          .deflateRect(Offset.zero & viewport)
                          .inflate(.01);
                      final pill = Rect.fromLTRB(
                        layout.pill.left,
                        layout.pill.bottom - layout.bottomReserve,
                        layout.pill.right,
                        layout.pill.bottom,
                      );
                      final parts = [
                        layout.topBar,
                        layout.topRightControls,
                        layout.forecast,
                        layout.rail,
                        layout.dock,
                        if (layout.showsCamera) layout.camera,
                        if (popoutOpen) layout.popout,
                        if (!layout.planInPopout && pill.width > 0) pill,
                      ];
                      final own = [coach.avatarRect, ?coach.bubbleRect];
                      for (final (index, rect) in own.indexed) {
                        expect(rect.intersect(safe), rect, reason: reason);
                        expect(
                          rect.shortestSide,
                          greaterThanOrEqualTo(44),
                          reason: reason,
                        );
                        for (final other in [
                          ...parts,
                          ...own.skip(index + 1),
                        ]) {
                          expect(
                            rect.deflate(.01).overlaps(other),
                            isFalse,
                            reason: '$reason\n$rect / $other',
                          );
                        }
                      }
                      if (coach.bubbleRect != null) bubbles++;
                      // No portrait phone has cutouts on both sides.
                      if (!popoutOpen &&
                          (viewport != const Size(390, 844) ||
                              padding.left == 0)) {
                        expect(coach.bubbleRect, isNotNull, reason: reason);
                      }
                      expect(coach.avatarRect, layout.lunaSlot, reason: reason);
                      expect(
                        coach.avatarRect.center.dx < viewport.width / 2,
                        side == TurnHudSide.left,
                        reason: 'レール側の下の隅に置く $reason',
                      );
                    }
                  }
                }
              }
            }
          }
        }
      }
      expect(bubbles, greaterThan(0));
    });

    test('吹き出しは、閉じている間とタイルのメニューの間は場所を取らない', () {
      final layout = TurnHudLayout(
        viewport: const Size(844, 390),
        padding: EdgeInsets.zero,
        textScaler: TextScaler.noScaling,
        size: TurnHudSize.standard,
        side: TurnHudSide.left,
      );
      for (final (open, radial) in [(false, false), (true, true)]) {
        final coach = TurnLunaCoachLayout(
          layout: layout,
          popoutOpen: false,
          radialOpen: radial,
          bubbleExpanded: open,
          tipsExpanded: false,
        );
        expect(coach.avatarRect, layout.lunaSlot);
        expect(coach.bubbleRect, isNull);
      }
    });

    test('矢印は画面内の空いた側に置き、対象に重ねない', () {
      const bounds = Rect.fromLTWH(0, 0, 400, 300);
      for (final target in const [
        Rect.fromLTWH(4, 4, 50, 50),
        Rect.fromLTWH(346, 246, 50, 50),
        Rect.fromLTWH(180, 120, 50, 50),
      ]) {
        final pointer = placeCoachPointer(
          target,
          bounds,
          AxisDirection.values,
        )!;
        expect(pointer.rect.intersect(bounds), pointer.rect);
        expect(pointer.rect.overlaps(target), isFalse);
      }
      expect(placeCoachPointer(bounds, bounds, AxisDirection.values), isNull);
      const target = Rect.fromLTWH(180, 120, 50, 50);
      final up = placeCoachPointer(target, bounds, AxisDirection.values)!;
      final other = placeCoachPointer(
        target,
        bounds,
        AxisDirection.values,
        avoid: [up.rect],
      )!;
      expect(other.side, isNot(up.side));
      expect(other.rect.overlaps(up.rect), isFalse);
    });
  });

  group('操作を止めない案内', () {
    for (final size in sizes) {
      testWidgets('$size: 導入から、案内を出したまま26ターン目まで進める', (tester) async {
        final controller = await show(tester, newWorld(), size: size);
        expect(bubble, findsNothing);
        await press(tester, key('turn-opening-finish'));
        expect(find.byType(ModalBarrier).hitTestable(), findsNothing);
        expect(attentionBadge, findsOneWidget);
        expect(overlay, findsOneWidget);
        expect(bubble, findsOneWidget);
        expect(find.text('ガイド 1/3').hitTestable(), findsOneWidget);

        final doctrine = offered(controller);
        await pressOption(tester, 'turn-doctrine-${doctrine.name}');
        expect(controller.state!.plan.doctrineId, doctrine);
        expect(find.text('ガイド 2/3'), findsOneWidget);
        await press(tester, key('turn-popout-close'));
        expect(find.text('ガイド 2/3'), findsOneWidget);
        expect(attentionBadge, findsOneWidget);

        // The marked tile itself is free to be tapped below the frame.
        final marked = tester.getCenter(staticFrame);
        expect(tester.getRect(bubble).contains(marked), isFalse);
        await tester.tapAt(marked);
        await settle(tester);
        expect(key('turn-radial-close'), findsOneWidget);
        expect(bubble, findsNothing);
        expect(overlay, findsNothing);
        await press(tester, key('turn-radial-build-residence'));
        final built = controller.state!.plan.construction!.plotIndex;
        expect(resolveSuggestedPlots(newWorld()), contains(built));

        expect(find.text('ガイド 3/3'), findsOneWidget);
        expect(attentionBadge, findsNothing);
        for (final place in [key('turn-confirm'), bubble]) {
          expect(
            find.descendant(of: place, matching: find.text('確定')),
            findsOneWidget,
          );
        }
        expect(
          tester.getCenter(staticFrame),
          tester.getCenter(key('turn-confirm')),
        );
        await press(tester, key('turn-confirm'));
        expect(controller.state!.turn, 26);
        await press(tester, key('turn-report-acknowledge'));
        expect(bubble, findsNothing);
        expect(overlay, findsNothing);
        expect(tester.takeException(), isNull);
      });
    }

    for (final size in sizes) {
      testWidgets('$size: 印を付ける区画は、吹き出しの下にならず、そのままタップできる', (tester) async {
        final empty = resolveSuggestedPlots(newWorld());
        for (final hudSize in TurnHudSize.values) {
          for (final side in TurnHudSide.values) {
            for (final map in [false, true]) {
              final hud = TurnHudPreferencesController.inMemory(
                TurnHudPreferences(size: hudSize, side: side),
              );
              await show(tester, planning(doctrineOnly), size: size, hud: hud);
              if (map) await press(tester, key('turn-toggle-map'));
              // Its Tips make the bubble as large as it gets.
              await press(tester, key('turn-confirm'));
              final reason = '${hudSize.name} ${side.name} map:$map';
              final mark = tester.getRect(staticFrame);
              expectTips(tester, '1ターンに1地区建設できます', reason: reason);
              expect(
                tester.getRect(bubble).contains(mark.center),
                isFalse,
                reason: reason,
              );
              if (avatar.evaluate().isNotEmpty) {
                expect(
                  tester.getRect(avatar).overlaps(mark.deflate(4.01)),
                  isFalse,
                  reason: reason,
                );
              }
              expectPointerClear(tester, reason);
              expect(
                empty.any(
                  (plot) =>
                      (plotCenter(tester, plot, map: map) - mark.center)
                          .distance <
                      1,
                ),
                isTrue,
                reason: reason,
              );
              await tester.tapAt(mark.center);
              await settle(tester);
              expect(
                key(map ? 'turn-panel-plot' : 'turn-radial-close'),
                findsOneWidget,
                reason: reason,
              );
              await tester.pumpWidget(const SizedBox.shrink());
              hud.dispose();
            }
          }
        }
      });
    }

    testWidgets('配置図のどの区画も、ルナのボタンに隠れない', (tester) async {
      for (final size in sizes) {
        for (final side in TurnHudSide.values) {
          for (final popout in [false, true]) {
            final hud = TurnHudPreferencesController.inMemory(
              TurnHudPreferences(side: side),
            );
            await show(tester, later, size: size, hud: hud);
            await press(tester, key('turn-toggle-map'));
            if (popout) await press(tester, key('turn-tab-plot'));
            for (final plot in [0, 4, 12, 20, 24]) {
              await tester.ensureVisible(key('turn-map-plot-$plot'));
              await tester.pump();
              expect(
                key('turn-map-plot-$plot').hitTestable(),
                findsOneWidget,
                reason: '$size ${side.name} popout:$popout $plot',
              );
            }
            await tester.pumpWidget(const SizedBox.shrink());
            hud.dispose();
          }
        }
      }
    });

    testWidgets('「!」は、ターンを進めずに足りない選択へ案内する', (tester) async {
      final controller = await show(tester, planning());
      expect(bubble, findsNothing);
      await press(tester, key('turn-confirm'));
      expect(controller.state!.turn, 25);
      expect(tips, findsOneWidget);
      expect(key('turn-panel-doctrine'), findsOneWidget);
      expect(
        tester
            .getRect(staticFrame)
            .contains(tester.getCenter(key('turn-popout'))),
        isTrue,
      );
      await tester.pumpWidget(const SizedBox.shrink());

      final compact = await show(tester, compactTurn);
      await press(tester, key('turn-confirm'));
      expect(compact.state!.turn, 29);
      expect(find.text('要対応 !'), findsOneWidget);
      expect(tips, findsOneWidget);
      expect(key('turn-panel-doctrine'), findsOneWidget);
      await press(tester, key('turn-set-center'));
      expect(compact.state!.plan.compactCenter, isNotNull);
      expect(attentionBadge, findsNothing);
      await tester.pumpWidget(const SizedBox.shrink());

      final first = await show(tester, planning(doctrineOnly));
      await press(tester, key('turn-tab-balance'));
      await press(tester, key('turn-confirm'));
      expect(first.state!.turn, 25);
      expect(key('turn-popout'), findsNothing, reason: '地図を空ける');
      expect(tips, findsOneWidget);
      expect(staticFrame, findsOneWidget);
    });

    testWidgets('タイルのメニューを使わない設定では、区画のパネルへ案内する', (tester) async {
      final hud = TurnHudPreferencesController.inMemory(
        const TurnHudPreferences(radialMenuEnabled: false),
      );
      addTearDown(hud.dispose);
      await show(tester, planning(doctrineOnly), hud: hud);
      await press(tester, avatar);
      expect(
        tester
            .getRect(staticFrame)
            .contains(tester.getCenter(key('turn-tab-plot'))),
        isTrue,
      );
      await press(tester, key('turn-confirm'));
      expect(key('turn-panel-plot'), findsOneWidget);
      expect(overlay, findsNothing);
    });

    testWidgets('配置図でも同じ区画を示し、そのままタップできる', (tester) async {
      await show(tester, planning(doctrineOnly));
      await press(tester, avatar);
      await press(tester, key('turn-toggle-map'));
      final marked = tester.getCenter(staticFrame);
      final cell = tester.getCenter(key('turn-map-plot-11'));
      expect((marked - cell).distance, lessThan(1));
      await tester.tapAt(marked);
      await settle(tester);
      expect(
        find.descendant(
          of: key('turn-panel-plot'),
          matching: find.text('区画12'),
        ),
        findsOneWidget,
      );
      // Beside the panel, the guide moves into it and leaves the map free.
      expect(inlineCard, findsOneWidget);
      await press(tester, key('turn-popout-close'));
      expect(bubble, findsOneWidget);
      expect(inlineCard, findsNothing);
    });

    testWidgets('建設しないことを選ぶと、25ターン目も確定できる', (tester) async {
      final controller = await show(tester, planning(doctrineOnly));
      await press(tester, key('turn-confirm'));
      await press(tester, find.byKey(TurnCoachKeys.skipBuild));
      expect(find.text('ガイド 3/3'), findsOneWidget);
      expect(attentionBadge, findsNothing);
      await press(tester, key('turn-confirm'));
      expect(controller.state!.turn, 25, reason: '建設しない確定は、もう一度確かめる');
      await press(tester, key('turn-forecast-confirm'));
      expect(controller.state!.turn, 26);
    });

    testWidgets('閉じる・表示しない・再開を選べて、設定は保存される', (tester) async {
      String? stored;
      final hud = TurnHudPreferencesController(
        readRaw: () async => stored,
        writeRaw: (value) async => stored = value,
      );
      addTearDown(hud.dispose);
      await show(tester, planning(doctrineOnly), hud: hud);
      await press(tester, avatar);
      expect(bubble, findsOneWidget);
      await press(tester, find.byKey(TurnCoachKeys.closeBubble));
      expect(bubble, findsNothing);
      expect(overlay, findsNothing);
      await press(tester, avatar);
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await settle(tester);
      expect(bubble, findsNothing);
      await press(tester, avatar);
      await press(tester, avatar);
      expect(bubble, findsNothing);
      expect(hud.coachTutorialDismissed, isFalse, reason: '閉じるだけでは残す');

      await press(tester, avatar);
      await press(tester, find.byKey(TurnCoachKeys.toggleTips));
      await press(tester, find.byKey(TurnCoachKeys.dismissTutorial));
      expect(bubble, findsNothing);
      expect(attentionBadge, findsNothing);
      final restored = TurnHudPreferencesController(
        readRaw: () async => stored,
      );
      addTearDown(restored.dispose);
      await restored.initialize();
      expect(restored.coachTutorialDismissed, isTrue);

      await press(tester, avatar);
      await press(tester, find.byKey(TurnCoachKeys.toggleTips));
      await press(tester, find.byKey(TurnCoachKeys.resumeTutorial));
      expect(find.text('ガイド 2/3'), findsOneWidget);
      expect(attentionBadge, findsOneWidget);

      await press(tester, key('turn-hud-settings-button'));
      final toggle = find.byKey(TurnCoachKeys.settingsCoachToggle);
      expect(
        find.ancestor(of: toggle, matching: key('turn-settings-popover')),
        findsOneWidget,
      );
      await press(tester, toggle);
      expect(hud.coachTutorialDismissed, isTrue);
      expect(bubble, findsNothing);
      await press(tester, toggle);
      expect(hud.coachTutorialDismissed, isFalse);
      expect(bubble, findsOneWidget);
    });

    testWidgets('表示しない設定では、導入の後も吹き出しを開かない', (tester) async {
      final hud = TurnHudPreferencesController.inMemory(
        const TurnHudPreferences(coachTutorialDismissed: true),
      );
      addTearDown(hud.dispose);
      await show(tester, newWorld(), hud: hud);
      await press(tester, key('turn-opening-finish'));
      expect(bubble, findsNothing);
      expect(overlay, findsNothing);
      expect(avatar, findsOneWidget);
      expect(attentionBadge, findsOneWidget, reason: '必須の選択は残る');
    });

    testWidgets('パネルで場所がないときは、ルナのタップでパネルを閉じて見せる', (tester) async {
      await show(tester, planning());
      await press(tester, key('turn-toggle-map'));
      await press(tester, key('turn-tab-doctrine'));
      await press(tester, avatar);
      expect(key('turn-popout'), findsNothing);
      expect(bubble, findsOneWidget);
    });

    for (final (name, size, hudSize, notch) in const [
      ('標準', Size(667, 375), TurnHudSize.standard, EdgeInsets.zero),
      (
        '大と左右の切り欠き',
        Size(844, 390),
        TurnHudSize.large,
        EdgeInsets.symmetric(horizontal: 47),
      ),
      ('標準', Size(1280, 800), TurnHudSize.standard, EdgeInsets.zero),
    ]) {
      for (final side in TurnHudSide.values) {
        for (final map in [false, true]) {
          final title = '$size $name ${side.name}${map ? '・配置図' : ''}';
          testWidgets('$title: 導入の直後も「!」の後も、必ず案内が見える', (tester) async {
            final hud = TurnHudPreferencesController.inMemory(
              TurnHudPreferences(size: hudSize, side: side),
            );
            addTearDown(hud.dispose);
            Future<TurnGameController> open(TurnGameState state) async {
              await tester.pumpWidget(const SizedBox.shrink());
              return show(tester, state, size: size, notch: notch, hud: hud);
            }

            final small = size.width < 900;
            await open(newWorld());
            await press(tester, key('turn-opening-finish'));
            if (map) await press(tester, key('turn-toggle-map'));
            expect(find.text('ガイド 1/3').hitTestable(), findsOneWidget);
            expect(inlineCard, small || map ? findsOneWidget : findsNothing);
            await press(tester, find.byKey(TurnCoachKeys.closeBubble));
            expect(bubble, findsNothing);
            expect(key('turn-popout'), findsOneWidget, reason: '案内だけを閉じる');

            // Even when the panel is scrolled down, the Tips come into sight.
            await tester.drag(
              key('turn-panel-doctrine'),
              const Offset(0, -400),
            );
            await settle(tester);
            await press(tester, key('turn-confirm'));
            expectTips(tester, '地区の並べ方の条件', reason: title);

            final controller = await open(compactTurn);
            if (map) await press(tester, key('turn-toggle-map'));
            await press(tester, key('turn-confirm'));
            expect(controller.state!.turn, 29);
            expectTips(tester, '中心の区画と、そのとなりの区画', reason: title);
            expect(staticFrame, findsOneWidget);
            await press(tester, key('turn-set-center'));
            expect(controller.state!.plan.compactCenter, isNotNull);
          });
        }
      }
    }

    testWidgets('パネル内の案内からも、表示しない設定を選べる', (tester) async {
      final hud = TurnHudPreferencesController.inMemory();
      addTearDown(hud.dispose);
      await show(tester, planning(), size: const Size(667, 375), hud: hud);
      await press(tester, key('turn-confirm'));
      expect(inlineCard, findsOneWidget);
      await press(tester, find.byKey(TurnCoachKeys.dismissTutorial));
      expect(hud.coachTutorialDismissed, isTrue);
      expect(bubble, findsNothing);
      expect(key('turn-popout'), findsOneWidget);
    });

    testWidgets('矢印は、どの手順でもHUDのどの部品にも重ならない', (tester) async {
      var arrows = 0;
      for (final size in sizes) {
        for (final hudSize in TurnHudSize.values) {
          for (final side in TurnHudSide.values) {
            for (final state in [
              planning(),
              planning(doctrineOnly),
              planning(recordedRoute.first),
              compactTurn,
            ]) {
              final hud = TurnHudPreferencesController.inMemory(
                TurnHudPreferences(size: hudSize, side: side),
              );
              await show(tester, state, size: size, hud: hud);
              final dial = state.plan == recordedRoute.first;
              final reason =
                  '$size ${hudSize.name} ${side.name} '
                  '${state.turn} ${state.plan.doctrineId?.name} dial:$dial';
              await press(tester, avatar);
              expect(staticFrame, findsOneWidget, reason: reason);
              if (dial) expect(find.text('ガイド 3/3'), findsOneWidget);
              if (expectPointerClear(tester, reason)) arrows++;
              if (!dial) {
                await press(tester, key('turn-confirm'));
                if (expectPointerClear(tester, '$reason !')) arrows++;
              }
              await tester.pumpWidget(const SizedBox.shrink());
              hud.dispose();
            }
          }
        }
      }
      expect(arrows, greaterThan(0));
    });

    testWidgets('空き区画が見えない間は印を出さず、地図を動かすよう案内する', (tester) async {
      final semantics = tester.ensureSemantics();
      // One corner is built up; close to it, no empty plot is in sight.
      const built = [0, 1, 2, 3, 5, 6, 7, 8, 10, 11, 12, 13, 15, 16];
      final state = withCity(
        planning(),
        districts: all(built, residence),
      ).copyWith(plan: doctrineOnly);
      await show(tester, state, size: const Size(667, 375));
      await press(tester, avatar);
      expect(staticFrame, findsOneWidget);
      // The chip names the place; only the reader hears about the mark.
      void expectGuide(String message, String chip, {required bool marked}) {
        for (final text in [message, chip]) {
          expect(
            find.descendant(of: bubble, matching: find.text(text)),
            findsOneWidget,
            reason: text,
          );
        }
        final spoken = find.semantics.byLabel(RegExp('^$message'));
        expect(spoken, findsOne);
        expect(
          spoken.evaluate().single.label,
          marked
              ? contains('印の場所：地図の空いている区画')
              : allOf(contains(chip), isNot(contains('印の'))),
        );
      }

      expectGuide('区画をタップして建設！', '地図', marked: true);
      Future<void> bring(int plot) async {
        for (var i = 0; i < 4; i++) {
          const middle = Offset(400, 130);
          await tester.dragFrom(middle, middle - plotCenter(tester, plot));
          await settle(tester);
        }
      }

      for (var i = 0; i < 6; i++) {
        await press(tester, key('turn-camera-zoom-in'));
      }
      await bring(0);
      expect(staticFrame, findsNothing);
      expectGuide('地図を動かして空地を探そう！', '空地', marked: false);
      await bring(24);
      expect(
        resolveSuggestedPlots(state).any(
          (plot) =>
              (plotCenter(tester, plot) - tester.getCenter(staticFrame))
                  .distance <
              1,
        ),
        isTrue,
      );
      expectGuide('区画をタップして建設！', '地図', marked: true);
      semantics.dispose();
    });

    testWidgets('小さい画面と文字2倍でも、Tipsのボタンに届いてはみ出さない', (tester) async {
      for (final size in sizes) {
        for (final side in TurnHudSide.values) {
          final hud = TurnHudPreferencesController.inMemory(
            TurnHudPreferences(side: side),
          );
          addTearDown(hud.dispose);
          await show(
            tester,
            planning(doctrineOnly),
            size: size,
            scale: 2,
            hud: hud,
          );
          await press(tester, key('turn-confirm'));
          expect(tester.takeException(), isNull, reason: '$size ${side.name}');
          expect(bubble, findsOneWidget, reason: '$size ${side.name}');
          expect(tips, findsOneWidget);
          for (final name in [
            TurnCoachKeys.closeBubble,
            TurnCoachKeys.toggleTips,
            TurnCoachKeys.skipBuild,
            TurnCoachKeys.openAdvisor,
            TurnCoachKeys.dismissTutorial,
          ]) {
            await tester.ensureVisible(find.byKey(name));
            await tester.pump();
            expect(
              find.byKey(name).hitTestable(),
              findsOneWidget,
              reason: '$size ${side.name} $name',
            );
            expect(
              tester.getSize(find.byKey(name)).shortestSide,
              greaterThanOrEqualTo(44),
            );
          }
          await tester.pumpWidget(const SizedBox.shrink());
        }
      }
    });
  });

  group('強調表示の動き', () {
    testWidgets('視差効果を減らす設定では、動かない二重の枠と矢印になる', (tester) async {
      await show(tester, planning(doctrineOnly));
      await press(tester, avatar);
      expect(staticFrame, findsOneWidget);
      expect(frame, findsNothing);
      expect(find.byKey(TurnCoachKeys.coachPointer), findsOneWidget);
      // The ink of the tap itself fades first.
      await tester.pump(const Duration(seconds: 1));
      await tester.pump();
      for (var i = 0; i < 100; i++) {
        await tester.pump(const Duration(milliseconds: 100));
        expect(tester.hasRunningAnimations, isFalse);
      }
      expect(
        tester
            .widgetList<IgnorePointer>(
              find.ancestor(
                of: staticFrame,
                matching: find.byType(IgnorePointer),
              ),
            )
            .any((widget) => widget.key == TurnCoachKeys.coachOverlay),
        isTrue,
      );
    });

    /// The overlay alone, so that no other animation is counted.
    Future<ValueNotifier<int>> showOverlay(
      WidgetTester tester, {
      required ValueNotifier<bool> covered,
    }) async {
      final stackKey = GlobalKey(), dialKey = GlobalKey();
      final refresh = ValueNotifier(0), token = ValueNotifier(0);
      addTearDown(refresh.dispose);
      addTearDown(token.dispose);
      final unused = List.generate(3, (_) => GlobalKey());
      await tester.pumpWidget(
        MaterialApp(
          home: ListenableBuilder(
            listenable: Listenable.merge([covered, token]),
            builder: (context, _) => Stack(
              key: stackKey,
              fit: StackFit.expand,
              children: [
                Positioned(
                  right: 20,
                  bottom: 20,
                  child: SizedBox.square(key: dialKey, dimension: 60),
                ),
                TurnCoachHighlightOverlay(
                  target: TurnCoachTarget.confirmDial,
                  suggestedPlots: const [],
                  layout: TurnHudLayout(
                    viewport: const Size(800, 600),
                    padding: EdgeInsets.zero,
                    textScaler: TextScaler.noScaling,
                    size: TurnHudSize.standard,
                    side: TurnHudSide.left,
                  ),
                  camera: CitySceneController(),
                  popoutOpen: false,
                  showMap: false,
                  radialOpen: false,
                  covered: covered.value,
                  pulseToken: token.value,
                  refresh: refresh,
                  stackKey: stackKey,
                  railKey: unused[0],
                  popoutKey: unused[1],
                  mapKey: unused[2],
                  confirmDialKey: dialKey,
                ),
              ],
            ),
          ),
        ),
      );
      await tester.pump();
      return token;
    }

    Future<void> rest(WidgetTester tester) async {
      await tester.pump(const Duration(milliseconds: 430));
      await tester.pump();
      await tester.pump();
      expect(tester.hasRunningAnimations, isFalse);
    }

    testWidgets('短く1回動いて止まり、4秒ごとに繰り返す', (tester) async {
      final covered = ValueNotifier(false);
      addTearDown(covered.dispose);
      final token = await showOverlay(tester, covered: covered);
      expect(frame, findsOneWidget);
      expect(staticFrame, findsNothing);
      expect(tester.hasRunningAnimations, isTrue);
      await rest(tester);
      await tester.pump(const Duration(seconds: 3));
      expect(tester.hasRunningAnimations, isFalse);
      await tester.pump(const Duration(seconds: 1));
      expect(tester.hasRunningAnimations, isTrue);
      await rest(tester);
      token.value++;
      await tester.pump();
      expect(tester.hasRunningAnimations, isTrue);
      await rest(tester);
    });

    testWidgets('覆われている間と背面では止まり、戻ると再開する', (tester) async {
      final covered = ValueNotifier(false);
      addTearDown(covered.dispose);
      await showOverlay(tester, covered: covered);
      covered.value = true;
      await tester.pump();
      expect(overlay, findsNothing);
      await tester.pump(const Duration(seconds: 9));
      expect(tester.hasRunningAnimations, isFalse);
      covered.value = false;
      await tester.pump();
      await tester.pump();
      expect(frame, findsOneWidget);
      expect(tester.hasRunningAnimations, isTrue);
      await rest(tester);

      final binding = tester.binding;
      addTearDown(
        () => binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed),
      );
      binding.handleAppLifecycleStateChanged(AppLifecycleState.inactive);
      await tester.pump(const Duration(seconds: 9));
      expect(tester.hasRunningAnimations, isFalse);
      binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
      await tester.pump();
      expect(tester.hasRunningAnimations, isTrue);
      // Removed in the middle of a pulse; a leaked timer would fail the test.
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump(const Duration(seconds: 5));
      expect(tester.takeException(), isNull);
    });

    for (final still in [false, true]) {
      testWidgets('ドラッグとピンチの途中でも枠が区画に付いていく（視差低減:$still）', (tester) async {
        await show(tester, planning(doctrineOnly), still: still);
        for (var i = 0; i < 3; i++) {
          await press(tester, key('turn-camera-zoom-in'));
        }
        await press(tester, avatar);
        // The pulse is over and the next one is seconds away.
        await tester.pump(const Duration(milliseconds: 500));
        await tester.pump();
        final mark = still ? staticFrame : frame;
        void expectFollowed(String reason) => expect(
          resolveSuggestedPlots(newWorld()).any(
            (plot) =>
                (plotCenter(tester, plot) - tester.getCenter(mark)).distance <
                1,
          ),
          isTrue,
          reason: reason,
        );
        expectFollowed('動かす前');
        final before = tester.getCenter(mark);
        final first = await tester.startGesture(const Offset(700, 300));
        for (var i = 0; i < 5; i++) {
          await first.moveBy(const Offset(12, 8));
          await settle(tester);
          expectFollowed('ドラッグ$i');
        }
        expect((tester.getCenter(mark) - before).distance, greaterThan(20));
        final second = await tester.startGesture(const Offset(500, 420));
        for (var i = 0; i < 5; i++) {
          await second.moveBy(const Offset(-14, 6));
          await settle(tester);
          expectFollowed('ピンチ$i');
        }
        await first.up();
        await second.up();
        await settle(tester);
        expectFollowed('離した後');
        await tester.pumpWidget(const SizedBox.shrink());
      });
    }

    testWidgets('カメラのメニューを開いている間は動かず、報告や予測の間は立ち絵も止める', (tester) async {
      await show(tester, planning(recordedRoute.first), still: false);
      await press(tester, avatar);
      bool portraitMoves() => TickerMode.valuesOf(
        tester.element(
          find.descendant(
            of: bubble,
            matching: find.byType(MinaPortrait, skipOffstage: false),
          ),
        ),
      ).enabled;
      expect(portraitMoves(), isTrue);
      await press(tester, key('turn-forecast'));
      expect(portraitMoves(), isFalse);
      await press(tester, key('turn-forecast-close'));
      expect(portraitMoves(), isTrue);
      await press(tester, key('turn-camera-menu'));
      await tester.pump(const Duration(seconds: 1));
      await tester.pump();
      for (var i = 0; i < 50; i++) {
        await tester.pump(const Duration(milliseconds: 100));
        expect(tester.hasRunningAnimations, isFalse);
      }
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump(const Duration(seconds: 5));
    });

    testWidgets('街の画面でも、動いた後は止まる', (tester) async {
      await show(tester, planning(doctrineOnly), still: false);
      await press(tester, avatar);
      expect(frame, findsOneWidget);
      await tester.pumpAndSettle();
      expect(tester.hasRunningAnimations, isFalse);
      final before = tester.getCenter(frame);
      await press(tester, key('turn-camera-zoom-in'));
      await tester.pumpAndSettle();
      expect(
        (tester.getCenter(frame) - plotCenter(tester, 11)).distance,
        lessThan(1),
        reason: '地図を動かしても区画に付いていく',
      );
      expect(tester.getCenter(frame), isNot(before));
      await tester.pumpWidget(const SizedBox.shrink());
      await tester.pump(const Duration(seconds: 5));
      expect(tester.takeException(), isNull);
    });
  });

  testWidgets('答えるまで進めない案内の間は、ルナへ操作も読み上げも届かない', (tester) async {
    final semantics = tester.ensureSemantics();
    final luna = RegExp('^操作ガイドのルナ');
    for (final (state, button) in [
      (newWorld(), 'turn-opening-finish'),
      (playRoute(1).copyWith(openingSeen: true), 'turn-report-acknowledge'),
      (planning(), 'turn-recovery-close'),
    ]) {
      await show(
        tester,
        state,
        saves: button == 'turn-recovery-close'
            ? _RecoveredRepository(state.toJson())
            : null,
      );
      expect(avatar.hitTestable(), findsNothing, reason: button);
      expect(find.semantics.byLabel(luna), findsNothing, reason: button);
      expect(
        tester
            .element(avatar)
            .findAncestorWidgetOfExactType<ExcludeFocus>()!
            .excluding,
        isTrue,
      );
      await tester.pumpWidget(const SizedBox.shrink());
    }
    await show(tester, planning(doctrineOnly));
    await press(tester, avatar);
    expect(overlay, findsOneWidget);
    expect(find.semantics.byLabel(luna), findsOneWidget);
    await press(tester, key('turn-forecast'));
    expect(avatar.hitTestable(), findsNothing);
    expect(find.semantics.byLabel(luna), findsNothing);
    expect(overlay, findsNothing);
    await press(tester, key('turn-forecast-close'));
    expect(bubble, findsOneWidget);
    expect(
      tester.getSemantics(avatar).label,
      allOf(contains('要対応が1件'), contains('吹き出しを開いています')),
    );
    semantics.dispose();
  });
}
