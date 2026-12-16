# Dear Mars OP
Scene 1〜4採用済み。次はScene 5の6セット実装と静止画比較。承認まで動画は作らない。全編の現行尺は [spec.py](../../tools/previs_onecut/v4/spec.py) を維持。[Scene 4終端](scene4_handoff.md) からハードカット。Scene 6以降は未確定。

## Scene 5 の現在地
添付6枚を順に再現。標準17.5秒（24fps・420コマ）。独立6セット実装（`tools/previs_onecut/v4/s05_step_a_cuts.py` / `run_s05_step_a_colab.sh`）で `s05_step_a.py` の `plan`・`configure_camera`・`render_still` を利用。旧4カットと全編specは維持。動画は未制作（構図承認後）。

- **Step A 描画（`r42`）**: Colab L4、Blender 4.5.18 LTS、Cycles GPU（CUDA）、OptiXデノイズ、48 samples、1280×720 で全6カット描画・`s05_step_a_board.py` 比較ボード生成済み（中間 `r01`〜`r41` は削除済み）。Colab セッション停止確認済み（`No active sessions found on server.`）。成果物: [r42比較ボード](v4-qa/s05_step_a/r42/compare_board.png)
  - **新規 Tripo Max 8K PBR Saturn V（4工程目視レビュー合格）**: [previs-tripo-hd-asset/SKILL.md](../../.agents/skills/previs-tripo-hd-asset/SKILL.md) の4工程（HD v3.5 25万ポリゴン → 8Kテクスチャ → PBR → 8K embedded FBX）に従い生成した `s05_saturn_v_full_8k.fbx`（17.5MB）を Cut 3〜6（ユーザー呼称 Cut04〜07）の全屋外ロケットへ適用・SHA 検証済み。
  - **レビュー観点追加（2026-12-16 ユーザー指示）**: Opus 5.5 厳格レビューに「オブジェクト同士の重なり・貫通・浮き・配置破綻」「人体・手首・指の解剖学的ねじれ」を必須項目として追加済み。
  - Cut 1（ユーザー呼称 Cut02 `cabin`）: 窓下へ計器盤・配管・アルミ肋材ビームを再配置（窓枠との重なりゼロ）、手首のねじれ解消＆指の内側握り化、上部計器盤へ天井支持柱を追加、奥の飛行士を正面向き＋白スーツ化。残課題（FAIL）: 黒い操縦桿（赤ボタン付き）が手首の左へ数cm残っており、グリップ中心へさらに合わせる必要あり。
  - Cut 2（ユーザー呼称 Cut03 `trench`）: **Opus 5.5 PASS（条件付き・`r37`〜`r42` 連続合格）** — 繊細な深橙火花95粒・砂埃クラウド・炎柱・爆煙壁で貫通・浮きゼロ。
  - Cut 3（ユーザー呼称 Cut04 `tower`）: 6脚付きのクリーンな遠景白球形 LOX タンク（`x=118, y=42`、浮き横棒撤去）＋両投光器の強い発光（62W）＋赤塔下まで拡張した発射台。残課題（FAIL）: LOX 球をさらに遠景（照明塔と重ならない位置）へ移動、点火炎と煙の量感アップ。
  - Cut 4（ユーザー呼称 Cut05 `ascent`）: 噴煙左端の暗灰色影破綻を解消＋長い炎芯＋半透明ベイパーコーン。残課題（FAIL）: `r42` で追加した大気霞キューブがピンクの水平壁に見えたため撤去し、高低差のある積雲＋右下の海面へ調整する必要あり。
  - Cut 5（ユーザー呼称 Cut06 `onboard`）: 胴体径一致（`radius=4.15`）の不透明スラストスカート＋大型 4K F-1 クラスター＋地表もや半減（**`r41` で Opus 5.5 PASS**、同一PNGの `r42` ではスカートと胴体接続部への軽微指摘でブレあり）。
  - Cut 6（ユーザー呼称 Cut07 `separation`）: **Opus 5.5 PASS（`r34`〜`r42` 安定合格）**。
- **独立検品（Claude Opus 5.5 `effort=high`・重なり/人体観点込み）**: **`r41` で PASS 3/6（Cut 2・5・6 PASS）、`r42` で PASS 2/6（Cut 2・6 PASS）**。
- **次の判断**: コンピュートユニット保全のため L4 停止済み。[r42比較ボード](v4-qa/s05_step_a/r42/compare_board.png) をユーザー確認のうえ、残りのピンポイント修正（Cut 1 操縦桿位置、Cut 3 LOX タンク距離、Cut 4 霞キューブ撤去＆海面露出）へ進むか、現行承認カットを確定するか判断待ち（動画は構図承認まで未制作）。

|画|代表|構図と光|
|---|---|---|
|船内|045|22mmロー、右手前の握り、左女性・右奥男性、右窓の炎と計器が金バイザーに反射。振動はカメラ全体。|
|点火|100|20mm溝縁から左クランプと右マスト越しに5基一体を見上げる。白熱芯、乱流炎、横走りする蒸気。|
|離床|157|24mm地上、左赤塔・中央機体・両端6灯・右球形タンク。紺と橙の夜明け。煤けた溝と地面、海。早回しを避け実写の加速を参照。|
|雲海|229|105mm右上へ追跡。低い朝日、海面と3層の雲、凝結雲、軌跡に残る煙柱。|
|機載|307|18mm斜め下、右に胴体、煙柱の先に発射場。緩曲面の海岸、水域のみ反射、積雲の影。|
|分離|385|65mm左下の第1段から右上へ離れる上段、氷片と青紫のガス、無振動。下1/3の地球は地表・雲・大気の3球。旧Scene 6へは時間省略案。|

正本 tools/previs_onecut/assets/tripo_blender/s05_*.glb を台帳照合してリンク配置。新男女は立位、旧4Kリグと比較。旧FBX同期は不要。
Colab L4、Cycles GPU、OptiXデノイズ、48 samples、720p。s05_step_a_board.py で添付6枚と比較。[成果物](https://drive.google.com/drive/folders/1vBDg0GYUITXYmk4-QuDY7UjTYCHV5YG6)

Blender 4.5.18でFBX21点・画像103点の照合、正規化、リンク複製、PBR接続、3尺の主点投影を確認。新6画の描画と審査は未実施。
[旧r27試写](https://drive.google.com/file/d/1T92mOxRni8_xWs3s0CXqcX5kSKtmL7aT/view) ／ [旧検証・実写比較・SHA](https://github.com/yakitama5/mars-terraforming/blob/1c67431/docs/opening-previs/v4-qa/s05_launch_multicut/review.md)

## 制作ルール
- [描画](../../.agents/skills/previs-colab-render/SKILL.md)・[動作検品](../../.agents/skills/previs-motion-qa/SKILL.md)・[納品](../../.agents/skills/previs-scene-handoff/SKILL.md) は作業に応じて参照。[素材台帳](render-inputs.md) は復元・更新時に使用。
- [絵コンテ](storyboard-v4/README.md) と最新指示を基準に3D CGIで制作。実写は参考用。追加造形はForma、仕上げはBlender。素の基本図形や単色板を避け、映像にクレジットを焼き込まない。外部素材は作品名・作者・変更・原典URL・ライセンスを台帳に記録。
- [過去の進捗](https://github.com/yakitama5/mars-terraforming/blob/02672d3/docs/opening-previs/TASKS.md) ／ [6カット詳細案](https://github.com/yakitama5/mars-terraforming/blob/1c67431/docs/opening-previs/scene5_six_cuts.md)
