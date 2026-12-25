import 'package:flutter/material.dart';

import '../../domain/game_content.dart';
import '../../domain/turn/turn_resolver.dart';
import '../mission_dialogue.dart';
import '../mission_adviser.dart';
import '../strategy_widgets.dart';
import 'turn_format.dart';

/// Turn, goal, residents, flows and stocks. One line, scrolling sideways when
/// the screen or text size leaves no room.
class TurnStatusBar extends StatelessWidget {
  const TurnStatusBar({super.key, required this.state, required this.ledger});
  final TurnGameState state;

  /// This turn's flows, including the current plan.
  final TurnLedger ledger;

  @override
  Widget build(BuildContext context) {
    final stocks = state.city.stocks;
    final scenario = state.scenario;
    return SingleChildScrollView(
      key: const Key('turn-status-scroll'),
      scrollDirection: Axis.horizontal,
      child: Row(
        children: [
          _item(
            'ターン',
            state.isEnded ? '終了' : '${state.turn}',
            state.isEnded
                ? '全${scenario.lastTurn - scenario.firstTurn + 1}ターン'
                : '残り${scenario.endedTurn - state.turn}',
          ),
          _item(
            '試作目標',
            '住民${formatPeople(scenario.goalResidents)}',
            state.goalFirstMetTurn == null ? '未達' : '達成済み',
            semanticsLabel:
                '試作目標、$goalText、'
                '${state.goalFirstMetTurn == null ? '未達' : '${state.goalFirstMetTurn}ターン目に達成'}',
          ),
          _item(
            '住民',
            formatPeople(state.city.residents),
            '定員 ${formatPeople(ledger.capacity)}',
          ),
          _item('手の空いた住民', formatPeople(ledger.idleResidents), null),
          _stock('水', stocks.water, ledger.waterBalance),
          _stock('食料', stocks.food, ledger.foodBalance),
          _stock('機材', stocks.equipment, ledger.equipmentBalance),
          _item(
            '電力',
            formatBalance(ledger.powerBalance),
            ledger.powerBalance < 0 ? '不足' : null,
            warning: ledger.powerBalance < 0,
          ),
        ],
      ),
    );
  }

  Widget _stock(String name, int stock, int balance) => _item(
    name,
    '${formatTenths(stock)} (${formatBalance(balance)})',
    formatTurnsLeft(stock, balance),
    warning: balance < 0,
  );

  Widget _item(
    String label,
    String value,
    String? note, {
    bool warning = false,
    String? semanticsLabel,
  }) => Semantics(
    container: true,
    label: semanticsLabel ?? [label, value, ?note].join('、'),
    excludeSemantics: true,
    child: Padding(
      padding: const EdgeInsets.symmetric(horizontal: 5),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            note == null ? label : '$label $note',
            style: TextStyle(
              fontSize: 10,
              height: 1.2,
              color: warning ? strategyWarning : strategyMuted,
            ),
          ),
          Text(
            value,
            style: TextStyle(
              fontSize: 13,
              height: 1.3,
              fontWeight: FontWeight.w700,
              color: warning ? strategyWarning : strategyText,
            ),
          ),
        ],
      ),
    ),
  );
}

enum TurnPanelTab {
  plot('区画'),
  doctrine('ドクトリン'),
  balance('収支');

  const TurnPanelTab(this.label);
  final String label;
}

class TurnSidePanel extends StatelessWidget {
  const TurnSidePanel({
    super.key,
    required this.state,
    required this.current,
    required this.forecast,
    required this.tab,
    required this.selectedPlot,
    required this.enabled,
    required this.onTab,
    required this.onPlan,
    required this.onRestart,
  });
  final TurnGameState state;
  final CityMultipliers current;
  final TurnForecast forecast;
  final TurnPanelTab tab;
  final int selectedPlot;

  /// False while saving and after the last turn.
  final bool enabled;
  final ValueChanged<TurnPanelTab> onTab;
  final ValueChanged<TurnPlan> onPlan;

  /// Asks for confirmation before replacing the world; null while saving.
  final VoidCallback? onRestart;

  @override
  Widget build(BuildContext context) => Material(
    color: strategySurface,
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            for (final value in TurnPanelTab.values)
              Expanded(
                child: Semantics(
                  selected: value == tab,
                  button: true,
                  child: InkWell(
                    key: Key('turn-tab-${value.name}'),
                    onTap: () => onTab(value),
                    child: Container(
                      height: 44,
                      alignment: Alignment.center,
                      padding: const EdgeInsets.symmetric(horizontal: 6),
                      decoration: BoxDecoration(
                        color: value == tab ? strategySelected : null,
                        border: Border(
                          bottom: BorderSide(
                            width: value == tab ? 3 : 1,
                            color: value == tab ? strategyBlue : strategyLine,
                          ),
                        ),
                      ),
                      child: FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text(
                          value.label,
                          style: TextStyle(
                            fontWeight: value == tab
                                ? FontWeight.w700
                                : FontWeight.w400,
                          ),
                        ),
                      ),
                    ),
                  ),
                ),
              ),
          ],
        ),
        Expanded(
          child: SingleChildScrollView(
            key: ValueKey('turn-panel-${tab.name}'),
            padding: const EdgeInsets.all(10),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: switch (tab) {
                TurnPanelTab.plot => _plot(),
                TurnPanelTab.doctrine => _doctrine(),
                TurnPanelTab.balance => [
                  ..._balance(),
                  const SizedBox(height: 20),
                  OutlinedButton(
                    key: const Key('turn-restart'),
                    onPressed: onRestart,
                    child: const Text('はじめからやり直す'),
                  ),
                ],
              },
            ),
          ),
        ),
      ],
    ),
  );

  List<Widget> _plot() {
    final city = state.city.definition;
    final type = state.city.districts[selectedPlot];
    final before = current.plots[selectedPlot];
    final after = (forecast.after ?? current).plots[selectedPlot];
    final planned = state.plan.construction;
    final projection = forecast.projection;
    final isTarget = planned?.plotIndex == selectedPlot;
    return [
      StrategyHeading(
        '${plotName(selectedPlot)}  ${terrainName(city, selectedPlot)}',
        type == null ? '空き地' : districtName(type),
      ),
      if (after != null)
        StrategyCard(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                '${districtName(after.type)} '
                '${before == null || before.type != after.type ? formatMultiplier(after.outputPpm) : formatMultiplierChange(before.outputPpm, after.outputPpm)}',
                key: const Key('turn-plot-multiplier'),
                style: const TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.w700,
                ),
              ),
              if (isTarget && before != null)
                Text(
                  '建て替え前は${districtName(before.type)} '
                  '${formatMultiplier(before.outputPpm)}',
                ),
              const SizedBox(height: 6),
              if (after.effects.isEmpty)
                const Text('ドクトリンがないため、基本の倍率です')
              else
                for (final effect in after.effects)
                  _effectLine(effect, before, after.type),
              const SizedBox(height: 4),
              Text(specializationText(after)),
            ],
          ),
        ),
      if (planned != null && projection != null) ...[
        const SizedBox(height: 8),
        StrategyCard(
          selected: true,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(
                '計画：${constructionText(planned, replaced: state.city.districts[planned.plotIndex])}',
                style: const TextStyle(fontWeight: FontWeight.w700),
              ),
              Text('周囲への影響：${influenceText(projection)}'),
              for (final shortage in projection.report.ledger.shortages)
                StrategyOutcome(
                  shortageText(shortage),
                  tone: StrategyTone.warning,
                ),
              const SizedBox(height: 6),
              OutlinedButton(
                key: const Key('turn-remove-construction'),
                onPressed: enabled ? () => onPlan(_plan(null)) : null,
                child: const Text('建設を計画から外す'),
              ),
            ],
          ),
        ),
      ],
      if (!state.isEnded) ...[
        const SizedBox(height: 12),
        Text(
          type == null ? 'ここに建てる地区' : '建て替える地区',
          style: const TextStyle(fontWeight: FontWeight.w700),
        ),
        for (final candidate in TurnDistrictType.values)
          _districtOption(candidate),
      ],
    ];
  }

  Widget _effectLine(
    DoctrineEffect effect,
    PlotMultiplier? before,
    TurnDistrictType type,
  ) {
    final old = before?.type != type
        ? null
        : before!.effects.where((other) => other.id == effect.id).firstOrNull;
    final change = old == null || old.tier == effect.tier
        ? tierLabel(effect.tier)
        : '${tierLabel(old.tier)} → ${tierLabel(effect.tier)}';
    final notes = [
      if (effect.tier != DoctrineTier.none) formatBonus(effect.bonusPpm),
      ?missingText(effect, type),
    ];
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 2),
      child: Text(
        '${doctrineName(effect.id)}  $change'
        '${notes.isEmpty ? '' : '（${notes.join('、')}）'}',
      ),
    );
  }

  /// The doctrine choice of this turn survives a change of construction.
  TurnPlan _plan(TurnConstruction? construction) => TurnPlan(
    construction: construction,
    doctrineId: state.plan.doctrineId,
    compactCenter: state.plan.compactCenter,
  );

  Widget _districtOption(TurnDistrictType type) {
    final construction = TurnConstruction(plotIndex: selectedPlot, type: type);
    final definition = TurnGameContent.districts[type]!;
    final plan = _plan(construction);
    final preview = TurnResolver.forecast(state, plan);
    final after = preview.after?.plots[selectedPlot];
    final selected = state.plan.construction == construction;
    final terrain = state.city.definition.terrainAt(selectedPlot);
    return _OptionCard(
      key: Key('turn-build-${type.name}'),
      selected: selected,
      onTap: enabled && after != null && !selected ? () => onPlan(plan) : null,
      title: [
        definition.name,
        if (after != null) formatMultiplier(after.outputPpm),
        if (selected) '計画中',
      ].join('  '),
      lines: after == null
          ? [issueText(preview.issue!)]
          : [
              '基本の生産：${baseOutputText(type, definition.outputOn(terrain))}',
              '基本の維持：${upkeepText(definition)}',
            ],
    );
  }

  List<Widget> _doctrine() {
    final candidates = TurnResolver.doctrineCandidates(state);
    final next = state.scenario.doctrineTurns
        .where((turn) => turn > state.turn)
        .firstOrNull;
    return [
      if (candidates.isNotEmpty) ...[
        const StrategyHeading('ドクトリンを1つ選ぶ', '一度選ぶと、最後まで変えられません'),
        for (final id in candidates) _doctrineOption(id),
        if (state.plan.doctrineId == DoctrineId.compactCore) _centerPicker(),
        const SizedBox(height: 12),
      ],
      Text(
        '採用中のドクトリン',
        style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
      ),
      if (state.city.doctrines.isEmpty) const Text('まだありません'),
      for (final doctrine in state.city.doctrines) _ownedDoctrine(doctrine),
      const SizedBox(height: 8),
      if (next != null) Text('次に選べるのは$nextターン目です'),
      const Text('満額の地区が増えると効果が育ちます。途中の地区は数えません。'),
    ];
  }

  String _countText(CityMultipliers multipliers, DoctrineId id) =>
      '◎満額${multipliers.fullCounts[id]}地区・'
      '△途中${multipliers.partialCounts[id]}地区';

  Widget _doctrineOption(DoctrineId id) {
    final selected = state.plan.doctrineId == id;
    final plan = selected
        ? state.plan
        : TurnPlan(construction: state.plan.construction, doctrineId: id);
    final preview = TurnResolver.forecast(state, plan);
    final without = TurnResolver.forecast(
      state,
      TurnPlan(construction: state.plan.construction),
    ).report;
    final adopted = preview.issue == null ? preview.projection : null;
    return _OptionCard(
      key: Key('turn-doctrine-${id.name}'),
      selected: selected,
      onTap: enabled && !selected ? () => onPlan(plan) : null,
      title: '${doctrineName(id)}${selected ? '  選択中' : ''}',
      lines: [
        doctrineCondition(id),
        doctrineBonusText(id),
        if (adopted == null || without == null)
          '中心を選ぶと、当てはまる地区と必要量がわかります'
        else ...[
          '今の計画では ${_countText(adopted.after, id)}',
          doctrineDemandText(without.ledger, adopted.report.ledger),
        ],
      ],
    );
  }

  Widget _centerPicker() {
    final center = state.plan.compactCenter;
    return StrategyCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(
            center == null
                ? '中心にする区画を地図で選んでください'
                : 'コンパクトの中心：${plotName(center)}',
          ),
          const SizedBox(height: 6),
          FilledButton(
            key: const Key('turn-set-center'),
            onPressed: enabled && center != selectedPlot
                ? () => onPlan(
                    TurnPlan(
                      construction: state.plan.construction,
                      doctrineId: DoctrineId.compactCore,
                      compactCenter: selectedPlot,
                    ),
                  )
                : null,
            child: Text('${plotName(selectedPlot)}を中心にする'),
          ),
        ],
      ),
    );
  }

  Widget _ownedDoctrine(OwnedDoctrine doctrine) {
    final center = doctrine.centerPlot;
    return Padding(
      padding: const EdgeInsets.only(top: 8),
      child: StrategyCard(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              '${doctrineName(doctrine.id)}（${doctrine.acquiredTurn}ターン目）',
              style: const TextStyle(fontWeight: FontWeight.w700),
            ),
            Text(doctrineCondition(doctrine.id)),
            Text(doctrineBonusText(doctrine.id)),
            if (center != null) Text('中心：${plotName(center)}'),
            Text(
              '${_countText(current, doctrine.id)}、'
              '効果の育ち${formatMultiplier(current.growthPpm[doctrine.id]!)}',
            ),
          ],
        ),
      ),
    );
  }

  List<Widget> _balance() {
    final report = forecast.report;
    if (report == null) {
      return [
        const StrategyHeading('今の街の収支', 'このまま続けた場合の1ターン分'),
        TurnLedgerView(ledger: TurnResolver.outlook(state.city)),
      ];
    }
    return [
      const StrategyHeading('このターンの見込み', '今の計画を確定した場合'),
      TurnLedgerView(ledger: report.ledger),
      const SizedBox(height: 14),
      const StrategyHeading('次のターンの見込み', 'その次に何も建てない場合'),
      TurnLedgerView(ledger: forecast.outlook!),
      const SizedBox(height: 14),
      TurnGoalView(forecast: forecast, state: state),
    ];
  }
}

class _OptionCard extends StatelessWidget {
  const _OptionCard({
    super.key,
    required this.title,
    required this.lines,
    required this.selected,
    required this.onTap,
  });
  final String title;
  final List<String> lines;
  final bool selected;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: 8),
    child: MergeSemantics(
      child: Semantics(
        button: true,
        selected: selected,
        enabled: onTap != null,
        child: InkWell(
          onTap: onTap,
          child: ConstrainedBox(
            constraints: const BoxConstraints(minHeight: 44),
            child: StrategyCard(
              selected: selected,
              padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(
                    title,
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w700,
                      color: onTap == null && !selected
                          ? strategyMuted
                          : strategyText,
                    ),
                  ),
                  for (final line in lines)
                    Text(
                      line,
                      style: const TextStyle(
                        fontSize: 12,
                        color: strategyMuted,
                      ),
                    ),
                ],
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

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
    Color? tone(int balance) => balance < 0 ? strategyWarning : null;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        StrategyFact(
          '住民',
          '${formatPeople(ledger.residentsBefore)} → '
              '${formatPeople(ledger.residentsAfter)}'
              '（定員 ${formatPeople(ledger.capacity)}）',
        ),
        StrategyFact(
          '働き手',
          '必要 ${formatPeople(ledger.workersRequired)}、'
              '手の空いた住民 ${formatPeople(ledger.idleResidents)}',
        ),
        StrategyFact(
          '水',
          flow(ledger.waterBalance, before.water, after.water),
          color: tone(ledger.waterBalance),
        ),
        StrategyFact(
          '食料',
          flow(ledger.foodBalance, before.food, after.food),
          color: tone(ledger.foodBalance),
        ),
        StrategyFact(
          '機材',
          flow(ledger.equipmentBalance, before.equipment, after.equipment),
          color: tone(ledger.equipmentBalance),
        ),
        StrategyFact(
          '電力',
          '${formatBalance(ledger.powerBalance)}'
              '（発電 ${formatTenths(ledger.powerGenerated)}／'
              '必要 ${formatTenths(ledger.powerDemand)}）',
          color: tone(ledger.powerBalance),
        ),
        for (final shortage in ledger.shortages)
          Padding(
            padding: const EdgeInsets.only(top: 4),
            child: StrategyOutcome(
              shortageText(shortage),
              tone: StrategyTone.warning,
            ),
          ),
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
        StrategyHeading('試作目標', goalText),
        if (gaps.isEmpty)
          const StrategyOutcome('確定すると条件を満たします', tone: StrategyTone.benefit)
        else
          for (final gap in gaps)
            StrategyOutcome(goalGapText(gap), tone: StrategyTone.neutral),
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
              style: TextStyle(color: strategyWarning, fontSize: 12),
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

/// This turn's orders and the only place that starts a confirmation.
class TurnPlanBar extends StatelessWidget {
  const TurnPlanBar({
    super.key,
    required this.state,
    required this.issue,
    required this.notice,
    required this.enabled,
    required this.onClear,
    required this.onForecast,
    required this.onConfirm,
    required this.onResult,
  });
  final TurnGameState state;
  final TurnPlanIssue? issue;
  final TurnSaveNotice notice;
  final bool enabled;
  final VoidCallback onClear, onForecast, onConfirm, onResult;

  @override
  Widget build(BuildContext context) {
    final plan = state.plan;
    final construction = plan.construction;
    final text = state.isEnded
        ? '試作の最後のターンまで終わりました'
        : [
            constructionText(
              construction,
              replaced: construction == null
                  ? null
                  : state.city.districts[construction.plotIndex],
            ),
            ?doctrinePlanText(plan),
          ].join('、');
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: const BoxDecoration(
        color: strategyPanel,
        border: Border(top: BorderSide(color: strategyLine)),
      ),
      child: Row(
        children: [
          Expanded(
            child: notice.isVisible
                ? notice
                : Semantics(
                    label: '今回の計画：$text${_issue == null ? '' : '。$_issue'}',
                    excludeSemantics: true,
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        Text(
                          text,
                          key: const Key('turn-plan-text'),
                          maxLines: _issue == null ? 2 : 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            height: 1.25,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        if (_issue case final message?)
                          Text(
                            message,
                            maxLines: 1,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              fontSize: 12,
                              height: 1.25,
                              color: strategyWarning,
                            ),
                          ),
                      ],
                    ),
                  ),
          ),
          const SizedBox(width: 8),
          if (state.isEnded)
            FilledButton(
              key: const Key('turn-show-result'),
              onPressed: onResult,
              child: const Text('結果を見る'),
            )
          else ...[
            TextButton(
              key: const Key('turn-clear-plan'),
              onPressed: enabled && plan != TurnPlan.empty ? onClear : null,
              child: const Text('取り消す'),
            ),
            const SizedBox(width: 6),
            OutlinedButton(
              key: const Key('turn-forecast'),
              onPressed: enabled ? onForecast : null,
              child: const Text('予測'),
            ),
            const SizedBox(width: 6),
            FilledButton(
              key: const Key('turn-confirm'),
              onPressed: enabled && issue == null ? onConfirm : null,
              child: const Text('確定'),
            ),
          ],
        ],
      ),
    );
  }

  String? get _issue =>
      state.isEnded || issue == null ? null : issueText(issue!);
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
      child: Material(
        color: strategyPanel,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(4),
          side: const BorderSide(color: strategyLine),
        ),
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
          StrategyOutcome(
            '${issueText(issue)}（以下はドクトリンを含まない見込みです）',
            tone: StrategyTone.warning,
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
        const StrategyHeading('このターン', '確定すると次の結果になります'),
        TurnLedgerView(ledger: projection.report.ledger),
        const SizedBox(height: 10),
        const StrategyHeading('次のターン', '何も建てない場合の見込み'),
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
