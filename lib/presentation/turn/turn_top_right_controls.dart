import 'package:flutter/material.dart';

import '../../application/turn/turn_hud_preferences_controller.dart';
import 'turn_coach_tutorial.dart' show TurnCoachKeys;
import 'turn_hud_theme.dart';

/// How the city is shown: the flat map and the display settings. This corner
/// stays the same whichever side the rail is on.
class TurnTopRightControls extends StatelessWidget {
  const TurnTopRightControls({
    super.key,
    required this.showMap,
    required this.settingsOpen,
    required this.onToggleMap,
    required this.onToggleSettings,
  });
  final bool showMap, settingsOpen;
  final VoidCallback onToggleMap, onToggleSettings;

  @override
  Widget build(BuildContext context) => HudGlassSurface(
    radius: 999,
    child: Row(
      mainAxisAlignment: MainAxisAlignment.spaceEvenly,
      children: [
        _button(
          'turn-toggle-map',
          showMap ? Icons.view_in_ar_outlined : Icons.hexagon_outlined,
          showMap ? '3D表示に切り替え' : '配置図に切り替え',
          selected: showMap,
          onTap: onToggleMap,
        ),
        _button(
          'turn-hud-settings-button',
          settingsOpen ? Icons.settings : Icons.settings_outlined,
          '画面の設定とやり直し',
          selected: settingsOpen,
          onTap: onToggleSettings,
        ),
      ],
    ),
  );

  Widget _button(
    String name,
    IconData icon,
    String label, {
    required bool selected,
    required VoidCallback onTap,
  }) => HudTouchTarget(
    key: Key(name),
    onTap: onTap,
    selected: selected,
    semanticLabel: label,
    tooltip: label,
    child: Icon(
      icon,
      size: 21,
      color: selected ? hudAmberBright : hudTitaniumSub,
    ),
  );
}

/// Size and place of the HUD, Luna's guide, and the way to start over.
class TurnSettingsPopover extends StatelessWidget {
  const TurnSettingsPopover({
    super.key,
    required this.preferences,
    required this.onRestart,
    required this.onClose,
    this.onOpenScenarioSelector,
    this.blurred = true,
  });
  final TurnHudPreferencesController preferences;

  /// Asks for confirmation before replacing the world; null while saving.
  final VoidCallback? onRestart;
  final VoidCallback onClose;

  /// Leaves for the choice of scenarios; null where there is none.
  final VoidCallback? onOpenScenarioSelector;

  /// See [HudPanelFrame.blurred].
  final bool blurred;

  @override
  Widget build(BuildContext context) => HudPanelFrame(
    icon: Icons.settings_outlined,
    title: '画面の設定',
    closeLabel: '画面の設定を閉じる',
    closeKey: const Key('turn-popout-close'),
    onClose: onClose,
    scrollKey: const Key('turn-panel-settings'),
    blurred: blurred,
    children: [
      if (onOpenScenarioSelector case final open?) ...[
        OutlinedButton.icon(
          key: const Key('turn-open-scenario-selector'),
          onPressed: () {
            onClose();
            open();
          },
          icon: const HudSilentSemantics(
            child: Icon(Icons.swap_horiz_rounded, size: 18),
          ),
          label: const Text('シナリオ選択へ'),
        ),
        const SizedBox(height: 12),
      ],
      ..._choice('メニューの大きさ', [
        for (final size in TurnHudSize.values)
          (
            'turn-hud-size-${size.name}',
            size.label,
            size == preferences.size,
            () => preferences.setSize(size),
          ),
      ]),
      const SizedBox(height: 12),
      ..._choice('メニューの位置', [
        for (final side in TurnHudSide.values)
          (
            'turn-hud-side-${side.name}',
            side.label,
            side == preferences.side,
            () => preferences.setSide(side),
          ),
      ]),
      const SizedBox(height: 8),
      _toggle(
        const Key('turn-hud-radial-toggle'),
        '箱庭タップでメニューを開く',
        'オフにすると、区画の詳細を開きます',
        preferences.radialMenuEnabled,
        preferences.setRadialMenuEnabled,
      ),
      _toggle(
        TurnCoachKeys.settingsCoachToggle,
        '操作ガイド（ルナ）を表示',
        'ルナの吹き出しと強調表示で初回操作を案内します',
        !preferences.coachTutorialDismissed,
        (value) => preferences.setCoachTutorialDismissed(!value),
      ),
      _toggle(
        const Key('turn-hud-future-toggle'),
        '将来の拡張枠を表示（開発予定）',
        null,
        preferences.showFutureSlots,
        preferences.setShowFutureSlots,
      ),
      Padding(
        padding: const EdgeInsets.only(top: 20),
        child: OutlinedButton.icon(
          key: const Key('turn-restart'),
          onPressed: onRestart,
          icon: const HudSilentSemantics(
            child: Icon(Icons.restart_alt, size: 18),
          ),
          label: const Text('はじめからやり直す'),
        ),
      ),
    ],
  );

  Widget _toggle(
    Key key,
    String title,
    String? note,
    bool value,
    ValueChanged<bool> onChanged,
  ) => HudTouchTarget(
    key: key,
    onTap: () => onChanged(!value),
    toggled: value,
    semanticLabel: [title, ?note].join('。'),
    child: Row(
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                title,
                style: TextStyle(
                  color: note == null ? hudSteelMuted : hudTitanium,
                ),
              ),
              if (note != null)
                Text(
                  note,
                  style: const TextStyle(fontSize: 12, color: hudSteelMuted),
                ),
            ],
          ),
        ),
        const SizedBox(width: 8),
        // The whole row is the control; the switch only shows its state.
        IgnorePointer(
          child: ExcludeFocus(
            child: Switch(value: value, onChanged: onChanged),
          ),
        ),
      ],
    ),
  );

  List<Widget> _choice(
    String title,
    List<(String, String, bool, VoidCallback)> options,
  ) => [
    Text(title, style: const TextStyle(fontWeight: FontWeight.w700)),
    const SizedBox(height: 6),
    Row(
      children: [
        for (final (index, (name, label, selected, onTap))
            in options.indexed) ...[
          if (index > 0) const SizedBox(width: 6),
          Expanded(
            child: HudTouchTarget(
              key: Key(name),
              onTap: onTap,
              selected: selected,
              semanticLabel: '$title、$label',
              child: HudCard(
                selected: selected,
                padding: const EdgeInsets.symmetric(vertical: 11),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: [
                    if (selected)
                      const Icon(Icons.check, size: 16, color: hudAmberBright),
                    Flexible(
                      child: FittedBox(
                        fit: BoxFit.scaleDown,
                        child: Text(label),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ],
    ),
  ];
}

/// Opens the forecast, in a place of its own away from the dial.
class TurnForecastTrigger extends StatelessWidget {
  const TurnForecastTrigger({
    super.key,
    required this.enabled,
    required this.onPressed,
  });

  /// False while saving.
  final bool enabled;
  final VoidCallback onPressed;

  @override
  Widget build(BuildContext context) => HudGlassSurface(
    radius: 999,
    child: OutlinedButton(
      key: const Key('turn-forecast'),
      onPressed: enabled ? onPressed : null,
      style: OutlinedButton.styleFrom(
        minimumSize: const Size.square(hudMinTouch),
        padding: const EdgeInsets.symmetric(horizontal: 8),
        side: BorderSide.none,
        shape: const StadiumBorder(),
        tapTargetSize: MaterialTapTargetSize.shrinkWrap,
      ),
      child: const FittedBox(
        fit: BoxFit.scaleDown,
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            HudSilentSemantics(
              child: Icon(Icons.query_stats_outlined, size: 18),
            ),
            SizedBox(width: 4),
            Text('予測'),
          ],
        ),
      ),
    ),
  );
}
