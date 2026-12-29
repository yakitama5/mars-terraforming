import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/rendering/city_construction_animator.dart';
import 'package:mars_terraforming/rendering/city_snapshot.dart';

ScenePlot _plot(
  int index, {
  String? district,
  String? style,
  int level = 1,
  SceneWorkState work = SceneWorkState.none,
  double progress = 0,
  List<SceneBuilding> buildings = const [],
}) => ScenePlot(
  index: index,
  terrain: 'plain',
  terrainName: '平地',
  districtId: district,
  habitatStyle: style,
  level: district == null ? 0 : level,
  workState: work,
  workProgress: progress,
  buildings: buildings,
);

SceneBuilding _building(
  String id, {
  SceneWorkState work = SceneWorkState.none,
  int slot = 0,
  bool operational = false,
}) => SceneBuilding(
  id: id,
  catalogId: 'B01',
  name: '温室',
  slotIndex: slot,
  workState: work,
  operational: operational,
);

void main() {
  late CityConstructionAnimator animator;
  setUp(() => animator = CityConstructionAnimator());

  ConstructionFramePose pose() => animator.framePoses().single;

  /// Advances by exact steps and returns the seconds until nothing is active.
  double runToEnd([double step = .05]) {
    var frames = 0;
    while (animator.hasActiveAnimations) {
      animator.tick(step);
      expect(++frames, lessThan(200));
    }
    return frames * step;
  }

  void advance(double seconds) {
    for (var i = 0; i < (seconds / .05).round(); i++) {
      animator.tick(.05);
    }
  }

  group('発火しない場合', () {
    test('初回、都市切替、再起動の状態は基準になるだけ', () {
      final built = [_plot(0, district: 'solar'), _plot(1)];
      animator.seed(built, [_building('a')]);
      expect(animator.hasActiveAnimations, isFalse);
      expect(animator.sync(built, [_building('a')]), isFalse);
      // 別の都市の完成済み区画に切り替えても、建設したことにはならない。
      animator.seed([_plot(0, district: 'housing', level: 3)], const []);
      expect(animator.framePoses(), isEmpty);
      expect(animator.tick(.05).advanced, isFalse);
    });

    test('基準のない初回のsyncも発火しない', () {
      expect(animator.sync([_plot(0, district: 'solar')], const []), isFalse);
      expect(animator.hasActiveAnimations, isFalse);
    });

    test('再生中に別の都市へ切り替えると止まる', () {
      animator.seed([_plot(0)], const []);
      animator.sync([_plot(0, district: 'solar')], const []);
      animator.seed([_plot(0, district: 'solar')], const []);
      expect(animator.hasActiveAnimations, isFalse);
    });

    test('予約、着工、減少、稼働切替、ドームの明示では発火しない', () {
      animator.seed(
        [_plot(0), _plot(1, district: 'mars_habitat', level: 2)],
        [_building('a')],
      );
      final changed = animator.sync(
        [
          _plot(0, district: 'solar', level: 0, work: SceneWorkState.queued),
          _plot(1, district: 'mars_habitat', style: 'dome'),
        ],
        [_building('a', operational: true)],
      );
      expect(changed, isFalse);
      expect(animator.hasActiveAnimations, isFalse);
    });

    test('景観に含まれる本部は対象にしない', () {
      animator.seed(const [], const []);
      expect(animator.sync(const [], [_building('base_lab')]), isFalse);
    });
  });

  test('予約からの新設は4段階を順に通り、2.20秒で終わる', () {
    animator.seed([
      _plot(3, district: 'solar', level: 0, work: SceneWorkState.queued),
    ], const []);
    expect(animator.sync([_plot(3, district: 'solar')], const []), isTrue);
    expect(animator.activePlotIndices, {3});
    expect(pose().trigger, ConstructionTrigger.newBuild);
    expect(pose().previousDistrictId, isNull);

    final phases = <ConstructionPhase>[pose().phase];
    var crossings = 0, seconds = 0.0;
    while (animator.hasActiveAnimations) {
      final result = animator.tick(.05);
      seconds += .05;
      if (result.crossedPhase) {
        crossings++;
        phases.add(pose().phase);
      }
      if (seconds < 2.19) {
        expect(result.hasCompleted, isFalse);
      } else {
        expect(result.completed, {'plot:3'});
      }
    }
    expect(phases, ConstructionPhase.values);
    expect(crossings, 3);
    expect(seconds, closeTo(2.20, 1e-9));
  });

  test('各段階の動きは連続した範囲に収まる', () {
    animator.seed([_plot(0)], const []);
    animator.sync([_plot(0, district: 'greenhouse')], const []);
    while (animator.hasActiveAnimations) {
      final frame = pose();
      for (final value in [
        frame.buildingScaleY,
        frame.buildingScaleXZ,
        frame.buildingOffsetY,
        frame.markerScale,
        frame.craneScale,
        frame.craneYawRadians,
        frame.dustIntensity,
      ]) {
        expect(value.isFinite, isTrue);
      }
      expect(frame.roverProgress, inInclusiveRange(0, 1));
      expect(frame.craneYawRadians, inInclusiveRange(0, 1.5));
      expect(
        frame.dropModuleOffsetY != null,
        frame.phase == ConstructionPhase.structure,
      );
      if (frame.phase != ConstructionPhase.structure) {
        expect(frame.sparkVisible, isFalse);
      }
      if (frame.phase == ConstructionPhase.complete) {
        expect(frame.buildingScaleY, inInclusiveRange(.85, 1.08));
      }
      animator.tick(.02);
    }
  });

  group('建て替え', () {
    for (final (label, before, after) in [
      ('地区の変更', _plot(0, district: 'solar'), _plot(0, district: 'greenhouse')),
      (
        'ドームから地下',
        _plot(0, district: 'mars_habitat', style: 'dome'),
        _plot(0, district: 'mars_habitat', style: 'underground'),
      ),
    ]) {
      test('$labelは旧建物を沈めてから始まる', () {
        animator.seed([before], const []);
        animator.sync([after], const []);
        expect(pose().trigger, ConstructionTrigger.rebuild);
        expect(pose().previousDistrictId, before.districtId);
        expect(pose().previousHabitatStyle, before.habitatStyle);
        expect(pose().oldBuildingScaleY, closeTo(1, 1e-6));
        animator.tick(.1);
        animator.tick(.1);
        final early = pose();
        animator.tick(.1);
        animator.tick(.1);
        expect(pose().phase, ConstructionPhase.sitePrep);
        expect(pose().oldBuildingScaleY, lessThan(early.oldBuildingScaleY));
        expect(pose().oldBuildingOffsetY, lessThan(early.oldBuildingOffsetY));
        expect(pose().dustIntensity, greaterThan(0));
        expect(.4 + runToEnd(), closeTo(2.20, 1e-9));
      });
    }
  });

  test('増強は基礎から始まる1.65秒の短い演出になる', () {
    animator.seed([_plot(0, district: 'housing')], const []);
    for (final level in [2, 3]) {
      animator.sync([_plot(0, district: 'housing', level: level)], const []);
      expect(pose().trigger, ConstructionTrigger.upgrade);
      expect(pose().phase, ConstructionPhase.foundation);
      expect(pose().previousLevel, level - 1);
      expect(pose().targetLevel, level);
      expect(pose().oldBuildingScaleY, 1);
      expect(runToEnd(), closeTo(1.65, 1e-9));
    }
  });

  group('研究施設', () {
    test('建設中から完成すると施設の演出が動く', () {
      final before = _building('b-1', work: SceneWorkState.building);
      animator.seed([
        _plot(4, buildings: [before]),
      ], const []);
      animator.sync([
        _plot(4, buildings: [_building('b-1')]),
      ], const []);
      expect(pose().trackKey, 'bldg:b-1');
      expect(pose().plotIndex, 4);
      expect(pose().targetDistrictId, 'B01');
      expect(animator.activeBuildingIds, {'b-1'});
      expect(animator.activePlotIndices, isEmpty);
      expect(runToEnd(), closeTo(1.65, 1e-9));
    });

    test('移設は予約中には動かず、移設先の完成で動く', () {
      final origin = _plot(0, buildings: [_building('b-1')]);
      animator.seed([origin, _plot(1)], const []);
      final reserved = _building('b-1', work: SceneWorkState.queued);
      expect(
        animator.sync([
          origin,
          _plot(1, buildings: [reserved]),
        ], const []),
        isFalse,
      );
      animator.sync([
        _plot(0),
        _plot(1, buildings: [_building('b-1')]),
      ], const []);
      expect(pose().plotIndex, 1);
    });

    test('既存敷地の施設も同じ演出を使う', () {
      animator.seed(const [], const []);
      animator.sync(const [], [_building('old')]);
      expect(pose().trackKey, 'bldg:old');
      expect(pose().plotIndex, isNull);
      expect(animator.skipBuilding('old'), isTrue);
      expect(animator.hasActiveAnimations, isFalse);
    });
  });

  test('複数区画は独立して進み、多いときは粒子を減らす', () {
    for (final count in [3, 25]) {
      final empty = [for (var i = 0; i < 25; i++) _plot(i)];
      animator.seed(empty, const []);
      final built = [
        for (var i = 0; i < 25; i++)
          _plot(i, district: i < count ? 'solar' : null),
      ];
      animator.sync(built, const []);
      expect(animator.framePoses(), hasLength(count));
      expect(animator.framePoses().first.particleDensity, count < 4 ? 1 : .5);
      expect(runToEnd(), closeTo(2.20, 1e-9));
      expect(animator.activePlotIndices, isEmpty);
    }
    // 途中から始まった区画は、先の区画の時刻に引きずられない。
    animator.seed([_plot(0), _plot(1)], const []);
    animator.sync([_plot(0, district: 'solar'), _plot(1)], const []);
    advance(1);
    animator.sync([
      _plot(0, district: 'solar'),
      _plot(1, district: 'solar'),
    ], const []);
    advance(1.2);
    expect(animator.activePlotIndices, {1});
    expect(runToEnd(), closeTo(1, 1e-9));
  });

  group('再生中の変更', () {
    setUp(() {
      animator.seed([_plot(0), _plot(1)], const []);
      animator.sync([_plot(0, district: 'solar'), _plot(1)], const []);
      advance(.7);
    });

    test('同じ状態の再同期では巻き戻らない', () {
      final before = pose();
      expect(before.phase, ConstructionPhase.foundation);
      expect(
        animator.sync([_plot(0, district: 'solar'), _plot(1)], const []),
        isFalse,
      );
      expect(pose().trackId, before.trackId);
      expect(pose().normalizedTime, before.normalizedTime);
    });

    test('別地区への上書きは、建設中だった地区からの建て替えになる', () {
      final before = pose();
      animator.sync([_plot(0, district: 'greenhouse'), _plot(1)], const []);
      expect(pose().trackId, isNot(before.trackId));
      expect(pose().trigger, ConstructionTrigger.rebuild);
      expect(pose().previousDistrictId, 'solar');
      expect(pose().targetDistrictId, 'greenhouse');
      expect(pose().normalizedTime, closeTo(0, 1e-6));
      runToEnd();
    });

    test('連打しても演出は1区画に1つだけ', () {
      for (var i = 0; i < 40; i++) {
        animator.sync([
          _plot(0, district: i.isEven ? 'greenhouse' : 'solar'),
          _plot(1),
        ], const []);
        animator.tick(.03);
        expect(animator.framePoses(), hasLength(1));
      }
      expect(pose().targetDistrictId, 'solar');
      runToEnd();
    });

    test('撤去と区画の消滅は演出を残さない', () {
      expect(animator.sync([_plot(0), _plot(1)], const []), isTrue);
      expect(animator.hasActiveAnimations, isFalse);
      animator.sync([_plot(0, district: 'solar'), _plot(1)], const []);
      expect(animator.sync([_plot(1)], const []), isTrue);
      expect(animator.hasActiveAnimations, isFalse);
    });

    test('区画ごと、全体のスキップで即座に終わり、再発火しない', () {
      final both = [_plot(0, district: 'solar'), _plot(1, district: 'solar')];
      animator.sync(both, const []);
      expect(animator.skipPlot(0), isTrue);
      expect(animator.skipPlot(0), isFalse);
      expect(animator.activePlotIndices, {1});
      expect(animator.skipAll(), isTrue);
      expect(animator.skipAll(), isFalse);
      expect(animator.sync(both, const []), isFalse);
      expect(animator.hasActiveAnimations, isFalse);
    });

    test('視差効果を減らすと再生中も終わり、以後は始まらない', () {
      expect(animator.setReduceMotion(true), isTrue);
      expect(animator.hasActiveAnimations, isFalse);
      final rebuilt = [_plot(0, district: 'greenhouse'), _plot(1)];
      expect(animator.sync(rebuilt, const []), isFalse);
      // 設定を戻しても、済んだ建設をさかのぼって再生しない。
      expect(animator.setReduceMotion(false), isFalse);
      expect(animator.sync(rebuilt, const []), isFalse);
      expect(animator.hasActiveAnimations, isFalse);
    });

    test('一時停止中は進まず、再開後に続きから動く', () {
      final before = pose().normalizedTime;
      animator.setPaused(true);
      expect(animator.isTicking, isFalse);
      expect(animator.hasActiveAnimations, isTrue);
      expect(animator.tick(.1).advanced, isFalse);
      expect(pose().normalizedTime, before);
      animator.setPaused(false);
      animator.tick(.1);
      expect(pose().normalizedTime, greaterThan(before));
    });
  });

  test('異常な経過時間は0から0.1秒に収める', () {
    animator.seed([_plot(0)], const []);
    animator.sync([_plot(0, district: 'solar')], const []);
    for (final delta in [0.0, -1.0, double.nan, double.negativeInfinity]) {
      expect(animator.tick(delta).advanced, isFalse, reason: '$delta');
    }
    expect(pose().normalizedTime, closeTo(0, 1e-6));
    animator.tick(double.infinity);
    animator.tick(10);
    expect(pose().normalizedTime, closeTo(.2 / 2.2, 1e-6));
  });
}
