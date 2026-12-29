# 書斎の海面と前景

[V7 の現像順](../README.md#基本の編集から上映まで) ／ [書斎の演技と材質](../workshop/README.md) ／ [最初の海面差分 silver01](README.md)

## 採用版 Cloth02

第4章の[採用原画](../workshop/cloth/README.md)には、現像後に `ocean/cloth.py` の差分を一度だけ加える。区間は G1278〜1628、入力は1280×720、uint8 BGR。範囲外は入力をそのまま返す。

```python
from ocean.cloth import MAPS, apply
image = apply(bgr, s, f)
```

採用版の保存先は `assets/v7_retake_assets/ocean/silver03/`、検査票は `ocean/review03.json`。書斎のG1429〜1561ではCradle01と同じ姿勢・カメラ・マットでも、材質と間接光の違いが原画の色に現れるため133枚の反射を再計算する。範囲外の218枚は `silver02/` と同じ署名を使う。

再現は `tools/previs_onecut` から `bash retake_v6/py.sh retake_v7/workshop/cloth/soft_sea.py` を実行する。先行検査のみ `--ready` を付ける。元の姿勢のSupport02は `silver01/`、演技を確定したCradle01は `silver02/` に残し、旧テイクの海面検査票も変更しない。

[検査票](../../assets/v7_retake_assets/ocean/review03.json) と [無音の海面比較](../../assets/v7_retake_assets/ocean/Cloth02/compare.mp4) は全351コマで確認した。空・前景・暖色の変更と新たな白飛びは0。前景との月の最短間隔はG1545の52画素、月が最後に見えるのはG1617。波の動きに合わせて反射を比較すると、同じ画面位置で測ったコマ間の差に対する比の中央値は0.352だった。

## 比較版 Cradle01

旧テイクの反射の設計は [README](README.md)、書斎の検査と撮影は [Cradle01](../workshop/cradle/README.md) を参照。出演者の動きが異なる2つの前景マットを混用しないように、既存の `silver01/` と `review.json` は読み取り専用で参照する。

### 接続

`tools/previs_onecut/retake_v7` を検索パスに入れて次のように使用する。

```python
from ocean.cradle import MAPS, apply
image = apply(bgr, s, f)
```

入力は現像後の1280×720、uint8 BGR原画。上映時刻G1278〜1628について `assets/v7_retake_assets/ocean/silver02/{G:04}.png` にある差分を一度だけ加える。差分なしの値は128。範囲外の原画はそのまま返す。G1429〜1561の原画・前景マット・撮影票は同じ `workshop/Cradle01/` の `plates/`、`mattes/`、`frames/` にある章内番号のファイルに統一する。

### 生成と測定

`tools/previs_onecut` で書斎の現像が終わった後に `bash retake_v6/py.sh retake_v7/ocean/cradle_bake.py` を実行する。書斎の133枚は新しい撮影から月光を計算し直す。残り218枚は旧差分と同一のバイト列を用いる。生成時のキャッシュ・動画・検査用画像は `ocean/Cradle01/` 内に置く。

先行検査をするときは `deliver.py` と `cradle_bake.py` の両方に `--ready` を付ける。隣接コマのメタデータが未完成の場合、カメラの速度の計算だけに旧版の同じカメラを使う。最終検査ではオプションを付けずに全コマを生成し直す。同じ画角・月・波の時計であることと、先行生成の差分署名に変化がないことを確認する。

`ocean/review02.json` は全351コマを検査してから出力する。`frames` の各行に上映番号 `g`、原画の `source_sha256`、差分の `map_sha256` を含む。書斎の133枚には `matte_sha256` と撮影票の `receipt` も記載する。試写用の `ocean/Cradle01/compare.mp4` は入力と海面を加えた後を比較し、`workshop/Cradle01/window.mp4` は前後2コマを含めた手の新旧を比較する。両方とも最終グレーディング前の無音資料。
