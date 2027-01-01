import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/application/turn/turn_game_controller.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';
import 'package:mars_terraforming/presentation/turn/turn_app.dart';
import 'package:mars_terraforming/presentation/turn/turn_coach_tutorial.dart';
import 'package:mars_terraforming/presentation/turn/turn_format.dart';
import 'package:mars_terraforming/presentation/turn/turn_hud_slots.dart';
import 'package:mars_terraforming/presentation/turn/turn_iconic_widgets.dart';
import 'package:mars_terraforming/presentation/turn/turn_panels.dart';

import 'turn_test_support.dart';

/// Keeps the turn-based screens readable at a glance (Issue #99): with every
/// `?` closed, each has few characters and no sentence. The measured numbers
/// are printed at the end, for the record in docs/game/decisions.md.

Finder key(String value) => find.byKey(Key(value));
Finder within(Finder parent, Finder child) =>
    find.descendant(of: parent, matching: child);

/// From this length on, a text counts as a sentence.
const longText = 20;

/// Icons are painted as letters from the private use areas.
final _glyphs = RegExp(
  r'[\u{E000}-\u{F8FF}\u{F0000}-\u{10FFFF}]',
  unicode: true,
);

/// Every text painted inside [area], also where it has to be scrolled to.
List<String> visibleTexts(WidgetTester tester, Finder area) => [
  for (final text in tester.widgetList<RichText>(
    within(area, find.byType(RichText)),
  ))
    text.text
        .toPlainText(includeSemanticsLabels: false)
        .replaceAll(_glyphs, ''),
].where((text) => text.isNotEmpty).toList();

final _measured = <String, int>{};
final _bubbles = <String>{};

/// Counts the texts of one closed screen and holds it to its limit.
void expectMinimal(
  WidgetTester tester,
  String screen,
  Finder area, {
  required int limit,
}) {
  expect(area, findsOneWidget, reason: screen);
  final texts = visibleTexts(tester, area);
  expect(texts, isNotEmpty, reason: screen);
  final count = texts.fold(0, (sum, text) => sum + text.runes.length);
  _measured[screen] = count;
  expect(
    texts.where((text) => text.runes.length >= longText),
    isEmpty,
    reason: '$screen: $longText字以上の文',
  );
  expect(count, lessThanOrEqualTo(limit), reason: '$screen: $texts');
  expect(tester.takeException(), isNull, reason: screen);
}

Future<TurnGameController> show(
  WidgetTester tester,
  TurnGameState state,
) async {
  tester.view
    ..devicePixelRatio = 1
    ..physicalSize = const Size(1280, 800);
  tester.platformDispatcher.accessibilityFeaturesTestValue =
      const FakeAccessibilityFeatures(disableAnimations: true);
  addTearDown(tester.view.reset);
  addTearDown(tester.platformDispatcher.clearAllTestValues);
  // Another state needs another screen, not an update of the last one.
  await tester.pumpWidget(const SizedBox.shrink());
  final controller = TurnGameController(MemoryRepository(state.toJson()));
  addTearDown(controller.dispose);
  await controller.initialize();
  await tester.pumpWidget(TurnApp(controller: controller, renderScene: false));
  await tester.pump();
  await tester.pump();
  return controller;
}

Future<void> tap(WidgetTester tester, Finder finder) async {
  await tester.ensureVisible(finder);
  await tester.pump();
  await tester.tap(finder);
  await tester.pump();
  await tester.pump();
}

/// Opens the `?` of [id], finds every one of [texts] and closes it again.
Future<void> expectDetail(
  WidgetTester tester,
  String id,
  Iterable<String> texts,
) async {
  final detail = key('turn-info-detail-$id');
  expect(detail, findsNothing, reason: id);
  await tap(tester, key('turn-info-toggle-$id'));
  for (final text in texts) {
    expect(
      within(detail, find.textContaining(text)),
      findsOneWidget,
      reason: '$id: $text',
    );
  }
  await tap(tester, key('turn-info-toggle-$id'));
  expect(detail, findsNothing, reason: id);
}

/// The same for Luna's overlays, whose details join her speech.
Future<void> expectOverlayDetail(WidgetTester tester, String text) async {
  final speech = within(
    key('mission-dialogue-scroll'),
    find.textContaining(text, findRichText: true),
  );
  expect(speech, findsNothing);
  await tap(tester, key('turn-info-toggle-overlay'));
  expect(speech, findsOneWidget);
  await tap(tester, key('turn-info-toggle-overlay'));
  expect(speech, findsNothing);
}

final overlay = find.byType(TurnLunaOverlay);
final popout = key('turn-popout');

TurnGameState ready(TurnGameState state, [TurnPlan plan = TurnPlan.empty]) =>
    state.copyWith(openingSeen: true, reportAcknowledged: true, plan: plan);

/// Turn 29 of the recorded route: three candidates and one owned doctrine.
final choosing = ready(playRoute(4));

/// A building that leaves the city short of workers.
final short = ready(
  newWorld(),
  build(10, residence, doctrine: DoctrineId.greenBelt),
);

void main() {
  tearDownAll(() {
    debugPrint('既定表示の文字数（実測）');
    _measured.forEach((screen, count) => debugPrint('  $screen: $count字'));
    final bubbles = _bubbles.fold(0, (sum, name) => sum + _measured[name]!);
    debugPrint('  吹き出し${_bubbles.length}場面の合計: $bubbles字');
  });

  testWidgets('導入は一目で読め、「?」で全文を読める', (tester) async {
    await show(tester, newWorld());
    expectMinimal(tester, '導入', overlay, limit: 75);
    await expectOverlayDetail(tester, '1ターンに建てられる地区は1つです');
  });

  testWidgets('ドクトリンは六角図と記号で示し、「?」では選ばれない', (tester) async {
    final controller = await show(tester, choosing);
    await tap(tester, key('turn-tab-doctrine'));
    expectMinimal(tester, 'ドクトリン（3候補＋採用中）', popout, limit: 190);
    final candidates = TurnResolver.doctrineCandidates(choosing);
    expect(candidates, hasLength(3));
    expect(choosing.city.doctrines, hasLength(1));
    for (final selected in [null, candidates.first]) {
      if (selected != null) {
        // The `?` of another candidate must not take over the choice either.
        await tester.ensureVisible(key('turn-doctrine-${selected.name}'));
        await tester.pump();
        await tester.tapAt(
          tester.getTopLeft(key('turn-doctrine-${selected.name}')) +
              const Offset(22, 24),
        );
        await tester.pump();
        await tester.pump();
      }
      expect(controller.state!.plan.doctrineId, selected);
      for (final id in candidates) {
        expect(
          within(
            key('turn-doctrine-${id.name}'),
            find.byWidgetPredicate(
              (widget) => widget is DoctrineHexDiagram && widget.doctrine == id,
            ),
          ),
          findsOneWidget,
          reason: id.name,
        );
        await expectDetail(tester, 'doctrine-${id.name}', [
          doctrineCondition(id),
          doctrineBonusText(id),
        ]);
        final calm = find.widgetWithText(TurnTagChip, '消費控えめ');
        final card = key('turn-doctrine-${id.name}');
        expect(
          within(card, calm),
          id == DoctrineId.zoning ? findsOneWidget : findsNothing,
        );
        if (id == DoctrineId.zoning) {
          expect(
            within(calm, find.byIcon(Icons.trending_down_rounded)),
            findsOneWidget,
            reason: '電力だけの話に見せない',
          );
        }
        expect(controller.state!.plan.doctrineId, selected, reason: id.name);
      }
    }
    final owned = choosing.city.doctrines.single.id;
    await expectDetail(tester, 'owned-${owned.name}', [
      doctrineCondition(owned),
      doctrineBonusText(owned),
    ]);
  });

  testWidgets('7種のどの候補が並んでも、ドクトリンの文字数は上限に収まる', (tester) async {
    final seen = <DoctrineId>{};
    for (var i = 0; seen.length < DoctrineId.values.length; i++) {
      expect(i, lessThan(50));
      final state = ready(
        TurnGameState.initial(worldId: 'world', seed: 'seed-$i'),
      );
      final candidates = TurnResolver.doctrineCandidates(state);
      if (seen.containsAll(candidates)) continue;
      seen.addAll(candidates);
      await show(tester, state);
      await tap(tester, key('turn-tab-doctrine'));
      expectMinimal(
        tester,
        'ドクトリン（${candidates.map(doctrineName).join('・')}）',
        popout,
        limit: 190,
      );
      expect(
        within(popout, find.byType(DoctrineHexDiagram)),
        findsNWidgets(candidates.length),
      );
    }
  });

  testWidgets('建設は5候補を記号と数値で比べ、「?」で基本の値を読める', (tester) async {
    // The selected plot has a mine; the plan is for another one. The figures
    // grow with what is short or owned, so the fullest panels have limits of
    // their own.
    for (final (screen, state, limit) in [
      ('建設（計画中＋5候補）', ready(playRoute(2), recordedRoute[2]), 240),
      ('建設（同・採用3件）', ready(playRoute(10), recordedRoute[10]), 280),
      ('建設（同・働き手と電力が不足）', short, 350),
    ]) {
      final controller = await show(tester, state);
      await tap(tester, key('turn-tab-plot'));
      expect(key('turn-remove-construction'), findsOneWidget);
      expectMinimal(tester, screen, popout, limit: limit);
      expect(find.textContaining('矢印は、今回建てない場合'), findsNothing);
      final plan = controller.state!.plan;
      final terrain = arcadia.terrainAt(12);
      for (final type in TurnDistrictType.values) {
        final definition = TurnGameContent.districts[type]!;
        final preview = TurnResolver.forecast(
          state,
          TurnPlan(
            construction: TurnConstruction(plotIndex: 12, type: type),
            doctrineId: plan.doctrineId,
          ),
        );
        await expectDetail(
          tester,
          'build-${type.name}',
          preview.after == null
              ? [issueText(preview.issue!)]
              : [
                  '基本の生産：${baseOutputText(type, definition.outputOn(terrain))}',
                  '基本の維持：${upkeepText(definition)}',
                ],
        );
        expect(controller.state!.plan, plan, reason: '「?」では計画が変わらない');
      }
      await expectDetail(tester, 'build-legend', ['今回建てない場合']);
    }
  });

  testWidgets('収支・予測・ステータス詳細は数値だけを並べ、「?」で内訳と目標を読める', (tester) async {
    for (final (name, state) in [('不足', short), ('安定', ready(playRoute(2)))]) {
      final ledger = TurnResolver.forecast(state, state.plan).report!.ledger;
      await show(tester, state);
      await tap(tester, key('turn-tab-balance'));
      expectMinimal(tester, '収支（$name）', popout, limit: 190);
      await expectDetail(tester, 'balance-now', ledgerDetailLines(ledger));
      await expectDetail(tester, 'balance-goal', [goalText]);

      await tap(tester, key('turn-forecast'));
      final dialog = find.byType(TurnForecastDialog);
      expectMinimal(tester, '予測（$name）', dialog, limit: 190);
      await expectDetail(tester, 'forecast', ['周囲への影響']);
      await expectDetail(tester, 'forecast-now', ledgerDetailLines(ledger));
      expect(within(dialog, find.textContaining(goalText)), findsNothing);
      await tap(tester, within(dialog, key('turn-info-toggle-balance-goal')));
      expect(within(dialog, find.textContaining(goalText)), findsOneWidget);
      await tap(tester, key('turn-forecast-close'));

      await tap(tester, key('turn-status-expand-toggle'));
      expectMinimal(
        tester,
        'ステータス詳細（$name）',
        key('turn-status-detail'),
        limit: 120,
      );
      await expectDetail(tester, 'status-detail', [
        goalText,
        '水 備蓄',
        for (final shortage in ledger.shortages) shortageText(shortage),
      ]);
    }
  });

  testWidgets('報告・結果・助言は掛け声と記号で伝え、「?」で全文を読める', (tester) async {
    final reported = playRoute(1).copyWith(openingSeen: true);
    await show(tester, reported);
    expect(reported.report!.ledger.shortages, isNotEmpty);
    expectMinimal(tester, '報告（不足あり）', overlay, limit: 110);
    await expectOverlayDetail(
      tester,
      reportText(reported.report!, goalFirstMet: false),
    );

    // The goal is first met on turn 32.
    final met = playRoute(8).copyWith(openingSeen: true);
    expect(met.goalFirstMetTurn, met.report!.turn);
    await show(tester, met);
    expectMinimal(tester, '報告（初達成）', overlay, limit: 110);
    await expectOverlayDetail(
      tester,
      reportText(met.report!, goalFirstMet: true),
    );

    final ended = ready(playRoute(16));
    await show(tester, ended);
    expectMinimal(tester, '結果', overlay, limit: 110);
    await expectOverlayDetail(
      tester,
      resultText(
        ended,
        TurnResolver.goalGaps(
          scenario: ended.scenario,
          residents: ended.city.residents,
          outlook: TurnResolver.outlook(ended.city),
        ),
      ),
    );

    final state = ready(playRoute(1));
    await show(tester, state);
    await tap(tester, key('turn-hud-luna-badge'));
    expectMinimal(tester, '助言', overlay, limit: 110);
    final forecast = TurnResolver.forecast(state, state.plan);
    await expectOverlayDetail(
      tester,
      advisorText(state, forecast, forecast.report!.ledger),
    );
  });

  test('ルナの掛け声は、14状態のどれでも18字以内に収まる', () {
    TurnCoachGuide guide(
      TurnGameState state, {
      TurnHudPopout popout = TurnHudPopout.none,
      bool radial = true,
      bool plotInSight = true,
    }) {
      final forecast = TurnResolver.forecast(state, state.plan);
      return buildTurnCoachGuide(
        state: state,
        issue: forecast.issue,
        ledger: forecast.report?.ledger ?? TurnResolver.outlook(state.city),
        popout: popout,
        radialMenuEnabled: radial,
        tutorialDismissed: false,
        skipFirstBuildPrompt: false,
        plotInSight: plotInSight,
      );
    }

    const doctrine = TurnHudPopout.doctrine;
    final center = ready(
      playRoute(4),
      const TurnPlan(doctrineId: DoctrineId.compactCore),
    );
    final building = ready(
      newWorld(),
      const TurnPlan(doctrineId: DoctrineId.greenBelt),
    );
    final guides = {
      '未読の報告': guide(playRoute(1).copyWith(openingSeen: true)),
      '方針': guide(ready(newWorld())),
      '方針・パネル': guide(ready(newWorld()), popout: doctrine),
      '中心': guide(center),
      '中心・パネル': guide(center, popout: doctrine),
      '最初の建設': guide(building),
      '最初の建設・パネル': guide(building, popout: TurnHudPopout.plot),
      '最初の建設・ラジアルOFF': guide(building, radial: false),
      '最初の建設・空地が視界外': guide(building, plotInSight: false),
      '最初の確定': guide(short),
      '不足': guide(ready(playRoute(9), build(19, residence))),
      '目標達成': guide(ready(playRoute(9))),
      '安定': guide(ready(playRoute(2))),
      '終了': guide(ready(playRoute(16))),
    };
    expect(guides, hasLength(14));
    expect(guides['未読の報告']!.topAttention!.kind, TurnAttentionKind.unreadReport);
    // Every state is a case of its own, not another one by mistake.
    expect({
      for (final guide in guides.values) guide.message,
    }, hasLength(guides.length));
    final messages = {
      for (final MapEntry(:key, :value) in guides.entries) key: value.message,
      for (final kind in TurnShortageKind.values)
        '不足・${kind.name}': shortShortageHeadline(kind),
    };
    for (final MapEntry(key: name, value: message) in messages.entries) {
      expect(message, isNotEmpty, reason: name);
      expect(message.runes.length, lessThanOrEqualTo(18), reason: name);
    }
  });

  group('ルナの吹き出しは18字までの掛け声と短い札にし、「?」で詳しく話す', () {
    final steps = <String, (TurnGameState, List<String>)>{
      '方針': (ready(newWorld()), const []),
      '方針・パネル': (ready(newWorld()), const ['turn-tab-doctrine']),
      '中心': (
        ready(playRoute(4), const TurnPlan(doctrineId: DoctrineId.compactCore)),
        const [],
      ),
      '中心・パネル': (
        ready(playRoute(4), const TurnPlan(doctrineId: DoctrineId.compactCore)),
        const ['turn-tab-doctrine'],
      ),
      '最初の建設': (
        ready(newWorld(), const TurnPlan(doctrineId: DoctrineId.greenBelt)),
        const [],
      ),
      '最初の建設・パネル': (
        ready(newWorld(), const TurnPlan(doctrineId: DoctrineId.greenBelt)),
        const ['turn-tab-plot'],
      ),
      '最初の確定': (short, const []),
      // Giving up a power plant leaves the districts without enough power.
      '不足': (
        ready(playRoute(9), build(19, residence)),
        const ['turn-hud-luna-badge', 'turn-luna-advisor-guide'],
      ),
      '目標達成': (
        ready(playRoute(9)),
        const ['turn-hud-luna-badge', 'turn-luna-advisor-guide'],
      ),
      '安定': (
        ready(playRoute(2)),
        const ['turn-hud-luna-badge', 'turn-luna-advisor-guide'],
      ),
    };
    for (final MapEntry(key: name, value: (state, path)) in steps.entries) {
      testWidgets(name, (tester) async {
        await show(tester, state);
        for (final button in path) {
          await tap(tester, key(button));
        }
        final bubble = find.byKey(TurnCoachKeys.bubble);
        if (bubble.evaluate().isEmpty) {
          await tap(tester, find.byKey(TurnCoachKeys.avatar));
        }
        _bubbles.add('吹き出し（$name）');
        expectMinimal(tester, '吹き出し（$name）', bubble, limit: 40);
        final guide = tester
            .widget<TurnLunaCoachDock>(find.byType(TurnLunaCoachDock))
            .content
            .guide;
        expect(guide.message.runes.length, lessThanOrEqualTo(18));
        expect(within(bubble, find.text(guide.message)), findsOneWidget);
        expect(guide.tips, isNotEmpty);
        final tips = find.byKey(TurnCoachKeys.tips);
        expect(tips, findsNothing);
        await tap(tester, find.byKey(TurnCoachKeys.toggleTips));
        for (final tip in guide.tips) {
          expect(
            within(tips, find.textContaining(tip)),
            findsOneWidget,
            reason: tip,
          );
        }
        await tap(tester, find.byKey(TurnCoachKeys.toggleTips));
        expect(tips, findsNothing);
      });
    }
  });
}
