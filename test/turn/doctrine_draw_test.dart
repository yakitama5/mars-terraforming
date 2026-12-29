import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/turn/doctrine_draw.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';

import 'turn_test_support.dart';

List<DoctrineId> draw(
  int turn, [
  List<DoctrineId> owned = const [],
  String seed = 'test-seed',
]) => DoctrineDraw.candidates(
  seed: seed,
  scenarioId: 'mars_city_m1',
  turn: turn,
  owned: owned,
);

void main() {
  // Expected values were computed with Python hashlib, not with this code.
  test('the digest is fixed for a seed, scenario, turn and doctrine', () {
    expect(
      DoctrineDraw.digest(
        seed: 'test-seed',
        scenarioId: 'mars_city_m1',
        turn: 25,
        id: DoctrineId.corridor,
      ),
      '17278cb30b51b9772c588a8053226739abdd66a3da4256a170814774381ff02b',
    );
  });

  test('candidates are the three smallest digests', () {
    expect(draw(25), const [
      DoctrineId.corridor,
      DoctrineId.greenBelt,
      DoctrineId.pipeline,
    ]);
    expect(draw(29), const [
      DoctrineId.greenBelt,
      DoctrineId.pipeline,
      DoctrineId.zoning,
    ]);
    expect(draw(25), draw(25));
  });

  test('owned doctrines are skipped and the next digest moves up', () {
    expect(draw(29, [DoctrineId.greenBelt]), const [
      DoctrineId.pipeline,
      DoctrineId.zoning,
      DoctrineId.compactCore,
    ]);
    expect(draw(33, [DoctrineId.compactCore, DoctrineId.geoFit]), const [
      DoctrineId.corridor,
      DoctrineId.pipeline,
      DoctrineId.zoning,
    ]);
  });

  test('only the scenario turns offer doctrines', () {
    for (var turn = 24; turn <= 41; turn++) {
      expect(draw(turn), hasLength([25, 29, 33].contains(turn) ? 3 : 0));
    }
  });

  test('different seeds can offer different doctrines', () {
    final offers = {
      for (var i = 0; i < 20; i++) draw(25, const [], 'seed-$i').join(),
    };
    expect(offers.length, greaterThan(5));
  });

  test('a reloaded state keeps its candidates', () {
    final state = playRoute(4);
    expect(state.turn, 29);
    final reloaded = TurnGameState.fromJson(jsonCopy(state.toJson()));
    expect(
      TurnResolver.doctrineCandidates(reloaded),
      TurnResolver.doctrineCandidates(state),
    );
    expect(
      TurnResolver.doctrineCandidates(state),
      isNot(contains(DoctrineId.greenBelt)),
    );
  });
}
