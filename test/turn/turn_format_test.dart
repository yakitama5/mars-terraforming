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

  group('アイコンに添える短い表示', () {
    TurnProjection projection(TurnGameState state, TurnPlan plan) =>
        TurnResolver.forecast(state, plan).projection!;

    test('ドクトリンの条件・増加量・消費の抑制を、ドメインの数値から作る', () {
      expect(
        {for (final id in DoctrineId.values) id: doctrineShortCondition(id)},
        {
          DoctrineId.zoning: '同種×3',
          DoctrineId.mixedUse: '異種×3',
          DoctrineId.greenBelt: '空地×3',
          DoctrineId.pipeline: '前工程×2',
          DoctrineId.geoFit: '同地形×3',
          DoctrineId.compactCore: '★中心+周囲',
          DoctrineId.corridor: '直線×5',
        },
      );
      expect(doctrinePartialTag(DoctrineId.corridor), '途×4');
      expect(doctrinePartialTag(DoctrineId.compactCore), isNull);
      expect(doctrineBonusBadge(DoctrineId.zoning), '＋1.15');
      for (final id in DoctrineId.values) {
        expect(doctrineCostTag(id), id == DoctrineId.zoning ? '消費控えめ' : isNull);
      }
    });

    test('適合数は、途中のない条件では満額だけを示す', () {
      final after = projection(
        newWorld(),
        const TurnPlan(doctrineId: DoctrineId.greenBelt),
      ).after;
      expect(doctrineCountBadge(after, DoctrineId.greenBelt), '◎4 △1');
      final compact = DoctrineEvaluator.evaluate(
        city: arcadia,
        districts: {7: residence, 8: workshop},
        doctrines: {DoctrineId.compactCore: 7},
      );
      expect(doctrineCountBadge(compact, DoctrineId.compactCore), '◎2');
    });

    test('計画の問題は、どれも8文字以内で示す', () {
      for (final issue in TurnPlanIssue.values) {
        expect(shortIssueText(issue), isNotEmpty);
        expect(shortIssueText(issue).length, lessThanOrEqualTo(8));
      }
      expect(shortIssueText(TurnPlanIssue.terrainNotAllowed), '氷・鉱床のみ');
      expect(shortIssueText(TurnPlanIssue.districtLimitReached), '上限15');
    });

    test('満額に足りない数と、そもそも対象外の地区を区別する', () {
      final plots = DoctrineEvaluator.evaluate(
        city: arcadia,
        districts: {8: workshop, 9: powerPlant, 24: residence},
        doctrines: {
          DoctrineId.pipeline: null,
          DoctrineId.compactCore: 8,
          DoctrineId.geoFit: null,
        },
      ).plots;
      String? tag(int plot, DoctrineId id) => shortMissingTag(
        plots[plot]!.effects.firstWhere((effect) => effect.id == id),
        plots[plot]!.type,
      );
      expect(tag(9, DoctrineId.pipeline), '対象外');
      expect(tag(8, DoctrineId.pipeline), '残1');
      expect(tag(24, DoctrineId.compactCore), '範囲外');
      expect(tag(8, DoctrineId.compactCore), isNull);
      // Every plot of this city lies among other ground to some degree.
      final ground = plots.entries.firstWhere(
        (plot) => plot.value.effects.any(
          (effect) =>
              effect.id == DoctrineId.geoFit && effect.missingForFull > 0,
        ),
      );
      final missing = ground.value.effects
          .firstWhere((effect) => effect.id == DoctrineId.geoFit)
          .missingForFull;
      expect(tag(ground.key, DoctrineId.geoFit), '地形−$missing');
    });

    test('特化インフラは、発動前は進み具合、発動後は効果を示す', () {
      PlotMultiplier first(int count) => DoctrineEvaluator.evaluate(
        city: plainCity,
        districts: all(List.generate(count, (i) => i), residence),
        doctrines: {DoctrineId.geoFit: null},
      ).plots[0]!;
      expect(shortSpecializationTag(first(2)), '特化 2/5');
      expect(shortSpecializationTag(first(5)), '特化 5 ＋11% −6%');
    });

    test('建設の計画と周囲への影響は、詳細の文と同じ内容を示す', () {
      expect(shortConstructionTag(null, replaced: null), '無建設');
      const order = TurnConstruction(plotIndex: 7, type: greenhouse);
      expect(shortConstructionTag(order, replaced: null), '#8 温室 新設');
      expect(shortConstructionTag(order, replaced: workshop), '#8 工房→温室');

      var changed = false;
      for (var turns = 0; turns < recordedRoute.length; turns++) {
        final result = projection(playRoute(turns), recordedRoute[turns]);
        final (:up, :down) = influenceCounts(result);
        final text = influenceText(result);
        expect(text.contains('$up区画が上昇'), up > 0);
        expect(text.contains('$down区画が低下'), down > 0);
        changed |= up + down > 0;
      }
      expect(changed, isTrue);
    });

    test('不足は、量と影響を短く示す', () {
      String tag(TurnShortageKind kind, int rate) => shortShortageTag(
        TurnShortage(kind: kind, amount: 300, ratePpm: rate),
      );
      expect(tag(TurnShortageKind.workers, 910000), '−0.3万 91%');
      expect(tag(TurnShortageKind.power, 800000), '−0.3 80%');
      expect(tag(TurnShortageKind.water, 500000), '−0.3 50%');
      expect(tag(TurnShortageKind.water, 1000000), '−0.3');
      expect(tag(TurnShortageKind.food, 1000000), '−0.3 入居停止');
      expect(tag(TurnShortageKind.equipment, 1000000), '−0.3 維持不足');
      expect(shortShortageHeadline(TurnShortageKind.workers), '働き手が不足中！');
      expect(formatTurnsLeftShort(4400, -1000), '残4T');
      expect(formatTurnsLeftShort(4400, 0), isNull);
    });

    test('建物による変化は、項目とラベルなしの数値を持つ', () {
      TurnLedger ledger(TurnPlan plan) =>
          projection(newWorld(), plan).report.ledger;
      final changes = ledgerChanges(
        ledger(TurnPlan.empty),
        ledger(build(10, residence)),
      );
      expect(
        changes.map((change) => change.field).toSet().length,
        changes.length,
      );
      final capacity = changes.first;
      expect(capacity.field, TurnLedgerField.capacity);
      for (final change in changes) {
        expect(change.compactText, '${change.before}→${change.after}');
        expect(
          change.text,
          '${change.label} ${change.before} → ${change.after}',
        );
      }
    });

    test('掛け声は、どの結果でも18文字以内で状況に合う', () {
      for (var turns = 1; turns <= recordedRoute.length; turns++) {
        final state = playRoute(turns);
        final report = state.report!;
        final first = state.goalFirstMetTurn == report.turn;
        final headline = reportHeadline(report, goalFirstMet: first);
        expect(headline.length, lessThanOrEqualTo(18));
        expect(headline.contains('目標達成'), first);
        if (!first) {
          expect(headline.contains('不足'), report.ledger.shortages.isNotEmpty);
        }
        final advice = advisorHeadline(
          state,
          TurnResolver.forecast(state, state.plan),
          TurnResolver.outlook(state.city),
        );
        expect(advice.length, lessThanOrEqualTo(18));
      }
      final ended = playRoute(16);
      expect(resultHeadline(ended), '目標達成！お疲れさまでした！');
      expect(resultHeadline(newWorld()), 'お疲れさまでした、指揮官！');
      final start = newWorld();
      expect(
        advisorHeadline(
          start,
          TurnResolver.forecast(start, TurnPlan.empty),
          TurnResolver.outlook(start.city),
        ),
        '方針を選びましょう！',
      );
      final compact = playRoute(4)
          .copyWith(plan: const TurnPlan(doctrineId: DoctrineId.compactCore));
      final forecast = TurnResolver.forecast(compact, compact.plan);
      expect(forecast.issue, TurnPlanIssue.compactCenterRequired);
      expect(
        advisorHeadline(compact, forecast, TurnResolver.outlook(compact.city)),
        '★中心を決めましょう！',
      );
    });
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
