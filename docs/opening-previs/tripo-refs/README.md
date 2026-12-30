# Tripo 参照画像とモデルの対応

[再利用ガイド](../../assets/reuse.md) ／ [画像からモデルを探す](../../assets/op/models.md#参照画像) ／ [OP 用台帳](../../assets/op/models.yaml)

## 探し方

| 目的 | 最初に見る資料 | 確かめること |
| --- | --- | --- |
| 絵コンテから候補を探す | [絵コンテ v5 の31コマ](../storyboard-v5/contact_sheet_31frames.jpg) → [制作表](../../../tools/previs_onecut/assets/manifests/dearmars_assets_master.csv) | `storyboard_refs` は制作計画のコマ番号。V8 の通し番号は[上映時刻表](../scenes/README.md)で調べる。 |
| 画像と形を見比べる | [v2 ギャラリー](v2/review_gallery.html) | Git を取得した端末で HTML を開く。生成済みと流用を絞り込み、カードから該当ファイルへ進む。メモは閲覧ブラウザ内だけに保存される。 |
| 生成したモデルを取り出す | [画像対応表](references.tsv) → [生成記録](../../../tools/previs_onecut/assets/manifests/tripo_state.json) | 生成時の画像、各処理の ID と `output_path`、Drive ID、SHA-256 を照合する。 |
| 他のモデルを流用する | [流用先と制約](v2/reuse.tsv) | 書棚は本の並び、胸部装備はカメラ部分のみ。近似の範囲を確認する。 |
| 再撮影に使う | [初回の目視検査](v2/f3d_qa_report.md) ／ [Blender 読み込み検査](v2/blender_qa_report.md) ／ [差し替えの履歴](v2/decisions.md) | 寸法、座標、材質とリグを確認してから撮影する。過去の候補や旧 ID から復元しない。 |

### 4面図と分割画像

月面宇宙服と操縦士は、4方向を個別に入力して生成した。各 `_4view.jpg` は同じ ID の `_ref.jpg` とバイト単位で一致する。生成した FBX は各1件。左右はファイル名の向きで扱う。

| 用途 | 構図 | 生成用の順序 |
| --- | --- | --- |
| 月面宇宙服 | [4面図](v2/p2_06_lunar_astronaut_4view.jpg) | [正面](v2/p2_06_lunar_astronaut_views/01_front.jpg) ／ [右](v2/p2_06_lunar_astronaut_views/02_right.jpg) ／ [背面](v2/p2_06_lunar_astronaut_views/03_back.jpg) ／ [左](v2/p2_06_lunar_astronaut_views/04_left.jpg) |
| AURORA 操縦士 | [4面図](v2/p3_04_aurora_pilot_4view.jpg) | [正面](v2/p3_04_aurora_pilot_views/01_front.jpg) ／ [右](v2/p3_04_aurora_pilot_views/02_right.jpg) ／ [背面](v2/p3_04_aurora_pilot_views/03_back.jpg) ／ [左](v2/p3_04_aurora_pilot_views/04_left.jpg) |

### 初期の資料

[人物](batch_a1_characters/_contact_sheet.jpg) ／ [宇宙服](batch_a2_astronauts/_contact_sheet.jpg) ／ [宇宙機](batch_b_spacecraft/_contact_sheet.jpg) ／ [小物](batch_c_props/_contact_sheet.jpg) ／ [植生とテクスチャ](batch_d_env_textures/_contact_sheet.jpg)

上の5枚は比較用の一覧。対応表は個々の画像を登録する。旧 v4 の [CSM と LM](../v4-qa/s06_step_a/tripo_ref_v01)、[F27 のヘルメット](../v4-qa/s07_step_a/review.md)も参照できる。v2 の [ヘルメット外殻](v2/p2_07_hero_helmet_shell_ref.jpg)には別の画像を使った。

## 復元・更新

リポジトリ直下で実行する。`--dry-run` は台帳と手元のファイルだけを照合する。足りないものは本人の Drive から取得する。内容が異なる既存ファイルは自動で置き換えない。

```bash
python3 tools/sync_v2_assets_from_gdrive.py --dry-run
# 未取得分があれば gdrive CLI で取得する
python3 tools/sync_v2_assets_from_gdrive.py
# ローカルの確認用フォルダにシンボリックリンクを用意する
python3 tools/collect_v2_gallery_models.py
```

[台帳の更新手順](../../assets/README.md#台帳の更新)に従い、生成先は `references.tsv` の `models` に、流用先は `v2/reuse.tsv` に記録する。流用やテクスチャだけの資料では `models` を空にする。対応モデルが確認できない画像は備考で区別する。
