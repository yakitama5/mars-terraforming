# Dear Mars OP の制作資産と復元手順

`develop` に絵コンテ v4、制作コード、テクスチャと雲の VDB、軽量なモーションクリップ、採用時の検品資料を収録する。Scene 1 の完成動画は小容量で、Scene 2 と Scene 8 の接続基準として使う。[Scene 1 完成動画](v4-qa/s01_space_aurora_mars/dear_mars_scene1_1080p_24fps_clean.mp4)

## 動画とモデルの保管先

| 内容 | 保管状況と用途 |
| --- | --- |
| Scene 2 完成動画（92.7 MiB） | Google Drive に保管済み。1080p・24fps・26.5 秒・636 コマ。[Drive で再生](https://drive.google.com/file/d/13xR13_L9vwor8ep1e_d2rKfKjqlPPGL5/view?usp=drivesdk) |
| 共通モデル ZIP（155.2 MiB） | Google Drive に保管済み。AURORA、狩人、アポロ系、Scene 3 以降の土台を含む 32 ファイル。[tripo_v4_assets.zip](https://drive.google.com/file/d/1EamOCoephe8_kqovzyJ7HRkCkylBawxf/view?usp=drivesdk) |
| Scene 2 追加モデル ZIP（60.0 MiB） | `dear_mars_op_v4_scene2_models.zip`。採用マンモス、アカシア 2 種、砂岩地形の 4 ファイル。ローカルで作成・照合済み。[既存の Drive フォルダ](https://drive.google.com/drive/folders/1vBDg0GYUITXYmk4-QuDY7UjTYCHV5YG6) への保管を提案中。 |

同じ Mac では Scene 2 の作業ツリーの `~/.codex/worktrees/dear-mars-scene2/mars_terraforming/.previs_colab_dist/opening-develop-handoff/dear_mars_op_v4_scene2_models.zip` が追加モデル ZIP の取得元になる。別端末で復元するときはこの ZIP を使う。Drive に保管した時点で上の表に取得リンクを記す。

Scene 2 の追加モデル ZIP の SHA-256 は `c1f300f94a36d7562ba65b7470987f800e784144a8cb8af18c4b291df8b4b5e4`。採用マンモスのファイルは `tools/previs_onecut/assets/s02_mammoth/char_mammoth_s02_anatomical.glb` に展開する。モーションクリップは同じ場所に Git で収録済み。

Scene 2 の最終フレーム、キーフレームと絵コンテ比較は [検品資料](v4-qa/s02_mars_sun_savanna/) に掲載。素材の利用条件と改変は [クレジット資料](v4-qa/s02_mars_sun_savanna/stills-review-relight/scene2_stills_sources.md) を参照。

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
