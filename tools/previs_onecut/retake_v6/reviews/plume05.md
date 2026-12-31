CUT plume05: FAIL | F381、右の支持腕の先端直下だけ、明るい蒸気に細かな暗点がまとまって浮く。

[V4〜V6 の保管先と閲覧手順](../../../../docs/opening-previs/render-inputs.md#v4v6-の試写版の復元)

I27e 独立静止審査。主題は旋回中の点火と蒸気を割って上がる機体。F は物理コマ。座標は1280×720の左上原点、表示輝度は 0.2126 R + 0.7152 G + 0.0722 B。

[F381 原寸](../../assets/v6_retake_assets/director/plume05/after/2314.png) の黄黒の腕の右端から少し左下、火花の右に粒が見える。[等倍](../../assets/v6_retake_assets/reviews/plume05/cloud381.png)・[2倍](../../assets/v6_retake_assets/reviews/plume05/detail381.png) は左から合成前、plume04、05。[3倍の比較](../../assets/v6_retake_assets/reviews/plume05/trace381.png) は左から原板、合成前、03、04、05。x865–924 y425–457 で周囲5×5の中央値より10階調超暗い画素は順に0、0、30、12、12。今回の最大差は x878 y437 で18.94階調。前回から残る。次はこの位置で3露光の散乱光と透過率、原板の飛沫の重なりを分けて調べ、粒が生じる寄与だけを細かく積分する。腕の輪郭と左下の火花は維持する。

[F419](../../assets/v6_retake_assets/reviews/plume05/edge419.png)・[503](../../assets/v6_retake_assets/reviews/plume05/edge503.png)・[527](../../assets/v6_retake_assets/reviews/plume05/edge527.png) は左塔の斜材越しの蒸気が鉄骨と同じ柔らかさに戻った。F503 x209–210 y434 は172・25→150・117、F527 x269–271 y637 は24・153・19→67・72・61。[F442 右支柱](../../assets/v6_retake_assets/reviews/plume05/edge442.png) は x724–727 y607 で163・155・187・143→173・159・152・135。脚の白い縁は消え、頭部に広く回った暖色光は炎の位置に合う。

[旋回と点火](../../assets/v6_retake_assets/reviews/plume05/native0.png)・[離床前後](../../assets/v6_retake_assets/reviews/plume05/native1.png)・[上昇](../../assets/v6_retake_assets/reviews/plume05/native2.png) の等倍で、水の弧と火花、床の反射、暗いベルから伸びる橙の舌と白熱への移り方を確認。F481（V6原画 `plates/2270.png`） では塔の前後に分かれた左の蒸気と右の大渦が機体を挟む。[熱の記録](../../assets/v6_retake_assets/director/plume05/heat.json) の6枚は白飽和指標0。今回の変更に伴う新たな破綻は見当たらない。

[幅240pxの前後28組](../../assets/v6_retake_assets/reviews/plume05/look.png) を時系列順に確認。[原板と前後](../../assets/v6_retake_assets/director/plume05/light.json) のハッシュ、[比較24組](../../assets/v6_retake_assets/director/plume05/compare.json) のハッシュと左右の画素は一致。再描画なし。暗点の発生工程、連番でのちらつき、熱屈折の動きと等速再生は未確認。

VERDICT: PASS 0 / 1
