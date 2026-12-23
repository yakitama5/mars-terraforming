import 'dart:async';

import 'package:mars_terraforming/widgets/mina_live_portrait.dart';

// 通常の画面試験はデスクトップ用の共有ライブラリに依存させない。
// 実際のプラグインでの描画・入力は integration_test/mina_live_portrait_test.dart で検査する。
Future<void> testExecutable(FutureOr<void> Function() testMain) async {
  if (!const bool.fromEnvironment('RIVE_NATIVE_TESTS')) {
    MinaLivePortrait.initializeRuntime = () async => false;
  }
  await testMain();
}
