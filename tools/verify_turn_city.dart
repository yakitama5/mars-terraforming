import 'dart:convert';
import 'dart:io';
import 'dart:isolate';
import 'dart:math';

import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';

/// Compares the turn-based city rules with the recorded paper simulations and
/// reports the result as JSON. It never tunes a value: scores, substitutes and
/// comparison-only settings exist only here, not in the game.
///
/// Every job has its own fixed random seed, so the number of isolates does not
/// change the result.
Future<void> main() async {
  final watch = Stopwatch()..start();
  final trios = _trios();
  final layoutJobs = [
    for (final variant in _layoutVariants.keys)
      for (final city in _cities)
        for (final mix in _layoutMixes.keys)
          for (var trio = 0; trio < trios.length; trio++)
            () => _layoutJob(variant, city, mix, trio),
  ];
  final supplyJobs = [
    for (final variant in _supplyVariants.keys)
      for (final city in _cities)
        for (final mix in _supplyMixes.keys)
          // Only the game's definition is run outside the main check.
          if (variant == _gameVariant ||
              (city == _mainCity && !mix.endsWith('Focus')))
            if (_fits(city, _supplyMixes[mix]!))
              for (var seed = 1; seed <= _supplySeeds; seed++)
                () => _supplyJob(variant, city, mix, seed),
  ];
  final routeJobs = [
    for (var seed = 0; seed < _randomRoutes; seed += 50)
      () => [for (var i = seed; i < seed + 50; i++) _route('random', i)],
    for (var seed = 0; seed < _greedyRoutes; seed++)
      () => [_route('greedy', seed)],
  ];
  final layouts = await _parallel(layoutJobs);
  final supplies = await _parallel(supplyJobs);
  final routes = (await _parallel(routeJobs)).expand((r) => r).toList();
  stdout.writeln(
    const JsonEncoder.withIndent('  ').convert({
      'rulesVersion': TurnGameContent.rulesVersion,
      'modelCheck': _checkFastModel(),
      'A_layout': _layoutReport(layouts),
      'B_selfSupply': _supplyReport(supplies),
      'C_routes': _routeReport(routes),
      'elapsedSeconds': (watch.elapsedMilliseconds / 100).round() / 10,
    }),
  );
}

const _mainCity = 'mars_arcadia';
const _cities = ['mars_arcadia', 'mars_elysium', 'mars_hellas'];
const _supplySeeds = 3;
const _randomRoutes = 1000;
const _greedyRoutes = 60;

/// Counts in TurnDistrictType order: residence, ice, greenhouse, workshop,
/// power. The records do not say which type was the main one in A.
const _layoutMixes = {
  'even': [3, 3, 3, 3, 3],
  'twoPillars': [5, 2, 4, 2, 2],
  'specialized': [2, 2, 7, 2, 2],
};
const _supplyMixes = {
  'balanced': [4, 3, 3, 3, 2],
  'waterFocus': [2, 6, 2, 3, 2],
  'foodFocus': [3, 2, 6, 2, 2],
  'equipmentFocus': [3, 2, 2, 6, 2],
  'residentFocus': [6, 2, 3, 2, 2],
  'waterSpecial': [2, 8, 2, 1, 2],
  'foodSpecial': [2, 2, 8, 1, 2],
  'equipmentSpecial': [3, 1, 1, 8, 2],
  'residentSpecial': [8, 2, 2, 1, 2],
};

/// Recorded self-sufficient ratios at Arcadia (min and max of three seeds).
const _supplyReference = {
  'waterSpecial': (0.88, 0.94),
  'foodSpecial': (0.87, 0.89),
  'equipmentSpecial': (0.86, 0.92),
  'residentSpecial': (0.90, 0.91),
};

/// The first variant follows the game. The others change exactly one definition
/// the paper records leave open, to show how much each could explain.
const _gameVariant = 'growthFullOnly';
const _layoutVariants = {
  _gameVariant: _Rules(),
  'growthIncludingPartial': _Rules(growthCountsPartial: true),
  'iceOnAnyTerrain': _Rules(iceElsewhere: 2.8),
  'randomUsesBestCenter': _Rules(randomUsesBestCenter: true),
  'workshopAsMainType': _Rules(workshopAsMainType: true),
};
const _supplyVariants = {
  _gameVariant: _Rules(),
  'growthIncludingPartial': _Rules(growthCountsPartial: true),
  'powerNeverLimitsOutput': _Rules(powerLimitsOutput: false),
  'surplusLimitFromAllDemand': _Rules(surplusLimitFromAllDemand: true),
  'iceOnOtherTerrainAt2800': _Rules(iceElsewhere: 2.8),
  'noSubstitutes': _Rules(substitutes: false),
  'weakerSearch': _Rules(searchSteps: 500),
};

List<List<int>> _trios() => [
  for (var a = 0; a < DoctrineId.values.length; a++)
    for (var b = a + 1; b < DoctrineId.values.length; b++)
      for (var c = b + 1; c < DoctrineId.values.length; c++) [a, b, c],
];

bool _fits(String city, List<int> mix) =>
    GameContent.cities[city]!.terrain
        .where(TurnGameContent.districts[TurnDistrictType.iceMine]!.canBuildOn)
        .length >=
    mix[TurnDistrictType.iceMine.index];

Future<List<T>> _parallel<T>(List<T Function()> jobs) async {
  final results = List<T?>.filled(jobs.length, null);
  final workers = max(1, min(Platform.numberOfProcessors ~/ 2, jobs.length));
  // Interleave chunks: neighbouring jobs tend to cost the same.
  await Future.wait([
    for (var worker = 0; worker < workers; worker++)
      _runChunk(jobs, worker, workers).then((values) {
        for (var i = 0; i < values.length; i++) {
          results[worker + i * workers] = values[i];
        }
      }),
  ]);
  return results.cast<T>();
}

Future<List<T>> _runChunk<T>(List<T Function()> jobs, int start, int step) {
  final chunk = [for (var i = start; i < jobs.length; i += step) jobs[i]];
  return Isolate.run(() => [for (final job in chunk) job()]);
}

double _median(Iterable<double> values) => _quantile(values, .5);
double _quantile(Iterable<double> values, double q) {
  final sorted = values.toList()..sort();
  final position = (sorted.length - 1) * q;
  final low = position.floor();
  return sorted[low] +
      (sorted[position.ceil()] - sorted[low]) * (position - low);
}

double _mean(Iterable<double> values) =>
    values.reduce((a, b) => a + b) / values.length;
double _round(double value, [int digits = 2]) =>
    double.parse(value.toStringAsFixed(digits));

// ---------------------------------------------------------------------------
// Fast floating-point layout model. Checked against DoctrineEvaluator below.

class _Rules {
  const _Rules({
    this.growthCountsPartial = false,
    this.iceElsewhere,
    this.randomUsesBestCenter = false,
    this.workshopAsMainType = false,
    this.powerLimitsOutput = true,
    this.surplusLimitFromAllDemand = false,
    this.substitutes = true,
    this.searchSteps = 5000,
  });

  /// Output of ice mines on terrain the game does not allow.
  final double? iceElsewhere;
  final bool growthCountsPartial, randomUsesBestCenter, workshopAsMainType;
  final bool powerLimitsOutput, surplusLimitFromAllDemand, substitutes;
  final int searchSteps;
}

class _Layout {
  _Layout(this.types, this.center);
  final List<int> types;
  int center;
}

class _Model {
  /// [zoningBonus] replaces the game's value for the older layout record.
  _Model(
    String cityId, {
    this.rules = const _Rules(),
    this.zoningBonus,
    this.specialize = true,
  }) : city = GameContent.cities[cityId]! {
    for (var plot = 0; plot < city.plotCount; plot++) {
      final terrain = city.terrainAt(plot);
      neighbours.add(city.adjacentPlots(plot));
      sameTerrain.add(
        neighbours[plot].where((p) => city.terrainAt(p) == terrain).length,
      );
      iceAllowed.add(
        rules.iceElsewhere != null ||
            TurnGameContent.districts[TurnDistrictType.iceMine]!.canBuildOn(
              terrain,
            ),
      );
      base.add([
        for (final type in TurnDistrictType.values)
          TurnGameContent.districts[type]!.canBuildOn(terrain)
              ? TurnGameContent.districts[type]!.outputOn(terrain) / 1000
              : rules.iceElsewhere ?? 0,
      ]);
      final row = plot ~/ city.width;
      final column = plot % city.width;
      int at(int r, int c) =>
          r >= 0 && r < city.height && c >= 0 && c < city.width
          ? r * city.width + c
          : -1;
      final right = row.isOdd ? 1 : 0;
      steps.add([
        at(row, column + 1),
        at(row, column - 1),
        at(row + 1, column + right),
        at(row - 1, column + right - 1),
        at(row + 1, column + right - 1),
        at(row - 1, column + right),
      ]);
    }
  }

  static final definitions = [
    for (final id in DoctrineId.values) TurnGameContent.doctrines[id]!,
  ];
  static final upstream = [
    for (final type in TurnDistrictType.values)
      {
        for (final source in TurnGameContent.districts[type]!.upstream)
          source.index,
      },
  ];
  final CityDefinition city;
  final _Rules rules;
  final double? zoningBonus;
  final bool specialize;
  final neighbours = <List<int>>[];
  final steps = <List<int>>[];
  final sameTerrain = <int>[];
  final iceAllowed = <bool>[];
  final base = <List<double>>[];
  final output = List.filled(25, 0.0);
  final consumption = List.filled(25, 0.0);
  final upkeep = List.filled(25, 0.0);
  final _tiers = [for (var i = 0; i < 3; i++) List.filled(25, 0)];

  int _measure(List<int> types, int plot, int doctrine, int center) {
    final type = types[plot];
    final around = neighbours[plot];
    var count = 0;
    switch (DoctrineId.values[doctrine]) {
      case DoctrineId.zoning:
        for (final p in around) {
          if (types[p] == type) count++;
        }
      case DoctrineId.mixedUse:
        var seen = 0;
        for (final p in around) {
          final other = types[p];
          if (other >= 0 && other != type && seen & (1 << other) == 0) {
            seen |= 1 << other;
            count++;
          }
        }
      case DoctrineId.greenBelt:
        for (final p in around) {
          if (types[p] < 0) count++;
        }
      case DoctrineId.pipeline:
        for (final p in around) {
          if (upstream[type].contains(types[p])) count++;
        }
      case DoctrineId.geoFit:
        count = sameTerrain[plot];
      case DoctrineId.compactCore:
        count = plot == center || around.contains(center) ? 1 : 0;
      case DoctrineId.corridor:
        for (var axis = 0; axis < 6; axis += 2) {
          var length = 1;
          for (var direction = axis; direction < axis + 2; direction++) {
            var next = steps[plot][direction];
            while (next >= 0 && types[next] >= 0) {
              length++;
              next = steps[next][direction];
            }
          }
          if (length > count) count = length;
        }
    }
    return count;
  }

  void evaluate(_Layout layout, List<int> trio) {
    final types = layout.types;
    final specialized = List.filled(5, 0);
    final growth = List.filled(3, 0);
    for (var plot = 0; plot < 25; plot++) {
      if (types[plot] < 0) continue;
      var satisfied = false;
      for (var i = 0; i < 3; i++) {
        final definition = definitions[trio[i]];
        final count = _measure(types, plot, trio[i], layout.center);
        final tier = count >= definition.fullAt
            ? 2
            : definition.partialAt != null && count >= definition.partialAt!
            ? 1
            : 0;
        _tiers[i][plot] = tier;
        if (tier == 2 || (tier == 1 && rules.growthCountsPartial)) growth[i]++;
        satisfied = satisfied || tier > 0;
      }
      if (satisfied) specialized[types[plot]]++;
    }
    for (var plot = 0; plot < 25; plot++) {
      if (types[plot] < 0) continue;
      var out = 1.0;
      var cons = 1.0;
      for (var i = 0; i < 3; i++) {
        final tier = _tiers[i][plot];
        if (tier == 0) continue;
        final isZoning = trio[i] == DoctrineId.zoning.index;
        final full = isZoning && zoningBonus != null
            ? zoningBonus!
            : definitions[trio[i]].fullBonusPpm / 1e6;
        final bonus =
            full *
            DoctrineEvaluator.growthPpm(growth[i]) /
            1e6 *
            (tier == 2 ? 1 : TurnGameContent.partialBonusPpm / 1e6);
        out *= 1 + bonus;
        cons *=
            1 +
            bonus * (isZoning ? TurnGameContent.zoningConsumptionPpm / 1e6 : 1);
      }
      final infrastructure = DoctrineEvaluator.specializationFor(
        specialize ? specialized[types[plot]] : 0,
      );
      output[plot] = out * (1 + infrastructure.outputBonusPpm / 1e6);
      consumption[plot] = cons;
      upkeep[plot] = cons * (1 - infrastructure.upkeepReductionPpm / 1e6);
    }
  }

  _Layout randomLayout(List<int> mix, Random random) {
    final types = List.filled(25, -1);
    final ice = TurnDistrictType.iceMine.index;
    final icePlots = [
      for (var plot = 0; plot < 25; plot++)
        if (iceAllowed[plot]) plot,
    ]..shuffle(random);
    for (final plot in icePlots.take(mix[ice])) {
      types[plot] = ice;
    }
    final free = [
      for (var plot = 0; plot < 25; plot++)
        if (types[plot] < 0) plot,
    ]..shuffle(random);
    var next = 0;
    for (var type = 0; type < mix.length; type++) {
      if (type == ice) continue;
      for (var i = 0; i < mix[type]; i++) {
        types[free[next++]] = type;
      }
    }
    return _Layout(types, random.nextInt(25));
  }

  /// Simulated annealing over swaps and the compact center.
  double optimize(
    List<int> mix,
    List<int> trio,
    Random random,
    double Function(_Layout) score, {
    required int restarts,
  }) {
    final steps = rules.searchSteps;
    final movesCenter = trio.contains(DoctrineId.compactCore.index);
    final ice = TurnDistrictType.iceMine.index;
    var best = double.negativeInfinity;
    for (var restart = 0; restart < restarts; restart++) {
      final layout = randomLayout(mix, random);
      final types = layout.types;
      var current = score(layout);
      best = max(best, current);
      for (var step = 0; step < steps; step++) {
        final temperature = max(1.0, best.abs()) * .04 * pow(.02, step / steps);
        bool accept(double next) =>
            next >= current ||
            random.nextDouble() < exp((next - current) / temperature);
        if (movesCenter && random.nextInt(12) == 0) {
          final old = layout.center;
          layout.center = random.nextInt(25);
          final next = score(layout);
          if (accept(next)) {
            current = next;
          } else {
            layout.center = old;
          }
        } else {
          final a = random.nextInt(25);
          final b = random.nextInt(25);
          final typeA = types[a];
          final typeB = types[b];
          if (typeA == typeB ||
              (typeA == ice && !iceAllowed[b]) ||
              (typeB == ice && !iceAllowed[a])) {
            continue;
          }
          types[a] = typeB;
          types[b] = typeA;
          final next = score(layout);
          if (accept(next)) {
            current = next;
          } else {
            types[a] = typeA;
            types[b] = typeB;
          }
        }
        if (current > best) best = current;
      }
    }
    return best;
  }
}

/// The fast model must agree with the rules the game actually uses.
Map<String, dynamic> _checkFastModel() {
  final random = Random(7);
  final trios = _trios();
  var worst = 0.0;
  var plots = 0;
  for (final cityId in _cities) {
    final model = _Model(cityId);
    for (var i = 0; i < 400; i++) {
      final trio = trios[random.nextInt(trios.length)];
      final mix = _supplyMixes.values.elementAt(
        random.nextInt(_supplyMixes.length),
      );
      if (!_fits(cityId, mix)) continue;
      final layout = model.randomLayout(mix, random);
      model.evaluate(layout, trio);
      final exact = DoctrineEvaluator.evaluate(
        city: model.city,
        districts: {
          for (var plot = 0; plot < 25; plot++)
            if (layout.types[plot] >= 0)
              plot: TurnDistrictType.values[layout.types[plot]],
        },
        doctrines: {
          for (final id in trio)
            DoctrineId.values[id]: id == DoctrineId.compactCore.index
                ? layout.center
                : null,
        },
      );
      for (final MapEntry(key: plot, value: multiplier)
          in exact.plots.entries) {
        plots++;
        for (final (fast, ppm) in [
          (model.output[plot], multiplier.outputPpm),
          (model.consumption[plot], multiplier.consumptionPpm),
          (model.upkeep[plot], multiplier.upkeepPpm),
        ]) {
          worst = max(worst, (fast * 1e6 / ppm - 1).abs());
        }
      }
    }
  }
  return {
    'comparedPlots': plots,
    'maxRelativeError': worst,
    'agrees': worst < 1e-5,
  };
}

// ---------------------------------------------------------------------------
// A: every district produces the same amount; only the layout matters.

typedef _LayoutResult = ({
  String variant,
  String city,
  String mix,
  double random,
  double greedy,
  double best,
});

_LayoutResult _layoutJob(
  String variant,
  String cityId,
  String mixName,
  int trioIndex,
) {
  final rules = _layoutVariants[variant]!;
  final model = _Model(
    cityId,
    rules: rules,
    zoningBonus: 1.44,
    specialize: false,
  );
  // Swap the pillars: workshop and power instead of residence and greenhouse.
  final mix = switch (mixName) {
    'twoPillars' when rules.workshopAsMainType => const [2, 2, 2, 5, 4],
    'specialized' when rules.workshopAsMainType => const [2, 2, 2, 7, 2],
    _ => _layoutMixes[mixName]!,
  };
  final trio = _trios()[trioIndex];
  double total(_Layout layout) {
    model.evaluate(layout, trio);
    var sum = 0.0;
    for (var plot = 0; plot < 25; plot++) {
      if (layout.types[plot] >= 0) sum += model.output[plot];
    }
    return sum / 15;
  }

  double randomTotal(_Layout layout) {
    if (!rules.randomUsesBestCenter) return total(layout);
    var best = 0.0;
    for (var center = 0; center < 25; center++) {
      best = max(best, total(layout..center = center));
    }
    return best;
  }

  final random = Random(
    1000 * _cities.indexOf(cityId) +
        100 * _layoutMixes.keys.toList().indexOf(mixName) +
        trioIndex,
  );
  return (
    variant: variant,
    city: cityId,
    mix: mixName,
    random: _mean([
      for (var i = 0; i < 40; i++) randomTotal(model.randomLayout(mix, random)),
    ]),
    greedy: _greedyLayout(model, mix, total),
    best: model.optimize(mix, trio, random, total, restarts: 4),
  );
}

/// Adds the best remaining district one at a time; the compact center is the
/// middle of the map because it would be chosen before the city exists.
double _greedyLayout(
  _Model model,
  List<int> mix,
  double Function(_Layout) score,
) {
  final layout = _Layout(List.filled(25, -1), 12);
  final remaining = [...mix];
  final ice = TurnDistrictType.iceMine.index;
  var result = 0.0;
  for (var step = 0; step < 15; step++) {
    var best = double.negativeInfinity;
    var bestPlot = -1;
    var bestType = -1;
    for (var type = 0; type < 5; type++) {
      if (remaining[type] == 0) continue;
      for (var plot = 0; plot < 25; plot++) {
        if (layout.types[plot] >= 0) continue;
        if (type == ice && !model.iceAllowed[plot]) continue;
        // Never use up the terrain the remaining ice mines still need.
        if (type != ice && model.iceAllowed[plot]) {
          var iceFree = 0;
          for (var p = 0; p < 25; p++) {
            if (layout.types[p] < 0 && model.iceAllowed[p]) iceFree++;
          }
          if (iceFree <= remaining[ice]) continue;
        }
        layout.types[plot] = type;
        final value = score(layout);
        layout.types[plot] = -1;
        if (value > best) {
          best = value;
          bestPlot = plot;
          bestType = type;
        }
      }
    }
    layout.types[bestPlot] = bestType;
    remaining[bestType]--;
    result = best;
  }
  return result;
}

Map<String, dynamic> _layoutReport(List<_LayoutResult> results) {
  bool matches(double value, double low, double high) =>
      _round(value, 1) >= low && _round(value, 1) <= high;
  const twoPillarsReference = [1.7, 1.6, 1.6];

  Map<String, dynamic> summary(String variant) {
    final conditions = {
      for (final city in _cities)
        for (final mix in _layoutMixes.keys)
          '$city.$mix': results.where(
            (r) => r.variant == variant && r.city == city && r.mix == mix,
          ),
    };
    final gaps = [
      for (final rows in conditions.values)
        _median(rows.map((r) => r.best / r.random)),
    ];
    final twoPillars = [
      for (final city in _cities)
        _median(conditions['$city.twoPillars']!.map((r) => r.random)),
    ];
    final within = gaps.where((gap) => matches(gap, 1.9, 2.3)).length;
    return {
      'gapRange': [_round(gaps.reduce(min)), _round(gaps.reduce(max))],
      'gapsWithinReference': '$within/${gaps.length}',
      'twoPillarsRandom': [for (final value in twoPillars) _round(value)],
      'twoPillarsRandomMatches': [
        for (var i = 0; i < 3; i++)
          matches(
            twoPillars[i],
            twoPillarsReference[i],
            twoPillarsReference[i],
          ),
      ],
      if (variant == _gameVariant)
        'random/greedy/best/gap/strongest': {
          for (final MapEntry(key: name, value: rows) in conditions.entries)
            name: [
              _median(rows.map((r) => r.random)),
              _median(rows.map((r) => r.greedy)),
              _median(rows.map((r) => r.best)),
              _median(rows.map((r) => r.best / r.random)),
              rows.map((r) => r.best).reduce(max),
            ].map((v) => v.toStringAsFixed(2)).join(' / '),
        },
    };
  }

  return {
    'reference': {
      'gapRange': [1.9, 2.3],
      'twoPillarsRandom': twoPillarsReference,
    },
    for (final variant in _layoutVariants.keys) variant: summary(variant),
  };
}

// ---------------------------------------------------------------------------
// B: steady state of one turn without stocks or trade.

typedef _SupplyResult = ({
  String variant,
  String city,
  String mix,
  int seed,
  double topFive,
});

_SupplyResult _supplyJob(
  String variant,
  String cityId,
  String mixName,
  int seed,
) {
  final model = _Model(cityId, rules: _supplyVariants[variant]!);
  final random = Random(
    1000 * seed +
        100 * _cities.indexOf(cityId) +
        _supplyMixes.keys.toList().indexOf(mixName),
  );
  final scores = [
    for (final trio in _trios())
      model.optimize(_supplyMixes[mixName]!, trio, random, (layout) {
        model.evaluate(layout, trio);
        return _supplyScore(model, layout.types);
      }, restarts: 4),
  ]..sort();
  return (
    variant: variant,
    city: cityId,
    mix: mixName,
    seed: seed,
    topFive: _mean(scores.reversed.take(5)),
  );
}

double _supplyScore(_Model model, List<int> types) {
  final out = List.filled(5, 0.0);
  var workers = 0.0;
  var demand = 0.0;
  var equipment = 0.0;
  for (var plot = 0; plot < 25; plot++) {
    final type = types[plot];
    if (type < 0) continue;
    final definition =
        TurnGameContent.districts[TurnDistrictType.values[type]]!;
    out[type] += model.base[plot][type] * model.output[plot];
    workers += definition.workers / 1000 * model.upkeep[plot];
    demand += definition.powerDemand / 1000 * model.consumption[plot];
    equipment += definition.equipmentUpkeep / 1000 * model.upkeep[plot];
  }
  final residents = out[TurnDistrictType.residence.index];
  double value(double net, double price, double penalty, double plenty) {
    if (net < 0) return net * penalty;
    return price * (min(net, plenty) + max(0.0, net - plenty) / 4);
  }

  // Substitute: 3 equipment do the work of 1 missing worker.
  double withAutomation(double automated) {
    final rate = min(1.0, (residents + automated) / workers);
    final power = model.rules.powerLimitsOutput
        ? min(1.0, out[TurnDistrictType.powerPlant.index] * rate / demand)
        : 1.0;
    final ice = out[TurnDistrictType.iceMine.index] * rate * power;
    final potential = out[TurnDistrictType.greenhouse.index] * rate * power;
    final drinking = residents * .25;
    final harvest = min(potential, max(0.0, ice - drinking) / .4);
    final waterNeed = drinking + potential * .4;
    final food = residents * .4;
    final made = out[TurnDistrictType.workshop.index] * rate * power;
    final upkeep = equipment + automated * 3;
    final idle = residents + automated - workers;
    final all = waterNeed + food + upkeep + workers;
    double plenty(double demand, double share) =>
        (model.rules.surplusLimitFromAllDemand ? all : demand) * share;
    final score =
        value(ice - waterNeed, 1.10, 4, plenty(waterNeed, .4)) +
        value(harvest - food, 1.40, 2.5, plenty(food, .4));
    // Substitute: 1.5 idle residents make 1 equipment. The value is piecewise
    // linear, so its best amount is at one of these breakpoints.
    var best = double.negativeInfinity;
    for (final crafted
        in idle <= 0 || !model.rules.substitutes
            ? const [0.0]
            : [
                0.0,
                upkeep - made,
                upkeep + plenty(upkeep, .4) - made,
                (idle - plenty(workers, .6)) / 1.5,
                idle / 1.5,
              ]) {
      if (crafted < 0 || crafted * 1.5 > max(0.0, idle) + 1e-9) continue;
      best = max(
        best,
        value(made + crafted - upkeep, 1.05, 2.5, plenty(upkeep, .4)) +
            value(idle - crafted * 1.5, 1.55, 3, plenty(workers, .6)),
      );
    }
    return score + best;
  }

  final missing = workers - residents;
  var best = withAutomation(0);
  if (missing > 0 && model.rules.substitutes) {
    best = max(best, withAutomation(missing / 2));
    best = max(best, withAutomation(missing));
  }
  return best;
}

Map<String, dynamic> _supplyReport(List<_SupplyResult> results) {
  final scores = {
    for (final r in results) (r.variant, r.city, r.mix, r.seed): r.topFive,
  };
  List<double> ratios(String variant, String city, String mix) => [
    for (var seed = 1; seed <= _supplySeeds; seed++)
      if (scores[(variant, city, mix, seed)] case final value?)
        value / scores[(variant, city, 'balanced', seed)]!,
  ];

  Map<String, dynamic> mainCheck(String variant) => {
    for (final MapEntry(key: mix, value: (low, high))
        in _supplyReference.entries)
      mix: () {
        final values = ratios(variant, _mainCity, mix);
        final smallest = _round(values.reduce(min));
        final largest = _round(values.reduce(max));
        return '$smallest-$largest (reference $low-$high) '
            '${smallest >= low && largest <= high ? 'within' : 'outside'}';
      }(),
    'balancedScore': _round(
      _mean([
        for (var seed = 1; seed <= _supplySeeds; seed++)
          scores[(variant, _mainCity, 'balanced', seed)]!,
      ]),
      1,
    ),
  };

  Map<String, dynamic> average(String suffix) {
    final each = {
      for (final city in _cities)
        for (final mix in _supplyMixes.keys.where((m) => m.endsWith(suffix)))
          '$city.$mix': ratios(_gameVariant, city, mix),
    };
    return {
      'average': _round(
        _mean(each.values.where((v) => v.isNotEmpty).map(_mean)),
      ),
      'each': {
        for (final MapEntry(:key, :value) in each.entries)
          key: value.isEmpty ? 'not buildable' : _round(_mean(value)),
      },
    };
  }

  return {
    'arcadia': {
      for (final variant in _supplyVariants.keys) variant: mainCheck(variant),
    },
    'informational': {
      'reference': {'special': 0.88, 'focus': 0.99},
      'special': average('Special'),
      'focus': average('Focus'),
    },
  };
}

// ---------------------------------------------------------------------------
// C: the shipped rules, turn 25 to 40.

typedef _RouteResult = ({
  String policy,
  int? goalTurn,
  int residents,
  int bestResidents,
  bool endsMeetingGoal,
  String districts,
  List<String> doctrines,
});

_RouteResult _route(String policy, int seed) {
  final random = Random(seed);
  var state = TurnGameState.initial(worldId: 'verify', seed: 'verify-$seed');
  var bestResidents = 0;
  while (!state.isEnded) {
    final plan = policy == 'random'
        ? _randomPlan(state, random)
        : _greedyPlan(state);
    state = TurnResolver.resolve(state.copyWith(plan: plan)).state;
    bestResidents = max(bestResidents, state.city.residents);
  }
  final counts = [
    for (final type in TurnDistrictType.values)
      state.city.districts.values.where((t) => t == type).length,
  ];
  return (
    policy: policy,
    goalTurn: state.goalFirstMetTurn,
    residents: state.city.residents,
    bestResidents: bestResidents,
    endsMeetingGoal: state.report!.goalMet,
    districts: counts.join('/'),
    doctrines: [for (final owned in state.city.doctrines) owned.id.name],
  );
}

/// Legal orders; an empty construction is included as the last entry.
List<TurnConstruction?> _constructions(
  TurnGameState state, {
  required bool rebuild,
}) => [
  for (var plot = 0; plot < state.city.definition.plotCount; plot++)
    if (rebuild || !state.city.districts.containsKey(plot))
      for (final type in TurnDistrictType.values)
        if (TurnResolver.validate(
              state,
              TurnPlan(
                construction: TurnConstruction(plotIndex: plot, type: type),
              ),
            )
            case final issue when issue == null || issue.isIncomplete)
          TurnConstruction(plotIndex: plot, type: type),
  null,
];

/// Builds a random legal district until the limit, with random doctrines.
TurnPlan _randomPlan(TurnGameState state, Random random) {
  final constructions = _constructions(state, rebuild: false);
  final candidates = TurnResolver.doctrineCandidates(state);
  final doctrine = candidates.isEmpty
      ? null
      : candidates[random.nextInt(candidates.length)];
  return TurnPlan(
    construction: constructions.length == 1
        ? null
        : constructions[random.nextInt(constructions.length - 1)],
    doctrineId: doctrine,
    compactCenter: doctrine == DoctrineId.compactCore
        ? random.nextInt(25)
        : null,
  );
}

/// Looks only at the coming turn's preview, like a careful first-time player.
TurnPlan _greedyPlan(TurnGameState state) {
  final constructions = _constructions(state, rebuild: true);
  final candidates = TurnResolver.doctrineCandidates(state);
  final choices = <(DoctrineId?, int?)>[
    if (candidates.isEmpty) (null, null),
    for (final id in candidates)
      if (id == DoctrineId.compactCore)
        for (var plot = 0; plot < 25; plot++) (id, plot)
      else
        (id, null),
  ];
  var best = double.negativeInfinity;
  var bestPlan = TurnPlan.empty;
  for (final (doctrine, center) in choices) {
    for (final construction in constructions) {
      final plan = TurnPlan(
        construction: construction,
        doctrineId: doctrine,
        compactCenter: center,
      );
      final value = _routeScore(TurnResolver.forecast(state, plan).projection!);
      if (value > best) {
        best = value;
        bestPlan = plan;
      }
    }
  }
  return bestPlan;
}

/// Residents up to the goal, small credit for surplus, and a heavier penalty
/// for a deficit in the next turn.
double _routeScore(TurnProjection projection) {
  final outlook = projection.outlook;
  var score =
      min(
        projection.nextState.city.residents,
        TurnGameContent.scenario.goalResidents,
      ) /
      1000;
  for (final balance in [
    outlook.waterBalance,
    outlook.foodBalance,
    outlook.equipmentBalance,
    outlook.powerBalance,
  ]) {
    score += balance < 0 ? balance / 1000 * 3 : min(balance, 4000) / 1000 * .3;
  }
  return score;
}

Map<String, dynamic> _routeReport(List<_RouteResult> routes) => {
  for (final policy in const ['random', 'greedy'])
    policy: () {
      final rows = routes.where((r) => r.policy == policy).toList();
      final reached = rows.where((r) => r.goalTurn != null).toList();
      final turns = [for (final r in reached) r.goalTurn!.toDouble()];
      double part(int count) => _round(count / rows.length, 3);
      return {
        'routes': rows.length,
        'goalRate': part(reached.length),
        'endsMeetingGoalRate': part(
          rows.where((r) => r.endsMeetingGoal).length,
        ),
        if (turns.isNotEmpty)
          'firstGoalTurn': {
            'min': turns.reduce(min),
            'median': _median(turns),
            'max': turns.reduce(max),
          },
        'finalResidents': {
          for (final q in const [.1, .5, .9])
            'p${(q * 100).round()}': _quantile(
              rows.map((r) => r.residents.toDouble()),
              q,
            ).round(),
        },
        'mostResidents': rows.map((r) => r.bestResidents).reduce(max),
        if (reached.isNotEmpty)
          'example': {
            'districts': reached.first.districts,
            'doctrines': reached.first.doctrines,
            'goalTurn': reached.first.goalTurn,
          },
      };
    }(),
};
