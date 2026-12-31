import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import '../../application/turn/turn_game_controller.dart';
import '../../application/turn/turn_hud_preferences_controller.dart';
import '../landscape_play_hint.dart';
import 'turn_city_screen.dart';
import 'turn_format.dart';
import 'turn_hud_theme.dart';

class TurnApp extends StatefulWidget {
  const TurnApp({
    super.key,
    required this.controller,
    this.hudPreferences,
    this.renderScene = true,
  });
  final TurnGameController controller;

  /// Owned by the caller. Without it, settings last as long as this widget.
  final TurnHudPreferencesController? hudPreferences;
  final bool renderScene;

  @override
  State<TurnApp> createState() => _TurnAppState();
}

class _TurnAppState extends State<TurnApp> {
  /// Exists only while the caller provides no controller.
  TurnHudPreferencesController? _own;

  TurnHudPreferencesController get _preferences =>
      widget.hudPreferences ?? _own!;

  @override
  void initState() {
    super.initState();
    if (widget.hudPreferences == null) {
      _own = TurnHudPreferencesController.inMemory();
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
  }

  @override
  void dispose() {
    _own?.dispose();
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
    home: ListenableBuilder(
      listenable: widget.controller,
      builder: (context, _) => widget.controller.state == null
          ? _LoadingScreen(controller: widget.controller)
          : TurnCityScreen(
              controller: widget.controller,
              hudPreferences: _preferences,
              renderScene: widget.renderScene,
            ),
    ),
  );
}

class _LoadingScreen extends StatelessWidget {
  const _LoadingScreen({required this.controller});
  final TurnGameController controller;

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
                  ? const Text('別の画面で開かれています。ほかの画面を閉じてから、読み込み直してください。')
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
                      ],
                    ),
            ),
          ),
        ),
      ),
    ),
  );
}
