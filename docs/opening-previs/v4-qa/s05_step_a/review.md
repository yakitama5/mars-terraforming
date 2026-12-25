# Scene 5 Step A 検証記録

[検証一覧](../README.md) ／ [Scene 5 進捗](../../TASKS.md#scene-5v4-基準作り直し対象)

## r100 の採用記録（2026-12-17）

- **Step A 描画（`r100`・全6カット Opus 5.5 PASS ＆ ユーザー構図承認済み）**: ユーザー承認済みの `r91`（Cut 01/02/04/05/06）を維持しつつ、Cut 03（`tower` / `f157`）の地面のみを Tripo Max 8K FBX 3種（瓦礫・砂利、ケーブル付き障壁、配管・タンクスキッド）＋4K シームレス地面テクスチャ2種（コンクリートエプロン・砂利路肩）＋濡れ水たまり・コンタクトAO・3D小石・海岸地平線シルエット・中景這い煙で抜本刷新。Colab L4 GPU、Blender 4.5.18 LTS、Cycles GPU（CUDA）、OptiXデノイズ、48 samples、1280×720 で描画・`s05_step_a_board.py` 比較ボード生成済み（中間 `r91`〜`r99` と ZIP は削除済み）。Colab セッション停止確認済み（`No active sessions found on server.`）。成果物: [r100比較ボード](r100/compare_board.png) ／ [Cut 03 最終静止画](r100/cut03_f157.png)
  - **新規 Tripo Max 8K PBR 素材（4工程目視レビュー合格）**: [previs-tripo-hd-asset/SKILL.md](../../../../.agents/skills/previs-tripo-hd-asset/SKILL.md) の4工程（HD v3.5 25〜30万ポリゴン → 8Kテクスチャ → PBR → 8K embedded FBX）に従い生成した `s05_saturn_v_full_8k.fbx`、および Cut 03 地面用 3点（`s05_pad_rubble_gravel_8k.fbx` / `s05_pad_barrier_cables_8k.fbx` / `s05_pad_equipment_pipes_8k.fbx`）＋4K地面テクスチャ2点（`launchpad_concrete_apron_4k.jpg` / `launchpad_gravel_shoulder_4k.jpg`）を適用・SHA 検証済み。
  - **独立検品（Claude Opus 5.5 `effort=high`・`Bash` 拡大クロップ許可）**: **`r91`（Cut 01/02/04/05/06）＋ `r100`（Cut 03）で全6カット PASS、ユーザーより「OK、いい感じだね」と Step A 構図承認取得済み（2026-12-17）**。
    - Cut 1（`cabin`）: **PASS（`r91` ユーザー承認済）** — 22mm 船内、3/4 プロファイルで右窓を向く金バイザー宇宙飛行士2名、手前グローブの操縦桿把持、中央隔壁による腰上フレーミング、窓外炎の暖色キーライト。
    - Cut 2（`trench`）: **PASS（`r91` ユーザー承認済）** — 20mm ローアングル 5基 F-1 クラスタ、赤ホールドダウンクランプ、鉄骨壁、火花、暖色排気と蒸気。
    - Cut 3（`tower`）: **PASS（`r100` Opus 5.5 PASS ＆ ユーザー承認済）** — 24mm 夕暮れ発射台、濡れたコンクリート水たまり・砂利・8K Tripo 瓦礫／障壁／配管スキッド・3D小石・設置影（コンタクトAO）・海岸地平線シルエット・中景を這う低層煙・赤 LUT・サターンV・6灯サーチライト光束・LOX球。
    - Cut 4（`ascent`）: **PASS（`r91` ユーザー承認済）** — 105mm 斜め上昇、段間 Prandtl-Glauert 凝結コーン、黄金色の雲海と海面反射、厚い噴煙。
    - Cut 5（`onboard`）: **PASS（`r91` ユーザー承認済）** — 18mm 機載俯瞰、4K Tripo F-1 ベル露出・フラッシュスラストスカート・ベベルフィン・波板ロールパターン、ケープカナベラル海岸線と地球の曲面水平線。
    - Cut 6（`separation`）: **PASS（`r91` ユーザー承認済）** — 65mm 軌道上分離、漆黒の宇宙と地球縁、5基 F-1 ベル＆開口インターステージ＆J-2 クラスタ、逆噴射・デブリ。
- **検証結果**: `python3 -m py_compile tools/previs_onecut/v4/s05_step_a_cuts.py tools/previs_onecut/v4/s05_step_a.py`、`bash -n tools/previs_onecut/v4/run_s05_step_a_colab.sh`、`shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` 全通過。アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は非変更のため `bash tools/check.sh` と iOS 実機検証は未実施。
