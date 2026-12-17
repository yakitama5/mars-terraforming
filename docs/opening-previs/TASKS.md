# Dear Mars OP
Scene 1〜4採用済み。次はScene 5の6セット実装と静止画比較。承認まで動画は作らない。全編の現行尺は [spec.py](../../tools/previs_onecut/v4/spec.py) を維持。[Scene 4終端](scene4_handoff.md) からハードカット。Scene 6以降は未確定。

## Scene 5 の現在地
添付6枚を順に再現。標準17.5秒（24fps・420コマ）。独立6セット実装（`tools/previs_onecut/v4/s05_step_a_cuts.py` / `run_s05_step_a_colab.sh`）で `s05_step_a.py` の `plan`・`configure_camera`・`render_still` を利用。旧4カットと全編specは維持。動画は未制作（構図承認後）。

- **Step A 描画（`r91`・全6カット Opus 5.5 PASS 達成）**: Colab GPU（L4 5回連続503後にユーザー許可の T4 フォールバックで実検証完了）、Blender 4.5.18 LTS、Cycles GPU（CUDA）、OptiXデノイズ、48 samples、1280×720 で全6カット描画・`s05_step_a_board.py` 比較ボード生成済み（中間 `r01`〜`r90` は削除済み）。Colab セッション停止確認済み（`No active sessions found on server.`）。成果物: [r91比較ボード](v4-qa/s05_step_a/r91/compare_board.png)
  - **新規 Tripo Max 8K PBR Saturn V（4工程目視レビュー合格）**: [previs-tripo-hd-asset/SKILL.md](../../.agents/skills/previs-tripo-hd-asset/SKILL.md) の4工程（HD v3.5 25万ポリゴン → 8Kテクスチャ → PBR → 8K embedded FBX）に従い生成した `s05_saturn_v_full_8k.fbx`（17.5MB）および Cut 1/4/5/6 用高精細背景プレート（`tools/previs_onecut/assets/s05_earth_sat/`）を適用・SHA 検証済み。
  - **独立検品（Claude Opus 5.5 `effort=high`・`Bash` 拡大クロップ許可・7行厳格フォーマット）**: **`r91` で `VERDICT: PASS 6 / 6` 達成**（Cut 01〜06 すべて PASS）。
    - Cut 1（`cabin`）: **PASS** — 22mm 船内、3/4 プロファイルで右窓を向く金バイザー宇宙飛行士2名、手前グローブの操縦桿把持、中央隔壁による腰上フレーミング、窓外炎の暖色キーライト。
    - Cut 2（`trench`）: **PASS** — 20mm ローアングル 5基 F-1 クラスタ、赤ホールドダウンクランプ、鉄骨壁、火花、暖色排気と蒸気。
    - Cut 3（`tower`）: **PASS** — 24mm 夕暮れ発射台、赤 LUT・サターンV、左右6灯サーチライト光束、球状ボリューム横流れ煙、遠方真円 LOX タンク、コンクリート地面。
    - Cut 4（`ascent`）: **PASS** — 105mm 斜め上昇、段間 Prandtl-Glauert 凝結コーン、黄金色の雲海と海面反射、厚い噴煙。
    - Cut 5（`onboard`）: **PASS** — 18mm 機載俯瞰、4K Tripo F-1 ベル露出・フラッシュスラストスカート・ベベルフィン・波板ロールパターン、ケープカナベラル海岸線と地球の曲面水平線。
    - Cut 6（`separation`）: **PASS** — 65mm 軌道上分離、漆黒の宇宙と地球縁、5基 F-1 ベル＆開口インターステージ＆J-2 クラスタ、逆噴射・デブリ。
- **検証結果**: `python3 -m py_compile tools/previs_onecut/v4/s05_step_a_cuts.py tools/previs_onecut/v4/s05_step_a.py`、`bash -n tools/previs_onecut/v4/run_s05_step_a_colab.sh`、`shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` 全通過。アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は非変更のため `bash tools/check.sh` と iOS 実機検証は未実施。
- **次の判断**: [r91比較ボード](v4-qa/s05_step_a/r91/compare_board.png) をユーザー最終確認のうえ、構図承認後に Step B（720p × 12fps 試写動画）へ進む（動画は承認まで未制作）。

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
