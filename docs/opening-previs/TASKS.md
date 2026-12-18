# Dear Mars OP の制作進捗

[OP 資料トップ](README.md) ／ [決定事項](decisions.md)

## Scene 6

- [x] 2026-12-18、ユーザーが承認した[参照画像](decisions.md#scene-6-の機体)から CSM・LM を Tripo Max 8K で再制作。[FBX 原本と部品の接触を調整した Blender 版](render-inputs.md#scene-6-の機体-v01)を Drive に保管し、テクスチャと SHA-256 を照合した。
- [x] 2026-12-18、調整版を Step A に組み込み、結合部のリング端面を接触させて [r04](v4-qa/s06_step_a/review.md#r04-の静止画と検品) の F23・F24 を同じ機体で描画した。Opus 5.5 High の独立検品で両コマ PASS（2 / 2）。
- [x] 2026-12-18、ユーザーが [r04 比較ボード](v4-qa/s06_step_a/r04/compare_board.png) の構図と新モデルを[承認](decisions.md#scene-6-の機体)した。
- [ ] **次の作業** — r04 の機体・構図で動画（Step B）の動作を決めて試写を作る。F23 の寄りから F24 の引きへの移行と噴射停止の時機を確認する。

[Step A r03 の比較ボード](v4-qa/s06_step_a/r03/compare_board.png)は旧機体の比較用の記録。

## Scene 5

- **完了** — Step A の全6カットは独立レビューに合格し、2026-12-17 にユーザーが構図を承認した。[r100 比較ボード](v4-qa/s05_step_a/r100/compare_board.png) ／ [検証記録](v4-qa/s05_step_a/review.md)
- **完了** — Step B の [統合試写 b05](v4-qa/s05_step_b/review.md#統合試写-b05)（720p・12fps）は、2026-12-17 にユーザーが内容を承認した。
- **完了** — 1080p・24fps の [完成版 m01](v4-qa/s05_step_b/review.md#完成版-m011080p24fps) を、b05 と同じ動作で制作した（2026-12-18）。全420コマの機械検品と、全6カットの独立検品に合格。ローカル `.previs_colab_dist/s05_step_b/m01/out/scene5_step_b_m01.mp4`、SHA-256 `8f081f92…c481ce4f8`。Colab は停止済み。2026-12-18 にユーザーが Scene 5 の採用版とした。[完成版（Drive）](https://drive.google.com/file/d/1Uw-_wwNAxL8F7jpcJgmzVhvjRELAiFBy/view)

## その他のシーン

- Scene 1〜5 は採用済み。Scene 7〜8 の映像化は未確定。[シーン一覧](scenes/README.md)
- [過去の進捗](https://github.com/yakitama5/mars-terraforming/blob/02672d3/docs/opening-previs/TASKS.md)
