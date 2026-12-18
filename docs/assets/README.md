# Assets

[資料トップ](../README.md) ／ [Google Drive の Assets](https://drive.google.com/drive/folders/14pr2jjr47cdG8kcbNTnhQJc4Ti8qVaW6) ／ [確認状況](TASKS.md)

## 3Dモデル

[分類別にモデルを見る](models.md) ／ [モデル台帳](models.yaml) は用途（opening・title）→ 分類 → ファイルの順にたどる。ファイル名が同じでも、用途と配置先が異なるものは別々に数える。

| 用途 | 入手先と使い方 |
| --- | --- |
| ゲームのタイトル | [宇宙機の出典](../game/title/title-spacecraft-assets.md) と [ビルド手順](../game/development.md)。Git の GLB から生成する。 |
| OP の加工済みモデル | [3Dモデル](https://drive.google.com/drive/folders/1vBDg0GYUITXYmk4-QuDY7UjTYCHV5YG6) → [tripo_blender](https://drive.google.com/drive/folders/12Mm3NQE0_ubIbOD3INj_l_15t8KwwpC7) ／ [s02_mammoth](https://drive.google.com/drive/folders/1Qc_biysD12PB_bX_kcRP1cnK3OuQwwiQ)。[復元手順とライセンス](../opening-previs/render-inputs.md) に従う。 |
| Scene 5 の加工前素材 | [原本](https://drive.google.com/drive/folders/13Rhbe-YFGkG7qjyujwdW2RwMRf5gnn51) → [ZIP](https://drive.google.com/drive/folders/1rcdUuO9_K46Ql_hcwEMyv7NA7UoY1XWX) ／ [FBX と付属画像](https://drive.google.com/drive/folders/1QwgO4eC8scMuy2W-7K_Vi0v8d6uuo5Yt)。[ファイル別の照合表](../opening-previs/s05-tripo/sources.tsv) から取得する。 |

Scene 6 の [FBX 原本と Blender 調整版](../opening-previs/render-inputs.md#scene-6-の機体-v01) を追加する前の 2026-12-18 の Drive 控えは [モデル台帳（126件）](https://drive.google.com/file/d/13w4JONV99L_DYAW5DNqbdY2AgPYMDhnX/view) と [SHA-256 一覧（付属ファイルを含む102件）](https://drive.google.com/file/d/1LpAzWgcz0sDeTkoz2eC23V2Cdh6gSDCT/view)。Git の台帳を優先する。

## 絵コンテと映像

- [絵コンテ v4](../opening-previs/storyboard-v4/README.md) は Git が正本。[Drive の閲覧用ボードと一式 ZIP](https://drive.google.com/drive/folders/1tqxWQEZ6ymEb5REqN3xEptwvXUoDg6mU) は版ごとに保管する。変更後の構図は [シーン別の採用記録](../opening-previs/scenes/README.md) を優先する。
- [背景・地面](https://drive.google.com/drive/folders/1Jou_pof_sweKvBla9rXBg7pyMq1h9WtG) は [Scene 5 の画像](../../tools/previs_onecut/assets/s05_earth_sat) の控え。
- [OP制作](https://drive.google.com/drive/folders/1TxgjI-JaL54PQXIO7c-e9IV_YgoJNLa0) には Colab 用ファイルと [Scene 02–03](https://drive.google.com/drive/folders/1qJvAAyR7lDammOG7T9nkyc-SDbKPV1uE)、[Scene 04](https://drive.google.com/drive/folders/18o0A6VU5s1GOrWOV6Qgglv3-kG1etCkJ)、[Scene 05](https://drive.google.com/drive/folders/1sIXrOokf3O-JG66mgjijMsYoJ_E3eiZi) の成果物を置く。

[Colab ノートブックの移動対応版](https://drive.google.com/file/d/1rLk5EIw9LbAppVPPCruPDdguJ9n6E5Lk/view) は旧 v4 ZIP 用。Drive の旧ノートは当時の出力を含むためそのまま残す。現行の Scene 5 は [制作ガイド](../opening-previs/scenes/scene5.md) を参照する。

## 台帳の更新

Git 管理のモデルはインデックスへ追加してから再生成する。Drive 管理のモデルは [SHA-256 一覧](../opening-previs/tripo_blender.sha256) と取得 ID を更新する。原本の drive_path は FBX フォルダからの相対パス、derived_path は加工後の配置先。Git と ZIP の drive_id は null。Tripo に入力した参照画像は Git に置き、[対応表](../opening-previs/tripo-refs/references.tsv) に画像と生成したモデルのファイル名を追記して再生成する。台帳では各モデルの reference_images と末尾の reference_images 一覧に出る。

Scene 2 の4件は Drive から個別に取得できる。一括復元には [追加 ZIP と展開手順](../opening-previs/render-inputs.md#動画とモデルの保管先) を使う。[v4 の照合表](../opening-previs/render-inputs-v4.sha256) は共通 ZIP と追加 ZIP の両方を対象とする。

```bash
# 新しい加工済みモデルがある場合は {"ファイル名": "DriveのファイルID"} の JSON を渡す
python3 tools/model_catalog.py --drive-ids /tmp/model_ids.json
# 既存 ID のまま再生成する場合
python3 tools/model_catalog.py
# 台帳と入力を比較し、復元済みのファイルも別途検証
python3 tools/model_catalog.py --check
shasum -a 256 -c docs/opening-previs/tripo_blender.sha256
```

台帳の検査は Drive へ接続しない。更新時には Drive 上の ID とサイズも照合し、別端末での復元時には取得後にハッシュを再確認する。
