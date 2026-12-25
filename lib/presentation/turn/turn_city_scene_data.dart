import '../../domain/turn/turn_resolver.dart';
import '../../domain/game_content.dart';
import '../../rendering/city_scene.dart';
import 'turn_format.dart';

/// Completed districts stay on the map until a rebuild is confirmed. Only a
/// planned new district appears as a reservation.
List<ScenePlot> scenePlotsForTurn(
  TurnGameState state,
  CityMultipliers multipliers,
) {
  final city = state.city.definition;
  final planned = state.plan.construction;
  return [
    for (var index = 0; index < city.plotCount; index++)
      _scenePlot(
        city: city,
        index: index,
        type: state.city.districts[index],
        plannedType: planned?.plotIndex == index ? planned!.type : null,
        multiplier: multipliers.plots[index],
      ),
  ];
}

ScenePlot _scenePlot({
  required CityDefinition city,
  required int index,
  required TurnDistrictType? type,
  required TurnDistrictType? plannedType,
  required PlotMultiplier? multiplier,
}) {
  final shown = type ?? plannedType;
  final terrain = city.terrainAt(index);
  return ScenePlot(
    index: index,
    terrain: terrain,
    terrainName: terrainName(city, index),
    districtId: shown == null ? null : sceneDistrictId(shown),
    districtName: shown == null ? null : districtName(shown),
    habitatStyle: shown != TurnDistrictType.residence
        ? null
        : terrain == 'crater'
        ? 'underground'
        : 'dome',
    level: type == null ? 0 : 1,
    workState: type == null && plannedType != null
        ? SceneWorkState.queued
        : SceneWorkState.none,
    // Read aloud after the district's name.
    workLabel: [
      if (type != null) terrainName(city, index),
      if (multiplier != null) '倍率${formatMultiplier(multiplier.outputPpm)}',
      if (plannedType != null)
        type == null
            ? '${districtName(plannedType)}を新設する計画'
            : '${districtName(plannedType)}へ建て替える計画',
    ].join('、').nullIfEmpty,
  );
}

String sceneDistrictId(TurnDistrictType type) => switch (type) {
  TurnDistrictType.residence => 'mars_habitat',
  TurnDistrictType.iceMine => 'turn_ice_mine',
  TurnDistrictType.greenhouse => 'greenhouse',
  TurnDistrictType.workshop => 'turn_workshop',
  TurnDistrictType.powerPlant => 'solar',
};

extension on String {
  String? get nullIfEmpty => isEmpty ? null : this;
}
