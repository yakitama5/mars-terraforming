import 'package:flutter/material.dart';

import '../../application/turn/turn_game_controller.dart';
import '../../application/turn/turn_sandbox_controller.dart';
import '../../domain/turn/turn_sandbox_state.dart';
import 'turn_hud_theme.dart';
import 'turn_sandbox_scene_data.dart';

/// The choice between the scenario and free building. The 3D city is not
/// mounted here, so neither mode holds its models meanwhile.
class TurnScenarioSelector extends StatelessWidget {
  const TurnScenarioSelector({
    super.key,
    required this.controller,
    required this.sandboxController,
    required this.onSelected,
  });
  final TurnGameController controller;
  final TurnSandboxController sandboxController;
  final ValueChanged<TurnScenarioMode> onSelected;

  @override
  Widget build(BuildContext context) => ListenableBuilder(
    listenable: Listenable.merge([controller, sandboxController]),
    builder: (context, _) {
      final media = MediaQuery.of(context);
      final safe = TurnHudLayout.resolveSafePadding(media);
      final wide = media.size.width - safe.horizontal >= 560;
      final cards = [_frontier(), _sandbox()];
      return Scaffold(
        key: const Key('turn-scenario-selector'),
        body: DecoratedBox(
          decoration: const BoxDecoration(
            gradient: LinearGradient(
              begin: Alignment.topCenter,
              end: Alignment.bottomCenter,
              colors: [hudBackground, Color(0xFF0E1A33)],
            ),
          ),
          child: Padding(
            padding: safe,
            child: Center(
              child: SingleChildScrollView(
                padding: const EdgeInsets.all(16),
                child: ConstrainedBox(
                  constraints: const BoxConstraints(maxWidth: 760),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Semantics(
                        header: true,
                        child: const Text(
                          'Dear Mars',
                          textAlign: TextAlign.center,
                          style: TextStyle(
                            fontSize: 24,
                            fontWeight: FontWeight.w700,
                            color: hudTitanium,
                          ),
                        ),
                      ),
                      const Text(
                        'シナリオを選択',
                        textAlign: TextAlign.center,
                        style: TextStyle(color: hudSteelMuted),
                      ),
                      const SizedBox(height: 16),
                      if (wide)
                        IntrinsicHeight(
                          child: Row(
                            crossAxisAlignment: CrossAxisAlignment.stretch,
                            children: [
                              Expanded(child: cards.first),
                              const SizedBox(width: 14),
                              Expanded(child: cards.last),
                            ],
                          ),
                        )
                      else ...[
                        cards.first,
                        const SizedBox(height: 14),
                        cards.last,
                      ],
                    ],
                  ),
                ),
              ),
            ),
          ),
        ),
      );
    },
  );

  String get _frontierStatus {
    if (controller.error != null || controller.hasConflict) return '要確認';
    final state = controller.state;
    if (state == null) return '読み込み中';
    if (state.isEnded) return '終了';
    return state.openingSeen
        ? 'T${state.turn}/${state.scenario.lastTurn}'
        : '新規';
  }

  Widget _frontier() => _ScenarioCard(
    key: const Key('turn-scenario-mars-frontier'),
    icon: Icons.flag_outlined,
    title: '火星開拓シナリオ',
    description: 'アルカディア 25〜40T · ドクトリンと資源管理',
    status: _frontierStatus,
    last: sandboxController.lastScenario == TurnScenarioMode.marsFrontier,
    onTap: () => onSelected(TurnScenarioMode.marsFrontier),
  );

  Widget _sandbox() => _ScenarioCard(
    key: const Key('turn-scenario-three-planets'),
    icon: Icons.public_rounded,
    title: '3天体フリー開発',
    description: '地球・月・火星 · 最初から自由に建築',
    status: '${sandboxController.state.totalBuiltCount}区画開発中',
    last:
        sandboxController.lastScenario == TurnScenarioMode.threePlanetsSandbox,
    onTap: () => onSelected(TurnScenarioMode.threePlanetsSandbox),
    footer: [
      for (final planet in SandboxPlanet.values)
        _Pill(
          planet.shortLabel,
          icon: sandboxPlanetIcon(planet),
          color: sandboxPlanetColor(planet),
        ),
    ],
  );
}

class _ScenarioCard extends StatelessWidget {
  const _ScenarioCard({
    super.key,
    required this.icon,
    required this.title,
    required this.description,
    required this.status,
    required this.last,
    required this.onTap,
    this.footer = const [],
  });
  final IconData icon;
  final String title, description, status;

  /// Whether this was the mode played most recently.
  final bool last;
  final VoidCallback onTap;
  final List<Widget> footer;

  @override
  Widget build(BuildContext context) => Semantics(
    container: true,
    button: true,
    label: [title, description, status, if (last) '前回'].join('、'),
    onTap: onTap,
    child: HudSilentSemantics(
      child: HudGlassSurface(
        panel: true,
        radius: 16,
        borderColor: last ? hudAmberBright : hudGlassBorderStrong,
        child: Material(
          type: MaterialType.transparency,
          child: InkWell(
            borderRadius: BorderRadius.circular(16),
            onTap: onTap,
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Wrap(
                    spacing: 8,
                    runSpacing: 6,
                    crossAxisAlignment: WrapCrossAlignment.center,
                    children: [
                      Icon(icon, size: 32, color: hudAmberBright),
                      _Pill(status),
                      if (last)
                        const _Pill(
                          '前回',
                          icon: Icons.history_rounded,
                          color: hudAmberBright,
                        ),
                    ],
                  ),
                  const SizedBox(height: 10),
                  Text(
                    title,
                    style: const TextStyle(
                      fontSize: 18,
                      fontWeight: FontWeight.w700,
                      color: hudTitanium,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    description,
                    style: const TextStyle(fontSize: 12, color: hudTitaniumSub),
                  ),
                  if (footer.isNotEmpty) ...[
                    const SizedBox(height: 10),
                    Wrap(spacing: 6, runSpacing: 6, children: footer),
                  ],
                ],
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

class _Pill extends StatelessWidget {
  const _Pill(this.label, {this.icon, this.color = hudTitaniumSub});
  final String label;
  final IconData? icon;
  final Color color;

  @override
  Widget build(BuildContext context) => DecoratedBox(
    decoration: BoxDecoration(
      color: color.withValues(alpha: .12),
      border: Border.all(color: color.withValues(alpha: .5)),
      borderRadius: BorderRadius.circular(999),
    ),
    child: Padding(
      padding: const EdgeInsets.symmetric(horizontal: 9, vertical: 3),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (icon != null) ...[
            Icon(icon, size: 14, color: color),
            const SizedBox(width: 4),
          ],
          Flexible(
            child: Text(
              label,
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w700,
                color: color,
              ),
            ),
          ),
        ],
      ),
    ),
  );
}
