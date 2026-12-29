# ゲームの導入とルナの動作を見比べる

[ゲーム開発](../game/README.md) ／ [導入と操作体験](../game/experience/README.md) ／ [スクリーンショット](../screenshots/README.md)

旧体験版の導入演出と人物の動きを検証した MP4 3本。すべて H.264 で音声トラックはない。ターン制 M1 の画面は[試作の記録](../game/TASKS.md#ターン制への転換m1-の-ui-見直し)、別制作の OP 本編は [V7 の試写案内](../opening-previs/README.md)を参照する。

| 動画 | 長さ・画面 | 見比べる位置 |
| --- | --- | --- |
| [Blue Horizon の導入](blue-horizon-intro.mp4) | 58.157秒・1280×588・30 fps | 23秒付近に月面基地、40秒付近に火星移住、43秒付近に会話画面。3D の場面から会話に移るときの字幕と人物の配置を見る |
| [表情アイコン](mina-expressions.mp4) | 24.16秒・1280×588・可変フレームレート | 7秒付近のまばたきと、9秒・11秒・15秒・17秒付近の喜び・怒り・悲しみ・楽しさを比べる |
| [Rive の立ち絵](mina-live-portrait.mp4) | 16秒・1600×900・60 fps | **左が前稿、右が組み込み版**。冒頭の呼吸、4秒の話し始め、7秒からの大喜びで、頭の動きと髪の遅れを左右で比べる |

## 静止画と実装の対応

- 導入の[5場面と会話](../game/experience/cinematic-introduction.md)は、[火星移住](../screenshots/cinematic-ios-5.png)と[会話](../screenshots/cinematic-ios-dialogue.png)でも確認できる。動画の尺には会話や操作の時間も含まれる。
- ファイル名の `mina` と録画中の「ミナ」はルナの旧名。[5表情の一覧](../screenshots/mina-ios-five-expressions.png)と[アイコンの収録条件](../game/experience/mina-expressions.md#2026-10-16-のアイコン動画)で切り替えを確認する。
- 今後の人物演出は立ち絵動画の右側を[動きの基準](../game/experience/mina-expressions.md#ゲーム内の動きの基準)にする。[ゲーム内の表示サイズ](../screenshots/mina-live-tutorial.png)に戻して表情の読みやすさも確認する。
