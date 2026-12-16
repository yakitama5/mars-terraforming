# Dear Mars OP
Scene 1〜4採用済み。次はScene 5の6セット実装と静止画比較。承認まで動画は作らない。全編の現行尺は [spec.py](../../tools/previs_onecut/v4/spec.py) を維持。[Scene 4終端](scene4_handoff.md) からハードカット。Scene 6以降は未確定。

## Scene 5 の現在地
添付6枚を順に再現。標準17.5秒（24fps・420コマ）。独立6セット実装（`tools/previs_onecut/v4/s05_step_a_cuts.py` / `run_s05_step_a_colab.sh`）で `s05_step_a.py` の `plan`・`configure_camera`・`render_still` を利用。旧4カットと全編specは維持。動画は未制作（構図承認後）。

- **Step A 描画（`r30`）**: Colab L4、Blender 4.5.18 LTS、Cycles GPU（CUDA）、OptiXデノイズ、48 samples、1280×720 で全6カット描画・`s05_step_a_board.py` 比較ボード生成済み（中間 `r01`〜`r29` は削除済み）。Colab セッション停止確認済み（`No active sessions found on server.`）。成果物: [r30比較ボード](v4-qa/s05_step_a/r30/compare_board.png)
  - Cut 1（ユーザー呼称 Cut02 `cabin`）: 窓炎主照明＋弱めの昼間自然光フィル（`Cabin_DaylightWindow`）を反映し、**Opus 5.5 条件付き PASS** 達成（`male_visor [-6.8, 43.2]` / `flash [-49.6, 26.1]` / `grip [-194.5, 74.1]`）。
  - Cut 2（ユーザー呼称 Cut03 `trench`）: 高精細濡れコンクリート床＋Blender 4.5 Mantaflow OpenVDB（f80〜101直接ベイク）＋5基の太い白熱炎柱＆床衝突火球・湧き上がり蒸気（最大 `32.6px`）。残課題: 下半分の露出過多・白飛び抑制と茶灰色の横広がり煙層追加。
  - Cut 3（ユーザー呼称 Cut04 `tower`）: ワールド環境光の分離（`IsCameraRay`）による真の明暗コントラスト＋火炎バウンス光のボリューム散乱有効化で煙を暖色逆光化（`bells [0, 7.8]` / `tower_top [14.0, -27.2]`）。残課題: 地面奥の黒帯解消、サーチライト光筋起点と灯体位置の完全一致、球形 LOX タンク再配置（`lox [235.2, 35.2]`）。
  - Cut 4（ユーザー呼称 Cut05 `ascent`）: 深いコバルト〜夕日グラデーション＋2段ソニックブーム衝撃波コーン＋実海面の太陽反射＋深い影付き積雲（最大 `4.5px`）。残課題: 空と海の水平境界を大気ヘイズでなじませ、海面鏡面反射と雲底の平坦さを緩和。
  - Cut 5（ユーザー呼称 Cut06 `onboard`）: 強魚眼（`-0.26`）＋4K F-1 クラスター接続＋2176×3416 NASA ケープカナベラル衛星写真の正縦横比曲率投影＋大気ヘイズ（`pad [-10.4, 1.4]` / `horizon [-11.9, -23.5]`）。残課題: 胴体パネル凹凸・台形フィン造形強化と地表上の白い雲層の視認性向上。
  - Cut 6（ユーザー呼称 Cut07 `separation`）: 広い黒宇宙の分離隙間＋段間リング＆5基 J-2 露出＋昼側 Blue Marble＋8K 浮遊雲＋単一ボリューム大気（`earth_limb [-34.8, -8.4]` / `spent_rim [-93.2, 50.8]`）。残課題: 陸地の緑彩度低減、分離部の破片・ガス量感強化。
- **独立検品（Claude Opus 5.5 `effort=high`）**: **PASS 1 / 6（Cut 1 条件付き PASS、Cut 2〜6 FAIL）**。共通の最大要因として、Cut 3〜6 で採用している Scene 4 手続き生成ヒーロー機体がアップ/引きでローポリに見えている点が指摘された。
- **次の判断**: [r30比較ボード](v4-qa/s05_step_a/r30/compare_board.png) をユーザー確認し、①Cut 3〜6 の機体を新規 Tripo Max 8K 高精細 Saturn V（または既存 Scene 4 モデルのディテール大幅強化）へ差し替えるか、②上記カット別の露出・境界・雲・緑彩度のみを `r31` で仕上げるか判断待ち（動画は構図承認まで未制作）。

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
