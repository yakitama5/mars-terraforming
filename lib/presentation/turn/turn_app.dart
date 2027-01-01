import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import '../../application/turn/turn_game_controller.dart';
import '../../application/turn/turn_hud_preferences_controller.dart';
import '../../application/turn/turn_sandbox_controller.dart';
import '../../domain/turn/turn_sandbox_state.dart';
import '../landscape_play_hint.dart';
import 'turn_city_screen.dart';
import 'turn_format.dart';
import 'turn_hud_theme.dart';
import 'turn_sandbox_screen.dart';
import 'turn_scenario_selector.dart';

class TurnApp extends StatefulWidget {
  const TurnApp({
    super.key,
    required this.controller,
    this.hudPreferences,
    this.sandboxController,
    this.initialScenario = TurnScenarioMode.marsFrontier,
    this.showScenarioSelectorOnLaunch = false,
    this.renderScene = true,
  });
  final TurnGameController controller;

  /// Owned by the caller. Without it, settings last as long as this widget.
  final TurnHudPreferencesController? hudPreferences;

  /// Owned by the caller. Without it, free building lasts as long as this
  /// widget.
  final TurnSandboxController? sandboxController;

  /// What opens first, unless the player is asked.
  final TurnScenarioMode initialScenario;
  final bool showScenarioSelectorOnLaunch;
  final bool renderScene;

  @override
  State<TurnApp> createState() => _TurnAppState();
}

class _TurnAppState extends State<TurnApp> {
  /// Exist only while the caller provides no controller.
  TurnHudPreferencesController? _own;
  TurnSandboxController? _ownSandbox;

  /// The mode on screen; null while the player chooses one. Only this one is
  /// mounted, so that two 3D scenes never hold their models at once.
  late TurnScenarioMode? _scenario = widget.showScenarioSelectorOnLaunch
      ? null
      : widget.initialScenario;

  TurnHudPreferencesController get _preferences =>
      widget.hudPreferences ?? _own!;
  TurnSandboxController get _sandbox =>
      widget.sandboxController ?? _ownSandbox!;

  void _openSelector() => setState(() => _scenario = null);

  void _openScenario(TurnScenarioMode scenario) {
    _sandbox.recordScenario(scenario);
    setState(() => _scenario = scenario);
  }

  @override
  void initState() {
    super.initState();
    if (widget.hudPreferences == null) {
      _own = TurnHudPreferencesController.inMemory();
    }
    if (widget.sandboxController == null) {
      _ownSandbox = TurnSandboxController.inMemory();
    }
  }

  @override
  void didUpdateWidget(covariant TurnApp oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (widget.hudPreferences != null) {
      _own?.dispose();
      _own = null;
    } else {
      // Keep what is on screen when the caller takes its controller away.
      _own ??= TurnHudPreferencesController.inMemory(
        oldWidget.hudPreferences!.preferences,
      );
    }
    if (widget.sandboxController != null) {
      _ownSandbox?.dispose();
      _ownSandbox = null;
    } else {
      _ownSandbox ??= TurnSandboxController.inMemory(
        oldWidget.sandboxController!.state,
      );
    }
  }

  @override
  void dispose() {
    _own?.dispose();
    _ownSandbox?.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    title: 'Dear Mars',
    locale: const Locale('ja'),
    supportedLocales: const [Locale('ja')],
    localizationsDelegates: GlobalMaterialLocalizations.delegates,
    theme: buildTurnTheme(),
    builder: (context, child) => LandscapePlayHint(child: child!),
    home: switch (_scenario) {
      null => TurnScenarioSelector(
        controller: widget.controller,
        sandboxController: _sandbox,
        onSelected: _openScenario,
      ),
      TurnScenarioMode.threePlanetsSandbox => TurnSandboxScreen(
        controller: _sandbox,
        onOpenScenarioSelector: _openSelector,
        renderScene: widget.renderScene,
      ),
      TurnScenarioMode.marsFrontier => ListenableBuilder(
        listenable: widget.controller,
        builder: (context, _) => widget.controller.state == null
            ? _LoadingScreen(
                controller: widget.controller,
                onOpenScenarioSelector: _openSelector,
              )
            : TurnCityScreen(
                controller: widget.controller,
                hudPreferences: _preferences,
                onOpenScenarioSelector: _openSelector,
                renderScene: widget.renderScene,
              ),
      ),
    },
  );
}

class _LoadingScreen extends StatelessWidget {
  const _LoadingScreen({
    required this.controller,
    required this.onOpenScenarioSelector,
  });
  final TurnGameController controller;

  /// Free building stays open while this save cannot be read.
  final VoidCallback onOpenScenarioSelector;

  @override
  Widget build(BuildContext context) => Scaffold(
    body: Padding(
      padding: TurnHudLayout.resolveSafePadding(MediaQuery.of(context)),
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
          child: HudGlassSurface(
            panel: true,
            child: Padding(
              padding: const EdgeInsets.all(20),
              child: controller.hasConflict
                  ? Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Text('別の画面で開かれています。ほかの画面を閉じてから、読み込み直してください。'),
                        const SizedBox(height: 12),
                        _selectorButton(),
                      ],
                    )
                  : controller.error == null
                  ? const Text('読み込み中')
                  : Column(
                      mainAxisSize: MainAxisSize.min,
                      children: [
                        const Text('保存データを開けませんでした。保存されている内容は変更していません。'),
                        const SizedBox(height: 8),
                        Semantics(
                          liveRegion: true,
                          child: Text('原因：${errorText(controller.error!)}'),
                        ),
                        const SizedBox(height: 12),
                        FilledButton(
                          key: const Key('turn-load-retry'),
                          onPressed: controller.busy
                              ? null
                              : controller.initialize,
                          child: const Text('再試行'),
                        ),
                        const SizedBox(height: 8),
                        _selectorButton(),
                      ],
                    ),
            ),
          ),
        ),
      ),
    ),
  );

  Widget _selectorButton() => OutlinedButton(
    key: const Key('turn-open-scenario-selector'),
    onPressed: onOpenScenarioSelector,
    child: const Text('シナリオ選択へ'),
  );
}
