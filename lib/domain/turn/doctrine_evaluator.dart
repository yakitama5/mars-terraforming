import '../game_content.dart';

/// Rounds a non-negative amount multiplied by a parts-per-million rate.
int mulPpm(int amount, int ppm) {
  assert(amount >= 0 && ppm >= 0);
  return (amount * ppm + TurnGameContent.ppmScale ~/ 2) ~/
      TurnGameContent.ppmScale;
}

/// How one owned doctrine applies to one district.
class DoctrineEffect {
  const DoctrineEffect({
    required this.id,
    required this.tier,
    required this.count,
    required this.growthPpm,
    required this.bonusPpm,
    required this.consumptionBonusPpm,
  });
  final DoctrineId id;
  final DoctrineTier tier;

  /// The measured neighbours, line length, or 1/0 for the compact core.
  final int count;
  final int growthPpm, bonusPpm, consumptionBonusPpm;

  int get missingForFull {
    final missing = TurnGameContent.doctrines[id]!.fullAt - count;
    return missing > 0 ? missing : 0;
  }
}

class PlotMultiplier {
  PlotMultiplier({
    required this.plotIndex,
    required this.type,
    required List<DoctrineEffect> effects,
    required this.specializationCount,
    required this.outputPpm,
    required this.consumptionPpm,
    required this.upkeepPpm,
  }) : effects = List.unmodifiable(effects);
  final int plotIndex;
  final TurnDistrictType type;

  /// Owned doctrines in declaration order, including unsatisfied ones.
  final List<DoctrineEffect> effects;

  /// Same-type districts meeting any owned doctrine at least partially.
  final int specializationCount;

  /// Production including specialised infrastructure.
  final int outputPpm;

  /// Power demand; specialised infrastructure does not reduce it.
  final int consumptionPpm;

  /// Workers and equipment, including the specialised reduction.
  final int upkeepPpm;

  bool get isSpecialized =>
      specializationCount >= TurnGameContent.specializationStartsAt;
}

class CityMultipliers {
  CityMultipliers({
    required Map<int, PlotMultiplier> plots,
    required Map<DoctrineId, int> fullCounts,
    required Map<DoctrineId, int> partialCounts,
    required Map<DoctrineId, int> growthPpm,
    required Map<TurnDistrictType, int> specializationCounts,
  }) : plots = Map.unmodifiable(plots),
       fullCounts = Map.unmodifiable(fullCounts),
       partialCounts = Map.unmodifiable(partialCounts),
       growthPpm = Map.unmodifiable(growthPpm),
       specializationCounts = Map.unmodifiable(specializationCounts);
  final Map<int, PlotMultiplier> plots;

  /// Fully satisfied districts per owned doctrine; these alone grow it.
  final Map<DoctrineId, int> fullCounts;

  /// Partially satisfied districts per owned doctrine.
  final Map<DoctrineId, int> partialCounts;

  /// The growth each owned doctrine applies in this city.
  final Map<DoctrineId, int> growthPpm;
  final Map<TurnDistrictType, int> specializationCounts;
}

/// Pure layout rules. Everything is recomputed from the current districts.
abstract final class DoctrineEvaluator {
  /// Raw measurement compared with the doctrine thresholds.
  static int measure({
    required CityDefinition city,
    required Map<int, TurnDistrictType> districts,
    required int plotIndex,
    required DoctrineId doctrine,
    int? compactCenter,
  }) {
    final type = districts[plotIndex];
    if (type == null) return 0;
    final neighbours = city.adjacentPlots(plotIndex);
    return switch (doctrine) {
      DoctrineId.zoning => neighbours.where((p) => districts[p] == type).length,
      DoctrineId.mixedUse =>
        neighbours
            .map((p) => districts[p])
            .nonNulls
            .where((other) => other != type)
            .toSet()
            .length,
      DoctrineId.greenBelt =>
        neighbours.where((p) => !districts.containsKey(p)).length,
      DoctrineId.pipeline =>
        neighbours
            .where(
              (p) => TurnGameContent.districts[type]!.upstream.contains(
                districts[p],
              ),
            )
            .length,
      DoctrineId.geoFit =>
        neighbours
            .where((p) => city.terrainAt(p) == city.terrainAt(plotIndex))
            .length,
      DoctrineId.compactCore =>
        compactCenter != null &&
                (compactCenter == plotIndex ||
                    neighbours.contains(compactCenter))
            ? 1
            : 0,
      DoctrineId.corridor => _longestLine(city, districts, plotIndex),
    };
  }

  static DoctrineTier tierFor(DoctrineId doctrine, int count) {
    final definition = TurnGameContent.doctrines[doctrine]!;
    if (count >= definition.fullAt) return DoctrineTier.full;
    final partialAt = definition.partialAt;
    return partialAt != null && count >= partialAt
        ? DoctrineTier.partial
        : DoctrineTier.none;
  }

  /// The share of an output bonus that power, workers and equipment follow.
  static int consumptionSharePpm(DoctrineId id) => id == DoctrineId.zoning
      ? TurnGameContent.zoningConsumptionPpm
      : TurnGameContent.ppmScale;

  static int growthPpm(int fullDistricts) {
    var result = TurnGameContent.ppmScale;
    for (final entry in TurnGameContent.growthPpmByFullDistricts.entries) {
      if (fullDistricts >= entry.key) result = entry.value;
    }
    return result;
  }

  static ({int outputBonusPpm, int upkeepReductionPpm}) specializationFor(
    int count,
  ) {
    if (count < TurnGameContent.specializationStartsAt) {
      return (outputBonusPpm: 0, upkeepReductionPpm: 0);
    }
    return TurnGameContent.specialization[count.clamp(
      TurnGameContent.specializationStartsAt,
      TurnGameContent.specializationMaxAt,
    )]!;
  }

  /// [doctrines] maps each owned doctrine to its compact center, if any.
  static CityMultipliers evaluate({
    required CityDefinition city,
    required Map<int, TurnDistrictType> districts,
    required Map<DoctrineId, int?> doctrines,
  }) {
    final owned = [
      for (final id in DoctrineId.values)
        if (doctrines.containsKey(id)) id,
    ];
    final plots = districts.keys.toList()..sort();
    final counts = {
      for (final plot in plots)
        plot: {
          for (final id in owned)
            id: measure(
              city: city,
              districts: districts,
              plotIndex: plot,
              doctrine: id,
              compactCenter: doctrines[id],
            ),
        },
    };
    Map<DoctrineId, int> countTier(DoctrineTier tier) => {
      for (final id in owned)
        id: plots.where((p) => tierFor(id, counts[p]![id]!) == tier).length,
    };
    final fullCounts = countTier(DoctrineTier.full);
    final growth = {for (final id in owned) id: growthPpm(fullCounts[id]!)};
    final specializationCounts = {
      for (final type in TurnDistrictType.values)
        type: plots
            .where(
              (p) =>
                  districts[p] == type &&
                  owned.any(
                    (id) => tierFor(id, counts[p]![id]!) != DoctrineTier.none,
                  ),
            )
            .length,
    };
    const one = TurnGameContent.ppmScale;
    return CityMultipliers(
      fullCounts: fullCounts,
      partialCounts: countTier(DoctrineTier.partial),
      growthPpm: growth,
      specializationCounts: specializationCounts,
      plots: {
        for (final plot in plots)
          plot: () {
            final type = districts[plot]!;
            final effects = <DoctrineEffect>[];
            var output = one;
            var consumption = one;
            for (final id in owned) {
              final count = counts[plot]![id]!;
              final tier = tierFor(id, count);
              final full = mulPpm(
                TurnGameContent.doctrines[id]!.fullBonusPpm,
                growth[id]!,
              );
              final bonus = switch (tier) {
                DoctrineTier.full => full,
                DoctrineTier.partial => mulPpm(
                  full,
                  TurnGameContent.partialBonusPpm,
                ),
                DoctrineTier.none => 0,
              };
              final consumptionBonus = mulPpm(bonus, consumptionSharePpm(id));
              output = mulPpm(output, one + bonus);
              consumption = mulPpm(consumption, one + consumptionBonus);
              effects.add(
                DoctrineEffect(
                  id: id,
                  tier: tier,
                  count: count,
                  growthPpm: growth[id]!,
                  bonusPpm: bonus,
                  consumptionBonusPpm: consumptionBonus,
                ),
              );
            }
            final specialized = specializationCounts[type]!;
            final infrastructure = specializationFor(specialized);
            return PlotMultiplier(
              plotIndex: plot,
              type: type,
              effects: effects,
              specializationCount: specialized,
              outputPpm: mulPpm(output, one + infrastructure.outputBonusPpm),
              consumptionPpm: consumption,
              upkeepPpm: mulPpm(
                consumption,
                one - infrastructure.upkeepReductionPpm,
              ),
            );
          }(),
      },
    );
  }

  /// Longest built run through [plotIndex] on the three straight hex axes.
  static int _longestLine(
    CityDefinition city,
    Map<int, TurnDistrictType> districts,
    int plotIndex,
  ) {
    int offset(int row) => (row - row % 2) ~/ 2;
    final row = plotIndex ~/ city.width;
    final q = plotIndex % city.width - offset(row);
    bool built(int r, int axialQ) {
      final column = axialQ + offset(r);
      return r >= 0 &&
          r < city.height &&
          column >= 0 &&
          column < city.width &&
          districts.containsKey(r * city.width + column);
    }

    var longest = 0;
    // Constant row, constant q, and constant q + row respectively.
    for (final (dr, dq) in const [(0, 1), (1, 0), (1, -1)]) {
      var length = 1;
      for (final sign in const [1, -1]) {
        var step = 1;
        while (built(row + dr * step * sign, q + dq * step * sign)) {
          length++;
          step++;
        }
      }
      if (length > longest) longest = length;
    }
    return longest;
  }
}
