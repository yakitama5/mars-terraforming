import 'package:flutter/foundation.dart';

import 'city_snapshot.dart';

/// Where a model may appear. Loading never crosses from one body to another;
/// [common] models are shared equipment.
enum CityModelPlanetScope { common, mars, earth, moon }

@immutable
class CityModelAsset {
  const CityModelAsset(
    this.assetId,
    this.category,
    this.scope, {
    this.footprint = 1,
  });

  final String assetId, category;
  final CityModelPlanetScope scope;

  /// Horizontal extent of the exported model, before it is placed on the map.
  final double footprint;
}

/// The delivery vehicle and lifting machine that visit one building site.
typedef CitySiteVehicles = ({String rover, String crane});

/// Chooses models from scene snapshots only. The same plot always resolves to
/// the same model, so a rebuild or restart never swaps an existing building.
abstract final class CityModelCatalog {
  static const siteMarker = 'const_site_marker_v1';
  static const dropModule = 'const_module_drop_v1';
  static const scaffold = 'const_scaffold_v1';
  static const headquarters = 'earth_hq_tower_v1';
  static const riverBridge = 'earth_river_bridge_v1';
  static const _rover = 'veh_const_rover_v1';
  static const _crane = 'veh_const_crane_v1';

  /// Work beyond this fraction shows the frame instead of the foundation.
  static const frameProgress = .45;

  static const List<CityModelAsset> assets = [
    CityModelAsset('mars_hab_dome_v1', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset('mars_hab_ug_v1', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset('mars_ice_mine_v1', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset(
      'mars_greenhouse_v1',
      'buildings',
      CityModelPlanetScope.mars,
    ),
    CityModelAsset('mars_workshop_v1', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset(
      'mars_power_solar_v1',
      'buildings',
      CityModelPlanetScope.mars,
    ),
    CityModelAsset(
      'veh_const_rover_v1',
      'vehicles',
      CityModelPlanetScope.common,
      footprint: 0.38,
    ),
    CityModelAsset(
      'veh_const_crane_v1',
      'vehicles',
      CityModelPlanetScope.common,
      footprint: 0.38,
    ),
    CityModelAsset('mars_hab_dome_v2', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset('mars_hab_dome_v3', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset('mars_hab_ug_v2', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset('mars_hab_ug_v3', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset('mars_ice_mine_v2', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset('mars_ice_mine_v3', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset(
      'mars_greenhouse_v2',
      'buildings',
      CityModelPlanetScope.mars,
    ),
    CityModelAsset(
      'mars_greenhouse_v3',
      'buildings',
      CityModelPlanetScope.mars,
    ),
    CityModelAsset('mars_workshop_v2', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset('mars_workshop_v3', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset(
      'mars_power_solar_v2',
      'buildings',
      CityModelPlanetScope.mars,
    ),
    CityModelAsset('mars_power_rtg_v1', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset('mars_lab_v1', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset('mars_lab_v2', 'buildings', CityModelPlanetScope.mars),
    CityModelAsset(
      'const_site_marker_v1',
      'props',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'const_pad_flat_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'const_pad_dome_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'const_pad_pit_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'const_frame_dome_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'const_frame_ug_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'const_frame_ice_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'const_frame_green_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'const_frame_work_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'const_frame_power_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'const_module_drop_v1',
      'props',
      CityModelPlanetScope.common,
      footprint: 0.32,
    ),
    CityModelAsset(
      'const_scaffold_v1',
      'props',
      CityModelPlanetScope.common,
      footprint: 0.32,
    ),
    CityModelAsset(
      'veh_mars_dozer_v1',
      'vehicles',
      CityModelPlanetScope.mars,
      footprint: 0.38,
    ),
    CityModelAsset(
      'veh_mars_hauler_v1',
      'vehicles',
      CityModelPlanetScope.mars,
      footprint: 0.38,
    ),
    CityModelAsset(
      'veh_mars_mobile_crane_v1',
      'vehicles',
      CityModelPlanetScope.mars,
      footprint: 0.38,
    ),
    CityModelAsset(
      'veh_mars_excavator_v1',
      'vehicles',
      CityModelPlanetScope.mars,
      footprint: 0.38,
    ),
    CityModelAsset(
      'veh_mars_press_rover_v1',
      'vehicles',
      CityModelPlanetScope.mars,
      footprint: 0.38,
    ),
    CityModelAsset(
      'veh_mars_drone_v1',
      'vehicles',
      CityModelPlanetScope.mars,
      footprint: 0.38,
    ),
    CityModelAsset(
      'env_mars_rock_a',
      'environments',
      CityModelPlanetScope.mars,
      footprint: 0.32,
    ),
    CityModelAsset(
      'env_mars_rock_b',
      'environments',
      CityModelPlanetScope.mars,
      footprint: 0.32,
    ),
    CityModelAsset(
      'env_mars_rock_c',
      'environments',
      CityModelPlanetScope.mars,
      footprint: 0.32,
    ),
    CityModelAsset(
      'env_mars_ice_a',
      'environments',
      CityModelPlanetScope.mars,
      footprint: 0.32,
    ),
    CityModelAsset(
      'env_mars_ice_b',
      'environments',
      CityModelPlanetScope.mars,
      footprint: 0.32,
    ),
    CityModelAsset(
      'env_mars_mineral_a',
      'environments',
      CityModelPlanetScope.mars,
      footprint: 0.32,
    ),
    CityModelAsset(
      'prop_mars_tank_v1',
      'props',
      CityModelPlanetScope.mars,
      footprint: 0.32,
    ),
    CityModelAsset(
      'prop_mars_sphere_tank_v1',
      'props',
      CityModelPlanetScope.mars,
      footprint: 0.32,
    ),
    CityModelAsset(
      'prop_mars_comm_dish_v1',
      'props',
      CityModelPlanetScope.mars,
      footprint: 0.32,
    ),
    CityModelAsset(
      'prop_mars_crate_stack_v1',
      'props',
      CityModelPlanetScope.mars,
      footprint: 0.32,
    ),
    CityModelAsset(
      'prop_mars_solar_aux_v1',
      'props',
      CityModelPlanetScope.mars,
      footprint: 0.32,
    ),
    CityModelAsset(
      'prop_mars_beacon_v1',
      'props',
      CityModelPlanetScope.mars,
      footprint: 0.32,
    ),
    CityModelAsset('earth_housing_v1', 'buildings', CityModelPlanetScope.earth),
    CityModelAsset('earth_housing_v2', 'buildings', CityModelPlanetScope.earth),
    CityModelAsset('earth_housing_v3', 'buildings', CityModelPlanetScope.earth),
    CityModelAsset('earth_campus_v1', 'buildings', CityModelPlanetScope.earth),
    CityModelAsset('earth_campus_v2', 'buildings', CityModelPlanetScope.earth),
    CityModelAsset(
      'earth_industry_v1',
      'buildings',
      CityModelPlanetScope.earth,
    ),
    CityModelAsset(
      'earth_industry_v2',
      'buildings',
      CityModelPlanetScope.earth,
    ),
    CityModelAsset('earth_solar_v1', 'buildings', CityModelPlanetScope.earth),
    CityModelAsset('earth_solar_v2', 'buildings', CityModelPlanetScope.earth),
    CityModelAsset(
      'earth_spaceport_v1',
      'buildings',
      CityModelPlanetScope.earth,
    ),
    CityModelAsset(
      'earth_spaceport_v2',
      'buildings',
      CityModelPlanetScope.earth,
    ),
    CityModelAsset(
      'earth_space_elevator_v1',
      'buildings',
      CityModelPlanetScope.earth,
    ),
    CityModelAsset(
      'earth_hq_tower_v1',
      'buildings',
      CityModelPlanetScope.earth,
    ),
    CityModelAsset(
      'earth_river_bridge_v1',
      'environments',
      CityModelPlanetScope.earth,
      footprint: 0.6,
    ),
    CityModelAsset('moon_outpost_v1', 'buildings', CityModelPlanetScope.moon),
    CityModelAsset('moon_outpost_v2', 'buildings', CityModelPlanetScope.moon),
    CityModelAsset('moon_solar_v1', 'buildings', CityModelPlanetScope.moon),
    CityModelAsset('moon_solar_v2', 'buildings', CityModelPlanetScope.moon),
    CityModelAsset('moon_extractor_v1', 'buildings', CityModelPlanetScope.moon),
    CityModelAsset('moon_extractor_v2', 'buildings', CityModelPlanetScope.moon),
    CityModelAsset('moon_spaceport_v1', 'buildings', CityModelPlanetScope.moon),
    CityModelAsset('moon_spaceport_v2', 'buildings', CityModelPlanetScope.moon),
    CityModelAsset('fac_base_lab_v1', 'buildings', CityModelPlanetScope.common),
    CityModelAsset(
      'fac_b01_hydroponic_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'fac_b13_food_depot_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'fac_r01_analysis_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'fac_r05_ice_rig_v1',
      'buildings',
      CityModelPlanetScope.common,
      footprint: 1.18,
    ),
    CityModelAsset(
      'fac_r07_water_plant_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'fac_r15_fab_lab_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'fac_e09_battery_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'fac_e10_electrolysis_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'fac_e13_grid_hub_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'fac_m08_maint_bay_v1',
      'buildings',
      CityModelPlanetScope.common,
    ),
    CityModelAsset(
      'fac_m25_reusable_hangar_v1',
      'buildings',
      CityModelPlanetScope.common,
      footprint: 1.18,
    ),
    CityModelAsset(
      'fac_m13_lunar_hangar_v1',
      'buildings',
      CityModelPlanetScope.common,
      footprint: 1.18,
    ),
    CityModelAsset(
      'sc_cargo_rocket_v1',
      'spacecraft',
      CityModelPlanetScope.common,
      footprint: 0.38,
    ),
    CityModelAsset(
      'sc_lunar_shuttle_v1',
      'spacecraft',
      CityModelPlanetScope.common,
      footprint: 0.38,
    ),
    CityModelAsset(
      'veh_moon_rover_v1',
      'vehicles',
      CityModelPlanetScope.moon,
      footprint: 0.38,
    ),
    CityModelAsset(
      'veh_earth_truck_v1',
      'vehicles',
      CityModelPlanetScope.earth,
      footprint: 0.38,
    ),
    CityModelAsset(
      'veh_earth_car_v1',
      'vehicles',
      CityModelPlanetScope.earth,
      footprint: 0.38,
    ),
    CityModelAsset(
      'env_earth_tree_broad_a',
      'environments',
      CityModelPlanetScope.earth,
      footprint: 0.32,
    ),
    CityModelAsset(
      'env_earth_tree_broad_b',
      'environments',
      CityModelPlanetScope.earth,
      footprint: 0.32,
    ),
    CityModelAsset(
      'env_earth_tree_pine_a',
      'environments',
      CityModelPlanetScope.earth,
      footprint: 0.32,
    ),
    CityModelAsset(
      'env_earth_rock_a',
      'environments',
      CityModelPlanetScope.earth,
      footprint: 0.32,
    ),
    CityModelAsset(
      'env_moon_rock_a',
      'environments',
      CityModelPlanetScope.moon,
      footprint: 0.32,
    ),
    CityModelAsset(
      'env_moon_ice_a',
      'environments',
      CityModelPlanetScope.moon,
      footprint: 0.32,
    ),
    CityModelAsset(
      'prop_earth_park_v1',
      'props',
      CityModelPlanetScope.earth,
      footprint: 0.32,
    ),
    CityModelAsset(
      'prop_service_yard_v1',
      'props',
      CityModelPlanetScope.common,
      footprint: 0.32,
    ),
  ];

  static final Map<String, CityModelAsset> _byId = {
    for (final asset in assets) asset.assetId: asset,
  };

  static CityModelAsset? find(String assetId) => _byId[assetId];

  static String assetPath(String assetId) => 'assets/game/models/$assetId.glb';

  static CityModelPlanetScope planetOf({
    required bool earth,
    required bool moon,
  }) => moon
      ? CityModelPlanetScope.moon
      : earth
      ? CityModelPlanetScope.earth
      : CityModelPlanetScope.mars;

  static bool isUsableOn(
    String assetId, {
    required bool earth,
    required bool moon,
  }) {
    final scope = find(assetId)?.scope;
    return scope == CityModelPlanetScope.common ||
        scope == planetOf(earth: earth, moon: moon);
  }

  static bool showsFrame(double workProgress) => workProgress >= frameProgress;

  /// Null means that the plot has no district, or one without its own model.
  /// Reserved plots resolve too, so the model can load before completion.
  static String? resolvePlotCompletedAsset({
    required bool earth,
    required bool moon,
    required ScenePlot plot,
  }) {
    final level = plot.level.clamp(1, 3);
    // Neighbours of the same kind alternate while they are still level 1.
    final alternate = plot.index.isOdd ? 2 : 1;
    String grown(String family) =>
        '${family}_v${level == 1 ? alternate : level}';
    String paired(String family) => '${family}_v${level == 1 ? alternate : 2}';
    String extended(String family) => '${family}_v${level == 1 ? 1 : 2}';

    if (moon) {
      return switch (plot.districtId) {
        'moon_outpost' => paired('moon_outpost'),
        'moon_solar' || 'solar' => paired('moon_solar'),
        'moon_extractor' || 'extractor' => paired('moon_extractor'),
        'moon_spaceport' || 'spaceport' => paired('moon_spaceport'),
        _ => null,
      };
    }
    if (earth) {
      return switch (plot.districtId) {
        'housing' => 'earth_housing_v$level',
        'campus' => extended('earth_campus'),
        'industry' => extended('earth_industry'),
        'solar' => extended('earth_solar'),
        'spaceport' => extended('earth_spaceport'),
        'space_elevator' => 'earth_space_elevator_v1',
        _ => null,
      };
    }
    return switch (plot.districtId) {
      'mars_habitat' => grown(
        plot.habitatStyle == 'underground' ? 'mars_hab_ug' : 'mars_hab_dome',
      ),
      'turn_ice_mine' || 'extractor' => grown('mars_ice_mine'),
      'greenhouse' => grown('mars_greenhouse'),
      'turn_workshop' || 'industry' => grown('mars_workshop'),
      'solar' =>
        level == 3 || (level == 1 && plot.terrain == 'ridge')
            ? 'mars_power_rtg_v1'
            : paired('mars_power_solar'),
      'mars_lab' || 'campus' => extended('mars_lab'),
      _ => null,
    };
  }

  static String resolvePlotFoundationAsset(ScenePlot plot) =>
      switch (_siteKind(plot)) {
        _SiteKind.dome => 'const_pad_dome_v1',
        _SiteKind.underground || _SiteKind.ice => 'const_pad_pit_v1',
        _ => 'const_pad_flat_v1',
      };

  static String resolvePlotFrameAsset(ScenePlot plot) =>
      _frame(_siteKind(plot));

  static CitySiteVehicles resolvePlotVehicles({
    required bool earth,
    required bool moon,
    required ScenePlot plot,
  }) {
    if (moon) return (rover: 'veh_moon_rover_v1', crane: _crane);
    if (earth) return (rover: 'veh_earth_truck_v1', crane: _crane);
    return switch (_siteKind(plot)) {
      _SiteKind.underground ||
      _SiteKind.ice => (rover: 'veh_mars_excavator_v1', crane: _crane),
      _SiteKind.greenhouse ||
      _SiteKind.power => (rover: _rover, crane: 'veh_mars_mobile_crane_v1'),
      _SiteKind.work => (rover: 'veh_mars_hauler_v1', crane: _crane),
      _SiteKind.dome => (rover: _rover, crane: _crane),
    };
  }

  /// The machine that levels an empty plot before anything is delivered.
  static String resolveGraderAsset({required bool earth, required bool moon}) =>
      moon
      ? 'veh_moon_rover_v1'
      : earth
      ? 'veh_earth_truck_v1'
      : 'veh_mars_dozer_v1';

  static String? resolveBuildingCompletedAsset(SceneBuilding building) =>
      switch (building.catalogId) {
        'base_lab' => 'fac_base_lab_v1',
        'B01' => 'fac_b01_hydroponic_v1',
        'B13' => 'fac_b13_food_depot_v1',
        'R01' => 'fac_r01_analysis_v1',
        'R05' => 'fac_r05_ice_rig_v1',
        'R07' => 'fac_r07_water_plant_v1',
        'R15' => 'fac_r15_fab_lab_v1',
        'E09' => 'fac_e09_battery_v1',
        'E10' => 'fac_e10_electrolysis_v1',
        'E13' => 'fac_e13_grid_hub_v1',
        'M08' => 'fac_m08_maint_bay_v1',
        'M25' => 'fac_m25_reusable_hangar_v1',
        'M13' => 'fac_m13_lunar_hangar_v1',
        _ => null,
      };

  static String resolveBuildingFoundationAsset(SceneBuilding building) =>
      building.catalogId == 'R05' ? 'const_pad_pit_v1' : 'const_pad_flat_v1';

  static String resolveBuildingFrameAsset(SceneBuilding building) =>
      _frame(switch (building.catalogId) {
        'B01' => _SiteKind.greenhouse,
        'R05' => _SiteKind.ice,
        _ => _SiteKind.work,
      });

  static CitySiteVehicles resolveBuildingVehicles({
    required bool earth,
    required bool moon,
  }) => (
    rover: moon
        ? 'veh_moon_rover_v1'
        : earth
        ? 'veh_earth_truck_v1'
        : _rover,
    crane: _crane,
  );

  /// Accepts a research facility or a spaceport district.
  static String? resolveSpacecraftAsset(String catalogId) =>
      switch (catalogId) {
        'M25' || 'spaceport' => 'sc_cargo_rocket_v1',
        'M13' || 'moon_spaceport' => 'sc_lunar_shuttle_v1',
        _ => null,
      };

  static Set<String> resolveEnvironmentAssets({
    required bool earth,
    required bool moon,
  }) {
    if (moon) {
      return const {
        'env_moon_rock_a',
        'env_moon_ice_a',
        'veh_moon_rover_v1',
        'prop_service_yard_v1',
      };
    }
    if (earth) {
      return const {
        headquarters,
        riverBridge,
        'env_earth_tree_broad_a',
        'env_earth_tree_broad_b',
        'env_earth_tree_pine_a',
        'env_earth_rock_a',
        'prop_earth_park_v1',
        'prop_service_yard_v1',
        'veh_earth_car_v1',
      };
    }
    return const {
      'env_mars_rock_a',
      'env_mars_rock_b',
      'env_mars_rock_c',
      'env_mars_ice_a',
      'env_mars_ice_b',
      'env_mars_mineral_a',
      ..._marsAccents,
      'veh_mars_press_rover_v1',
      'veh_mars_drone_v1',
    };
  }

  static const _marsAccents = [
    'prop_mars_tank_v1',
    'prop_mars_sphere_tank_v1',
    'prop_mars_comm_dish_v1',
    'prop_mars_crate_stack_v1',
    'prop_mars_solar_aux_v1',
    'prop_mars_beacon_v1',
  ];

  /// The natural outcrop drawn on an undeveloped plot.
  static String resolveOutcropAsset({
    required bool earth,
    required bool moon,
    required String terrain,
    required int variation,
  }) {
    if (moon) return terrain == 'ice' ? 'env_moon_ice_a' : 'env_moon_rock_a';
    if (earth) return 'env_earth_rock_a';
    return switch (terrain) {
      'ice' => variation.isEven ? 'env_mars_ice_a' : 'env_mars_ice_b',
      'mineral' => 'env_mars_mineral_a',
      'ridge' => 'env_mars_rock_b',
      'crater' => 'env_mars_rock_c',
      _ => 'env_mars_rock_a',
    };
  }

  static String resolveTreeAsset(int variation) => switch (variation % 3) {
    0 => 'env_earth_tree_broad_a',
    1 => 'env_earth_tree_broad_b',
    _ => 'env_earth_tree_pine_a',
  };

  /// Small equipment beside a completed district: one fixed prop, one visitor.
  static ({String prop, String? visitor}) resolveAccents({
    required bool earth,
    required bool moon,
    required ScenePlot plot,
  }) {
    if (moon) {
      return (
        prop: 'prop_service_yard_v1',
        visitor: plot.index.isEven ? 'veh_moon_rover_v1' : null,
      );
    }
    if (earth) {
      final residential = const {'housing', 'campus'}.contains(plot.districtId);
      return (
        prop: residential ? 'prop_earth_park_v1' : 'prop_service_yard_v1',
        visitor: 'veh_earth_car_v1',
      );
    }
    return (
      prop: _marsAccents[plot.index % _marsAccents.length],
      visitor: switch (plot.index % 4) {
        0 => 'veh_mars_press_rover_v1',
        2 => 'veh_mars_drone_v1',
        _ => null,
      },
    );
  }

  /// Every model a site needs while it is being built.
  static Set<String> constructionAssetsForPlot({
    required bool earth,
    required bool moon,
    required ScenePlot plot,
  }) {
    final vehicles = resolvePlotVehicles(earth: earth, moon: moon, plot: plot);
    return {
      siteMarker,
      dropModule,
      scaffold,
      resolveGraderAsset(earth: earth, moon: moon),
      resolvePlotFoundationAsset(plot),
      resolvePlotFrameAsset(plot),
      vehicles.rover,
      vehicles.crane,
    };
  }

  static Set<String> constructionAssetsForBuilding({
    required bool earth,
    required bool moon,
    required SceneBuilding building,
  }) {
    final vehicles = resolveBuildingVehicles(earth: earth, moon: moon);
    return {
      siteMarker,
      dropModule,
      scaffold,
      resolveGraderAsset(earth: earth, moon: moon),
      resolveBuildingFoundationAsset(building),
      resolveBuildingFrameAsset(building),
      vehicles.rover,
      vehicles.crane,
    };
  }

  /// Models for what is on the board now, plus the body's scenery and the
  /// standard machines. Models of another body are never included.
  static Set<String> requiredAssetsForScene({
    required bool earth,
    required bool moon,
    required List<ScenePlot> plots,
    required List<SceneBuilding> buildings,
  }) {
    final standard = resolveBuildingVehicles(earth: earth, moon: moon);
    final required = <String?>{
      ...resolveEnvironmentAssets(earth: earth, moon: moon),
      standard.rover,
      standard.crane,
    };
    void addBuilding(SceneBuilding building) {
      required.add(resolveBuildingCompletedAsset(building));
      if (building.vehiclePresent) {
        required.add(resolveSpacecraftAsset(building.catalogId));
      }
      if (!building.isBuilt) {
        required.addAll(
          constructionAssetsForBuilding(
            earth: earth,
            moon: moon,
            building: building,
          ),
        );
      }
    }

    for (final plot in plots) {
      if (plot.districtId != null) {
        required
          ..add(resolvePlotCompletedAsset(earth: earth, moon: moon, plot: plot))
          ..add(resolveSpacecraftAsset(plot.districtId!));
        if (plot.workState != SceneWorkState.none) {
          required.addAll(
            constructionAssetsForPlot(earth: earth, moon: moon, plot: plot),
          );
        }
      }
      plot.buildings.forEach(addBuilding);
    }
    for (final building in buildings) {
      // The original laboratory is part of the headquarters scenery.
      if (building.id != 'base_lab') addBuilding(building);
    }
    return {
      for (final id in required)
        if (id != null && isUsableOn(id, earth: earth, moon: moon)) id,
    };
  }

  /// Substitutes in order of preference, excluding [assetId] itself. An empty
  /// result, or none of them loaded, leaves the procedural mesh in place.
  static List<String> fallbackAssetIds(String assetId) {
    final special = switch (assetId) {
      'mars_power_rtg_v1' => const [
        'mars_power_solar_v2',
        'mars_power_solar_v1',
      ],
      'const_pad_dome_v1' || 'const_pad_pit_v1' => const ['const_pad_flat_v1'],
      'veh_mars_mobile_crane_v1' => const [_crane],
      'veh_mars_dozer_v1' ||
      'veh_mars_hauler_v1' ||
      'veh_mars_excavator_v1' ||
      'veh_mars_press_rover_v1' ||
      'veh_moon_rover_v1' ||
      'veh_earth_truck_v1' => const [_rover],
      'env_mars_rock_b' || 'env_mars_rock_c' => const ['env_mars_rock_a'],
      'env_mars_ice_b' => const ['env_mars_ice_a'],
      'env_earth_tree_broad_b' => const ['env_earth_tree_broad_a'],
      _ => null,
    };
    if (special != null) return special;
    final match = RegExp(r'^(.+_v)(\d+)$').firstMatch(assetId);
    if (match == null) return const [];
    return [
      for (var version = int.parse(match[2]!) - 1; version > 0; version--)
        '${match[1]}$version',
    ];
  }

  static _SiteKind _siteKind(ScenePlot plot) => switch (plot.districtId) {
    'mars_habitat' =>
      plot.habitatStyle == 'underground'
          ? _SiteKind.underground
          : _SiteKind.dome,
    'moon_outpost' => _SiteKind.dome,
    'turn_ice_mine' || 'extractor' || 'moon_extractor' => _SiteKind.ice,
    'greenhouse' => _SiteKind.greenhouse,
    'solar' || 'moon_solar' => _SiteKind.power,
    _ => _SiteKind.work,
  };

  static String _frame(_SiteKind kind) => switch (kind) {
    _SiteKind.dome => 'const_frame_dome_v1',
    _SiteKind.underground => 'const_frame_ug_v1',
    _SiteKind.ice => 'const_frame_ice_v1',
    _SiteKind.greenhouse => 'const_frame_green_v1',
    _SiteKind.work => 'const_frame_work_v1',
    _SiteKind.power => 'const_frame_power_v1',
  };
}

enum _SiteKind { dome, underground, ice, greenhouse, work, power }
