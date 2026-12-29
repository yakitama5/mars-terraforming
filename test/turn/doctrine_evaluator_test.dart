import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';

import 'turn_test_support.dart';

DoctrineTier tier(
  DoctrineId doctrine,
  Map<int, TurnDistrictType> districts,
  int plot, {
  CityDefinition? city,
  int? center,
}) => DoctrineEvaluator.tierFor(
  doctrine,
  DoctrineEvaluator.measure(
    city: city ?? plainCity,
    districts: districts,
    plotIndex: plot,
    doctrine: doctrine,
    compactCenter: center,
  ),
);

CityMultipliers evaluate(
  Map<int, TurnDistrictType> districts,
  Map<DoctrineId, int?> doctrines, {
  CityDefinition? city,
}) => DoctrineEvaluator.evaluate(
  city: city ?? plainCity,
  districts: districts,
  doctrines: doctrines,
);

void main() {
  const none = DoctrineTier.none;
  const partial = DoctrineTier.partial;
  const full = DoctrineTier.full;

  test('rounding is half up on non-negative amounts', () {
    expect(mulPpm(1, 499999), 0);
    expect(mulPpm(1, 500000), 1);
    expect(mulPpm(3200, 1440000), 4608);
  });

  group('tier boundaries around plot 12 (neighbours 6, 7, 11, 13, 16, 17)', () {
    test('zoning needs three, or two, neighbours of the same type', () {
      final base = {12: greenhouse, 16: workshop};
      expect(
        tier(DoctrineId.zoning, {
          ...base,
          ...all([6, 7, 11], greenhouse),
        }, 12),
        full,
      );
      expect(
        tier(DoctrineId.zoning, {
          ...base,
          ...all([6, 7], greenhouse),
        }, 12),
        partial,
      );
      expect(
        tier(DoctrineId.zoning, {
          ...base,
          ...all([6], greenhouse),
        }, 12),
        none,
      );
    });

    test('mixed use counts distinct other types, not neighbours', () {
      final two = {
        12: greenhouse,
        6: residence,
        7: residence,
        11: workshop,
        13: greenhouse,
      };
      expect(tier(DoctrineId.mixedUse, two, 12), partial);
      expect(tier(DoctrineId.mixedUse, {...two, 16: powerPlant}, 12), full);
      expect(
        tier(DoctrineId.mixedUse, {12: greenhouse, 6: residence}, 12),
        none,
      );
    });

    test('green belt needs three, or two, empty neighbours', () {
      expect(
        tier(DoctrineId.greenBelt, all([12, 6, 7, 11], residence), 12),
        full,
      );
      expect(
        tier(DoctrineId.greenBelt, all([12, 6, 7, 11, 13], residence), 12),
        partial,
      );
      expect(
        tier(DoctrineId.greenBelt, all([12, 6, 7, 11, 13, 16], residence), 12),
        none,
      );
    });

    test('pipeline counts only the upstream types of each district', () {
      const upstream = {
        residence: {iceMine, powerPlant},
        greenhouse: {iceMine, powerPlant},
        iceMine: {powerPlant},
        workshop: {powerPlant},
        powerPlant: <TurnDistrictType>{},
      };
      for (final type in TurnDistrictType.values) {
        for (final source in TurnDistrictType.values) {
          final counts = upstream[type]!.contains(source);
          expect(
            tier(DoctrineId.pipeline, {12: type, 6: source}, 12),
            counts ? partial : none,
            reason: '$source -> $type',
          );
          expect(
            tier(DoctrineId.pipeline, {12: type, 6: source, 7: source}, 12),
            counts ? full : none,
            reason: '2x $source -> $type',
          );
        }
      }
    });

    test('geo fit compares terrain even when the neighbour is empty', () {
      CityDefinition sameAround(int count) => CityDefinition(
        id: 'geo',
        name: '',
        planet: 'mars',
        latitude: 0,
        longitude: 0,
        description: '',
        terrain: [
          for (var plot = 0; plot < 25; plot++)
            plot == 12 || [6, 7, 11, 13, 16, 17].take(count).contains(plot)
                ? 'ridge'
                : 'plain',
        ],
      );
      final only = {12: residence};
      expect(tier(DoctrineId.geoFit, only, 12, city: sameAround(3)), full);
      expect(tier(DoctrineId.geoFit, only, 12, city: sameAround(2)), partial);
      expect(tier(DoctrineId.geoFit, only, 12, city: sameAround(1)), none);
    });

    test('compact core is the center or its neighbours and has no middle', () {
      final districts = all([12, 7, 2], residence);
      expect(tier(DoctrineId.compactCore, districts, 12, center: 12), full);
      expect(tier(DoctrineId.compactCore, districts, 7, center: 12), full);
      expect(tier(DoctrineId.compactCore, districts, 2, center: 12), none);
      // An empty center is allowed.
      expect(tier(DoctrineId.compactCore, districts, 12, center: 13), full);
    });

    test('an empty plot satisfies nothing', () {
      for (final id in DoctrineId.values) {
        expect(tier(id, const {}, 12, center: 12), none, reason: id.name);
      }
    });
  });

  test('the outside of the map is neither empty land nor the same terrain', () {
    // Plot 0 has only two neighbours, 1 and 5.
    expect(plainCity.adjacentPlots(0), unorderedEquals([1, 5]));
    expect(tier(DoctrineId.greenBelt, {0: residence}, 0), partial);
    expect(tier(DoctrineId.geoFit, {0: residence}, 0), partial);
  });

  group('corridor', () {
    for (final (name, line) in const [
      ('row', [10, 11, 12, 13, 14]),
      ('constant q', [1, 6, 12, 17, 23]),
      ('constant q + row', [2, 6, 11, 15, 20]),
    ]) {
      test('runs straight along $name, regardless of type', () {
        for (var i = 1; i < line.length; i++) {
          expect(plainCity.adjacentPlots(line[i - 1]), contains(line[i]));
        }
        final mixed = {
          for (var i = 0; i < 5; i++) line[i]: TurnDistrictType.values[i],
        };
        for (final plot in line) {
          expect(tier(DoctrineId.corridor, mixed, plot), full);
        }
        final four = {...mixed}..remove(line.last);
        expect(tier(DoctrineId.corridor, four, line.first), partial);
        final three = {...four}..remove(line[3]);
        expect(tier(DoctrineId.corridor, three, line.first), none);
        final broken = {...mixed}..remove(line[2]);
        expect(tier(DoctrineId.corridor, broken, line.first), none);
      });
    }

    test('a bend or a row change does not continue the line', () {
      expect(
        tier(DoctrineId.corridor, all([10, 11, 12, 17, 22], residence), 10),
        none,
      );
      // 4 and 5 are consecutive indexes on different rows.
      expect(
        tier(DoctrineId.corridor, all([1, 2, 3, 4, 5], residence), 5),
        none,
      );
    });
  });

  test('the initial city matches the hand-made tier table', () {
    final districts = TurnGameContent.scenario.initialDistricts;
    const expected = {
      DoctrineId.zoning: [none, none, none, none, none],
      DoctrineId.mixedUse: [full, full, none, partial, full],
      DoctrineId.greenBelt: [full, full, partial, full, full],
      DoctrineId.pipeline: [partial, partial, none, none, partial],
      DoctrineId.geoFit: [full, none, none, none, partial],
      DoctrineId.compactCore: [full, full, full, none, full],
      DoctrineId.corridor: [none, none, none, none, none],
    };
    for (final MapEntry(key: id, value: tiers) in expected.entries) {
      expect(
        [
          for (final plot in [7, 8, 9, 12, 13])
            tier(id, districts, plot, city: arcadia, center: 8),
        ],
        tiers,
        reason: id.name,
      );
    }
  });

  group('growth', () {
    test('steps at four and eight districts', () {
      expect([0, 3, 4, 7, 8, 15].map(DoctrineEvaluator.growthPpm), [
        1000000,
        1000000,
        1400000,
        1400000,
        1800000,
        1800000,
      ]);
    });

    // On uniform terrain only the corners 0 and 20 are partial.
    const interior = [6, 7, 8, 11, 12, 13, 16, 17];
    for (final (count, bonus) in const [
      (3, 670000),
      (4, 938000),
      (7, 938000),
      (8, 1206000),
    ]) {
      test('$count full districts give a bonus of $bonus', () {
        final result = evaluate(all(interior.take(count), residence), {
          DoctrineId.geoFit: null,
        });
        expect(result.fullCounts[DoctrineId.geoFit], count);
        expect(
          result.growthPpm[DoctrineId.geoFit],
          result.plots.values.first.effects.single.growthPpm,
        );
        expect(result.plots[6]!.effects.single.bonusPpm, bonus);
      });
    }

    test('partial districts do not count toward growth', () {
      final result = evaluate(
        all([6, 7, 8, 0, 20], residence)..[0] = workshop,
        {DoctrineId.geoFit: null},
      );
      expect(result.fullCounts[DoctrineId.geoFit], 3);
      expect(result.plots[6]!.effects.single.growthPpm, 1000000);
      expect(result.plots[0]!.effects.single.bonusPpm, 234500);
    });
  });

  group('specialised infrastructure', () {
    test('uses the fixed interpolation table', () {
      expect(
        [4, 5, 6, 7, 8, 9].map(DoctrineEvaluator.specializationFor),
        const [
          (outputBonusPpm: 0, upkeepReductionPpm: 0),
          (outputBonusPpm: 110000, upkeepReductionPpm: 60000),
          (outputBonusPpm: 166667, upkeepReductionPpm: 93333),
          (outputBonusPpm: 223333, upkeepReductionPpm: 126667),
          (outputBonusPpm: 280000, upkeepReductionPpm: 160000),
          (outputBonusPpm: 280000, upkeepReductionPpm: 160000),
        ],
      );
    });

    // Plot 0 is outside the compact core but shares the type.
    const core = [12, 6, 7, 11, 13];
    test('four satisfied districts are not enough even with a fifth built', () {
      final result = evaluate(all([...core.take(4), 0], greenhouse), {
        DoctrineId.compactCore: 12,
      });
      expect(result.specializationCounts[greenhouse], 4);
      expect(result.plots[0]!.isSpecialized, isFalse);
      expect(result.plots[0]!.outputPpm, 1000000);
    });

    test('five apply to every district of the type, satisfied or not', () {
      final result = evaluate(all([...core, 0], greenhouse), {
        DoctrineId.compactCore: 12,
      });
      expect(result.specializationCounts[greenhouse], 5);
      expect(result.plots[0]!.outputPpm, 1110000);
      expect(result.plots[0]!.upkeepPpm, 940000);
      // Power demand keeps the unreduced consumption multiplier.
      expect(result.plots[0]!.consumptionPpm, 1000000);
      // Core: growth 1.4 -> +70%.
      expect(result.plots[12]!.outputPpm, 1887000);
      expect(result.plots[12]!.upkeepPpm, 1598000);
      expect(result.plots[12]!.consumptionPpm, 1700000);
    });

    test('partial districts count, and several types may be active', () {
      final result = evaluate(
        {
          ...all([0, 6, 7, 8, 11], greenhouse),
          ...all([20, 12, 13, 16, 17], residence),
        },
        {DoctrineId.geoFit: null},
      );
      expect(result.plots[0]!.effects.single.tier, partial);
      expect(result.specializationCounts[greenhouse], 5);
      expect(result.specializationCounts[residence], 5);
      expect(result.plots[6]!.isSpecialized, isTrue);
      expect(result.plots[12]!.isSpecialized, isTrue);
    });

    test('counts and growth match the effects of every district', () {
      for (var turns = 1; turns <= recordedRoute.length; turns++) {
        final state = playRoute(turns);
        final result = TurnResolver.multipliers(state.city);
        final owned = {for (final d in state.city.doctrines) d.id};
        expect(result.fullCounts.keys.toSet(), owned);
        expect(result.partialCounts.keys.toSet(), owned);
        expect(result.growthPpm.keys.toSet(), owned);
        for (final id in owned) {
          final effects = [
            for (final plot in result.plots.values)
              ...plot.effects.where((effect) => effect.id == id),
          ];
          int count(DoctrineTier tier) =>
              effects.where((effect) => effect.tier == tier).length;
          expect(result.fullCounts[id], count(DoctrineTier.full));
          expect(result.partialCounts[id], count(DoctrineTier.partial));
          expect(
            {for (final effect in effects) effect.growthPpm},
            {result.growthPpm[id]},
          );
        }
      }
    });

    test('no doctrine means no specialisation', () {
      final result = evaluate(all(core, greenhouse), const {});
      expect(result.specializationCounts[greenhouse], 0);
      expect(result.plots[12]!.outputPpm, 1000000);
    });
  });

  test('doctrines multiply and only zoning passes on 35% of its cost', () {
    final result = evaluate(all([12, 6, 7, 11], greenhouse), {
      DoctrineId.zoning: null,
      DoctrineId.greenBelt: null,
    });
    final center = result.plots[12]!;
    // Green belt is full on all four districts, so it has grown to 1.4.
    expect(center.effects.map((e) => e.id), [
      DoctrineId.zoning,
      DoctrineId.greenBelt,
    ]);
    expect(center.effects.map((e) => e.bonusPpm), [1150000, 966000]);
    expect(center.outputPpm, mulPpm(2150000, 1966000));
    expect(center.consumptionPpm, mulPpm(1402500, 1966000));
  });

  test('missingForFull reports the remaining neighbours', () {
    final result = evaluate(all([12, 6], greenhouse), {
      DoctrineId.zoning: null,
    });
    expect(result.plots[12]!.effects.single.count, 1);
    expect(result.plots[12]!.effects.single.missingForFull, 2);
  });
}
