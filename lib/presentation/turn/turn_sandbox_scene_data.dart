import 'package:flutter/material.dart';

import '../../domain/game_content.dart';
import '../../domain/turn/turn_sandbox_state.dart';
import '../../rendering/city_scene.dart';

List<ScenePlot> scenePlotsForSandbox(SandboxBoard board) {
  final city = board.planet.definition;
  return [
    for (var index = 0; index < city.plotCount; index++)
      _scenePlot(board, city, index),
  ];
}

ScenePlot _scenePlot(SandboxBoard board, CityDefinition city, int index) {
  final terrain = city.terrainAt(index);
  final terrainName = sandboxTerrainName(terrain);
  final placement = board.placementAt(index);
  if (placement == null) {
    return ScenePlot(index: index, terrain: terrain, terrainName: terrainName);
  }
  final buildable = placement.buildable;
  return switch (buildable.kind) {
    SandboxBuildKind.district => ScenePlot(
      index: index,
      terrain: terrain,
      terrainName: terrainName,
      districtId: buildable.sceneId,
      districtName: buildable.fullLabel,
      habitatStyle: buildable.habitatStyle,
      level: placement.level,
    ),
    SandboxBuildKind.facility => ScenePlot(
      index: index,
      terrain: terrain,
      terrainName: terrainName,
      buildings: [
        SceneBuilding(
          // One id per plot: another facility here is then a rebuild, which
          // takes the old one down first.
          id: 'sb-${board.planet.name}-p$index',
          catalogId: buildable.sceneId,
          name: buildable.fullLabel,
          slotIndex: 0,
          operational: true,
          occupiesWholePlot: true,
        ),
      ],
    ),
  };
}

String sandboxTerrainName(String terrain) =>
    GameContent.terrainNames[terrain] ?? '未分類の地形';

String sandboxPlotName(SandboxPlanet planet, int plotIndex) =>
    '区画${plotIndex + 1} · '
    '${sandboxTerrainName(planet.definition.terrainAt(plotIndex))}';

/// What stands on a plot, with a level only where there is more than one.
String sandboxPlacementName(
  SandboxPlotPlacement? placement, {
  bool short = false,
}) {
  if (placement == null) return '空き地';
  final buildable = placement.buildable;
  final name = short ? buildable.shortLabel : buildable.fullLabel;
  return buildable.maxLevel == 1 ? name : '$name Lv${placement.level}';
}

IconData sandboxPlanetIcon(SandboxPlanet planet) => switch (planet) {
  SandboxPlanet.earth => Icons.public_rounded,
  SandboxPlanet.moon => Icons.nightlight_round,
  SandboxPlanet.mars => Icons.language_rounded,
};

Color sandboxPlanetColor(SandboxPlanet planet) => switch (planet) {
  SandboxPlanet.earth => const Color(0xFF60A5FA),
  SandboxPlanet.moon => const Color(0xFFE2E8F0),
  SandboxPlanet.mars => const Color(0xFFFB923C),
};

IconData sandboxBuildableIcon(SandboxBuildable item) => switch (item.sceneId) {
  'housing' => Icons.apartment_rounded,
  'campus' || 'mars_lab' => Icons.school_outlined,
  'industry' => Icons.factory_outlined,
  'solar' || 'moon_solar' => Icons.bolt_outlined,
  'spaceport' || 'moon_spaceport' => Icons.rocket_launch_outlined,
  'space_elevator' => Icons.elevator_outlined,
  'moon_outpost' => Icons.holiday_village_outlined,
  'moon_extractor' => Icons.hardware_outlined,
  'mars_habitat' =>
    item.habitatStyle == 'underground'
        ? Icons.foundation_rounded
        : Icons.roofing_rounded,
  'turn_ice_mine' || 'R05' => Icons.ac_unit_rounded,
  'greenhouse' => Icons.eco_outlined,
  'turn_workshop' => Icons.precision_manufacturing_outlined,
  'M25' || 'M13' => Icons.rocket_outlined,
  'base_lab' => Icons.science_outlined,
  'B01' => Icons.grass_rounded,
  'B13' => Icons.inventory_2_outlined,
  'R01' => Icons.biotech_outlined,
  'R07' => Icons.water_drop_outlined,
  'R15' => Icons.handyman_outlined,
  'E09' => Icons.battery_charging_full_rounded,
  'E10' => Icons.bubble_chart_outlined,
  'E13' => Icons.hub_outlined,
  'M08' => Icons.build_outlined,
  _ => Icons.domain_outlined,
};
