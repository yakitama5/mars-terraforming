CUT silver05: FAIL | I32e 第1章 AURORA。F99 の照りは短い折れで分かれた。F90 下端の銀箔だけは照りの上側がつながり、丸い樹脂の膨らみに見える。

主題は星を背に横切る機体。[幅240px](../../assets/v6_retake_assets/cladding32/cladding32E/inspection/wide.png) では翼の広がりと斜めの胴を追え、F180 で火星へ目が移る。[原寸比較](../../assets/v6_retake_assets/reviews/silver05/detail.png) は左が silver04、右が silver05。上から F90・99・106・115・140・180。座標は画面左上原点。

- [F90](../../assets/v6_retake_assets/director/silver05/after/0090.png) の前回の白い芯 (407,682) 42×38 は下側で左右に分かれた。x=416・428・442 のグレー値は y=702 で 242・211・241。上側の y=682 では 234・230・233 まで差が縮まり、谷が消える。前回と同じ (370,660) 110×60 で240以上の最大連結面積は1,043→215画素に減ったが、230以上では (401,674) 53×44 に1,306画素がつながる。等倍で左右の白に丸みが残り、右隣の硬い環と銀箔の光り方が似ている。
- [F99](../../assets/v6_retake_assets/director/silver05/after/0099.png) は (605,531) 32×24 の右側に細い陰が通り、上端が斜めに欠けた。240以上の最大連結面積は398→191画素。下の短い折れも残り、金帯の細かな凹凸と銀の大きな張りを区別できる。
- [F106](../../assets/v6_retake_assets/director/silver05/after/0106.png)・[F115](../../assets/v6_retake_assets/director/silver05/after/0115.png)・[F140](../../assets/v6_retake_assets/director/silver05/after/0140.png) では同じ測定値が順に240→130、95→72、16→13画素。金帯からのしわは途中で弱まり、翼まで一直線の反射は戻っていない。F106 の金帯 (580,520) 45×40 の平均絶対差は0.030/255。受信皿の骨、翼枠、後部のトラス、噴口の縁に新たな欠けや浮きは見えない。[F180](../../assets/v6_retake_assets/director/silver05/after/0180.png) は銀の個々のしわを判別できない。火星側 (800,0) 480×340 と全6枚の上端180行は各色の最大差2/255。

次は [relief.py](../tucks69/relief.py) の短い谷を F90 の x=416〜442、y=682〜690 に対応する位置で片側へ折り曲げ、白の上端まで抜く。左の照りの肩が斜めに切れ、右側と形が異なるかを等倍で見る。F99 の折れ、金帯、翼座、粗さの設定と照明は維持する。

[測定記録](../../assets/v6_retake_assets/reviews/silver05/measure.json) は前回と同じ矩形、OpenCV の8ビット BGR2GRAY と8近傍。配列は面積・左・上・幅・高さの順。[撮影記録](../../assets/v6_retake_assets/director/silver05/light.json) と [比較記録](../../assets/v6_retake_assets/director/silver05/compare.json) の画像ハッシュ、[全6組](../../assets/v6_retake_assets/director/silver05/pairs/) の左右と原寸の画素一致を確認。双方1280×720、32サンプル、カメラと設定の記録が一致。F90 は3.235→2.920秒、F99 は双方0.792秒。既存静止画のみを審査。再描画、実形状の干渉検査、連番の明滅、等速での退場、F79/80・254/255 の切替は未実施。

VERDICT: PASS 0 / 1
