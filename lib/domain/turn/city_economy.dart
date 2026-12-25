import 'dart:math' as math;

import '../game_content.dart';
import 'doctrine_evaluator.dart';

/// In thousandths of a unit. Never negative.
class TurnStocks {
  const TurnStocks({
    required this.water,
    required this.food,
    required this.equipment,
  });
  final int water, food, equipment;

  @override
  bool operator ==(Object other) =>
      other is TurnStocks &&
      other.water == water &&
      other.food == food &&
      other.equipment == equipment;
  @override
  int get hashCode => Object.hash(water, food, equipment);
}

enum TurnShortageKind { workers, power, water, food, equipment }

/// [ratePpm] is the remaining output of the affected districts. Food and
/// equipment shortages do not scale production, so they report 100%.
class TurnShortage {
  const TurnShortage({
    required this.kind,
    required this.amount,
    required this.ratePpm,
  });
  final TurnShortageKind kind;
  final int amount, ratePpm;
}

/// Every flow of one turn. Balances are derived so they cannot disagree.
class TurnLedger {
  const TurnLedger({
    required this.stocksBefore,
    required this.stocksAfter,
    required this.residentsBefore,
    required this.residentsAfter,
    required this.capacity,
    required this.workersRequired,
    required this.workerRatePpm,
    required this.powerGenerated,
    required this.powerDemand,
    required this.powerRatePpm,
    required this.iceOutput,
    required this.residentWater,
    required this.potentialHarvest,
    required this.greenhouseWaterNeed,
    required this.greenhouseWaterUsed,
    required this.harvest,
    required this.residentFood,
    required this.equipmentOutput,
    required this.equipmentUpkeep,
  });
  final TurnStocks stocksBefore, stocksAfter;
  final int residentsBefore, residentsAfter, capacity;
  final int workersRequired, workerRatePpm;
  final int powerGenerated, powerDemand, powerRatePpm;
  final int iceOutput, residentWater;

  /// Harvest after the worker and power rates, before the water limit.
  final int potentialHarvest;
  final int greenhouseWaterNeed, greenhouseWaterUsed, harvest, residentFood;
  final int equipmentOutput, equipmentUpkeep;

  int get waterBalance => iceOutput - residentWater - greenhouseWaterNeed;
  int get foodBalance => harvest - residentFood;
  int get equipmentBalance => equipmentOutput - equipmentUpkeep;
  int get powerBalance => powerGenerated - powerDemand;
  bool get isSelfSufficient =>
      waterBalance >= 0 &&
      foodBalance >= 0 &&
      equipmentBalance >= 0 &&
      powerBalance >= 0;

  /// Residents at the start of the turn who had no job.
  int get idleResidents => math.max(0, residentsBefore - workersRequired);
  int get workerShortage => math.max(0, workersRequired - residentsBefore);
  int get powerShortage => math.max(0, powerDemand - powerGenerated);
  int get waterShortage => math.max(
    0,
    residentWater + greenhouseWaterNeed - stocksBefore.water - iceOutput,
  );
  int get foodShortage =>
      math.max(0, residentFood - stocksBefore.food - harvest);
  int get equipmentShortage =>
      math.max(0, equipmentUpkeep - stocksBefore.equipment - equipmentOutput);

  List<TurnShortage> get shortages => [
    if (workerShortage > 0)
      TurnShortage(
        kind: TurnShortageKind.workers,
        amount: workerShortage,
        ratePpm: workerRatePpm,
      ),
    if (powerShortage > 0)
      TurnShortage(
        kind: TurnShortageKind.power,
        amount: powerShortage,
        ratePpm: powerRatePpm,
      ),
    if (waterShortage > 0)
      TurnShortage(
        kind: TurnShortageKind.water,
        amount: waterShortage,
        ratePpm: CityEconomy.fulfillmentPpm(harvest, potentialHarvest),
      ),
    if (foodShortage > 0)
      TurnShortage(
        kind: TurnShortageKind.food,
        amount: foodShortage,
        ratePpm: TurnGameContent.ppmScale,
      ),
    if (equipmentShortage > 0)
      TurnShortage(
        kind: TurnShortageKind.equipment,
        amount: equipmentShortage,
        ratePpm: TurnGameContent.ppmScale,
      ),
  ];

  Map<String, dynamic> toJson() => {
    'stocksBefore': _stocksJson(stocksBefore),
    'stocksAfter': _stocksJson(stocksAfter),
    'residentsBefore': residentsBefore,
    'residentsAfter': residentsAfter,
    'capacity': capacity,
    'workersRequired': workersRequired,
    'workerRatePpm': workerRatePpm,
    'powerGenerated': powerGenerated,
    'powerDemand': powerDemand,
    'powerRatePpm': powerRatePpm,
    'iceOutput': iceOutput,
    'residentWater': residentWater,
    'potentialHarvest': potentialHarvest,
    'greenhouseWaterNeed': greenhouseWaterNeed,
    'greenhouseWaterUsed': greenhouseWaterUsed,
    'harvest': harvest,
    'residentFood': residentFood,
    'equipmentOutput': equipmentOutput,
    'equipmentUpkeep': equipmentUpkeep,
  };

  static Map<String, dynamic> _stocksJson(TurnStocks stocks) => {
    'water': stocks.water,
    'food': stocks.food,
    'equipment': stocks.equipment,
  };
}

abstract final class CityEconomy {
  /// Rounded down; no demand means fully supplied.
  static int fulfillmentPpm(int supply, int demand) => demand <= 0
      ? TurnGameContent.ppmScale
      : math.min(
          TurnGameContent.ppmScale,
          supply * TurnGameContent.ppmScale ~/ demand,
        );

  /// Runs one turn from the opening [residents] and [stocks].
  static TurnLedger run({
    required CityDefinition city,
    required Map<int, TurnDistrictType> districts,
    required CityMultipliers multipliers,
    required TurnStocks stocks,
    required int residents,
  }) {
    final output = {for (final type in TurnDistrictType.values) type: 0};
    var workersRequired = 0;
    var powerDemand = 0;
    var equipmentUpkeep = 0;
    for (final MapEntry(key: plot, value: type) in districts.entries) {
      final definition = TurnGameContent.districts[type]!;
      final multiplier = multipliers.plots[plot]!;
      output[type] =
          output[type]! +
          mulPpm(
            definition.outputOn(city.terrainAt(plot)),
            multiplier.outputPpm,
          );
      workersRequired += mulPpm(definition.workers, multiplier.upkeepPpm);
      powerDemand += mulPpm(definition.powerDemand, multiplier.consumptionPpm);
      equipmentUpkeep += mulPpm(
        definition.equipmentUpkeep,
        multiplier.upkeepPpm,
      );
    }
    final workerRate = fulfillmentPpm(residents, workersRequired);
    final powerGenerated = mulPpm(
      output[TurnDistrictType.powerPlant]!,
      workerRate,
    );
    final powerRate = fulfillmentPpm(powerGenerated, powerDemand);
    int supplied(TurnDistrictType type) =>
        mulPpm(mulPpm(output[type]!, workerRate), powerRate);

    final iceOutput = supplied(TurnDistrictType.iceMine);
    final potentialHarvest = supplied(TurnDistrictType.greenhouse);
    final equipmentOutput = supplied(TurnDistrictType.workshop);
    final residentWater = mulPpm(
      residents,
      TurnGameContent.waterPerResidentPpm,
    );
    final residentFood = mulPpm(residents, TurnGameContent.foodPerResidentPpm);
    // Residents drink first; greenhouses may only use what remains.
    final irrigation = math.max(0, stocks.water + iceOutput - residentWater);
    final harvest = math.min(
      potentialHarvest,
      irrigation *
          TurnGameContent.unitScale ~/
          TurnGameContent.waterPerThousandFood,
    );
    final greenhouseWaterUsed = _greenhouseWater(harvest);
    final capacity = output[TurnDistrictType.residence]!;
    final hasFood = stocks.food + harvest >= residentFood;
    return TurnLedger(
      stocksBefore: stocks,
      stocksAfter: TurnStocks(
        water: math.max(
          0,
          stocks.water + iceOutput - residentWater - greenhouseWaterUsed,
        ),
        food: math.max(0, stocks.food + harvest - residentFood),
        equipment: math.max(
          0,
          stocks.equipment + equipmentOutput - equipmentUpkeep,
        ),
      ),
      residentsBefore: residents,
      // A food shortage stops arrivals but does not remove anyone; only a
      // reduced capacity does.
      residentsAfter: hasFood ? capacity : math.min(residents, capacity),
      capacity: capacity,
      workersRequired: workersRequired,
      workerRatePpm: workerRate,
      powerGenerated: powerGenerated,
      powerDemand: powerDemand,
      powerRatePpm: powerRate,
      iceOutput: iceOutput,
      residentWater: residentWater,
      potentialHarvest: potentialHarvest,
      greenhouseWaterNeed: _greenhouseWater(potentialHarvest),
      greenhouseWaterUsed: greenhouseWaterUsed,
      harvest: harvest,
      residentFood: residentFood,
      equipmentOutput: equipmentOutput,
      equipmentUpkeep: equipmentUpkeep,
    );
  }

  static int _greenhouseWater(int harvest) => mulPpm(
    harvest,
    TurnGameContent.waterPerThousandFood *
        (TurnGameContent.ppmScale ~/ TurnGameContent.unitScale),
  );
}
