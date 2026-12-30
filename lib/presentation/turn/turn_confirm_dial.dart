import 'package:flutter/material.dart';

import '../../application/turn/turn_hud_preferences_controller.dart';
import '../../domain/turn/turn_resolver.dart';
import '../../rendering/city_scene.dart' show CitySceneController;
import 'turn_format.dart';
import 'turn_hud_theme.dart';
import 'turn_panels.dart' show TurnSaveNotice;

/// What the turn still needs. While it is set, the dial explains this instead
/// of ending the turn.
@immutable
class TurnConfirmAttention {
  const TurnConfirmAttention({
    required this.count,
    required this.dialLabel,
    required this.semanticHint,
    required this.tooltip,
    required this.onTap,
  });
  final int count;

  /// Two or three characters, so that they fit into the dial.
  final String dialLabel;
  final String semanticHint;
  final String tooltip;
  final VoidCallback onTap;
}

/// The forecast button and the dial that ends the turn.
class TurnConfirmDock extends StatelessWidget {
  const TurnConfirmDock({
    super.key,
    required this.state,
    required this.issue,
    required this.enabled,
    required this.preferences,
    required this.onForecast,
    required this.onConfirm,
    required this.onResult,
    this.attention,
    this.dialKey,
  });
  final TurnGameState state;
  final TurnPlanIssue? issue;

  /// False while saving and after the last turn.
  final bool enabled;
  final TurnHudPreferences preferences;
  final VoidCallback onForecast, onConfirm, onResult;
  final TurnConfirmAttention? attention;

  /// Marks the place of the dial for guidance drawn above it.
  final Key? dialKey;

  @override
  Widget build(BuildContext context) {
    final metrics = TurnHudMetrics.of(preferences.size);
    if (state.isEnded) {
      return FilledButton(
        key: const Key('turn-show-result'),
        onPressed: onResult,
        style: FilledButton.styleFrom(
          padding: const EdgeInsets.symmetric(horizontal: 8),
          tapTargetSize: MaterialTapTargetSize.shrinkWrap,
        ),
        child: const FittedBox(child: Text('結果を見る')),
      );
    }
    final children = [
      Expanded(
        child: SizedBox(
          height: (metrics.dialSize * .8).clamp(hudMinTouch, 60),
          child: HudGlassSurface(
            child: OutlinedButton(
              key: const Key('turn-forecast'),
              onPressed: enabled ? onForecast : null,
              style: OutlinedButton.styleFrom(
                padding: const EdgeInsets.symmetric(horizontal: 6),
                side: BorderSide.none,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
                tapTargetSize: MaterialTapTargetSize.shrinkWrap,
              ),
              child: const FittedBox(
                fit: BoxFit.scaleDown,
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Icon(Icons.query_stats_outlined, size: 18),
                    SizedBox(width: 4),
                    Text('予測'),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
      SizedBox(width: metrics.dialGap),
      TurnConfirmDial(
        turn: state.turn,
        size: metrics.dialSize,
        dialKey: dialKey,
        attention: attention,
        onPressed: !enabled
            ? null
            : attention != null
            ? attention!.onTap
            : issue == null
            ? onConfirm
            : null,
      ),
    ];
    return Row(
      children: preferences.side == TurnHudSide.left
          ? children
          : children.reversed.toList(),
    );
  }
}

/// The only resident control that ends a turn. With an [attention] it shows an
/// exclamation mark and leads to the open task instead.
class TurnConfirmDial extends StatelessWidget {
  const TurnConfirmDial({
    super.key,
    required this.turn,
    required this.size,
    required this.onPressed,
    this.attention,
    this.dialKey,
  });
  final int turn;
  final double size;
  final VoidCallback? onPressed;
  final TurnConfirmAttention? attention;
  final Key? dialKey;

  @override
  Widget build(BuildContext context) {
    final enabled = onPressed != null;
    // While saving, the dial is disabled and looks the same in both modes.
    final attention = enabled ? this.attention : null;
    final urgent = attention != null;
    final dial = DecoratedBox(
      key: dialKey,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        boxShadow: [
          BoxShadow(
            color: urgent
                ? const Color(0x99F59E0B)
                : enabled
                ? const Color(0x80F59E0B)
                : const Color(0x66020612),
            blurRadius: urgent
                ? 18
                : enabled
                ? 16
                : 10,
          ),
        ],
      ),
      child: FilledButton(
        key: const Key('turn-confirm'),
        onPressed: onPressed,
        style: FilledButton.styleFrom(
          fixedSize: Size.square(size),
          minimumSize: Size.square(size),
          padding: const EdgeInsets.all(7),
          tapTargetSize: MaterialTapTargetSize.shrinkWrap,
          backgroundColor: hudAmber,
          foregroundColor: hudAmberTextOnFill,
          disabledBackgroundColor: hudGlassDeep,
          disabledForegroundColor: hudSteelMuted,
          shape: CircleBorder(
            side: BorderSide(
              width: urgent ? 3.5 : 3,
              color: enabled ? hudAmberBright : hudGlassBorder,
            ),
          ),
        ),
        child: FittedBox(
          fit: BoxFit.scaleDown,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              if (attention != null) ...[
                const Icon(Icons.priority_high_rounded, size: 22),
                Text(
                  attention.dialLabel,
                  style: const TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w800,
                    height: 1.1,
                  ),
                ),
              ] else ...[
                const Icon(Icons.play_arrow_rounded, size: 20),
                Text(
                  '確定',
                  semanticsLabel: '$turnターン目を確定',
                  style: const TextStyle(fontSize: 13, height: 1.1),
                ),
              ],
              ExcludeSemantics(
                child: Text(
                  'T$turn',
                  style: const TextStyle(fontSize: 10, height: 1.1),
                ),
              ),
            ],
          ),
        ),
      ),
    );
    if (attention == null) return dial;
    return Semantics(
      container: true,
      button: true,
      enabled: true,
      label:
          '$turnターン目、要対応が${attention.count}件あります。'
          '${attention.semanticHint}。操作ガイドを開く',
      // The texts of the dial are excluded, so its action is repeated here.
      onTap: onPressed,
      excludeSemantics: true,
      child: Tooltip(
        message: attention.tooltip,
        child: Stack(
          clipBehavior: Clip.none,
          children: [
            dial,
            Positioned(
              top: -2,
              right: -2,
              child: IgnorePointer(child: _AttentionBadge(attention.count)),
            ),
          ],
        ),
      ),
    );
  }
}

/// How many things need the player; a single one is just an exclamation mark.
class _AttentionBadge extends StatelessWidget {
  const _AttentionBadge(this.count);
  final int count;

  @override
  Widget build(BuildContext context) => ExcludeSemantics(
    child: Container(
      key: const Key('turn-confirm-attention-badge'),
      width: 18,
      height: 18,
      alignment: Alignment.center,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: hudAmberTextOnFill,
        border: Border.all(color: hudAmberBright, width: 1.5),
      ),
      child: Text(
        count > 1 ? '$count' : '!',
        textScaler: TextScaler.noScaling,
        style: const TextStyle(
          fontSize: 11,
          height: 1,
          fontWeight: FontWeight.w800,
          color: hudAmberBright,
        ),
      ),
    ),
  );
}

/// This turn's orders, why they cannot be confirmed yet, and saving problems.
class TurnPlanSummary extends StatelessWidget {
  const TurnPlanSummary({
    super.key,
    required this.state,
    required this.issue,
    required this.notice,
    required this.enabled,
    required this.onClear,
    required this.onIssue,
    this.expand = false,
  });
  final TurnGameState state;
  final TurnPlanIssue? issue;
  final TurnSaveNotice notice;
  final bool enabled;
  final VoidCallback onClear;

  /// Opens the place where the missing choice is made.
  final VoidCallback onIssue;

  /// Takes the whole width, as the footer of a popout does.
  final bool expand;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, constraints) {
      final plan = state.plan;
      final scaler = MediaQuery.textScalerOf(context);
      final roomy = constraints.maxWidth >= scaler.scale(13) * 22;
      final summary = notice.isVisible ? notice : _text();
      return Padding(
        padding: const EdgeInsets.fromLTRB(12, 2, 6, 2),
        child: Row(
          mainAxisSize: expand ? MainAxisSize.max : MainAxisSize.min,
          children: [
            Flexible(
              fit: expand ? FlexFit.tight : FlexFit.loose,
              child: summary,
            ),
            const SizedBox(width: 6),
            if (!state.isEnded &&
                plan != TurnPlan.empty &&
                notice.onRetry == null)
              TextButton(
                key: const Key('turn-clear-plan'),
                onPressed: enabled ? onClear : null,
                style: TextButton.styleFrom(
                  padding: const EdgeInsets.symmetric(horizontal: 8),
                  tapTargetSize: MaterialTapTargetSize.shrinkWrap,
                ),
                child: roomy
                    ? const Text('取り消す')
                    : const Icon(
                        Icons.undo_rounded,
                        size: 20,
                        semanticLabel: '計画を取り消す',
                      ),
              ),
          ],
        ),
      );
    },
  );

  Widget _text() {
    final construction = state.plan.construction;
    final text = state.isEnded
        ? '試作の最後のターンまで終わりました'
        : [
            constructionText(
              construction,
              replaced: construction == null
                  ? null
                  : state.city.districts[construction.plotIndex],
            ),
            ?doctrinePlanText(state.plan),
          ].join('、');
    final issue = state.isEnded ? null : this.issue;
    final message = issue == null ? null : issueText(issue);
    final lines = Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        Text(
          text,
          key: const Key('turn-plan-text'),
          maxLines: message == null ? 2 : 1,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(
            fontSize: 13,
            height: 1.25,
            fontWeight: FontWeight.w700,
            color: hudTitanium,
          ),
        ),
        if (message != null)
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Icon(
                Icons.priority_high_rounded,
                size: 13,
                color: hudAmberBright,
              ),
              Flexible(
                child: Text(
                  message,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: const TextStyle(
                    fontSize: 12,
                    height: 1.25,
                    color: hudAmberBright,
                  ),
                ),
              ),
            ],
          ),
      ],
    );
    final choosing = issue?.isIncomplete ?? false;
    final label = '今回の計画：$text${message == null ? '' : '。$message'}';
    if (!choosing) {
      return Semantics(
        container: true,
        label: label,
        excludeSemantics: true,
        child: lines,
      );
    }
    return Semantics(
      container: true,
      button: true,
      label: '$label。ドクトリンを開く',
      onTap: onIssue,
      excludeSemantics: true,
      child: Material(
        type: MaterialType.transparency,
        child: InkWell(
          key: const Key('turn-plan-issue'),
          onTap: onIssue,
          child: ConstrainedBox(
            constraints: const BoxConstraints(
              minWidth: hudMinTouch,
              minHeight: hudMinTouch,
            ),
            child: Align(
              alignment: Alignment.centerLeft,
              widthFactor: 1,
              heightFactor: 1,
              child: lines,
            ),
          ),
        ),
      ),
    );
  }
}

/// Replaces the scene's own camera buttons, above the dial.
class TurnCameraControls extends StatelessWidget {
  const TurnCameraControls({
    super.key,
    required this.camera,
    required this.onUsed,
  });
  final CitySceneController camera;

  /// Called with every change of the view.
  final VoidCallback onUsed;

  @override
  Widget build(BuildContext context) => HudGlassSurface(
    child: Column(
      children: [
        _button('turn-camera-zoom-in', Icons.add, '地図を拡大', camera.zoomIn),
        _button('turn-camera-zoom-out', Icons.remove, '地図を縮小', camera.zoomOut),
        SizedBox.square(
          dimension: hudMinTouch,
          child: PopupMenuButton<VoidCallback>(
            key: const Key('turn-camera-menu'),
            tooltip: '地図の視点を変える',
            padding: EdgeInsets.zero,
            icon: const Icon(
              Icons.my_location_outlined,
              size: 20,
              color: hudTitaniumSub,
            ),
            onSelected: _use,
            itemBuilder: (_) => [
              PopupMenuItem(
                value: camera.showNeighborhood,
                child: const Text('市街（接近）'),
              ),
              PopupMenuItem(
                value: camera.showOverview,
                child: const Text('全域'),
              ),
              PopupMenuItem(
                value: camera.rotateLeft,
                child: const Text('左へ回転'),
              ),
              PopupMenuItem(
                value: camera.rotateRight,
                child: const Text('右へ回転'),
              ),
              PopupMenuItem(
                value: camera.resetView,
                child: const Text('箱庭全体へ戻す'),
              ),
            ],
          ),
        ),
      ],
    ),
  );

  void _use(VoidCallback change) {
    onUsed();
    change();
  }

  Widget _button(
    String name,
    IconData icon,
    String label,
    VoidCallback change,
  ) => HudTouchTarget(
    key: Key(name),
    onTap: () => _use(change),
    semanticLabel: label,
    tooltip: label,
    child: Icon(icon, size: 20, color: hudTitaniumSub),
  );
}
