import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/application/turn/turn_game_controller.dart';
import 'package:mars_terraforming/application/turn/turn_hud_preferences_controller.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/save_repository.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';
import 'package:mars_terraforming/infrastructure/key_value_save_store.dart';
import 'package:mars_terraforming/presentation/mission_adviser.dart';
import 'package:mars_terraforming/presentation/turn/turn_app.dart';
import 'package:mars_terraforming/presentation/turn/turn_format.dart';
import 'package:mars_terraforming/presentation/turn/turn_hud_theme.dart';
import 'package:mars_terraforming/presentation/turn/turn_iconic_widgets.dart';

import 'turn_test_support.dart';

/// Stands for a browser store that cannot be opened at all.
class _ClosedRepository implements SaveRepository {
  const _ClosedRepository(this.error);
  final Object error;
  @override
  Future<SaveLoadResult> load() async => throw error;
  @override
  Future<void> save(Map<String, dynamic> snapshot) async => throw error;
}

/// The latest generation was unreadable, so the one before it is opened.
class _RecoveredRepository extends MemoryRepository {
  _RecoveredRepository(super.data);
  @override
  Future<SaveLoadResult> load() async =>
      SaveLoadResult(data: data, recovered: true, generation: 1);
}

Finder key(String value) => find.byKey(Key(value));

TurnGameState planning([TurnPlan plan = TurnPlan.empty]) =>
    newWorld().copyWith(openingSeen: true, plan: plan);

Future<(TurnGameController, MemoryRepository)> show(
  WidgetTester tester,
  TurnGameState? state, {
  Size size = const Size(1280, 800),
  double scale = 1,
  TurnHudPreferencesController? hudPreferences,
  MemoryRepository? saves,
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
  final repository = saves ?? MemoryRepository(state?.toJson());
  final controller = TurnGameController(repository);
  addTearDown(controller.dispose);
  await controller.initialize();
  await tester.pumpWidget(
    TurnApp(
      controller: controller,
      hudPreferences: hudPreferences,
      renderScene: false,
    ),
  );
  await tester.pump();
  return (controller, repository);
}

Future<void> press(WidgetTester tester, String name) async {
  await tester.ensureVisible(key(name));
  await tester.pump();
  final isOption =
      name.startsWith('turn-build-') || name.startsWith('turn-doctrine-');
  // With large text one option can be taller than its panel, so tap its top.
  await tester.tapAt(
    isOption
        ? tester.getTopLeft(key(name)) + const Offset(22, 24)
        : tester.getCenter(key(name)),
  );
  await tester.pump();
  await tester.pump();
}

/// Opens the menu of a tile in the 3D city.
Future<void> openTile(WidgetTester tester, int plot) async {
  await tester.tapAt(tester.getCenter(key('plot-mars_arcadia-$plot')));
  await tester.pump();
  expect(key('turn-radial-close'), findsOneWidget);
}

/// The ledgers of one candidate, straight from the domain: without a building
/// and with it. The second is null where it cannot be built.
(TurnLedger, TurnLedger?) candidateLedgers(
  TurnGameState state,
  int plot,
  TurnDistrictType type,
) {
  TurnLedger? ledger(TurnConstruction? construction) => TurnResolver.forecast(
    state,
    TurnPlan(
      construction: construction,
      doctrineId: state.plan.doctrineId,
      compactCenter: state.plan.compactCenter,
    ),
  ).report?.ledger;
  return (ledger(null)!, ledger(TurnConstruction(plotIndex: plot, type: type)));
}

/// One figure that reads differently with a building.
typedef ExpectedChange = ({
  TurnResourceKind kind,
  String before,
  String after,
  bool deficit,
  bool rise,
});

/// As it is read aloud.
String spoken(ExpectedChange change) =>
    '${turnResourceName(change.kind)} ${change.before} → ${change.after}';

/// Every balance that reads differently, and whether it ends below zero.
List<ExpectedChange> expectedChanges(TurnLedger base, TurnLedger next) => [
  for (final (kind, from, to) in [
    (TurnResourceKind.water, base.waterBalance, next.waterBalance),
    (TurnResourceKind.food, base.foodBalance, next.foodBalance),
    (TurnResourceKind.equipment, base.equipmentBalance, next.equipmentBalance),
    (TurnResourceKind.power, base.powerBalance, next.powerBalance),
  ])
    if (formatBalance(from) != formatBalance(to))
      (
        kind: kind,
        before: formatBalance(from),
        after: formatBalance(to),
        deficit: to < 0,
        rise: to > from,
      ),
  if (base.capacity != next.capacity)
    (
      kind: TurnResourceKind.capacity,
      before: '${formatTenths(base.capacity)}万',
      after: '${formatTenths(next.capacity)}万',
      deficit: false,
      rise: next.capacity > base.capacity,
    ),
];

Finder within(Finder parent, Finder child) =>
    find.descendant(of: parent, matching: child);

/// The `?` of [id] is closed; a tap shows its details.
Future<Finder> expand(WidgetTester tester, String id) async {
  final detail = key('turn-info-detail-$id');
  expect(detail, findsNothing, reason: '$id は閉じている');
  await press(tester, 'turn-info-toggle-$id');
  expect(detail, findsOneWidget, reason: '$id を開いた');
  return detail;
}

/// Luna's whole text appears in her speech once the `?` is tapped.
Future<void> expandOverlay(WidgetTester tester, Iterable<String> texts) async {
  Finder speech(String text) => within(
    key('mission-dialogue-scroll'),
    find.textContaining(text, findRichText: true),
  );
  for (final text in texts) {
    expect(speech(text), findsNothing, reason: text);
  }
  await press(tester, 'turn-info-toggle-overlay');
  for (final text in texts) {
    expect(speech(text), findsOneWidget, reason: text);
  }
}

/// The head of the open panel names the plot and its ground.
void expectPlotHeader(int plot) {
  final panel = key('turn-panel-plot');
  expect(within(panel, find.text(plotName(plot))), findsOneWidget);
  expect(
    within(panel, find.widgetWithText(TurnTagChip, terrainName(arcadia, plot))),
    findsOneWidget,
  );
}

/// What the choice in a card of the open panel says; the `?` comes after it.
String spokenBy(WidgetTester tester, Finder card) {
  final node = tester.getSemantics(
    within(
      card,
      find.byWidgetPredicate(
        (widget) => widget is Semantics && (widget.properties.button ?? false),
      ),
    ).first,
  );
  expect(node, isSemantics(isButton: true));
  return node.label;
}

/// Selects through the flat map, whose cells never overlap.
Future<void> selectPlot(WidgetTester tester, int plot) async {
  await press(tester, 'turn-toggle-map');
  await press(tester, 'turn-map-plot-$plot');
  await press(tester, 'turn-toggle-map');
}

void main() {
  testWidgets('導入から計画・予測・確定・報告を経て次の計画へ進む', (tester) async {
    final (controller, repository) = await show(tester, null);
    expect(find.textContaining('秘書のルナです', findRichText: true), findsOneWidget);
    await press(tester, 'turn-opening-finish');
    expect(controller.state!.openingSeen, isTrue);

    final doctrine = TurnResolver.doctrineCandidates(controller.state!)
        .firstWhere((id) => id.name != 'compactCore');
    expect(key('turn-doctrine-${doctrine.name}'), findsOneWidget);
    // Until a doctrine is chosen, the dial explains this and ends no turn.
    expect(key('turn-confirm-attention-badge'), findsOneWidget);
    await press(tester, 'turn-luna-coach-close');
    expect(key('turn-luna-coach-bubble'), findsNothing);
    await press(tester, 'turn-confirm');
    expect(controller.state!.turn, 25, reason: 'ドクトリンを選ぶまで確定できない');
    expect(controller.state!.plan, TurnPlan.empty);
    expect(key('turn-luna-coach-bubble'), findsOneWidget);
    expect(key('turn-doctrine-${doctrine.name}'), findsOneWidget);
    await press(tester, 'turn-doctrine-${doctrine.name}');
    await press(tester, 'turn-tab-plot');
    await selectPlot(tester, 10);
    await press(tester, 'turn-build-residence');
    expect(controller.state!.plan, build(10, residence, doctrine: doctrine));
    expect(find.textContaining('区画11に居住地区を新設'), findsWidgets);

    final expected = TurnResolver.forecast(
      controller.state!,
      controller.state!.plan,
    );
    await press(tester, 'turn-forecast');
    final ledger = expected.report!.ledger;
    expect(
      find.text(
        '${formatTenths(ledger.residentsBefore)}→'
        '${formatTenths(ledger.residentsAfter)}万',
      ),
      findsOneWidget,
    );
    final detail = await expand(tester, 'forecast-now');
    expect(
      within(
        detail,
        find.textContaining('→ ${formatPeople(ledger.residentsAfter)}'),
      ),
      findsOneWidget,
    );
    await press(tester, 'turn-forecast-confirm');
    expect(controller.state!.turn, 26);
    expect(
      controller.state!.toJson(),
      expected.projection!.nextState.toJson(),
      reason: '予測と確定は同じ結果になる',
    );
    expect(find.text('25ターン目の報告'), findsOneWidget);
    await expandOverlay(tester, [
      reportText(controller.state!.report!, goalFirstMet: false),
    ]);
    await press(tester, 'turn-report-acknowledge');
    expect(controller.state!.reportAcknowledged, isTrue);
    expect(key('turn-report-acknowledge'), findsNothing);
    expect(find.text('今回は建設しない'), findsOneWidget);
    expect(repository.data, controller.state!.toJson());
  });

  testWidgets('建設しない確定は、内容を見せてから行う', (tester) async {
    var state = playRoute(1).copyWith(reportAcknowledged: true);
    state = state.copyWith(openingSeen: true);
    final (controller, _) = await show(tester, state);
    await press(tester, 'turn-confirm');
    expect(controller.state!.turn, 26);
    expect(find.text('無建設'), findsOneWidget);
    final detail = await expand(tester, 'forecast');
    expect(within(detail, find.text('今回は建設しない')), findsOneWidget);
    await press(tester, 'turn-forecast-close');
    expect(controller.state!.turn, 26);
    await press(tester, 'turn-confirm');
    await press(tester, 'turn-forecast-confirm');
    expect(controller.state!.turn, 27);
  });

  testWidgets('確定を連打しても1ターンだけ進み、保存中は操作できない', (tester) async {
    final (controller, repository) = await show(
      tester,
      planning(recordedRoute.first),
    );
    final gate = repository.gate = Completer<void>();
    await tester.tap(key('turn-confirm'));
    await tester.tap(key('turn-confirm'));
    await tester.pump();
    await tester.tap(key('turn-confirm'), warnIfMissed: false);
    await tester.pump();
    expect(find.text('保存中'), findsOneWidget);
    expect(controller.state!.turn, 25, reason: '保存が終わるまで公開しない');
    for (final name in ['turn-confirm', 'turn-forecast', 'turn-clear-plan']) {
      expect(
        tester.widget<ButtonStyleButton>(key(name)).onPressed,
        isNull,
        reason: name,
      );
    }
    repository.gate = null;
    gate.complete();
    await tester.pump();
    await tester.pump();
    expect(controller.state!.turn, 26);
    expect(repository.saves, 1);
    expect(find.text('保存中'), findsNothing);
  });

  testWidgets('確定の保存中に開いた詳細や設定は、確定後に残らない', (tester) async {
    for (final (button, panel) in [
      ('turn-status-expand-toggle', 'turn-status-detail'),
      ('turn-hud-settings-button', 'turn-settings-popover'),
    ]) {
      final state = playRoute(2).copyWith(
        openingSeen: true,
        reportAcknowledged: true,
        plan: recordedRoute[2],
      );
      final (controller, repository) = await show(tester, state);
      final gate = repository.gate = Completer<void>();
      await press(tester, 'turn-confirm');
      expect(controller.busy, isTrue);
      await press(tester, button);
      expect(key(panel), findsOneWidget);
      gate.complete();
      await tester.pumpAndSettle();
      expect(controller.state!.turn, state.turn + 1);
      expect(key(panel), findsNothing);
      await press(tester, 'turn-report-acknowledge');
      expect(key(panel), findsNothing);
      await tester.pumpWidget(const SizedBox.shrink());
    }
  });

  testWidgets('保存に失敗したら前の状態を保ち、再試行で同じ確定をやり直す', (tester) async {
    final (controller, repository) = await show(
      tester,
      planning(recordedRoute.first),
    );
    repository.failure = StateError('disk full');
    await press(tester, 'turn-confirm');
    expect(controller.state!.turn, 25);
    expect(find.textContaining('前の状態を保持しています'), findsOneWidget);
    repository.failure = null;
    await press(tester, 'turn-retry');
    expect(controller.state!.turn, 26);
    expect(find.textContaining('前の状態を保持しています'), findsNothing);
  });

  testWidgets('報告の確認が保存に失敗しても、その場で再試行できる', (tester) async {
    final (controller, repository) = await show(
      tester,
      playRoute(1).copyWith(openingSeen: true),
    );
    repository.failure = StateError('disk full');
    await press(tester, 'turn-report-acknowledge');
    expect(controller.state!.reportAcknowledged, isFalse);
    repository.failure = null;
    await press(tester, 'turn-retry');
    expect(controller.state!.reportAcknowledged, isTrue);
    expect(key('turn-report-acknowledge'), findsNothing);
  });

  testWidgets('別の画面が保存していたら操作を止めて案内する', (tester) async {
    final (controller, repository) = await show(
      tester,
      planning(recordedRoute.first),
    );
    repository.failure = const SaveConflictException('changed');
    await press(tester, 'turn-confirm');
    expect(controller.hasConflict, isTrue);
    expect(find.textContaining('読み込み直すか'), findsOneWidget);
    await tester.tap(key('turn-confirm'), warnIfMissed: false);
    await tester.pump();
    expect(controller.state!.turn, 25);
  });

  testWidgets('コンパクトは中心を選ぶまで確定できず、中心は後から変えられる', (tester) async {
    // Turn 29 of the recorded route offers the compact core.
    final (controller, _) = await show(
      tester,
      playRoute(4).copyWith(openingSeen: true, reportAcknowledged: true),
    );
    await press(tester, 'turn-tab-doctrine');
    await press(tester, 'turn-doctrine-compactCore');
    expect(find.textContaining('中心にする区画を選んでください'), findsOneWidget);
    // The legend names only doctrines that already have a symbol.
    await press(tester, 'turn-toggle-map');
    expect(find.textContaining('コンパクトは、中心を選ぶと記号が出ます'), findsOneWidget);
    expect(find.textContaining('左から グリーンベルト\n'), findsOneWidget);
    await press(tester, 'turn-toggle-map');
    await selectPlot(tester, 8);
    await press(tester, 'turn-set-center');
    expect(controller.state!.plan.compactCenter, 8);
    await press(tester, 'turn-toggle-map');
    expect(find.textContaining('左から グリーンベルト・コンパクト\n'), findsOneWidget);
    await press(tester, 'turn-toggle-map');
    await selectPlot(tester, 7);
    await press(tester, 'turn-set-center');
    expect(controller.state!.plan.compactCenter, 7);
    expect(find.textContaining('コンパクトを採用（中心は区画8）'), findsOneWidget);
    await press(tester, 'turn-clear-plan');
    expect(controller.state!.plan, TurnPlan.empty);
  });

  testWidgets('計画した時点で、不足の原因と影響をその場に出す', (tester) async {
    final semantics = tester.ensureSemantics();
    final state = planning(
      build(10, residence, doctrine: DoctrineId.greenBelt),
    );
    await show(tester, state);
    await press(tester, 'turn-tab-plot');
    final shortages = TurnResolver.forecast(
      state,
      state.plan,
    ).report!.ledger.shortages;
    expect(shortages, isNotEmpty);
    for (final shortage in shortages) {
      // At once as a chip that reads out the cause and the effect.
      expect(
        within(
          key('turn-panel-plot'),
          find.widgetWithText(TurnResourceChip, shortShortageTag(shortage)),
        ),
        findsWidgets,
      );
      expect(find.semantics.byLabel(shortageText(shortage)), findsOne);
    }
    final detail = await expand(tester, 'plan');
    for (final shortage in shortages) {
      expect(
        within(detail, find.text('${shortageText(shortage)}。')),
        findsOneWidget,
      );
    }
    semantics.dispose();
  });

  testWidgets('建てられない地区は理由を示し、建て替え先は地図とパネルに出す', (tester) async {
    final semantics = tester.ensureSemantics();
    final (controller, _) = await show(tester, planning());
    await selectPlot(tester, 7);
    expect(arcadia.terrainAt(7), isNot(anyOf('ice', 'mineral')));
    const reason = '氷層か鉱床にだけ建てられます';
    final option = key('turn-build-iceMine');
    expect(within(option, find.text('氷・鉱床のみ')), findsOneWidget);
    expect(within(option, find.byIcon(Icons.block)), findsOneWidget);
    expect(spokenBy(tester, option), contains(reason));
    final detail = await expand(tester, 'build-iceMine');
    expect(within(detail, find.text(reason)), findsOneWidget);
    await tester.ensureVisible(key('turn-build-iceMine'));
    await tester.tap(key('turn-build-iceMine'));
    await tester.pump();
    expect(controller.state!.plan, TurnPlan.empty);

    await press(tester, 'turn-build-workshop');
    expect(key('turn-scene-plan'), findsOneWidget);
    expect(find.textContaining('区画8の居住地区を工房地区へ建て替え'), findsWidgets);
    await press(tester, 'turn-remove-construction');
    expect(controller.state!.plan, TurnPlan.empty);
    semantics.dispose();
  });

  testWidgets('配置図は記号と読み上げで段階を区別する', (tester) async {
    final semantics = tester.ensureSemantics();
    final state = playRoute(9)
        .copyWith(openingSeen: true, reportAcknowledged: true);
    await show(tester, state);
    await press(tester, 'turn-toggle-map');
    expect(find.textContaining('◎ 満額　△ 途中　－ 不成立'), findsOneWidget);
    final multipliers = TurnResolver.multipliers(state.city);
    for (final MapEntry(key: plot, value: multiplier)
        in multipliers.plots.entries) {
      final label = tester.getSemantics(key('turn-map-plot-$plot')).label;
      expect(label, contains('区画${plot + 1}、'));
      expect(label, contains(terrainName(arcadia, plot)));
      expect(label, contains(districtName(multiplier.type)));
      expect(label, contains('倍率${formatMultiplier(multiplier.outputPpm)}'));
      for (final effect in multiplier.effects) {
        expect(
          label,
          contains('${doctrineName(effect.id)} ${tierName(effect.tier)}'),
        );
      }
    }
    expect(
      find.descendant(
        of: key('turn-doctrine-map-scroll'),
        matching: find.textContaining('★'),
      ),
      findsWidgets,
    );
    semantics.dispose();
  });

  testWidgets('3Dの地図も区画番号・地形・地区・倍率を読み上げる', (tester) async {
    final semantics = tester.ensureSemantics();
    await show(tester, planning());
    final label = tester.getSemantics(key('plot-mars_arcadia-13')).label;
    expect(label, contains('区画14'));
    expect(label, contains(terrainName(arcadia, 13)));
    expect(label, contains('温室地区'));
    expect(label, contains('倍率×1.0'));
    semantics.dispose();
  });

  testWidgets('最後の報告の後に結果を示し、確認してからやり直す', (tester) async {
    final (controller, _) = await show(
      tester,
      playRoute(16).copyWith(openingSeen: true),
    );
    final world = controller.state!.worldId;
    await press(tester, 'turn-report-acknowledge');
    expect(find.text('40ターン目の結果'), findsOneWidget);
    final state = controller.state!;
    await expandOverlay(tester, [
      resultText(
        state,
        TurnResolver.goalGaps(
          scenario: state.scenario,
          residents: state.city.residents,
          outlook: TurnResolver.outlook(state.city),
        ),
      ),
    ]);
    await press(tester, 'turn-result-city');
    expect(key('turn-confirm'), findsNothing);
    expect(key('turn-build-residence'), findsNothing);
    await press(tester, 'turn-show-result');
    await press(tester, 'turn-result-restart');
    await press(tester, 'turn-restart-cancel');
    expect(controller.state!.worldId, world);
    await press(tester, 'turn-result-restart');
    await press(tester, 'turn-restart-confirm');
    expect(controller.state!.worldId, isNot(world));
    expect(controller.state!.turn, 25);
    expect(find.text('今回は建設しない'), findsOneWidget);
  });

  testWidgets('読み込めない保存データは変更せず、再試行を出す', (tester) async {
    tester.view.physicalSize = const Size(1280, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final repository = MemoryRepository({'broken': true});
    final controller = TurnGameController(repository);
    addTearDown(controller.dispose);
    await controller.initialize();
    await tester.pumpWidget(
      TurnApp(controller: controller, renderScene: false),
    );
    expect(key('turn-load-retry'), findsOneWidget);
    expect(find.textContaining('原因：'), findsOneWidget);
    await press(tester, 'turn-load-retry');
    expect(repository.saves, 0);
    expect(repository.data, {'broken': true});
  });

  testWidgets('保存先を開けない理由と対処を、そのまま表示する', (tester) async {
    const reason = 'HTTPSまたはlocalhostで、最新のブラウザを使って開いてください。';
    final controller = TurnGameController(
      _ClosedRepository(const BrowserSaveStoreException(reason)),
    );
    addTearDown(controller.dispose);
    await controller.initialize();
    await tester.pumpWidget(
      TurnApp(controller: controller, renderScene: false),
    );
    expect(find.text('原因：$reason'), findsOneWidget);
    expect(key('turn-load-retry'), findsOneWidget);
  });

  testWidgets('取り消せない選択の前に、どの候補でも消費の増え方を示す', (tester) async {
    final semantics = tester.ensureSemantics();
    final state = planning();
    final (controller, _) = await show(tester, state);
    await press(tester, 'turn-tab-doctrine');
    final without = TurnResolver.forecast(state, TurnPlan.empty).report!.ledger;
    final candidates = TurnResolver.doctrineCandidates(state);
    expect(candidates, hasLength(3));
    for (final id in candidates) {
      final option = key('turn-doctrine-${id.name}');
      expect(
        within(option, key('doctrine-hex-${id.name}')),
        findsOneWidget,
        reason: id.name,
      );
      expect(within(option, find.text(doctrineBonusBadge(id))), findsOneWidget);
      expect(
        spokenBy(tester, option),
        allOf(contains(doctrineCondition(id)), contains(doctrineBonusText(id))),
      );
      final adopted = TurnResolver.forecast(
        state,
        TurnPlan(doctrineId: id),
      ).report?.ledger;
      // Before the center is chosen, the needs of a compact core are unknown.
      expect(adopted == null, id == DoctrineId.compactCore);
      if (adopted != null) {
        for (final text in [
          '${formatTenths(without.workersRequired)}→'
              '${formatTenths(adopted.workersRequired)}万',
          '${formatTenths(without.powerDemand)}→'
              '${formatTenths(adopted.powerDemand)}',
        ]) {
          expect(
            within(option, find.widgetWithText(TurnResourceDeltaChip, text)),
            findsOneWidget,
            reason: '${id.name} $text',
          );
        }
        expect(
          spokenBy(tester, option),
          contains(doctrineDemandText(without, adopted)),
        );
      }
      final detail = await expand(tester, 'doctrine-${id.name}');
      for (final text in [
        doctrineCondition(id),
        doctrineBonusText(id),
        if (adopted != null) doctrineDemandText(without, adopted),
      ]) {
        expect(within(detail, find.text(text)), findsOneWidget, reason: text);
      }
    }
    expect(controller.state!.plan, TurnPlan.empty, reason: '「?」では選ばれない');
    semantics.dispose();
  });

  testWidgets('通常はメニューを閉じ、同じボタンの再押下で閉じる', (tester) async {
    await show(tester, planning());
    expect(key('turn-popout'), findsNothing);
    for (final name in ['plot', 'doctrine', 'balance']) {
      await press(tester, 'turn-tab-$name');
      expect(key('turn-panel-$name'), findsOneWidget);
      await press(tester, 'turn-tab-$name');
      expect(key('turn-popout'), findsNothing);
    }
    await press(tester, 'turn-hud-settings-button');
    expect(key('turn-restart'), findsOneWidget);
    await press(tester, 'turn-popout-close');
    expect(key('turn-settings-popover'), findsNothing);
    // Every status chip leads to the details, and those to the balances.
    await press(tester, 'turn-chip-water');
    expect(key('turn-status-detail'), findsOneWidget);
    await press(tester, 'turn-status-open-balance');
    expect(key('turn-status-detail'), findsNothing);
    expect(key('turn-panel-balance'), findsOneWidget);
    await press(tester, 'turn-popout-close');
    // The missing choice is one tap away.
    await press(tester, 'turn-plan-issue');
    expect(key('turn-panel-doctrine'), findsOneWidget);
  });

  testWidgets('ルナの報告と助言は、いつでも開いて閉じられる', (tester) async {
    final semantics = tester.ensureSemantics();
    final state = playRoute(1)
        .copyWith(openingSeen: true, reportAcknowledged: true);
    final (controller, repository) = await show(tester, state);
    expect(
      tester.getSemantics(key('turn-hud-luna-badge')).label,
      contains('報告と助言を開く'),
    );
    await press(tester, 'turn-hud-luna-badge');
    expect(find.text('ルナの助言'), findsOneWidget);
    await expandOverlay(tester, [
      '25ターン目の報告',
      '試作目標まで',
      reportText(state.report!, goalFirstMet: false),
    ]);
    await press(tester, 'turn-luna-advisor-close');
    expect(key('turn-luna-advisor-close'), findsNothing);
    await press(tester, 'turn-hud-luna-badge');
    await tester.sendKeyEvent(LogicalKeyboardKey.escape);
    await tester.pump();
    expect(key('turn-luna-advisor-close'), findsNothing);
    expect(controller.state!.toJson(), state.toJson());
    expect(repository.saves, 0, reason: '閲覧だけでは保存しない');
    semantics.dispose();
  });

  testWidgets('画面の設定はすぐ反映され、開き直しても残る', (tester) async {
    String? stored;
    TurnHudPreferencesController open() => TurnHudPreferencesController(
      readRaw: () async => stored,
      writeRaw: (value) async => stored = value,
    );
    final first = open();
    addTearDown(first.dispose);
    await show(tester, planning(), hudPreferences: first);
    final rail = tester.getRect(key('turn-edge-rail'));
    await press(tester, 'turn-hud-settings-button');
    await press(tester, 'turn-hud-size-large');
    await press(tester, 'turn-hud-side-right');
    await press(tester, 'turn-hud-radial-toggle');
    final moved = tester.getRect(key('turn-edge-rail'));
    expect(moved.width, greaterThan(rail.width));
    expect(moved.left, greaterThan(rail.right));

    await tester.pumpWidget(const SizedBox.shrink());
    final second = open();
    addTearDown(second.dispose);
    await second.initialize();
    await show(tester, planning(), hudPreferences: second);
    expect(tester.getRect(key('turn-edge-rail')), moved);
    // With the tile menu off, a tile opens its details instead.
    await tester.tapAt(tester.getCenter(key('plot-mars_arcadia-12')));
    await tester.pump();
    expect(key('turn-radial-close'), findsNothing);
    expect(key('turn-panel-plot'), findsOneWidget);
  });

  testWidgets('設定の持ち主は渡した側で、差し替えても壊れない', (tester) async {
    final outer = TurnHudPreferencesController.inMemory();
    final (controller, _) = await show(tester, planning());
    Future<void> pump(TurnHudPreferencesController? preferences) =>
        tester.pumpWidget(
          TurnApp(
            controller: controller,
            hudPreferences: preferences,
            renderScene: false,
          ),
        );
    await pump(outer);
    await outer.setSide(TurnHudSide.right);
    await tester.pump();
    expect(tester.getRect(key('turn-edge-rail')).left, greaterThan(640));
    await pump(null);
    expect(tester.getRect(key('turn-edge-rail')).left, greaterThan(640));
    await tester.pumpWidget(const SizedBox.shrink());
    // Still alive: a disposed notifier would refuse a listener.
    outer.addListener(() {});
    outer.dispose();
    expect(tester.takeException(), isNull);
  });

  testWidgets('箱庭のメニューから建設・取り消し・詳細・中心の指定ができる', (tester) async {
    final (controller, _) = await show(
      tester,
      playRoute(4).copyWith(
        openingSeen: true,
        reportAcknowledged: true,
        plan: const TurnPlan(doctrineId: DoctrineId.compactCore),
      ),
    );
    Future<void> tile(int plot) async {
      await tester.tapAt(tester.getCenter(key('plot-mars_arcadia-$plot')));
      await tester.pump();
    }

    await tile(7);
    await press(tester, 'turn-radial-set-center');
    expect(controller.state!.plan.compactCenter, 7);
    expect(key('turn-radial-close'), findsNothing);

    await tile(7);
    // Flat ground: ice mines stay visible but only explain themselves.
    await tester.tap(key('turn-radial-build-iceMine'), warnIfMissed: false);
    await tester.pump();
    expect(controller.state!.plan.construction, isNull);
    await press(tester, 'turn-radial-build-workshop');
    expect(
      controller.state!.plan,
      build(7, workshop, doctrine: DoctrineId.compactCore, center: 7),
    );
    await tile(7);
    await press(tester, 'turn-radial-remove');
    expect(controller.state!.plan.construction, isNull);
    expect(controller.state!.plan.compactCenter, 7);

    await tile(7);
    await press(tester, 'turn-radial-detail');
    expect(key('turn-radial-close'), findsNothing);
    expect(key('turn-panel-plot'), findsOneWidget);
    // While details are open, another tile only changes them.
    await tester.tapAt(tester.getCenter(key('plot-mars_arcadia-13')));
    await tester.pump();
    expect(key('turn-radial-close'), findsNothing);
    expectPlotHeader(13);
  });

  // An empty plot, a residence to replace, a doctrine being chosen, and a city
  // that already falls short.
  final candidateCases = <String, (TurnGameState, int)>{
    '空き地': (
      playRoute(2).copyWith(openingSeen: true, reportAcknowledged: true),
      11,
    ),
    '建て替え': (
      playRoute(2).copyWith(openingSeen: true, reportAcknowledged: true),
      7,
    ),
    '計画済み・ドクトリンの選択中': (
      planning(build(10, residence, doctrine: DoctrineId.greenBelt)),
      10,
    ),
    '電力不足': (
      withCity(
        newWorld(),
        districts: {
          for (final MapEntry(key: plot, value: type)
              in newWorld().city.districts.entries)
            if (type != powerPlant) plot: type,
        },
      ).copyWith(openingSeen: true),
      11,
    ),
  };
  for (final MapEntry(key: name, value: (state, plot))
      in candidateCases.entries) {
    testWidgets('建設候補の収支の変化は、ドメインの予測と一致する（$name）', (tester) async {
      final semantics = tester.ensureSemantics();
      await show(tester, state);
      await openTile(tester, plot);
      for (final type in TurnDistrictType.values) {
        final (base, next) = candidateLedgers(state, plot, type);
        final label = tester
            .getSemantics(key('turn-radial-build-${type.name}'))
            .label;
        final mark = key('turn-radial-mark-${type.name}');
        expect(label, startsWith(districtName(type)));
        if (next == null) {
          expect(mark, findsNothing);
          expect(label, isNot(contains('→')));
          continue;
        }
        for (final change in expectedChanges(base, next)) {
          expect(label, contains(spoken(change)));
        }
        expect(label.contains('が不足'), next.shortages.isNotEmpty, reason: label);
        expect(
          find.descendant(of: mark, matching: find.text('!')),
          next.shortages.isEmpty ? findsNothing : findsOneWidget,
        );
        expect(
          find.descendant(of: mark, matching: find.text('▲')),
          base.shortages.isNotEmpty && next.shortages.isEmpty
              ? findsOneWidget
              : findsNothing,
        );
      }

      await press(tester, 'turn-radial-detail');
      for (final type in TurnDistrictType.values) {
        final option = key('turn-build-${type.name}');
        final (base, next) = candidateLedgers(state, plot, type);
        final label = spokenBy(tester, option);
        final expected = next == null
            ? const <ExpectedChange>[]
            : expectedChanges(base, next);
        expect(
          within(option, find.byType(TurnResourceDeltaChip)),
          findsNWidgets(expected.length),
        );
        for (final change in expected) {
          final reason = '${type.name} ${spoken(change)}';
          expect(label, contains(spoken(change)));
          final chip = within(
            option,
            find.byWidgetPredicate(
              (widget) =>
                  widget is TurnResourceDeltaChip && widget.kind == change.kind,
            ),
          );
          expect(chip, findsOneWidget, reason: reason);
          expect(
            within(chip, find.byIcon(turnResourceIcon(change.kind))),
            findsOneWidget,
            reason: reason,
          );
          final figure = within(
            chip,
            find.text('${change.before}→${change.after}'),
          );
          expect(figure, findsOneWidget, reason: reason);
          // A warning is a color and an icon, never the color alone.
          expect(
            tester.widget<Text>(figure).style!.color == hudCoral,
            change.deficit,
            reason: reason,
          );
          for (final (mark, shown) in [
            (find.byIcon(Icons.warning_amber_rounded), change.deficit),
            (find.text('▲'), !change.deficit && change.rise),
            (find.text('▼'), !change.deficit && !change.rise),
          ]) {
            expect(
              within(chip, mark),
              shown ? findsOneWidget : findsNothing,
              reason: reason,
            );
          }
        }
        final shortages = next?.shortages ?? const <TurnShortage>[];
        expect(
          within(option, find.byType(TurnResourceChip)),
          findsNWidgets(shortages.length),
        );
        for (final shortage in shortages) {
          expect(
            within(option, find.text(shortShortageTag(shortage))),
            findsOneWidget,
          );
        }
        expect(label.contains('が不足'), shortages.isNotEmpty, reason: label);
        final resolved =
            next != null && shortages.isEmpty && base.shortages.isNotEmpty;
        expect(label.contains('不足を解消'), resolved, reason: label);
        expect(
          within(option, find.text('解消')),
          resolved ? findsOneWidget : findsNothing,
        );
      }
      semantics.dispose();
    });
  }

  test('候補の試験は、不足・解消・不足なし・建設不可のすべてを通る', () {
    final seen = <String>{};
    for (final (state, plot) in candidateCases.values) {
      for (final type in TurnDistrictType.values) {
        final (base, next) = candidateLedgers(state, plot, type);
        seen.add(
          next == null
              ? 'impossible'
              : next.shortages.isNotEmpty
              ? 'short'
              : base.shortages.isNotEmpty
              ? 'resolved'
              : 'supplied',
        );
      }
    }
    expect(seen, {'impossible', 'short', 'resolved', 'supplied'});
  });

  testWidgets('建てられない地区をタップすると、メニューを開いたまま理由を出す', (tester) async {
    final semantics = tester.ensureSemantics();
    final (controller, repository) = await show(tester, planning());
    await openTile(tester, 7);
    await tester.tap(key('turn-radial-build-iceMine'));
    await tester.pump();
    expect(key('turn-unavailable-hint'), findsOneWidget);
    expect(find.text('採氷：氷・鉱床のみ'), findsOneWidget);
    expect(
      tester.getSemantics(key('turn-radial-build-iceMine')).label,
      contains('氷層か鉱床にだけ建てられます'),
    );
    expect(key('turn-radial-close'), findsOneWidget);
    await tester.tap(key('turn-radial-build-residence'));
    await tester.pump();
    expect(find.text('居住：建設済み'), findsOneWidget);
    expect(
      tester.getSemantics(key('turn-radial-build-residence')).label,
      contains('すでに同じ地区があります'),
    );
    expect(controller.state!.plan, TurnPlan.empty);
    expect(repository.saves, 0);
    await tester.sendKeyEvent(LogicalKeyboardKey.escape);
    await tester.pump();
    expect(key('turn-unavailable-hint'), findsNothing);
    expect(key('turn-radial-close'), findsNothing);
    semantics.dispose();
  });

  testWidgets('箱庭のメニューは、開いた区画を読み上げに通知する', (tester) async {
    final semantics = tester.ensureSemantics();
    await show(tester, planning());
    await openTile(tester, 7);
    expect(
      tester.getSemantics(key('turn-radial-close')),
      isSemantics(isLiveRegion: true, isButton: true, hasTapAction: true),
    );
    expect(
      tester.getSemantics(key('turn-radial-close')).label,
      contains('区画8'),
    );
    semantics.dispose();
  });

  testWidgets('中心を選ぶまでは中心の指定を、選んだ後は計画の解除を優先する', (tester) async {
    TurnGameState compact(int? center) => playRoute(4).copyWith(
      openingSeen: true,
      reportAcknowledged: true,
      plan: build(
        7,
        workshop,
        doctrine: DoctrineId.compactCore,
        center: center,
      ),
    );
    await show(tester, compact(null));
    await openTile(tester, 7);
    expect(key('turn-radial-set-center'), findsOneWidget);
    expect(key('turn-radial-remove'), findsNothing);
    await tester.pumpWidget(const SizedBox.shrink());

    final (controller, _) = await show(tester, compact(8));
    await openTile(tester, 13);
    expect(key('turn-radial-set-center'), findsOneWidget);
    await press(tester, 'turn-radial-close');
    await openTile(tester, 7);
    expect(key('turn-radial-set-center'), findsNothing);
    await press(tester, 'turn-radial-remove');
    expect(controller.state!.plan.construction, isNull);
    expect(controller.state!.plan.compactCenter, 8);
  });

  testWidgets('目標を達成していても、不足があればルナは困った顔になる', (tester) async {
    MinaExpression face() => tester
        .widget<MinaAvatar>(
          find.descendant(
            of: key('turn-hud-luna-badge'),
            matching: find.byType(MinaAvatar),
          ),
        )
        .expression;
    // The recorded route first meets the goal on turn 32.
    final met = playRoute(9)
        .copyWith(openingSeen: true, reportAcknowledged: true);
    expect(met.goalFirstMetTurn, isNotNull);
    expect(TurnResolver.outlook(met.city).shortages, isEmpty);
    await show(tester, met);
    expect(face(), MinaExpression.delight);
    await tester.pumpWidget(const SizedBox.shrink());

    // Giving up a power plant leaves the districts without enough power.
    final short = met.copyWith(plan: build(19, residence));
    expect(
      TurnResolver.forecast(short, short.plan).report!.ledger.shortages,
      isNotEmpty,
    );
    await show(tester, short);
    expect(face(), MinaExpression.sorrow);
  });

  group('答えるまで進めない案内', () {
    void expectBlocked(WidgetTester tester) {
      for (final label in ['区画と建設', '収支・備蓄・目標']) {
        expect(find.semantics.byLabel(label), findsNothing, reason: label);
      }
      final rail = tester.element(key('turn-edge-rail'));
      var excluded = false;
      rail.visitAncestorElements((element) {
        final widget = element.widget;
        excluded = widget is ExcludeFocus && widget.excluding;
        return !excluded;
      });
      expect(excluded, isTrue);
    }

    testWidgets('導入・報告・復旧の間は、街へフォーカスも読み上げも届かない', (tester) async {
      final semantics = tester.ensureSemantics();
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
        expectBlocked(tester);
        final city = tester.element(key('turn-edge-rail'));
        final excluded = city.findAncestorWidgetOfExactType<ExcludeFocus>()!;
        for (var i = 0; i < 6; i++) {
          await tester.sendKeyEvent(LogicalKeyboardKey.tab);
          await tester.pump();
          expect(
            primaryFocus!.context!
                .findAncestorWidgetOfExactType<ExcludeFocus>(),
            isNot(same(excluded)),
            reason: button,
          );
        }
        await tester.sendKeyEvent(LogicalKeyboardKey.escape);
        await tester.pump();
        expect(key(button), findsOneWidget, reason: 'Escでは閉じない');
        await tester.pumpWidget(const SizedBox.shrink());
      }
      // Without a notice the same controls are read aloud again.
      await show(tester, planning());
      expect(find.semantics.byLabel('区画と建設'), findsOneWidget);
      semantics.dispose();
    });

    testWidgets('結果の表示中にEscを押しても、裏のポップアウトは閉じない', (tester) async {
      final semantics = tester.ensureSemantics();
      await show(
        tester,
        playRoute(16).copyWith(openingSeen: true, reportAcknowledged: true),
      );
      await press(tester, 'turn-result-city');
      await press(tester, 'turn-tab-balance');
      await press(tester, 'turn-show-result');
      expectBlocked(tester);
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      expect(key('turn-result-city'), findsOneWidget);
      expect(key('turn-panel-balance'), findsOneWidget);
      // A dialog above the result still closes, and only that one.
      await press(tester, 'turn-result-restart');
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      expect(key('turn-restart-cancel'), findsNothing);
      expect(key('turn-result-city'), findsOneWidget);
      // Back in the city, Escape closes the popout again.
      await press(tester, 'turn-result-city');
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      expect(key('turn-popout'), findsNothing);
      semantics.dispose();
    });

    testWidgets('競合の案内中にEscを押しても、裏のポップアウトは閉じない', (tester) async {
      final semantics = tester.ensureSemantics();
      final (controller, repository) = await show(tester, planning());
      await press(tester, 'turn-tab-plot');
      repository.failure = const SaveConflictException('changed');
      await press(tester, 'turn-build-workshop');
      expect(controller.hasConflict, isTrue);
      expectBlocked(tester);
      await tester.sendKeyEvent(LogicalKeyboardKey.escape);
      await tester.pump();
      expect(key('turn-panel-plot'), findsOneWidget);
      expect(find.textContaining('読み込み直すか'), findsOneWidget);
      semantics.dispose();
    });
  });

  testWidgets('小さい画面と文字2倍でも、パネルを開いたまま保存をやり直せる', (tester) async {
    final (controller, repository) = await show(
      tester,
      planning(),
      size: const Size(667, 375),
      scale: 2,
    );
    await press(tester, 'turn-tab-plot');
    repository.failure = StateError('disk full');
    await press(tester, 'turn-build-workshop');
    expect(controller.state!.plan, TurnPlan.empty);
    expect(key('turn-panel-plot'), findsOneWidget);
    expect(find.textContaining('前の状態を保持しています'), findsOneWidget);
    expect(key('turn-retry').hitTestable(), findsOneWidget);
    repository.failure = null;
    await press(tester, 'turn-retry');
    expect(controller.state!.plan, build(12, workshop));
    expect(key('turn-retry'), findsNothing);
    expect(key('turn-panel-plot'), findsOneWidget);
  });

  testWidgets('予測の中で確定の保存に失敗しても、その場でやり直せる', (tester) async {
    final (controller, repository) = await show(
      tester,
      planning(recordedRoute.first),
      size: const Size(667, 375),
      scale: 2,
    );
    await press(tester, 'turn-forecast');
    repository.failure = StateError('disk full');
    await press(tester, 'turn-forecast-confirm');
    expect(controller.state!.turn, 25);
    expect(key('turn-forecast-confirm'), findsOneWidget, reason: '予測は開いたまま');
    expect(find.textContaining('前の状態を保持しています'), findsOneWidget);
    expect(key('turn-retry').hitTestable(), findsOneWidget);
    repository.failure = null;
    await press(tester, 'turn-retry');
    expect(controller.state!.turn, 26);
    expect(repository.saves, 1);
    expect(key('turn-forecast-confirm'), findsNothing);
    expect(key('turn-report-acknowledge'), findsOneWidget);
  });

  testWidgets('将来の拡張枠は、設定したときだけ案内つきで出る', (tester) async {
    await show(tester, planning());
    expect(key('turn-future-research'), findsNothing);
    await press(tester, 'turn-hud-settings-button');
    await press(tester, 'turn-hud-future-toggle');
    await press(tester, 'turn-popout-close');
    await press(tester, 'turn-future-research');
    expect(find.text('研究ツリーは、今後の開発で追加予定です'), findsOneWidget);
  });

  group('画面サイズと文字倍率', () {
    const sizes = [Size(667, 375), Size(844, 390), Size(1280, 800)];
    for (final size in sizes) {
      for (final scale in [1.0, 1.3, 2.0]) {
        final name = '${size.width.toInt()}×${size.height.toInt()} 文字$scale倍';
        testWidgets(name, (tester) async {
          await _playThrough(tester, size, scale);
        });
      }
    }

    testWidgets('縦向きでも操作できる', (tester) async {
      await _playThrough(tester, const Size(390, 844), 1);
    });
  });
}

/// Every phase, tab and dialog must lay out without overflow (the framework
/// reports overflow as a test failure) and keep its buttons usable.
Future<void> _playThrough(WidgetTester tester, Size size, double scale) async {
  final (controller, _) = await show(tester, null, size: size, scale: scale);

  void usable(Iterable<String> names) {
    final rects = <String, Rect>{};
    for (final name in names) {
      final rect = tester.getRect(key(name));
      expect(key(name).hitTestable(), findsOneWidget, reason: name);
      expect(rect.width, greaterThanOrEqualTo(44), reason: name);
      expect(rect.height, greaterThanOrEqualTo(44), reason: name);
      expect(
        (Offset.zero & size).contains(rect.topLeft) &&
            rect.right <= size.width &&
            rect.bottom <= size.height,
        isTrue,
        reason: '$name $rect',
      );
      for (final MapEntry(key: other, value: otherRect) in rects.entries) {
        expect(
          rect.deflate(.01).overlaps(otherRect),
          isFalse,
          reason: '$name / $other',
        );
      }
      rects[name] = rect;
    }
  }

  // Menus are closed by default; clearing appears once there is a plan.
  const planningButtons = [
    'turn-toggle-map',
    'turn-tab-plot',
    'turn-tab-doctrine',
    'turn-tab-balance',
    'turn-hud-settings-button',
    'turn-hud-luna-badge',
    'turn-forecast',
    'turn-confirm',
  ];
  const plannedButtons = [...planningButtons, 'turn-clear-plan'];

  usable(['turn-opening-finish']);
  final speech = tester.getRect(key('mission-dialogue-scroll'));
  expect(speech.height, greaterThanOrEqualTo(40), reason: '本文を読む場所');
  await press(tester, 'turn-opening-finish');
  usable(planningButtons);

  final doctrine = TurnResolver.doctrineCandidates(controller.state!)
      .firstWhere((id) => id.name != 'compactCore');
  await press(tester, 'turn-doctrine-${doctrine.name}');
  await press(tester, 'turn-tab-plot');
  await selectPlot(tester, 10);
  await press(tester, 'turn-build-residence');
  expect(controller.state!.plan.construction, isNotNull);
  usable(plannedButtons);
  final map = tester.getRect(key('turn-scene-plan'));
  expect(map.top, greaterThan(0));

  await press(tester, 'turn-toggle-map');
  for (final plot in [0, 4, 12, 20, 24]) {
    await press(tester, 'turn-map-plot-$plot');
    final cell = tester.getRect(key('turn-map-plot-$plot'));
    expect(cell.shortestSide, greaterThanOrEqualTo(44));
    expectPlotHeader(plot);
  }
  await press(tester, 'turn-toggle-map');
  await press(tester, 'turn-tab-balance');
  usable(plannedButtons);

  await press(tester, 'turn-forecast');
  usable(['turn-forecast-close', 'turn-forecast-confirm']);
  expect(
    tester.getRect(key('turn-dialog-scroll')).height,
    greaterThanOrEqualTo(60),
  );
  await press(tester, 'turn-forecast-confirm');
  usable(['turn-report-acknowledge']);
  await press(tester, 'turn-report-acknowledge');

  await press(tester, 'turn-status-expand-toggle');
  usable(['turn-status-expand-toggle', 'turn-status-detail-close']);
  await press(tester, 'turn-status-detail-close');
  await press(tester, 'turn-hud-settings-button');
  await press(tester, 'turn-restart');
  usable(['turn-restart-cancel', 'turn-restart-confirm']);
  await press(tester, 'turn-restart-cancel');

  // The remaining turns are stored directly; only the ending is laid out.
  while (!controller.state!.isEnded) {
    final state = controller.state!;
    final candidates = TurnResolver.doctrineCandidates(state);
    await controller.updatePlan(
      expectedTurn: state.turn,
      plan: TurnPlan(
        doctrineId: candidates.firstOrNull,
        compactCenter: candidates.firstOrNull?.name == 'compactCore'
            ? 12
            : null,
      ),
    );
    await controller.confirmTurn(expectedTurn: state.turn);
  }
  await tester.pump();
  await press(tester, 'turn-report-acknowledge');
  usable(['turn-result-city', 'turn-result-restart']);
  await press(tester, 'turn-result-city');
  expect(key('turn-forecast'), findsNothing);
  usable([
    'turn-show-result',
    'turn-toggle-map',
    'turn-tab-balance',
    'turn-hud-luna-badge',
  ]);
}
