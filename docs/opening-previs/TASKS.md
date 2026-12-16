# Dear Mars OP
Scene 1〜4採用済み。次はScene 5の6セット実装と静止画比較。承認まで動画は作らない。全編の現行尺は [spec.py](../../tools/previs_onecut/v4/spec.py) を維持。[Scene 4終端](scene4_handoff.md) からハードカット。Scene 6以降は未確定。

## Scene 5 の現在地
添付6枚を順に再現。標準17.5秒（24fps・420コマ）。独立6セット実装（`tools/previs_onecut/v4/s05_step_a_cuts.py` / `run_s05_step_a_colab.sh`）で `s05_step_a.py` の `plan`・`configure_camera`・`render_still` を利用。旧4カットと全編specは維持。動画は未制作（構図承認後）。

- **Step A 描画（`r25`）**: Colab L4、Blender 4.5.18 LTS、Cycles GPU（CUDA）、OptiXデノイズ、48 samples、1280×720 で全6カット描画・`s05_step_a_board.py` 比較ボード生成済み（中間 `r01`〜`r24` は削除済み）。**Scene 4 承認済みヒーロー Saturn V（`s04_launchpad._load_trimmed_saturn_v`・太さ1.30倍・AO＋クリアコート PBR・S-IC 双黒柱・S-II チェッカー・3D楔フィン）および赤発射塔（`_build_tripo_lut_tower`）を直接流用**し、Cut 2 接写は 4K 彫刻 F-1 クラスター＋3層マッハダイヤモンド点火＋スパーク粒子、Cut 5/6 は魚眼レンズ歪み（`lens_distort=-0.14/-0.12`＋色収差）、Cut 4/5 は海・太陽光・立体積雲を誇張、Cut 6 は3層パララックス雲＋実影＋深いサファイア海面＋2層レイリー大気へ刷新。Colab セッション停止確認済み（`No active sessions found on server.`）。成果物: [r25比較ボード](v4-qa/s05_step_a/r25/compare_board.png)
- **構図収束（`r25` `delta_px`）**:
  - Cut 1: `male_visor [-10.2, 135.2]` / `grip [-236.2, 189.5]` / `flash [-63.7, 130.7]`（船内把持・窓炎の微調整余地あり）
  - Cut 2: 最大 `32.6px`（`clamp [5.4, 7.8]` / `mast [5.8, 32.6]`）
  - Cut 3: `bells [0, 7.8]` / `lox [-0.4, -3.2]` / `tower_top [15.0, -41.1]`
  - Cut 4: 最大 `4.5px`（`bells [-3.2, 4.5]`）
  - Cut 5: `pad [-10.4, 1.4]` / `horizon [-11.9, -23.5]`
  - Cut 6: `spent_rim [6.8, -0.4]` / `earth_limb [-12.2, -20.2]`
- **次の判断**: [r25比較ボード](v4-qa/s05_step_a/r25/compare_board.png) をユーザー確認し、①そのまま Step A 承認→12fps 試写へ進むか、②残る Cut 1 把持・窓炎や Cut 6 大気層帯の微調整を行うか判断待ち（動画は未制作）。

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
