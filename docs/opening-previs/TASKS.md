# Dear Mars OP
Scene 1〜4採用済み。次はScene 5の6セット実装と静止画比較。承認まで動画は作らない。全編の現行尺は [spec.py](../../tools/previs_onecut/v4/spec.py) を維持。[Scene 4終端](scene4_handoff.md) からハードカット。Scene 6以降は未確定。

## Scene 5 の現在地
添付6枚を順に再現。標準17.5秒（24fps・420コマ）。独立6セット実装（`tools/previs_onecut/v4/s05_step_a_cuts.py` / `run_s05_step_a_colab.sh`）で `s05_step_a.py` の `plan`・`configure_camera`・`render_still` を利用。旧4カットと全編specは維持。動画は未制作（構図承認後）。

- **Step A 描画（`r27`）**: Colab L4、Blender 4.5.18 LTS、Cycles GPU（CUDA）、OptiXデノイズ、48 samples、1280×720 で全6カット描画・`s05_step_a_board.py` 比較ボード生成済み（中間 `r01`〜`r26` は削除済み）。Colab セッション停止確認済み（`No active sessions found on server.`）。成果物: [r27比較ボード](v4-qa/s05_step_a/r27/compare_board.png)
  - Cut 1: 船内照明・LED を削減し窓炎主照明＋高コントラスト化、奥の飛行士の手干渉と操縦桿貫通を解消（`male_visor [-6.8, 43.2]` / `flash [-49.6, 26.1]` / `grip [-194.5, 74.1]`）。
  - Cut 2: 左赤クランプをコンクリート＋鉄骨台座で床面へ完全接地、4K F-1 クラスター＋3層点火＋床衝撃火球（最大 `32.6px`）。
  - Cut 3: Scene 4 ヒーロー機体＆赤塔流用、左右6灯アレイ各灯体起点の12本個別サーチライト光筋、低彩度・多段グラデーションの夜明け空（`bells [0, 7.8]` / `lox [-0.4, -3.2]` / `tower_top [14.0, -27.2]`）。
  - Cut 4: 2段ソニックブーム衝撃波コーン＆スリップストリーム気流、海面フレネル水平線なじませ（最大 `4.5px`）。
  - Cut 5: Tripo Max 8K PBR FBX（`s05_saturn_v_full_8k.fbx`）＋4K F-1 復元＋18mm 魚眼歪み（`pad [-10.4, 1.4]` / `horizon [-11.9, -23.5]`）。
  - Cut 6: 地球周囲の硬い同心円ラインを撤去し、NASA 8K 大陸・地形バンプ・浮遊雲・単一ボリューム・レイリー大気へ刷新＋分離隙間拡大・格子線除去（`earth_limb [-20.9, -15.7]` / `spent_rim [-83.2, 45.9]`）。
- **独立検品（Claude Opus 5.5 `effort=high`）**: **FAIL（0 / 6 PASS）**（`r27` 指摘: Cut 1 `grip` 残差・暗部過多、Cut 2 炎の縦筋感とスパーク粒子、Cut 3 サーチライト灯体接続と地平線、Cut 4 `y=243` 境界と雲の立体感、Cut 5 機体後部 Tripo 形状と地表解像度、Cut 6 `spent_rim` ズレと地球雲の立体感）。
- **次の判断**: [r27比較ボード](v4-qa/s05_step_a/r27/compare_board.png) をユーザー確認し、①現行プレビズの方向性で許容・微調整するか、②炎・煙・雲の OpenVDB 流体（Mantaflow / 外部 VDB）や Cut 5 用の新規 Tripo/CAD モデル投入など大規模改修を行うか判断待ち（動画は未制作）。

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
