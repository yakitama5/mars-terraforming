import 'dart:async';
import 'dart:convert';

import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/save_repository.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';

const residence = TurnDistrictType.residence;
const iceMine = TurnDistrictType.iceMine;
const greenhouse = TurnDistrictType.greenhouse;
const workshop = TurnDistrictType.workshop;
const powerPlant = TurnDistrictType.powerPlant;

final arcadia = GameContent.cities['mars_arcadia']!;

/// Every plot shares one terrain, so only the tested condition varies.
final plainCity = CityDefinition(
  id: 'test_plain',
  name: 'test',
  planet: 'mars',
  latitude: 0,
  longitude: 0,
  description: '',
  terrain: List.filled(25, 'plain'),
);

Map<int, TurnDistrictType> all(Iterable<int> plots, TurnDistrictType type) => {
  for (final plot in plots) plot: type,
};

TurnGameState newWorld() =>
    TurnGameState.initial(worldId: 'world', seed: 'test-seed');

TurnPlan build(
  int plotIndex,
  TurnDistrictType type, {
  DoctrineId? doctrine,
  int? center,
}) => TurnPlan(
  construction: TurnConstruction(plotIndex: plotIndex, type: type),
  doctrineId: doctrine,
  compactCenter: center,
);

/// Sixteen legal turns for `test-seed`, including rebuilds, the district
/// limit, a compact center and a goal first met on turn 32.
final recordedRoute = <TurnPlan>[
  build(10, residence, doctrine: DoctrineId.greenBelt),
  build(0, powerPlant),
  build(20, residence),
  build(16, workshop),
  build(1, iceMine, doctrine: DoctrineId.compactCore, center: 8),
  build(19, powerPlant),
  build(0, greenhouse),
  build(21, residence),
  build(22, residence, doctrine: DoctrineId.corridor),
  build(5, iceMine),
  build(6, workshop),
  build(6, powerPlant),
  build(6, workshop),
  TurnPlan.empty,
  build(6, powerPlant),
  TurnPlan.empty,
];

/// Plays the first [turns] of [recordedRoute] without any storage.
TurnGameState playRoute(int turns) {
  var state = newWorld();
  for (final plan in recordedRoute.take(turns)) {
    state = TurnResolver.resolve(state.copyWith(plan: plan)).state;
  }
  return state;
}

TurnGameState withCity(
  TurnGameState state, {
  Map<int, TurnDistrictType>? districts,
  List<OwnedDoctrine>? doctrines,
  TurnStocks? stocks,
  int? residents,
  int? turn,
  int? goalFirstMetTurn,
}) => TurnGameState(
  worldId: state.worldId,
  seed: state.seed,
  scenarioId: state.scenarioId,
  scenarioVersion: state.scenarioVersion,
  turn: turn ?? state.turn,
  openingSeen: state.openingSeen,
  reportAcknowledged: state.reportAcknowledged,
  city: TurnCityState(
    cityId: state.city.cityId,
    districts: districts ?? state.city.districts,
    stocks: stocks ?? state.city.stocks,
    residents: residents ?? state.city.residents,
    doctrines: doctrines ?? state.city.doctrines,
  ),
  goalFirstMetTurn: goalFirstMetTurn,
);

/// A deep copy that can be edited like a stored file.
Map<String, dynamic> jsonCopy(Map<String, dynamic> json) =>
    jsonDecode(jsonEncode(json)) as Map<String, dynamic>;

class MemoryRepository implements SaveRepository {
  MemoryRepository([this.data]);
  Map<String, dynamic>? data;
  int saves = 0;
  Object? failure;

  /// While set, saves wait here after being requested.
  Completer<void>? gate;

  @override
  Future<SaveLoadResult> load() async => SaveLoadResult(
    data: data == null ? null : jsonCopy(data!),
    recovered: false,
    generation: saves,
  );

  @override
  Future<void> save(Map<String, dynamic> snapshot) async {
    final copy = jsonCopy(snapshot);
    await gate?.future;
    if (failure case final error?) throw error;
    data = copy;
    saves++;
  }
}
