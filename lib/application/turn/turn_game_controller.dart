import 'package:flutter/foundation.dart';

import '../../domain/save_repository.dart';
import '../../domain/turn/turn_resolver.dart';

enum TurnCommandResult {
  /// The requested state is durable and visible.
  saved,

  /// Another command is being saved; nothing was accepted.
  busy,

  /// The command was made for another turn, report or world.
  staleTurn,

  /// The rules refuse it, or no world is loaded.
  rejected,

  /// Nothing changed; repeating the same command is safe.
  saveFailed,

  /// Another owner changed the slot. The world must be loaded again.
  conflict,
}

/// Publishes a turn only after its whole snapshot is stored. There is no timer:
/// the clock is read solely to name a new world.
class TurnGameController extends ChangeNotifier {
  TurnGameController(this.repository, {DateTime Function()? now})
    : now = now ?? DateTime.now;

  final SaveRepository repository;
  final DateTime Function() now;

  /// The last durable world; null before loading and after a fatal problem.
  TurnGameState? get state => _state;
  TurnGameState? _state;

  /// An unpublished new world, kept so a retry stores the very same one.
  TurnGameState? _unsavedInitial;
  bool get busy => _busy;
  bool _busy = false;
  bool get hasConflict => _hasConflict;
  bool _hasConflict = false;

  /// Whether an older generation was used because the latest was damaged.
  bool get recovered => _recovered;
  bool _recovered = false;
  Object? get error => _error;
  Object? _error;
  bool _disposed = false;

  Future<void> initialize() async {
    if (_disposed || _busy || _hasConflict || _state != null) return;
    _busy = true;
    _error = null;
    _emit();
    try {
      final loaded = await repository.load();
      final TurnGameState candidate;
      if (loaded.data case final data?) {
        // Existing data is never rewritten merely by opening it.
        candidate = TurnGameState.fromJson(data);
      } else {
        candidate = _unsavedInitial ??= _newWorld();
        await repository.save(candidate.toJson());
      }
      _recovered = loaded.recovered;
      _unsavedInitial = null;
      _state = candidate;
    } catch (exception) {
      _hasConflict = exception is SaveConflictException;
      _error = exception;
    } finally {
      _busy = false;
      _emit();
    }
  }

  /// Unfinished doctrine choices are stored as a draft; impossible orders are
  /// rejected without touching the stored plan.
  Future<TurnCommandResult> updatePlan({
    required int expectedTurn,
    required TurnPlan plan,
  }) => _command((current) {
    if (current.turn != expectedTurn) {
      return (TurnCommandResult.staleTurn, null);
    }
    final issue = TurnResolver.validate(current, plan);
    if (issue != null && !issue.isIncomplete) {
      return (TurnCommandResult.rejected, null);
    }
    if (plan == current.plan) return (TurnCommandResult.saved, null);
    return (TurnCommandResult.saved, current.copyWith(plan: plan));
  });

  /// The new turn and its report are one snapshot, so neither exists alone.
  Future<TurnCommandResult> confirmTurn({required int expectedTurn}) =>
      _command((current) {
        if (current.turn != expectedTurn) {
          return (TurnCommandResult.staleTurn, null);
        }
        if (TurnResolver.validate(current, current.plan) != null) {
          return (TurnCommandResult.rejected, null);
        }
        return (TurnCommandResult.saved, TurnResolver.resolve(current).state);
      });

  Future<TurnCommandResult> acknowledgeReport({required int reportTurn}) =>
      _command((current) {
        if (current.report?.turn != reportTurn) {
          return (TurnCommandResult.staleTurn, null);
        }
        if (current.reportAcknowledged) return (TurnCommandResult.saved, null);
        return (
          TurnCommandResult.saved,
          current.copyWith(reportAcknowledged: true),
        );
      });

  Future<TurnCommandResult> finishOpening() => _command(
    (current) => (
      TurnCommandResult.saved,
      current.openingSeen ? null : current.copyWith(openingSeen: true),
    ),
  );

  /// Replaces only this slot's world. The introduction is not repeated.
  Future<TurnCommandResult> restart({required String expectedWorldId}) =>
      _command((current) {
        if (current.worldId != expectedWorldId) {
          return (TurnCommandResult.staleTurn, null);
        }
        return (TurnCommandResult.saved, _newWorld(previous: current));
      });

  /// [decide] returns the result and, if something must be stored, the next
  /// state. A null state means there is nothing new to write.
  Future<TurnCommandResult> _command(
    (TurnCommandResult, TurnGameState?) Function(TurnGameState current) decide,
  ) async {
    if (_hasConflict) return TurnCommandResult.conflict;
    if (_busy) return TurnCommandResult.busy;
    final current = _state;
    if (_disposed || current == null) return TurnCommandResult.rejected;
    final (result, candidate) = decide(current);
    if (candidate == null) return result;
    _busy = true;
    _error = null;
    _emit();
    try {
      await repository.save(candidate.toJson());
      _state = candidate;
      return result;
    } on SaveConflictException catch (exception) {
      _hasConflict = true;
      _error = exception;
      return TurnCommandResult.conflict;
    } catch (exception) {
      _error = exception;
      return TurnCommandResult.saveFailed;
    } finally {
      _busy = false;
      _emit();
    }
  }

  TurnGameState _newWorld({TurnGameState? previous}) {
    var stamp = now().toUtc().microsecondsSinceEpoch;
    // A stopped or rewound clock must still produce a different world.
    while ('turn-$stamp' == previous?.worldId) {
      stamp++;
    }
    return TurnGameState.initial(
      worldId: 'turn-$stamp',
      seed: 'seed-$stamp',
      openingSeen: previous?.openingSeen ?? false,
    );
  }

  void _emit() {
    if (!_disposed) notifyListeners();
  }

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }
}
