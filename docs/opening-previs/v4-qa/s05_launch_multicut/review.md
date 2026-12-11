# Dear Mars OP Scene 5 検証記録

## 2026-12-11 着手と入力の照合

`origin/develop` の `8873799` を起点に `codex/opening-scene5` を作成。制作は Terra 6.1 High、独立レビューは Sol 6.2 Max。対象は本編 69.5〜79.5秒の F19〜F22。 [絵コンテ F19〜F21](../../storyboard-v4/part2_moon_workshop_launch.md) ／ [絵コンテ F22〜F23](../../storyboard-v4/part3_orbit_moon_finale.md)

- [素材台帳](../../render-inputs.md) に沿って Drive のローカル写しを作業ツリーへ復元し、ルートで `shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` を実行。全66件 OK。飛行士2人と F-1 ベルの4K素材は [再開ガイドの Drive 個体](../../scene5_handoff.md#素材と未解決の範囲) からも直接取得し、台帳と SHA-256、作業ツリー内のファイルとバイト列が一致した。
- [Scene 4 採用 MP4](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view) の Drive SHA-256 は `29fa130459145785a592e84db9b068e90d58c2dca88343ede3c3b2b76e58a0b2`。[引継 ZIP](https://drive.google.com/file/d/117_TFBcOpDp2O10BWD8X2cZc-PgEKDBH/view) は Drive 取得分とローカル写しが一致し、SHA-256 は `b02911606e260e8917087eec27fc3f0f9dd577866b842ec621eed04be86af6eb`。展開した原画・デコード画像・終端情報の3点を `manifest.json` のサイズと SHA-256 で照合した。
- Scene 4 f432 から F19 は意図的なハードカット。F21 の照合には、採用 f432 の海岸、砕波、VAB、赤塔、青から桃へ移る夜明けと右からの暖光を使う。
- 次は Colab L4 の実キーフレーム、各カットの境界と比較ボードを確認する。統括確認後に 720p・12fps の全尺を描画し、実 MP4 を検証する。Scene 6 との接続情報は F22 の描画終端から取得する。
