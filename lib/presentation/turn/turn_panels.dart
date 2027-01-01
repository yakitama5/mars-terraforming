import 'package:flutter/material.dart';

import '../../domain/turn/turn_resolver.dart';
import '../mission_adviser.dart';
import '../mission_dialogue.dart';
import 'turn_format.dart';
import 'turn_hud_theme.dart';
import 'turn_iconic_widgets.dart';

String _workersFact(TurnLedger ledger) =>
    '働き手 必要 ${formatPeople(ledger.workersRequired)}、'
    '手の空いた住民 ${formatPeople(ledger.idleResidents)}'
    '${ledger.workerShortage > 0 ? '、不足' : ''}';

String _powerFact(TurnLedger ledger) =>
    '電力 収支 ${formatBalance(ledger.powerBalance)}、'
    '発電 ${formatTenths(ledger.powerGenerated)}、'
    '必要 ${formatTenths(ledger.powerDemand)}';

String _residentsFact(TurnLedger ledger) =>
    '住民 ${formatPeople(ledger.residentsBefore)} → '
    '${formatPeople(ledger.residentsAfter)}';

String _capacityFact(TurnLedger ledger) =>
    '定員 ${formatPeople(ledger.capacity)}';

/// The three stocks in the order they are always shown.
List<({TurnResourceKind kind, int balance, int before, int after})> _stocks(
  TurnLedger ledger,
) => [
  (
    kind: TurnResourceKind.water,
    balance: ledger.waterBalance,
    before: ledger.stocksBefore.water,
    after: ledger.stocksAfter.water,
  ),
  (
    kind: TurnResourceKind.food,
    balance: ledger.foodBalance,
    before: ledger.stocksBefore.food,
    after: ledger.stocksAfter.food,
  ),
  (
    kind: TurnResourceKind.equipment,
    balance: ledger.equipmentBalance,
    before: ledger.stocksBefore.equipment,
    after: ledger.stocksAfter.equipment,
  ),
];

String _stockFact(
  ({TurnResourceKind kind, int balance, int before, int after}) stock,
) => [
  '${turnResourceName(stock.kind)} 収支 ${formatBalance(stock.balance)}',
  '在庫 ${formatTenths(stock.before)} → ${formatTenths(stock.after)}',
  ?formatTurnsLeft(stock.before, stock.balance),
].join('、');

/// What the chips of [TurnLedgerView] stand for, in words.
List<String> ledgerDetailLines(TurnLedger ledger) => [
  '${_residentsFact(ledger)}（${_capacityFact(ledger)}）',
  _workersFact(ledger),
  for (final stock in _stocks(ledger)) _stockFact(stock),
  _powerFact(ledger),
  for (final shortage in ledger.shortages) '${shortageText(shortage)}。',
];

HudMetricTone _deficit(int balance) =>
    balance < 0 ? HudMetricTone.warning : HudMetricTone.neutral;

/// One turn's flows, exactly as the domain calculated them.
class TurnLedgerView extends StatelessWidget {
  const TurnLedgerView({super.key, required this.ledger, this.compact = false});
  final TurnLedger ledger;

  /// Only the four balances and what is short.
  final bool compact;

  @override
  Widget build(BuildContext context) => TurnResourceChipWrap(
    children: [
      if (!compact) ...[
        TurnResourceDeltaChip(
          kind: TurnResourceKind.residents,
          before: formatTenths(ledger.residentsBefore),
          after: '${formatTenths(ledger.residentsAfter)}万',
          tone: HudMetricTone.neutral,
          showTrendMark: false,
          semanticLabel: _residentsFact(ledger),
        ),
        TurnResourceChip(
          kind: TurnResourceKind.capacity,
          value: '定${formatTenths(ledger.capacity)}万',
          semanticLabel: _capacityFact(ledger),
        ),
        TurnResourceChip(
          kind: TurnResourceKind.workers,
          value: '必${formatTenths(ledger.workersRequired)}万',
          subValue: ledger.workerShortage > 0
              ? '不足'
              : '余${formatTenths(ledger.idleResidents)}万',
          tone: _deficit(-ledger.workerShortage),
          semanticLabel: _workersFact(ledger),
        ),
      ],
      for (final stock in _stocks(ledger))
        TurnResourceChip(
          kind: stock.kind,
          value: formatBalance(stock.balance),
          subValue: _joined([
            if (!compact)
              '${formatTenths(stock.before)}→${formatTenths(stock.after)}',
            ?formatTurnsLeftShort(stock.before, stock.balance),
          ]),
          tone: _deficit(stock.balance),
          semanticLabel: _stockFact(stock),
        ),
      TurnResourceChip(
        kind: TurnResourceKind.power,
        value: formatBalance(ledger.powerBalance),
        subValue: compact
            ? null
            : '${formatTenths(ledger.powerGenerated)}/'
                  '${formatTenths(ledger.powerDemand)}',
        tone: _deficit(ledger.powerBalance),
        semanticLabel: _powerFact(ledger),
      ),
      for (final shortage in ledger.shortages)
        TurnResourceChip.shortage(shortage),
    ],
  );

  static String? _joined(List<String> parts) =>
      parts.isEmpty ? null : parts.join(' ');
}

/// Something to read at a glance, with a `?` at its end.
class TurnInfoRow extends StatelessWidget {
  const TurnInfoRow({super.key, required this.toggle, required this.child});
  final Widget toggle, child;

  @override
  Widget build(BuildContext context) => Row(
    children: [
      Expanded(child: child),
      toggle,
    ],
  );
}

/// The heading of a part of a panel. Its full name is read aloud.
class TurnShortHeading extends StatelessWidget {
  const TurnShortHeading(this.text, {super.key, this.semanticsLabel});
  final String text;
  final String? semanticsLabel;

  @override
  Widget build(BuildContext context) => Text(
    text,
    semanticsLabel: semanticsLabel,
    style: const TextStyle(
      fontSize: 14,
      fontWeight: FontWeight.w700,
      color: hudTitanium,
    ),
  );
}

/// A heading, the chips of one turn and, behind a `?`, the same in words.
class TurnLedgerSection extends StatefulWidget {
  const TurnLedgerSection({
    super.key,
    required this.id,
    required this.title,
    required this.spokenTitle,
    required this.worldId,
    required this.turn,
    required this.ledger,
    this.compact = false,
  });
  final String id, title, spokenTitle;

  /// Whose figures these are; the details fold once they are another turn's.
  final String worldId;
  final int turn;
  final TurnLedger ledger;
  final bool compact;

  @override
  State<TurnLedgerSection> createState() => _TurnLedgerSectionState();
}

class _TurnLedgerSectionState extends State<TurnLedgerSection> {
  bool _expanded = false;

  @override
  void didUpdateWidget(covariant TurnLedgerSection oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.id != widget.id ||
        oldWidget.title != widget.title ||
        oldWidget.spokenTitle != widget.spokenTitle ||
        oldWidget.worldId != widget.worldId ||
        oldWidget.turn != widget.turn) {
      _expanded = false;
    }
  }

  @override
  Widget build(BuildContext context) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      TurnInfoRow(
        toggle: TurnInfoToggleButton(
          id: widget.id,
          subject: widget.spokenTitle,
          expanded: _expanded,
          onToggle: () => setState(() => _expanded = !_expanded),
        ),
        child: TurnShortHeading(
          widget.title,
          semanticsLabel: widget.spokenTitle,
        ),
      ),
      TurnLedgerView(ledger: widget.ledger, compact: widget.compact),
      TurnExpandableDetail(
        id: widget.id,
        expanded: _expanded,
        lines: [widget.spokenTitle, ...ledgerDetailLines(widget.ledger)],
      ),
    ],
  );
}

/// The goal as it will stand once the plan is confirmed.
class TurnGoalView extends StatefulWidget {
  const TurnGoalView({super.key, required this.state, required this.forecast});
  final TurnGameState state;
  final TurnForecast forecast;

  @override
  State<TurnGoalView> createState() => _TurnGoalViewState();
}

class _TurnGoalViewState extends State<TurnGoalView> {
  bool _expanded = false;

  @override
  void didUpdateWidget(covariant TurnGoalView oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.state.turn != widget.state.turn ||
        oldWidget.state.worldId != widget.state.worldId) {
      _expanded = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = widget.state;
    final projection = widget.forecast.projection!;
    final residents = projection.nextState.city.residents;
    final gaps = TurnResolver.goalGaps(
      scenario: state.scenario,
      residents: residents,
      outlook: projection.outlook,
    );
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        TurnInfoRow(
          toggle: TurnInfoToggleButton(
            id: 'balance-goal',
            subject: '試作目標',
            expanded: _expanded,
            onToggle: () => setState(() => _expanded = !_expanded),
          ),
          child: TurnGoalGaugeChip(
            residents: residents,
            scenario: state.scenario,
            outlook: projection.outlook,
            goalFirstMetTurn: state.goalFirstMetTurn,
            projected: true,
          ),
        ),
        TurnExpandableDetail(
          id: 'balance-goal',
          expanded: _expanded,
          lines: [
            '試作目標：$goalText',
            if (gaps.isEmpty)
              '確定すると条件を満たします'
            else
              for (final gap in gaps) '・${goalGapText(gap)}',
          ],
        ),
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
    this.spokenTitle,
  });
  final String title;

  /// Read aloud instead of an abbreviated [title].
  final String? spokenTitle;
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
                semanticsLabel: spokenTitle,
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

class TurnForecastDialog extends StatefulWidget {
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
  State<TurnForecastDialog> createState() => _TurnForecastDialogState();
}

class _TurnForecastDialogState extends State<TurnForecastDialog> {
  bool _expanded = false;

  @override
  void didUpdateWidget(covariant TurnForecastDialog oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.state.turn != widget.state.turn ||
        oldWidget.state.worldId != widget.state.worldId) {
      _expanded = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = widget.state, forecast = widget.forecast;
    final projection = forecast.projection!;
    final construction = state.plan.construction;
    final target = construction?.plotIndex;
    final replaced = target == null ? null : state.city.districts[target];
    final multiplier = target == null ? null : projection.after.plots[target];
    final center = state.plan.compactCenter;
    return TurnDialogCard(
      title: 'T${state.turn} 予測',
      spokenTitle: '${state.turn}ターン目の予測',
      notice: widget.notice,
      actions: [
        OutlinedButton(
          key: const Key('turn-forecast-close'),
          onPressed: widget.enabled ? widget.onClose : null,
          child: const Text('戻る', semanticsLabel: '計画に戻る'),
        ),
        FilledButton(
          key: const Key('turn-forecast-confirm'),
          onPressed: widget.enabled && forecast.issue == null
              ? widget.onConfirm
              : null,
          child: const Text('確定', semanticsLabel: '確定する'),
        ),
      ],
      children: [
        TurnInfoRow(
          toggle: TurnInfoToggleButton(
            id: 'forecast',
            subject: '予測',
            expanded: _expanded,
            onToggle: () => setState(() => _expanded = !_expanded),
          ),
          child: TurnResourceChipWrap(
            children: [
              TurnTagChip(
                shortConstructionTag(construction, replaced: replaced),
                icon: Icons.construction,
                iconColor: hudAmberBright,
                semanticLabel: constructionText(
                  construction,
                  replaced: replaced,
                ),
              ),
              if (multiplier != null)
                TurnTagChip(
                  formatMultiplier(multiplier.outputPpm),
                  semanticLabel:
                      '${plotName(target!)}の倍率'
                      '${formatMultiplier(multiplier.outputPpm)}',
                ),
              if (state.plan.doctrineId case final id?)
                TurnTagChip(
                  '${doctrineName(id)}${center == null ? '' : ' ★#${center + 1}'}',
                  icon: Icons.auto_awesome_outlined,
                  iconColor: hudAmberBright,
                  semanticLabel: doctrinePlanText(state.plan),
                ),
              ...influenceChips(projection),
              if (forecast.issue case final issue?)
                TurnTagChip(
                  shortIssueText(issue),
                  tone: HudMetricTone.warning,
                  semanticLabel: _issue(issue),
                ),
            ],
          ),
        ),
        TurnExpandableDetail(
          id: 'forecast',
          expanded: _expanded,
          lines: [
            constructionText(construction, replaced: replaced),
            ?doctrinePlanText(state.plan),
            if (forecast.issue case final issue?) _issue(issue),
            '周囲への影響：${influenceText(projection)}',
          ],
        ),
        TurnLedgerSection(
          id: 'forecast-now',
          title: '今T',
          spokenTitle: 'このターンの見込み（確定した場合）',
          worldId: state.worldId,
          turn: state.turn,
          ledger: projection.report.ledger,
        ),
        TurnLedgerSection(
          id: 'forecast-next',
          title: '次T（無建設）',
          spokenTitle: '次のターンの見込み（何も建てない場合）',
          worldId: state.worldId,
          turn: state.turn,
          ledger: projection.outlook,
          compact: true,
        ),
        const SizedBox(height: 4),
        TurnGoalView(state: state, forecast: forecast),
      ],
    );
  }

  static String _issue(TurnPlanIssue issue) =>
      '${issueText(issue)}（以下はドクトリンを含まない見込みです）';
}

/// How many other districts gain or lose by the plan; nothing if none does.
List<Widget> influenceChips(TurnProjection projection) {
  final (:up, :down) = influenceCounts(projection);
  return [
    if (up > 0)
      TurnTagChip(
        '周囲 ▲$up',
        tone: HudMetricTone.positive,
        semanticLabel: '周囲の$up区画で倍率が上昇',
      ),
    if (down > 0) TurnTagChip('周囲 ▼$down', semanticLabel: '周囲の$down区画で倍率が低下'),
  ];
}

/// Luna speaking above the city; used for the opening, reports and the result.
/// She only calls out; chips carry the figures and a `?` the whole text.
class TurnLunaOverlay extends StatefulWidget {
  const TurnLunaOverlay({
    super.key,
    required this.title,
    required this.text,
    required this.expression,
    required this.actions,
    required this.notice,
    this.summary,
    this.detailText,
  });
  final String title, text;
  final MinaExpression expression;
  final List<Widget> actions;
  final TurnSaveNotice notice;

  /// Chips between the speech and the buttons.
  final Widget? summary;

  /// Takes the place of [text], which scrolls by itself, once the `?` is
  /// tapped. Joining both would push its first line out of a low bubble.
  final String? detailText;

  @override
  State<TurnLunaOverlay> createState() => _TurnLunaOverlayState();
}

class _TurnLunaOverlayState extends State<TurnLunaOverlay> {
  bool _expanded = false;

  @override
  void didUpdateWidget(covariant TurnLunaOverlay oldWidget) {
    super.didUpdateWidget(oldWidget);
    // The result follows the last report in the same place.
    if (oldWidget.title != widget.title ||
        oldWidget.detailText != widget.detailText) {
      _expanded = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    // Large text leaves the speech as little room as a low screen does.
    final low =
        MediaQuery.sizeOf(context).height < 420 ||
        MediaQuery.textScalerOf(context).scale(10) > 15;
    final detail = widget.detailText;
    return Center(
      child: ConstrainedBox(
        constraints: const BoxConstraints(maxWidth: 860),
        child: MissionDialogue(
          title: widget.title,
          text: _expanded && detail != null ? detail : widget.text,
          expression: widget.expression,
          dialogueKey: widget.title,
          actions: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              // On a low screen, a failed save needs the room for itself.
              if (widget.summary case final summary?
                  when !(low && widget.notice.onRetry != null)) ...[
                ConstrainedBox(
                  constraints: BoxConstraints(maxHeight: low ? 64 : 92),
                  child: SingleChildScrollView(
                    key: const Key('turn-overlay-summary'),
                    child: summary,
                  ),
                ),
                const SizedBox(height: 6),
              ],
              if (widget.notice.isVisible) ...[
                widget.notice,
                const SizedBox(height: 6),
              ],
              Row(
                children: [
                  if (detail != null)
                    TurnInfoToggleButton(
                      id: 'overlay',
                      subject: widget.title,
                      expanded: _expanded,
                      onToggle: () => setState(() => _expanded = !_expanded),
                    ),
                  Expanded(
                    child: Wrap(
                      alignment: WrapAlignment.end,
                      spacing: 8,
                      runSpacing: 6,
                      children: widget.actions,
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      ),
    );
  }
}

TurnGoalGaugeChip _cityGauge(TurnGameState state) => TurnGoalGaugeChip(
  residents: state.city.residents,
  scenario: state.scenario,
  outlook: TurnResolver.outlook(state.city),
  goalFirstMetTurn: state.goalFirstMetTurn,
  compact: true,
);

class TurnOpeningSummary extends StatelessWidget {
  const TurnOpeningSummary({super.key, required this.state});
  final TurnGameState state;

  @override
  Widget build(BuildContext context) {
    final scenario = state.scenario;
    return TurnResourceChipWrap(
      children: [
        TurnTagChip(
          'T${scenario.firstTurn}→T${scenario.lastTurn}',
          icon: Icons.schedule_outlined,
          semanticLabel:
              '${scenario.firstTurn}ターン目から${scenario.lastTurn}ターン目まで',
        ),
        const TurnTagChip(
          '1地区/T',
          icon: Icons.construction,
          semanticLabel: '1ターンに建てられる地区は1つ',
        ),
        const TurnTagChip(
          '方針選択',
          icon: Icons.auto_awesome_outlined,
          iconColor: hudAmberBright,
          semanticLabel: 'まずドクトリンを1つ選択',
        ),
        _cityGauge(state),
      ],
    );
  }
}

Widget _orderChip(TurnReport report) {
  final order = report.plan.construction;
  return TurnTagChip(
    shortConstructionTag(order, replaced: report.replacedType),
    icon: Icons.construction,
    iconColor: hudAmberBright,
    semanticLabel:
        '${report.turn}ターン目、'
        '${constructionText(order, replaced: report.replacedType)}',
  );
}

class TurnReportSummary extends StatelessWidget {
  const TurnReportSummary({
    super.key,
    required this.report,
    required this.goalFirstMet,
  });
  final TurnReport report;
  final bool goalFirstMet;

  @override
  Widget build(BuildContext context) {
    final ledger = report.ledger;
    final before = formatTenths(ledger.residentsBefore);
    final after = formatTenths(ledger.residentsAfter);
    return TurnResourceChipWrap(
      children: [
        if (goalFirstMet)
          const TurnTagChip(
            '初達成 ✓',
            icon: Icons.flag_rounded,
            tone: HudMetricTone.positive,
            semanticLabel: '試作目標を初めて達成',
          ),
        for (final shortage in ledger.shortages)
          TurnResourceChip.shortage(shortage),
        _orderChip(report),
        if (report.plan.doctrineId case final id?)
          TurnTagChip(
            doctrineName(id),
            icon: Icons.auto_awesome_outlined,
            iconColor: hudAmberBright,
            semanticLabel: doctrinePlanText(report.plan),
          ),
        TurnResourceDeltaChip(
          kind: TurnResourceKind.residents,
          before: before,
          after: '$after万',
          tone: ledger.residentsAfter > ledger.residentsBefore
              ? HudMetricTone.positive
              : HudMetricTone.neutral,
          showTrendMark: before != after,
          semanticLabel: _residentsFact(ledger),
        ),
        for (final stock in _stocks(ledger))
          TurnResourceDeltaChip(
            kind: stock.kind,
            before: formatTenths(stock.before),
            after: formatTenths(stock.after),
            tone: stock.balance < 0
                ? HudMetricTone.warning
                : stock.balance > 0
                ? HudMetricTone.positive
                : HudMetricTone.neutral,
            showTrendMark: stock.balance != 0,
            semanticLabel: _stockFact(stock),
          ),
        TurnResourceChip(
          kind: TurnResourceKind.power,
          value: formatBalance(ledger.powerBalance),
          tone: _deficit(ledger.powerBalance),
          semanticLabel: _powerFact(ledger),
        ),
      ],
    );
  }
}

class TurnResultSummary extends StatelessWidget {
  const TurnResultSummary({super.key, required this.state});
  final TurnGameState state;

  @override
  Widget build(BuildContext context) {
    final met = state.goalFirstMetTurn;
    final built = state.city.districts.length;
    return TurnResourceChipWrap(
      children: [
        TurnTagChip(
          met == null ? '未達' : 'T$met達成 ✓',
          icon: met == null ? Icons.outlined_flag : Icons.flag_rounded,
          tone: met == null ? HudMetricTone.neutral : HudMetricTone.positive,
          semanticLabel: met == null ? '試作目標は未達' : '試作目標を$metターン目に達成',
        ),
        TurnResourceChip(
          kind: TurnResourceKind.residents,
          value: '${formatTenths(state.city.residents)}万',
          semanticLabel: '住民 ${formatPeople(state.city.residents)}',
        ),
        TurnTagChip(
          '$built/${state.scenario.districtLimit}',
          icon: Icons.apartment_outlined,
          semanticLabel: '地区 $built か所、上限 ${state.scenario.districtLimit}',
        ),
        _cityGauge(state),
      ],
    );
  }
}

class TurnAdvisorSummary extends StatelessWidget {
  const TurnAdvisorSummary({
    super.key,
    required this.state,
    required this.forecast,
    required this.ledger,
  });
  final TurnGameState state;
  final TurnForecast forecast;

  /// This turn's flows, including the current plan.
  final TurnLedger ledger;

  @override
  Widget build(BuildContext context) => TurnResourceChipWrap(
    children: [
      if (forecast.issue case final issue?
          when !state.isEnded && issue.isIncomplete)
        TurnTagChip(
          shortIssueText(issue),
          icon: Icons.auto_awesome_outlined,
          iconColor: hudAmberBright,
          semanticLabel: issueText(issue),
        ),
      if (ledger.shortages.isEmpty)
        const TurnTagChip(
          '不足なし',
          icon: Icons.check_rounded,
          tone: HudMetricTone.positive,
        )
      else
        for (final shortage in ledger.shortages)
          TurnResourceChip.shortage(shortage),
      _cityGauge(state),
      if (state.report case final report?) _orderChip(report),
    ],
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
      '試作目標まで：${gaps.map((gap) => goalGapText(gap)).join('、')}。',
    if (report != null) ...[
      '',
      '【${report.turn}ターン目の報告】',
      reportText(report, goalFirstMet: state.goalFirstMetTurn == report.turn),
    ],
  ].join('\n');
}
