# 3D モデルを探す

[素材トップ](README.md) ／ [並行制作の進め方](../branches.md) ／ [章別の再利用ガイド](reuse.md)

実際に使う場所から台帳を選ぶ。OP の小道具をゲームに転用するときも、ゲームで読み込む版はゲーム側で照合する。同じ名前や同じ SHA-256 のファイルが両方にある場合も、配置先を省略しない。

| 用途 | 人が見る一覧 | ツールで読む台帳 | 更新する場所 |
| --- | --- | --- | --- |
| ゲーム | [タイトル・ゲーム用モデル](game/models.md) | [game/models.yaml](game/models.yaml) | `develop-game` で[ゲーム用 Tripo 制作記録](game/README.md)と実装用 GLB を更新 |
| OP | [撮影用モデル](op/models.md) | [op/models.yaml](op/models.yaml) | `develop-op` で[撮影入力と参照画像](README.md#台帳の更新)を更新 |

## OP

[撮影用の分類別一覧](op/models.md#op)から、原本と加工後の対応を確認できる。絵コンテ、材質、雲、付属画像は[制作素材の索引](materials.tsv)で探す。

## 参照画像

OP は[画像対応表](op/models.md#参照画像)から、ゲームは[ゲームの画像対応表](game/models.md#参照画像)から生成入力をたどる。生成中のゲームモデルは[制作状況](game/models.md#tripo-の制作状況)を確認する。

## ゲームのタイトル

[軽量なタイトル用 GLB](game/models.md#ゲームのタイトル) と [出典・加工範囲](../game/title/title-spacecraft-assets.md) を照合する。

## 以前の台帳

- [V7 納品時の台帳](https://github.com/yakitama5/mars-terraforming/tree/8d57212a6189329162881cc12f9d76a03154f9de/docs/assets)は [V7 の試写・復元](../opening-previs/render-inputs.md#v7-試写版の復元)専用。納品資料を再作成する場合はその時点のコードと台帳を組にする。
- [分離直前の統合台帳](https://github.com/yakitama5/mars-terraforming/tree/3b09f0d9a0f45c33116e35405ba60ca91d215cf5/docs/assets)は移行前後の比較用。現行の一覧は上の2系統で更新する。
