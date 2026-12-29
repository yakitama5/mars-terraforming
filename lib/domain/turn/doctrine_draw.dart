import 'dart:convert';

import 'package:crypto/crypto.dart';

import '../game_content.dart';

/// Stateless draw: reopening the screen or the app cannot reroll candidates.
abstract final class DoctrineDraw {
  static String digest({
    required String seed,
    required String scenarioId,
    required int turn,
    required DoctrineId id,
  }) => sha256
      .convert(
        utf8.encode(
          '${TurnGameContent.rulesVersion}|$seed|$scenarioId|doctrine|$turn|${id.name}',
        ),
      )
      .toString();

  /// Empty outside the scenario's doctrine turns.
  static List<DoctrineId> candidates({
    required String seed,
    required String scenarioId,
    required int turn,
    required Iterable<DoctrineId> owned,
  }) {
    if (!TurnGameContent.scenario.doctrineTurns.contains(turn)) return const [];
    final taken = owned.toSet();
    final ranked = [
      for (final id in DoctrineId.values)
        if (!taken.contains(id))
          (
            id: id,
            key: digest(seed: seed, scenarioId: scenarioId, turn: turn, id: id),
          ),
    ]..sort((a, b) => a.key.compareTo(b.key));
    return List.unmodifiable(
      ranked
          .take(TurnGameContent.doctrineCandidateCount)
          .map((entry) => entry.id),
    );
  }
}
