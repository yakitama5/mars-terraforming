# I21d　鋼の発射台を洗う加圧水の独立審査

旧時計の比較で差し戻し。6番の放水は弧を保って床まで届き、着水点の移動に跳ねと反射が付いてくる。手前まで押し流されたときに、跳ねた粒が白い小石の列に見える。

[各画幅240pxの21組](../../assets/v6_retake_assets/reviews/spray04/pairs.png)では、機体下部と支持腕が先に目に入り、左右の放水も読める。以下は旧時計 G＝1933＋F、左上原点。原寸の各行は左から変更前、変更後、撮影原画。F195・286・365の変更前は旧C原板、残り18組はI21c。

| F | 6番手前 | 4番右奥 | 左側 |
| --- | --- | --- |
| 133、136、138、141 | [手前](../../assets/v6_retake_assets/reviews/spray04/jet1.png) | [右奥](../../assets/v6_retake_assets/reviews/spray04/far1.png) | [左](../../assets/v6_retake_assets/reviews/spray04/left1.png) |
| 143、145、151、155 | [手前](../../assets/v6_retake_assets/reviews/spray04/jet2.png) | [右奥](../../assets/v6_retake_assets/reviews/spray04/far2.png) | [左](../../assets/v6_retake_assets/reviews/spray04/left2.png) |
| 156、157、158 | [手前](../../assets/v6_retake_assets/reviews/spray04/jet3.png) | [右奥](../../assets/v6_retake_assets/reviews/spray04/far3.png) | [左](../../assets/v6_retake_assets/reviews/spray04/left3.png) |
| 161、163、165、170 | [手前](../../assets/v6_retake_assets/reviews/spray04/jet4.png) | [右奥](../../assets/v6_retake_assets/reviews/spray04/far4.png) | [左](../../assets/v6_retake_assets/reviews/spray04/left4.png) |
| 184、195、207 | [手前](../../assets/v6_retake_assets/reviews/spray04/jet5.png) | [右奥](../../assets/v6_retake_assets/reviews/spray04/far5.png) | [左](../../assets/v6_retake_assets/reviews/spray04/left5.png) |
| 258、286、365 | [手前](../../assets/v6_retake_assets/reviews/spray04/jet6.png) | [右奥](../../assets/v6_retake_assets/reviews/spray04/far6.png) | [左](../../assets/v6_retake_assets/reviews/spray04/left6.png) |

## 原寸での判断

- 6番のF136・145の白い横枝、F156〜158・161・163・165の三角に折れる筋、F207の配管を横切る階段状の縁は消えた。F155〜158の連続コマで噴出口の位置と弧を保ったまま細部が動く。4番のF156・157の黒い横線も再発なし。左支柱の前を横切る太い白い筋は変更前から引き続き目に付く。
- [着水の2倍比較、F136・163・184](../../assets/v6_retake_assets/reviews/spray04/hit1.png)は左が変更後、右が原画。F136の黄線の奥で低く左右に砕け、真下に短い白い反射が出る。F163まで泡が残り、F184では水が右へ流れ、先に当たった粒が左に残る。弧が切れていた前回より水量が伝わる。
- [F195・207・258の同じ比較](../../assets/v6_retake_assets/reviews/spray04/hit2.png)。F195・207の右手前、x845〜1060、y580〜650付近で、落ちる細い筋から急に大きい灰白色の粒が現れ、床の継ぎ目をまたぐ。特に着水域の左縁と手前は一粒ずつ丸い形と陰が分離し、泡が砕けるより固形物が散った印象が強い。原画にも同形で、[F195](../../assets/v6_retake_assets/director/spray04/after/2128.png)・[F207](../../assets/v6_retake_assets/director/spray04/after/2140.png)の全景でも見える。F258・286・365では粒感が弱まり、濡れた床に支柱や橙の照り返しが残る。配管や支柱の新しい欠落は見つからない。

## 計測と再試験

[撮影記録](../../assets/v6_retake_assets/director/spray04/light.json)・[比較記録](../../assets/v6_retake_assets/director/spray04/compare.json)で原画・個別記録・設定・変更前後・比較画像のハッシュを21組照合。1280×720、30fps、中央露光0.5コマ、F133のみ32サンプル、ほか24。I21cと共通の18組でカメラ・照明・露光幅・サンプル数・乱数種・既存追加粒の記録が一致した。

[6番の計測](../../assets/v6_retake_assets/reviews/spray04/impact.tsv)では[新粒子](../torrent39/jet.py)のマスク署名と跳ねの個数を撮影記録と全21組で照合。半径が正の粒を台座とカメラの変換行列で投影し、直径に画素単位の焦点距離を掛けて深度で割った。遮蔽、露光中の移動、ぼけは含まない。F195・207では床上0.6mまでの落下粒の短径中央値が2.26・2.08px、跳ねは3.37・3.30px、跳ねの95パーセンタイルは6.79・7.42px。実寸約52・53mm相当の泡群が一つの粒で描かれる。反射の中心はF136の（711、570）からF195の（961、623）へ動く。

6番の噴出と着水域を維持し、まず跳ねのうち大きな泡だけを細かく分け、速度の向きと明るさに幅を持たせる。粒を細くして床の反応まで消さないよう、低い泡が占める面積と反射を同じ画角で比較する。旧F184〜207を連続で再確認し、跳ねの軌跡と鋼材との干渉も再検査する。

[別時計の投影記録](../../assets/v6_retake_assets/torrent39/projection.json)では新しい画角の物理F195・207は遠景で、跳ねの短径中央値が約0.13・0.15px。旧画角で見つけた欠点が同時刻の上映画にも見えるかは未確定。物理F195〜365で同中央値が最大になるF295付近（約2.20px）も次の確認対象。今回は旧時計の指定21組のみを目視。欠番、等速動画、別角度の立体干渉、再描画、新時計の点火・露光・煙炎は未検証。

CUT spray04: FAIL | 6番の白い折れ筋と4番の黒線は解消。旧F184〜207で着水後の大粒が小石状に見える。6番の大きな泡を細分化し、低い跳ねと床反射は保つ。
VERDICT: PASS 0 / 1
