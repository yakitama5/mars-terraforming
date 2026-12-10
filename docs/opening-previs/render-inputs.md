# Dear Mars OP の制作資産と復元手順

`develop` に絵コンテ v4、制作コード、テクスチャと雲の VDB、軽量なモーションクリップ、採用時の検品資料を収録する。Scene 1 の完成動画は小容量で、Scene 2 と Scene 8 の接続基準として使う。[Scene 1 完成動画](v4-qa/s01_space_aurora_mars/dear_mars_scene1_1080p_24fps_clean.mp4)

## Tripo / Blender 用モデル一式（Google Drive の写し・最優先の取得元）

`tools/previs_onecut/assets/tripo_blender/` は容量が大きいため Git 管理外にしている（`.gitignore` 83 行目）。作業に使う全ファイルを、ローカルと**同じ構成**で Google Drive に置いている。

- **Drive の場所**: `Dear Mars/3Dモデル/tripo_blender/` → [tripo_blender フォルダ](https://drive.google.com/drive/folders/12Mm3NQE0_ubIbOD3INj_l_15t8KwwpC7)（フォルダ ID `12Mm3NQE0_ubIbOD3INj_l_15t8KwwpC7`）
- **ローカルの配置先**: リポジトリ（または worktree）のルートから `tools/previs_onecut/assets/tripo_blender/`。Drive フォルダの中身を、サブフォルダ `char_von_braun_v40/`（FBX と `.fbm/` テクスチャ）も含めてそのまま置く。
- **照合**: `shasum -a 256 -c docs/opening-previs/tripo_blender.sha256`（2026-12-10 時点の 55 ファイル分。Drive 側にも同じ内容の `tripo_blender_SHA256SUMS.txt` を置いている）。鉛筆 v3・発射塔 v2・発射塔 v2 open の 3 点は 2026-12-10 に Drive へ保存し、Drive 上で SHA-256 一致を確認済み。
- **取得方法**: ブラウザでフォルダごとダウンロードして展開するか、`gdrive` CLI（Antigravity の Google Drive プラグイン）の `gdrive readonly ls 12Mm3NQE0_ubIbOD3INj_l_15t8KwwpC7` と `gdrive readonly download <FILE_ID> --out <配置先>` を使う。
- 同じ Mac で作業する場合の取得元: `.previs_colab_dist/worktrees/dear-mars-scene4/tools/previs_onecut/assets/tripo_blender/`。新しい worktree にはここからコピーするのが最も速い。
- **更新するときの決まり**: Tripo で素材を作り直して採用したら、(1) ローカルの `tripo_blender/` に置く、(2) Drive の同じフォルダにアップロードする、(3) `tripo_blender.sha256` を作り直す、(4) 下の表に model_id と SHA-256 を記録する、の 4 つをまとめて行う。

### Scene 4 で現在使用・準備中の主な素材

| ファイル | 内容・状態 |
| --- | --- |
| `char_von_braun_v40/`（FBX＋`.fbm/`） | **研究者の現行版（`S04_CHARACTER=v40`・既定）**。ユーザーが Tripo で作成し、Blender で扱いやすいよう FBX 化してリグ（65 ボーン）を付けたもの。8K RGB と 4K Normal / Roughness / Metallic。FBX の SHA-256 は `6abaa6385fec4377d93622713c288c3a957b3c79c94350a830a52313fd5c8075`。ユーザーがアップロードした元データは [char_von_braun_v40（ユーザー提供）](https://drive.google.com/drive/folders/1ZUwUcHhsfcce2ugRGmSERkrG45wSk8lp) にもある。 |
| `prop_drafting_pencil_v2_4k.glb` | Tripo HD v3.5 で作った鉛筆 v2（model `01a25940-aaa7-7e44-a280-27740c9ded2b`）。**軸の下側に金色の小さな突起が 4 つある不具合**があるため、刻印の指定を外して再生成し、下の v3 に差し替え済み（`qa_v40_2` 以降は使わない）。 |
| `prop_saturn_v_lut_4k.glb` | Tripo HD v3.5 で作った F18 の赤い発射塔（LUT）（task `01a2593f-7df4-71e3-b307-56cb8e572a0d` / model `01a25942-4f2c-7a33-b128-ddee8ff0962e`、26.9 MiB、SHA-256 `4bed317f9e339c31034399b03075d6b04843a128dd5f54df7a7073af0d595757`）。赤い鉄骨・3 本のスイングアーム・質感は良好だが、実物より**ずんぐりした縦横比**。再生成した下の v2（open 版）に差し替え済み（`qa_v40_2` 以降は使わない）。 |
| `prop_drafting_pencil_v3_4k.glb` | **鉛筆 v3（2026-12-09・採用済み。`qa_v40_2` の F15 / F16 で使用）**。Tripo HD v3.5 の text-to-model（task `01a25a87-eac4-778f-80dc-7c6e9c6ce55a` / model `01a25a89-2aee-79e9-81b6-bbe36e765e81`、10.9 MiB、SHA-256 `8106bcf693281bed2c40c3935f0a020e411bcfbb94c707ce7feeff04c66d9377`）。刻印・文字の指定を外して再生成し、連結成分 1・突起 0・軸は直線。シーンでは外形基準（2×p95 半径）で直径 8.0 mm・全長 185.0 mm に正規化した（実測。最大半径の 2 倍は 8.66 mm で突起なし）。 |
| `prop_saturn_v_lut_v2_4k.glb` | 赤い発射塔 v2 の生成そのまま（task `01a25a88-33b1-796b-b9a1-3b5e76988af1` / model `01a25a8a-722b-737b-8e43-b2d2d8faa19d`、F18 絵コンテの切り抜きを入力にした image-to-model、32.2 MiB、SHA-256 `5e39e72c26698bd4a903d94c3ac068079f59a1131b6863ead3965c1584878481`）。細長い比率（全高/軸幅 約 8）・3 本のスイングアーム・裾広がり。格子の内側に暗灰色の内部コアがあるため、シーンでは下の open 版を使う。 |
| `prop_saturn_v_lut_v2_open_4k.glb` | **赤い発射塔 v2 open（採用済み。`qa_v40_2` の F18 で使用）**。上の v2 から暗灰色の内部コアの三角形だけを色判定で除いた派生版（三角形 54% 削減、テクスチャ・UV は無改変、19.5 MiB、SHA-256 `239cd978e3bed5e4fcc43f8da84e859e2cd4fc5d5e2f7a6a59205f62459ddb2d`）。F18 のように格子越しに空が透ける。シーンでは全高 120.0 m に正規化し、アームの高さ比 `0.3688 / 0.5549 / 0.7397`（絵コンテ `0.369 / 0.553 / 0.741`）でロケット側（+X）へ向け、金属度は `0.22`（Tripo の元は定数 1.0 前後）に下げている。 |
| `prop_drafting_pencil_4k.glb` / `prop_vintage_mug_4k.glb` / `prop_shelf_books_row_4k.glb` / `prop_vab_complex_4k.glb` | Scene 4 の小物と VAB の 4K 版（`qa_v40_1` で使用。`qa_v40_2` 以降、鉛筆は上の v3 に替わり、マグ・本・VAB は引き続き使う）。 |
| `char_von_braun_4k.glb` / `char_von_braun_v35_4k.glb` | 研究者の旧版。参照用に残している。 |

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

## Scene 4 人物（MPFB 2.0.18 + MakeHuman CC0）※ 不採用

> 2026-12-09 時点で MPFB 版は**ユーザーが不採用と判断**しており、既定は `S04_CHARACTER=v40`（上の表）。以下は記録として残している。

`S04_CHARACTER=mpfb` では、Tripo の人物ではなく MPFB 2.0.18 を Blender 4.5 ヘッドレスで使って人物を生成する。
`tools/previs_onecut/colab/bootstrap_mpfb.sh` が MPFB 本体、MakeHuman の CC0 アセット、skins02 を SHA-256 固定で
`/content/v4_env_cache/mpfb` に取得する（URL と SHA-256 は同スクリプト冒頭にある）。`run_scene_colab_cli.sh` が自動実行する。
クレジット: MPFB (MakeHuman Community)、MakeHuman system assets (CC0)。`S04_CHARACTER=tripo` で従来の Tripo 人物に戻せる。
