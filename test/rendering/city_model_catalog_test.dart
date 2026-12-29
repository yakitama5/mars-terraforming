import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/rendering/city_model_catalog.dart';
import 'package:mars_terraforming/rendering/city_snapshot.dart';

ScenePlot _plot(
  String? district, {
  int index = 0,
  int level = 1,
  String terrain = 'plain',
  String? style,
  SceneWorkState work = SceneWorkState.none,
  List<SceneBuilding> buildings = const [],
}) => ScenePlot(
  index: index,
  terrain: terrain,
  terrainName: terrain,
  districtId: district,
  habitatStyle: style,
  level: level,
  workState: work,
  buildings: buildings,
);

SceneBuilding _building(String catalog) => SceneBuilding(
  id: 'id-$catalog',
  catalogId: catalog,
  name: catalog,
  slotIndex: 0,
);

const _facilities = [
  'base_lab',
  'B01',
  'B13',
  'R01',
  'R05',
  'R07',
  'R15',
  'E09',
  'E10',
  'E13',
  'M08',
  'M25',
  'M13',
];

const _districts = {
  'mars': [
    'mars_habitat',
    'turn_ice_mine',
    'extractor',
    'greenhouse',
    'turn_workshop',
    'solar',
    'mars_lab',
  ],
  'earth': [
    'housing',
    'campus',
    'industry',
    'solar',
    'spaceport',
    'space_elevator',
  ],
  'moon': ['moon_outpost', 'moon_solar', 'moon_extractor', 'moon_spaceport'],
};

void main() {
  final ids = {for (final asset in CityModelCatalog.assets) asset.assetId};

  test('制作計画の100モデルと、ID・分類・外形が一致する', () {
    final plan =
        (jsonDecode(
              File('tool/game_assets/catalog_plan.json').readAsStringSync(),
            ) as Map<String, dynamic>)['models']
            as List<dynamic>;
    expect(CityModelCatalog.assets, hasLength(100));
    expect(ids, hasLength(100));
    expect(
      [
        for (final asset in CityModelCatalog.assets)
          (asset.assetId, asset.category, asset.footprint),
      ],
      [
        for (final model in plan.cast<Map<String, dynamic>>())
          (
            model['asset_id'],
            model['category'],
            (model['footprint_unit'] as num).toDouble(),
          ),
      ],
    );
  });

  test('IDと読み込み先の命名規則を守り、登録済みGLBと計画が過不足なく一致する', () {
    for (final id in ids) {
      expect(id, matches(RegExp(r'^[a-z][a-z0-9_-]*$')));
      expect(CityModelCatalog.assetPath(id), 'assets/game/models/$id.glb');
    }
    final bundled = Directory('assets/game/models')
        .listSync()
        .map((file) => file.uri.pathSegments.last)
        .where((name) => name.endsWith('.glb'))
        .map((name) => name.substring(0, name.length - 4));
    expect(bundled, unorderedEquals(ids));
  });

  for (final MapEntry(key: planet, value: districts) in _districts.entries) {
    test('$planetの全地区が、その天体の完成・基礎・骨組み・重機に解決される', () {
      final earth = planet == 'earth', moon = planet == 'moon';
      for (final district in districts) {
        for (final style in [null, 'dome', 'underground']) {
          for (final terrain in ['plain', 'ridge', 'crater', 'ice']) {
            for (var level = 1; level <= 3; level++) {
              for (var index = 0; index < 4; index++) {
                final plot = _plot(
                  district,
                  index: index,
                  level: level,
                  terrain: terrain,
                  style: style,
                );
                String? completed() =>
                    CityModelCatalog.resolvePlotCompletedAsset(
                      earth: earth,
                      moon: moon,
                      plot: plot,
                    );
                expect(completed(), isNotNull, reason: district);
                expect(completed(), completed());
                for (final id in {
                  completed()!,
                  ...CityModelCatalog.constructionAssetsForPlot(
                    earth: earth,
                    moon: moon,
                    plot: plot,
                  ),
                }) {
                  expect(
                    CityModelCatalog.isUsableOn(id, earth: earth, moon: moon),
                    isTrue,
                    reason: '$district → $id',
                  );
                }
              }
            }
          }
        }
      }
    });
  }

  test('M1の5地区は設計書の対応表どおりに解決される', () {
    for (final (district, style, completed, pad, frame) in [
      (
        'mars_habitat',
        'dome',
        'mars_hab_dome_v1',
        'const_pad_dome_v1',
        'const_frame_dome_v1',
      ),
      (
        'mars_habitat',
        'underground',
        'mars_hab_ug_v1',
        'const_pad_pit_v1',
        'const_frame_ug_v1',
      ),
      (
        'turn_ice_mine',
        null,
        'mars_ice_mine_v1',
        'const_pad_pit_v1',
        'const_frame_ice_v1',
      ),
      (
        'greenhouse',
        null,
        'mars_greenhouse_v1',
        'const_pad_flat_v1',
        'const_frame_green_v1',
      ),
      (
        'turn_workshop',
        null,
        'mars_workshop_v1',
        'const_pad_flat_v1',
        'const_frame_work_v1',
      ),
      (
        'solar',
        null,
        'mars_power_solar_v1',
        'const_pad_flat_v1',
        'const_frame_power_v1',
      ),
    ]) {
      String? resolve(int index, int level) =>
          CityModelCatalog.resolvePlotCompletedAsset(
            earth: false,
            moon: false,
            plot: _plot(district, style: style, index: index, level: level),
          );
      final plot = _plot(district, style: style);
      expect(resolve(0, 1), completed);
      expect(resolve(1, 1), completed.replaceFirst('_v1', '_v2'));
      expect(resolve(0, 2), completed.replaceFirst('_v1', '_v2'));
      expect(CityModelCatalog.resolvePlotFoundationAsset(plot), pad);
      expect(CityModelCatalog.resolvePlotFrameAsset(plot), frame);
    }
    expect(
      CityModelCatalog.resolvePlotCompletedAsset(
        earth: false,
        moon: false,
        plot: _plot('solar', terrain: 'ridge'),
      ),
      'mars_power_rtg_v1',
    );
  });

  test('研究施設13系統と宇宙機は重複なく解決される', () {
    final resolved = {
      for (final id in _facilities)
        CityModelCatalog.resolveBuildingCompletedAsset(_building(id)),
    };
    expect(resolved, hasLength(13));
    expect(ids, containsAll(resolved));
    expect(
      CityModelCatalog.resolveSpacecraftAsset('M25'),
      'sc_cargo_rocket_v1',
    );
    expect(
      CityModelCatalog.resolveSpacecraftAsset('M13'),
      'sc_lunar_shuttle_v1',
    );
    expect(
      CityModelCatalog.resolveBuildingCompletedAsset(_building('unknown')),
      isNull,
    );
  });

  test('画面ごとの読み込み集合に、他の天体のモデルを含めない', () {
    final everything = {for (final list in _districts.values) ...list};
    for (final (earth, moon) in [
      (false, false),
      (true, false),
      (false, true),
    ]) {
      final required = CityModelCatalog.requiredAssetsForScene(
        earth: earth,
        moon: moon,
        plots: [
          for (final (index, district) in everything.indexed)
            _plot(
              district,
              index: index,
              work: SceneWorkState.building,
              buildings: [_building('M25')],
            ),
        ],
        buildings: [_building('B01')],
      );
      expect(ids, containsAll(required));
      expect(
        required.where(
          (id) => !CityModelCatalog.isUsableOn(id, earth: earth, moon: moon),
        ),
        isEmpty,
      );
      expect(required, contains('fac_b01_hydroponic_v1'));
      expect(required, contains('sc_cargo_rocket_v1'));
    }
  });

  test('空の盤面では、景観と標準の重機だけを読む', () {
    Set<String> load(List<ScenePlot> plots) =>
        CityModelCatalog.requiredAssetsForScene(
          earth: false,
          moon: false,
          plots: plots,
          buildings: const [],
        );
    final empty = load([_plot(null, level: 0)]);
    expect(empty, containsAll(['veh_const_rover_v1', 'veh_const_crane_v1']));
    expect(empty.where((id) => id.startsWith('mars_')), isEmpty);
    // 予約の時点で、完成までに必要なモデルを先に読む。
    expect(
      load([_plot('greenhouse', level: 0, work: SceneWorkState.queued)]),
      containsAll([
        'mars_greenhouse_v1',
        'const_pad_flat_v1',
        'const_frame_green_v1',
      ]),
    );
  });

  test('代替は実在する同じ天体か共通のモデルで、循環しない', () {
    for (final asset in CityModelCatalog.assets) {
      final chain = CityModelCatalog.fallbackAssetIds(asset.assetId);
      expect(chain, isNot(contains(asset.assetId)));
      expect(chain.toSet(), hasLength(chain.length));
      for (final id in chain) {
        final scope = CityModelCatalog.find(id)?.scope;
        expect(scope, anyOf(asset.scope, CityModelPlanetScope.common));
      }
    }
    expect(CityModelCatalog.fallbackAssetIds('mars_hab_dome_v3'), [
      'mars_hab_dome_v2',
      'mars_hab_dome_v1',
    ]);
    expect(CityModelCatalog.fallbackAssetIds('mars_hab_dome_v1'), isEmpty);
  });

  test('環境の小物は、必ず天体の読み込み集合に含まれる', () {
    for (final (earth, moon) in [
      (false, false),
      (true, false),
      (false, true),
    ]) {
      final loaded = CityModelCatalog.resolveEnvironmentAssets(
        earth: earth,
        moon: moon,
      );
      for (final terrain in ['plain', 'ice', 'mineral', 'ridge', 'crater']) {
        for (var i = 0; i < 6; i++) {
          final accents = CityModelCatalog.resolveAccents(
            earth: earth,
            moon: moon,
            plot: _plot(i.isEven ? 'housing' : 'industry', index: i),
          );
          expect(
            loaded,
            containsAll([
              CityModelCatalog.resolveOutcropAsset(
                earth: earth,
                moon: moon,
                terrain: terrain,
                variation: i,
              ),
              accents.prop,
              ?accents.visitor,
              if (earth) CityModelCatalog.resolveTreeAsset(i),
            ]),
          );
        }
      }
    }
  });
}
