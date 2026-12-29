import 'package:flutter/material.dart';
import 'package:flutter_scene/scene.dart' as fs;
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/rendering/city_game_models.dart';
import 'package:mars_terraforming/rendering/city_scene.dart';

const _skip = Key('city-construction-skip');

List<ScenePlot> _plots(Map<int, String> districts, {int level = 1}) => [
  for (var index = 0; index < 25; index++)
    ScenePlot(
      index: index,
      terrain: 'plain',
      terrainName: '平地',
      districtId: districts[index],
      districtName: districts[index],
      level: districts.containsKey(index) ? level : 0,
    ),
];

Widget _city({
  Map<int, String> districts = const {},
  int level = 1,
  int selected = -1,
  String cityId = 'mars_test',
  bool reduceMotion = false,
  bool animate = true,
  bool paused = false,
  Object? world,
  List<SceneBuilding> legacy = const [],
  ValueChanged<int>? onPlot,
}) => MaterialApp(
  home: MediaQuery(
    data: MediaQueryData(disableAnimations: reduceMotion),
    child: Center(
      child: SizedBox(
        width: 700,
        height: 500,
        child: CityScene(
          cityId: cityId,
          cityName: '試験都市',
          earth: false,
          columns: 5,
          rows: 5,
          plots: _plots(districts, level: level),
          selectedPlot: selected,
          adjacentPlots: const {},
          onPlotSelected: onPlot ?? (_) {},
          renderScene: false,
          legacyBuildings: legacy,
          enableConstructionAnimation: animate,
          pauseConstructionAnimation: paused,
          sceneResetKey: world,
        ),
      ),
    ),
  ),
);

void main() {
  testWidgets('追加した引数は省略でき、既定では有効になる', (tester) async {
    final scene = CityScene(
      cityId: 'c',
      cityName: 'c',
      earth: true,
      columns: 1,
      rows: 1,
      plots: const [],
      selectedPlot: -1,
      adjacentPlots: const {},
      onPlotSelected: (_) {},
    );
    expect(scene.enableGlbModels, isTrue);
    expect(scene.enableConstructionAnimation, isTrue);
    expect(scene.pauseConstructionAnimation, isFalse);
    expect(scene.sceneResetKey, isNull);
  });

  testWidgets('3Dを使わない地図はGLBを読み込まない', (tester) async {
    final loaded = <String>[];
    CityGameModels.debugLoader = (path) async {
      loaded.add(path);
      return fs.Node();
    };
    addTearDown(() => CityGameModels.debugLoader = null);
    await tester.pumpWidget(_city(districts: {12: 'solar'}));
    await tester.pumpWidget(_city(districts: {12: 'greenhouse'}));
    await tester.pumpAndSettle();
    await tester.pumpWidget(_city(cityId: 'other'));
    await tester.pumpAndSettle();
    expect(loaded, isEmpty);
  });

  testWidgets('初回表示と都市の切替では演出を始めない', (tester) async {
    await tester.pumpWidget(_city(districts: {12: 'solar'}));
    expect(find.byKey(_skip), findsNothing);
    await tester.pumpWidget(
      _city(cityId: 'other', districts: {3: 'solar', 12: 'greenhouse'}),
    );
    expect(find.byKey(_skip), findsNothing);
    expect(tester.hasRunningAnimations, isFalse);
  });

  testWidgets('完成後だけ動き、終わると描画更新を止める', (tester) async {
    await tester.pumpWidget(_city());
    await tester.pumpWidget(_city(districts: {12: 'solar'}));
    expect(find.byKey(_skip).hitTestable(), findsOneWidget);
    expect(tester.hasRunningAnimations, isTrue);
    await tester.pump(const Duration(milliseconds: 16));
    // 親の再描画だけでは、演出の開始点へ戻らない。
    for (var i = 0; i < 24; i++) {
      await tester.pumpWidget(_city(districts: {12: 'solar'}));
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(find.byKey(_skip), findsNothing);
    expect(tester.hasRunningAnimations, isFalse);
    expect(tester.takeException(), isNull);
  });

  testWidgets('スキップは44px以上の操作領域を持ち、すぐ完成させる', (tester) async {
    final semantics = tester.ensureSemantics();
    await tester.pumpWidget(_city());
    await tester.pumpWidget(_city(districts: {6: 'solar', 12: 'greenhouse'}));
    final size = tester.getSize(find.byKey(_skip));
    expect(size.width, greaterThanOrEqualTo(44));
    expect(size.height, greaterThanOrEqualTo(44));
    expect(
      tester.getSemantics(find.bySemanticsLabel('建築の演出をスキップ')),
      matchesSemantics(label: '建築の演出をスキップ', isButton: true, hasTapAction: true),
    );
    await tester.tap(find.byKey(_skip));
    await tester.pump();
    expect(find.byKey(_skip), findsNothing);
    expect(tester.hasRunningAnimations, isFalse);
    // 完成済みの状態が再び届いても、演出は戻らない。
    await tester.pumpWidget(_city(districts: {6: 'solar', 12: 'greenhouse'}));
    expect(find.byKey(_skip), findsNothing);
    semantics.dispose();
  });

  testWidgets('初回のタップは選択だけを行い、選択済みの再タップで飛ばす', (tester) async {
    final taps = <int>[];
    final plot = find.byKey(const Key('plot-mars_test-12'));
    Widget city(int selected) =>
        _city(districts: {12: 'solar'}, selected: selected, onPlot: taps.add);
    await tester.pumpWidget(_city());
    await tester.pumpWidget(city(-1));
    await tester.tap(plot);
    await tester.pump();
    expect(taps, [12]);
    expect(find.byKey(_skip), findsOneWidget);
    await tester.pumpWidget(city(12));
    await tester.tap(find.byKey(const Key('plot-mars_test-11')));
    await tester.pump();
    expect(find.byKey(_skip), findsOneWidget);
    await tester.tap(plot);
    await tester.pump();
    expect(taps, [12, 11, 12]);
    expect(find.byKey(_skip), findsNothing);
  });

  testWidgets('視差効果を減らす設定では演出なしで反映する', (tester) async {
    await tester.pumpWidget(_city(reduceMotion: true));
    await tester.pumpWidget(
      _city(reduceMotion: true, districts: {12: 'solar'}),
    );
    expect(find.byKey(_skip), findsNothing);
    expect(tester.hasRunningAnimations, isFalse);
  });

  testWidgets('再生中に設定を変えると、その場で完成させる', (tester) async {
    await tester.pumpWidget(_city());
    await tester.pumpWidget(_city(districts: {12: 'solar'}));
    expect(find.byKey(_skip), findsOneWidget);
    await tester.pumpWidget(
      _city(reduceMotion: true, districts: {12: 'solar'}),
    );
    expect(find.byKey(_skip), findsNothing);
    await tester.pumpWidget(_city(districts: {12: 'greenhouse'}));
    expect(find.byKey(_skip), findsOneWidget);
    await tester.pumpWidget(
      _city(animate: false, districts: {12: 'greenhouse'}),
    );
    expect(find.byKey(_skip), findsNothing);
    expect(tester.hasRunningAnimations, isFalse);
  });

  testWidgets('一時停止中は待ち、解除してから再生する', (tester) async {
    await tester.pumpWidget(_city());
    await tester.pumpWidget(_city(paused: true, districts: {12: 'solar'}));
    await tester.pump(const Duration(seconds: 5));
    expect(find.byKey(_skip), findsNothing);
    expect(tester.hasRunningAnimations, isFalse);
    await tester.pumpWidget(_city(districts: {12: 'solar'}));
    expect(find.byKey(_skip), findsOneWidget);
    await tester.pumpAndSettle();
    expect(find.byKey(_skip), findsNothing);
  });

  testWidgets('同じ都市で世界だけが替わると演出せず、次の建設から動く', (tester) async {
    await tester.pumpWidget(_city(world: 'a', districts: {12: 'solar'}));
    await tester.pumpWidget(_city(world: 'b', districts: {12: 'greenhouse'}));
    expect(find.byKey(_skip), findsNothing);
    expect(tester.hasRunningAnimations, isFalse);
    await tester.pumpWidget(_city(world: 'b', districts: {12: 'workshop'}));
    expect(find.byKey(_skip), findsOneWidget);
    // 再生中や一時停止中の演出も、次の世界へ持ち越さない。
    await tester.pumpWidget(
      _city(world: 'b', districts: {12: 'workshop'}, paused: true),
    );
    await tester.pumpWidget(_city(world: 'c', districts: {12: 'workshop'}));
    expect(find.byKey(_skip), findsNothing);
    expect(tester.hasRunningAnimations, isFalse);
    expect(tester.takeException(), isNull);
  });

  testWidgets('再生中の都市切替と画面の破棄で、演出を残さない', (tester) async {
    await tester.pumpWidget(_city());
    await tester.pumpWidget(_city(districts: {12: 'solar'}));
    await tester.pumpWidget(_city(cityId: 'other', districts: {12: 'solar'}));
    expect(find.byKey(_skip), findsNothing);
    await tester.pumpWidget(_city(cityId: 'other', districts: {1: 'solar'}));
    expect(find.byKey(_skip), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    expect(tester.hasRunningAnimations, isFalse);
    expect(tester.takeException(), isNull);
  });

  testWidgets('新設、建て替え、新設と続けても、毎回動いて毎回止まる', (tester) async {
    const cycles = <Map<int, String>>[
      {12: 'solar'},
      {12: 'greenhouse'},
      {6: 'solar', 12: 'greenhouse'},
    ];
    await tester.pumpWidget(_city());
    for (final districts in cycles) {
      await tester.pumpWidget(_city(districts: districts));
      expect(find.byKey(_skip), findsOneWidget);
      expect(tester.hasRunningAnimations, isTrue);
      final frames = await tester.pumpAndSettle(
        const Duration(milliseconds: 16),
      );
      // 前回の経過時間を持ち越すと、途中を飛ばして早く終わる。
      expect(frames, inInclusiveRange(2200 ~/ 16, 2400 ~/ 16));
      expect(find.byKey(_skip), findsNothing);
      expect(tester.hasRunningAnimations, isFalse);
      expect(tester.takeException(), isNull);
    }
    // スキップ、一時停止、都市切替の後も同じ時計で再開できる。
    await tester.pumpWidget(_city(districts: {12: 'workshop'}));
    await tester.tap(find.byKey(_skip));
    await tester.pump();
    expect(tester.hasRunningAnimations, isFalse);
    await tester.pumpWidget(_city(districts: {12: 'solar'}));
    await tester.pumpWidget(_city(districts: {12: 'solar'}, paused: true));
    expect(tester.hasRunningAnimations, isFalse);
    await tester.pumpWidget(_city(districts: {12: 'solar'}));
    expect(tester.hasRunningAnimations, isTrue);
    await tester.pumpWidget(_city(cityId: 'other'));
    expect(tester.hasRunningAnimations, isFalse);
    await tester.pumpWidget(_city(cityId: 'other', districts: {1: 'solar'}));
    expect(tester.hasRunningAnimations, isTrue);
    // 再生中に破棄しても、時計を残さない。
    await tester.pumpWidget(const SizedBox());
    expect(tester.hasRunningAnimations, isFalse);
    expect(tester.takeException(), isNull);
  });

  testWidgets('研究施設の完成も同じ操作で飛ばせる', (tester) async {
    SceneBuilding lab(SceneWorkState work) => SceneBuilding(
      id: 'b-1',
      catalogId: 'R01',
      name: '分析所',
      slotIndex: 0,
      workState: work,
    );
    await tester.pumpWidget(_city(legacy: [lab(SceneWorkState.building)]));
    await tester.pumpWidget(_city(legacy: [lab(SceneWorkState.none)]));
    expect(find.byKey(_skip), findsOneWidget);
    await tester.tap(find.byKey(_skip));
    await tester.pump();
    expect(find.byKey(_skip), findsNothing);
  });
}
