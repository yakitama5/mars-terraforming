# I21g　発射台の散水と床の独立審査

旧時計の指定14組で合格。[前回](spray06.md)の右奥4番の針金状の折れは解消した。[各画を幅240pxで比較](../../assets/v6_retake_assets/reviews/spray07/all.png)すると機体下部と左右の支持腕が先に読め、散水は支柱を横切り床まで続く。

旧G＝1933＋F。原寸は上段・下段が表の旧F順、各段の左が前回、右が今回。1280×720を中央で二分し、上下は空から床まで全域を比較した。

| 旧F | 左半分 | 右半分 |
| --- | --- | --- |
| 136、145 | [塔・7番・床](../../assets/v6_retake_assets/reviews/spray07/0_0.png) | [6番・4番・床](../../assets/v6_retake_assets/reviews/spray07/1_0.png) |
| 156、161 | [塔・7番・床](../../assets/v6_retake_assets/reviews/spray07/0_1.png) | [6番・4番・床](../../assets/v6_retake_assets/reviews/spray07/1_1.png) |
| 165、184 | [塔・7番・床](../../assets/v6_retake_assets/reviews/spray07/0_2.png) | [6番・4番・床](../../assets/v6_retake_assets/reviews/spray07/1_2.png) |
| 189、195 | [塔・7番・床](../../assets/v6_retake_assets/reviews/spray07/0_3.png) | [6番・4番・床](../../assets/v6_retake_assets/reviews/spray07/1_3.png) |
| 199、207 | [塔・7番・床](../../assets/v6_retake_assets/reviews/spray07/0_4.png) | [6番・4番・床](../../assets/v6_retake_assets/reviews/spray07/1_4.png) |
| 258、286 | [塔・7番・床](../../assets/v6_retake_assets/reviews/spray07/0_5.png) | [6番・4番・床](../../assets/v6_retake_assets/reviews/spray07/1_5.png) |
| 295、365 | [塔・7番・床](../../assets/v6_retake_assets/reviews/spray07/0_6.png) | [6番・4番・床](../../assets/v6_retake_assets/reviews/spray07/1_6.png) |

## 右奥の形と厚み

[右の支持腕付近](../../assets/v6_retake_assets/reviews/spray07/arm.png)は上からF145・156・161・184・189・195、左から前回、今回、今回の原画。[3倍の比較](../../assets/v6_retake_assets/reviews/spray07/rear.png)はF156・184・189・195・207。F184の水平な段、F189の急な曲がり、F195の角が消えた。一本の筋が保っていた濃さが短い飛沫に分散し、長さと向きが周囲になじむ。F258・286では手前の煙越しに細く残る。F156の蒸気の下に黒線は見えない。

[形状だけの投影](../aerosol68/README.md)ではF155〜157の面積が前回の77〜81%。仕上げのF156では支持腕の先から右上への水の広がりが続き、束が消えたようには見えない。補助指標として左上原点の x＝1065〜1219、y＝264〜394 で明るい蒸気に重なる暗い模様の割合を測った。Pillow の L 変換後、画面全体に半径4pxの GaussianBlur をかけ、処理前の値がぼかした値より6階調以上低い画素を数えた。

| 旧F | 前回 | 今回 |
| --- | ---: | ---: |
| 145 | 14.12% | 14.18% |
| 156 | 14.96% | 14.77% |
| 161 | 16.03% | 14.93% |

煙や別の飛沫も含む画面上の指標で、流量や4番単体の液量は推定できない。F155・157の今回の原画は対象に含まれず、1コマ単位での減り方は未確認。

## ほかの口と残る確認

- [左の梁と水の重なり](../../assets/v6_retake_assets/reviews/spray07/left.png)はF136・145・156・165を2倍表示。7番の口元から扇に広がる水が支柱を横切り、外側で赤い梁が透ける。枝のような白線の再発は見えない。F165の3番の投影上の2点（414、414 と 413、416）は煙に隠れ、硬い角として読めない。ほかの見える水にも新たな段、金具の欠け、不透明な帯は見当たらない。
- 6番はF184〜207の横に押された水の先が床で低く崩れ、灰色の小石の列に戻っていない。黄線の奥の短い映り込み、引きでの支柱の暗い反射と橙の照り返しを保つ。[上空と塔の前の飛沫](../../assets/v6_retake_assets/reviews/spray07/sky.png)はF145・156・161・165・189の4倍。左から前回、今回、原画。青空の小さな白点は前回からある短い飛沫で、今回増えた形ではない。
- [F195の右奥を4倍表示](../../assets/v6_retake_assets/reviews/spray07/detail.png)すると、旧版から（1142、366）付近に先が上を向く短い灰色の影がある。[全景](../../assets/v6_retake_assets/director/spray07/after/2128.png)では周囲の飛沫に紛れ、長い折れ筋にはつながらない。[露光中心での投影](../../assets/v6_retake_assets/reviews/spray07/fan.png)は上からF184・189・195・199、左から今回、4番の膜、既存の一次・二次飛沫。台座とカメラの行列で[形状](../waterline49/geometry.py)を投影し、膜は三角形の重み、粒は輪郭内を表示した。前後の遮蔽、照明、屈折、露光中の移動を含まない。この影を4番の膜の縁とは特定できなかった。[旧通し原画のF192〜198](../../assets/v6_retake_assets/reviews/spray07/previous.png)も参考にした。次は今回のF155〜157とF184〜207の連続原画・等速で水量とこの短い影の点滅を確認する。

[撮影記録](../../assets/v6_retake_assets/director/spray07/light.json)と[比較記録](../../assets/v6_retake_assets/director/spray07/compare.json)から原画、個別記録、設定、前後の仕上げ、比較画像のハッシュを全14組照合。比較画像の左右も前後画像と全画素一致。30fps、中央露光0.5コマ、24サンプル。カメラ、照明、乱数種、既存の追加水、膜、6・7番と反射の記録は一致。CPUで今回の追加粒と6・7番の個数とマスク署名、膜の削除面数と平均の重みを再確認した。遮蔽部の接触、別角度、今回の欠番と等速、新時計、再描画は未確認。

CUT spray07: PASS | 旧F184・189・195の右奥4番の折れが消え、旧F156でも蒸気越しの水が続く。7番の透け、6番の低い跳ねと床の反射を維持。
VERDICT: PASS 1 / 1
