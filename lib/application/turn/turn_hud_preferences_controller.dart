import 'dart:convert';

import 'package:flutter/foundation.dart';

enum TurnHudSize {
  compact('小'),
  standard('通常'),
  large('大');

  const TurnHudSize(this.label);
  final String label;
}

/// The side of the edge rail. The confirm dial takes the opposite side.
enum TurnHudSide {
  left('左'),
  right('右');

  const TurnHudSide(this.label);
  final String label;
}

/// How the HUD is shown. This is never part of a saved world.
@immutable
class TurnHudPreferences {
  const TurnHudPreferences({
    this.size = TurnHudSize.standard,
    this.side = TurnHudSide.left,
    this.radialMenuEnabled = true,
    this.showFutureSlots = false,
    this.coachTutorialDismissed = false,
  });

  /// Unknown, missing or mistyped values fall back to their defaults.
  factory TurnHudPreferences.fromJson(Map<String, dynamic> json) {
    final radial = json['radialMenuEnabled'];
    final future = json['showFutureSlots'];
    final dismissed = json['coachTutorialDismissed'];
    return TurnHudPreferences(
      size:
          TurnHudSize.values
              .where((value) => value.name == json['size'])
              .firstOrNull ??
          defaults.size,
      side:
          TurnHudSide.values
              .where((value) => value.name == json['side'])
              .firstOrNull ??
          defaults.side,
      radialMenuEnabled: radial is bool ? radial : defaults.radialMenuEnabled,
      showFutureSlots: future is bool ? future : defaults.showFutureSlots,
      coachTutorialDismissed: dismissed is bool
          ? dismissed
          : defaults.coachTutorialDismissed,
    );
  }

  static const schemaVersion = 1;
  static const defaults = TurnHudPreferences();

  final TurnHudSize size;
  final TurnHudSide side;
  final bool radialMenuEnabled;

  /// Previews the places kept for later features.
  final bool showFutureSlots;

  /// Turns off Luna's guidance for the first turn. What a turn still needs is
  /// shown on the confirm dial either way.
  final bool coachTutorialDismissed;

  TurnHudPreferences copyWith({
    TurnHudSize? size,
    TurnHudSide? side,
    bool? radialMenuEnabled,
    bool? showFutureSlots,
    bool? coachTutorialDismissed,
  }) => TurnHudPreferences(
    size: size ?? this.size,
    side: side ?? this.side,
    radialMenuEnabled: radialMenuEnabled ?? this.radialMenuEnabled,
    showFutureSlots: showFutureSlots ?? this.showFutureSlots,
    coachTutorialDismissed:
        coachTutorialDismissed ?? this.coachTutorialDismissed,
  );

  Map<String, dynamic> toJson() => {
    'schemaVersion': schemaVersion,
    'size': size.name,
    'side': side.name,
    'radialMenuEnabled': radialMenuEnabled,
    'showFutureSlots': showFutureSlots,
    'coachTutorialDismissed': coachTutorialDismissed,
  };

  @override
  bool operator ==(Object other) =>
      other is TurnHudPreferences &&
      other.size == size &&
      other.side == side &&
      other.radialMenuEnabled == radialMenuEnabled &&
      other.showFutureSlots == showFutureSlots &&
      other.coachTutorialDismissed == coachTutorialDismissed;
  @override
  int get hashCode => Object.hash(
    size,
    side,
    radialMenuEnabled,
    showFutureSlots,
    coachTutorialDismissed,
  );
}

typedef TurnHudPreferencesReader = Future<String?> Function();
typedef TurnHudPreferencesWriter = Future<void> Function(String encoded);

/// Applies a change at once and stores it afterwards. Losing a display setting
/// must never stop the game, so storage failures are swallowed here.
class TurnHudPreferencesController extends ChangeNotifier {
  TurnHudPreferencesController({
    this._readRaw,
    this._writeRaw,
    TurnHudPreferences initial = TurnHudPreferences.defaults,
  }) : _preferences = initial;

  /// Keeps the settings only as long as this object.
  factory TurnHudPreferencesController.inMemory([
    TurnHudPreferences initial = TurnHudPreferences.defaults,
  ]) => TurnHudPreferencesController(initial: initial);

  final TurnHudPreferencesReader? _readRaw;
  final TurnHudPreferencesWriter? _writeRaw;
  TurnHudPreferences _preferences;
  bool _changed = false;
  bool _disposed = false;
  Future<void> _writeChain = Future<void>.value();

  TurnHudPreferences get preferences => _preferences;
  TurnHudSize get size => _preferences.size;
  TurnHudSide get side => _preferences.side;
  bool get radialMenuEnabled => _preferences.radialMenuEnabled;
  bool get showFutureSlots => _preferences.showFutureSlots;
  bool get coachTutorialDismissed => _preferences.coachTutorialDismissed;

  Future<void> initialize() async {
    try {
      final raw = await _readRaw?.call();
      // A change made while loading is newer than the stored value.
      if (_disposed || _changed || raw == null || raw.isEmpty) return;
      final decoded = jsonDecode(raw);
      if (decoded is! Map<String, dynamic>) return;
      final loaded = TurnHudPreferences.fromJson(decoded);
      if (loaded == _preferences) return;
      _preferences = loaded;
      notifyListeners();
    } catch (_) {
      // Unreadable settings keep the defaults.
    }
  }

  /// Completes once [next] and every earlier change have been written.
  Future<void> update(TurnHudPreferences next) async {
    if (_disposed || next == _preferences) return;
    _changed = true;
    _preferences = next;
    notifyListeners();
    final encoded = jsonEncode(next.toJson());
    _writeChain = _writeChain.then((_) async {
      try {
        await _writeRaw?.call(encoded);
      } catch (_) {
        // The setting then lasts for this session only.
      }
    });
    await _writeChain;
  }

  Future<void> setSize(TurnHudSize size) =>
      update(_preferences.copyWith(size: size));
  Future<void> setSide(TurnHudSide side) =>
      update(_preferences.copyWith(side: side));
  Future<void> setRadialMenuEnabled(bool enabled) =>
      update(_preferences.copyWith(radialMenuEnabled: enabled));
  Future<void> setShowFutureSlots(bool show) =>
      update(_preferences.copyWith(showFutureSlots: show));
  Future<void> setCoachTutorialDismissed(bool dismissed) =>
      update(_preferences.copyWith(coachTutorialDismissed: dismissed));

  @override
  void dispose() {
    _disposed = true;
    super.dispose();
  }
}
