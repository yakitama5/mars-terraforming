import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter/services.dart';
import 'package:flutter_localizations/flutter_localizations.dart';

import 'application/game_controller.dart';
import 'infrastructure/save_factory.dart';
import 'presentation/game_screen.dart';
import 'presentation/landscape_play_hint.dart';
import 'presentation/mars_theme.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  if (kIsWeb) {
    // Keep the canvas UI accessible to keyboard and assistive technology.
    SemanticsBinding.instance.ensureSemantics();
  } else {
    await SystemChrome.setPreferredOrientations([
      DeviceOrientation.landscapeLeft,
      DeviceOrientation.landscapeRight,
    ]);
    await SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky);
  }
  try {
    const development = bool.fromEnvironment('DEV_TOOLS');
    final repository = await createSaveRepository(
      slot: development ? 'development' : 'normal',
    );
    final controller = GameController(repository, devTools: development);
    runApp(MarsApp(controller: controller));
    await controller.initialize();
  } catch (error) {
    runApp(
      MaterialApp(
        home: Scaffold(
          body: Center(
            child: Text('起動できませんでした。端末の空き容量を確認して再起動してください。\n$error'),
          ),
        ),
      ),
    );
  }
}

class MarsApp extends StatelessWidget {
  const MarsApp({
    super.key,
    required this.controller,
    this.sceneBuilder,
    this.renderScene = true,
    this.showIntroduction = true,
    this.showTitle = true,
  });
  final GameController controller;
  final bool renderScene;
  final bool showIntroduction;
  final bool showTitle;
  final Widget Function(bool earth, int earthLevel, int habitats, bool cargo)?
  sceneBuilder;

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    title: 'Dear Mars',
    locale: const Locale('ja'),
    supportedLocales: const [Locale('ja')],
    localizationsDelegates: GlobalMaterialLocalizations.delegates,
    builder: (context, child) => LandscapePlayHint(child: child!),
    theme: buildMarsTheme(),
    home: GameScreen(
      controller: controller,
      sceneBuilder: sceneBuilder,
      renderScene: renderScene,
      showIntroduction: showIntroduction,
      showTitle: showTitle,
    ),
  );
}
