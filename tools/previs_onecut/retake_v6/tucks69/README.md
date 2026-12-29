# I32e　AURORA の銀箔のかぶせ

[第4稿](../reviews/silver04.md)のF90下端とF99上側の白い芯を円筒に戻した。展開面の中心座標は順に約 (8.00,2.15)、(8.10,2.66) m。第4稿の高さ場に斜めの短い谷2本と端の山1本を追加。銀の展開図で差があるのは周長方向7.52〜8.61m、軸方向1.91〜2.95m内の全体の0.871%。金帯・翼座の皺、粗さの計算式、カメラ、露光、照明、実形状は維持した。折れによる局所の粗さと法線、谷の陰影は変わる。

2026-12-28 Blender 5.3.1 CPU非描画。原板のカメラ719時点と章末の一致、画像バッファの再現、6枚・175枚の起動引数を検査。F80〜160の81コマで変更点の表裏と画面内の外接矩形を[記録](../../assets/v6_retake_assets/tucks69/probe/sweep.json)。第4稿の白い塊の外接矩形の中央縦横40%で、二方向の傾斜量が0.16を超える点はF90が0→242/255、F99が0→90/117。F106、115、140の審査矩形にも変更点が568、355、98画素分入る。逆投影は遮蔽物とブラーを無視。実画の白の連結面積、明滅、撮影時間は未検証。F90・99で角が付き、F106以降は照りの割れが残るかを比較する。

tools/previs_onecut から実行。連番は別テイク cladding32E2 で 80..254。

~~~sh
blender -b -t 2 --factory-startup --disable-autoexec assets/v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend --python-exit-code 1 -P retake_v6/tucks69/foil.py -- verify
python3 -B retake_v6/serial.py python3 -B retake_v6/tucks69/run.py cladding32E 90,99,106,115,140,180 final
bash retake_v6/py.sh retake_v6/cladding32/compare.py cladding32E
bash retake_v6/py.sh retake_v6/director/capture.py silver cladding32E silver05 silver04
~~~
