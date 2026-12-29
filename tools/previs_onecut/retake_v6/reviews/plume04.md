CUT plume04: FAIL | 左の塔で奥の蒸気だけが鉄骨の隙間を階段状に縁取り、F442 の右支柱にも細い光の縁が残る。

I27d 独立静止審査。主題は旋回中の点火と、左右の蒸気を割って上がる機体。F は物理コマ。座標は1280×720の左上原点、数値は表示RGBの輝度（0.2126 R + 0.7152 G + 0.0722 B）。

1. [F527 等倍](../../assets/v6_retake_assets/director/plume04/after/2460.png) の塔の左下で、焦点の甘い鉄骨の奥に白い斜線が数本立つ。[左が合成前、右が合成後](../../assets/v6_retake_assets/reviews/plume04/edge527.png)。x269–271 y637 は 4・4・5 → 24・153・19。[F503](../../assets/v6_retake_assets/reviews/plume04/edge503.png) の x209–210 y434 は 25・25 → 172・25。[F419](../../assets/v6_retake_assets/reviews/plume04/edge419.png) にも同じ段差が出る。
2. [F442 右支柱](../../assets/v6_retake_assets/reviews/plume04/edge442.png) は頭部から脚の左縁まで白く切り抜いたように見える。x724–727 y607 は 223・219・204・115 → 163・155・187・143。塔と支柱の両方で plume03 から残る問題。

次は [深度の標本数](../plume27/volume.py) が4から1に戻る F516 前後と、[レンズの積分](../depth63/lens.py) が終わった後の金属境界を調べる。各露光で奥の煙と手前の金属の被覆率を細分し、追加光と透過率を原板と同じ点像で積分する。支柱では原板の明るい炎が縁にだけ残らないかを確認する。

前回の5点は改善。以下の4面は上段が launch26WYZ 原画・合成前、下段が plume03・04。[F527 右](../../assets/v6_retake_assets/reviews/plume04/q527_672.png) の黒い粒が消え、前回の矩形で周囲5×5の中央値を下回る最大差は58.6→6.0階調。[F503 左](../../assets/v6_retake_assets/reviews/plume04/q503_457.png) は13.9→6.7、[F595 右](../../assets/v6_retake_assets/reviews/plume04/q595_658.png) は38.3→23.7で、残る谷は橙の舌につながる。[F442 右の煙](../../assets/v6_retake_assets/reviews/plume04/q442_1120.png) の点描は14.7→4.9。[F265](../../assets/v6_retake_assets/reviews/plume04/q265_767.png) の支柱 x797 y516–520 は縦線が消えた。

[F246・276・345・381](../../assets/v6_retake_assets/reviews/plume04/look0.png) は冷たい水の弧と暖色の火花、濡れた床に広がる反射が分かれる。[F481](../../assets/v6_retake_assets/director/plume04/after/2414.png) は塔の前後を回る左の煙と画面の高さを超す右の渦が機体を挟む。暗いベル、濃橙の舌、白熱に移る高さの差が読め、[上昇後](../../assets/v6_retake_assets/reviews/plume04/look1.png) まで熱量は十分。[熱の記録](../../assets/v6_retake_assets/director/plume04/heat.json) で F527 の白飽和指標は0。

[合成前](../../assets/v6_retake_assets/reviews/plume04/before.png)・[合成後](../../assets/v6_retake_assets/reviews/plume04/after.png) を全28組幅240px、要所を等倍と拡大で確認。[原画・前後のハッシュ](../../assets/v6_retake_assets/director/plume04/light.json) と [比較24組](../../assets/v6_retake_assets/director/plume04/compare.json) のハッシュ・左右画素は一致。再描画なし。参照画像との直接照合、連番のちらつき、熱屈折の動きと等速再生は未確認。

VERDICT: PASS 0 / 1
