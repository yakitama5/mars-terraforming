import 'dart:async';

import 'package:flutter_scene/scene.dart' as fs;
import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/rendering/city_game_models.dart';
import 'package:mars_terraforming/rendering/city_model_catalog.dart';

/// Completes each load by hand and records every call.
class _Assets {
  final pending = <String, Completer<fs.Node>>{};
  final loaded = <String>[], released = <String>[];
  int peak = 0;

  static String _id(String path) => path.split('/').last.split('.').first;

  Future<fs.Node> load(String path) {
    final id = _id(path);
    expect(path, CityModelCatalog.assetPath(id));
    loaded.add(id);
    final completer = pending[id] = Completer<fs.Node>();
    if (pending.length > peak) peak = pending.length;
    return completer.future;
  }

  void release(String path) => released.add(_id(path));

  Future<void> finish(String id) async {
    pending
        .remove(id)!
        .complete(fs.Node(name: id)..add(fs.Node(name: 'child')));
    await pumpEventQueue();
  }

  Future<void> fail(String id) async {
    pending.remove(id)!.completeError(StateError('missing $id'));
    await pumpEventQueue();
  }

  Future<void> finishAll() async {
    while (pending.isNotEmpty) {
      await finish(pending.keys.first);
    }
  }
}

void main() {
  late _Assets assets;
  late CityGameModels models;
  setUp(() {
    assets = _Assets();
    models = CityGameModels(loader: assets.load, releaser: assets.release);
  });
  tearDown(() => models.dispose());

  test('同時読み込みは4件までで、同じモデルは一度だけ読む', () async {
    final ids = {for (var i = 0; i < 11; i++) 'model$i'};
    models.requestAssets(ids);
    models.requestAssets(ids);
    expect(assets.loaded, hasLength(4));
    await assets.finishAll();
    models.requestAssets(ids);
    expect(assets.loaded, unorderedEquals(ids));
    expect(assets.peak, 4);
    expect(models.isIdle, isTrue);
  });

  test('複製は別の親に置け、原型を変えない', () async {
    expect(models.instantiate('a'), isNull);
    models.requestAssets({'a'});
    await assets.finishAll();
    final first = models.instantiate('a')!, second = models.instantiate('a')!;
    expect(first, isNot(same(second)));
    fs.Node().add(first);
    fs.Node().add(second);
    first.name = 'changed';
    expect(models.instantiate('a')!.name, 'a');
    expect(models.instantiate('a')!.children, hasLength(1));
    expect(assets.loaded, ['a']);
  });

  test('失敗しても例外を出さず、再試行を繰り返さない', () async {
    models.requestAssets({'missing'});
    await assets.fail('missing');
    expect(models.instantiate('missing'), isNull);
    expect(models.instantiateWithFallback(['missing', 'other']), isNull);
    for (var i = 0; i < 5; i++) {
      models.requestAssets({'missing'});
    }
    expect(assets.loaded, ['missing']);
    expect(assets.released, isEmpty);
  });

  test('同期的な例外も読み込み失敗として扱う', () async {
    final broken = CityGameModels(
      loader: (_) => throw StateError('broken'),
      releaser: assets.release,
    );
    broken.requestAssets({'a', 'b'});
    await pumpEventQueue();
    expect(broken.hasFailed('a') && broken.hasFailed('b'), isTrue);
    broken.dispose();
    expect(assets.released, isEmpty);
  });

  test('未生成の版は、読める版まで順に代替する', () async {
    models.requestAssets({'mars_hab_dome_v3'});
    await assets.fail('mars_hab_dome_v3');
    await assets.fail('mars_hab_dome_v2');
    await assets.finish('mars_hab_dome_v1');
    final found = models.instantiateFirst([
      'mars_hab_dome_v3',
      ...CityModelCatalog.fallbackAssetIds('mars_hab_dome_v3'),
    ]);
    expect(found!.assetId, 'mars_hab_dome_v1');
    // 代替として使用中の版は、元のモデルだけを残す指定でも解放しない。
    models.retainOnly({'mars_hab_dome_v3'});
    expect(assets.released, isEmpty);
    models.retainOnly(const {});
    expect(assets.released, ['mars_hab_dome_v1']);
  });

  test('完了通知をまとめ、失敗だけでは通知しない', () async {
    var notified = 0;
    models.addListener(() => notified++);
    models.requestAssets({for (var i = 0; i < 6; i++) 'model$i'});
    for (var i = 0; i < 3; i++) {
      await assets.finish('model$i');
    }
    expect(notified, 0);
    await assets.finish('model3');
    expect(notified, 1);
    await assets.finish('model4');
    await assets.fail('model5');
    expect(notified, 2);
    models.requestAssets({'missing'});
    await assets.fail('missing');
    expect(notified, 2);
  });

  test('天体の切替では不要なモデルだけを一度ずつ解放する', () async {
    models.requestAssets({'mars', 'shared', 'late', 'back', 'queued'});
    await assets.finish('mars');
    await assets.finish('shared');
    models.retainOnly({'shared'});
    expect(assets.released, ['mars']);
    expect(models.instantiate('mars'), isNull);
    // 読み込み中に戻ってきたモデルは、二重に読まずそのまま使う。
    models.requestAssets({'back'});
    await assets.finishAll();
    expect(assets.released, unorderedEquals(['mars', 'late', 'queued']));
    expect(models.readyAssetIds, {'shared', 'back'});
    expect(assets.loaded.where((id) => id == 'back'), hasLength(1));
    models.dispose();
    models.dispose();
    expect(
      assets.released,
      unorderedEquals(['mars', 'late', 'queued', 'shared', 'back']),
    );
  });

  test('待機列から外れたモデルは読まない', () async {
    models.requestAssets({for (var i = 0; i < 6; i++) 'model$i'});
    models.retainOnly(const {});
    await assets.finishAll();
    expect(assets.loaded, hasLength(4));
    expect(assets.released, unorderedEquals(assets.loaded));
  });

  test('破棄後に終わった読み込みは解放し、通知しない', () async {
    var notified = 0;
    models
      ..addListener(() => notified++)
      ..requestAssets({'a', 'b'})
      ..dispose()
      ..requestAssets({'c'});
    await assets.finish('a');
    await assets.fail('b');
    expect(assets.released, ['a']);
    expect(assets.loaded, ['a', 'b']);
    expect(notified, 0);
    models.retainOnly(const {});
    await pumpEventQueue();
    expect(assets.released, ['a']);
    expect(assets.loaded, ['a', 'b']);
  });

  test('破棄後は、使用中だったモデルも読み込み中のモデルも二重に解放しない', () async {
    models.requestAssets({'ready', 'late'});
    await assets.finish('ready');
    models
      ..dispose()
      ..retainOnly(const {});
    await pumpEventQueue();
    expect(assets.released, ['ready']);
    await assets.finish('late');
    models.retainOnly(const {});
    await pumpEventQueue();
    expect(assets.released, ['ready', 'late']);
  });

  test('解放の失敗は呼び出し側へ伝わらない', () async {
    final failing = CityGameModels(
      loader: assets.load,
      releaser: (_) => throw StateError('release'),
    );
    failing.requestAssets({'a'});
    await assets.finishAll();
    failing.dispose();
    await pumpEventQueue();
  });
}
