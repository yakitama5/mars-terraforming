import 'package:flutter_scene/build_hooks.dart';
import 'package:hooks/hooks.dart';

/// タイトルとゲームの3D素材、球面の大気shaderを、実行環境に合わせて事前に変換する。
/// Dartのアプリコードは生成せず、原本と固定版のSceneから再構築する。
void main(List<String> args) {
  build(args, (input, output) async {
    // 変換対象のディレクトリと各GLBは、buildScenesが依存として登録する。
    // タイトルの既存素材は、4の倍数でない画像を含むため無圧縮を維持する。
    buildScenes(
      buildInput: input,
      buildOutput: output,
      discoveryRoot: 'assets/title/',
    );
    // ゲーム用は点数が多いため、画像をKTX2に圧縮して容量とGPUメモリを抑える。
    buildScenes(
      buildInput: input,
      buildOutput: output,
      discoveryRoot: 'assets/game/models/',
      compressTextures: true,
    );
    await buildMaterials(buildInput: input, buildOutput: output);
  });
}
