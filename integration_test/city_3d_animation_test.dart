import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_scene/scene.dart' as fs;
import 'package:flutter_test/flutter_test.dart';
import 'package:integration_test/integration_test.dart';
import 'package:mars_terraforming/rendering/city_construction_animator.dart';
import 'package:mars_terraforming/rendering/city_game_models.dart';
import 'package:mars_terraforming/rendering/city_model_catalog.dart';
import 'package:mars_terraforming/rendering/city_scene.dart';
import 'package:vector_math/vector_math.dart' as vm;

const _skip = Key('city-construction-skip');
const _movingLayer = '建築中の動的な層';

/// The same bundled models as the app, with every request recorded.
var _loads = <String>[], _releases = <String>[], _failures = <String>[];

typedef _District = ({String id, int level, String? style});
typedef _City = ({
  String id,
  bool earth,
  bool moon,
  Map<int, _District> districts,
  List<SceneBuilding> facilities,
  Map<int, List<SceneBuilding>> onPlots,
});

_District _d(String id, {int level = 1, String? style}) =>
    (id: id, level: level, style: style);

_City _city(
  String id, {
  bool earth = false,
  bool moon = false,
  Map<int, _District> districts = const {},
  List<SceneBuilding> facilities = const [],
  Map<int, List<SceneBuilding>> onPlots = const {},
}) => (
  id: id,
  earth: earth,
  moon: moon,
  districts: districts,
  facilities: facilities,
  onPlots: onPlots,
);

/// The five kinds of M1, with both habitats.
final _m1 = {
  6: _d('mars_habitat', style: 'dome'),
  8: _d('mars_habitat', style: 'underground'),
  11: _d('turn_ice_mine'),
  12: _d('greenhouse'),
  13: _d('turn_workshop'),
  17: _d('solar'),
};

String _terrainOf(_City city, int index) => switch (index) {
  1 => city.earth ? 'coast' : 'crater',
  3 => 'ridge',
  11 when !city.earth => 'ice',
  15 => 'mineral',
  20 when !city.earth => 'ice',
  _ => 'plain',
};

List<ScenePlot> _plotsOf(_City city) => [
  for (var index = 0; index < 25; index++)
    ScenePlot(
      index: index,
      terrain: _terrainOf(city, index),
      terrainName: '試験地形',
      districtId: city.districts[index]?.id,
      districtName: city.districts[index]?.id,
      habitatStyle: city.districts[index]?.style,
      level: city.districts[index]?.level ?? 0,
      buildings: city.onPlots[index] ?? const [],
    ),
];

Iterable<fs.Node> _all(fs.Node node) sync* {
  yield node;
  for (final child in node.children) {
    yield* _all(child);
  }
}

/// Hidden parents hide their children too.
Iterable<fs.Node> _visible(fs.Node node) sync* {
  if (!node.visible) return;
  yield node;
  for (final child in node.children) {
    yield* _visible(child);
  }
}

bool _isAuthored(fs.Node node) =>
    CityModelCatalog.find(node.name) != null &&
    node.children.isNotEmpty &&
    node.children.first.name != '工事の簡易模型';

void main() {
  final binding = IntegrationTestWidgetsFlutterBinding.ensureInitialized();

  setUpAll(() async {
    await SystemChrome.setPreferredOrientations([
      DeviceOrientation.landscapeLeft,
      DeviceOrientation.landscapeRight,
    ]);
    await SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky);
  });

  setUp(() {
    // Late replies of a failed test must not reach the next one.
    final loads = _loads = [], releases = _releases = [];
    final failures = _failures = [];
    CityGameModels.debugLoader = (path) async {
      loads.add(path);
      try {
        return await fs.loadScene(path);
      } catch (error) {
        failures.add('$path: $error');
        rethrow;
      }
    };
    CityGameModels.debugReleaser = (path) {
      releases.add(path);
      fs.releaseScene(path);
    };
  });

  tearDown(() {
    CityGameModels.debugLoader = null;
    CityGameModels.debugReleaser = null;
  });

  final taps = <int>[];
  var selected = -1, launches = 0;

  Future<void> show(
    WidgetTester tester,
    _City city, {
    bool reduceMotion = false,
  }) => tester.pumpWidget(
    MaterialApp(
      debugShowCheckedModeBanner: false,
      home: Builder(
        builder: (context) => MediaQuery(
          data: MediaQuery.of(context)
              .copyWith(disableAnimations: reduceMotion),
          child: Scaffold(
            body: CityScene(
              key: ValueKey(launches),
              cityId: city.id,
              cityName: '試験都市',
              earth: city.earth,
              moon: city.moon,
              columns: 5,
              rows: 5,
              plots: _plotsOf(city),
              selectedPlot: selected,
              adjacentPlots: const {},
              onPlotSelected: taps.add,
              legacyBuildings: city.facilities,
            ),
          ),
        ),
      ),
    ),
  );

  fs.Scene sceneOf(WidgetTester tester) =>
      tester.widget<fs.SceneView>(find.byType(fs.SceneView)).scene!;

  List<fs.Node> authored(WidgetTester tester) =>
      _all(sceneOf(tester).root).where(_isAuthored).toList();

  /// Waits for the renderer and for every model requested so far.
  Future<void> ready(WidgetTester tester) async {
    final wait = Stopwatch()..start();
    var quiet = 0, seen = -1;
    while (quiet < 8 && wait.elapsed.inSeconds < 60) {
      await tester.pump(const Duration(milliseconds: 100));
      final started = find.byType(fs.SceneView).evaluate().isNotEmpty;
      final arrived = started ? authored(tester).length : -1;
      quiet = started && arrived > 0 && arrived == seen ? quiet + 1 : 0;
      seen = arrived;
    }
    expect(find.byType(fs.SceneView), findsOneWidget);
    expect(find.textContaining('3Dを開始できない'), findsNothing);
    expect(_failures, isEmpty);
    expect(tester.takeException(), isNull);
  }

  Future<List<int>> shot(WidgetTester tester, String name) async {
    await tester.pump();
    return binding.takeScreenshot('i73-ios-$name');
  }

  void expectIdle(WidgetTester tester) {
    expect(find.byKey(_skip), findsNothing);
    expect(tester.hasRunningAnimations, isFalse);
    expect(
      _all(sceneOf(tester).root).where((node) => node.name == _movingLayer),
      isEmpty,
    );
    expect(tester.takeException(), isNull);
  }

  /// Finished buildings rest on the terrain within a few hundredths, where a
  /// plot is about 1.5 wide.
  void expectGrounded(WidgetTester tester, _City city) {
    final terrain = CityTerrain(
      earth: city.earth,
      moon: city.moon,
      columns: 5,
      rows: 5,
      plots: _plotsOf(city),
    );
    for (final plot in _plotsOf(city).where((plot) => plot.isDeveloped)) {
      final assetId = CityModelCatalog.resolvePlotCompletedAsset(
        earth: city.earth,
        moon: city.moon,
        plot: plot,
      )!;
      final center = terrain.center(plot.index);
      final node = authored(tester).where((node) {
        final position = node.globalTransform.getTranslation();
        return node.name == assetId &&
            (position.x - center.x).abs() < .01 &&
            (position.z - center.z).abs() < .01;
      });
      expect(node, hasLength(1), reason: '区画${plot.index}の$assetId');
      final bounds = vm.Aabb3.copy(node.single.combinedLocalBounds!)
        ..transform(node.single.globalTransform);
      expect(
        bounds.min.y - terrain.height(center.x, center.z),
        inInclusiveRange(-.02, .08),
        reason: '区画${plot.index}の$assetId の接地',
      );
    }
  }

  /// Read back from the scene, so that a frame that was never applied fails.
  ConstructionPhase? phaseOf(WidgetTester tester) {
    final layer = _all(sceneOf(tester).root)
        .where((node) => node.name == _movingLayer)
        .firstOrNull;
    if (layer == null) return null;
    bool shows(String prefix) =>
        _visible(layer).any((node) => node.name.startsWith(prefix));
    if (shows('const_frame_')) return ConstructionPhase.structure;
    if (shows('const_pad_')) return ConstructionPhase.foundation;
    if (shows('veh_const_crane') || shows('veh_mars_mobile_crane')) {
      return ConstructionPhase.complete;
    }
    return ConstructionPhase.sitePrep;
  }

  /// Plays one sequence to its end in steps no larger than the animator's
  /// limit, whatever a screenshot costs in between.
  Future<void> play(WidgetTester tester, {String? name}) async {
    final phases = <ConstructionPhase>[];
    final images = <List<int>>[];
    expect(find.byKey(_skip), findsOneWidget);
    var frames = 0;
    while (find.byKey(_skip).evaluate().isNotEmpty && frames++ < 200) {
      var phase = phaseOf(tester);
      // The crane is gone a few milliseconds before the end, which then looks
      // like a cleared site. A real restart still shows its foundation again.
      if (phase == ConstructionPhase.sitePrep &&
          phases.lastOrNull == ConstructionPhase.complete) {
        phase = ConstructionPhase.complete;
      }
      if (phase != null && (phases.isEmpty || phases.last != phase)) {
        phases.add(phase);
        // Two more steps show the machines and the dust of this phase.
        await tester.pump(const Duration(milliseconds: 80));
        await tester.pump(const Duration(milliseconds: 80));
        if (name != null) {
          images.add(await shot(tester, '$name-${phases.length}'));
        }
      }
      await tester.pump(const Duration(milliseconds: 40));
      expect(tester.takeException(), isNull);
    }
    expect(phases, ConstructionPhase.values);
    // Only the 3D picture differs between these captures.
    for (var i = 1; i < images.length; i++) {
      expect(images[i], isNot(orderedEquals(images[i - 1])));
    }
    expectIdle(tester);
  }

  /// Leaving the screen returns every model that was loaded.
  Future<void> close(WidgetTester tester) async {
    await tester.pumpWidget(const SizedBox.shrink());
    for (var i = 0; i < 50 && _releases.length < _loads.length; i++) {
      await tester.pump(const Duration(milliseconds: 100));
    }
    expect(_failures, isEmpty);
    expect(_releases.toList()..sort(), _loads.toList()..sort());
    expect(tester.hasRunningAnimations, isFalse);
    expect(tester.takeException(), isNull);
  }

  testWidgets('火星M1の全地区を実モデルで接地させ、カメラと区画を操作できる', (tester) async {
    selected = -1;
    launches++;
    taps.clear();
    final city = _city('mars_m1', districts: _m1);
    await show(tester, city);
    await ready(tester);
    expectIdle(tester);
    expectGrounded(tester, city);
    await shot(tester, 'm1-overview');

    final plot = find.byKey(const Key('plot-mars_m1-12'));
    await tester.tap(plot);
    expect(taps, [12]);
    selected = 12;
    await show(tester, city);
    await tester.tap(find.text('市街'));
    await tester.pump(const Duration(milliseconds: 100));
    final near = await shot(tester, 'm1-near');

    fs.OrthographicCamera camera() =>
        tester.widget<fs.SceneView>(find.byType(fs.SceneView)).camera!
            as fs.OrthographicCamera;
    final size = tester.getSize(find.byType(CityScene));
    // 平行投影なので、地上の1単位が画面上で占める長さを拡大率とする。
    double scale() =>
        (camera().worldToScreen(vm.Vector3(1, 0, 0), size)! -
                camera().worldToScreen(vm.Vector3.zero(), size)!)
            .distance;
    final start = camera().target.clone();
    await tester.dragFrom(
      tester.getCenter(find.byType(CityScene)),
      const Offset(-120, 30),
    );
    await tester.pump(const Duration(milliseconds: 100));
    expect((camera().target - start).length, greaterThan(.1));
    expect(await shot(tester, 'm1-pan'), isNot(orderedEquals(near)));

    final center = tester.getCenter(find.byType(CityScene));
    final heading = camera().position - camera().target;
    final fingers = [
      await tester.startGesture(center - const Offset(60, 0), pointer: 11),
      await tester.startGesture(center + const Offset(60, 0), pointer: 12),
    ];
    for (var i = 1; i <= 10; i++) {
      final arm = Offset.fromDirection(i * .06, 60);
      await fingers[0].moveTo(center - arm);
      await fingers[1].moveTo(center + arm);
      await tester.pump(const Duration(milliseconds: 20));
    }
    for (final finger in fingers) {
      await finger.up();
    }
    await tester.pump(const Duration(milliseconds: 100));
    final turned = camera().position - camera().target;
    expect(
      vm.Vector2(
        heading.x,
        heading.z,
      ).angleToSigned(vm.Vector2(turned.x, turned.z)).abs(),
      greaterThan(.2),
    );
    await shot(tester, 'm1-rotated');

    final before = scale();
    await tester.tap(find.byTooltip('都市地図を拡大'));
    await tester.pump(const Duration(milliseconds: 100));
    expect(scale(), greaterThan(before));
    await tester.tap(find.text('全域'));
    await tester.pump(const Duration(milliseconds: 100));
    expect(scale(), lessThan(before));
    final wheel = TestPointer(20, PointerDeviceKind.mouse);
    final wide = scale();
    await tester.sendEventToBinding(wheel.hover(center));
    await tester.sendEventToBinding(wheel.scroll(const Offset(0, -200)));
    await tester.pump(const Duration(milliseconds: 100));
    expect(scale(), greaterThan(wide));
    await close(tester);
  });

  testWidgets('新設と建て替えを続けても、毎回4段階で完成して止まる', (tester) async {
    selected = 12;
    launches++;
    final districts = <int, _District>{};
    _City city() => _city('mars_build', districts: {...districts});
    await show(tester, city());
    await ready(tester);
    await tester.tap(find.text('市街'));
    await tester.pump(const Duration(milliseconds: 100));

    // 1回目は工事用モデルの読み込みと並行して再生される。
    districts[12] = _d('mars_habitat', style: 'dome');
    await show(tester, city());
    await play(tester, name: 'build');
    await ready(tester);
    await shot(tester, 'build-done');
    districts[12] = _d('greenhouse');
    await show(tester, city());
    await play(tester, name: 'rebuild');
    await shot(tester, 'rebuild-done');
    // 隣の区画で、残りの種類も新設する。
    for (final MapEntry(:key, :value) in _m1.entries) {
      if (key == 12) continue;
      districts[key] = value;
      await show(tester, city());
      await play(tester, name: key == 11 || key == 8 ? 'plot$key' : null);
    }
    await ready(tester);
    expectGrounded(tester, city());
    await shot(tester, 'build-all');

    // 複数区画の同時進行と、途中のスキップ。
    districts
      ..[6] = _d('solar')
      ..[8] = _d('greenhouse')
      ..[13] = _d('mars_habitat', style: 'dome')
      ..[17] = _d('turn_workshop');
    await show(tester, city());
    for (var i = 0; i < 12; i++) {
      await tester.pump(const Duration(milliseconds: 90));
    }
    await shot(tester, 'parallel');
    await tester.tap(find.byKey(_skip));
    await tester.pump();
    expectIdle(tester);
    await ready(tester);
    expectGrounded(tester, city());
    await shot(tester, 'skipped');
    // スキップの後でも再び始められ、再生中に画面を閉じても残らない。
    districts[12] = _d('turn_ice_mine');
    await show(tester, city());
    await tester.pump(const Duration(milliseconds: 100));
    expect(tester.hasRunningAnimations, isTrue);
    await close(tester);
  });

  testWidgets('再生中の区画に施設が加わると、途中から配置を直して完成する', (tester) async {
    selected = -1;
    launches++;
    final districts = {12: _d('solar')};
    const facility = SceneBuilding(
      id: 'f-1',
      catalogId: 'R01',
      name: '分析所',
      slotIndex: 1,
      workState: SceneWorkState.queued,
    );
    fs.Node site() =>
        _all(sceneOf(tester).root)
            .where((node) => node.name == '工事の重機と資材')
            .single;
    double scale() => site().globalTransform.getMaxScaleOnAxis();

    await show(tester, _city('mars_shared'));
    await ready(tester);
    await show(tester, _city('mars_shared', districts: districts));
    while (phaseOf(tester) != ConstructionPhase.structure) {
      expect(find.byKey(_skip), findsOneWidget);
      await tester.pump(const Duration(milliseconds: 40));
    }
    final before = site();
    expect(scale(), closeTo(1, 1e-6));
    // 配置が変わらない更新では、同じ部品を動かし続ける。
    districts[6] = _d('greenhouse');
    await show(tester, _city('mars_shared', districts: districts));
    expect(
      _all(sceneOf(tester).root).any((node) => identical(node, before)),
      isTrue,
    );
    districts.remove(6);
    await show(tester, _city('mars_shared', districts: districts));

    final shared = _city(
      'mars_shared',
      districts: districts,
      onPlots: {
        12: [facility],
      },
    );
    await show(tester, shared);
    expect(site(), isNot(same(before)));
    expect(scale(), closeTo(.5, 1e-6));
    // 作り直しても最初の段階へは戻らない。
    expect(phaseOf(tester), ConstructionPhase.structure);
    await shot(tester, 'shared-plot');
    for (var i = 0; i < 200 && find.byKey(_skip).evaluate().isNotEmpty; i++) {
      // Starting over would show the foundation again.
      expect(phaseOf(tester), isNot(ConstructionPhase.foundation));
      await tester.pump(const Duration(milliseconds: 40));
    }
    expectIdle(tester);
    await close(tester);
  });

  testWidgets('視差効果オフと再起動では演出せず、同じ街を表示する', (tester) async {
    selected = -1;
    launches++;
    await show(tester, _city('mars_calm'), reduceMotion: true);
    await ready(tester);
    final city = _city('mars_calm', districts: _m1);
    await show(tester, city, reduceMotion: true);
    expectIdle(tester);
    await ready(tester);
    expectIdle(tester);
    expectGrounded(tester, city);
    await shot(tester, 'reduced-motion');
    List<String> placed() => [
      for (final node in authored(tester))
        '${node.name} ${node.globalTransform.storage.map((v) => v.toStringAsFixed(3))}',
    ]..sort();
    final before = placed();

    await close(tester);
    _loads.clear();
    _releases.clear();
    launches++;
    await show(tester, city);
    for (var i = 0; i < 20; i++) {
      await tester.pump(const Duration(milliseconds: 50));
      expect(find.byKey(_skip), findsNothing);
    }
    await ready(tester);
    expectIdle(tester);
    expect(placed(), before);
    await shot(tester, 'remounted');
    await close(tester);
  });

  testWidgets('地球・月・火星を切り替え、全モデルを読み込んで解放する', (tester) async {
    selected = -1;
    launches++;
    SceneBuilding facility(String id) => SceneBuilding(
      id: 'f-$id',
      catalogId: id,
      name: id,
      slotIndex: 0,
      operational: true,
    );
    final earth = _city(
      'earth_delta',
      earth: true,
      districts: {
        6: _d('housing'),
        7: _d('housing', level: 2),
        8: _d('housing', level: 3),
        10: _d('campus'),
        11: _d('campus', level: 2),
        12: _d('industry'),
        13: _d('industry', level: 2),
        16: _d('solar'),
        17: _d('solar', level: 2),
        18: _d('spaceport'),
        21: _d('spaceport', level: 2),
        23: _d('space_elevator'),
      },
      facilities: [
        for (final id in const ['B01', 'B13', 'R01']) facility(id),
      ],
    );
    final moon = _city(
      'moon_base',
      moon: true,
      districts: {
        6: _d('moon_outpost'),
        7: _d('moon_outpost'),
        8: _d('moon_solar'),
        11: _d('moon_solar'),
        12: _d('moon_extractor'),
        13: _d('moon_extractor'),
        16: _d('moon_spaceport'),
        17: _d('moon_spaceport'),
      },
      facilities: [
        for (final id in const ['M13', 'M25', 'M08']) facility(id),
      ],
    );
    final mars = _city(
      'mars_full',
      districts: {
        5: _d('mars_habitat', style: 'dome'),
        6: _d('mars_habitat', style: 'dome', level: 2),
        7: _d('mars_habitat', style: 'dome', level: 3),
        8: _d('mars_habitat', style: 'underground'),
        9: _d('mars_habitat', style: 'underground', level: 2),
        10: _d('mars_habitat', style: 'underground', level: 3),
        11: _d('turn_ice_mine', level: 2),
        12: _d('turn_ice_mine', level: 3),
        13: _d('greenhouse', level: 2),
        14: _d('greenhouse', level: 3),
        16: _d('turn_workshop', level: 2),
        17: _d('turn_workshop', level: 3),
        18: _d('solar', level: 2),
        19: _d('solar', level: 3),
        21: _d('mars_lab'),
        22: _d('mars_lab', level: 2),
      },
      facilities: [
        for (final id in const ['R05', 'R07', 'R15', 'E09', 'E10', 'E13'])
          facility(id),
      ],
    );
    // 隣り合う同種は番号の偶奇で形が変わるため、偶数の区画にも置く。
    final first = _city(
      'mars_first',
      districts: {
        6: _d('mars_habitat', style: 'dome'),
        8: _d('turn_ice_mine'),
        12: _d('greenhouse'),
        16: _d('turn_workshop'),
        18: _d('solar'),
      },
    );
    final cities = [
      (city: earth, name: 'earth'),
      (city: moon, name: 'moon'),
      (city: mars, name: 'mars'),
      (city: first, name: 'mars-first'),
    ];
    Set<String> held() {
      final held = _loads.toList();
      _releases.forEach(held.remove);
      return held.toSet();
    }

    // 読み込みの途中で次の天体へ移る。
    await show(tester, mars);
    for (var i = 0; i < 6; i++) {
      await show(tester, cities[i % 3].city);
      await tester.pump(const Duration(milliseconds: 60));
      expect(tester.takeException(), isNull);
    }
    for (final (:city, :name) in cities) {
      await show(tester, city);
      await ready(tester);
      expectIdle(tester);
      expectGrounded(tester, city);
      final foreign = held().where(
        (path) => !CityModelCatalog.isUsableOn(
          path.split('/').last.replaceFirst('.glb', ''),
          earth: city.earth,
          moon: city.moon,
        ),
      );
      expect(foreign, isEmpty, reason: '$name に不要なモデル');
      await shot(tester, '$name-overview');
      await tester.tap(find.byTooltip('都市地図を拡大'));
      await tester.tap(find.byTooltip('都市地図を拡大'));
      await tester.pump(const Duration(milliseconds: 100));
      await shot(tester, '$name-near');
    }
    final buildings = {
      for (final asset in CityModelCatalog.assets)
        if (asset.category == 'buildings' &&
            !asset.assetId.startsWith('const_'))
          CityModelCatalog.assetPath(asset.assetId),
    };
    // 本部の研究棟は本部の景観に含まれ、単独では配置されない。
    expect(buildings.difference(_loads.toSet()), {
      CityModelCatalog.assetPath('fac_base_lab_v1'),
    });
    await close(tester);
  });
}
