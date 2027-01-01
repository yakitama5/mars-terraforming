import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/domain/turn/turn_sandbox_state.dart';
import 'package:mars_terraforming/presentation/turn/turn_sandbox_scene_data.dart';
import 'package:mars_terraforming/rendering/city_model_catalog.dart';
import 'package:mars_terraforming/rendering/city_scene.dart';

const earth = SandboxPlanet.earth, moon = SandboxPlanet.moon;
const mars = SandboxPlanet.mars;

Map<String, dynamic> copy(TurnSandboxState state) =>
    jsonDecode(jsonEncode(state.toJson())) as Map<String, dynamic>;

/// The plot as the scene receives it, with one building on it.
ScenePlot sceneOf(SandboxBuildable item, int level, {int plot = 12}) =>
    scenePlotsForSandbox(
      SandboxBoard.empty(item.planet).place(plot, item.id, level: level),
    )[plot];

String? assetOf(SandboxPlanet planet, ScenePlot plot) => plot.buildings.isEmpty
    ? CityModelCatalog.resolvePlotCompletedAsset(
        earth: planet.isEarth,
        moon: planet.isMoon,
        plot: plot,
      )
    : CityModelCatalog.resolveBuildingCompletedAsset(plot.buildings.single);

void expectRealModel(SandboxPlanet planet, String? asset, String reason) {
  expect(asset, isNotNull, reason: reason);
  expect(CityModelCatalog.find(asset!), isNotNull, reason: '$reason $asset');
  expect(
    CityModelCatalog.isUsableOn(
      asset,
      earth: planet.isEarth,
      moon: planet.isMoon,
    ),
    isTrue,
    reason: '$reason $asset',
  );
  expect(
    File(CityModelCatalog.assetPath(asset)).existsSync(),
    isTrue,
    reason: '$reason $asset',
  );
}

void main() {
  test('3天体とも25区画で、すべての地形に名前がある', () {
    for (final planet in SandboxPlanet.values) {
      final city = planet.definition;
      expect(city.plotCount, 25);
      expect(city.terrain, hasLength(25));
      expect(city.name, planet.cityName);
      for (final plot in scenePlotsForSandbox(SandboxBoard.empty(planet))) {
        expect(plot.terrainName, isNotEmpty);
        expect(plot.terrainName, isNot('未分類の地形'));
        expect(plot.isDeveloped, isFalse);
        expect(plot.buildings, isEmpty);
      }
    }
    expect((earth.isEarth, earth.isMoon), (true, false));
    expect((moon.isEarth, moon.isMoon), (false, true));
    expect((mars.isEarth, mars.isMoon), (false, false));
  });

  group('建築カタログ', () {
    test('地球17・月16・火星18の51件で、IDは重複しない', () {
      expect(SandboxCatalog.all, hasLength(51));
      expect(SandboxCatalog.all.map((item) => item.id).toSet(), hasLength(51));
      expect(
        SandboxPlanet.values.map((p) => SandboxCatalog.forPlanet(p).length),
        [17, 16, 18],
      );
      for (final planet in SandboxPlanet.values) {
        expect(SandboxCatalog.radialFor(planet), hasLength(6));
        expect(
          SandboxCatalog.ofKind(planet, SandboxBuildKind.district).length +
              SandboxCatalog.ofKind(planet, SandboxBuildKind.facility).length,
          SandboxCatalog.forPlanet(planet).length,
        );
      }
    });

    for (final item in SandboxCatalog.all) {
      test('${item.id} は全レベルで実在するGLBになる', () {
        // Odd and even plots alternate between models at the first level.
        for (final plot in [11, 12]) {
          for (var level = 1; level <= item.maxLevel; level++) {
            final scene = sceneOf(item, level, plot: plot);
            final reason = '${item.id} Lv$level #$plot';
            expectRealModel(item.planet, assetOf(item.planet, scene), reason);
            final craft = CityModelCatalog.resolveSpacecraftAsset(item.sceneId);
            if (craft != null) expectRealModel(item.planet, craft, reason);
            final construction = item.kind == SandboxBuildKind.district
                ? CityModelCatalog.constructionAssetsForPlot(
                    earth: item.planet.isEarth,
                    moon: item.planet.isMoon,
                    plot: scene,
                  )
                : CityModelCatalog.constructionAssetsForBuilding(
                    earth: item.planet.isEarth,
                    moon: item.planet.isMoon,
                    building: scene.buildings.single,
                  );
            for (final asset in construction) {
              expectRealModel(item.planet, asset, '$reason 建築中');
            }
          }
        }
      });
    }

    test('宇宙港と格納庫に各天体の機体、火星の発電Lv3にRTGが出る', () {
      expect(
        [
          for (final id in [
            'earth_spaceport',
            'earth_fac_m25',
            'moon_spaceport',
            'moon_fac_m13',
          ])
            CityModelCatalog.resolveSpacecraftAsset(
              SandboxCatalog.find(id)!.sceneId,
            ),
        ],
        [
          'sc_cargo_rocket_v1',
          'sc_cargo_rocket_v1',
          'sc_lunar_shuttle_v1',
          'sc_lunar_shuttle_v1',
        ],
      );
      expect(
        assetOf(mars, sceneOf(SandboxCatalog.find('mars_solar')!, 3)),
        'mars_power_rtg_v1',
      );
      expect(
        assetOf(mars, sceneOf(SandboxCatalog.find('mars_hab_ug')!, 2)),
        'mars_hab_ug_v2',
      );
    });
  });

  test('施設は1区画を占め、建て替えても同じ場所のIDを保つ', () {
    final board = SandboxBoard.empty(earth).place(3, 'earth_fac_m25');
    final before = scenePlotsForSandbox(board)[3].buildings.single;
    final after = scenePlotsForSandbox(
      board.place(3, 'earth_fac_base_lab'),
    )[3].buildings.single;
    expect(before.id, 'sb-earth-p3');
    expect(after.id, before.id);
    expect(after.catalogId, 'base_lab');
    expect(before.occupiesWholePlot, isTrue);
    expect(before.vehiclePresent, isTrue);
  });

  test('サンプル都市は設計どおりの数で、置いた内容が欠けない', () {
    for (final (planet, count) in [(earth, 11), (moon, 9), (mars, 12)]) {
      final sample = SandboxCatalog.samplePlacements(planet);
      final board = SandboxBoard.sample(planet);
      expect(sample, hasLength(count));
      expect(board.builtCount, count);
      for (final MapEntry(key: plot, value: placement) in sample.entries) {
        expect(board.placementAt(plot)!.toJson(), placement.toJson());
      }
    }
    expect(TurnSandboxState.initial().totalBuiltCount, 32);
    expect(TurnSandboxState.initial().activePlanet, earth);
  });

  group('盤面の操作', () {
    final empty = SandboxBoard.empty(mars);

    test('どの地形にも建て、建て替えるとLv1に戻る', () {
      for (var plot = 0; plot < 25; plot++) {
        expect(empty.place(plot, 'mars_hab_dome').builtCount, 1);
      }
      final grown = empty.place(0, 'mars_hab_dome').upgrade(0);
      expect(grown.placementAt(0)!.level, 2);
      expect(grown.place(0, 'mars_hab_dome'), same(grown));
      final rebuilt = grown.place(0, 'mars_hab_ug');
      expect(rebuilt.placementAt(0)!.toJson(), {
        'id': 'mars_hab_ug',
        'level': 1,
      });
      expect(grown.placementAt(0)!.level, 2, reason: '元の盤面は変えない');
      expect(() => grown.placements.clear(), throwsUnsupportedError);
    });

    test('レベルは1から上限までに収まる', () {
      var board = empty.place(0, 'mars_hab_dome', level: 99);
      expect(board.placementAt(0)!.level, 3);
      expect(board.placementAt(0)!.canUpgrade, isFalse);
      expect(board.upgrade(0), same(board));
      board = board.downgrade(0).downgrade(0);
      expect(board.placementAt(0)!.level, 1);
      expect(board.downgrade(0), same(board));
      expect(empty.upgrade(0), same(empty));
      expect(empty.downgrade(0), same(empty));
      final facility = empty.place(0, 'mars_fac_r05');
      expect(facility.upgrade(0), same(facility));
    });

    test('範囲外の区画・別の天体・未知の建物は無視する', () {
      for (final (plot, id) in [
        (-1, 'mars_lab'),
        (25, 'mars_lab'),
        (0, 'earth_housing'),
        (0, 'unknown'),
      ]) {
        expect(empty.place(plot, id), same(empty));
      }
    });

    test('1区画の更地・全更地・サンプルの復元', () {
      final sample = SandboxBoard.sample(mars);
      final cleared = sample.clearPlot(1);
      expect(cleared.placementAt(1), isNull);
      expect(cleared.builtCount, sample.builtCount - 1);
      expect(cleared.clearPlot(1), same(cleared));
      expect(sample.clearAll().builtCount, 0);
      expect(sample.clearAll().resetToSample().toJson(), sample.toJson());
    });
  });

  group('JSON', () {
    test('往復しても変わらず、全更地もサンプルで上書きしない', () {
      var state = TurnSandboxState.initial()
          .withActivePlanet(moon)
          .withLastScenario(TurnScenarioMode.threePlanetsSandbox);
      state = state
          .withBoard(state.boards[mars]!.clearAll())
          .withBoard(state.boards[earth]!.place(24, 'earth_housing', level: 3));
      final loaded = TurnSandboxState.fromJson(copy(state));
      expect(loaded.toJson(), state.toJson());
      expect(loaded.boards[mars]!.builtCount, 0);
      expect(loaded.activePlanet, moon);
      expect(loaded.lastScenario, TurnScenarioMode.threePlanetsSandbox);
    });

    test('未知の版や壊れた全体は初期状態にする', () {
      final initial = TurnSandboxState.initial().toJson();
      for (final json in <Map<String, dynamic>>[
        {},
        {'schemaVersion': 2, 'boards': <String, dynamic>{}},
        {'schemaVersion': '1', 'boards': <String, dynamic>{}},
        {'schemaVersion': 1, 'boards': <dynamic>[]},
        {'schemaVersion': 1, 'boards': null},
      ]) {
        expect(TurnSandboxState.fromJson(json).toJson(), initial);
      }
    });

    test('壊れた要素だけを捨て、レベルを範囲に収める', () {
      final state = TurnSandboxState.fromJson({
        'schemaVersion': 1,
        'activePlanet': 'venus',
        'lastScenario': 7,
        'boards': {
          'earth': [
            {'plot': -1, 'id': 'earth_housing', 'level': 1},
            {'plot': 25, 'id': 'earth_housing', 'level': 1},
            {'plot': '3', 'id': 'earth_housing', 'level': 1},
            {'plot': 4, 'id': 'mars_lab', 'level': 1},
            {'plot': 5, 'id': 'unknown', 'level': 1},
            {'plot': 6, 'id': 9, 'level': 1},
            'text',
            null,
            {'plot': 7, 'id': 'earth_housing', 'level': 99},
            {'plot': 8, 'id': 'earth_housing', 'level': 0},
            {'plot': 9, 'id': 'earth_housing', 'level': 'x'},
          ],
          'moon': {'plot': 1},
        },
      });
      expect(state.activePlanet, earth);
      expect(state.lastScenario, isNull);
      expect(
        state.boards[earth]!.placements.map((k, v) => MapEntry(k, v.level)),
        {7: 3, 8: 1, 9: 1},
      );
      for (final planet in [moon, mars]) {
        expect(
          state.boards[planet]!.toJson(),
          SandboxBoard.sample(planet).toJson(),
        );
      }
    });
  });
}
