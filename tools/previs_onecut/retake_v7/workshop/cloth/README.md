# 書斎の衣装と顔の材質比較

[左手の演技](../cradle/README.md) ／ [書斎の採用原画](../README.md) ／ [海面の最終合成](../../ocean/CRADLE.md#採用版-cloth02)

## 採用版 Cloth02

Cloth01 の袖、髪、手と、Cradle01 の人物形状・カメラ・照明を維持し、顔の材質の変化だけを調整する。拡散色をCloth01の変化量の55.4％、粗さを62.1％、鏡面反射を61.5％、表面の艶を56％とした。色と光沢は照明計算前に合成し、頬と額の光沢の位置は従来の分布に従う。

[現像済み原画133枚](../../../assets/v7_retake_assets/workshop/Cloth02/plates/) と [現像票](../../../assets/v7_retake_assets/workshop/Cloth02/development.json) は第4章F45〜177、本編G1429〜1561、1280×720、30fps。先に5枚で材質を比較し、その撮影設定で残る128枚を収録した。準備を含む撮影時間は試写3分9秒、本番28分14秒。[材質を比べる無音動画](../../../assets/v7_retake_assets/workshop/Cloth02/comparison.mp4) で前後1コマを含む135コマを確認できる。

### 完成原画の検査

- [姿勢と照合資料](../../../assets/v7_retake_assets/workshop/Cloth02/proof.json) では、Cradle01と同じ284時点の本体・左右の袖口・製図用具を確認した。旧検査用の `proof3/` はCradle01の同じファイルを参照できる。署名照合のためCloth02にも対応する資料を保存した。顎と示指の支持距離は0.300〜0.409mm、手と顔や指同士の交差は0。照合資料34件の署名を確認した。
- [手を下ろす動き](../../../assets/v7_retake_assets/workshop/Cloth02/release.png) と [手首の連続20コマ](../../../assets/v7_retake_assets/workshop/Cloth02/transfer.png) を照合した。支持中に画像から求めた移動と3D位置の投影との差の中央値は、手0.107、示指0.172、母指0.326画素。各コマの前景マットは133枚ともCradle01に一致し、左手の投影1,226,386画素の欠落は0だった。
- [動きに沿った輝度差](../../../assets/v7_retake_assets/workshop/Cloth02/movement.json) は、同じ面の点で前後コマの材質差の変化を測ったもの。1コマごとの平均絶対変化の最大値は、顔1.59、髪1.63、袖0.75、左手と前腕0.27階調。再撮影のため効果量をゼロにした端のF45、F176、F177にも旧版比で平均絶対差0.013階調以下が残った。原画比較では57画素で赤だけが254から255に上がり、これらの画素の緑は最大224、青は最大199だった。
- [海面の検査](../../../assets/v7_retake_assets/ocean/review03.json) はG1278〜1628の351枚で、空・前景・暖色への漏れと海面処理による新規白飛びが0。上映側の `grade.source` で前後各2コマを含む137枚を確認し、`timing.workshop()` の姿勢検査も通過した。最終の上映色と音声は本編の工程で合成する。

### 再現

作業ディレクトリは `tools/previs_onecut`。出力は `assets/v7_retake_assets/workshop/Cloth02`。比較元として後述するCloth01の検査票と試写、およびCradle01の採用原画を参照する。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P retake_v7/workshop/cloth/soft_checks.py -- check
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P retake_v7/workshop/cloth/soft_checks.py -- continuity
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P retake_v7/workshop/cloth/soft_checks.py -- shutter
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/workshop/cloth/soft_run.py pilot
bash retake_v6/py.sh retake_v7/workshop/cloth/soft_trial.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P retake_v7/workshop/cloth/soft_uv.py --
bash retake_v6/py.sh retake_v7/workshop/cloth/soft_edges.py
```

Cloth02 の `face.png` は左から Cradle01、Cloth02、Cloth01。顔の試写目標との平均絶対差は、比較用に限り、Cradle01とCloth01の現像結果を43対57で混ぜた参照画像から測る。露光済み原画にはこの参照画像を使わない。

5枚とも顔の平均輝度変化は−8〜−4階調に収まった。Cloth01に比べ、鼻・頬の赤みが弱まり、額の外側と頬骨には窓からの光が残った。表の各値は8bitの現像結果で、照明計算に伴う間接光やノイズ除去の影響も含む。

| 本編 | 章内 | 顔の平均輝度差（Cradle01比） | 顔の目標画像との平均絶対差 |
| --- | --- | ---: | ---: |
| G1451 | F67 | −6.73 | 1.33 |
| G1471 | F87 | −7.41 | 1.44 |
| G1509 | F125 | −7.58 | 1.46 |
| G1533 | F149 | −7.66 | 1.54 |
| G1544 | F160 | −7.11 | 1.47 |

領域の境界は `boundaries.json` で確認した。Cloth01からCloth02での輝度の平均絶対差は袖0.05〜0.10、髪0.03〜0.08、手と前腕0.07〜0.13階調。目と眉の保護範囲では0.25〜0.65階調だった。瞳の中心は横顔で投影画素が少なく、瞳単体の測定には使えないため `eyes.png` の3倍表示も確認した。

頭部の `S04_HairDepth` は生え際から離れた地肌でも1になる。両試写の頭部基材には地肌と頭髪の両方にこの反射層が残る。表面の粗さなどの調整率は個々の肌入力での値であり、後段の基材を含む最終の画素比とは異なる。部位別の髪の測定は `S04_HairZone` との積で肌を除外した。`Cloth01/comparison.json` 作成時の髪の測定には地肌が含まれていたため、比較には両版を同じ領域で再測定した `Cloth02/boundaries.json` を使う。

試写と上記の照合を経て、残る128コマの撮影に進んだ。全体の検査は次の手順で行う。

```sh
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/workshop/cloth/soft_run.py remaining
bash retake_v6/py.sh retake_v7/workshop/cloth/soft_deliver.py
bash retake_v6/py.sh retake_v7/workshop/cloth/soft_sea.py
bash retake_v6/py.sh retake_v7/workshop/cloth/soft_motion.py
```

`soft_deliver.py` と `soft_sea.py` に `--ready` を渡すと撮影中に先行検査できる。最後は指定を外して全件照合する。`proof.json` には署名を確認したCradle01の姿勢検査を同梱し、Cloth02に材質を変えた後の測定を `samples.json` と `order.json` で独立に照合する。海面は `ocean/cloth.py` が `ocean/silver03` を参照し、`ocean/review03.json` に新しい原画・マットの署名を記録する。

`comparison.mp4` は検査用に画面右側を原寸で並べた無音動画。左がCradle01、右がCloth02。`movement.json` は、前後コマの同じ三角形を投影し、両方で見えている領域だけで材質由来の輝度差を追う。頭髪の毛束は下地の頭部、折り返しは下地の腕を基準とする近似である。

## 比較元のCloth01

Cradle01 の顔、手の演技、腕と袖、カメラ、照明を固定し、Cloth01 に材質だけの差を収録する。
対象は第4章 F67・87・125・149・160、本編 G1451・1471・1509・1533・1544。
生成先は `tools/previs_onecut/assets/v7_retake_assets/workshop/Cloth01`。採用版や海面のマップは上書きしない。

### 狙い

- シャツには、静止姿勢の上腕の長軸に沿って織り糸の束と細かなたるみの法線を重ねる。左右を同じ生地の向きに揃え、折り返しは各自の生地座標で処理する。袖の谷には、変形後の面上で近傍の平均位置と表面の差を法線へ射影し、奥行きに応じて反射を抑える。頂点は動かさない。
- 顔の調整は支給の頭部と肌の範囲に限る。専用の肌入力では目と眉を8Kの原UVで保護し、皮脂の分布と肌の凹凸に応じて光沢と拡散色を変える。頭部共通の反射層は生え際で弱める。既存の54,900本の毛束には、根元から毛先への距離と毛幅方向の接線を与える。
- 画面上の粒は追加しない。3材質が共通の時間変化で F45 に寄与ゼロ、F59〜161 で最大、F176 以後にゼロとなり、前後の原画につながる。

### 再現

`tools/previs_onecut` から実行する。CPU検査は自動スレッド数で行う。撮影は既存の共有ロック下で5コマに限定している。

```sh
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P retake_v7/workshop/cloth/scan.py --
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P retake_v7/workshop/cloth/check.py --
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P retake_v7/workshop/cloth/continuity.py --
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P retake_v7/workshop/cloth/shutter.py --
bash retake_v6/py.sh retake_v7/workshop/cloth/zones.py
bash retake_v6/py.sh retake_v7/workshop/cloth/trial.py --control
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/workshop/cloth/filming.py
bash retake_v6/py.sh retake_v7/workshop/cloth/trial.py
```

`scan.py` が比較元を組み直し、`check.py` が試写対象5コマの投影位置、同時刻の三角形、手・袖・製図用具の署名を照合する。四角面の対角は動きによって異なるため、各コマで改めて三角形を採取する。
`continuity.py` は露光せずに素材座標、手・袖の位置、顎との接触、布目を追う。折り目の陰影は近傍曲率の近似で、布の厚さを含む物理的な遮蔽距離ではない。

F44〜180 の整数コマと F125〜173.75 の0.25コマ刻みで重複を除いた284時点すべてで、本体・鉛筆・定規の署名と接触の測定値がCradle01に一致した。袖口は撮影と同じ自動スレッド設定の133枚で生の署名が一致し、残りの151時点では旧検査が5スレッドで生成したため、頂点の順序に差が出る。旧検査に保存済みの左右別の頂点対応で復元すると、両袖口とも284時点すべてで座標と変換行列の署名が一致した。`samples.json` に自動設定の測定、`order.json` に復元した署名、`continuity.json` に照合記録を置く。

`shutter.py` は陰影係数の変動を同じ布の点で追い、本体と折り返しの深度を比較する。寄与のある263時点のうち見える部分での係数の最大変化は F169.75 の 0.00621。これは各時刻の姿勢に直前の係数を重ねて比較した値で、時間による混合率の変化は除いている。整数コマ間の投影は最寄りの整数コマのカメラを使う。実際の露光や完成動画の点滅を判定する検査は別に行う。

`trial.py --control` はCradle01同士で現像・測定・海面差分の再現性を確かめ、`control/` に保存する。
`trial.py` はCradle01の前景を比較用に読み、試写のマットで海面を再計算する。
`comparison.png` の左列はCradle01、中央はCloth01、右は差を5倍して128を足した検査表示。原画は共通の現像を通した等倍で、比較欄に海面差分は加えていない。
`detail.png` は補間による2倍表示。明るさや鮮鋭度は変えない。

部位別の計測は `comparison.json` に置く。本体の変形済みメッシュを投影後、境界を3画素ずつ避けて輝度差を集計する。別メッシュの袖口と毛束は下地の投影と完全には重ならず、被写界深度、モーションブラー、間接光やノイズ除去の影響も含まれる。手は色差と別に頂点署名と投影マットを確認する。

### 試写結果

撮影5枚の実行時間は準備込み186.9秒、各コマの露光は11.4〜12.9秒。カメラ、照明、人物・製図用具の測定、前景の署名は5枚ともCradle01と一致した。5枚の左手の投影画素のマット漏れは0。海面は新しい現像結果から焼き直すと最大2階調の差があり、いずれも前景・空・暖色への漏れと新しい白飛びは0。

G1471では袖のくぼみの平均輝度が12.23階調下がり、稜線は0.79階調の変化に留まった。頬のハイライトと生え際の明かりを残しながら、顔の輝度は5枚の各領域平均で11.1〜12.3階調下がり、やや暖色に寄った。両手と前腕は平均絶対差が0.22〜0.34階調だった。5枚の比較からは、全コマ再生での肌色のつながりと光沢のちらつきは判定できない。

袖の稜線・髪の変化を維持し、鼻と頬の赤みを弱めるためCloth02に進んだ。Cloth01 は比較用の5枚を保持する。
