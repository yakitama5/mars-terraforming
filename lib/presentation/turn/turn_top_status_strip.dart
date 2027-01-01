import 'package:flutter/material.dart';

import '../../application/turn/turn_hud_preferences_controller.dart';
import '../../domain/turn/turn_resolver.dart';
import 'turn_format.dart';
import 'turn_hud_slots.dart';
import 'turn_hud_theme.dart';
import 'turn_iconic_widgets.dart';
import 'turn_panels.dart';

/// Turn, goal, residents, stocks and power as icons with one figure each. Any
/// of them opens the details; names and changes are read aloud all the same.
/// The figures scroll sideways when there is no room.
class TurnTopStatusStrip extends StatelessWidget {
  const TurnTopStatusStrip({
    super.key,
    required this.state,
    required this.ledger,
    required this.preferences,
    required this.expanded,
    required this.onToggleExpanded,
    required this.onFuture,
  });
  final TurnGameState state;

  /// This turn's flows, including the current plan.
  final TurnLedger ledger;
  final TurnHudPreferences preferences;

  /// Whether the details are open.
  final bool expanded;
  final VoidCallback onToggleExpanded;
  final ValueChanged<String> onFuture;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final metrics = TurnHudMetrics.of(preferences.size);
      final height = constraints.maxHeight;
      // The glass is slimmer than the targets it carries.
      final slim = (metrics.topBarHeight - metrics.chipVisualHeight) / 2;
      final balances = turnStatusBadges(state, ledger);
      final attention =
          ledger.shortages.isNotEmpty ||
          balances.any((slot) => slot.tone == HudMetricTone.warning);
      final action = 'ステータス詳細を${expanded ? '閉じる' : '開く'}';
      return Align(
        alignment: Alignment.centerLeft,
        child: SizedBox(
          height: height,
          child: Stack(
            children: [
              Positioned.fill(
                top: slim,
                bottom: slim,
                child: HudGlassSurface(
                  radius: 999,
                  borderColor: expanded ? hudAmberBright : hudGlassBorder,
                  child: const SizedBox.expand(),
                ),
              ),
              Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const SizedBox(width: 8),
                  Flexible(
                    child: SingleChildScrollView(
                      key: const Key('turn-status-scroll'),
                      scrollDirection: Axis.horizontal,
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          for (final slot in [
                            ...turnProgressBadges(state),
                            ...balances,
                            if (preferences.showFutureSlots) ...futureTopBadges,
                          ])
                            _StatusChip(
                              key: Key('turn-chip-${slot.id.name}'),
                              slot: slot,
                              metrics: metrics,
                              action: action,
                              onTap: slot.phase == HudFeaturePhase.m2Future
                                  ? () => onFuture(slot.label)
                                  : onToggleExpanded,
                            ),
                        ],
                      ),
                    ),
                  ),
                  Padding(
                    padding: EdgeInsets.fromLTRB(4, slim + 6, 0, slim + 6),
                    child: const VerticalDivider(
                      width: 1,
                      thickness: 1,
                      color: hudGlassBorderStrong,
                    ),
                  ),
                  HudTouchTarget(
                    key: const Key('turn-status-expand-toggle'),
                    onTap: onToggleExpanded,
                    minHitSize: metrics.chipHitHeight,
                    toggled: expanded,
                    tooltip: action,
                    semanticLabel: [
                      action,
                      if (attention) '不足か赤字があります',
                    ].join('、'),
                    child: Stack(
                      clipBehavior: Clip.none,
                      children: [
                        Icon(
                          expanded ? Icons.expand_less : Icons.expand_more,
                          size: 20,
                          color: expanded ? hudAmberBright : hudTitaniumSub,
                        ),
                        if (attention)
                          const Positioned(
                            top: -2,
                            right: -4,
                            child: HudBadge(text: '', tone: HudBadgeTone.coral),
                          ),
                      ],
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
      );
    },
  );
}

class _StatusChip extends StatelessWidget {
  const _StatusChip({
    super.key,
    required this.slot,
    required this.metrics,
    required this.action,
    required this.onTap,
  });
  final HudTopBadgeSlot slot;
  final TurnHudMetrics metrics;

  /// What a tap does, read after the slot's own label.
  final String action;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final warning = slot.tone == HudMetricTone.warning;
    final future = slot.phase == HudFeaturePhase.m2Future;
    // A growing stock is the normal case and needs no color of its own.
    final met =
        slot.tone == HudMetricTone.positive &&
        slot.id == HudTopBadgeSlotId.goal;
    final color = warning || met ? hudToneColor(slot.tone) : null;
    final chip = HudTouchTarget(
      onTap: onTap,
      minHitSize: metrics.chipHitHeight,
      minHitWidth: hudMinTouch,
      semanticLabel: future
          ? '${slot.label}、今後の開発で追加予定'
          : '${slot.spokenLabel}。$action',
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 3),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Stack(
              clipBehavior: Clip.none,
              children: [
                Icon(
                  future ? Icons.lock_outline : slot.icon,
                  size: metrics.chipFont + 2.5,
                  color: color ?? hudTitaniumSub,
                ),
                // Tells which figure is in trouble without the color, and
                // takes no room of its own.
                if (warning)
                  const Positioned(
                    top: -3,
                    right: -3,
                    child: HudBadge(
                      text: '',
                      tone: HudBadgeTone.coral,
                      dotSize: 8,
                      outlined: true,
                    ),
                  ),
              ],
            ),
            const SizedBox(width: 3),
            Text(
              slot.compactValue,
              maxLines: 1,
              softWrap: false,
              style: TextStyle(
                fontSize: metrics.chipFont,
                height: 1.3,
                fontWeight: FontWeight.w700,
                color: color ?? hudTitanium,
              ),
            ),
          ],
        ),
      ),
    );
    return future ? Opacity(opacity: .38, child: chip) : chip;
  }
}

/// Everything the folded strip leaves out: names, changes, needs and how long
/// a shrinking stock lasts.
class TurnStatusDetailPanel extends StatefulWidget {
  const TurnStatusDetailPanel({
    super.key,
    required this.state,
    required this.ledger,
    required this.onClose,
    required this.onOpenBalance,
    this.blurred = true,
  });
  final TurnGameState state;
  final TurnLedger ledger;
  final VoidCallback onClose, onOpenBalance;

  /// See [HudPanelFrame.blurred].
  final bool blurred;

  @override
  State<TurnStatusDetailPanel> createState() => _TurnStatusDetailPanelState();
}

class _TurnStatusDetailPanelState extends State<TurnStatusDetailPanel> {
  static const _infoId = 'status-detail';
  bool _expanded = false;

  @override
  void didUpdateWidget(covariant TurnStatusDetailPanel oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.state.turn != widget.state.turn ||
        oldWidget.state.worldId != widget.state.worldId) {
      _expanded = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = widget.state, ledger = widget.ledger;
    final scenario = state.scenario;
    final turns = scenario.lastTurn - scenario.firstTurn + 1;
    final left = scenario.endedTurn - state.turn;
    final met = state.goalFirstMetTurn;
    final stocks = state.city.stocks;
    final outlook = TurnResolver.outlook(state.city);
    final gaps = TurnResolver.goalGaps(
      scenario: scenario,
      residents: state.city.residents,
      outlook: outlook,
    );
    final time = state.isEnded
        ? '全$turnsターン終了'
        : '${state.turn}ターン目、残り$leftターン';
    final supplies = [
      (TurnResourceKind.water, stocks.water, ledger.waterBalance),
      (TurnResourceKind.food, stocks.food, ledger.foodBalance),
      (TurnResourceKind.equipment, stocks.equipment, ledger.equipmentBalance),
    ];
    String residents() =>
        '住民 ${formatPeople(state.city.residents)}'
        '（定員 ${formatPeople(ledger.capacity)}）';
    String workers() =>
        '働き手 必要 ${formatPeople(ledger.workersRequired)}、'
        '手の空いた住民 ${formatPeople(ledger.idleResidents)}'
        '${ledger.workerShortage > 0 ? '、不足' : ''}';
    String supply(TurnResourceKind kind, int amount, int balance) => [
      '${turnResourceName(kind)} 備蓄 ${formatTenths(amount)}',
      '収支 ${formatBalance(balance)}',
      ?formatTurnsLeft(amount, balance),
    ].join('、');
    String power() => [
      '電力 発電 ${formatTenths(ledger.powerGenerated)}',
      '必要 ${formatTenths(ledger.powerDemand)}',
      '収支 ${formatBalance(ledger.powerBalance)}',
      if (ledger.powerBalance < 0) '不足',
    ].join('、');
    return HudPanelFrame(
      icon: Icons.schedule_outlined,
      title: state.isEnded ? '全${turns}T 終了' : 'T${state.turn} 残${left}T',
      closeLabel: 'ステータス詳細を閉じる',
      closeKey: const Key('turn-status-detail-close'),
      onClose: widget.onClose,
      scrollKey: const Key('turn-status-detail-scroll'),
      blurred: widget.blurred,
      children: [
        TurnInfoRow(
          toggle: TurnInfoToggleButton(
            id: _infoId,
            subject: '${state.turn}ターン目のステータス',
            expanded: _expanded,
            onToggle: () => setState(() => _expanded = !_expanded),
          ),
          child: TurnGoalGaugeChip(
            residents: state.city.residents,
            scenario: scenario,
            outlook: outlook,
            goalFirstMetTurn: met,
          ),
        ),
        const SizedBox(height: 6),
        TurnResourceChipWrap(
          children: [
            TurnResourceChip(
              kind: TurnResourceKind.residents,
              value:
                  '${formatTenths(state.city.residents)}/'
                  '${formatTenths(ledger.capacity)}万',
              semanticLabel: residents(),
            ),
            TurnResourceChip(
              kind: TurnResourceKind.workers,
              value: '必${formatTenths(ledger.workersRequired)}万',
              subValue: ledger.workerShortage > 0
                  ? '不足'
                  : '余${formatTenths(ledger.idleResidents)}万',
              tone: ledger.workerShortage > 0
                  ? HudMetricTone.warning
                  : HudMetricTone.neutral,
              semanticLabel: workers(),
            ),
            for (final (kind, amount, balance) in supplies)
              TurnResourceChip(
                kind: kind,
                value: formatTenths(amount),
                subValue: [
                  formatBalance(balance),
                  ?formatTurnsLeftShort(amount, balance),
                ].join(' '),
                tone: balance < 0
                    ? HudMetricTone.warning
                    : HudMetricTone.neutral,
                semanticLabel: supply(kind, amount, balance),
              ),
            TurnResourceChip(
              kind: TurnResourceKind.power,
              value: formatTenths(ledger.powerGenerated),
              subValue: formatBalance(ledger.powerBalance),
              tone: ledger.powerBalance < 0
                  ? HudMetricTone.warning
                  : HudMetricTone.neutral,
              semanticLabel: power(),
            ),
            for (final shortage in ledger.shortages)
              TurnResourceChip.shortage(shortage),
          ],
        ),
        TurnExpandableDetail(
          id: _infoId,
          expanded: _expanded,
          lines: [
            time,
            '試作目標：$goalText（${met == null ? '未達' : '$metターン目に達成'}）',
            for (final gap in gaps) '・${goalGapText(gap)}',
            residents(),
            workers(),
            for (final (kind, amount, balance) in supplies)
              supply(kind, amount, balance),
            power(),
            for (final shortage in ledger.shortages)
              '${shortageText(shortage)}。',
          ],
        ),
        const SizedBox(height: 10),
        OutlinedButton(
          key: const Key('turn-status-open-balance'),
          onPressed: widget.onOpenBalance,
          child: const Text('収支パネル', semanticsLabel: '収支と目標の詳細を開く'),
        ),
      ],
    );
  }
}

/// A small mark on a control; an empty text is a plain dot. The control's own
/// label describes it, so the mark itself is never read aloud.
class HudBadge extends StatelessWidget {
  const HudBadge({
    super.key,
    required this.text,
    required this.tone,
    this.dotSize = 9,
    this.outlined = false,
  });
  final String text;
  final HudBadgeTone tone;

  /// The whole width of a plain dot, with its outline.
  final double dotSize;

  /// A dark ring keeps the dot apart from an icon of the same color.
  final bool outlined;

  @override
  Widget build(BuildContext context) {
    final size = text.isEmpty ? dotSize : 15.0;
    return IgnorePointer(
      child: Container(
        width: size,
        height: size,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          border: outlined ? Border.all(color: hudBackground) : null,
          color: switch (tone) {
            HudBadgeTone.emerald => hudEmerald,
            HudBadgeTone.amber => hudAmberBright,
            HudBadgeTone.coral => hudCoral,
          },
        ),
        child: text.isEmpty
            ? null
            : Text(
                text,
                textScaler: TextScaler.noScaling,
                style: const TextStyle(
                  fontSize: 10,
                  height: 1,
                  fontWeight: FontWeight.w800,
                  color: hudAmberTextOnFill,
                ),
              ),
      ),
    );
  }
}
