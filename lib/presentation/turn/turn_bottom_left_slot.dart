import 'package:flutter/material.dart';

import '../../domain/turn/turn_resolver.dart';
import '../mission_adviser.dart';
import 'turn_format.dart';
import 'turn_hud_slots.dart';
import 'turn_hud_theme.dart';
import 'turn_top_status_strip.dart' show HudBadge;

/// Luna's corner below the rail: at the lower left, or mirrored with the rail.
/// Her speech is going to open beside her, in the space the layout keeps as
/// `coachReserved` (Issue #89).
class TurnBottomLeftSlot extends StatelessWidget {
  const TurnBottomLeftSlot({
    super.key,
    required this.state,
    required this.ledger,
    required this.issue,
    required this.metrics,
    required this.onLuna,
  });
  final TurnGameState state;
  final TurnLedger ledger;
  final TurnPlanIssue? issue;
  final TurnHudMetrics metrics;
  final VoidCallback onLuna;

  @override
  Widget build(BuildContext context) => TurnLunaBadge(
    key: const Key('turn-hud-luna-badge'),
    state: state,
    ledger: ledger,
    issue: issue,
    metrics: metrics,
    onTap: onLuna,
  );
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
