import 'package:flutter_test/flutter_test.dart';
import 'package:mars_terraforming/domain/game_content.dart';
import 'package:mars_terraforming/domain/turn/turn_resolver.dart';
import 'package:mars_terraforming/presentation/turn/turn_city_scene_data.dart';
import 'package:mars_terraforming/presentation/turn/turn_format.dart';
import 'package:mars_terraforming/rendering/city_scene.dart';

import 'turn_test_support.dart';

void main() {
  group('数値の表示', () {
    test('0.1単位で負の無限大側へ切り捨てる', () {
      expect(formatPeople(24999), '24.9万人');
      expect(formatPeople(25000), '25.0万人');
      expect(formatTenths(0), '0.0');
      expect(formatTenths(99), '0.0');
      expect(formatTenths(-1), '−0.1');
      expect(formatTenths(-100), '−0.1');
      expect(formatTenths(-101), '−0.2');
      expect(formatTenths(-1001), '−1.1');
    });

    test('収支は符号を必ず示し、わずかな赤字も0に見せない', () {
      expect(formatBalance(0), '±0.0');
      expect(formatBalance(1200), '＋1.2');
      expect(formatBalance(-1), '−0.1');
    });

    test('不足量はわずかでも0に見せない', () {
      expect(formatShortage(1), '0.1');
      expect(formatShortage(100), '0.1');
      expect(formatShortage(101), '0.2');
    });

    test('在庫が減るときだけ残りターンを切り捨てで示す', () {
      expect(formatTurnsLeft(4400, -1000), 'あと4ターン分');
      expect(formatTurnsLeft(999, -1000), 'あと0ターン分');
      expect(formatTurnsLeft(4400, 0), isNull);
      expect(formatTurnsLeft(4400, 10), isNull);
    });

    test('倍率は1桁、差が隠れるときだけ2桁', () {
      expect(formatMultiplier(1440000), '×1.4');
      expect(formatMultiplier(1440000, digits: 2), '×1.44');
      expect(formatMultiplier(1005000, digits: 2), '×1.01');
      expect(formatMultiplierChange(1440000, 2130000), '×1.4 → ×2.1');
      expect(formatMultiplierChange(1410000, 1440000), '×1.41 → ×1.44');
      expect(formatMultiplierChange(1440000, 1440000), '×1.4');
      expect(formatBonus(440000), '＋0.44');
    });
  });

  test('すべての理由と条件に文言がある', () {
    for (final issue in TurnPlanIssue.values) {
      expect(issueText(issue), isNotEmpty);
    }
    for (final id in DoctrineId.values) {
      expect(doctrineCondition(id), contains('満額'));
    }
    for (final gap in TurnGoalGap.values) {
      expect(goalGapText(gap), isNotEmpty);
    }
  });

  test('不足は原因と影響を1文で示す', () {
    String text(TurnShortageKind kind, int rate) =>
        shortageText(TurnShortage(kind: kind, amount: 300, ratePpm: rate));
    expect(text(TurnShortageKind.workers, 910000), contains('働き手が0.3万人足りず'));
    expect(text(TurnShortageKind.workers, 910000), contains('生産は91%'));
    expect(text(TurnShortageKind.power, 800000), contains('生産は80%'));
    expect(text(TurnShortageKind.water, 500000), contains('収穫は50%'));
    expect(text(TurnShortageKind.food, 1000000), contains('新しい入居が止まります'));
    expect(text(TurnShortageKind.equipment, 1000000), contains('維持が滞っています'));
  });

  test('発電地区のパイプラインは、足りない数ではなく対象外と示す', () {
    final plots = DoctrineEvaluator.evaluate(
      city: arcadia,
      districts: {8: workshop, 9: powerPlant},
      doctrines: {DoctrineId.pipeline: null},
    ).plots;
    expect(
      missingText(plots[9]!.effects.single, powerPlant),
      '発電地区には前の工程がありません',
    );
    expect(missingText(plots[8]!.effects.single, workshop), '前の工程があと1地区で満額');
  });

  test('どのドクトリンも、生産の伸びと消費の伸びを並べて示す', () {
    for (final id in DoctrineId.values) {
      final text = doctrineBonusText(id);
      expect(text, contains('電力・働き手・機材の消費'));
      if (id == DoctrineId.zoning) {
        expect(text, contains('増産分の35%に抑えられます'));
        expect(text, isNot(contains('増えます')));
      } else {
        expect(text, contains('生産と同じ割合で増えます'));
      }
    }
    expect(doctrineBonusText(DoctrineId.greenBelt), contains('＋0.69'));
  });

  test('ドクトリンを選ぶと増える必要量を示す', () {
    final state = newWorld();
    TurnLedger ledger(TurnPlan plan) =>
        TurnResolver.forecast(state, plan).report!.ledger;
    expect(
      doctrineDemandText(
        ledger(TurnPlan.empty),
        ledger(const TurnPlan(doctrineId: DoctrineId.greenBelt)),
      ),
      '必要量：働き手 2.6 → 4.9万人（住民 3.2万人）、電力 4.9 → 9.6',
    );
  });

  test('終了の文言は、実際に遊んだターン数を示す', () {
    expect(issueText(TurnPlanIssue.gameEnded), '試作の16ターンは終わりました');
  });

  test('建設しないことも明示する', () {
    expect(constructionText(null, replaced: null), '今回は建設しない');
    const order = TurnConstruction(plotIndex: 7, type: greenhouse);
    expect(constructionText(order, replaced: null), '区画8に温室地区を新設');
    expect(constructionText(order, replaced: workshop), '区画8の工房地区を温室地区へ建て替え');
  });

  test('報告は保存された結果だけから作り、禁じた言葉を使わない', () {
    for (var turns = 1; turns <= recordedRoute.length; turns++) {
      final state = playRoute(turns);
      final report = state.report!;
      final text = reportText(
        report,
        goalFirstMet: state.goalFirstMetTurn == report.turn,
      );
      expect(text, contains(formatPeople(report.ledger.residentsAfter)));
      expect(text.contains('初めて満たしました'), state.goalFirstMetTurn == report.turn);
      expect(text, isNot(matches('勝利|クリア')));
    }
    final ended = playRoute(16);
    final gaps = TurnResolver.goalGaps(
      scenario: ended.scenario,
      residents: ended.city.residents,
      outlook: TurnResolver.outlook(ended.city),
    );
    expect(resultText(ended, gaps), contains('32ターン目に初めて満たしました'));
    expect(resultText(ended, gaps), isNot(matches('勝利|クリア')));
  });

  group('3D都市への変換', () {
    List<ScenePlot> plots(TurnGameState state) =>
        scenePlotsForTurn(state, TurnResolver.multipliers(state.city));

    test('完成した地区は用途ごとのモデルを使い、旧データの建物を持たない', () {
      final result = plots(newWorld());
      expect(result, hasLength(25));
      expect(
        {
          for (final plot in result)
            if (plot.districtId != null) plot.index: plot.districtId,
        },
        {
          7: 'mars_habitat',
          8: 'turn_workshop',
          9: 'solar',
          12: 'turn_ice_mine',
          13: 'greenhouse',
        },
      );
      for (final plot in result) {
        expect(plot.buildings, isEmpty);
        expect(plot.workState, SceneWorkState.none);
        expect(plot.level, plot.districtId == null ? 0 : 1);
      }
    });

    test('新設の計画は予約、建て替えの計画は旧地区のまま読み上げで示す', () {
      final empty = plots(newWorld().copyWith(plan: build(10, residence)))[10];
      expect(empty.level, 0);
      expect(empty.workState, SceneWorkState.queued);
      expect(empty.districtId, 'mars_habitat');
      expect(empty.workLabel, contains('居住地区を新設する計画'));

      final rebuilt = plots(newWorld().copyWith(plan: build(8, greenhouse)))[8];
      expect(rebuilt.level, 1);
      expect(rebuilt.workState, SceneWorkState.none);
      expect(rebuilt.districtId, 'turn_workshop');
      expect(rebuilt.workLabel, contains('温室地区へ建て替える計画'));
    });

    test('居住地区の形は地形で決まる', () {
      final crater = [
        for (var plot = 0; plot < 25; plot++)
          if (arcadia.terrainAt(plot) == 'crater') plot,
      ].first;
      final state = withCity(
        newWorld(),
        districts: {crater: residence, 7: residence},
      );
      expect(plots(state)[crater].habitatStyle, 'underground');
      expect(plots(state)[7].habitatStyle, 'dome');
    });
  });
}
