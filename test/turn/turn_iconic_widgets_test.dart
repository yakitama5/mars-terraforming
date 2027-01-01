import 'dart:ui' as ui;

import 'package:flutter/material.dart';
import 'package:flutter/rendering.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/presentation/mission_adviser.dart';
import 'package:mars_terraforming/presentation/turn/turn_format.dart';
import 'package:mars_terraforming/presentation/turn/turn_hud_theme.dart';
import 'package:mars_terraforming/presentation/turn/turn_hud_slots.dart';
import 'package:mars_terraforming/presentation/turn/turn_iconic_widgets.dart';
import 'package:mars_terraforming/presentation/turn/turn_panels.dart';
import 'package:mars_terraforming/presentation/turn/turn_popout_panel.dart';
import 'package:mars_terraforming/presentation/turn/turn_top_status_strip.dart';

import 'turn_test_support.dart';

void main() {
  Future<void> show(
    WidgetTester tester,
    Widget child, {
    double width = 320,
    double scale = 1,
  }) => tester.pumpWidget(
    MaterialApp(
      theme: buildTurnTheme(),
      home: MediaQuery(
        data: MediaQueryData(textScaler: TextScaler.linear(scale)),
        child: Scaffold(
          body: Align(
            alignment: Alignment.topLeft,
            child: SizedBox(width: width, child: child),
          ),
        ),
      ),
    ),
  );

  String label(WidgetTester tester, Type type) =>
      tester.getSemantics(find.byType(type)).label;

  group('ドクトリンの配置図', () {
    for (final id in DoctrineId.values) {
      testWidgets('${doctrineName(id)}をどの大きさでも描く', (tester) async {
        for (final size in [36.0, 44.0, 48.0, 52.0]) {
          for (final selected in [false, true]) {
            await show(
              tester,
              Align(
                alignment: Alignment.topLeft,
                child: DoctrineHexDiagram(
                  doctrine: id,
                  size: size,
                  selected: selected,
                ),
              ),
              scale: 2,
            );
            final diagram = find.byKey(Key('doctrine-hex-${id.name}'));
            expect(tester.getSize(diagram), Size.square(size));
            expect(
              find.descendant(of: diagram, matching: find.byType(CustomPaint)),
              findsOneWidget,
            );
            expect(tester.takeException(), isNull);
          }
        }
      });
    }

    testWidgets('単体では名前と条件を読み上げ、カードの中では黙る', (tester) async {
      final semantics = tester.ensureSemantics();
      for (final id in DoctrineId.values) {
        final text = '${doctrineName(id)}の配置図、${doctrineCondition(id)}';
        await show(
          tester,
          DoctrineHexDiagram(doctrine: id, excludeSemantics: false),
        );
        expect(find.semantics.byLabel(text), findsOneWidget);
        await show(tester, DoctrineHexDiagram(doctrine: id));
        expect(find.semantics.byLabel(text), findsNothing);
      }
      semantics.dispose();
    });

    testWidgets('色をなくしても、48ピクセルの7種は互いに見分けられる', (tester) async {
      const size = 48;
      final images = <DoctrineId, List<int>>{};
      for (final id in DoctrineId.values) {
        final boundary = GlobalKey();
        await show(
          tester,
          Align(
            alignment: Alignment.topLeft,
            child: RepaintBoundary(
              key: boundary,
              child: DoctrineHexDiagram(doctrine: id),
            ),
          ),
        );
        final render =
            boundary.currentContext!.findRenderObject()!
                as RenderRepaintBoundary;
        final bytes = await tester.runAsync(() async {
          final image = await render.toImage();
          final data = await image.toByteData(
            format: ui.ImageByteFormat.rawRgba,
          );
          image.dispose();
          return data!.buffer.asUint8List();
        });
        images[id] = [
          for (var i = 0; i < size * size; i++)
            (bytes![4 * i] * 299 +
                    bytes[4 * i + 1] * 587 +
                    bytes[4 * i + 2] * 114) ~/
                1000,
        ];
      }
      for (final a in DoctrineId.values) {
        for (final b in DoctrineId.values.skip(a.index + 1)) {
          var different = 0;
          for (var i = 0; i < size * size; i++) {
            if ((images[a]![i] - images[b]![i]).abs() > 48) different++;
          }
          expect(
            different / (size * size),
            greaterThan(.08),
            reason: '${a.name} / ${b.name}',
          );
        }
      }
    });
  });

  group('資源チップ', () {
    testWidgets('7種の資源を別々のアイコンと名前で示す', (tester) async {
      final semantics = tester.ensureSemantics();
      for (final kind in TurnResourceKind.values) {
        await show(
          tester,
          TurnResourceChip(kind: kind, value: '4.4', subValue: '残4T'),
        );
        expect(find.byIcon(turnResourceIcon(kind)), findsOneWidget);
        expect(
          label(tester, TurnResourceChip),
          '${turnResourceName(kind)} 4.4 残4T',
        );
      }
      const values = TurnResourceKind.values;
      expect(values.map(turnResourceIcon).toSet(), hasLength(values.length));
      expect(values.map(turnResourceName).toSet(), hasLength(values.length));
      semantics.dispose();
    });

    testWidgets('前後比較は、色のほかに記号でも良し悪しを示す', (tester) async {
      final semantics = tester.ensureSemantics();
      for (final tone in HudMetricTone.values) {
        await show(
          tester,
          TurnResourceDeltaChip(
            kind: TurnResourceKind.food,
            before: '＋0.8',
            after: '−0.5',
            tone: tone,
          ),
        );
        final warning = tone == HudMetricTone.warning;
        expect(find.text('＋0.8→−0.5'), findsOneWidget);
        expect(
          find.byIcon(Icons.warning_amber_rounded),
          warning ? findsOneWidget : findsNothing,
        );
        expect(
          find.text('▲'),
          tone == HudMetricTone.positive ? findsOneWidget : findsNothing,
        );
        expect(
          find.text('▼'),
          tone == HudMetricTone.neutral ? findsOneWidget : findsNothing,
        );
        expect(
          label(tester, TurnResourceDeltaChip),
          '食料 ＋0.8 → −0.5${warning ? '、不足' : ''}',
        );
      }
      await show(
        tester,
        const TurnResourceDeltaChip(
          kind: TurnResourceKind.workers,
          before: '2.6',
          after: '2.6万',
          tone: HudMetricTone.neutral,
          showTrendMark: false,
        ),
      );
      expect(find.text('▼'), findsNothing);
      semantics.dispose();
    });

    testWidgets('不足は短く見せ、原因と影響は文で読み上げる', (tester) async {
      final semantics = tester.ensureSemantics();
      for (final kind in TurnShortageKind.values) {
        final shortage = TurnShortage(kind: kind, amount: 300, ratePpm: 910000);
        await show(tester, TurnResourceChip.shortage(shortage));
        expect(find.text(shortShortageTag(shortage)), findsOneWidget);
        expect(find.byIcon(Icons.warning_amber_rounded), findsOneWidget);
        expect(label(tester, TurnResourceChip), shortageText(shortage));
      }
      semantics.dispose();
    });

    testWidgets('狭い幅と2倍の文字でも、チップはあふれない', (tester) async {
      for (final width in [60.0, 120.0, 240.0]) {
        await show(
          tester,
          TurnResourceChipWrap(
            children: [
              for (final kind in TurnResourceKind.values) ...[
                TurnResourceChip(
                  kind: kind,
                  value: '−12.4',
                  subValue: '112.6→100.2 残8T',
                  tone: HudMetricTone.warning,
                ),
                TurnResourceDeltaChip(
                  kind: kind,
                  before: '＋12.4',
                  after: '−12.4',
                  tone: HudMetricTone.warning,
                ),
              ],
              const TurnTagChip('コンパクト ★#25', icon: Icons.auto_awesome),
            ],
          ),
          width: width,
          scale: 2,
        );
        expect(tester.takeException(), isNull, reason: '$width');
        final outer = tester.getRect(find.byType(TurnResourceChipWrap));
        for (final chip in find.byType(TurnResourceChip).evaluate()) {
          final box = chip.renderObject! as RenderBox;
          expect(box.size.width, lessThanOrEqualTo(outer.width));
        }
      }
    });
  });

  group('試作目標のゲージ', () {
    final start = newWorld();
    // Without a power plant, power runs short at once.
    final dark = withCity(
      start,
      districts: {7: residence, 11: workshop},
      residents: 12500,
    );
    final met = playRoute(16);

    Future<void> gauge(
      WidgetTester tester,
      TurnGameState state, {
      int? residents,
      double width = 320,
      double scale = 1,
      bool projected = false,
    }) => show(
      tester,
      TurnGoalGaugeChip(
        residents: residents ?? state.city.residents,
        scenario: state.scenario,
        outlook: TurnResolver.outlook(state.city),
        goalFirstMetTurn: state.goalFirstMetTurn,
        projected: projected,
      ),
      width: width,
      scale: scale,
    );
    double progress(WidgetTester tester) => tester
        .widget<LinearProgressIndicator>(find.byType(LinearProgressIndicator))
        .value!;

    testWidgets('未達・赤字・達成済みを、数値と記号と読み上げで示す', (tester) async {
      final semantics = tester.ensureSemantics();
      for (final state in [start, dark, met]) {
        await gauge(tester, state);
        final gaps = TurnResolver.goalGaps(
          scenario: state.scenario,
          residents: state.city.residents,
          outlook: TurnResolver.outlook(state.city),
        );
        expect(
          progress(tester),
          (state.city.residents / state.scenario.goalResidents).clamp(0, 1),
        );
        for (final (kind, gap) in const [
          (TurnResourceKind.water, TurnGoalGap.water),
          (TurnResourceKind.food, TurnGoalGap.food),
          (TurnResourceKind.equipment, TurnGoalGap.equipment),
          (TurnResourceKind.power, TurnGoalGap.power),
        ]) {
          final short = gaps.contains(gap);
          final mark = find.byKey(
            Key('turn-goal-${kind.name}-${short ? 'short' : 'ok'}'),
          );
          expect(
            find.descendant(
              of: mark,
              matching: find.byIcon(
                short ? Icons.priority_high_rounded : Icons.check_rounded,
              ),
            ),
            findsOneWidget,
          );
        }
        final spoken = label(tester, TurnGoalGaugeChip);
        expect(spoken, contains(goalText));
        expect(spoken, contains(formatPeople(state.city.residents)));
        for (final gap in gaps) {
          expect(spoken, contains(goalGapText(gap)));
        }
        expect(spoken.contains('ターン目に達成済み'), state.goalFirstMetTurn != null);
        expect(
          find.text('達成 ✓'),
          state.goalFirstMetTurn == null ? findsNothing : findsOneWidget,
        );
      }
      await gauge(tester, start);
      expect(find.text('3.2/25.0万'), findsOneWidget);
      semantics.dispose();
    });

    testWidgets('計画を確定した場合の達成は、見込みと示す', (tester) async {
      final ready = withCity(met);
      expect(ready.goalFirstMetTurn, isNull);
      await gauge(tester, ready, residents: 25000, projected: true);
      final gaps = TurnResolver.goalGaps(
        scenario: ready.scenario,
        residents: 25000,
        outlook: TurnResolver.outlook(ready.city),
      );
      expect(gaps, isEmpty);
      expect(find.text('達成見込 ✓'), findsOneWidget);
    });

    testWidgets('ゲージ・印・読み上げは、渡したシナリオの目標でそろう', (tester) async {
      final semantics = tester.ensureSemantics();
      const base = TurnGameContent.scenario;
      await show(
        tester,
        TurnGoalGaugeChip(
          residents: 3200,
          outlook: TurnResolver.outlook(start.city),
          scenario: ScenarioDefinition(
            id: 'small',
            version: base.version,
            cityId: base.cityId,
            firstTurn: base.firstTurn,
            lastTurn: base.lastTurn,
            districtLimit: base.districtLimit,
            doctrineTurns: base.doctrineTurns,
            goalResidents: 6400,
            initialWater: base.initialWater,
            initialFood: base.initialFood,
            initialEquipment: base.initialEquipment,
            initialResidents: base.initialResidents,
            initialDistricts: base.initialDistricts,
          ),
        ),
      );
      expect(progress(tester), .5);
      expect(find.text('3.2/6.4万'), findsOneWidget);
      expect(
        label(tester, TurnGoalGaugeChip),
        allOf(contains('住民が6.4万人に届いていません'), isNot(contains('25.0万人'))),
      );
      semantics.dispose();
    });

    testWidgets('狭い幅と2倍の文字でもあふれない', (tester) async {
      await gauge(tester, dark, width: 110, scale: 2);
      expect(tester.takeException(), isNull);
    });
  });

  group('詳細の開閉', () {
    testWidgets('「?」だけが詳細を開き、閉じた詳細は画面にも読み上げにもない', (tester) async {
      final semantics = tester.ensureSemantics();
      var expanded = false, cardTaps = 0;
      await show(
        tester,
        StatefulBuilder(
          builder: (context, setState) => InkWell(
            onTap: () => cardTaps++,
            child: Column(
              children: [
                TurnInfoToggleButton(
                  id: 'sample',
                  subject: 'ゾーニング',
                  expanded: expanded,
                  onToggle: () => setState(() => expanded = !expanded),
                ),
                TurnExpandableDetail(
                  id: 'sample',
                  expanded: expanded,
                  lines: const ['詳しい説明'],
                  child: const Text('追加の部品'),
                ),
              ],
            ),
          ),
        ),
      );
      final toggle = find.byKey(const Key('turn-info-toggle-sample'));
      final detail = find.byKey(const Key('turn-info-detail-sample'));
      final size = tester.getSize(toggle);
      expect(size.width, greaterThanOrEqualTo(hudMinTouch));
      expect(size.height, greaterThanOrEqualTo(hudMinTouch));
      expect(tester.getSize(find.byType(TurnInfoIcon)), const Size.square(24));

      for (final open in [false, true, false]) {
        expect(detail, open ? findsOneWidget : findsNothing);
        expect(find.text('詳しい説明'), open ? findsOneWidget : findsNothing);
        expect(find.text('追加の部品'), open ? findsOneWidget : findsNothing);
        expect(
          find.semantics.byLabel(RegExp('詳しい説明')),
          open ? findsOneWidget : findsNothing,
        );
        expect(
          tester.getSemantics(toggle),
          isSemantics(
            label: 'ゾーニングの詳細を${open ? '閉じる' : '見る'}',
            isButton: true,
            hasToggledState: true,
            isToggled: open,
            hasTapAction: true,
          ),
        );
        await tester.tap(toggle);
        await tester.pump();
      }
      expect(cardTaps, 0);
      semantics.dispose();
    });
  });

  group('パネルの選択カード', () {
    final plans = <TurnPlan>[];
    setUp(plans.clear);

    Future<void> panel(
      WidgetTester tester,
      TurnGameState state,
      TurnHudPopout popout, {
      int plot = 12,
      double width = 320,
      double scale = 1,
    }) => show(
      tester,
      SizedBox(
        height: 560,
        child: TurnPopoutPanel(
          popout: popout,
          state: state,
          current: TurnResolver.multipliers(state.city),
          forecast: TurnResolver.forecast(state, state.plan),
          selectedPlot: plot,
          enabled: true,
          onPlan: plans.add,
          onClose: () {},
          blurred: false,
        ),
      ),
      width: width,
      scale: scale,
    );

    /// The button that selects a card; the `?` is another one after it.
    Finder choiceIn(Finder card) => find
        .descendant(
          of: card,
          matching: find.byWidgetPredicate(
            (widget) =>
                widget is Semantics && (widget.properties.button ?? false),
          ),
        )
        .first;

    String spokenBy(WidgetTester tester, Finder card) {
      final node = tester.getSemantics(choiceIn(card));
      expect(node, isSemantics(isButton: true));
      return node.label;
    }

    Future<void> tap(WidgetTester tester, String name) async {
      await tester.ensureVisible(find.byKey(Key(name)));
      await tester.pump();
      await tester.tap(find.byKey(Key(name)));
      await tester.pump();
    }

    final start = newWorld().copyWith(openingSeen: true);
    final planned = start.copyWith(
      plan: build(10, residence, doctrine: DoctrineId.greenBelt),
    );

    testWidgets('「?」は候補を選ばずに、条件と消費の増え方を文で示す', (tester) async {
      final semantics = tester.ensureSemantics();
      await panel(tester, start, TurnHudPopout.doctrine);
      for (final id in TurnResolver.doctrineCandidates(start)) {
        final name = 'doctrine-${id.name}';
        // Both are read with the card, folded or not.
        expect(
          spokenBy(tester, find.byKey(Key('turn-$name'))),
          allOf(
            startsWith(doctrineName(id)),
            contains(doctrineCondition(id)),
            contains(doctrineBonusText(id)),
            contains('必要量：働き手'),
          ),
        );
        expect(find.byKey(Key('doctrine-hex-${id.name}')), findsOneWidget);
        expect(find.text(doctrineBonusText(id)), findsNothing);
        await tap(tester, 'turn-info-toggle-$name');
        expect(find.text(doctrineCondition(id)), findsOneWidget);
        expect(find.text(doctrineBonusText(id)), findsOneWidget);
        await tap(tester, 'turn-info-toggle-$name');
        expect(find.text(doctrineBonusText(id)), findsNothing);
        expect(plans, isEmpty);
        await tap(tester, 'turn-$name');
        expect(plans.single.doctrineId, id);
        plans.clear();
      }
      semantics.dispose();
    });

    testWidgets('建設候補は、収支の変化と建てられない理由を読み上げる', (tester) async {
      final semantics = tester.ensureSemantics();
      const plot = 7;
      await panel(tester, start, TurnHudPopout.plot, plot: plot);
      final base = TurnResolver.forecast(start, TurnPlan.empty).report!.ledger;
      for (final type in TurnDistrictType.values) {
        final preview = TurnResolver.forecast(start, build(plot, type));
        final card = find.byKey(Key('turn-build-${type.name}'));
        final spoken = spokenBy(tester, card);
        expect(spoken, startsWith(districtName(type)));
        if (preview.report case final report?) {
          final changes = ledgerChanges(base, report.ledger);
          for (final change in changes) {
            expect(spoken, contains(change.text));
          }
          expect(
            find.descendant(
              of: card,
              matching: find.byType(TurnResourceDeltaChip),
            ),
            findsNWidgets(changes.length),
          );
          expect(spoken, contains('基本の維持'));
        } else {
          expect(spoken, contains(issueText(preview.issue!)));
          expect(
            find.descendant(
              of: card,
              matching: find.text(shortIssueText(preview.issue!)),
            ),
            findsOneWidget,
          );
        }
        await tap(tester, 'turn-info-toggle-build-${type.name}');
        expect(plans, isEmpty);
      }
      semantics.dispose();
    });

    testWidgets('「?」と開いた詳細は選択ボタンの外にあり、押しても候補を選ばない', (tester) async {
      final semantics = tester.ensureSemantics();
      bool isBelow(SemanticsNode node, SemanticsNode ancestor) {
        for (var at = node.parent; at != null; at = at.parent) {
          if (at == ancestor) return true;
        }
        return false;
      }

      for (final (popout, ids) in [
        (
          TurnHudPopout.doctrine,
          [
            for (final id in TurnResolver.doctrineCandidates(start))
              'doctrine-${id.name}',
          ],
        ),
        (
          TurnHudPopout.plot,
          [for (final type in TurnDistrictType.values) 'build-${type.name}'],
        ),
      ]) {
        await panel(tester, start, popout, plot: 10);
        for (final id in ids) {
          await tap(tester, 'turn-info-toggle-$id');
          final choice = choiceIn(find.byKey(Key('turn-$id')));
          final toggle = find.byKey(Key('turn-info-toggle-$id'));
          final detail = find.byKey(Key('turn-info-detail-$id'));
          final button = tester.getSemantics(choice);
          for (final other in [toggle, detail]) {
            expect(
              find.descendant(of: choice, matching: other),
              findsNothing,
              reason: id,
            );
            final node = tester.getSemantics(other);
            expect(node, isNot(button), reason: id);
            expect(isBelow(node, button), isFalse, reason: id);
            expect(isBelow(button, node), isFalse, reason: id);
          }
          expect(
            tester.getRect(detail).overlaps(tester.getRect(choice)),
            isFalse,
            reason: id,
          );

          await tester.ensureVisible(detail);
          await tester.pump();
          for (final text
              in find
                  .descendant(of: detail, matching: find.byType(Text))
                  .evaluate()
                  .toList()) {
            await tester.tap(find.byWidget(text.widget));
            await tester.pump();
          }
          final rect = tester.getRect(detail);
          await tester.tapAt(rect.bottomCenter - const Offset(0, 3));
          await tester.pump();
          expect(plans, isEmpty, reason: id);
          expect(detail, findsOneWidget, reason: id);

          // A screen reader can still choose, wherever the domain allows it.
          final type = TurnDistrictType.values
              .where((type) => 'build-${type.name}' == id)
              .firstOrNull;
          final allowed =
              type == null ||
              TurnResolver.forecast(start, build(10, type)).after != null;
          expect(
            button,
            isSemantics(
              isButton: true,
              isEnabled: allowed,
              hasTapAction: allowed,
            ),
            reason: id,
          );
          if (allowed) {
            tester.semantics.tap(
              find.semantics.byPredicate((node) => node == button),
            );
            expect(plans, hasLength(1), reason: id);
            plans.clear();
          }
          await tap(tester, 'turn-info-toggle-$id');
        }
      }
      semantics.dispose();
    });

    testWidgets('ドクトリンで起きる不足は、札と同じ内容を読み上げと「?」でも伝える', (tester) async {
      final semantics = tester.ensureSemantics();
      await panel(tester, start, TurnHudPopout.doctrine);
      final kinds = <TurnShortageKind>{};
      for (final id in TurnResolver.doctrineCandidates(start)) {
        final name = 'doctrine-${id.name}';
        final card = find.byKey(Key('turn-$name'));
        final ledger = TurnResolver.forecast(
          start,
          TurnPlan(doctrineId: id),
        ).report?.ledger;
        final shortages = ledger?.shortages ?? const <TurnShortage>[];
        kinds.addAll(shortages.map((shortage) => shortage.kind));
        expect(
          find.descendant(
            of: card,
            matching: find.byIcon(Icons.warning_amber_rounded),
          ),
          findsNWidgets(
            shortages
                .where(
                  (shortage) =>
                      shortage.kind == TurnShortageKind.workers ||
                      shortage.kind == TurnShortageKind.power,
                )
                .length,
          ),
          reason: name,
        );
        await tap(tester, 'turn-info-toggle-$name');
        for (final shortage in shortages) {
          final text = shortageText(shortage);
          expect(spokenBy(tester, card), contains(text));
          expect(
            find.descendant(
              of: find.byKey(Key('turn-info-detail-$name')),
              matching: find.text(text),
            ),
            findsOneWidget,
          );
        }
      }
      expect(
        kinds,
        containsAll([TurnShortageKind.workers, TurnShortageKind.power]),
      );
      semantics.dispose();
    });

    testWidgets('足りない条件は、ドクトリン名と同じ札の中に示す', (tester) async {
      var seen = 0;
      for (final state in [playRoute(5), playRoute(10)]) {
        final plots = TurnResolver.multipliers(state.city).plots;
        for (final MapEntry(key: plot, value: multiplier) in plots.entries) {
          await panel(tester, state, TurnHudPopout.plot, plot: plot);
          for (final effect in multiplier.effects) {
            final tag = shortMissingTag(effect, multiplier.type);
            if (tag == null) continue;
            expect(find.text(tag), findsNothing);
            expect(
              find.byWidgetPredicate(
                (widget) =>
                    widget is TurnTagChip &&
                    widget.text.startsWith('${doctrineName(effect.id)} ') &&
                    widget.text.endsWith(' $tag'),
              ),
              findsOneWidget,
              reason: '$plot ${effect.id.name} $tag',
            );
            seen++;
          }
        }
      }
      expect(seen, greaterThan(0));
    });

    testWidgets('別の区画・パネル・ターンに移ると、開いた「?」は閉じる', (tester) async {
      const toggle = 'turn-info-toggle-', detail = 'turn-info-detail-';
      final next = withCity(start, turn: start.turn + 1);
      final other = TurnGameState.initial(worldId: 'other', seed: 'test-seed');
      for (final (name, state, plot) in [
        ('区画', start, 11),
        ('ターン', next, 10),
        ('やり直し', other, 10),
      ]) {
        await panel(tester, start, TurnHudPopout.plot, plot: 10);
        await tap(tester, '${toggle}build-residence');
        // Another plan for the same plot keeps what is being read.
        await panel(tester, planned, TurnHudPopout.plot, plot: 10);
        expect(
          find.byKey(const Key('${detail}build-residence')),
          findsOneWidget,
        );
        await panel(tester, state, TurnHudPopout.plot, plot: plot);
        expect(find.byType(TurnExpandableDetail), findsWidgets);
        expect(
          find.byKey(const Key('${detail}build-residence')),
          findsNothing,
          reason: name,
        );
      }
      await panel(tester, start, TurnHudPopout.plot, plot: 10);
      await tap(tester, '${toggle}build-residence');
      await panel(tester, start, TurnHudPopout.doctrine, plot: 10);
      await panel(tester, start, TurnHudPopout.plot, plot: 10);
      expect(find.byKey(const Key('${detail}build-residence')), findsNothing);

      for (final state in [next, other]) {
        await panel(tester, planned, TurnHudPopout.balance);
        for (final id in ['balance-now', 'balance-next', 'balance-goal']) {
          await tap(tester, '$toggle$id');
          expect(find.byKey(Key('$detail$id')), findsOneWidget);
        }
        await panel(
          tester,
          state.copyWith(plan: planned.plan),
          TurnHudPopout.balance,
        );
        for (final id in ['balance-now', 'balance-next', 'balance-goal']) {
          expect(find.byKey(Key('$detail$id')), findsNothing, reason: id);
        }
      }
    });

    testWidgets('予測・ステータス詳細・ルナの案内も、内容が変わると閉じる', (tester) async {
      const notice = TurnSaveNotice(busy: false, onRetry: null);
      final next = withCity(
        start,
        turn: start.turn + 1,
      ).copyWith(plan: planned.plan);
      final forecast = TurnResolver.forecast(planned, planned.plan);
      Widget luna(String title, String detail) => TurnLunaOverlay(
        title: title,
        text: '掛け声',
        detailText: detail,
        expression: MinaExpression.normal,
        notice: notice,
        actions: const [],
      );
      for (final (id, before, after) in [
        for (final state in [planned, next])
          (
            'forecast',
            null,
            TurnForecastDialog(
              state: state,
              forecast: forecast,
              notice: notice,
              enabled: true,
              onClose: () {},
              onConfirm: () {},
            ),
          ),
        for (final state in [planned, next])
          (
            'status-detail',
            null,
            TurnStatusDetailPanel(
              state: state,
              ledger: forecast.report!.ledger,
              onClose: () {},
              onOpenBalance: () {},
              blurred: false,
            ),
          ),
        ('overlay', luna('報告', '内容A'), luna('報告', '内容B')),
        ('overlay', luna('報告', '内容A'), luna('結果', '内容A')),
      ]) {
        bool expanded() => tester
            .widget<TurnInfoToggleButton>(
              find.byKey(Key('turn-info-toggle-$id')),
            )
            .expanded;
        Widget sized(Widget child) =>
            SizedBox(width: 600, height: 560, child: child);
        if (before != null) {
          await show(tester, sized(before), width: 600);
          await tap(tester, 'turn-info-toggle-$id');
          expect(expanded(), isTrue, reason: id);
        }
        await show(tester, sized(after), width: 600);
        expect(expanded(), isFalse, reason: id);
        if (before == null) {
          // Left open for the next turn, which comes right after this one.
          await tap(tester, 'turn-info-toggle-$id');
          expect(expanded(), isTrue, reason: id);
        }
      }
    });

    testWidgets('閉じた状態に20文字以上の文はなく、開いても狭い幅であふれない', (tester) async {
      for (final state in [start, planned, playRoute(10)]) {
        for (final popout in [
          TurnHudPopout.doctrine,
          TurnHudPopout.plot,
          TurnHudPopout.balance,
        ]) {
          for (final (width, scale) in const [(320.0, 1.0), (240.0, 2.0)]) {
            await tester.pumpWidget(const SizedBox.shrink());
            await panel(tester, state, popout, width: width, scale: scale);
            final reason = '${state.turn} ${popout.name} $width $scale';
            for (final text in tester.widgetList<RichText>(
              find.byType(RichText),
            )) {
              expect(
                text.text.toPlainText(includeSemanticsLabels: false).length,
                lessThan(20),
                reason: '$reason ${text.text.toPlainText()}',
              );
            }
            final ids = tester
                .widgetList<TurnInfoToggleButton>(
                  find.byType(TurnInfoToggleButton),
                )
                .map((toggle) => toggle.id)
                .toList();
            expect(ids, isNotEmpty);
            expect(ids.toSet(), hasLength(ids.length));
            for (final id in ids) {
              await tap(tester, 'turn-info-toggle-$id');
              expect(
                find.byKey(Key('turn-info-detail-$id')),
                findsOneWidget,
                reason: '$reason $id',
              );
            }
            expect(tester.takeException(), isNull, reason: reason);
          }
        }
      }
      expect(plans, isEmpty);
    });
  });
}
