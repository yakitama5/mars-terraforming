import 'package:flutter/material.dart';

import '../../domain/turn/turn_resolver.dart';
import '../mission_adviser.dart';
import 'turn_hud_slots.dart';
import 'turn_hud_theme.dart';
import 'turn_top_status_strip.dart' show HudBadge;

/// Luna's corner below the rail: at the lower left, or mirrored with the rail.
/// She is only here, never twice: while she has something to guide through,
/// [coach] takes the place of her badge.
class TurnBottomLeftSlot extends StatelessWidget {
  const TurnBottomLeftSlot({
    super.key,
    required this.state,
    required this.ledger,
    required this.metrics,
    required this.onLuna,
    this.coach,
  });
  final TurnGameState state;
  final TurnLedger ledger;
  final TurnHudMetrics metrics;
  final VoidCallback onLuna;

  /// Luna as a guide, whose tap opens and closes her speech bubble.
  final Widget? coach;

  @override
  Widget build(BuildContext context) => KeyedSubtree(
    key: const Key('turn-hud-luna-badge'),
    child:
        coach ??
        TurnLunaBadge(
          state: state,
          ledger: ledger,
          metrics: metrics,
          onTap: onLuna,
        ),
  );
}

/// Luna's face tells the city's condition; a tap opens her advice. Whatever
/// the turn still needs is up to her guide instead.
class TurnLunaBadge extends StatelessWidget {
  const TurnLunaBadge({
    super.key,
    required this.state,
    required this.ledger,
    required this.metrics,
    required this.onTap,
  });
  final TurnGameState state;
  final TurnLedger ledger;
  final TurnHudMetrics metrics;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final shortages = ledger.shortages.length;
    final met = state.goalFirstMetTurn != null;
    final summary = [
      if (shortages > 0) '不足が$shortages件あります',
      if (met) '試作目標を達成済みです',
      if (shortages == 0 && !met) '街は安定しています',
    ].join('、');
    return TurnLunaButton(
      metrics: metrics,
      onTap: onTap,
      tooltip: 'ルナの報告と助言',
      semanticLabel: '秘書ルナ、$summary。報告と助言を開く',
      ring: shortages > 0
          ? hudCoral
          : met
          ? hudEmerald
          : hudGlassBorderStrong,
      // A shortage comes first, as in the ring and her advice.
      expression: shortages > 0
          ? MinaExpression.sorrow
          : met
          ? MinaExpression.delight
          : MinaExpression.normal,
      badge: shortages > 0
          ? HudBadge(text: '$shortages', tone: HudBadgeTone.coral)
          : null,
    );
  }
}

/// Luna's round face with a colored ring, the same in both of her roles.
class TurnLunaButton extends StatelessWidget {
  const TurnLunaButton({
    super.key,
    required this.metrics,
    required this.onTap,
    required this.tooltip,
    required this.semanticLabel,
    required this.ring,
    required this.expression,
    this.selected = false,
    this.badge,
  });
  final TurnHudMetrics metrics;
  final VoidCallback onTap;
  final String tooltip, semanticLabel;
  final Color ring;
  final MinaExpression expression;
  final bool selected;
  final Widget? badge;

  @override
  Widget build(BuildContext context) => HudTouchTarget(
    onTap: onTap,
    minHitSize: metrics.lunaHit,
    selected: selected,
    tooltip: tooltip,
    semanticLabel: semanticLabel,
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
            child: MinaAvatar(size: metrics.lunaVisual, expression: expression),
          ),
        ),
        if (badge case final badge?)
          Positioned(top: -2, right: -2, child: badge),
      ],
    ),
  );
}
