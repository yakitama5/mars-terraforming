import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:ui';

import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/application/turn/turn_game_controller.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/save_repository.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';
import 'package:mars_terraforming/infrastructure/file_save_store.dart';

import 'turn_test_support.dart';

const saved = TurnCommandResult.saved;

String snapshot(TurnGameController controller) =>
    jsonEncode(controller.state!.toJson());

Future<TurnGameController> open(
  SaveRepository repository, {
  DateTime Function()? now,
}) async {
  final controller = TurnGameController(repository, now: now);
  await controller.initialize();
  return controller;
}

/// Plans and confirms the recorded turn the controller currently stands on.
Future<void> playTurn(TurnGameController controller) async {
  final turn = controller.state!.turn;
  final plan = recordedRoute[turn - 25];
  expect(await controller.updatePlan(expectedTurn: turn, plan: plan), saved);
  expect(await controller.confirmTurn(expectedTurn: turn), saved);
}

void main() {
  final binding = TestWidgetsFlutterBinding.ensureInitialized();
  late Directory directory;
  setUp(() async {
    directory = await Directory.systemTemp.createTemp('mars_turn_test_');
  });
  tearDown(() => directory.delete(recursive: true));
  FileSaveStore store() => FileSaveStore(directory, slot: 'turn_p1_normal');
  File file(String name) => File('${directory.path}/turn_p1_normal$name.json');
  MemoryRepository memory([int turns = 0]) =>
      MemoryRepository(playRoute(turns).toJson());

  group('starting', () {
    test('a new world is published only after its first save', () async {
      final repository = MemoryRepository()..gate = Completer();
      final controller = TurnGameController(repository);
      final starting = controller.initialize();
      await pumpEventQueue();
      expect(controller.state, isNull);
      expect(controller.busy, isTrue);
      repository.gate!.complete();
      await starting;
      expect(controller.state!.turn, 25);
      expect(repository.data, controller.state!.toJson());
      expect(repository.saves, 1);
    });

    test('a failed first save can be retried with the same world', () async {
      var clock = DateTime.utc(2026, 12, 25);
      final repository = MemoryRepository()..failure = StateError('full');
      final controller = await open(
        repository,
        now: () => clock = clock.add(const Duration(days: 1)),
      );
      expect(controller.state, isNull);
      expect(controller.error, isStateError);
      final firstClock = clock;
      repository.failure = null;
      await controller.initialize();
      expect(controller.error, isNull);
      expect(controller.state, isNotNull);
      expect(clock, firstClock);
    });

    test('opening existing data never writes', () async {
      final repository = memory(3);
      final before = jsonEncode(repository.data);
      final controller = await open(repository);
      expect(snapshot(controller), before);
      expect(repository.saves, 0);
      await controller.initialize();
      expect(repository.saves, 0);
    });

    test('invalid data stops without replacing it', () async {
      final repository = MemoryRepository(playRoute(3).toJson());
      (repository.data!['city'] as Map)['residents'] = -1;
      final before = jsonEncode(repository.data);
      final controller = await open(repository);
      expect(controller.state, isNull);
      expect(controller.error, isFormatException);
      expect(
        await controller.confirmTurn(expectedTurn: 28),
        TurnCommandResult.rejected,
      );
      expect(jsonEncode(repository.data), before);
      expect(repository.saves, 0);
    });
  });

  test('continuous play equals reopening the app at every step', () async {
    final whole = await open(memory());
    final repository = store();
    await repository.save(newWorld().toJson());
    for (var i = 0; i < 16; i++) {
      final turn = 25 + i;
      await playTurn(whole);
      expect(await whole.acknowledgeReport(reportTurn: turn), saved);

      expect(
        await (await open(store()))
            .updatePlan(expectedTurn: turn, plan: recordedRoute[i]),
        saved,
      );
      expect(
        await (await open(store())).confirmTurn(expectedTurn: turn),
        saved,
      );
      expect(
        await (await open(store())).acknowledgeReport(reportTurn: turn),
        saved,
      );
      expect(snapshot(await open(store())), snapshot(whole));
    }
    expect(whole.state!.isEnded, isTrue);
    expect(whole.state!.goalFirstMetTurn, 32);
    expect(
      await whole.confirmTurn(expectedTurn: 41),
      TurnCommandResult.rejected,
    );
  });

  group('restarting the app', () {
    test('keeps a construction being planned', () async {
      final controller = await open(store(), now: () => DateTime.utc(2026));
      final plan = build(2, residence);
      await controller.updatePlan(expectedTurn: 25, plan: plan);
      final reopened = await open(store());
      expect(reopened.state!.plan, plan);
      expect(reopened.state!.turn, 25);
    });

    test('keeps a doctrine being chosen, and it can still change', () async {
      await store().save(newWorld().toJson());
      final controller = await open(store());
      final candidates = TurnResolver.doctrineCandidates(controller.state!);
      await controller.updatePlan(
        expectedTurn: 25,
        plan: TurnPlan(doctrineId: candidates.first),
      );
      final reopened = await open(store());
      expect(reopened.state!.plan.doctrineId, candidates.first);
      expect(TurnResolver.doctrineCandidates(reopened.state!), candidates);
      expect(
        await reopened.updatePlan(
          expectedTurn: 25,
          plan: TurnPlan(doctrineId: candidates.last),
        ),
        saved,
      );
      expect(reopened.state!.city.doctrines, isEmpty);
    });

    test('after the save but before the screen shows one turn', () async {
      await store().save(
        newWorld().copyWith(plan: recordedRoute.first).toJson(),
      );
      final dying = _DiesAfterSaving(store());
      final controller = await open(dying);
      unawaited(controller.confirmTurn(expectedTurn: 25));
      await dying.stored.future;
      // The turn is on disk, but this process never got to show it.
      expect(controller.state!.turn, 25);

      final reopened = await open(store());
      expect(reopened.state!.turn, 26);
      expect(
        await reopened.confirmTurn(expectedTurn: 25),
        TurnCommandResult.staleTurn,
      );
      expect(snapshot(reopened), jsonEncode(playRoute(1).toJson()));
    });

    test('keeps an unread report unread', () async {
      await store().save(newWorld().toJson());
      await playTurn(await open(store()));
      final reopened = await open(store());
      expect(reopened.state!.reportAcknowledged, isFalse);
      expect(reopened.state!.report!.turn, 25);
      await reopened.acknowledgeReport(reportTurn: 25);
      expect((await open(store())).state!.reportAcknowledged, isTrue);
    });
  });

  group('double application', () {
    test('two simultaneous confirmations advance one turn', () async {
      final repository = memory();
      final controller = await open(repository);
      await controller.updatePlan(expectedTurn: 25, plan: recordedRoute.first);
      final results = await Future.wait([
        controller.confirmTurn(expectedTurn: 25),
        controller.confirmTurn(expectedTurn: 25),
      ]);
      expect(results, [saved, TurnCommandResult.busy]);
      expect(controller.state!.turn, 26);
      expect(repository.saves, 2);
    });

    test('a resent old number changes and saves nothing', () async {
      final repository = memory(2);
      final controller = await open(repository);
      final before = snapshot(controller);
      for (final turn in [25, 26, 28]) {
        expect(
          await controller.confirmTurn(expectedTurn: turn),
          TurnCommandResult.staleTurn,
        );
        expect(
          await controller.updatePlan(
            expectedTurn: turn,
            plan: build(2, residence),
          ),
          TurnCommandResult.staleTurn,
        );
      }
      expect(snapshot(controller), before);
      expect(repository.saves, 0);
    });

    test('repeated acknowledgements write once', () async {
      final repository = memory(2);
      final controller = await open(repository);
      final results = await Future.wait([
        controller.acknowledgeReport(reportTurn: 26),
        controller.acknowledgeReport(reportTurn: 26),
      ]);
      expect(results, [saved, TurnCommandResult.busy]);
      expect(await controller.acknowledgeReport(reportTurn: 26), saved);
      expect(
        await controller.acknowledgeReport(reportTurn: 25),
        TurnCommandResult.staleTurn,
      );
      expect(repository.saves, 1);
    });

    test('nothing is published while saving', () async {
      final repository = memory(1);
      final controller = await open(repository);
      final before = snapshot(controller);
      repository.gate = Completer();
      final confirming = controller.confirmTurn(expectedTurn: 26);
      await pumpEventQueue();
      expect(controller.busy, isTrue);
      expect(snapshot(controller), before);
      expect(
        await controller.updatePlan(expectedTurn: 26, plan: TurnPlan.empty),
        TurnCommandResult.busy,
      );
      repository.gate!.complete();
      expect(await confirming, saved);
      expect(controller.busy, isFalse);
      expect(controller.state!.turn, 27);
    });
  });

  test(
    'impossible plans keep the stored plan and drafts are allowed',
    () async {
      final repository = memory();
      final controller = await open(repository);
      await controller.updatePlan(expectedTurn: 25, plan: build(2, residence));
      expect(
        await controller.updatePlan(expectedTurn: 25, plan: build(2, iceMine)),
        TurnCommandResult.rejected,
      );
      expect(controller.state!.plan, build(2, residence));
      // The doctrine is still missing.
      expect(
        await controller.confirmTurn(expectedTurn: 25),
        TurnCommandResult.rejected,
      );
      // Repeating the same plan needs no write.
      await controller.updatePlan(expectedTurn: 25, plan: build(2, residence));
      expect(repository.saves, 1);
    },
  );

  group('a failed save', () {
    for (final (name, turns, command)
        in <
          (String, int, Future<TurnCommandResult> Function(TurnGameController))
        >[
          (
            'plan',
            1,
            (c) => c.updatePlan(expectedTurn: 26, plan: build(2, residence)),
          ),
          ('confirmation', 1, (c) => c.confirmTurn(expectedTurn: 26)),
          ('acknowledgement', 1, (c) => c.acknowledgeReport(reportTurn: 25)),
          ('opening', 0, (c) => c.finishOpening()),
        ]) {
      test('of a $name keeps the old state and a retry succeeds', () async {
        final expected = await open(memory(turns));
        expect(await command(expected), saved);

        final repository = memory(turns);
        final controller = await open(repository);
        final before = snapshot(controller);
        repository.failure = const FileSystemException('full');
        expect(await command(controller), TurnCommandResult.saveFailed);
        expect(snapshot(controller), before);
        expect(jsonEncode(repository.data), before);
        expect(controller.error, isA<FileSystemException>());
        repository.failure = null;
        expect(await command(controller), saved);
        expect(controller.error, isNull);
        expect(snapshot(controller), snapshot(expected));
        expect(jsonEncode(repository.data), snapshot(expected));
      });
    }

    test('from a conflict stops every further command', () async {
      final repository = memory(1);
      final controller = await open(repository);
      final before = snapshot(controller);
      repository.failure = const SaveConflictException('other tab');
      expect(
        await controller.confirmTurn(expectedTurn: 26),
        TurnCommandResult.conflict,
      );
      repository.failure = null;
      expect(
        await controller.confirmTurn(expectedTurn: 26),
        TurnCommandResult.conflict,
      );
      expect(await controller.finishOpening(), TurnCommandResult.conflict);
      expect(controller.hasConflict, isTrue);
      expect(snapshot(controller), before);
      expect(repository.saves, 0);
    });
  });

  group('abnormal termination', () {
    /// Turn 27 with its plan stored, then turn 28 confirmed.
    Future<String> confirmed() async {
      await store().save(playRoute(2).toJson());
      final controller = await open(store());
      await playTurn(controller);
      return snapshot(controller);
    }

    test('before the save leaves the planned turn', () async {
      await store().save(
        playRoute(2).copyWith(plan: recordedRoute[2]).toJson(),
      );
      final reopened = await open(store());
      expect(reopened.state!.turn, 27);
      expect(await reopened.confirmTurn(expectedTurn: 27), saved);
      expect(snapshot(reopened), jsonEncode(playRoute(3).toJson()));
    });

    test('with only a pending first file starts a new world', () async {
      await store().save(playRoute(2).toJson());
      await file('').rename(file('.pending').path);
      final controller = await open(store());
      expect(controller.state!.turn, 25);
    });

    test('with a newer pending file keeps the committed turn', () async {
      final after = await confirmed();
      await file('').rename(file('.pending').path);
      await file('.previous').rename(file('').path);
      final reopened = await open(store());
      expect(reopened.state!.turn, 27);
      expect(reopened.recovered, isFalse);
      expect(await reopened.confirmTurn(expectedTurn: 27), saved);
      expect(snapshot(reopened), after);
    });

    test('with only the previous generation recovers and repeats', () async {
      final after = await confirmed();
      await file('').delete();
      final reopened = await open(store());
      expect(reopened.recovered, isTrue);
      expect(reopened.state!.turn, 27);
      expect(reopened.state!.plan, recordedRoute[2]);
      expect(await reopened.confirmTurn(expectedTurn: 27), saved);
      expect(snapshot(reopened), after);
    });

    test('after the save shows the turn and its report together', () async {
      final after = await confirmed();
      final reopened = await open(store());
      expect(snapshot(reopened), after);
      expect(reopened.state!.report!.turn, 27);
    });
  });

  test('clock changes and suspension neither advance nor save', () async {
    var clock = DateTime.utc(2026, 12, 25);
    final repository = memory(3);
    final controller = await open(repository, now: () => clock);
    final before = snapshot(controller);
    var notified = 0;
    controller.addListener(() => notified++);
    for (final change in const [Duration(days: 365), Duration(days: -730)]) {
      clock = clock.add(change);
      for (final lifecycle in const [
        AppLifecycleState.inactive,
        AppLifecycleState.hidden,
        AppLifecycleState.paused,
        AppLifecycleState.hidden,
        AppLifecycleState.inactive,
        AppLifecycleState.resumed,
      ]) {
        binding.handleAppLifecycleStateChanged(lifecycle);
      }
      await pumpEventQueue();
      expect(snapshot(controller), before);
      final reopened = await open(repository, now: () => clock);
      expect(snapshot(reopened), before);
    }
    expect(notified, 0);
    expect(repository.saves, 0);
    // The same order gives the same turn whatever the clock says.
    await playTurn(controller);
    expect(snapshot(controller), jsonEncode(playRoute(4).toJson()));
  });

  test('no periodic timer keeps running', () async {
    var timers = 0;
    await runZoned(
      () async {
        final controller = await open(memory());
        await playTurn(controller);
      },
      zoneSpecification: ZoneSpecification(
        createPeriodicTimer: (self, parent, zone, period, callback) {
          timers++;
          return parent.createPeriodicTimer(zone, period, callback);
        },
      ),
    );
    expect(timers, 0);
  });

  group('starting over', () {
    test('needs the current world and makes a different one', () async {
      final clock = DateTime.utc(2026, 12, 25);
      final repository = MemoryRepository();
      final controller = await open(repository, now: () => clock);
      await controller.finishOpening();
      final first = controller.state!;
      expect(
        await controller.restart(expectedWorldId: 'other'),
        TurnCommandResult.staleTurn,
      );
      expect(controller.state, same(first));
      // The clock has not moved, yet the worlds must differ.
      expect(await controller.restart(expectedWorldId: first.worldId), saved);
      final second = controller.state!;
      expect(second.worldId, isNot(first.worldId));
      expect(second.seed, isNot(first.seed));
      expect(second.turn, TurnGameContent.scenario.firstTurn);
      expect(second.openingSeen, isTrue);
      expect(
        await controller.restart(expectedWorldId: first.worldId),
        TurnCommandResult.staleTurn,
      );
    });

    test('is not lost progress when its save fails', () async {
      final repository = memory(5);
      final controller = await open(repository);
      final before = snapshot(controller);
      repository.failure = StateError('full');
      expect(
        await controller.restart(expectedWorldId: 'world'),
        TurnCommandResult.saveFailed,
      );
      expect(snapshot(controller), before);
    });
  });

  test('disposal during a save does not notify afterwards', () async {
    final repository = memory(1)..gate = Completer();
    final controller = await open(repository);
    final confirming = controller.confirmTurn(expectedTurn: 26);
    controller.dispose();
    repository.gate!.complete();
    expect(await confirming, saved);
    expect(TurnGameState.fromJson(repository.data!).turn, 27);
  });
}

/// Commits to the real store, then never returns, like a killed process.
class _DiesAfterSaving implements SaveRepository {
  _DiesAfterSaving(this.store);
  final SaveRepository store;
  final stored = Completer<void>();

  @override
  Future<SaveLoadResult> load() => store.load();

  @override
  Future<void> save(Map<String, dynamic> snapshot) async {
    await store.save(snapshot);
    stored.complete();
    await Completer<void>().future;
  }
}
