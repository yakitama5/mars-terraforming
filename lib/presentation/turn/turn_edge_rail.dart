import 'package:flutter/material.dart';

import '../../application/turn/turn_hud_preferences_controller.dart';
import 'turn_hud_slots.dart';
import 'turn_hud_theme.dart';
import 'turn_top_status_strip.dart' show HudBadge;

/// The slim column that opens and closes every popout.
class TurnEdgeRail extends StatelessWidget {
  const TurnEdgeRail({
    super.key,
    required this.slots,
    required this.preferences,
    required this.popout,
    required this.showMap,
    required this.onSlot,
    required this.onFuture,
  });
  final List<HudNavSlot> slots;
  final TurnHudPreferences preferences;
  final TurnHudPopout popout;
  final bool showMap;
  final ValueChanged<HudNavSlotId> onSlot;
  final ValueChanged<String> onFuture;

  @override
  Widget build(BuildContext context) {
    final metrics = TurnHudMetrics.of(preferences.size);
    final future = preferences.showFutureSlots;
    return HudGlassSurface(
      child: ClipRRect(
        borderRadius: BorderRadius.circular(12),
        child: SingleChildScrollView(
          key: const Key('turn-rail-scroll'),
          padding: EdgeInsets.symmetric(vertical: metrics.railPadding),
          child: Column(
            children: [
              for (final (index, slot) in slots.indexed) ...[
                if (index > 0) SizedBox(height: metrics.railGap),
                _button(slot, metrics),
              ],
              if (future) ...[
                SizedBox(height: metrics.railGap),
                const Divider(height: 9, color: hudGlassBorderStrong),
                for (final (index, slot) in futureNavSlots.indexed) ...[
                  if (index > 0) SizedBox(height: metrics.railGap),
                  _button(slot, metrics),
                ],
              ],
            ],
          ),
        ),
      ),
    );
  }

  Widget _button(HudNavSlot slot, TurnHudMetrics metrics) {
    final future = slot.phase == HudFeaturePhase.m2Future;
    final isMap = slot.id == HudNavSlotId.mapToggle;
    final selected = isMap ? showMap : !future && slot.id.name == popout.name;
    final label = isMap && showMap ? '3D表示に切り替え' : slot.semanticLabel;
    final color = selected ? hudAmberBright : hudTitaniumSub;
    return HudTouchTarget(
      key: slot.keyName == null ? null : Key(slot.keyName!),
      onTap: () => future ? onFuture(slot.label) : onSlot(slot.id),
      minHitSize: metrics.railHit.height,
      minHitWidth: metrics.railHit.width,
      selected: selected,
      tooltip: isMap && showMap ? '3D表示' : slot.label,
      semanticLabel: [
        label,
        ?slot.badgeDescription,
        if (future) '今後の開発で追加予定',
      ].join('、'),
      child: Opacity(
        opacity: future ? .38 : 1,
        child: SizedBox.fromSize(
          size: metrics.railVisual,
          child: Stack(
            clipBehavior: Clip.none,
            children: [
              Positioned.fill(
                child: DecoratedBox(
                  decoration: BoxDecoration(
                    color: selected ? hudAmberFill : null,
                    borderRadius: BorderRadius.circular(8),
                  ),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(
                        selected ? slot.activeIcon : slot.icon,
                        size: metrics.railIcon,
                        color: color,
                      ),
                      if (metrics.railLabels)
                        Flexible(
                          child: FittedBox(
                            fit: BoxFit.scaleDown,
                            child: Text(
                              isMap && showMap ? '3D' : slot.shortLabel,
                              style: TextStyle(
                                fontSize: 8.5,
                                height: 1.2,
                                color: color,
                              ),
                            ),
                          ),
                        ),
                    ],
                  ),
                ),
              ),
              if (selected)
                Positioned(
                  left: preferences.side == TurnHudSide.left ? 0 : null,
                  right: preferences.side == TurnHudSide.right ? 0 : null,
                  top: 7,
                  bottom: 7,
                  child: const SizedBox(
                    width: 3,
                    child: DecoratedBox(
                      decoration: BoxDecoration(
                        color: hudAmberBright,
                        borderRadius: BorderRadius.all(Radius.circular(2)),
                      ),
                    ),
                  ),
                ),
              if (future)
                const Positioned(
                  right: 2,
                  bottom: 2,
                  child: Icon(Icons.lock, size: 11, color: hudTitanium),
                ),
              if (slot.badgeText case final text?)
                Positioned(
                  top: 1,
                  right: 1,
                  child: HudBadge(
                    text: text,
                    tone: slot.badgeTone ?? HudBadgeTone.amber,
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}
