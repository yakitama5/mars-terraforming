import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';

import 'turn_test_support.dart';

const plenty = TurnStocks(water: 100000, food: 100000, equipment: 100000);
const empty = TurnStocks(water: 0, food: 0, equipment: 0);

TurnLedger run(
  Map<int, TurnDistrictType> districts, {
  required int residents,
  TurnStocks stocks = plenty,
  Map<DoctrineId, int?> doctrines = const {},
}) => CityEconomy.run(
  city: arcadia,
  districts: districts,
  multipliers: DoctrineEvaluator.evaluate(
    city: arcadia,
    districts: districts,
    doctrines: doctrines,
  ),
  stocks: stocks,
  residents: residents,
);

List<TurnShortageKind> kinds(TurnLedger ledger) =>
    ledger.shortages.map((shortage) => shortage.kind).toList();

void main() {
  test('fifteen districts at multiplier one match the hand calculation', () {
    final ledger = run({
      ...all([2, 3, 6, 7], residence),
      ...all([10, 11, 16], greenhouse),
      ...all([12, 18, 19], iceMine),
      ...all([8, 15, 21], workshop),
      ...all([4, 9], powerPlant),
    }, residents: 12800);
    expect(ledger.capacity, 12800);
    expect(ledger.waterBalance, 5200);
    expect(ledger.foodBalance, 5380);
    expect(ledger.equipmentBalance, 3200);
    expect(ledger.powerBalance, 2300);
    expect(ledger.shortages, isEmpty);
  });

  test('terrain sets the base output', () {
    TurnLedger one(int plot, TurnDistrictType type) =>
        run({plot: type}, residents: 100000);
    expect(one(2, residence).capacity, 3200);
    expect(one(14, residence).capacity, 3800);
    expect(one(8, residence).capacity, 2200);
    expect(one(4, powerPlant).powerGenerated, 9000);
    expect(one(2, powerPlant).powerGenerated, 7000);
    // Unpowered production is zero, so pair the others with a power plant.
    int made(int plot, TurnDistrictType type) {
      final ledger = run({plot: type, 9: powerPlant}, residents: 100000);
      return ledger.iceOutput + ledger.harvest + ledger.equipmentOutput;
    }

    expect(made(0, iceMine), 4200);
    expect(made(8, iceMine), 2200);
    expect(made(2, greenhouse), 3500);
    expect(made(8, workshop), 3600);
    expect(made(4, workshop), 3200);
    expect(made(2, workshop), 3000);
  });

  test('no demand counts as fully supplied', () {
    expect(CityEconomy.fulfillmentPpm(0, 0), 1000000);
    final ledger = run(const {}, residents: 0, stocks: empty);
    expect(ledger.workerRatePpm, 1000000);
    expect(ledger.powerRatePpm, 1000000);
    expect(ledger.shortages, isEmpty);
    expect(ledger.isSelfSufficient, isTrue);
  });

  test('rates are rounded down', () {
    expect(CityEconomy.fulfillmentPpm(2, 3), 666666);
    expect(CityEconomy.fulfillmentPpm(5, 3), 1000000);
  });

  test('missing workers alone scale every producer but not housing', () {
    // Workers: 450 + 400 = 850; half are present.
    final ledger = run({
      0: iceMine,
      9: powerPlant,
      2: residence,
    }, residents: 425);
    expect(ledger.workerRatePpm, 500000);
    expect(ledger.workerShortage, 425);
    expect(ledger.iceOutput, 2100);
    expect(ledger.powerGenerated, 4500);
    expect(ledger.powerRatePpm, 1000000);
    expect(ledger.capacity, 3200);
    expect(kinds(ledger), [TurnShortageKind.workers]);
    expect(ledger.shortages.single.ratePpm, 500000);
  });

  test('missing power alone scales producers but not power or housing', () {
    // 7000 generated; ten workshops need 16000.
    final ledger = run({
      ...all([2, 3, 6, 7, 10, 11, 13, 16, 17, 22], workshop),
      5: powerPlant,
    }, residents: 100000);
    expect(ledger.workerRatePpm, 1000000);
    expect(ledger.powerRatePpm, 437500);
    expect(ledger.powerGenerated, 7000);
    expect(ledger.equipmentOutput, 13125);
    expect(ledger.powerShortage, 9000);
    expect(kinds(ledger), [TurnShortageKind.power]);
  });

  test('worker and power shortages multiply in that order', () {
    // Workers 11400, half present -> power 3500 of 16000.
    final ledger = run({
      ...all([2, 3, 6, 7, 10, 11, 13, 16, 17, 22], workshop),
      5: powerPlant,
    }, residents: 5700);
    expect(ledger.workerRatePpm, 500000);
    expect(ledger.powerRatePpm, 218750);
    expect(ledger.equipmentOutput, mulPpm(15000, 218750));
    expect(kinds(ledger), [TurnShortageKind.workers, TurnShortageKind.power]);
  });

  test('residents drink before greenhouses and limit the harvest', () {
    final districts = {2: greenhouse, 9: powerPlant};
    const stocks = TurnStocks(water: 1500, food: 100000, equipment: 100000);
    final ledger = run(districts, residents: 4000, stocks: stocks);
    // 1000 for residents leaves 500, enough for 1250 of 3500 food.
    expect(ledger.residentWater, 1000);
    expect(ledger.greenhouseWaterNeed, 1400);
    expect(ledger.greenhouseWaterUsed, 500);
    expect(ledger.harvest, 1250);
    expect(ledger.waterShortage, 900);
    expect(ledger.stocksAfter.water, 0);
    expect(ledger.waterBalance, -2400);
    expect(ledger.foodBalance, 1250 - 1600);
    expect(kinds(ledger), [TurnShortageKind.water]);
    expect(ledger.shortages.single.ratePpm, 357142);
  });

  test(
    'water below drinking needs stops greenhouses without going negative',
    () {
      final ledger = run(
        {2: greenhouse, 9: powerPlant},
        residents: 4000,
        stocks: const TurnStocks(water: 300, food: 100000, equipment: 100000),
      );
      expect(ledger.harvest, 0);
      expect(ledger.stocksAfter.water, 0);
      expect(ledger.waterShortage, 2100);
    },
  );

  group('food', () {
    final housing = {2: residence, 3: residence, 9: powerPlant};
    TurnLedger eat(int food, int residents, [Map<int, TurnDistrictType>? d]) =>
        run(
          d ?? housing,
          residents: residents,
          stocks: TurnStocks(water: 100000, food: food, equipment: 100000),
        );

    test('enough food fills the capacity at once', () {
      final ledger = eat(400, 1000);
      expect(ledger.foodShortage, 0);
      expect(ledger.stocksAfter.food, 0);
      expect(ledger.residentsAfter, 6400);
    });

    test('a shortage of one stops arrivals but removes nobody', () {
      final ledger = eat(399, 1000);
      expect(ledger.foodShortage, 1);
      expect(kinds(ledger), [TurnShortageKind.food]);
      expect(ledger.residentsAfter, 1000);
    });

    test('a smaller capacity removes residents with or without food', () {
      expect(eat(0, 9000).residentsAfter, 6400);
      expect(eat(100000, 9000).residentsAfter, 6400);
    });
  });

  test('missing equipment is reported without reducing production', () {
    final districts = {2: greenhouse, 9: powerPlant};
    final supplied = run(districts, residents: 4000);
    final short = run(
      districts,
      residents: 4000,
      stocks: const TurnStocks(water: 100000, food: 100000, equipment: 799),
    );
    expect(short.equipmentShortage, 1);
    expect(kinds(short), [TurnShortageKind.equipment]);
    expect(short.harvest, supplied.harvest);
    expect(short.stocksAfter.equipment, 0);
    expect(short.equipmentBalance, -800);
    expect(short.isSelfSufficient, isFalse);
  });

  test(
    'specialised infrastructure lowers workers and equipment, not power',
    () {
      // Five greenhouses inside the core (+70%) and one outside it.
      final ledger = run(
        all([12, 6, 7, 11, 13, 0], greenhouse),
        residents: 100000,
        doctrines: {DoctrineId.compactCore: 12},
      );
      // Power: 5 * 1300 * 1.7 + 1300, without the 6% reduction.
      expect(ledger.powerDemand, 12350);
      // Workers: 5 * 700 * 1.7 * 0.94 + 700 * 0.94, rounded per district.
      expect(ledger.workersRequired, 6253);
      // Equipment: 5 * 400 * 1.7 * 0.94 + 400 * 0.94, rounded per district.
      expect(ledger.equipmentUpkeep, 3571);
    },
  );

  test('stocks have no upper limit', () {
    const huge = TurnStocks(water: 900000, food: 900000, equipment: 900000);
    final ledger = run(
      TurnGameContent.scenario.initialDistricts,
      residents: 3200,
      stocks: huge,
    );
    expect(ledger.stocksAfter.water, 902000);
    expect(ledger.stocksAfter.food, 902220);
    expect(ledger.stocksAfter.equipment, 901200);
  });
}
