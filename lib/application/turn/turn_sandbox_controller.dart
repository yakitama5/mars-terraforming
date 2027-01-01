import 'dart:convert';

import 'package:flutter/foundation.dart';

import '../../domain/turn/turn_sandbox_state.dart';

typedef TurnSandboxReader = Future<String?> Function();
typedef TurnSandboxWriter = Future<void> Function(String encoded);

/// Applies a change at once and stores it afterwards. Nothing here can stop
/// the scenario: a storage failure only means that the boards last for this
/// session.
class TurnSandboxController extends ChangeNotifier {
  TurnSandboxController({
    this._readRaw,
    this._writeRaw,
    TurnSandboxState? initial,
  }) : _state = initial ?? TurnSandboxState.initial();

  /// Keeps the boards only as long as this object.
  factory TurnSandboxController.inMemory([TurnSandboxState? initial]) =>
      TurnSandboxController(initial: initial);

  final TurnSandboxReader? _readRaw;
  final TurnSandboxWriter? _writeRaw;
  TurnSandboxState _state;
  int _boardResetRevision = 0;
  bool _changed = false;
  bool _disposed = false;
  Future<void> _writeChain = Future<void>.value();

  TurnSandboxState get state => _state;
  SandboxPlanet get activePlanet => _state.activePlanet;
  SandboxBoard get currentBoard => _state.currentBoard;
  TurnScenarioMode? get lastScenario => _state.lastScenario;

  /// Changes only where a whole board is replaced, which is no construction
  /// work. Within one key, the scene animates every single building.
  String get sceneResetKey =>
      '${_state.activePlanet.name}:$_boardResetRevision';

  Future<void> initialize() async {
    try {
      final raw = await _readRaw?.call();
      // A change made while loading is newer than the stored boards.
      if (_disposed || _changed || raw == null || raw.isEmpty) return;
      final decoded = jsonDecode(raw);
      if (decoded is! Map<String, dynamic>) return;
      _state = TurnSandboxState.fromJson(decoded);
      _boardResetRevision++;
      notifyListeners();
    } catch (error) {
      _report('load', error);
    }
  }

  Future<void> selectPlanet(SandboxPlanet planet) =>
      _update(_state.withActivePlanet(planet));

  Future<void> recordScenario(TurnScenarioMode scenario) =>
      _update(_state.withLastScenario(scenario));

  Future<void> placeOnPlot(int plotIndex, String buildableId, {int? level}) =>
      _updateBoard(currentBoard.place(plotIndex, buildableId, level: level));

  Future<void> upgradePlot(int plotIndex) =>
      _updateBoard(currentBoard.upgrade(plotIndex));

  Future<void> downgradePlot(int plotIndex) =>
      _updateBoard(currentBoard.downgrade(plotIndex));

  Future<void> clearPlot(int plotIndex) =>
      _updateBoard(currentBoard.clearPlot(plotIndex));

  Future<void> clearAllPlots() =>
      _updateBoard(currentBoard.clearAll(), reset: true);

  Future<void> resetToSample() =>
      _updateBoard(currentBoard.resetToSample(), reset: true);

  Future<void> _updateBoard(SandboxBoard board, {bool reset = false}) =>
      _update(_state.withBoard(board), reset: reset);

  /// Completes once [next] and every earlier change have been written.
  Future<void> _update(TurnSandboxState next, {bool reset = false}) async {
    if (_disposed || identical(next, _state)) return;
    _changed = true;
    _state = next;
    if (reset) _boardResetRevision++;
    notifyListeners();
    final encoded = jsonEncode(next.toJson());
    _writeChain = _writeChain.then((_) async {
      try {
        await _writeRaw?.call(encoded);
      } catch (error) {
        _report('save', error);
      }
    });
    await _writeChain;
  }

  void _report(String action, Object error) {
    if (kDebugMode) debugPrint('Turn sandbox $action: $error');
  }

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }
}
