# Dear Mars OP
Scene 1〜4採用済み。次はScene 5の6セット実装と静止画比較。承認まで動画は作らない。全編の現行尺は [spec.py](../../tools/previs_onecut/v4/spec.py) を維持。[Scene 4終端](scene4_handoff.md) からハードカット。Scene 6以降は未確定。

## Scene 5 の現在地
添付6枚を順に再現。標準17.5秒（24fps・420コマ）。独立6セット実装（`tools/previs_onecut/v4/s05_step_a_cuts.py` / `run_s05_step_a_colab.sh`）で `s05_step_a.py` の `plan`・`configure_camera`・`render_still` を利用。旧4カットと全編specは維持。動画は未制作（構図承認後）。

- **Step A 描画（`r38`）**: Colab L4、Blender 4.5.18 LTS、Cycles GPU（CUDA）、OptiXデノイズ、48 samples、1280×720 で全6カット描画・`s05_step_a_board.py` 比較ボード生成済み（中間 `r01`〜`r37` は削除済み）。Colab セッション停止確認済み（`No active sessions found on server.`）。成果物: [r38比較ボード](v4-qa/s05_step_a/r38/compare_board.png)
  - **新規 Tripo Max 8K PBR Saturn V（4工程目視レビュー合格）**: [previs-tripo-hd-asset/SKILL.md](../../.agents/skills/previs-tripo-hd-asset/SKILL.md) の4工程（HD v3.5 25万ポリゴン → 8Kテクスチャ → PBR → 8K embedded FBX）に従い生成した `s05_saturn_v_full_8k.fbx`（17.5MB）を Cut 3〜6（ユーザー呼称 Cut04〜07）の全屋外ロケットへ適用・SHA 検証済み。
  - **レビュー観点追加（2026-12-16 ユーザー指示）**: Opus 5.5 厳格レビューに「オブジェクト同士の重なり・貫通・浮き・配置破綻」「人体・手首・指の解剖学的ねじれ」を必須項目として追加済み。
  - Cut 1（ユーザー呼称 Cut02 `cabin`）: 窓枠と配管の重なりを解消、奥の男性飛行士をバイザーマスク分離で白スーツ化、右前腕を `+55°` 回内し手の甲をカメラ側へ向けた。残課題（FAIL）: 操縦桿グリップがまだ右手から左へ約80px離れており指が握り切れていない点、奥の飛行士の肩と手前ヘッドレストの接触。
  - Cut 2（ユーザー呼称 Cut03 `trench`）: **Opus 5.5 PASS（条件付き）** — 地面近くの砂埃クラウド3層・放射状の微小火花95粒・ノズル直下の高輝度黄白芯・背景空を隠す爆煙壁を追加し、`r37`→`r38` で合格。
  - Cut 3（ユーザー呼称 Cut04 `tower`）: 球形 LOX タンクを右サーチライト奥（`x=82, y=-32, 高さ26m`）へ再配置。残課題（FAIL）: LOX タンクをさらに奥・大型化して遠近感を強調、煙発生源を地面噴射溝まで下げ、右端の浮き配管を除去。
  - Cut 4（ユーザー呼称 Cut05 `ascent`）: 炎芯1.5倍延長・大型ベイパーコーン・逆光積雲＋右下海面露出（ユーザー評価「ひとまずはいい感じ」）。残課題（Opus FAIL）: 霧状の雲海を立体積雲＋海岸線背景へ強化。
  - Cut 5（ユーザー呼称 Cut06 `onboard`）: 4K Tripo F-1 クラスター（1.6倍スケール）接続＋海岸線復元＆緑彩度低減（ユーザー評価「ひとまずはいい感じ」）。残課題（Opus FAIL）: F-1 ノズル比率と不透明スカート調整、地上までの排気煙接続。
  - Cut 6（ユーザー呼称 Cut07 `separation`）: **Opus 5.5 PASS（条件付き）**（ユーザー評価「ひとまずはいい感じ」）。
- **独立検品（Claude Opus 5.5 `effort=high`・重なり/人体観点込み）**: **`r38` で PASS 2 / 6（Cut 2・Cut 6 条件付き PASS、Cut 1・3・4・5 FAIL）**。
- **次の判断**: [r38比較ボード](v4-qa/s05_step_a/r38/compare_board.png) をユーザー確認のうえ、①`r39` で残りの重なり・配置指摘（Cut 1 操縦桿の右掌密着＆ヘッドレスト離隔、Cut 3 LOX タンクさらなる遠景大型化＆煙接地、Cut 4/5 背景・ノズル仕上げ）を詰めて 6/6 PASS を目指すか、②ユーザー評価済みの Cut 4〜6 を現行採用として Cut 1・3 のみ仕上げるか判断待ち（動画は構図承認まで未制作）。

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
