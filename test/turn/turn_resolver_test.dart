import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';

import 'turn_test_support.dart';

/// The hand calculation picks mixed use, which `test-seed` does not offer.
TurnGameState worldOffering(DoctrineId id) {
  for (var i = 0; ; i++) {
    final state = TurnGameState.initial(worldId: 'world', seed: 'offer-$i');
    if (TurnResolver.doctrineCandidates(state).contains(id)) return state;
  }
}

/// All balances are exactly [margin], with 25,000 residents able to stay.
TurnLedger ledger({
  int water = 0,
  int food = 0,
  int equipment = 0,
  int power = 0,
}) {
  const stocks = TurnStocks(water: 9999, food: 9999, equipment: 9999);
  return TurnLedger(
    stocksBefore: stocks,
    stocksAfter: stocks,
    residentsBefore: 25000,
    residentsAfter: 25000,
    capacity: 25000,
    workersRequired: 100,
    workerRatePpm: 1000000,
    powerGenerated: 500 + power,
    powerDemand: 500,
    powerRatePpm: 1000000,
    iceOutput: 7000 + water,
    residentWater: 6250,
    potentialHarvest: 1875,
    greenhouseWaterNeed: 750,
    greenhouseWaterUsed: 750,
    harvest: 10000 + food,
    residentFood: 10000,
    equipmentOutput: 300 + equipment,
    equipmentUpkeep: 300,
  );
}

void main() {
  group('hand calculations', () {
    void expectBalances(
      TurnLedger ledger, {
      required int workers,
      required int rate,
      required List<int> balances,
    }) {
      expect(ledger.workersRequired, workers);
      expect(ledger.workerRatePpm, rate);
      expect([
        ledger.waterBalance,
        ledger.foodBalance,
        ledger.equipmentBalance,
        ledger.powerBalance,
      ], balances);
    }

    test('initial city without a doctrine', () {
      expectBalances(
        TurnResolver.outlook(newWorld().city),
        workers: 2650,
        rate: 1000000,
        balances: [2000, 2220, 1200, 4100],
      );
    });

    test('mixed use without building, and its following turn', () {
      final result = TurnResolver.resolve(
        worldOffering(DoctrineId.mixedUse)
            .copyWith(plan: const TurnPlan(doctrineId: DoctrineId.mixedUse)),
      );
      expectBalances(
        result.report.ledger,
        workers: 3511,
        rate: 911421,
        balances: [1780, 3314, 1674, 1433],
      );
      expect(result.state.city.residents, 4608);
      expect(
        result.state.city.stocks,
        const TurnStocks(water: 6180, food: 5874, equipment: 6474),
      );
      expectBalances(
        result.outlook,
        workers: 3511,
        rate: 1000000,
        balances: [1679, 3197, 2133, 2230],
      );
    });
  });

  group('plan validation', () {
    final start = newWorld();
    final later = playRoute(1); // Turn 26: no doctrine is offered.
    TurnPlanIssue? issue(TurnGameState state, TurnPlan plan) =>
        TurnResolver.validate(state, plan);

    test('terrain, map and unchanged districts', () {
      expect(issue(later, build(2, iceMine)), TurnPlanIssue.terrainNotAllowed);
      expect(issue(later, build(0, iceMine)), isNull);
      expect(issue(later, build(21, iceMine)), isNull);
      expect(issue(later, build(25, residence)), TurnPlanIssue.plotOutOfRange);
      expect(issue(later, build(-1, residence)), TurnPlanIssue.plotOutOfRange);
      expect(issue(later, build(7, residence)), TurnPlanIssue.sameDistrictType);
      expect(issue(later, build(7, workshop)), isNull);
      expect(issue(later, TurnPlan.empty), isNull);
    });

    test('the fifteenth district is allowed, the sixteenth only rebuilds', () {
      final fourteen = playRoute(10);
      expect(fourteen.city.districts, hasLength(14));
      expect(issue(fourteen, build(2, residence)), isNull);
      final fifteen = playRoute(11);
      expect(fifteen.city.districts, hasLength(15));
      expect(
        issue(fifteen, build(2, residence)),
        TurnPlanIssue.districtLimitReached,
      );
      expect(issue(fifteen, build(6, powerPlant)), isNull);
    });

    test('doctrines must be offered, chosen and complete', () {
      expect(issue(start, TurnPlan.empty), TurnPlanIssue.doctrineRequired);
      expect(
        issue(start, const TurnPlan(doctrineId: DoctrineId.corridor)),
        isNull,
      );
      expect(
        issue(start, const TurnPlan(doctrineId: DoctrineId.zoning)),
        TurnPlanIssue.doctrineNotOffered,
      );
      expect(
        issue(later, const TurnPlan(doctrineId: DoctrineId.corridor)),
        TurnPlanIssue.doctrineNotOffered,
      );
      expect(
        issue(
          start,
          const TurnPlan(doctrineId: DoctrineId.corridor, compactCenter: 8),
        ),
        TurnPlanIssue.compactCenterInvalid,
      );
      final compact = playRoute(4);
      TurnPlan center(int? plot) =>
          TurnPlan(doctrineId: DoctrineId.compactCore, compactCenter: plot);
      expect(issue(compact, center(null)), TurnPlanIssue.compactCenterRequired);
      expect(issue(compact, center(25)), TurnPlanIssue.compactCenterInvalid);
      // Plot 2 is empty.
      expect(issue(compact, center(2)), isNull);
    });

    test('nothing is accepted after turn 40', () {
      final ended = playRoute(16);
      expect(ended.turn, 41);
      expect(ended.isEnded, isTrue);
      expect(issue(ended, TurnPlan.empty), TurnPlanIssue.gameEnded);
      expect(
        () => TurnResolver.resolve(ended),
        throwsA(isA<TurnPlanException>()),
      );
      expect(TurnResolver.forecast(ended, TurnPlan.empty).projection, isNull);
    });

    test('an unfinished plan cannot be confirmed', () {
      expect(
        () => TurnResolver.resolve(start),
        throwsA(
          isA<TurnPlanException>().having(
            (e) => e.issue,
            'issue',
            TurnPlanIssue.doctrineRequired,
          ),
        ),
      );
    });
  });

  group('forecast', () {
    test('equals the confirmation on every turn and changes no state', () {
      var state = newWorld();
      for (final plan in recordedRoute) {
        final before = jsonEncode(state.toJson());
        final forecast = TurnResolver.forecast(state, plan);
        expect(jsonEncode(state.toJson()), before);
        expect(forecast.issue, isNull);
        final confirmed = TurnResolver.resolve(state.copyWith(plan: plan));
        expect(forecast.report!.toJson(), confirmed.report.toJson());
        expect(forecast.outlook!.toJson(), confirmed.outlook.toJson());
        expect(
          forecast.projection!.nextState.toJson(),
          confirmed.state.toJson(),
        );
        // The promised outlook is what an idle next turn really does.
        expect(
          TurnResolver.outlook(confirmed.state.city).toJson(),
          confirmed.outlook.toJson(),
        );
        state = confirmed.state;
      }
    });

    test('still computes the building while a doctrine is unchosen', () {
      final forecast = TurnResolver.forecast(newWorld(), build(2, residence));
      expect(forecast.issue, TurnPlanIssue.doctrineRequired);
      expect(forecast.report!.ledger.capacity, 6400);
      expect(forecast.projection!.nextState.city.doctrines, isEmpty);
      final center = TurnResolver.forecast(
        playRoute(4),
        const TurnPlan(doctrineId: DoctrineId.compactCore),
      );
      expect(center.issue, TurnPlanIssue.compactCenterRequired);
      expect(center.outlook, isNotNull);
    });

    test('an impossible plan has a reason and no numbers', () {
      final forecast = TurnResolver.forecast(newWorld(), build(2, iceMine));
      expect(forecast.issue, TurnPlanIssue.terrainNotAllowed);
      expect(forecast.projection, isNull);
      expect(forecast.changedPlots, isEmpty);
    });

    test('lists the built plot and neighbours whose multiplier moves', () {
      final state = withCity(
        playRoute(1),
        districts: TurnGameContent.scenario.initialDistricts,
        doctrines: const [
          OwnedDoctrine(id: DoctrineId.mixedUse, acquiredTurn: 25),
        ],
      );
      // Rebuilding the workshop as a second residence breaks 7 and 13 (three
      // other types -> two), while 9 and 12 keep their tier.
      final forecast = TurnResolver.forecast(state, build(8, residence));
      expect(forecast.changedPlots, [7, 8, 13]);
      expect(forecast.before!.plots[7]!.outputPpm, 1440000);
      expect(forecast.after!.plots[7]!.outputPpm, 1154000);
    });
  });

  test('a rebuild works immediately and every condition is recomputed', () {
    final state = playRoute(6);
    expect(state.city.districts[0], powerPlant);
    final result = TurnResolver.resolve(
      state.copyWith(plan: build(0, greenhouse)),
    );
    expect(result.report.replacedType, powerPlant);
    expect(result.state.city.districts[0], greenhouse);
    expect(result.state.city.districts.length, state.city.districts.length);
    final fresh = DoctrineEvaluator.evaluate(
      city: arcadia,
      districts: {...state.city.districts, 0: greenhouse},
      doctrines: state.city.doctrineCenters,
    );
    for (final plot in fresh.plots.keys) {
      expect(
        result.projection.after.plots[plot]!.outputPpm,
        fresh.plots[plot]!.outputPpm,
      );
    }
  });

  test('rebuilding the compact center keeps the center', () {
    final state = playRoute(5);
    expect(state.city.doctrineCenters[DoctrineId.compactCore], 8);
    final next = TurnResolver.resolve(state.copyWith(plan: build(8, residence)))
        .state;
    expect(next.city.doctrineCenters[DoctrineId.compactCore], 8);
    expect(
      TurnResolver.multipliers(next.city).plots[8]!.effects
          .singleWhere((e) => e.id == DoctrineId.compactCore)
          .tier,
      DoctrineTier.full,
    );
  });

  group('goal', () {
    bool met(int residents, TurnLedger outlook) => TurnResolver.meetsGoal(
      scenario: TurnGameContent.scenario,
      residents: residents,
      outlook: outlook,
    );

    test('needs 25,000 residents, not a rounded 25.0', () {
      expect(met(24999, ledger()), isFalse);
      expect(met(25000, ledger()), isTrue);
    });

    test('each balance may be zero but not minus one', () {
      expect(ledger().waterBalance, 0);
      expect(met(25000, ledger(water: -1)), isFalse);
      expect(met(25000, ledger(food: -1)), isFalse);
      expect(met(25000, ledger(equipment: -1)), isFalse);
      expect(met(25000, ledger(power: -1)), isFalse);
    });

    test('the first turn is recorded once and kept to the end', () {
      expect(playRoute(7).goalFirstMetTurn, isNull);
      final first = playRoute(8);
      expect(first.report!.turn, 32);
      expect(first.report!.goalMet, isTrue);
      expect(first.goalFirstMetTurn, 32);
      expect(playRoute(16).goalFirstMetTurn, 32);
    });

    test('losing the condition later keeps the first turn', () {
      final reached = playRoute(11);
      final lost = TurnResolver.resolve(
        reached.copyWith(plan: build(10, workshop)),
      );
      expect(lost.report.goalMet, isFalse);
      expect(lost.state.goalFirstMetTurn, 32);
    });
  });
}
