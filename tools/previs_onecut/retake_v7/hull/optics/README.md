# 第1章 G230→231 の遠景

G は1始まりの上映フレーム。30 fps の第1章では章内 F と同じで、G231 は 7.667 秒にあたる。対象は同じ AURORA の後翼と、そのすぐ後ろに写る星野。採用済みの [船体の材質](../README.md)、天体の位相、カメラ、シャッター、仕上げのフィルム処理は変えない。

## 切り分け

[撮影時の原画](../../../assets/v7_retake_assets/hull/optics/diagnosis/raw.png) と [カメラ測量](../../../assets/v7_retake_assets/hull/optics/diagnosis/camera.json) で、翼の輪郭が急に強まる現象を現像前から確認した。G230→231 で焦点距離は 34.839→34.900 mm、合焦距離は 696.8→741.1 m。F8.6 で無限遠の錯乱円の径は 0.0072→0.0068 px と小さい。パンは 6.74→6.55 度/秒、後翼の左右の中心は 3.96→3.68、2.45→2.25 px/コマ。露光補正は −0.18 EV、中央シャッターは 0.5 コマで固定。船と火星の表示状態の切り替えもない。

G228–235 の各コマで3条件を試した。[24露光の比較](../../../assets/v7_retake_assets/hull/optics/Sensor01/probe.png) は左から原撮影、同条件で中間パスを記録、96サンプル固定、火星と大気を除いた状態。[測定結果](../../../assets/v7_retake_assets/hull/optics/Sensor01/measure.json) の値は船の投影中心の 68×30 px で、輝度のラプラシアンの標準偏差を縦横の1次差分の二乗和平均の平方根で割った。輪郭が細いほど上がる指標で、ノイズや背景にも反応する。線形パスは線形輝度の平方根、現像後は表示輝度を用い、同じ処理段階で前後を比べる。

| 観測段階 | G230 | G231 |
| --- | ---: | ---: |
| V6 の上映原画 | 0.835 | 1.074 |
| Hull01 現像前 | 0.846 | 1.077 |
| 32 サンプル、ノイズ除去前 | 1.617 | 1.587 |
| 同露光、OIDN 後 | 0.850 | 1.079 |
| 火星と大気を除外、AgX 後 | 0.789 | 0.775 |

船の右端から火星の輪郭までの距離は中心の走査線で 25.6→18.0 px。高コントラストの火星が迫ると、縮小する船の細部に局所的に働くノイズ除去の応答が変わると判断した。96サンプル固定でも G228→229 に同種の段差が移った。撮影条件だけを固定しても解消しない。空全体の星の鮮明さには同じ段差を認めなかった。

## 露光と現像

G255 以降で使われている [フィルム面の積分](../../../retake_v4/scene01/aperture.py) を小さくなる機体に合わせて手前から導入する。各コマで3Dの機体を投影し、その周囲を縦横16倍の密度で別途撮影する。48サンプル、最小12、適応しきい値 0.02。OpenEXR の線形 RGB を読み、各画素に入る 16×16 点を平均する。光量の有限性と不透明度を検査し、同時刻の32サンプルの通常露光にグレアの手前で合成する。

船の投影幅が 86→56 px に縮む間に5次補間で面積積分の比率を上げる。G221 の幅は 82.4 px、G228 で 55.9 px。領域は機体より左右9 px以上、上下7 px以上広く取り、外側5 pxで通常の露光に戻す。G254 までに G255 と同じ 40×24 px に収まる。[原版の現像](../../../retake_v6/master/stock.py) を適用した後、外周8 px までは光のにじみを残し、その外は同時刻の採用原画の画素を保持する。全画面の再ぼかしや隣の時刻の画素は使わない。

## 採用した比較

2026-12-29、Blender 5.3.1 と Apple M5 Pro の Metal を排他で使い、Integral02 を 93.46 秒で撮影。通常露光34枚と高密度露光34枚を照合した。OpenEXR から読み戻した 34 枚の線形データは、合成用の画像バッファと全要素が一致した。[比較対象の目録](../../../assets/v7_retake_assets/hull/optics/Integral02/print/index.json) の承認時の SHA-256 は `665b583a385c24ba966e9f3060ce0353c6deff531bbb0873ada2da9d56725184`。

- [G226–237 の比較](../../../assets/v7_retake_assets/hull/optics/Integral02/qa/crossover.png) と [出入り](../../../assets/v7_retake_assets/hull/optics/Integral02/qa/joins.png) は左が Selected、右が Integral02 の同時刻。G230→231 は [撮影時の Z パスで機体と空を分ける](../../../assets/v7_retake_assets/hull/optics/Integral02/qa/rim.json) と、機体の細部指標の差が 0.24633→0.05410、星野が 0.01772→0.00022。星野は機体と天体の縁の混合光を除いた空の領域で測った。
- [連続40コマの測定](../../../assets/v7_retake_assets/hull/optics/Integral02/qa/report.json) では機体周りの 68×30 px における指標の2階差分の実効値が 0.206→0.065。G254→255 の段差が 0.388→0.076 に減った。最も大きい変化は G246→247 の 0.117 で、細い羽根が1画素を下回る遠景には標本化による変化が残る。
- [各コマの境界](../../../assets/v7_retake_assets/hull/optics/Integral02/qa/rim.png) は原寸で、左が Selected、中央が Integral02、右が 128 を中心とした差の4倍表示。外周の白い目盛りが撮影範囲を示す。余白の色かぶりと矩形の段差を点検し、四辺の内外で測った各色の平均段差は原画から最大 1.31 階調の差。合成範囲の外では G221–254 全コマの画素差はゼロ。
- [音声付き比較](../../../assets/v7_retake_assets/hull/optics/Integral02/qa/comparison.mp4) は G209–272 の64コマ。下段は翼と空の2倍表示。[映像時刻・音声検証](../../../assets/v7_retake_assets/hull/optics/Integral02/qa/comparison.json) は映像64コマすべて別画像、48 kHz の音声102400標本、両方の PTS エラーとパディングがゼロ。音源は V7 の `sound/master.wav` の標本 332800 以上 435200 未満を使用。

## 受け入れ結果

[Refined の目録](../../../assets/v7_retake_assets/hull/Refined/index.json) の SHA-256 は `f5a323154bb309b314e53dc9535912e9b026d36d15fb937d1b9f4794fd0c703f`。全569枚を 1280×720、8 ビット BGR で復号した。G221–254 の34枚を差し替え、それ以外の535枚は元のファイルのコピーで、Selected と SHA-256、復号した全画素が一致した。[照合票](../../../assets/v7_retake_assets/hull/Refined/receipt.json) には両方の指紋と原画からの差を各コマに記録した。原撮影、Selected と録音には変更なし。

[第1章の試写](../../../assets/v7_retake_assets/hull/Refined/qa/flight-1.mp4) は G49–272 の224コマで、映像224コマ、音声358400標本、時刻エラーと余剰標本ゼロ。圧縮後の輝度 PSNR の最低値は 45.83 dB。[第7章](../../../assets/v7_retake_assets/hull/Selected/qa/flight-7.mp4) は変更がなく、原画と音源の一致を再検証した。[試写の指紋](../../../assets/v7_retake_assets/hull/Refined/qa/checks.json) は統合前の記録で、本編の統合後の色調・圧縮の確認は別途行う。

## 再検証

`tools/previs_onecut` で実行する。Metal の再撮影は新しいテイク名を使い、採用データを上書きしない。既存の撮影票がそろっていれば、次の2つの撮影処理は省略できる。

```bash
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v7/hull/optics/lens_run.py Sensor01 camera_probe 228,229,230,231,232,233,234,235
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v7/hull/optics/lens_run.py Integral02 exposure all
```

現像、試写と採用版の照合は CPU で実行する。撮影時の原版、V7 の採用済み船体と音源を使う。承認された目録の指紋が異なると採用処理は停止する。

```bash
bash retake_v6/py.sh retake_v7/hull/optics/lightmeter.py Sensor01
bash retake_v6/py.sh retake_v7/hull/optics/proof.py Integral02
bash retake_v6/py.sh retake_v7/hull/optics/rim.py Integral02
bash retake_v6/py.sh retake_v7/hull/optics/compare_clip.py Integral02
bash retake_v6/py.sh retake_v7/hull/optics/publish.py Integral02 665b583a385c24ba966e9f3060ce0353c6deff531bbb0873ada2da9d56725184
```
