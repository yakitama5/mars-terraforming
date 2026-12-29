# 第6・7章　背嚢と左6歩目

2026-12-28。月面から振り向く飛行士の金色のバイザーへ寄る。構図、カメラ、動作、硬い太陽光、旗、手と胸の操作は元の v6 を使用。独立審査と監督の採否は未確定。

## 形状の検査

[調査時の等倍画像](../../assets/v6_retake_assets/reviews/survey26/pack.png) と [G3096 の CPU 検査](../../assets/v6_retake_assets/life31/rays.png)。上が旧版、下が候補。左から太陽方向への面の向き、直射光の遮蔽検査、追加面、単純な拡散値。B のカメラと太陽で (0,80) から 240×400 本を飛ばした。金面と船、レンズ、材質の法線マップ、間接光、フィルムはこの図には含めない。

- 背嚢の前面に125辺の切り口があり、背面の裏側が見えていた。G3096 の背面に当たる光線は 9,755 本から 479 本に減少。うち457本は y=380 以下の画面下部。首回りには元の開口と殻の合わせが残る。
- [pack.py](pack.py) で元の切り口からボーンの重みを得て、頭の動作に合わせたくぼみと両側の折り返しを持つ灰色の前当てを装着。元のホース断面を5mm刻みで調べ、首を回すと角が出ていた部分だけウェイトを平滑化した。芯を絞り、外側に布の保護管、15山の蛇腹、金属の締め輪、ゴムの継手を通した。追加6,967頂点。既存機材の補修で新規Tripoなし。
- [引き継ぎ](seam31.py) は補修前に第6章原板F360と宇宙服を照合。S7 は既存の257点のカメラ検査・転写を終えたF0で装着。両章の補修後の宇宙服、装備、旗、殻、金面の行列・評価頂点を各テイクの plss.json で照合する。既存の guard/transfer.json は装着前の記録。
- Blender 5.3.1 の CPU で [S6 全360時点](../../assets/v6_retake_assets/life31/scene06/634e7d3985/contacts.json) と [S7 F0〜115](../../assets/v6_retake_assets/life31/scene07/634e7d3985/contacts.json) を検査。追加面と殻の交差、四角形の反転、部材内の自己交差は0。別部材同士は口金を前当てに差し込む部分で重なる。両章の plss.json 一致。元の宇宙服39,743頂点のうちホース周辺366頂点が調整対象。対象外の頂点と動作は全476時点で旧版に一致。手袋との交差は0。軸に平行な外接箱の距離は手袋まで最小192.8mm、旗まで173.4mm以上。殻と元の襟は重なる。ボーンの中間時刻や旧モデル内の交差はこの検査外。

## 斜面の別テイク

[元の原板](../../assets/v6_retake_assets/reviews/survey26/print.png) と [太陽遮蔽の比較図](../../assets/v6_retake_assets/life31/sun.png)。比較図は上が旧版、下が候補、左から G2886、2892、2898、2904。キャッシュの三角面で太陽とカメラの光線を検査し、拡散値を3倍に拡大した。材質の微細な凹凸・反射、モーションブラーは含めていない。

[scree.py](scree.py) で左6歩目の太陽側の縁だけを斜面の接線上で崩した。約68mm高かった土手を最大46.2mm下げ、一部を17.0mm埋めた。押し型の中央と8本の溝の重心は三次元で一致。92×238mm の範囲を2mm間隔で採取し、太陽方向350mmまで1mm刻みで測った遮蔽率は57.5%から4.75%。下側の縁や溝の読め方は原板でも確認する。

[数値検査](../../assets/v6_retake_assets/life31/scree_check.json)。元の bed10 と flights10 は変更せず、起動時に両章で同じ高さと色を三角化前に適用する。変化した1,260格子点の最小 y は3.016m。竿と両支持脚、全239,340粒の飛砂は y=1m 未満、静止砂は半径込みで y=2.3m 未満。初回・再着地・静止時の支持点差は最大 6.24×10⁻⁹ mm。追加地形の指紋は両章の scree.json に残す。

## 再現と比較

tools/previs_onecut から。既存GPUジョブと同じ serial.py で実行する。フレーム指定は章内1始まり。背嚢だけの life31A と足跡も加えた foot31A を分ける。試験後は同名・同設定で足りないコマだけ追加できる。

~~~sh
R=retake_v6
spec='S6:110,183,206,212,218,360;S7:1,40,56,64'
bash "$R/py.sh" "$R/serial.py" bash "$R/py.sh" "$R/life31/run.py" life31A "$spec" final
bash "$R/py.sh" "$R/serial.py" bash "$R/py.sh" "$R/life31/foot.py" foot31A "$spec" final
bash "$R/py.sh" "$R/life31/verify.py" foot31A "$spec"
~~~

全範囲は `S6:1..360;S7:1..115`、G2681〜3155の475コマ。G3156で月面レイヤーは0。原板は各章のテイク名の下。S7 本番対照がない場合、verify.py は B からカメラの行列・絞り・焦点距離・露光・太陽・合成比のみ照合する。

CPU 検査を再実行する場合は以下を使う。保存済みの計測 json が異なると既存の封印検査で停止する。

~~~sh
R=retake_v6
raw=assets/v2_gallery_models/_pipeline_runs/scene06/colab_bundle/scene06.blend
for scene in scene06 scene07; do
  blender -t 2 --factory-startup --disable-autoexec -b "$raw" --python-exit-code 1 -P "$R/life31/guard.py" -- "$scene" --cycles-device CPU
  blender -t 2 --factory-startup --disable-autoexec -b "$raw" --python-exit-code 1 -P "$R/life31/guard.py" -- "$scene" motion --cycles-device CPU
done
blender -t 2 --factory-startup --disable-autoexec -b "$raw" --python-exit-code 1 -P "$R/life31/guard.py" -- scene07 measure --cycles-device CPU
bash "$R/py.sh" "$R/life31/measure.py"
bash "$R/py.sh" "$R/life31/test_scree.py"
bash "$R/py.sh" "$R/life31/verify.py"
~~~

担当作業では GPU 撮影、等速再生、比較画像の独立審査は未実施。G3040/3041 で前当て・影の連続、G3096 前後で縁の明るさ、蛇腹・締輪のちらつき、金面の映り込みを原板で判断する。ゲーム本体、iOSは変更・検証ともなし。
