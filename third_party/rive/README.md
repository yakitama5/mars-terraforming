# Rive の Web ランタイム

[公式の npm 配布物](https://registry.npmjs.org/@rive-app/flutter-native-wasm/-/flutter-native-wasm-44.0.0.tgz) をそのまま収録した。
`rive_native` 0.1.11 に対応する `@rive-app/flutter-native-wasm` 44.0.0 で、[MIT ライセンス](LICENSE)。
ライセンス文は対応する `rive_native` パッケージから取得した。

[ビルド処理](../../tool/prepare_rive_web.py) は版と SHA-512 を照合し、通常版と互換版の JS、WASM、ライセンスを
`build/web/rive_native/` に展開する。ゲームのビルドと起動時に npm や Rive CDN へ接続しない。

依存を更新するときは `rive_native/lib/src/wasm_version.dart` の版、npm の `dist.integrity`、
ライセンスを確認する。アーカイブとスクリプトの `VERSION`、`INTEGRITY` を一緒に更新し、
[Web 試遊の手順](../../docs/game/release/web-preview.md) でオンライン起動とオフライン再読込を確認する。
