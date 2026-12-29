# I32c　星を背に横切る AURORA の銀箔

[1回目](../reviews/silver01.md)の長い継ぎ目を手掛かりに、[2回目](../reviews/silver02.md)で短い灰色の斑点に埋もれた折り返しを作り直す。[幅240px](../../assets/v6_retake_assets/reviews/silver02/wide.png)・[等倍](../../assets/v6_retake_assets/reviews/silver02/details.png)はどちらも左が1回目、右が2回目。

第1章の AUR_silver_MLI のみ。silver.clothe の後で細かい凹凸の強さを0.713から0.28に抑え、2回目の高周波の粗さ処理を外す。ローカルZ軸に沿って円周上26か所に長い重ね代と短い斜めの折れを置く。幅11〜22cmの片側だけ法線を傾け、重なる谷は暗く、張った面は広く残す。円筒の展開データは種628でメモリ上に生成し、粗さの緩い変化には [nanolize](../design/nanolize.md) の固定版 craft._noise を使用。元の太陽光で反射の向きを変える。金帯、他の材質、形状、撮影位置、運動、露光はそのまま。

## 仮組み

tools/previs_onecut から実行。

~~~sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --disable-autoexec -t 2 assets/v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend --python-exit-code 1 -P retake_v6/folds53/pleats.py -- verify
~~~

2026-12-28。Blender 5.3.1 CPU、描画なし。銀材の単独使用、ノードの接続、展開データの再現と読み戻し、カメラ719時点と章末状態の原板一致を確認。[旧審査矩形の逆投影](../../assets/v6_retake_assets/folds53/probe/projection.json)は、矩形中央の縦横各40%に含まれる画素中心から円筒に直線を引き、接線方向の法線加算量が絶対値0.25を超える位置を数えた。G106で287/525、G115で158/340、G140で62/110。遮蔽、ブラー、光の強さは含まない。撮影入口はプロセス起動をモックして6枚と175枚の引数・出力先を検査。レンダー、現像、画質判定、所要時間、等速検品は未実施。

## 撮影担当用

~~~sh
python3 -B retake_v6/serial.py python3 -B retake_v6/folds53/run.py cladding32C '90,99,106,115,140,180' final
bash retake_v6/py.sh retake_v6/cladding32/compare.py cladding32C
bash retake_v6/py.sh retake_v6/director/capture.py silver cladding32C silver03 silver02
~~~

出力は assets/v6_retake_assets/cladding32/cladding32C。inspection は C/01 比、director/silver03 は silver02 比。G90・99で平行な帯の反復、G106・115で翼の付け根まで追える長い陰影と金帯の保存、G140で丸い光の芯が折れに沿って分かれるか、G180で火星と星を確認。白の総量に加え、旧審査矩形のグレー230以上と240以上の最大8近傍連結面積を比較する。

静止画の審査後は別テイクで撮影し、等速で細い線の明滅と G79/80・254/255 を確認。

~~~sh
python3 -B retake_v6/serial.py python3 -B retake_v6/folds53/run.py cladding32C2 '80..254' final
~~~
