---
name: previs-tripo-hd-asset
description: Dear Mars OP 用の新規3Dモデルを Tripo Max（HD v3.5 20〜25万ポリゴン → 8Kテクスチャ → PBR → 8K FBX、各工程レビュー付き）で生成し、Blender 4.5 / Colab へ安全に組み込む手順。
---

# Tripo Max HD アセット生成手順（4工程・段階レビュー必須）

手動制作と同じ順番で **「メッシュ → 8Kテクスチャ → PBR → 8K FBX」** を 1 工程ずつ実行し、**各工程の完了ごとにプレビュー画像を必ず目視レビュー**する。形状が崩れたままテクスチャや FBX へ進んではならない。

1. **工程1: HD v3.5 メッシュ生成（テクスチャなし・20〜25万ポリゴン）**
   - `tripo_text_to_model` または `tripo_image_to_model` を使用。
   - `family: "hd"`, `model_version: "v3.5-20261108"`, `geometry_quality: "detailed"`, `face_limit: 250000`, `texture: false`（`texture: false` のため `pbr`・`texture_quality`・`delight` は省略）。
   - `idempotency_key` は意図ごとに固定し、並列スロット上限を尊重して 1 件ずつ完了を待つ。各工程の送信・照会・取得は [軽量担当](../previs-orchestration/SKILL.md) に委譲し、親の目視確認後に次工程へ進む。応答が途絶えたら既存タスクを照合して二重発注を防ぐ。
   - **工程1レビュー**: `tripo_get_model_asset` でプレビュー画像をダウンロード・目視確認し、シルエット・対称性・貫通・欠損がないことを確認する。NG ならプロンプト／参照画像を修正して工程1からやり直す。

2. **工程2: 8K テクスチャ作成（`tripo_texture_model`）**
   - `source_model_id` に工程1の `model_id` を指定。
   - `texture_quality: "extreme"`（8K、4K は `"detailed"`、2K は `"standard"`）, `delight: true`, `prompt_text`（またはアップロード済み参照画像 `image_key`）を指定。
   - **重要**: `texture_mode` は**必ず省略**し、デフォルトの **Texture 3.5** を使用する（Texture 4.0 `"traditional"` は後続の `tripo_generate_pbr` が `fail` し BaseColor のみになるため禁止。`"native"` も 2K 固定のため 8K 時は禁止）。
   - **工程2レビュー**: `tripo_get_model_asset` でテクスチャ付きプレビューを目視確認し、配色・マーキング・パネルライン・破綻の有無を確認する。

3. **工程3: PBR マップ生成（`tripo_generate_pbr`）**
   - `source_model_id` に工程2で生成された `model_id` を指定。
   - **工程3レビュー**: `tripo_get_model_asset` で PBR プレビューを目視確認し、金属感・粗さ・反射の自然さを確認する。

4. **工程4: 8K FBX エクスポート（`tripo_export_model`）**
   - `source_model_id` に工程3で生成された `model_id` を指定。
   - `format: "fbx"`, `fbx_preset: "blender"`, `texture_packaging: "embedded"`, `texture_size: 8192`。
   - 完了後、`task.export_id` を `tripo_get_model_export` へ渡してダウンロード URL を取得し、`tools/previs_onecut/assets/tripo_blender/` へ保存する。
   - ※ Tripo の GLB 出力は `EXT_meshopt_compression` を含むため Blender 4.5 の標準 glTF アドオンでは直接読込不可。Blender 4.5 へは **8K embedded FBX** を正本として採用する。

5. **台帳登録と Drive 保管・Blender 配置**
   - [モデルの登録手順](../mars-model-write/SKILL.md) に従い、SHA-256、出典、取得 ID を記録して台帳を再生成する（`tripo_v2` ワークフローでは `tools/previs_onecut/assets/manifests/tripo_state.json` と `dearmars_assets_master.csv` を更新し、`python3 tools/model_catalog.py --scope op` で `docs/assets/op/` の `models.yaml` / `models.md` を同期する）。
   - Google Drive 上の既存モデルを再生成・差し替えする場合は、同名ファイル重複を防ぐため 本人用フォルダ・対象 ID・旧版の保管を確認して `gdrive files update <drive_id> <filepath>` でインプレース更新する。
   - Blender ではリンク複製（Collection Instance）で配置し、JSON の `verified_assets` に実読込 SHA を出力する。

## 初回ポーリング待機時間の目安（無駄な細切れ待機を避ける）
- 工程1（HD v3.5 メッシュ生成）：**`90s`**
- 工程2（Texture 3.5・8K テクスチャ）：**`135s`**
- 工程3（PBR マップ生成）：**`75s`**
- 工程4（8K FBX エクスポート）：**`15s`**
