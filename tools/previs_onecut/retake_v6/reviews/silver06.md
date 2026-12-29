CUT silver06: PASS | I32f 第1章 AURORA 静止画。F90 で銀箔の照りが上端まで左右に分かれ、F99〜140 でも短い折れと翼座へ向かう張りを見分けられる。

主題は星を背に横切る機体。[幅240px](../../assets/v6_retake_assets/reviews/silver06/wide.png) と [等倍](../../assets/v6_retake_assets/reviews/silver06/detail.png) は左 silver05、右 silver06。上から F90・99・106・115・140・180。[4倍](../../assets/v6_retake_assets/reviews/silver06/close.png) は最初の4組。座標は画面左上原点。

- [F90](../../assets/v6_retake_assets/director/silver06/after/0090.png) で左の照りの肩が斜めに落ち、右の照りが5画素高く残る。前回の x=416・428・442、y=682 のグレー値は 234・230・233 から 221・196・230 へ。y=702 は 242・211・241 のまま。230以上でつながっていた1,306画素が左570・右414画素に割れ、前方の硬い環の丸い照りと区別できる。
- [F99](../../assets/v6_retake_assets/director/silver06/after/0099.png) の芯 (605,531) 32×24 の平均絶対差は0.195/255。上に加わった短い照りは右側の縦の照りと陰で切れている。[F106](../../assets/v6_retake_assets/director/silver06/after/0106.png) では (702,447) 17×8、[F115](../../assets/v6_retake_assets/director/silver06/after/0115.png) では (734,405) 15×6 の範囲で斜めに細くなり、芯を囲む輪や翼へ抜ける平行線には見えない。F99・106・115・140 の240以上の最大連結面積は順に191→191、130→130、72→73、13→13画素。F106 の金帯 (580,520) 45×40 の平均絶対差は0.027/255。
- [F140](../../assets/v6_retake_assets/director/silver06/after/0140.png) でも金帯と銀の境が残り、翼枠、受信皿、後部トラス、噴口に新たな浮きや欠けは見えない。[F180](../../assets/v6_retake_assets/director/silver06/after/0180.png) では主題が火星へ移り、箔の個々の折れは判別できない。火星側 (800,0) 480×340 の各色最大差は2/255。

[測定](../../assets/v6_retake_assets/reviews/silver06/measure.json) は前回と同じ矩形、OpenCV の8ビット BGR2GRAY と8近傍。配列は面積・左・上・幅・高さの順。追加の upper は225以上。[撮影](../../assets/v6_retake_assets/director/silver06/light.json) と [比較](../../assets/v6_retake_assets/director/silver06/compare.json) の画像ハッシュ、[6組](../../assets/v6_retake_assets/director/silver06/pairs/) の左右と原寸、右と [inspection](../../assets/v6_retake_assets/cladding32/cladding32F/inspection/) 各コマの画素一致を確認。双方1280×720、32サンプル、カメラと設定の記録が一致。F90 は2.920→2.851秒、F99 は0.792→0.801秒。

次は現状を維持して F80〜254 の連番で F90 の谷から F99〜115 の上側の照りへ光が移る際の点滅と、退場、F79/80・254/255 の切替を等速で確認する。連番、再描画、実形状の干渉検査は未実施。

VERDICT: PASS 1 / 1
