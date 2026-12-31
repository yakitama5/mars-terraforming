# 制作素材の保管と更新

[資料トップ](../README.md) ／ [章別の再利用ガイド](reuse.md) ／ [Google Drive の Assets](https://drive.google.com/drive/folders/14pr2jjr47cdG8kcbNTnhQJc4Ti8qVaW6) ／ [確認状況](TASKS.md)

今後使う資料は[再利用ガイド](reuse.md)から、個々のモデルは[分類別の一覧](models.md)から探す。絵コンテ・質感・設計原本・付属画像をファイル名やハッシュで探すときは[制作素材の索引](materials.tsv)を使う。公開リポジトリには制作資料と軽量な素材を置き、Drive の制作原本と試写データは本人の非共有フォルダで扱う。

## まとめて閲覧する

本人用 Drive に用途別の検索用 ZIP がある。フォルダ構成を保って展開し、目的の `index.html` をブラウザで開く。

| 用途 | 本人用 Drive | 展開後の入口 |
| --- | --- | --- |
| ゲーム | `ゲーム制作/制作資料/Dear_Mars_game_assets.zip` | `Dear_Mars_game_assets/index.html` |
| OP | `OP制作/制作資料/Dear_Mars_assets.zip` | `Dear_Mars_assets/index.html` |

検索に通信は不要。重い原本は「Drive で開く」で個別に取得する。[V9 の試写・復元](../opening-previs/render-inputs.md#v9-試写版の復元)、[V8 の試写・復元](../opening-previs/render-inputs.md#v8-試写版の復元)、[V7 固定版の試写・復元](../opening-previs/render-inputs.md#v7-試写版の復元)は別フォルダで管理している。

- 名前、用途、パス、SHA-256 を検索できる。モデルのサムネイルから参照画像、右のリンクから実ファイルを開く。
- 展開した各フォルダの直下で `shasum -a 256 -c SHA256SUMS.txt` を実行すると、同梱ファイルを照合できる。
- 更新時は下の手順で台帳を整え、リポジトリ直下で `python3 tools/pack_asset_guide.py --scope game` または `python3 tools/pack_asset_guide.py --scope op` を実行する。[作成処理](../../tools/pack_asset_guide.py)は Git 管理の資料を用途別に `build/` の ZIP にまとめる。既存ファイルを残すときは `--output` に新しい ZIP 名を指定する。

## 3Dモデル

[モデルの入口](models.md)で[ゲーム用の台帳](game/models.yaml)と[OP 用の台帳](op/models.yaml)を選ぶ。ファイル名が同じでも、用途と配置先が異なるものは別々に数える。

| 用途 | 入手先と使い方 |
| --- | --- |
| ゲーム用 Tripo | [制作状況と登録方法](game/README.md)。参照画像と原本は本人用 Drive の `ゲーム制作/3Dモデル`、採用 GLB は `assets/game/models/`。 |
| ゲームのタイトル | [宇宙機の出典](../game/title/title-spacecraft-assets.md) と [ビルド手順](../game/development.md)。Git の GLB から生成する。 |
| OP の加工済みモデル | [3Dモデル](https://drive.google.com/drive/folders/1vBDg0GYUITXYmk4-QuDY7UjTYCHV5YG6) → [tripo_blender](https://drive.google.com/drive/folders/12Mm3NQE0_ubIbOD3INj_l_15t8KwwpC7) ／ [s02_mammoth](https://drive.google.com/drive/folders/1Qc_biysD12PB_bX_kcRP1cnK3OuQwwiQ)。[復元手順とライセンス](../opening-previs/render-inputs.md) に従う。 |
| Tripo v2 の撮影候補 | [参照画像・生成記録・流用先](../opening-previs/tripo-refs/README.md)から選ぶ。生成した FBX は Drive の `3Dモデル/tripo_v2`、流用品は [流用表](../opening-previs/tripo-refs/v2/reuse.tsv) の各パスへ復元する。 |
| Scene 5 の加工前素材 | [原本](https://drive.google.com/drive/folders/13Rhbe-YFGkG7qjyujwdW2RwMRf5gnn51) → [ZIP](https://drive.google.com/drive/folders/1rcdUuO9_K46Ql_hcwEMyv7NA7UoY1XWX) ／ [FBX と付属画像](https://drive.google.com/drive/folders/1QwgO4eC8scMuy2W-7K_Vi0v8d6uuo5Yt)。[ファイル別の照合表](../opening-previs/s05-tripo/sources.tsv) から取得する。 |

## 絵コンテと映像

- [絵コンテ v5](../opening-previs/storyboard-v5/README.md) が構図の基準。V8 で変わったカットと時刻は [7章の上映表](../opening-previs/scenes/README.md)、映像と音源は[試写・復元手順](../opening-previs/render-inputs.md#v8-試写版の復元)を参照する。
- 個人用 Drive の `OP制作/V8` と `OP制作/V7` には上映版とその照合用台帳を固定保存する。新しい台帳を同名で上書きしない。
- ゲームの見え方は [画面の記録](../screenshots/README.md) と [導入・表情の動画](../videos/README.md) で比較する。

### 旧版の保管記録

- [絵コンテ v4](../opening-previs/storyboard-v4/README.md) は Git が正本。[Drive の閲覧用ボードと一式 ZIP](https://drive.google.com/drive/folders/1tqxWQEZ6ymEb5REqN3xEptwvXUoDg6mU) は版ごとに保管する。変更後の構図は [シーン別の採用記録](../opening-previs/scenes/README.md) を優先する。
- [背景・地面](https://drive.google.com/drive/folders/1Jou_pof_sweKvBla9rXBg7pyMq1h9WtG) は [Scene 5 の画像](../../tools/previs_onecut/assets/s05_earth_sat) の控え。
- [OP制作](https://drive.google.com/drive/folders/1TxgjI-JaL54PQXIO7c-e9IV_YgoJNLa0) には Colab 用ファイルと [Scene 02–03](https://drive.google.com/drive/folders/1qJvAAyR7lDammOG7T9nkyc-SDbKPV1uE)、[Scene 04](https://drive.google.com/drive/folders/18o0A6VU5s1GOrWOV6Qgglv3-kG1etCkJ)、[Scene 05](https://drive.google.com/drive/folders/1sIXrOokf3O-JG66mgjijMsYoJ_E3eiZi) の成果物を置く。

[Colab ノートブックの移動対応版](https://drive.google.com/file/d/1rLk5EIw9LbAppVPPCruPDdguJ9n6E5Lk/view) は旧 v4 ZIP 用。Drive の旧ノートは当時の出力を含むためそのまま残す。絵コンテ v4 の Scene 5 は [制作ガイド](../opening-previs/scenes/scene5.md) を参照する。

Scene 6 の [FBX 原本と Blender 調整版](../opening-previs/render-inputs.md#scene-6-の機体-v01) を追加する前の 2026-12-18 の Drive 控えは [モデル台帳（126件）](https://drive.google.com/file/d/13w4JONV99L_DYAW5DNqbdY2AgPYMDhnX/view) と [SHA-256 一覧（付属ファイルを含む102件）](https://drive.google.com/file/d/1LpAzWgcz0sDeTkoz2eC23V2Cdh6gSDCT/view)。Git の台帳を優先する。

## 制作機での復元

ゲーム用の原本は[ゲームの復元手順](game/README.md#原本を復元する)で取得する。以下は OP の復元手順。

Drive へのアクセスには `gdrive` CLI v3 で認証した本人用アカウントを使う。二つの一覧には共通の流用品があるため、両方を使う場合も照合済みのファイルは再取得しない。異なる内容を見つけたら保持し、取得を見送った理由を表示する。

```bash
# 未取得・不一致の確認。ここでは通信しない
python3 tools/sync_v2_assets_from_gdrive.py --common --dry-run
python3 tools/sync_v2_assets_from_gdrive.py --dry-run

# 共通素材、次いで Tripo v2 の制作表から不足分だけ復元する
python3 tools/sync_v2_assets_from_gdrive.py --common
python3 tools/sync_v2_assets_from_gdrive.py
python3 tools/collect_v2_gallery_models.py
python3 tools/collect_v2_gallery_models.py --check
shasum -a 256 -c docs/opening-previs/tripo_blender.sha256
```

Scene 5 の [FBX 原本と付属画像](../opening-previs/s05-tripo/sources.tsv) から再変換する場合は、`python3 tools/sync_v2_assets_from_gdrive.py --scene5 --dry-run` で不足を確認し、`--dry-run` を外して取得する。[制作機と Colab の配置](../opening-previs/render-inputs.md#2026-12-15-scene-5-追加素材)を参照する。

## 台帳の更新

[ゲームの台帳](game/models.md)は [ゲームの制作記録](game/tripo.json) を更新し、`python3 tools/model_catalog.py --scope game` で再生成する。[手順と確認項目](game/README.md#更新と確認)を参照する。以下の表とコマンドは OP 用。

全区分の復元後は `python3 tools/model_catalog.py --check-local` でモデル、参照画像、絵コンテ、材質と付属画像の実ファイルをまとめて照合する。`python3 tools/check_docs.py --local` は過去の試写データと検品用の画像もそろった制作機で使う。

[生成器](../../tools/model_catalog.py)が [OP の YAML](op/models.yaml) と [一覧](op/models.md)、[制作素材の索引](materials.tsv) を同時に出力する。YAML はパスと SHA-256 が同じ加工済みモデルの取得 ID を引き継ぐため、削除せずに更新する。中身を差し替えた場合は、保管後に照合したファイル ID を再指定する。

| 対象 | 更新する記録 |
| --- | --- |
| Git のモデル | 出典と利用条件を確認し、対象ファイルを Git のインデックスへ追加してから再生成する。 |
| 加工済みモデル | [SHA-256 一覧](../opening-previs/tripo_blender.sha256)、[配置と出典](../opening-previs/render-inputs.md)、本人用 Drive の取得 ID。Scene 2 の一括復元には[旧版の追加 ZIP](../opening-previs/render-inputs.md#動画とモデルの保管先)と[v4 の照合表](../opening-previs/render-inputs-v4.sha256)を使う。 |
| Scene 5 原本 | [原本表](../opening-previs/s05-tripo/sources.tsv)と[変換履歴](../opening-previs/s05-tripo/models.json)。`drive_path` は原本フォルダからの相対パス、`derived_path` は変換後の配置先。 |
| Tripo 参照画像 | Git の画像と[対応表](../opening-previs/tripo-refs/references.tsv)。生成品と既存流用の記入方法は[画像の案内](../opening-previs/tripo-refs/README.md)に従う。 |
| Tripo v2 の状態変更 | [制作表](../../tools/previs_onecut/assets/manifests/dearmars_assets_master.csv)、[生成記録](../../tools/previs_onecut/assets/manifests/tripo_state.json)、[流用先](../opening-previs/tripo-refs/v2/reuse.tsv)の ID とパスを照合する。 |

リポジトリのルートから実行する。Drive 上で追加・移動があれば [棚卸し](../../tools/gdrive_inventory.py) を一時ファイルに出力し、対象外の情報が混入していないことを確認してから [一覧の元データ](../../tools/previs_onecut/assets/manifests/gdrive_dearmars_inventory.json) を更新する。取得先の共有範囲は変えない。

```bash
# 加工済みモデルの追加・差し替え・取得 ID 変更時は ID_JSON に「ファイル名 → Drive のファイル ID」の JSON を指定する
if [ -n "${ID_JSON:-}" ]; then
  python3 tools/model_catalog.py --scope op --drive-ids "$ID_JSON"
else
  python3 tools/model_catalog.py --scope op
fi
python3 tools/build_ref_gallery.py
python3 tools/model_catalog.py --scope op --check
python3 tools/build_ref_gallery.py --check
python3 tools/check_docs.py
```

通常の検査は Drive に接続しない。Drive の登録内容は棚卸し時点の ID・ファイル名・サイズと比較する。保管時は Drive 上で ID・ファイル名・サイズ・SHA-256 を確認し、取得後は手元で再照合する。共通素材がそろっている場合は `shasum -a 256 -c docs/opening-previs/tripo_blender.sha256`、v2 は `python3 tools/sync_v2_assets_from_gdrive.py --dry-run` を使う。実施した範囲、未確認の素材、次の作業は[保管と検証の記録](TASKS.md)に残す。
