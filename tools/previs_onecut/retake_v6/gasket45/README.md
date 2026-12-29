# I31 第6・7章のホース接続座

2026-12-28。旗の横で振り向く飛行士から金面に映る月面へ。主役の反射を保ち、肩で薄片に見えていた下端と、新品に見えていた上端を直す。撮影と独立審査は未実施。

[walk01](../reviews/walk01.md) と [visor01](../reviews/visor01.md) の幅240px一覧、G2892・3040・3041・3080・3096・3104 の原画等倍切り抜きを確認。[固定版 nanolize](../design/nanolize.md) の frame、real、compose を適用。旧ホース最下部の1山を直径68mmの布の折り返し、58mmのゴム座、51mmの締輪に置換。締輪の中心を約14mm上げ、取付座の段差で太陽を遮る。残り14山は変形前の型紙に堆積量を記録し、谷の上向きの斜面、締め付けた布の根元で濃くした。金具の縁は擦れの強い所だけ粗さを下げ、面の反射は鈍くした。上の口金と背嚢の前当ての形状は維持。

## 実装と署名

本番追加は [collar.py](collar.py) のみ。既存の [pack.py](../life31/pack.py)、v3 の materials.py と eva.py、base06.py を使用。retake_v6 と life31 をモジュール探索対象に加え、月面の環境設定後、両章とも seam31.attach の前に以下を実行する。戻り値は gear と indices。plss.json の source は従来の pack.py なので撮影コード署名に collar.py も含める。今回の SHA256 は 511c2d95955d9bc04a5183f9eb7fc2bb38a10e7dc7308032fe00601028b4cc5a。

~~~python
import pack
from gasket45 import collar
pack.fit = collar.fit
~~~

## CPU検査

[第6章](../../assets/v6_retake_assets/gasket45/scene06/511c2d9595/contacts.json) と [第7章](../../assets/v6_retake_assets/gasket45/scene07/511c2d9595/contacts.json)。Blender 5.3.1、F1〜360 と F0〜115 の476時点。装備7,007頂点。頭部の殻・金面との交差、部材内の自己交差、四角形の反転は0。口金と前当ては19〜58組、受け座と既存のホース芯を含む原型は74〜122組の面が交差し、各時点で接合。外接箱間の最短距離は手袋192.8mm以上、旗173.4mm以上。宇宙服全39,743頂点は life31 の複製と全時点で一致。両章の plss.json はバイト一致。

別途 [第6章](../../assets/v6_retake_assets/gasket45/scene06/511c2d9595/protected.json) と [第7章](../../assets/v6_retake_assets/gasket45/scene07/511c2d9595/protected.json) の各5時点で、装着前後の金面・殻・旗の評価頂点、原画の行列・投影から作った検査用カメラの位置姿勢と焦点距離を照合。第7章は延長動作を適用する前の比較。実際の撮影入口とレンズの検証は別途必要。

life31A の原寸カメラから1画素1本、身体と装備のみを対象に投射。左上原点の検査範囲と、各部に最初に当たった本数。右端は身体に当たった点から太陽方向へ飛ばし、装備が遮った数。ほかの遮蔽物や間接光は含めない。

| G | x,y 幅×高さ | 折り返し | ゴム座 | 金具 | 遮蔽 |
|---|---|---|---|---|---|
| 2892 | 470,388 27×21 | 22→168 | 97→128 | 104→95 | 18→22 |
| 3040 | 469,461 27×24 | 15→158 | 83→144 | 79→87 | 7→7 |
| 3041 | 466,462 27×24 | 19→154 | 83→155 | 83→89 | 11→11 |

最初の試行は身体に当たらない光線の距離比較で停止。25dd391028 は接合記録のみ。距離の欠損を処理し、前当ての凹凸強度を維持した版で再測定した。再現は tools/previs_onecut から以下を実行。

~~~sh
raw=assets/v2_gallery_models/_pipeline_runs/scene06/colab_bundle/scene06.blend
for scene in scene06 scene07; do
  blender -t 2 --factory-startup --disable-autoexec -b "$raw" --python-exit-code 1 -P retake_v6/gasket45/check.py -- "$scene" --cycles-device CPU
done
~~~

露光中の中間時刻、旧原型内部の交差、実際の色や影、反射、等速再生と撮影時間は未確認。G2892・3040・3041 の受け座と影、G3080・3096 の谷が黒線にならないか、G3104 の締輪と金面の主従を同じ標本数の前後で判断する。ゲームとiOSは変更・検証なし。
