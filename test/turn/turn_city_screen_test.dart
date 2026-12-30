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

/// Every balance that reads differently, and whether it ends below zero.
Map<String, bool> expectedChanges(TurnLedger base, TurnLedger next) => {
  for (final (label, from, to) in [
    ('水', base.waterBalance, next.waterBalance),
    ('食料', base.foodBalance, next.foodBalance),
    ('機材', base.equipmentBalance, next.equipmentBalance),
    ('電力', base.powerBalance, next.powerBalance),
  ])
    if (formatBalance(from) != formatBalance(to))
      '$label ${formatBalance(from)} → ${formatBalance(to)}': to < 0,
  if (base.capacity != next.capacity)
    '定員 ${formatTenths(base.capacity)}万 → ${formatTenths(next.capacity)}万':
        false,
};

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
    expect(
      find.textContaining(
        '→ ${formatPeople(expected.report!.ledger.residentsAfter)}',
      ),
      findsWidgets,
    );
    await press(tester, 'turn-forecast-confirm');
    expect(controller.state!.turn, 26);
    expect(
      controller.state!.toJson(),
      expected.projection!.nextState.toJson(),
      reason: '予測と確定は同じ結果になる',
    );
    expect(
      find.textContaining('25ターン目の報告', findRichText: true),
      findsOneWidget,
    );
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
    expect(find.text('今回は建設しない'), findsNWidgets(2));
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
      expect(find.text(shortageText(shortage)), findsOneWidget);
    }
  });

  testWidgets('建てられない地区は理由を示し、建て替え先は地図とパネルに出す', (tester) async {
    final (controller, _) = await show(tester, planning());
    await selectPlot(tester, 7);
    expect(arcadia.terrainAt(7), isNot(anyOf('ice', 'mineral')));
    expect(find.text('氷層か鉱床にだけ建てられます'), findsOneWidget);
    await tester.ensureVisible(key('turn-build-iceMine'));
    await tester.tap(key('turn-build-iceMine'));
    await tester.pump();
    expect(controller.state!.plan, TurnPlan.empty);

    await press(tester, 'turn-build-workshop');
    expect(key('turn-scene-plan'), findsOneWidget);
    expect(find.textContaining('区画8の居住地区を工房地区へ建て替え'), findsWidgets);
    await press(tester, 'turn-remove-construction');
    expect(controller.state!.plan, TurnPlan.empty);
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
    expect(
      find.textContaining('40ターン目までの結果', findRichText: true),
      findsOneWidget,
    );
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
    final (controller, _) = await show(tester, planning());
    await press(tester, 'turn-tab-doctrine');
    for (final id in TurnResolver.doctrineCandidates(controller.state!)) {
      expect(
        find.descendant(
          of: key('turn-doctrine-${id.name}'),
          matching: find.text(doctrineBonusText(id)),
        ),
        findsOneWidget,
      );
    }
    expect(find.textContaining('必要量：働き手'), findsWidgets);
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
    expect(
      find.textContaining('25ターン目の報告', findRichText: true),
      findsOneWidget,
    );
    expect(find.textContaining('試作目標まで', findRichText: true), findsOneWidget);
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
    expect(find.textContaining('区画14  '), findsOneWidget);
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
        for (final text in expectedChanges(base, next).keys) {
          expect(label, contains(text));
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
        final arrows = find.descendant(
          of: option,
          matching: find.textContaining(RegExp('^(定員|水|食料|機材|電力) .*→')),
        );
        final expected = next == null
            ? const <String, bool>{}
            : expectedChanges(base, next);
        expect(arrows, findsNWidgets(expected.length));
        for (final MapEntry(key: text, value: deficit) in expected.entries) {
          final line = find.descendant(of: option, matching: find.text(text));
          expect(line, findsOneWidget);
          // A warning is a color and an icon, never the color alone.
          expect(
            tester.widget<Text>(line).style!.color == hudCoral,
            deficit,
            reason: text,
          );
          expect(
            find.descendant(
              of: find
                  .ancestor(of: line, matching: find.byType(DecoratedBox))
                  .first,
              matching: find.byIcon(Icons.warning_amber_rounded),
            ),
            deficit ? findsOneWidget : findsNothing,
            reason: text,
          );
        }
        expect(
          find.descendant(of: option, matching: find.textContaining('が不足')),
          next == null || next.shortages.isEmpty
              ? findsNothing
              : findsOneWidget,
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
    final (controller, repository) = await show(tester, planning());
    await openTile(tester, 7);
    await tester.tap(key('turn-radial-build-iceMine'));
    await tester.pump();
    expect(key('turn-unavailable-hint'), findsOneWidget);
    expect(find.text('採氷地区：氷層か鉱床にだけ建てられます'), findsOneWidget);
    expect(key('turn-radial-close'), findsOneWidget);
    await tester.tap(key('turn-radial-build-residence'));
    await tester.pump();
    expect(find.text('居住地区：すでに同じ地区があります'), findsOneWidget);
    expect(controller.state!.plan, TurnPlan.empty);
    expect(repository.saves, 0);
    await tester.sendKeyEvent(LogicalKeyboardKey.escape);
    await tester.pump();
    expect(key('turn-unavailable-hint'), findsNothing);
    expect(key('turn-radial-close'), findsNothing);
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
    expect(
      find.text('${plotName(plot)}  ${terrainName(arcadia, plot)}'),
      findsOneWidget,
    );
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
