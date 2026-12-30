import 'package:flutter/material.dart';

import '../../application/turn/turn_hud_preferences_controller.dart';
import '../../domain/turn/turn_resolver.dart';
import '../mission_adviser.dart';
import 'turn_format.dart';
import 'turn_hud_slots.dart';
import 'turn_hud_theme.dart';

/// Turn, goal, residents, flows and stocks in one slim line, with Luna at the
/// confirm dial's side. The balances scroll sideways when there is no room.
class TurnTopStatusStrip extends StatelessWidget {
  const TurnTopStatusStrip({
    super.key,
    required this.state,
    required this.ledger,
    required this.issue,
    required this.preferences,
    required this.onPopout,
    required this.onLuna,
    required this.onFuture,
  });
  final TurnGameState state;

  /// This turn's flows, including the current plan.
  final TurnLedger ledger;
  final TurnPlanIssue? issue;
  final TurnHudPreferences preferences;
  final ValueChanged<TurnHudPopout> onPopout;
  final VoidCallback onLuna;
  final ValueChanged<String> onFuture;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final metrics = TurnHudMetrics.of(preferences.size);
      final height = constraints.maxHeight;
      final surface =
          height - (metrics.topBarHeight - metrics.chipVisualHeight);
      Widget capsule(Widget child) => SizedBox(
        height: height,
        child: Stack(
          alignment: Alignment.center,
          children: [
            Positioned.fill(
              top: (height - surface) / 2,
              bottom: (height - surface) / 2,
              child: const HudGlassSurface(
                radius: 999,
                child: SizedBox.expand(),
              ),
            ),
            Padding(
              padding: const EdgeInsets.symmetric(horizontal: 6),
              child: child,
            ),
          ],
        ),
      );
      Widget chips(List<HudTopBadgeSlot> slots) => Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          for (final slot in slots)
            _StatusChip(
              key: Key('turn-chip-${slot.id.name}'),
              slot: slot,
              metrics: metrics,
              onTap: slot.phase == HudFeaturePhase.m2Future
                  ? () => onFuture(slot.label)
                  : slot.onTapPopout == null
                  ? null
                  : () => onPopout(slot.onTapPopout!),
            ),
        ],
      );
      final progress = turnProgressBadges(state);
      final balances = [
        ...turnStatusBadges(state, ledger),
        if (preferences.showFutureSlots) ...futureTopBadges,
      ];
      // Narrow screens and large text let everything but Luna scroll.
      final pinned =
          constraints.maxWidth >=
          MediaQuery.textScalerOf(context).scale(metrics.chipFont) * 44;
      final left = preferences.side == TurnHudSide.left;
      final children = [
        if (pinned) ...[capsule(chips(progress)), const SizedBox(width: 6)],
        Expanded(
          child: Align(
            alignment: left ? Alignment.centerLeft : Alignment.centerRight,
            child: capsule(
              SingleChildScrollView(
                key: const Key('turn-status-scroll'),
                scrollDirection: Axis.horizontal,
                child: chips([if (!pinned) ...progress, ...balances]),
              ),
            ),
          ),
        ),
        const SizedBox(width: 6),
        TurnLunaBadge(
          key: const Key('turn-hud-luna-badge'),
          state: state,
          ledger: ledger,
          issue: issue,
          metrics: metrics,
          onTap: onLuna,
        ),
      ];
      return Row(children: left ? children : children.reversed.toList());
    },
  );
}

class _StatusChip extends StatelessWidget {
  const _StatusChip({
    super.key,
    required this.slot,
    required this.metrics,
    required this.onTap,
  });
  final HudTopBadgeSlot slot;
  final TurnHudMetrics metrics;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final warning = slot.tone == HudMetricTone.warning;
    final tone = hudToneColor(slot.tone);
    final future = slot.phase == HudFeaturePhase.m2Future;
    final chip = HudTouchTarget(
      onTap: onTap,
      minHitSize: metrics.chipHitHeight,
      minHitWidth: hudMinTouch,
      semanticLabel: future
          ? '${slot.label}、今後の開発で追加予定'
          : '${slot.spokenLabel}。収支の詳細を開く',
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 3),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              future
                  ? Icons.lock_outline
                  : warning
                  ? Icons.warning_amber_rounded
                  : slot.icon,
              size: metrics.chipFont + 2.5,
              color:
                  slot.tone == HudMetricTone.positive && slot.deltaText != null
                  ? hudTitaniumSub
                  : warning || slot.tone == HudMetricTone.positive
                  ? tone
                  : hudTitaniumSub,
            ),
            const SizedBox(width: 3),
            Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  slot.note == null ? slot.label : '${slot.label} ${slot.note}',
                  style: TextStyle(
                    fontSize: metrics.chipSubFont,
                    height: 1.2,
                    color: warning ? tone : hudSteelMuted,
                  ),
                ),
                Text.rich(
                  TextSpan(
                    children: [
                      TextSpan(
                        text: slot.value,
                        style: TextStyle(
                          color: slot.deltaText == null ? tone : hudTitanium,
                        ),
                      ),
                      if (slot.deltaText case final delta?)
                        TextSpan(
                          text: '${slot.value.isEmpty ? '' : ' '}$delta',
                          style: TextStyle(color: tone),
                        ),
                    ],
                  ),
                  style: TextStyle(
                    fontSize: metrics.chipFont,
                    height: 1.3,
                    fontWeight: FontWeight.w700,
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
    return future ? Opacity(opacity: .38, child: chip) : chip;
  }
}

/// Luna's face tells the city's condition; a tap opens her advice.
class TurnLunaBadge extends StatelessWidget {
  const TurnLunaBadge({
    super.key,
    required this.state,
    required this.ledger,
    required this.issue,
    required this.metrics,
    required this.onTap,
  });
  final TurnGameState state;
  final TurnLedger ledger;
  final TurnPlanIssue? issue;
  final TurnHudMetrics metrics;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final shortages = ledger.shortages.length;
    final choosing = !state.isEnded && (issue?.isIncomplete ?? false);
    final unread = state.report != null && !state.reportAcknowledged;
    final met = state.goalFirstMetTurn != null;
    final notices = shortages + (choosing ? 1 : 0) + (unread ? 1 : 0);
    final ring = shortages > 0
        ? hudCoral
        : notices > 0
        ? hudAmberBright
        : met
        ? hudEmerald
        : hudGlassBorderStrong;
    final summary = [
      if (unread) '新しい報告があります',
      if (shortages > 0) '不足が$shortages件あります',
      if (choosing) issueText(issue!),
      if (met) '試作目標を達成済みです',
      if (notices == 0 && !met) '街は安定しています',
    ].join('、');
    return HudTouchTarget(
      onTap: onTap,
      minHitSize: metrics.lunaHit,
      tooltip: 'ルナの報告と助言',
      semanticLabel: '秘書ルナ、$summary。報告と助言を開く',
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          DecoratedBox(
            position: DecorationPosition.foreground,
            decoration: BoxDecoration(
              shape: BoxShape.circle,
              border: Border.all(color: ring, width: 2),
            ),
            child: DecoratedBox(
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                boxShadow: [
                  BoxShadow(color: ring.withValues(alpha: .35), blurRadius: 8),
                ],
              ),
              child: MinaAvatar(
                size: metrics.lunaVisual,
                // A shortage comes first, as in the ring and her advice.
                expression: shortages > 0
                    ? MinaExpression.sorrow
                    : met
                    ? MinaExpression.delight
                    : choosing
                    ? MinaExpression.joy
                    : MinaExpression.normal,
              ),
            ),
          ),
          if (notices > 0)
            Positioned(
              top: -2,
              right: -2,
              child: HudBadge(
                text: '$notices',
                tone: shortages > 0 ? HudBadgeTone.coral : HudBadgeTone.amber,
              ),
            ),
        ],
      ),
    );
  }
}

/// A small mark on a control; an empty text is a plain dot. The control's own
/// label describes it, so the mark itself is never read aloud.
class HudBadge extends StatelessWidget {
  const HudBadge({super.key, required this.text, required this.tone});
  final String text;
  final HudBadgeTone tone;

  @override
  Widget build(BuildContext context) {
    final size = text.isEmpty ? 9.0 : 15.0;
    return IgnorePointer(
      child: Container(
        width: size,
        height: size,
        alignment: Alignment.center,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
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
