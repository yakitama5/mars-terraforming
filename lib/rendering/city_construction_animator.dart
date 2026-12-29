import 'dart:math' as math;

import 'package:flutter/foundation.dart';

import 'city_snapshot.dart';

enum ConstructionPhase { sitePrep, foundation, structure, complete }

enum ConstructionTrigger { newBuild, rebuild, upgrade }

/// Everything the renderer needs for one site in one frame. Offsets are in the
/// site's own scale and angles are in radians; no timing remains to be derived.
@immutable
class ConstructionFramePose {
  const ConstructionFramePose({
    required this.trackKey,
    required this.trackId,
    required this.plotIndex,
    required this.buildingId,
    required this.phase,
    required this.normalizedTime,
    required this.phaseProgress,
    required this.trigger,
    required this.targetDistrictId,
    required this.targetHabitatStyle,
    required this.targetLevel,
    required this.previousDistrictId,
    required this.previousHabitatStyle,
    required this.previousLevel,
    required this.buildingScaleY,
    required this.buildingScaleXZ,
    required this.buildingOffsetY,
    required this.oldBuildingScaleY,
    required this.oldBuildingOffsetY,
    required this.markerScale,
    required this.roverProgress,
    required this.roverScale,
    required this.craneScale,
    required this.craneYawRadians,
    required this.dropModuleOffsetY,
    required this.dustIntensity,
    required this.sparkVisible,
    required this.particleDensity,
  });

  final String trackKey;

  /// Changes whenever a track restarts, even on the same site.
  final int trackId;

  /// Null for facilities outside the plots.
  final int? plotIndex;
  final String? buildingId;
  final ConstructionPhase phase;
  final ConstructionTrigger trigger;

  /// [normalizedTime] covers the whole sequence, [phaseProgress] one phase.
  final double normalizedTime, phaseProgress;

  /// For facilities the district id holds the facility's catalog id.
  final String? targetDistrictId, targetHabitatStyle;
  final String? previousDistrictId, previousHabitatStyle;
  final int targetLevel, previousLevel;

  /// Applies to the current stage: foundation, frame or completed building.
  final double buildingScaleY, buildingScaleXZ, buildingOffsetY;

  /// Zero scale means that the old building is no longer shown.
  final double oldBuildingScaleY, oldBuildingOffsetY;
  final double markerScale;

  /// 0 is outside the site, 1 is parked beside the foundation.
  final double roverProgress, roverScale;
  final double craneScale, craneYawRadians;

  /// Null while no module hangs over the site.
  final double? dropModuleOffsetY;
  final double dustIntensity;
  final bool sparkVisible;

  /// Fraction of the normal particle count, reduced when many sites are busy.
  final double particleDensity;
}

@immutable
class ConstructionTickResult {
  const ConstructionTickResult({
    this.advanced = false,
    this.phaseChanged = const {},
    this.completed = const {},
  });

  final bool advanced;

  /// Keys of tracks that entered another phase and are still running.
  final Set<String> phaseChanged;

  /// Keys of tracks that finished and belong to the static scene again.
  final Set<String> completed;

  bool get crossedPhase => phaseChanged.isNotEmpty;
  bool get hasCompleted => completed.isNotEmpty;
}

/// Turns snapshot changes into short building sequences. It never decides that
/// anything was built: skipping or missing a sequence changes no game state.
class CityConstructionAnimator {
  static const defaultDuration = 2.20;
  static const shortDuration = 1.65;
  static const maxStep = .1;
  static const phaseStarts = [0.0, .20, .45, .75];

  /// From this many simultaneous sites, each one emits half the particles.
  static const crowdedTrackCount = 4;

  final _plots = <int, _Site>{};
  final _buildings = <String, _Site>{};
  final _tracks = <String, _Track>{};
  bool _seeded = false, _reduceMotion = false, _paused = false;
  int _nextId = 0;

  static String plotKey(int index) => 'plot:$index';
  static String buildingKey(String id) => 'bldg:$id';

  bool get hasActiveAnimations => _tracks.isNotEmpty;

  /// False while paused, so that a held sequence does not keep the GPU busy.
  bool get isTicking => _tracks.isNotEmpty && !_paused;
  bool get isPaused => _paused;
  bool get reduceMotion => _reduceMotion;

  Set<int> get activePlotIndices => {
    for (final track in _tracks.values)
      if (track.buildingId == null) track.plotIndex!,
  };
  Set<String> get activeBuildingIds => {
    for (final track in _tracks.values) ?track.buildingId,
  };

  bool isPlotAnimating(int index) => _tracks.containsKey(plotKey(index));

  /// Records what already exists. Nothing recorded here is ever animated.
  void seed(List<ScenePlot> plots, List<SceneBuilding> buildings) {
    _tracks.clear();
    _record(_plots, _plotSites(plots));
    _record(_buildings, _buildingSites(plots, buildings));
    _seeded = true;
  }

  /// Compares with the previous snapshot and returns whether any track was
  /// started, replaced or removed.
  bool sync(List<ScenePlot> plots, List<SceneBuilding> buildings) {
    if (!_seeded) {
      seed(plots, buildings);
      return false;
    }
    final nextPlots = _plotSites(plots);
    final nextBuildings = _buildingSites(plots, buildings);
    var changed = false;
    for (final MapEntry(key: index, value: next) in nextPlots.entries) {
      // A plot unknown until now has no earlier state to animate from.
      final previous = _plots[index];
      changed |= previous == null
          ? _tracks.remove(plotKey(index)) != null
          : _update(plotKey(index), previous, next, plotIndex: index);
    }
    for (final MapEntry(key: id, value: next) in nextBuildings.entries) {
      changed |= _update(
        buildingKey(id),
        _buildings[id] ?? const _Site(),
        next,
        plotIndex: next.plotIndex,
        buildingId: id,
      );
    }
    final gone = _tracks.keys
        .where(
          (key) =>
              !nextPlots.keys.map(plotKey).contains(key) &&
              !nextBuildings.keys.map(buildingKey).contains(key),
        )
        .toList();
    for (final key in gone) {
      _tracks.remove(key);
      changed = true;
    }
    _record(_plots, nextPlots);
    _record(_buildings, nextBuildings);
    return changed;
  }

  bool _update(
    String key,
    _Site previous,
    _Site next, {
    required int? plotIndex,
    String? buildingId,
  }) {
    final running = _tracks[key];
    if (!next.exists) return _tracks.remove(key) != null;
    if (running != null && running.target.sameResult(next)) return false;
    if (running == null && previous.exists && previous.sameResult(next)) {
      return false;
    }
    // An interrupted site continues from the result it was heading for.
    final from = running?.target ?? previous;
    final trigger = !from.exists
        ? ConstructionTrigger.newBuild
        : !from.sameKind(next)
        ? ConstructionTrigger.rebuild
        : next.level > from.level
        ? ConstructionTrigger.upgrade
        : null;
    if (trigger == null || _reduceMotion) return _tracks.remove(key) != null;
    // Work that was already visible, or an upgrade, does not clear the site.
    final short =
        trigger == ConstructionTrigger.upgrade ||
        (trigger == ConstructionTrigger.newBuild && previous.underConstruction);
    _tracks[key] = _Track(
      id: _nextId++,
      plotIndex: plotIndex,
      buildingId: buildingId,
      trigger: trigger,
      previous: from,
      target: next,
      start: short ? phaseStarts[1] : 0,
      duration: short ? shortDuration : defaultDuration,
    );
    return true;
  }

  ConstructionTickResult tick(double deltaSeconds) {
    final step = deltaSeconds.isNaN ? 0.0 : deltaSeconds.clamp(0.0, maxStep);
    if (step == 0 || !isTicking) return const ConstructionTickResult();
    final changed = <String>{}, completed = <String>{};
    for (final MapEntry(:key, value: track) in _tracks.entries) {
      final before = track.phase;
      track.elapsed += step;
      if (track.isDone) {
        completed.add(key);
      } else if (track.phase != before) {
        changed.add(key);
      }
    }
    completed.forEach(_tracks.remove);
    return ConstructionTickResult(
      advanced: true,
      phaseChanged: changed,
      completed: completed,
    );
  }

  /// Each skip returns whether something was running.
  bool skipPlot(int plotIndex) => _tracks.remove(plotKey(plotIndex)) != null;

  bool skipBuilding(String buildingId) =>
      _tracks.remove(buildingKey(buildingId)) != null;

  bool skipAll() {
    final running = _tracks.isNotEmpty;
    _tracks.clear();
    return running;
  }

  /// Turning this on also finishes every running sequence.
  bool setReduceMotion(bool value) {
    _reduceMotion = value;
    return value && skipAll();
  }

  void setPaused(bool value) => _paused = value;

  List<ConstructionFramePose> framePoses() {
    final density = _tracks.length >= crowdedTrackCount ? .5 : 1.0;
    return [
      for (final MapEntry(:key, value: track) in _tracks.entries)
        track.pose(key, density),
    ];
  }

  static void _record<K>(Map<K, _Site> target, Map<K, _Site> source) => target
    ..clear()
    ..addAll(source);

  static Map<int, _Site> _plotSites(List<ScenePlot> plots) => {
    for (final plot in plots)
      plot.index: _Site(
        exists: plot.isDeveloped,
        kind: plot.districtId,
        style: plot.districtId == 'mars_habitat'
            ? plot.habitatStyle ?? 'dome'
            : plot.habitatStyle,
        level: plot.level,
        underConstruction: plot.workState == SceneWorkState.building,
        plotIndex: plot.index,
      ),
  };

  /// While a facility relocates, the same id appears at its old position and
  /// as a reservation. The reservation decides, so arrival is the new build.
  static Map<String, _Site> _buildingSites(
    List<ScenePlot> plots,
    List<SceneBuilding> buildings,
  ) {
    final sites = <String, _Site>{};
    void add(SceneBuilding building, int? plotIndex) {
      if (building.isBuilt && sites[building.id]?.exists == false) return;
      sites[building.id] = _Site(
        exists: building.isBuilt,
        kind: building.catalogId,
        level: 1,
        underConstruction: building.workState == SceneWorkState.building,
        plotIndex: plotIndex,
      );
    }

    for (final plot in plots) {
      for (final building in plot.buildings) {
        add(building, plot.index);
      }
    }
    for (final building in buildings) {
      // The original laboratory belongs to the unchanging landscape.
      if (building.id != 'base_lab') add(building, null);
    }
    return sites;
  }
}

@immutable
class _Site {
  const _Site({
    this.exists = false,
    this.kind,
    this.style,
    this.level = 0,
    this.underConstruction = false,
    this.plotIndex,
  });

  final bool exists, underConstruction;
  final String? kind, style;
  final int level;
  final int? plotIndex;

  bool sameKind(_Site other) => kind == other.kind && style == other.style;
  bool sameResult(_Site other) => sameKind(other) && level == other.level;
}

class _Track {
  _Track({
    required this.id,
    required this.plotIndex,
    required this.buildingId,
    required this.trigger,
    required this.previous,
    required this.target,
    required this.start,
    required this.duration,
  });

  final int id;
  final int? plotIndex;
  final String? buildingId;
  final ConstructionTrigger trigger;
  final _Site previous, target;

  /// Normalized time at which this track joins the sequence.
  final double start, duration;
  double elapsed = 0;

  // Repeated small steps must not need one extra frame because of rounding.
  static const _epsilon = 1e-9;

  bool get isDone => elapsed >= duration - _epsilon;
  double get time =>
      (start + (1 - start) * elapsed / duration + _epsilon).clamp(0.0, 1.0);
  ConstructionPhase get phase =>
      ConstructionPhase.values[CityConstructionAnimator.phaseStarts
          .lastIndexWhere((start) => time >= start)];

  ConstructionFramePose pose(String key, double density) {
    const starts = CityConstructionAnimator.phaseStarts;
    final phase = this.phase, time = this.time;
    final from = starts[phase.index];
    final to = phase.index + 1 < starts.length ? starts[phase.index + 1] : 1.0;
    final p = ((time - from) / (to - from)).clamp(0.0, 1.0);

    var scaleY = 0.0, scaleXZ = 1.0, offsetY = 0.0;
    var oldScaleY = 0.0, oldOffsetY = 0.0, marker = 0.0;
    var rover = 0.0, roverScale = 0.0, crane = 0.0, yaw = 0.0, dust = 0.0;
    double? module;
    var spark = false;
    switch (phase) {
      case ConstructionPhase.sitePrep:
        if (trigger == ConstructionTrigger.rebuild) {
          oldScaleY = _lerp(1, .12, p * p);
          oldOffsetY = -.15 * p * p;
          dust = math.sin(math.pi * p);
        } else {
          marker = _easeOutBack(p);
          dust = .35 * math.sin(math.pi * p);
        }
      case ConstructionPhase.foundation:
        final eased = _easeOutCubic(p);
        scaleY = _lerp(.2, 1, eased);
        offsetY = _lerp(-.12, 0, eased);
        // An upgraded building stays in use until its new frame goes up.
        if (trigger == ConstructionTrigger.upgrade) oldScaleY = 1;
        rover = eased;
        roverScale = 1;
        crane = _easeOutBack((p / .5).clamp(0.0, 1.0));
        yaw = .6 * p;
      case ConstructionPhase.structure:
        scaleY = _lerp(.35, 1, _easeOutCubic(p));
        rover = 1;
        roverScale = 1;
        crane = 1;
        yaw = _lerp(.6, 1.5, p);
        module = _lerp(.48, .10, _easeInOutQuad(p));
        dust = .6 * math.sin(math.pi * p);
        spark = (elapsed * 16).floor().isEven;
      case ConstructionPhase.complete:
        scaleY = _keys(p, const [.85, 1.08, .97, 1]);
        scaleXZ = _keys(p, const [1.05, .98, 1, 1]);
        rover = 1 - p * p;
        roverScale = 1 - p * p;
        crane = 1 - p * p;
        yaw = 1.5;
        dust = 1 - p;
    }
    return ConstructionFramePose(
      trackKey: key,
      trackId: id,
      plotIndex: plotIndex,
      buildingId: buildingId,
      phase: phase,
      normalizedTime: time,
      phaseProgress: p,
      trigger: trigger,
      targetDistrictId: target.kind,
      targetHabitatStyle: target.style,
      targetLevel: target.level,
      previousDistrictId: previous.exists ? previous.kind : null,
      previousHabitatStyle: previous.exists ? previous.style : null,
      previousLevel: previous.exists ? previous.level : 0,
      buildingScaleY: scaleY,
      buildingScaleXZ: scaleXZ,
      buildingOffsetY: offsetY,
      oldBuildingScaleY: oldScaleY,
      oldBuildingOffsetY: oldOffsetY,
      markerScale: marker,
      roverProgress: rover,
      roverScale: roverScale,
      craneScale: crane,
      craneYawRadians: yaw,
      dropModuleOffsetY: module,
      dustIntensity: dust,
      sparkVisible: spark,
      particleDensity: density,
    );
  }

  static double _lerp(double a, double b, double t) => a + (b - a) * t;
  static double _easeOutCubic(double t) => 1 - math.pow(1 - t, 3).toDouble();
  static double _easeInOutQuad(double t) =>
      t < .5 ? 2 * t * t : 1 - 2 * (1 - t) * (1 - t);
  static double _easeOutBack(double t) {
    const c = 1.70158;
    final u = t - 1;
    return 1 + (c + 1) * u * u * u + c * u * u;
  }

  /// Smoothly passes through four evenly spaced values.
  static double _keys(double t, List<double> values) {
    final position = t * (values.length - 1);
    final index = position.floor().clamp(0, values.length - 2);
    return _lerp(
      values[index],
      values[index + 1],
      _easeInOutQuad((position - index).clamp(0.0, 1.0)),
    );
  }
}
