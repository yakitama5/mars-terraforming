import '../game_content.dart';
import 'turn_resolver.dart';

export 'city_economy.dart';

/// A doctrine taken on a scenario turn. The compact center never moves.
class OwnedDoctrine {
  const OwnedDoctrine({
    required this.id,
    required this.acquiredTurn,
    this.centerPlot,
  });
  final DoctrineId id;
  final int acquiredTurn;
  final int? centerPlot;

  Map<String, dynamic> toJson() => {
    'id': id.name,
    'acquiredTurn': acquiredTurn,
    if (centerPlot != null) 'centerPlot': centerPlot,
  };
}

class TurnCityState {
  TurnCityState({
    required this.cityId,
    required Map<int, TurnDistrictType> districts,
    required this.stocks,
    required this.residents,
    required List<OwnedDoctrine> doctrines,
  }) : districts = Map.unmodifiable({
         for (final plot in districts.keys.toList()..sort())
           plot: districts[plot]!,
       }),
       doctrines = List.unmodifiable(doctrines);
  final String cityId;

  /// Plot index -> completed district, always in plot order.
  final Map<int, TurnDistrictType> districts;
  final TurnStocks stocks;
  final int residents;

  /// In acquisition order.
  final List<OwnedDoctrine> doctrines;

  CityDefinition get definition => GameContent.cities[cityId]!;
  Map<DoctrineId, int?> get doctrineCenters => {
    for (final doctrine in doctrines) doctrine.id: doctrine.centerPlot,
  };

  Map<String, dynamic> toJson() => {
    'cityId': cityId,
    'districts': [
      for (final MapEntry(:key, :value) in districts.entries)
        {'plotIndex': key, 'type': value.name},
    ],
    'stocks': {
      'water': stocks.water,
      'food': stocks.food,
      'equipment': stocks.equipment,
    },
    'residents': residents,
    'doctrines': [for (final doctrine in doctrines) doctrine.toJson()],
  };
}

class TurnConstruction {
  const TurnConstruction({required this.plotIndex, required this.type});
  final int plotIndex;
  final TurnDistrictType type;

  Map<String, dynamic> toJson() => {'plotIndex': plotIndex, 'type': type.name};

  @override
  bool operator ==(Object other) =>
      other is TurnConstruction &&
      other.plotIndex == plotIndex &&
      other.type == type;
  @override
  int get hashCode => Object.hash(plotIndex, type);
}

/// The editable orders of the current turn. Building nothing is a valid order.
class TurnPlan {
  const TurnPlan({this.construction, this.doctrineId, this.compactCenter});
  static const empty = TurnPlan();
  final TurnConstruction? construction;
  final DoctrineId? doctrineId;
  final int? compactCenter;

  Map<String, dynamic> toJson() => {
    'construction': construction?.toJson(),
    'doctrineId': doctrineId?.name,
    'compactCenter': compactCenter,
  };

  @override
  bool operator ==(Object other) =>
      other is TurnPlan &&
      other.construction == construction &&
      other.doctrineId == doctrineId &&
      other.compactCenter == compactCenter;
  @override
  int get hashCode => Object.hash(construction, doctrineId, compactCenter);
}

/// What the confirmed turn did. Kept only for the latest turn.
class TurnReport {
  const TurnReport({
    required this.turn,
    required this.plan,
    required this.replacedType,
    required this.ledger,
    required this.goalMet,
  });
  final int turn;
  final TurnPlan plan;

  /// The district removed by a rebuild; null for a new or absent build.
  final TurnDistrictType? replacedType;
  final TurnLedger ledger;
  final bool goalMet;

  Map<String, dynamic> toJson() => {
    'turn': turn,
    'plan': plan.toJson(),
    'replacedType': replacedType?.name,
    'ledger': ledger.toJson(),
    'goalMet': goalMet,
  };
}

/// Immutable snapshot of one turn-based world. Multipliers and balances are
/// derived from the layout and are therefore never part of this state.
class TurnGameState {
  const TurnGameState({
    required this.worldId,
    required this.seed,
    required this.scenarioId,
    required this.scenarioVersion,
    required this.turn,
    required this.openingSeen,
    required this.reportAcknowledged,
    required this.city,
    this.plan = TurnPlan.empty,
    this.report,
    this.goalFirstMetTurn,
  });

  factory TurnGameState.initial({
    required String worldId,
    required String seed,
    bool openingSeen = false,
  }) {
    const scenario = TurnGameContent.scenario;
    return TurnGameState(
      worldId: worldId,
      seed: seed,
      scenarioId: scenario.id,
      scenarioVersion: scenario.version,
      turn: scenario.firstTurn,
      openingSeen: openingSeen,
      reportAcknowledged: true,
      city: TurnCityState(
        cityId: scenario.cityId,
        districts: scenario.initialDistricts,
        stocks: TurnStocks(
          water: scenario.initialWater,
          food: scenario.initialFood,
          equipment: scenario.initialEquipment,
        ),
        residents: scenario.initialResidents,
        doctrines: const [],
      ),
    );
  }

  /// Accepts only complete, consistent data of exactly these rules. Any doubt
  /// throws [FormatException], so callers never replace the stored world.
  factory TurnGameState.fromJson(Map<String, dynamic> json) {
    const scenario = TurnGameContent.scenario;
    if (json['gameMode'] != gameMode ||
        json['turnSchemaVersion'] != schemaVersion ||
        json['rulesVersion'] != TurnGameContent.rulesVersion ||
        json['scenarioId'] != scenario.id ||
        json['scenarioVersion'] != scenario.version) {
      throw const FormatException('未対応のゲーム形式またはルール版です。元のデータを保持してください。');
    }
    final turn = _int(json, 'turn', scenario.firstTurn, scenario.endedTurn);
    final city = _readCity(_map(json, 'city'), turn);
    final report = json['report'] == null
        ? null
        : _readReport(_map(json, 'report'), city, turn);
    final goalFirstMetTurn = json['goalFirstMetTurn'] == null
        ? null
        : _int(json, 'goalFirstMetTurn', scenario.firstTurn, turn - 1);
    final reportAcknowledged = _bool(json, 'reportAcknowledged');
    _require((report == null) == (turn == scenario.firstTurn), 'report');
    _require(report != null || reportAcknowledged, 'reportAcknowledged');
    _require(
      report == null || !report.goalMet || goalFirstMetTurn != null,
      'goalFirstMetTurn',
    );
    _require(
      goalFirstMetTurn != turn - 1 || (report?.goalMet ?? false),
      'goalFirstMetTurn',
    );
    final state = TurnGameState(
      worldId: _text(json, 'worldId'),
      seed: _text(json, 'seed'),
      scenarioId: scenario.id,
      scenarioVersion: scenario.version,
      turn: turn,
      openingSeen: _bool(json, 'openingSeen'),
      reportAcknowledged: reportAcknowledged,
      city: city,
      plan: _readPlan(_map(json, 'plan')),
      report: report,
      goalFirstMetTurn: goalFirstMetTurn,
    );
    if (state.isEnded) {
      _require(state.plan == TurnPlan.empty, 'plan');
    } else {
      final issue = TurnResolver.validate(state, state.plan);
      _require(issue == null || issue.isIncomplete, 'plan');
    }
    return state;
  }

  static const gameMode = 'turn';
  static const schemaVersion = 1;

  final String worldId, seed, scenarioId;
  final int scenarioVersion;

  /// The turn being planned; [ScenarioDefinition.endedTurn] once finished.
  final int turn;
  final bool openingSeen, reportAcknowledged;
  final TurnCityState city;
  final TurnPlan plan;
  final TurnReport? report;
  final int? goalFirstMetTurn;

  ScenarioDefinition get scenario => TurnGameContent.scenario;
  bool get isEnded => turn >= scenario.endedTurn;

  TurnGameState copyWith({
    bool? openingSeen,
    bool? reportAcknowledged,
    TurnPlan? plan,
  }) => TurnGameState(
    worldId: worldId,
    seed: seed,
    scenarioId: scenarioId,
    scenarioVersion: scenarioVersion,
    turn: turn,
    openingSeen: openingSeen ?? this.openingSeen,
    reportAcknowledged: reportAcknowledged ?? this.reportAcknowledged,
    city: city,
    plan: plan ?? this.plan,
    report: report,
    goalFirstMetTurn: goalFirstMetTurn,
  );

  Map<String, dynamic> toJson() => {
    'gameMode': gameMode,
    'turnSchemaVersion': schemaVersion,
    'rulesVersion': TurnGameContent.rulesVersion,
    'worldId': worldId,
    'seed': seed,
    'scenarioId': scenarioId,
    'scenarioVersion': scenarioVersion,
    'turn': turn,
    'openingSeen': openingSeen,
    'goalFirstMetTurn': goalFirstMetTurn,
    'city': city.toJson(),
    'plan': plan.toJson(),
    'report': report?.toJson(),
    'reportAcknowledged': reportAcknowledged,
  };
}

/// Keeps every later multiplication exact, including on the web.
const _maxAmount = 1000000000;

Never _reject(String field) =>
    throw FormatException('ターン制の保存データが不正です（$field）。元のデータを保持してください。');

void _require(bool condition, String field) {
  if (!condition) _reject(field);
}

Map<String, dynamic> _map(Map<String, dynamic> json, String key) {
  final value = json[key];
  return value is Map<String, dynamic> ? value : _reject(key);
}

List<Map<String, dynamic>> _maps(Map<String, dynamic> json, String key) {
  final value = json[key];
  if (value is! List) _reject(key);
  return [
    for (final item in value)
      item is Map<String, dynamic> ? item : _reject(key),
  ];
}

int _int(Map<String, dynamic> json, String key, int min, int max) {
  final value = json[key];
  return value is int && value >= min && value <= max ? value : _reject(key);
}

bool _bool(Map<String, dynamic> json, String key) {
  final value = json[key];
  return value is bool ? value : _reject(key);
}

String _text(Map<String, dynamic> json, String key) {
  final value = json[key];
  return value is String && value.isNotEmpty ? value : _reject(key);
}

T _named<T extends Enum>(
  List<T> values,
  Map<String, dynamic> json,
  String key,
) => values.firstWhere(
  (value) => value.name == json[key],
  orElse: () => _reject(key),
);

TurnStocks _readStocks(Map<String, dynamic> json) => TurnStocks(
  water: _int(json, 'water', 0, _maxAmount),
  food: _int(json, 'food', 0, _maxAmount),
  equipment: _int(json, 'equipment', 0, _maxAmount),
);

TurnCityState _readCity(Map<String, dynamic> json, int turn) {
  const scenario = TurnGameContent.scenario;
  _require(json['cityId'] == scenario.cityId, 'cityId');
  final definition = GameContent.cities[scenario.cityId]!;
  final districts = <int, TurnDistrictType>{};
  for (final item in _maps(json, 'districts')) {
    final plot = _int(item, 'plotIndex', 0, definition.plotCount - 1);
    final type = _named(TurnDistrictType.values, item, 'type');
    _require(!districts.containsKey(plot), 'plotIndex');
    _require(
      TurnGameContent.districts[type]!.canBuildOn(definition.terrainAt(plot)),
      'type',
    );
    districts[plot] = type;
  }
  _require(districts.length <= scenario.districtLimit, 'districts');
  final doctrines = <OwnedDoctrine>[];
  for (final item in _maps(json, 'doctrines')) {
    final id = _named(DoctrineId.values, item, 'id');
    _require(doctrines.every((owned) => owned.id != id), 'doctrines');
    final isCompact = id == DoctrineId.compactCore;
    _require(isCompact || item['centerPlot'] == null, 'centerPlot');
    doctrines.add(
      OwnedDoctrine(
        id: id,
        acquiredTurn: _int(
          item,
          'acquiredTurn',
          scenario.firstTurn,
          scenario.lastTurn,
        ),
        centerPlot: isCompact
            ? _int(item, 'centerPlot', 0, definition.plotCount - 1)
            : null,
      ),
    );
  }
  // Choosing is mandatory, so each passed doctrine turn has exactly one entry.
  final passed = scenario.doctrineTurns.where((t) => t < turn).toList();
  _require(doctrines.length == passed.length, 'doctrines');
  for (var i = 0; i < passed.length; i++) {
    _require(doctrines[i].acquiredTurn == passed[i], 'acquiredTurn');
  }
  return TurnCityState(
    cityId: scenario.cityId,
    districts: districts,
    stocks: _readStocks(_map(json, 'stocks')),
    residents: _int(json, 'residents', 0, _maxAmount),
    doctrines: doctrines,
  );
}

TurnPlan _readPlan(Map<String, dynamic> json) {
  const scenario = TurnGameContent.scenario;
  final lastPlot = GameContent.cities[scenario.cityId]!.plotCount - 1;
  final construction = json['construction'] == null
      ? null
      : _map(json, 'construction');
  return TurnPlan(
    construction: construction == null
        ? null
        : TurnConstruction(
            plotIndex: _int(construction, 'plotIndex', 0, lastPlot),
            type: _named(TurnDistrictType.values, construction, 'type'),
          ),
    doctrineId: json['doctrineId'] == null
        ? null
        : _named(DoctrineId.values, json, 'doctrineId'),
    compactCenter: json['compactCenter'] == null
        ? null
        : _int(json, 'compactCenter', 0, lastPlot),
  );
}

TurnReport _readReport(
  Map<String, dynamic> json,
  TurnCityState city,
  int turn,
) {
  final plan = _readPlan(_map(json, 'plan'));
  final built = plan.construction;
  final replacedType = json['replacedType'] == null
      ? null
      : _named(TurnDistrictType.values, json, 'replacedType');
  final reportTurn = _int(json, 'turn', turn - 1, turn - 1);
  _require(
    built == null
        ? replacedType == null
        : city.districts[built.plotIndex] == built.type &&
              replacedType != built.type,
    'construction',
  );
  final acquired = city.doctrines
      .where((doctrine) => doctrine.acquiredTurn == reportTurn)
      .firstOrNull;
  _require(
    plan.doctrineId == acquired?.id &&
        plan.compactCenter == acquired?.centerPlot,
    'doctrineId',
  );
  final ledger = _readLedger(_map(json, 'ledger'));
  _require(
    ledger.stocksAfter == city.stocks &&
        ledger.residentsAfter == city.residents,
    'ledger',
  );
  return TurnReport(
    turn: reportTurn,
    plan: plan,
    replacedType: replacedType,
    ledger: ledger,
    goalMet: _bool(json, 'goalMet'),
  );
}

TurnLedger _readLedger(Map<String, dynamic> json) {
  int amount(String key) => _int(json, key, 0, _maxAmount);
  int rate(String key) => _int(json, key, 0, TurnGameContent.ppmScale);
  return TurnLedger(
    stocksBefore: _readStocks(_map(json, 'stocksBefore')),
    stocksAfter: _readStocks(_map(json, 'stocksAfter')),
    residentsBefore: amount('residentsBefore'),
    residentsAfter: amount('residentsAfter'),
    capacity: amount('capacity'),
    workersRequired: amount('workersRequired'),
    workerRatePpm: rate('workerRatePpm'),
    powerGenerated: amount('powerGenerated'),
    powerDemand: amount('powerDemand'),
    powerRatePpm: rate('powerRatePpm'),
    iceOutput: amount('iceOutput'),
    residentWater: amount('residentWater'),
    potentialHarvest: amount('potentialHarvest'),
    greenhouseWaterNeed: amount('greenhouseWaterNeed'),
    greenhouseWaterUsed: amount('greenhouseWaterUsed'),
    harvest: amount('harvest'),
    residentFood: amount('residentFood'),
    equipmentOutput: amount('equipmentOutput'),
    equipmentUpkeep: amount('equipmentUpkeep'),
  );
}
