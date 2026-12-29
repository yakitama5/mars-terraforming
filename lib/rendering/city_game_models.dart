import 'dart:async';
import 'dart:collection';

import 'package:flutter/foundation.dart';
import 'package:flutter_scene/scene.dart' as fs;

import 'city_model_catalog.dart';

typedef SceneAssetLoader = Future<fs.Node> Function(String sourcePath);
typedef SceneAssetReleaser = FutureOr<void> Function(String sourcePath);

/// Loads game models on demand and hands out copies that share GPU resources.
/// A missing or broken model is remembered and reported as null; callers then
/// keep the procedural mesh, so the map never waits for this class.
class CityGameModels {
  CityGameModels({
    SceneAssetLoader? loader,
    SceneAssetReleaser? releaser,
    this.maxConcurrentLoads = 4,
    this.fallbacks = CityModelCatalog.fallbackAssetIds,
  }) : assert(maxConcurrentLoads > 0),
       _load = loader ?? debugLoader ?? fs.loadScene,
       _release = releaser ?? debugReleaser ?? fs.releaseScene;

  /// Replaces the bundled assets for scenes that create their own instance.
  @visibleForTesting
  static SceneAssetLoader? debugLoader;
  @visibleForTesting
  static SceneAssetReleaser? debugReleaser;

  final int maxConcurrentLoads;

  /// Requested in turn when a wanted model turns out to be unavailable.
  final List<String> Function(String assetId) fallbacks;
  final SceneAssetLoader _load;
  final SceneAssetReleaser _release;

  final _wanted = <String>{};
  final _queue = ListQueue<String>();
  final _loading = <String>{};
  final _abandoned = <String>{};
  final _templates = <String, fs.Node>{};
  final _failed = <String>{};
  final _listeners = <VoidCallback>{};
  int _unannounced = 0, _reportedFailures = 0;
  bool _disposed = false;

  bool isReady(String assetId) => _templates.containsKey(assetId);
  bool hasFailed(String assetId) => _failed.contains(assetId);
  bool get isIdle => _queue.isEmpty && _loading.isEmpty;
  Set<String> get readyAssetIds => _templates.keys.toSet();

  void addListener(VoidCallback listener) => _listeners.add(listener);
  void removeListener(VoidCallback listener) => _listeners.remove(listener);

  /// Ready, pending and failed models are not requested again.
  void requestAssets(Set<String> assetIds) {
    if (_disposed) return;
    _wanted.addAll(assetIds);
    assetIds.forEach(_enqueue);
    _enqueueFallbacks();
    _pump();
  }

  void _enqueue(String assetId) {
    if (isReady(assetId) || hasFailed(assetId) || _queue.contains(assetId)) {
      return;
    }
    if (_loading.contains(assetId)) {
      _abandoned.remove(assetId);
      return;
    }
    _queue.add(assetId);
  }

  String? _substitute(String assetId) =>
      fallbacks(assetId).where((id) => !hasFailed(id)).firstOrNull;

  void _enqueueFallbacks() {
    for (final assetId in _wanted.where(hasFailed)) {
      final substitute = _substitute(assetId);
      if (substitute != null) _enqueue(substitute);
    }
  }

  void _pump() {
    while (_loading.length < maxConcurrentLoads && _queue.isNotEmpty) {
      final assetId = _queue.removeFirst();
      _loading.add(assetId);
      unawaited(_loadOne(assetId));
    }
  }

  Future<void> _loadOne(String assetId) async {
    fs.Node? template;
    try {
      template = await _load(CityModelCatalog.assetPath(assetId));
    } catch (error) {
      if (kDebugMode && !_disposed && _reportedFailures++ == 0) {
        debugPrint('Game model $assetId is unavailable: $error');
      }
    }
    _loading.remove(assetId);
    final abandoned = _abandoned.remove(assetId);
    if (template == null) {
      // The loader has already dropped its claim on a failed load.
      _failed.add(assetId);
    } else if (_disposed || abandoned) {
      _releaseAsset(assetId);
    } else {
      _templates[assetId] = template;
      _unannounced++;
    }
    if (_disposed) return;
    _enqueueFallbacks();
    _pump();
    if (_unannounced > 0 && (isIdle || _unannounced >= maxConcurrentLoads)) {
      _unannounced = 0;
      for (final listener in _listeners.toList()) {
        listener();
      }
    }
  }

  /// A new copy, or null while the model is loading or unavailable.
  fs.Node? instantiate(String assetId) => _templates[assetId]?.clone();

  /// The first candidate that is ready now, together with its id.
  ({String assetId, fs.Node node})? instantiateFirst(List<String> candidates) {
    for (final assetId in candidates) {
      final node = instantiate(assetId);
      if (node != null) return (assetId: assetId, node: node);
    }
    return null;
  }

  fs.Node? instantiateWithFallback(List<String> candidates) =>
      instantiateFirst(candidates)?.node;

  /// Drops everything outside [keepAssetIds] and the substitutes standing in
  /// for unavailable members. Copies already in a scene stay valid.
  void retainOnly(Set<String> keepAssetIds) {
    if (_disposed) return;
    final keep = {
      ...keepAssetIds,
      for (final id in keepAssetIds.where(hasFailed)) ?_substitute(id),
    };
    _wanted.retainAll(keepAssetIds);
    _queue.removeWhere((id) => !keep.contains(id));
    _abandoned.addAll(_loading.where((id) => !keep.contains(id)));
    final dropped = _templates.keys.where((id) => !keep.contains(id)).toList();
    for (final id in dropped) {
      _templates.remove(id);
      _releaseAsset(id);
    }
  }

  void _releaseAsset(String assetId) {
    unawaited(
      Future<void>.sync(() => _release(CityModelCatalog.assetPath(assetId)))
          .catchError((Object error) {
            debugPrint('Game model $assetId was not released: $error');
          }),
    );
  }

  /// Loads still running are released as soon as they finish.
  void dispose() {
    if (_disposed) return;
    _disposed = true;
    _listeners.clear();
    _wanted.clear();
    _queue.clear();
    _templates.keys.toList().forEach(_releaseAsset);
    _templates.clear();
  }
}
