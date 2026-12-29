# I32d　星を背に横切る AURORA

[第1稿](../reviews/silver01.md)の丸い照りと[第2稿](../reviews/silver02.md)の粒を避けつつ、[第3稿](../reviews/silver03.md)で平行に走る反射を崩す。[第3稿の縮小](../../assets/v6_retake_assets/cladding32/cladding32C/inspection/wide.png)・[等倍](../../assets/v6_retake_assets/cladding32/cladding32C/inspection/detail.png)の右隣が差分、中央が第3稿（縮小は右が第3稿）。

## 形と反射

第1章 AUR_silver_MLI の材質だけを変更する。元の円筒の展開面で、軸方向は前方の環を0m、金帯側を5m、翼座を2.13mとした。以前の26本の一方向の法線操作を外した。[relief.py](relief.py) は両翼座から放射状に張る短い折れ、金帯側から群れて入る細かい皺、途中で細くなる非対称な重ね代を一枚の高さ場に合成する。主要な折れは左右の区画で共通、端の寄りは種628で変える。二方向の差分から求めた傾斜を円周接線と機軸に沿って法線に加え、太陽の映り込みを斜めにも逃がす。実際の布の物理計算やメッシュ変形は行わない。谷の遮蔽は色で近似しており、輪郭・自影は変わらない。

[foil.py](foil.py) では張った面の粗さを0.36〜0.48、折れと谷ではそれぞれ最大0.09、0.085加算。元の微細な凹凸の強度も0.28から0.39へ上げたため、配置変更だけの寄与は分離できない。照明、露光、金帯、翼、軌道、時刻は維持する。

## 検証と撮影

tools/previs_onecut から実行する。

~~~sh
blender -b -t 2 --factory-startup --disable-autoexec assets/v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend --python-exit-code 1 -P retake_v6/blanket60/foil.py -- verify
~~~

2026-12-28 Blender 5.3.1 CPU、非描画。材質の単独使用、接続、展開図の再生成と読み戻し、カメラ719時点と章末状態の原板一致を確認。撮影プロセスをモックし6枚・175枚の出力先と引数を検査。[審査矩形の逆投影](../../assets/v6_retake_assets/blanket60/probe/projection.json)で中央の幅と高さ各40%を対象に、二方向の合成傾斜量が0.16を超える画素はF106で282/525、F115で144/340、F140で65/110。機軸成分の絶対値が0.10を超える画素は順に186、82、48。円筒に投影した値で、遮蔽、反射輝度、動きぼけは含まない。

~~~sh
python3 -B retake_v6/serial.py python3 -B retake_v6/blanket60/run.py cladding32D 90,99,106,115,140,180 final
bash retake_v6/py.sh retake_v6/cladding32/compare.py cladding32D
bash retake_v6/py.sh retake_v6/director/capture.py silver cladding32D silver04 silver03
~~~

出力は assets/v6_retake_assets/cladding32/cladding32D。撮影・現像・所要時間と実画比較は担当外。1280×720、32サンプルでF90・99の奥の平行反射、F106の(663,565)〜(715,534)とF115の白線の途切れ、翼座と金帯際の皺、F140の丸い照りの再発と暗い粒、F180の火星と星を確認する。静止画の承認後は別テイク cladding32D2 で 80..254 を撮影し、等速の明滅とF79/80・254/255の切替を確認する。
