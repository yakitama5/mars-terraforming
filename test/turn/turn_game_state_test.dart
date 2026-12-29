import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';

import 'turn_test_support.dart';

void main() {
  test('a new world has the documented stored form', () {
    final json = newWorld().toJson();
    expect(json, {
      'gameMode': 'turn',
      'turnSchemaVersion': 1,
      'rulesVersion': 'turn-p1-1',
      'worldId': 'world',
      'seed': 'test-seed',
      'scenarioId': 'mars_city_m1',
      'scenarioVersion': 1,
      'turn': 25,
      'openingSeen': false,
      'goalFirstMetTurn': null,
      'city': {
        'cityId': 'mars_arcadia',
        'districts': [
          {'plotIndex': 7, 'type': 'residence'},
          {'plotIndex': 8, 'type': 'workshop'},
          {'plotIndex': 9, 'type': 'powerPlant'},
          {'plotIndex': 12, 'type': 'iceMine'},
          {'plotIndex': 13, 'type': 'greenhouse'},
        ],
        'stocks': {'water': 4400, 'food': 2560, 'equipment': 4800},
        'residents': 3200,
        'doctrines': <Object>[],
      },
      'plan': {'construction': null, 'doctrineId': null, 'compactCenter': null},
      'report': null,
      'reportAcknowledged': true,
    });
    expect(json, isNot(contains('schemaVersion')));
    expect(json, isNot(contains('contentVersion')));
  });

  test('every turn of a full game round-trips, with and without a plan', () {
    for (var turns = 0; turns <= 16; turns++) {
      final state = playRoute(turns);
      expect(
        TurnGameState.fromJson(jsonCopy(state.toJson())).toJson(),
        state.toJson(),
      );
      if (turns < 16) {
        final planned = state.copyWith(plan: recordedRoute[turns]).toJson();
        expect(TurnGameState.fromJson(jsonCopy(planned)).toJson(), planned);
      }
    }
  });

  test('an unfinished doctrine choice is a valid stored draft', () {
    final draft = newWorld().copyWith(plan: build(2, residence));
    expect(TurnGameState.fromJson(jsonCopy(draft.toJson())).plan, draft.plan);
  });

  test('the maximum number of districts loads, one more does not', () {
    final json = jsonCopy(playRoute(11).toJson());
    final districts = (json['city'] as Map)['districts'] as List;
    expect(districts, hasLength(15));
    expect(() => TurnGameState.fromJson(json), returnsNormally);
    districts.add({'plotIndex': 2, 'type': 'residence'});
    expect(() => TurnGameState.fromJson(json), throwsFormatException);
  });

  group('rejects', () {
    void rejects(
      String name,
      void Function(Map<String, dynamic> json) edit, {
      int turns = 6,
    }) => test(name, () {
      final json = jsonCopy(playRoute(turns).toJson());
      expect(() => TurnGameState.fromJson(jsonCopy(json)), returnsNormally);
      edit(json);
      expect(() => TurnGameState.fromJson(json), throwsFormatException);
    });
    Map<String, dynamic> city(Map<String, dynamic> json) =>
        json['city'] as Map<String, dynamic>;
    Map<String, dynamic> firstDistrict(Map<String, dynamic> json) =>
        (city(json)['districts'] as List).first as Map<String, dynamic>;
    List<dynamic> doctrines(Map<String, dynamic> json) =>
        city(json)['doctrines'] as List;
    Map<String, dynamic> report(Map<String, dynamic> json) =>
        json['report'] as Map<String, dynamic>;

    for (final (key, value) in const [
      ('gameMode', 'realtime'),
      ('gameMode', null),
      ('turnSchemaVersion', 2),
      ('rulesVersion', 'turn-p1-2'),
      ('scenarioId', 'other'),
      ('scenarioVersion', 2),
      ('turn', 24),
      ('turn', 42),
      ('turn', '31'),
      ('worldId', ''),
      ('seed', null),
      ('openingSeen', null),
      ('reportAcknowledged', 1),
      ('goalFirstMetTurn', 31),
      ('goalFirstMetTurn', 24),
      ('goalFirstMetTurn', 30),
      ('city', null),
      ('plan', null),
      ('report', null),
    ]) {
      rejects('$key = $value', (json) => json[key] = value);
    }
    rejects('another city', (json) => city(json)['cityId'] = 'mars_hellas');
    rejects('a plot off the map', (j) => firstDistrict(j)['plotIndex'] = 25);
    rejects('an unknown type', (json) => firstDistrict(json)['type'] = 'solar');
    rejects(
      'a duplicated plot',
      (json) => firstDistrict(json)['plotIndex'] = 7,
    );
    rejects('ice mining on plain land', (json) {
      final plain = (city(json)['districts'] as List).firstWhere(
        (d) => (d as Map)['plotIndex'] == 7,
      );
      (plain as Map)['type'] = 'iceMine';
    });
    rejects('negative stocks', (j) => (city(j)['stocks'] as Map)['water'] = -1);
    rejects('fractional residents', (json) => city(json)['residents'] = 1.5);
    rejects('an absurd amount', (json) => city(json)['residents'] = 1 << 40);
    rejects('a duplicated doctrine', (json) {
      final owned = doctrines(json);
      owned[1] = {...owned[0] as Map<String, dynamic>, 'acquiredTurn': 29};
    });
    rejects('a missing doctrine', (json) => doctrines(json).removeLast());
    rejects(
      'a doctrine from another turn',
      (json) => (doctrines(json)[0] as Map)['acquiredTurn'] = 26,
    );
    rejects(
      'a compact core without a center',
      (json) => (doctrines(json)[1] as Map).remove('centerPlot'),
    );
    rejects(
      'a center on another doctrine',
      (json) => (doctrines(json)[0] as Map)['centerPlot'] = 3,
    );
    rejects('an impossible plan', (json) {
      (json['plan'] as Map)['construction'] = {
        'plotIndex': 2,
        'type': 'iceMine',
      };
    });
    rejects(
      'a doctrine plan on an ordinary turn',
      (json) => (json['plan'] as Map)['doctrineId'] = 'zoning',
    );
    rejects('a report of another turn', (json) => report(json)['turn'] = 29);
    rejects(
      'a report that disagrees with the city',
      (json) =>
          ((report(json)['ledger'] as Map)['stocksAfter'] as Map)['food'] = 1,
    );
    rejects(
      'a report of a building that is not there',
      (json) => ((report(json)['plan'] as Map)['construction'] as Map)['type'] =
          'residence',
    );
    rejects(
      'a rate above 100%',
      (json) => (report(json)['ledger'] as Map)['workerRatePpm'] = 1000001,
    );
    rejects(
      'a reached goal without its first turn',
      (json) => json['goalFirstMetTurn'] = null,
      turns: 8,
    );
    rejects('a plan after the end', (json) {
      (json['plan'] as Map)['construction'] = {
        'plotIndex': 7,
        'type': 'workshop',
      };
    }, turns: 16);
  });

  test('the original game content version is untouched', () {
    expect(GameContent.version, 'district-11');
  });
}
