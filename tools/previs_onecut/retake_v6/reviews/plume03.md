CUT plume03: FAIL | F527 右ノズル直下の白熱に黒い粒の群れが浮き、F265 右支柱に細い発光線が残る。

I27c 独立審査。主題は旋回中に始まる噴射と、煙を割って上がる機体。F は物理コマ、G は上映通しコマ。座標は 1280×720 左上原点。4面の比較は左上が launch26WYA 原画、右上が合成前、左下が plume02、右下が plume03。

1. **噴流内の黒い粒を消す。** [F527 右噴口の3倍比較](../../assets/v6_retake_assets/reviews/plume03/q527.png)（G2316）の x685–708 y404–431。白熱に切り替わる所に黒い粒が数群あり、[等倍](../../assets/v6_retake_assets/director/plume03/after/2460.png)でも目を引く。x703 y421 の表示輝度は周囲5×5の中央値より59階調低い。x684–709 y412–436 で同じ差の最大は合成前10、旧版6。弱い同種の粒が [F503 左](../../assets/v6_retake_assets/reviews/plume03/z503.png) と [F595 右](../../assets/v6_retake_assets/reviews/plume03/z595.png) にもある。原画の炎と追加噴流の重なりで、発光と透過率を露光サンプル別に分けて確認し、合成で暗点が生じる所だけを再積分する。細い炎の谷と金属の縁は保つ。
2. **旋回時の支柱で火花の遮蔽を直す。** [F265 の3倍比較](../../assets/v6_retake_assets/reviews/plume03/q265.png)（G2054）。前回の白い逆三角形は解消。右支柱 x797 y516–520 に幅1pxの明線。y516 の表示輝度は左から124、201、104。横に流れた支柱の中で、この線だけが垂直に切り立つ。火花を外した比較で発生源を特定し、各露光時刻で支柱の被覆率と火花の光跡を合わせてから積算する。[F442 右の煙](../../assets/v6_retake_assets/reviews/plume03/z442.png) の x1135–1225 y325–355 にも局所的な点描が残る。煙の縁を横切る光線のサンプル間隔を見直す。

[旋回と着火](../../assets/v6_retake_assets/reviews/plume03/group0.png) では F223–229 に機体の下に橙の光が出始める。[F246](../../assets/v6_retake_assets/reviews/plume03/q246.png) は旧版の丸い褐色の塊が消え、飛沫の向こうの火花まで読める。[F325–381](../../assets/v6_retake_assets/reviews/plume03/group2.png) の濡れた鉄板の反射、[F419](../../assets/v6_retake_assets/reviews/plume03/q419.png) の明るい溝から舞う火花、右の大渦と左の塔を回り込む煙、床際の流れは維持する。[F442](../../assets/v6_retake_assets/reviews/plume03/q442.png)・[F460](../../assets/v6_retake_assets/reviews/plume03/q460.png)・[F481](../../assets/v6_retake_assets/reviews/plume03/q481.png) は噴口直下に暗部を保ち、橙の舌の長さと白熱に移る高さが分かれた。[計測](../../assets/v6_retake_assets/director/plume03/heat.json) では F481 の上下60pxの輝度相関は旧版0.720から0.570。x495–694 y550–719 の RGB 全成分248以上の面積率は F527 で41.3%から0%、F565 で32.2%から0.9%に減り、白熱の濃淡が戻った。

[合成前](../../assets/v6_retake_assets/reviews/plume03/before.png)・[合成後](../../assets/v6_retake_assets/reviews/plume03/after.png) を幅240pxで全28組、点火以降の要所を等倍と部分拡大で確認。[撮影記録](../../assets/v6_retake_assets/director/plume03/light.json) の原画と前後各28枚、[比較記録](../../assets/v6_retake_assets/director/plume03/compare.json) の24組のハッシュ、左右の画像と前後の画素一致を確認。熱屈折の最大値／全画面RMSは F419 で1.25／0.066px、F503 で1.99／0.198px。間引き静止画のため、熱による背景の揺れ、粒のちらつき、煙と火花の時間方向の連続性、等速再生は未確認。散水の奥行きは別審査。再描画なし。

VERDICT: PASS 0 / 1
