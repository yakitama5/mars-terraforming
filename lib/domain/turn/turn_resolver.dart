import '../game_content.dart';
import 'doctrine_draw.dart';
import 'doctrine_evaluator.dart';
import 'turn_game_state.dart';

export 'doctrine_evaluator.dart';
export 'turn_game_state.dart';

enum TurnPlanIssue {
  gameEnded,
  plotOutOfRange,
  terrainNotAllowed,
  districtLimitReached,
  sameDistrictType,
  doctrineNotOffered,
  compactCenterInvalid,
  doctrineRequired,
  compactCenterRequired;

  /// The player is still choosing. Such a plan may be kept as a draft, but it
  /// cannot be confirmed.
  bool get isIncomplete =>
      this == doctrineRequired || this == compactCenterRequired;
}

/// What still separates the city from the prototype goal.
enum TurnGoalGap { residents, water, food, equipment, power }

class TurnPlanException implements Exception {
  const TurnPlanException(this.issue);
  final TurnPlanIssue issue;

  @override
  String toString() => 'TurnPlanException(${issue.name})';
}

/// Everything one turn changes. Preview and confirmation share this value.
class TurnProjection {
  const TurnProjection({
    required this.before,
    required this.after,
    required this.changedPlots,
    required this.report,
    required this.outlook,
    required this.nextState,
  });

  /// Multipliers of the current city and of the city once the plan is applied.
  final CityMultipliers before, after;

  /// Plots whose district or output multiplier changes, in plot order.
  final List<int> changedPlots;
  final TurnReport report;

  /// Next turn's flows if nothing else is ordered.
  final TurnLedger outlook;
  final TurnGameState nextState;
}

/// A preview. [issue] explains why the plan cannot be confirmed yet.
class TurnForecast {
  const TurnForecast({required this.issue, required this.projection});
  final TurnPlanIssue? issue;

  /// Without an unfinished doctrine choice; null when the plan is impossible.
  final TurnProjection? projection;

  CityMultipliers? get before => projection?.before;
  CityMultipliers? get after => projection?.after;
  List<int> get changedPlots => projection?.changedPlots ?? const [];
  TurnReport? get report => projection?.report;
  TurnLedger? get outlook => projection?.outlook;
}

class TurnResolution {
  const TurnResolution({required this.state, required this.projection});
  final TurnGameState state;
  final TurnProjection projection;
  TurnReport get report => projection.report;
  TurnLedger get outlook => projection.outlook;
}

/// Pure turn rules. Nothing here reads a clock or generates randomness.
abstract final class TurnResolver {
  static List<DoctrineId> doctrineCandidates(TurnGameState state) =>
      DoctrineDraw.candidates(
        seed: state.seed,
        scenarioId: state.scenarioId,
        turn: state.turn,
        owned: state.city.doctrines.map((doctrine) => doctrine.id),
      );

  static TurnPlanIssue? validate(TurnGameState state, TurnPlan plan) {
    if (state.isEnded) return TurnPlanIssue.gameEnded;
    final city = state.city.definition;
    bool onMap(int plot) => plot >= 0 && plot < city.plotCount;

    if (plan.construction case final construction?) {
      final plot = construction.plotIndex;
      if (!onMap(plot)) return TurnPlanIssue.plotOutOfRange;
      final definition = TurnGameContent.districts[construction.type]!;
      if (!definition.canBuildOn(city.terrainAt(plot))) {
        return TurnPlanIssue.terrainNotAllowed;
      }
      final current = state.city.districts[plot];
      if (current == construction.type) return TurnPlanIssue.sameDistrictType;
      if (current == null &&
          state.city.districts.length >= state.scenario.districtLimit) {
        return TurnPlanIssue.districtLimitReached;
      }
    }

    final candidates = doctrineCandidates(state);
    final doctrineId = plan.doctrineId;
    final center = plan.compactCenter;
    if (doctrineId != null && !candidates.contains(doctrineId)) {
      return TurnPlanIssue.doctrineNotOffered;
    }
    if (center != null &&
        (doctrineId != DoctrineId.compactCore || !onMap(center))) {
      return TurnPlanIssue.compactCenterInvalid;
    }
    if (doctrineId == null && candidates.isNotEmpty) {
      return TurnPlanIssue.doctrineRequired;
    }
    if (doctrineId == DoctrineId.compactCore && center == null) {
      return TurnPlanIssue.compactCenterRequired;
    }
    return null;
  }

  static TurnForecast forecast(TurnGameState state, TurnPlan plan) {
    final issue = validate(state, plan);
    if (issue != null && !issue.isIncomplete) {
      return TurnForecast(issue: issue, projection: null);
    }
    return TurnForecast(
      issue: issue,
      projection: _compute(
        state,
        issue == null ? plan : TurnPlan(construction: plan.construction),
      ),
    );
  }

  /// Confirms `state.plan`. Throws [TurnPlanException] for an invalid plan.
  static TurnResolution resolve(TurnGameState state) {
    if (validate(state, state.plan) case final issue?) {
      throw TurnPlanException(issue);
    }
    final projection = _compute(state, state.plan);
    return TurnResolution(state: projection.nextState, projection: projection);
  }

  static CityMultipliers multipliers(TurnCityState city) =>
      DoctrineEvaluator.evaluate(
        city: city.definition,
        districts: city.districts,
        doctrines: city.doctrineCenters,
      );

  /// Flows of the coming turn if the city stays as it is.
  static TurnLedger outlook(TurnCityState city) =>
      _run(city, multipliers(city));

  static List<TurnGoalGap> goalGaps({
    required ScenarioDefinition scenario,
    required int residents,
    required TurnLedger outlook,
  }) => [
    if (residents < scenario.goalResidents) TurnGoalGap.residents,
    if (outlook.waterBalance < 0) TurnGoalGap.water,
    if (outlook.foodBalance < 0) TurnGoalGap.food,
    if (outlook.equipmentBalance < 0) TurnGoalGap.equipment,
    if (outlook.powerBalance < 0) TurnGoalGap.power,
  ];

  static bool meetsGoal({
    required ScenarioDefinition scenario,
    required int residents,
    required TurnLedger outlook,
  }) => goalGaps(
    scenario: scenario,
    residents: residents,
    outlook: outlook,
  ).isEmpty;

  static TurnLedger _run(TurnCityState city, CityMultipliers multipliers) =>
      CityEconomy.run(
        city: city.definition,
        districts: city.districts,
        multipliers: multipliers,
        stocks: city.stocks,
        residents: city.residents,
      );

  static TurnProjection _compute(TurnGameState state, TurnPlan plan) {
    final city = state.city;
    final construction = plan.construction;
    final built = TurnCityState(
      cityId: city.cityId,
      districts: {
        ...city.districts,
        if (construction != null) construction.plotIndex: construction.type,
      },
      stocks: city.stocks,
      residents: city.residents,
      doctrines: [
        ...city.doctrines,
        if (plan.doctrineId case final id?)
          OwnedDoctrine(
            id: id,
            acquiredTurn: state.turn,
            centerPlot: plan.compactCenter,
          ),
      ],
    );
    final before = multipliers(city);
    final after = multipliers(built);
    final ledger = _run(built, after);
    final nextCity = TurnCityState(
      cityId: built.cityId,
      districts: built.districts,
      stocks: ledger.stocksAfter,
      residents: ledger.residentsAfter,
      doctrines: built.doctrines,
    );
    final nextLedger = _run(nextCity, after);
    final goalMet = meetsGoal(
      scenario: state.scenario,
      residents: nextCity.residents,
      outlook: nextLedger,
    );
    final report = TurnReport(
      turn: state.turn,
      plan: plan,
      replacedType: construction == null
          ? null
          : city.districts[construction.plotIndex],
      ledger: ledger,
      goalMet: goalMet,
    );
    return TurnProjection(
      before: before,
      after: after,
      changedPlots: List.unmodifiable([
        for (final MapEntry(key: plot, value: multiplier)
            in after.plots.entries)
          if (before.plots[plot]?.type != multiplier.type ||
              before.plots[plot]?.outputPpm != multiplier.outputPpm)
            plot,
      ]),
      report: report,
      outlook: nextLedger,
      nextState: TurnGameState(
        worldId: state.worldId,
        seed: state.seed,
        scenarioId: state.scenarioId,
        scenarioVersion: state.scenarioVersion,
        turn: state.turn + 1,
        openingSeen: state.openingSeen,
        reportAcknowledged: false,
        city: nextCity,
        report: report,
        goalFirstMetTurn:
            state.goalFirstMetTurn ?? (goalMet ? state.turn : null),
      ),
    );
  }
}
