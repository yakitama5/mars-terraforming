# Dear Mars OP の制作資産と復元手順

`develop` に絵コンテ v4、制作コード、テクスチャと雲の VDB、軽量なモーションクリップ、採用時の検品資料を収録する。Scene 1 の完成動画は小容量で、Scene 2 と Scene 8 の接続基準として使う。[Scene 1 完成動画](v4-qa/s01_space_aurora_mars/dear_mars_scene1_1080p_24fps_clean.mp4)

## 動画とモデルの保管先

| 内容 | 保管状況と用途 |
| --- | --- |
| Scene 2 完成動画（92.7 MiB） | Google Drive に保管済み。1080p・24fps・26.5 秒・636 コマ。[Drive で再生](https://drive.google.com/file/d/13xR13_L9vwor8ep1e_d2rKfKjqlPPGL5/view?usp=drivesdk) |
| 共通モデル ZIP（155.2 MiB） | Google Drive に保管済み。AURORA、狩人、アポロ系、Scene 3 以降の土台を含む 32 ファイル。[tripo_v4_assets.zip](https://drive.google.com/file/d/1EamOCoephe8_kqovzyJ7HRkCkylBawxf/view?usp=drivesdk) |
| Scene 2 追加モデル ZIP（60.0 MiB） | `dear_mars_op_v4_scene2_models.zip`。採用マンモス、アカシア 2 種、砂岩地形の 4 ファイル。ローカルで作成・照合済み。[既存の Drive フォルダ](https://drive.google.com/drive/folders/1vBDg0GYUITXYmk4-QuDY7UjTYCHV5YG6) への保管を提案中。 |
| Scene 3 完成動画（21.4 MiB） | Google Drive に保管済み。1080p・24fps・14.0 秒・固有 336 コマ・クリーン版（SHA-256: `df7b3d83166c261ad562e04549fbc525b9540f5981d0e95463f711a890fb203f`）。[Drive で再生](https://drive.google.com/file/d/1mSGffK7YmDaDrYrTg6KGWJx4MOvWy1H9/view?usp=drivesdk) |
| Scene 4 研究者 4K PBR モデル（19.9 MiB） | `char_von_braun_4k.glb`。従来 2K 版のジオメトリ・UV・78 ボーン・法線を無改変保持し BaseColor/ORM を 4K 化（SHA-256: `4925f26b7bacda640a5f93bcc15ec5c00f5c78053a593a56c288fe484f6ce4c4`）。ローカル `tools/previs_onecut/assets/tripo_blender/` で作成・Scene 4 試写採用・Opus 5.5 `PASS` 済み。[既存の Drive フォルダ](https://drive.google.com/drive/folders/1vBDg0GYUITXYmk4-QuDY7UjTYCHV5YG6) への保管を提案中。 |
| Scene 4 確認用通し試写（5.5 MiB） | `dear_mars_scene4_720p_12fps_previs.mp4`。720p・12fps・18.0 秒・固有 216 コマ・クリーン版（SHA-256: `3b2dd6823f5adbdd5d66e9acb7c117d0b11aa8054a3c248318e3ae0db4a6629d`）。ローカル `.previs_colab_dist/worktrees/dear-mars-scene4/.previs_colab_dist/s04-previs/` に保管（ユーザー承認後に 1080p マスター描画予定）。 |
| Scene 5 先行 4K PBR モデル 3 体（計 72.7 MiB） | `prop_f1_engine_bell_4k.glb`（25.0 MiB / SHA-256: `4959139d...`）、`char_astronaut_apollo_female_4k.glb`（24.8 MiB / SHA-256: `3eb83949...`）、`char_astronaut_apollo_male_4k.glb`（22.9 MiB / SHA-256: `8b2b643c...`）。従来 2K 版のジオメトリ・UV・法線・78 ボーンを無改変保持し 4K BaseColor/ORM へ差し替え済み（ローカル `tools/previs_onecut/assets/tripo_blender/`）。[既存の Drive フォルダ](https://drive.google.com/drive/folders/1vBDg0GYUITXYmk4-QuDY7UjTYCHV5YG6) への保管を提案中。 |

同じ Mac では Scene 2 の作業ツリーの `~/.codex/worktrees/dear-mars-scene2/mars_terraforming/.previs_colab_dist/opening-develop-handoff/dear_mars_op_v4_scene2_models.zip` が追加モデル ZIP の取得元になる。別端末で復元するときはこの ZIP を使う。Drive に保管した時点で上の表に取得リンクを記す。

Scene 2 の追加モデル ZIP の SHA-256 は `c1f300f94a36d7562ba65b7470987f800e784144a8cb8af18c4b291df8b4b5e4`。採用マンモスのファイルは `tools/previs_onecut/assets/s02_mammoth/char_mammoth_s02_anatomical.glb` に展開する。モーションクリップは同じ場所に Git で収録済み。

Scene 2 の最終フレーム、キーフレームと絵コンテ比較は [検品資料](v4-qa/s02_mars_sun_savanna/) に掲載。素材の利用条件と改変は [クレジット資料](v4-qa/s02_mars_sun_savanna/stills-review-relight/scene2_stills_sources.md) を参照。

Scene 3 の最終フレーム、キーフレーム、絵コンテ比較、Opus 5.5 検証結果、外部素材クレジット、および Scene 4 研究者 4K PBR の比較資料は [Scene 3 検証記録](v4-qa/s03_hunt_moon_sea/review.md) に掲載。Scene 3 のコード ZIP 生成は `python3 tools/previs_onecut/v4/colab_bundle_v4.py code --scene s03_hunt_moon_sea` を使用する。

## 新しい作業場所で復元する

リポジトリのルートで実行する。以下は両 ZIP の保存先が `~/Downloads` の場合。共通 ZIP の中は `tripo_blender/`、追加 ZIP の中はリポジトリからの相対パスで始まる。

```bash
unzip -n ~/Downloads/tripo_v4_assets.zip -d tools/previs_onecut/assets
unzip -n ~/Downloads/dear_mars_op_v4_scene2_models.zip -d .
shasum -a 256 -c docs/opening-previs/render-inputs-v4.sha256
```

Scene 1 や Scene 3 の現行コードで着手する場合は共通モデル ZIP で始められる。Scene 3 の冒頭で Scene 2 の採用モデルを引き継ぐときは追加 ZIP も復元する。既存ファイルのチェックサムが異なる場合は、その作業版を保全してから採用版に揃える。

レンダー用のコード ZIP は作業ツリーから作り直す。Scene 2 のコード ZIP には追加モデルのうち採用マンモスと Git 管理の対応クリップが入り、残りのモデルはシーン別ハーネスが梱包する。

```bash
python3 tools/previs_onecut/v4/colab_bundle_v4.py code --scene s02_mars_sun_savanna
```

全資産が揃った状態を確認する場合は `python3 tools/previs_onecut/v4/colab_bundle_v4.py preflight`。通し付きの引き渡し用 ZIP やバイナリパッチは、その版の記録または Git の差分から作成できる。レンダー途中の出力、試作動画、Colab の作業ファイルとキャッシュは生成物として扱う。

## Scene 4 人物（MPFB 2.0.18 + MakeHuman CC0）

`S04_CHARACTER=mpfb`（既定）では、Tripo の人物ではなく MPFB 2.0.18 を Blender 4.5 ヘッドレスで使って人物を生成する。
`tools/previs_onecut/colab/bootstrap_mpfb.sh` が MPFB 本体、MakeHuman の CC0 アセット、skins02 を SHA-256 固定で
`/content/v4_env_cache/mpfb` に取得する（URL と SHA-256 は同スクリプト冒頭にある）。`run_scene_colab_cli.sh` が自動実行する。
クレジット: MPFB (MakeHuman Community)、MakeHuman system assets (CC0)。`S04_CHARACTER=tripo` で従来の Tripo 人物に戻せる。
