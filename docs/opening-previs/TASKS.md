# Dear Mars OP の制作進捗

[OP 資料トップ](README.md) ／ [決定事項](decisions.md)

## Scene 6

- [x] 2026-12-18、ユーザーが承認した[参照画像](decisions.md#scene-6-の機体)から CSM・LM を Tripo Max 8K で再制作。[FBX 原本と部品の接触を調整した Blender 版](render-inputs.md#scene-6-の機体-v01)を Drive に保管し、テクスチャと SHA-256 を照合した。
- [ ] **次の作業** — [LM の脚の非対称性と両機の境界辺](v4-qa/s06_step_a/review.md#tripo-max-v01-のモデル確認)を確認し、調整版を Step A に組み込む。結合部の径と接触を合わせ、F23・F24 を同じ機体で再描画する。
- [ ] Claude Code の利用可否を再確認し、Opus 5.5 High で両コマが PASS するまで修正・再検品する。ユーザーの構図承認後に動画へ進む。

[Step A r03 の比較ボード](v4-qa/s06_step_a/r03/compare_board.png)は旧機体の記録。新モデルの採用と構図の承認は未確定。

## Scene 5

- **完了** — Step A の全6カットは独立レビューに合格し、2026-12-17 にユーザーが構図を承認した。[r100 比較ボード](v4-qa/s05_step_a/r100/compare_board.png) ／ [検証記録](v4-qa/s05_step_a/review.md)
- **完了** — Step B の [統合試写 b05](v4-qa/s05_step_b/review.md#統合試写-b05)（720p・12fps）は、2026-12-17 にユーザーが内容を承認した。
- **完了** — 1080p・24fps の [完成版 m01](v4-qa/s05_step_b/review.md#完成版-m011080p24fps) を、b05 と同じ動作で制作した（2026-12-18）。全420コマの機械検品と、全6カットの独立検品に合格。ローカル `.previs_colab_dist/s05_step_b/m01/out/scene5_step_b_m01.mp4`、SHA-256 `8f081f92…c481ce4f8`。Colab は停止済み。2026-12-18 にユーザーが Scene 5 の採用版とした。[完成版（Drive）](https://drive.google.com/file/d/1Uw-_wwNAxL8F7jpcJgmzVhvjRELAiFBy/view)

## その他のシーン

- Scene 1〜5 は採用済み。Scene 7〜8 の映像化は未確定。[シーン一覧](scenes/README.md)
- [過去の進捗](https://github.com/yakitama5/mars-terraforming/blob/02672d3/docs/opening-previs/TASKS.md)
