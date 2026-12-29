import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import '../../application/turn/turn_game_controller.dart';
import '../landscape_play_hint.dart';
import '../mars_theme.dart';
import 'turn_city_screen.dart';
import 'turn_format.dart';

class TurnApp extends StatelessWidget {
  const TurnApp({super.key, required this.controller, this.renderScene = true});
  final TurnGameController controller;
  final bool renderScene;

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    title: 'Dear Mars',
    locale: const Locale('ja'),
    supportedLocales: const [Locale('ja')],
    localizationsDelegates: GlobalMaterialLocalizations.delegates,
    // The shared compact density would shrink 44-pixel controls to 40.
    theme: buildMarsTheme().copyWith(
      visualDensity: VisualDensity.standard,
      materialTapTargetSize: MaterialTapTargetSize.padded,
    ),
    builder: (context, child) => LandscapePlayHint(child: child!),
    home: ListenableBuilder(
      listenable: controller,
      builder: (context, _) => controller.state == null
          ? _LoadingScreen(controller: controller)
          : TurnCityScreen(controller: controller, renderScene: renderScene),
    ),
  );
}

class _LoadingScreen extends StatelessWidget {
  const _LoadingScreen({required this.controller});
  final TurnGameController controller;

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(24),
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
                      onPressed: controller.busy ? null : controller.initialize,
                      child: const Text('再試行'),
                    ),
                  ],
                ),
        ),
      ),
    ),
  );
}
