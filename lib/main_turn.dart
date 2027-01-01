import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';
import 'package:flutter/services.dart';

import 'application/turn/turn_game_controller.dart';
import 'application/turn/turn_hud_preferences_controller.dart';
import 'application/turn/turn_sandbox_controller.dart';
import 'application/turn/turn_save_slot.dart';
import 'infrastructure/save_factory.dart';
import 'infrastructure/turn/turn_hud_preferences_storage.dart';
import 'infrastructure/turn/turn_sandbox_storage.dart';
import 'presentation/turn/turn_app.dart';

/// Entrypoint of the turn-based prototype. It opens only its own save slot;
/// the original game's repository is never created here.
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
    final controller = TurnGameController(
      await createSaveRepository(slot: turnSaveSlot(development: development)),
    );
    // Display settings are stored apart from every saved world.
    final hudStorage = await createTurnHudPreferencesStorage();
    final hudPreferences = TurnHudPreferencesController(
      readRaw: hudStorage.read,
      writeRaw: hudStorage.write,
    );
    await hudPreferences.initialize();
    runApp(
      TurnApp(
        controller: controller,
        hudPreferences: hudPreferences,
        sandboxController: await _openSandbox(),
        showScenarioSelectorOnLaunch: true,
      ),
    );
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

/// The free building mode may never keep the scenario from starting. Without
/// its storage, it lasts for this session.
Future<TurnSandboxController> _openSandbox() async {
  try {
    final storage = await createTurnSandboxStorage();
    final controller = TurnSandboxController(
      readRaw: storage.read,
      writeRaw: storage.write,
    );
    await controller.initialize();
    return controller;
  } catch (error) {
    if (kDebugMode) debugPrint('Turn sandbox: $error');
    return TurnSandboxController.inMemory();
  }
}
