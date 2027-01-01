import 'package:flutter/material.dart';

import '../../application/turn/turn_hud_preferences_controller.dart';
import '../../domain/turn/turn_resolver.dart';
import '../../domain/game_content.dart';
import 'turn_format.dart';
import 'turn_hud_slots.dart';
import 'turn_hud_theme.dart';
import 'turn_radial_layout.dart';
import 'turn_top_status_strip.dart' show HudBadge;

/// Quick orders around a tapped tile. Only the hub and the nodes take taps;
/// the city between them stays reachable. The position is worked out again for
/// every size, so a rotated or resized window never clips the menu.
class TurnRadialMenu extends StatelessWidget {
  const TurnRadialMenu({
    super.key,
    required this.state,
    required this.current,
    required this.plotIndex,
    required this.anchor,
    required this.preferences,
    required this.safePadding,
    required this.topInset,
    required this.oppositeInset,
    required this.bottomDockHeight,
    required this.enabled,
    required this.onPlan,
    required this.onDetail,
    required this.onClose,
    required this.onUnavailableTap,
  });
  final TurnGameState state;

  /// The city as it is, without the plan.
  final CityMultipliers current;
  final int plotIndex;

  /// The tile's center in this widget's own coordinates.
  final Offset anchor;
  final TurnHudPreferences preferences;

  /// The room other HUD parts take, from the layout they share.
  final EdgeInsets safePadding;
  final double topInset, oppositeInset, bottomDockHeight;
  final bool enabled;
  final ValueChanged<TurnPlan> onPlan;
  final VoidCallback onDetail, onClose;

  /// Receives why a district cannot be built here.
  final ValueChanged<String> onUnavailableTap;

  @override
  Widget build(BuildContext context) {
    final metrics = TurnHudMetrics.of(preferences.size);
    // The city with this turn's doctrine but without a building.
    final base = TurnResolver.forecast(
      state,
      planWithConstruction(state.plan, null),
    ).report?.ledger;
    final center = state.plan.compactCenter;
    final buildsHere = state.plan.construction?.plotIndex == plotIndex;
    final nodes = [
      for (final type in TurnDistrictType.values)
        _districtNode(type, metrics, base),
      _utilityNode(
        metrics,
        name: 'turn-radial-detail',
        icon: Icons.info_outline,
        label: '詳細',
        semanticLabel: '${plotName(plotIndex)}の詳細を開く',
        onTap: onDetail,
      ),
      // The missing center comes first; once chosen, undoing does.
      if (state.plan.doctrineId == DoctrineId.compactCore &&
          center != plotIndex &&
          (center == null || !buildsHere))
        _utilityNode(
          metrics,
          name: 'turn-radial-set-center',
          icon: Icons.stars_rounded,
          label: '中心',
          semanticLabel: '${plotName(plotIndex)}をコンパクトの中心にする',
          color: hudAmberBright,
          onTap: enabled
              ? () => onPlan(planWithCenter(state.plan, plotIndex))
              : null,
        )
      else if (buildsHere)
        _utilityNode(
          metrics,
          name: 'turn-radial-remove',
          icon: Icons.undo_rounded,
          label: '解除',
          semanticLabel: '${plotName(plotIndex)}の建設を計画から外す',
          color: hudCoral,
          onTap: enabled
              ? () => onPlan(planWithConstruction(state.plan, null))
              : null,
        ),
    ];
    return LayoutBuilder(
      builder: (context, constraints) {
        final viewport = constraints.biggest;
        final layout = TurnRadialLayout.compute(
          anchor: anchor,
          viewport: viewport,
          safePadding: safePadding,
          metrics: metrics,
          side: preferences.side,
          actionCount: nodes.length,
          topInset: topInset,
          oppositeInset: oppositeInset,
          bottomDockHeight: bottomDockHeight,
        );
        return HudEntrance(
          alignment: viewport.isEmpty
              ? Alignment.center
              : Alignment(
                  2 * layout.center.dx / viewport.width - 1,
                  2 * layout.center.dy / viewport.height - 1,
                ),
          child: Stack(
            children: [
              if (layout.showsLeader)
                Positioned.fill(
                  child: IgnorePointer(
                    child: CustomPaint(
                      key: const Key('turn-radial-leader'),
                      painter: _LeaderPainter(layout.anchor, layout.center),
                    ),
                  ),
                ),
              Positioned.fromRect(rect: layout.hub, child: _hub()),
              for (final (index, node) in nodes.indexed)
                Positioned.fromRect(rect: layout.nodes[index], child: node),
            ],
          ),
        );
      },
    );
  }

  Widget _hub() {
    final city = state.city.definition;
    final multiplier = current.plots[plotIndex];
    final place = '${plotName(plotIndex)} ${terrainName(city, plotIndex)}';
    final built = multiplier == null
        ? '空き地'
        : '${districtShortName(multiplier.type)} '
              '${formatMultiplier(multiplier.outputPpm)}';
    final shortPlace = '#${plotIndex + 1} ${terrainName(city, plotIndex)}';
    return HudTouchTarget(
      key: const Key('turn-radial-close'),
      onTap: onClose,
      // Tells that the menu opened, and for which tile.
      liveRegion: true,
      semanticLabel: '$place、$built。メニューを閉じる',
      child: _disc(
        double.infinity,
        hudGlassBorderStrong,
        padding: 5,
        Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              shortPlace,
              style: const TextStyle(fontSize: 10, height: 1.25),
            ),
            Text(
              multiplier == null ? '空' : built,
              style: const TextStyle(
                fontSize: 10,
                height: 1.25,
                fontWeight: FontWeight.w700,
              ),
            ),
            const Icon(Icons.close, size: 12, color: hudSteelMuted),
          ],
        ),
      ),
    );
  }

  Widget _districtNode(
    TurnDistrictType type,
    TurnHudMetrics metrics,
    TurnLedger? base,
  ) {
    final construction = TurnConstruction(plotIndex: plotIndex, type: type);
    final plan = planWithConstruction(state.plan, construction);
    final preview = TurnResolver.forecast(state, plan);
    final after = preview.after?.plots[plotIndex];
    final planned = state.plan.construction == construction;
    final available = enabled && after != null;
    final reason = after == null ? issueText(preview.issue!) : null;
    final multiplier = after == null ? '—' : formatMultiplier(after.outputPpm);
    final next = preview.report?.ledger;
    final shortages = next == null ? null : shortagesText(next);
    final resolved = shortages == null && (base?.shortages.isNotEmpty ?? false);
    final color = planned
        ? hudEmerald
        : available
        ? hudTitanium
        : hudSteelMuted;
    return HudTouchTarget(
      key: Key('turn-radial-build-${type.name}'),
      onTap: !enabled || planned
          ? null
          : reason != null
          ? () => onUnavailableTap(
              '${districtShortName(type)}：${shortIssueText(preview.issue!)}',
            )
          : () => onPlan(plan),
      selected: planned,
      minHitSize: metrics.radialNodeHit,
      tooltip: reason ?? districtName(type),
      semanticLabel: [
        if (reason != null) ...[
          districtName(type),
          reason,
        ] else ...[
          '${districtName(type)}${current.plots[plotIndex] == null ? 'を新設' : 'へ建て替え'}',
          '倍率$multiplier',
          if (base != null && next != null)
            for (final change in ledgerChanges(base, next)) change.text,
          shortages ?? (resolved ? '不足を解消' : '不足なし'),
        ],
        if (planned) '計画中',
      ].join('、'),
      child: Opacity(
        opacity: after == null ? .5 : 1,
        child: Stack(
          clipBehavior: Clip.none,
          children: [
            _disc(
              metrics.radialNodeVisual,
              planned ? hudEmerald : hudGlassBorder,
              _face(
                metrics,
                planned ? Icons.check_rounded : districtIcon(type),
                '${districtShortName(type)}\n$multiplier',
                color,
              ),
              fill: planned ? hudEmeraldFill : null,
            ),
            // A shortage is marked "!", its end "▲"; a plain dot is enough
            // for a city that stays supplied.
            if (next != null)
              Positioned(
                top: -1,
                right: -1,
                child: HudBadge(
                  key: Key('turn-radial-mark-${type.name}'),
                  text: shortages != null
                      ? '!'
                      : resolved
                      ? '▲'
                      : '',
                  tone: shortages != null
                      ? HudBadgeTone.coral
                      : HudBadgeTone.emerald,
                ),
              ),
          ],
        ),
      ),
    );
  }

  Widget _utilityNode(
    TurnHudMetrics metrics, {
    required String name,
    required IconData icon,
    required String label,
    required String semanticLabel,
    required VoidCallback? onTap,
    Color color = hudTitanium,
  }) => HudTouchTarget(
    key: Key(name),
    onTap: onTap,
    minHitSize: metrics.radialNodeHit,
    tooltip: semanticLabel,
    semanticLabel: semanticLabel,
    child: _disc(
      metrics.radialNodeVisual,
      color == hudTitanium ? hudGlassBorder : color,
      _face(metrics, icon, label, color),
    ),
  );

  Widget _face(
    TurnHudMetrics metrics,
    IconData icon,
    String label,
    Color color,
  ) => Column(
    mainAxisSize: MainAxisSize.min,
    children: [
      Icon(icon, size: metrics.radialIcon, color: color),
      Text(
        label,
        textAlign: TextAlign.center,
        style: TextStyle(
          fontSize: metrics.radialFont,
          height: 1.15,
          fontWeight: FontWeight.w700,
          color: color,
        ),
      ),
    ],
  );

  Widget _disc(
    double size,
    Color border,
    Widget child, {
    Color? fill,
    double padding = 3,
  }) => SizedBox.square(
    dimension: size,
    child: HudGlassSurface(
      radius: 999,
      panel: true,
      borderColor: border,
      child: DecoratedBox(
        decoration: BoxDecoration(shape: BoxShape.circle, color: fill),
        child: Padding(
          padding: EdgeInsets.all(padding),
          child: FittedBox(fit: BoxFit.scaleDown, child: child),
        ),
      ),
    ),
  );
}

/// Ties a displaced menu to its tile.
class _LeaderPainter extends CustomPainter {
  const _LeaderPainter(this.anchor, this.center);
  final Offset anchor, center;

  @override
  void paint(Canvas canvas, Size size) {
    canvas
      ..drawLine(
        anchor,
        center,
        Paint()
          ..color = hudAmberBright.withValues(alpha: .6)
          ..strokeWidth = 2,
      )
      ..drawCircle(anchor, 4, Paint()..color = hudAmberBright);
  }

  @override
  bool shouldRepaint(_LeaderPainter oldDelegate) =>
      oldDelegate.anchor != anchor || oldDelegate.center != center;
}
