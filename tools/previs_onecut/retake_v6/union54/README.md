# I31c 上部の口金

主題は金面に映る月面と光。[visor03](../reviews/visor03.md) の幅240px一覧と G3080・3096 の等倍切り抜きを確認。銀の二段で同じ楕円の照りが並ぶため、上側の口金だけを交換した。[union.py](union.py) でホース側を工具が掛かる幅広の金具、背嚢側をくすんだ褐色の受け金にした。受け金の加工面を27°ずらし、手前だけに最大6mmの抜け止めを立てた。縁の摩耗は gasket45 の型紙に固定。爪は一体成形で、独立して動く機構はない。下側と蛇腹は gasket45、砂の縁と地形は settle46 のまま。

## Blender 5.3.1 非描画検査

[第6章 F1〜360](../../assets/v6_retake_assets/union54/scene06/309a2fd99f/contacts.json) と [第7章 F0〜115](../../assets/v6_retake_assets/union54/scene07/309a2fd99f/contacts.json) を CPU で検査。装具7,207頂点のうち上端より前の6,487頂点と宇宙服39,743頂点を gasket45 の複製と各時点で照合。両章の plss.json はバイト一致。後から工具面の二つの断面を同軸に揃えた試行では第7章 F0 に自己交差が1組出た。元の曲がりに沿わせて工具面の法線を小口から分けた版 309a2fd99f で再測定した。

- 殻・金面との交差、部材内の自己交差、四角面の折れは0。接合部分は口金と前当て19〜66組、下座と原型74〜122組の面が交差。手袋と旗への外接箱間の最短距離はそれぞれ約192mm、173mm。
- 原画 life31A のカメラから身体と装具に1画素1本を投射。上の受け金の新材質に G3080・3096・3104 で823・2,373・3,015本が到達。下座は G2892・3040・3041 の検査範囲で各材質への本数と身体から太陽への遮蔽数が旧版と一致。
- 等速試写、露光中の中間時刻、原型の内部や接合部の食い込み量、砂面の影、反射の形、撮影時間は未確認。G3080・3096・3104 を同じ標本数で比較し、楕円二つが消え、工具面と爪が金面より目立たないかを審査する。ゲームとiOSは対象外。

以下は tools/previs_onecut を起点に実行する。

~~~sh
R=retake_v6
raw=assets/v2_gallery_models/_pipeline_runs/scene06/colab_bundle/scene06.blend
for scene in scene06 scene07; do
  blender -t 2 --factory-startup --disable-autoexec --background "$raw" --python-exit-code 1 -P "$R/union54/check.py" -- "$scene" --cycles-device CPU
done
python3 "$R/union54/verify.py"
~~~

## 撮影担当への引き継ぎ

撮影呼び出しを置き換えて A の11+7枚、B の360+115枚と出力先を照合した。実撮影と原画の照合は撮影担当が行う。A の比較版名は空き状況に合わせる。

~~~sh
R=retake_v6
spec='S6:6,88,110,183,206,212,218,244,289,330,360;S7:1,20,40,56,64,80,105'
python3 "$R/serial.py" python3 "$R/union54/run.py" suit54A "$spec" final
python3 "$R/union54/verify.py" suit54A "$spec"
python3 "$R/director/capture.py" walk suit54A walk04 walk03
python3 "$R/director/capture.py" visor suit54A visor04 visor03

spec='S6:1..360;S7:1..115'
python3 "$R/serial.py" python3 "$R/union54/run.py" suit54B "$spec" final
python3 "$R/union54/verify.py" suit54B "$spec"
~~~
