import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/application/game_controller.dart';
import 'package:mars_terraforming/application/turn/turn_game_controller.dart';
import 'package:mars_terraforming/application/turn/turn_save_slot.dart';
import 'package:mars_terraforming/domain/game_state.dart';
import 'package:mars_terraforming/domain/save_repository.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';
import 'package:mars_terraforming/infrastructure/file_save_store.dart';
import 'package:mars_terraforming/infrastructure/key_value_save_store.dart';

import 'turn_test_support.dart';

const oldSlots = ['normal', 'development'];
final turnSlots = [
  for (final development in [false, true])
    turnSaveSlot(development: development),
];

/// Starts, plays and restarts a turn-based game, then damages its slot.
Future<void> exercise(
  SaveRepository Function(String slot) open,
  void Function(String slot) corrupt,
  void Function() expectOldSlotsUntouched,
) async {
  for (final slot in turnSlots) {
    final controller = TurnGameController(open(slot));
    await controller.initialize();
    expect(controller.state, isNotNull);
    expectOldSlotsUntouched();

    final doctrine = TurnResolver.doctrineCandidates(controller.state!)
        .firstWhere((id) => id.name != 'compactCore');
    expect(
      await controller.updatePlan(
        expectedTurn: 25,
        plan: build(2, residence, doctrine: doctrine),
      ),
      TurnCommandResult.saved,
    );
    for (var turn = 25; turn < 29; turn++) {
      expect(
        await controller.confirmTurn(expectedTurn: turn),
        TurnCommandResult.saved,
      );
    }
    expectOldSlotsUntouched();

    expect(
      await controller.restart(expectedWorldId: controller.state!.worldId),
      TurnCommandResult.saved,
    );
    expectOldSlotsUntouched();

    corrupt(slot);
    final stopped = TurnGameController(open(slot));
    await stopped.initialize();
    expect(stopped.state, isNull);
    expect(stopped.error, isNotNull);
    expectOldSlotsUntouched();
  }
}

Map<String, dynamic> oldWorld(int day) =>
    GameState.initial(DateTime.utc(2026, 10, day)).toJson();

void main() {
  test('the entrypoint opens only the turn-based slots', () {
    expect(turnSlots, ['turn_p1_normal', 'turn_p1_development']);
    expect(turnSlots.toSet().intersection(oldSlots.toSet()), isEmpty);
    // The entrypoint starts the engine, so its wiring is read as source: one
    // repository, whose slot comes from the shared function tested here.
    final source = File('lib/main_turn.dart').readAsStringSync();
    expect('createSaveRepository('.allMatches(source), hasLength(1));
    expect(RegExp(r'\bslot:').allMatches(source), hasLength(1));
    expect(
      source,
      matches(
        r'createSaveRepository\(\s*'
        r'slot: turnSaveSlot\(development: development\),?\s*\)',
      ),
    );
    expect(
      source,
      contains("const development = bool.fromEnvironment('DEV_TOOLS');"),
    );
  });

  test('files of the original game stay byte-identical', () async {
    final directory = await Directory.systemTemp.createTemp('mars_isolation_');
    addTearDown(() => directory.delete(recursive: true));
    final before = <String, List<int>>{};
    for (final slot in oldSlots) {
      final store = FileSaveStore(directory, slot: slot);
      await store.save(oldWorld(1));
      await store.save(oldWorld(2));
      for (final name in ['$slot.json', '$slot.previous.json']) {
        before[name] = File('${directory.path}/$name').readAsBytesSync();
      }
    }
    expect(before, hasLength(4));

    await exercise(
      (slot) => FileSaveStore(directory, slot: slot),
      (slot) {
        for (final suffix in ['', '.previous']) {
          File('${directory.path}/$slot$suffix.json')
              .writeAsStringSync('damaged');
        }
      },
      () {
        for (final MapEntry(key: name, value: bytes) in before.entries) {
          expect(File('${directory.path}/$name').readAsBytesSync(), bytes);
        }
      },
    );
    // Nothing but the four slots exists.
    expect(directory.listSync().map((f) => f.uri.pathSegments.last).toSet(), {
      for (final slot in [...oldSlots, ...turnSlots]) ...[
        '$slot.json',
        '$slot.previous.json',
      ],
    });
  });

  // The browser adapter only supplies read/write/lock around this store.
  for (final namespace in ['', 'develop_']) {
    test('browser entries stay identical (namespace "$namespace")', () async {
      final values = <String, String>{};
      KeyValueSaveStore open(String slot) => KeyValueSaveStore(
        read: (key) => values[key],
        write: (key, value) => values[key] = value,
        slot: '$namespace$slot',
      );
      for (final slot in oldSlots) {
        final store = open(slot);
        await store.save(oldWorld(1));
        await store.save(oldWorld(2));
      }
      final before = {...values};
      expect(before, hasLength(2));
      await exercise(
        open,
        (slot) => values[open(slot).storageKey] = 'damaged',
        () {
          for (final MapEntry(:key, :value) in before.entries) {
            expect(values[key], value);
          }
        },
      );
      expect(values, hasLength(4));
    });
  }

  group('mutual refusal', () {
    test('turn-based data is refused by the original game', () async {
      for (final turns in [0, 5, 16]) {
        final repository = MemoryRepository(playRoute(turns).toJson());
        final before = jsonEncode(repository.data);
        expect(
          () => GameState.fromJson(jsonCopy(repository.data!)),
          throwsFormatException,
        );
        final controller = GameController(repository);
        addTearDown(controller.dispose);
        await controller.initialize(startTimer: false);
        await controller.save();
        expect(controller.engine, isNull);
        expect(controller.error, isNotNull);
        expect(repository.saves, 0);
        expect(jsonEncode(repository.data), before);
      }
    });

    test(
      'data of the original game is refused by the turn-based one',
      () async {
        final sources = {
          'current': oldWorld(1),
          for (final name in [
            'prototype_v1',
            'district_v2',
            'district_v3',
            'district_v4',
          ])
            name: jsonDecode(
              File('test/fixtures/$name.json').readAsStringSync(),
            ) as Map<String, dynamic>,
        };
        for (final MapEntry(key: name, value: data) in sources.entries) {
          final repository = MemoryRepository(data);
          final before = jsonEncode(data);
          final controller = TurnGameController(repository);
          await controller.initialize();
          expect(controller.state, isNull, reason: name);
          expect(controller.error, isFormatException, reason: name);
          expect(
            await controller.restart(expectedWorldId: '${data['worldId']}'),
            TurnCommandResult.rejected,
          );
          expect(repository.saves, 0);
          expect(jsonEncode(repository.data), before);
        }
      },
    );
  });
}
