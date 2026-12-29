import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/application/turn/turn_game_controller.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/save_repository.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';
import 'package:mars_terraforming/infrastructure/key_value_save_store.dart';
import 'package:mars_terraforming/presentation/turn/turn_app.dart';
import 'package:mars_terraforming/presentation/turn/turn_format.dart';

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

Finder key(String value) => find.byKey(Key(value));

TurnGameState planning([TurnPlan plan = TurnPlan.empty]) =>
    newWorld().copyWith(openingSeen: true, plan: plan);

Future<(TurnGameController, MemoryRepository)> show(
  WidgetTester tester,
  TurnGameState? state, {
  Size size = const Size(1280, 800),
  double scale = 1,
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
  final repository = MemoryRepository(state?.toJson());
  final controller = TurnGameController(repository);
  addTearDown(controller.dispose);
  await controller.initialize();
  await tester.pumpWidget(TurnApp(controller: controller, renderScene: false));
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
    expect(
      tester.widget<FilledButton>(key('turn-confirm')).onPressed,
      isNull,
      reason: 'ドクトリンを選ぶまで確定できない',
    );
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

  const planningButtons = [
    'turn-toggle-map',
    'turn-tab-plot',
    'turn-tab-doctrine',
    'turn-tab-balance',
    'turn-clear-plan',
    'turn-forecast',
    'turn-confirm',
  ];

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
  usable(planningButtons);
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
  usable(planningButtons);

  await press(tester, 'turn-forecast');
  usable(['turn-forecast-close', 'turn-forecast-confirm']);
  expect(
    tester.getRect(key('turn-dialog-scroll')).height,
    greaterThanOrEqualTo(60),
  );
  await press(tester, 'turn-forecast-confirm');
  usable(['turn-report-acknowledge']);
  await press(tester, 'turn-report-acknowledge');

  await press(tester, 'turn-tab-balance');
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
  usable(['turn-show-result', 'turn-toggle-map', 'turn-tab-balance']);
}
