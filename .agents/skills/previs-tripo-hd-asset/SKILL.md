---
name: previs-tripo-hd-asset
description: Dear Mars OP 用の新規3Dモデルを Tripo Max（30万ポリゴン HD メッシュ・8K PBR）で生成し、Blender 4.5 / Colab へ安全に組み込む手順。
---

# Tripo Max HD アセット生成手順

1. **生成パラメータ（Tripo Max 最高品質）**
   - `tripo_text_to_model` または `tripo_image_to_model` を使用。
   - `family: "hd"`, `model_version: "v3.5-20261108"`, `geometry_quality: "detailed"`, `face_limit: 300000`
   - `texture: true`, `pbr: true`, `texture_quality: "extreme"`（8K）, `delight: true`
   - 並列スロット上限を尊重し、1件ずつ完了を確認する。`idempotency_key` は意図ごとに固定。

2. **エクスポート形式（FBX 推奨・Blender 4.5 注意事項）**
   - `tripo_export_model` で `texture_size: 8192` を指定。
   - **FBX（推奨・Blender 4.5 標準）**: `format: "fbx"`, `fbx_preset: "blender"`, `texture_packaging: "embedded"`（単一ファイル内蔵）または `"zip"`。Tripo の GLB 出力は `EXT_meshopt_compression` を含むため Blender 4.5 の標準 glTF アドオンでは直接読込不可。FBX ならそのまま無圧縮 8K PBR で安全に読込可能。
   - 必要であれば Blender 5.0+ または `gltf-transform` で非圧縮 GLB へ変換してから配置してもよい。

3. **台帳登録と配置**
   - `tools/previs_onecut/assets/tripo_blender/` へ保存し、`shasum -a 256` を `docs/opening-previs/tripo_blender.sha256` と `docs/opening-previs/render-inputs.md` に記録する。
   - Blender ではリンク複製（Collection Instance）で配置し、JSON の `verified_assets` に実読込 SHA を出力する。
