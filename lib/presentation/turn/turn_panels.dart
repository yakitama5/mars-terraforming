import 'package:flutter/material.dart';

import '../../domain/turn/turn_resolver.dart';
import '../mission_adviser.dart';
import '../mission_dialogue.dart';
import 'turn_format.dart';
import 'turn_hud_theme.dart';

/// One turn's flows, exactly as the domain calculated them.
class TurnLedgerView extends StatelessWidget {
  const TurnLedgerView({super.key, required this.ledger});
  final TurnLedger ledger;

  @override
  Widget build(BuildContext context) {
    final before = ledger.stocksBefore, after = ledger.stocksAfter;
    String flow(int balance, int from, int to) => [
      formatBalance(balance),
      '在庫 ${formatTenths(from)} → ${formatTenths(to)}',
      ?formatTurnsLeft(from, balance),
    ].join('、');
    Color? tone(int balance) => balance < 0 ? hudCoral : null;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        HudFact(
          Icons.people_outline,
          '住民',
          '${formatPeople(ledger.residentsBefore)} → '
              '${formatPeople(ledger.residentsAfter)}'
              '（定員 ${formatPeople(ledger.capacity)}）',
        ),
        HudFact(
          Icons.engineering_outlined,
          '働き手',
          '必要 ${formatPeople(ledger.workersRequired)}、'
              '手の空いた住民 ${formatPeople(ledger.idleResidents)}',
        ),
        HudFact(
          Icons.water_drop_outlined,
          '水',
          flow(ledger.waterBalance, before.water, after.water),
          color: tone(ledger.waterBalance),
        ),
        HudFact(
          Icons.eco_outlined,
          '食料',
          flow(ledger.foodBalance, before.food, after.food),
          color: tone(ledger.foodBalance),
        ),
        HudFact(
          Icons.precision_manufacturing_outlined,
          '機材',
          flow(ledger.equipmentBalance, before.equipment, after.equipment),
          color: tone(ledger.equipmentBalance),
        ),
        HudFact(
          Icons.bolt_outlined,
          '電力',
          '${formatBalance(ledger.powerBalance)}'
              '（発電 ${formatTenths(ledger.powerGenerated)}／'
              '必要 ${formatTenths(ledger.powerDemand)}）',
          color: tone(ledger.powerBalance),
        ),
        for (final shortage in ledger.shortages)
          HudOutcome(shortageText(shortage), tone: HudMetricTone.warning),
      ],
    );
  }
}

class TurnGoalView extends StatelessWidget {
  const TurnGoalView({super.key, required this.state, required this.forecast});
  final TurnGameState state;
  final TurnForecast forecast;

  @override
  Widget build(BuildContext context) {
    final projection = forecast.projection!;
    final gaps = TurnResolver.goalGaps(
      scenario: state.scenario,
      residents: projection.nextState.city.residents,
      outlook: projection.outlook,
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        HudHeading('試作目標', goalText),
        if (gaps.isEmpty)
          const HudOutcome('確定すると条件を満たします', tone: HudMetricTone.positive)
        else
          for (final gap in gaps)
            HudOutcome(goalGapText(gap), tone: HudMetricTone.neutral),
      ],
    );
  }
}

/// Shows that a command is being stored or that nothing was changed by it.
class TurnSaveNotice extends StatelessWidget {
  const TurnSaveNotice({super.key, required this.busy, required this.onRetry});
  final bool busy;

  /// Set only after a failed save.
  final VoidCallback? onRetry;

  bool get isVisible => busy || onRetry != null;

  @override
  Widget build(BuildContext context) {
    if (busy) {
      return Semantics(liveRegion: true, child: const Text('保存中'));
    }
    if (onRetry == null) return const SizedBox.shrink();
    return Row(
      children: [
        Expanded(
          child: Semantics(
            liveRegion: true,
            child: const Text(
              '保存できませんでした。前の状態を保持しています',
              style: TextStyle(color: hudCoral, fontSize: 12),
            ),
          ),
        ),
        const SizedBox(width: 8),
        OutlinedButton(
          key: const Key('turn-retry'),
          onPressed: onRetry,
          child: const Text('再試行'),
        ),
      ],
    );
  }
}

/// A bounded card above the city. Its actions stay visible while it scrolls.
class TurnDialogCard extends StatelessWidget {
  const TurnDialogCard({
    super.key,
    required this.title,
    required this.actions,
    required this.notice,
    required this.children,
  });
  final String title;
  final List<Widget> children, actions;
  final TurnSaveNotice notice;

  @override
  Widget build(BuildContext context) => Center(
    child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 620),
      child: HudGlassSurface(
        panel: true,
        blurred: true,
        child: Padding(
          padding: const EdgeInsets.all(12),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                title,
                style: const TextStyle(
                  fontSize: 18,
                  height: 1.3,
                  fontWeight: FontWeight.w700,
                ),
              ),
              const SizedBox(height: 6),
              Flexible(
                child: SingleChildScrollView(
                  key: const Key('turn-dialog-scroll'),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: children,
                  ),
                ),
              ),
              const SizedBox(height: 8),
              if (notice.isVisible) ...[notice, const SizedBox(height: 6)],
              Wrap(
                alignment: WrapAlignment.end,
                spacing: 8,
                runSpacing: 6,
                children: actions,
              ),
            ],
          ),
        ),
      ),
    ),
  );
}

class TurnForecastDialog extends StatelessWidget {
  const TurnForecastDialog({
    super.key,
    required this.state,
    required this.forecast,
    required this.notice,
    required this.enabled,
    required this.onClose,
    required this.onConfirm,
  });
  final TurnGameState state;
  final TurnForecast forecast;
  final TurnSaveNotice notice;
  final bool enabled;
  final VoidCallback onClose, onConfirm;

  @override
  Widget build(BuildContext context) {
    final projection = forecast.projection!;
    final construction = state.plan.construction;
    final target = construction?.plotIndex;
    return TurnDialogCard(
      title: '${state.turn}ターン目の予測',
      notice: notice,
      actions: [
        OutlinedButton(
          key: const Key('turn-forecast-close'),
          onPressed: enabled ? onClose : null,
          child: const Text('計画に戻る'),
        ),
        FilledButton(
          key: const Key('turn-forecast-confirm'),
          onPressed: enabled && forecast.issue == null ? onConfirm : null,
          child: const Text('確定する'),
        ),
      ],
      children: [
        Text(
          constructionText(
            construction,
            replaced: target == null ? null : state.city.districts[target],
          ),
          style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700),
        ),
        if (doctrinePlanText(state.plan) case final text?) Text(text),
        if (forecast.issue case final issue?)
          HudOutcome(
            '${issueText(issue)}（以下はドクトリンを含まない見込みです）',
            tone: HudMetricTone.warning,
          ),
        if (target != null)
          Text(
            '${plotName(target)}の倍率 '
            '${formatMultiplier(projection.after.plots[target]!.outputPpm)}、'
            '周囲への影響：${influenceText(projection)}',
          )
        else if (projection.changedPlots.isNotEmpty)
          Text('倍率の変化：${influenceText(projection)}'),
        const SizedBox(height: 8),
        const HudHeading('このターン', '確定すると次の結果になります'),
        TurnLedgerView(ledger: projection.report.ledger),
        const SizedBox(height: 10),
        const HudHeading('次のターン', '何も建てない場合の見込み'),
        TurnLedgerView(ledger: projection.outlook),
        const SizedBox(height: 10),
        TurnGoalView(state: state, forecast: forecast),
      ],
    );
  }
}

/// Luna speaking above the city; used for the opening, reports and the result.
class TurnLunaOverlay extends StatelessWidget {
  const TurnLunaOverlay({
    super.key,
    required this.title,
    required this.text,
    required this.expression,
    required this.actions,
    required this.notice,
  });
  final String title, text;
  final MinaExpression expression;
  final List<Widget> actions;
  final TurnSaveNotice notice;

  @override
  Widget build(BuildContext context) => Center(
    child: ConstrainedBox(
      constraints: const BoxConstraints(maxWidth: 860),
      child: MissionDialogue(
        title: title,
        text: text,
        expression: expression,
        dialogueKey: title,
        actions: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (notice.isVisible) ...[notice, const SizedBox(height: 6)],
            Wrap(
              alignment: WrapAlignment.end,
              spacing: 8,
              runSpacing: 6,
              children: actions,
            ),
          ],
        ),
      ),
    ),
  );
}

/// Luna's advice at any time: the last report, what is short or still to be
/// chosen, and what separates the city from the goal.
String advisorText(
  TurnGameState state,
  TurnForecast forecast,
  TurnLedger ledger,
) {
  final report = state.report;
  final gaps = TurnResolver.goalGaps(
    scenario: state.scenario,
    residents: state.city.residents,
    outlook: TurnResolver.outlook(state.city),
  );
  return [
    if (!state.isEnded && (forecast.issue?.isIncomplete ?? false))
      '${issueText(forecast.issue!)}。画面端のドクトリンのボタンから選べます。',
    if (ledger.shortages.isEmpty)
      '今のところ、資源の不足はありません。'
    else ...[
      state.isEnded ? '今の街の不足' : '今の計画での不足',
      for (final shortage in ledger.shortages) '・${shortageText(shortage)}。',
    ],
    if (gaps.isEmpty)
      '今の街は、試作目標を満たしています。'
    else
      '試作目標まで：${gaps.map(goalGapText).join('、')}。',
    if (report != null) ...[
      '',
      '【${report.turn}ターン目の報告】',
      reportText(report, goalFirstMet: state.goalFirstMetTurn == report.turn),
    ],
  ].join('\n');
}
