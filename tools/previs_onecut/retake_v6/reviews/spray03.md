# I21c　発射台の散水、旧点火時刻での独立検品

主題は、機体の下で加圧水が砕けて床を洗う勢い。画幅240pxの[比較20組](../../assets/v6_retake_assets/reviews/spray03/pairs.png)と[原画20枚](../../assets/v6_retake_assets/reviews/spray03/stock.png)で、機体を挟む左右の放水と濡れた床が読める。原寸では手前の水の太さと床の反応が釣り合っていない。

## 原寸の証拠

各組は左から変更前のC原板、変更後、stockSpray03撮影原画。上から表のF順。画面左上を原点とする。

| F | 6番手前 | 4番右奥 | 左支柱側 |
| --- | --- | --- | --- |
| 133、136、138、141 | [手前](../../assets/v6_retake_assets/reviews/spray03/near1.png) | [右奥](../../assets/v6_retake_assets/reviews/spray03/far1.png) | [左](../../assets/v6_retake_assets/reviews/spray03/left1.png) |
| 143、145、151、154 | [手前](../../assets/v6_retake_assets/reviews/spray03/near2.png) | [右奥](../../assets/v6_retake_assets/reviews/spray03/far2.png) | [左](../../assets/v6_retake_assets/reviews/spray03/left2.png) |
| 155、156、157、158 | [手前](../../assets/v6_retake_assets/reviews/spray03/near3.png) | [右奥](../../assets/v6_retake_assets/reviews/spray03/far3.png) | [左](../../assets/v6_retake_assets/reviews/spray03/left3.png) |
| 159、161、163、165 | [手前](../../assets/v6_retake_assets/reviews/spray03/near4.png) | [右奥](../../assets/v6_retake_assets/reviews/spray03/far4.png) | [左](../../assets/v6_retake_assets/reviews/spray03/left4.png) |
| 170、184、207、258 | [手前](../../assets/v6_retake_assets/reviews/spray03/near5.png) | [右奥](../../assets/v6_retake_assets/reviews/spray03/far5.png) | [左](../../assets/v6_retake_assets/reviews/spray03/left5.png) |

- 4番の[前回](spray02.md)の黒い塊と約100pxの横線は解消。[原画の3倍比較](../../assets/v6_retake_assets/reviews/spray03/black.png)は左I21b、右I21c、上からF155、156、157、161。F154〜159の連続コマでも右奥の霧を横切る硬い線は見えない。6番から床へ伸びる旧原板の三角の膜、F156のくさび、F163の長い針も消えた。
- 6番の[原画2倍](../../assets/v6_retake_assets/reviews/spray03/branches.png)は左上からF136、145、156、161、163、207。F136で扇の下辺に太い白い横筋と短い垂直の枝がつながる。F145では横筋が配管に沿って長く伸びる。F156〜163では青灰色の尖った筋が斜めに横切り、F161・163で折れた三角の骨組みに見える。x755〜890、y430〜510付近。F207でも配管に重なる白い筋が階段状に折れる。原画から同形で、仕上げの合成で生じた縁ではない。左もF155〜170で太さと白さの近い筋が並び、束ねた線に見える。支柱や配管自体に新たな欠落は見つからなかった。
- 6番のF133〜145は、落下する粒の下に床や黄線が透けたまま、低い跳ねと接触部の反射の乱れが弱い。F154〜159も水量に見合う広がりが読めず、飛沫だけを重ねた印象が残る。[6番の投影値](../../assets/v6_retake_assets/reviews/spray03/impact.tsv)ではF136の跳ね返り288粒の着水点中央値は台座座標で（−1.618、9.875）m、画面で（706.9、570.6）px。短径の目安は中央値0.28px、1px以上は15粒。F156も308粒中11粒。F184、207と着水点は右へ動き、F207は（936.0、617.6）px付近。ここでも筋が床へ流れ込み、打ち返す面が乏しい。

## 再試験

まず[連続水流の Torrent](../../v3/spray.py)の6番だけを外し、F136、145、161、163で角張った筋が消えるか切り分ける。該当すれば、噴出口の芯を残し、太い筋が折れる手前で幅を落として同じ速度の粒に引き継ぐ。別試験で6番の実際の着水点に短命な低い泡と床反射の揺れを出す。風で着水点が移るF170〜207も追従を確認する。

[light.json](../../assets/v6_retake_assets/director/spray03/light.json)と[compare.json](../../assets/v6_retake_assets/director/spray03/compare.json)の原画・撮影記録・前後・比較のハッシュを20組照合。1280×720、30fps、中央露光0.5コマ、F133のみ32サンプル、ほか24。前回と共通の17コマではカメラ、照明、サンプル数、追加水の記録が一致。投影は[粒子の計算](../spray21/flow.py)と[接触表](../spray21/clearance.py)を再適用し、全20コマで署名と両口の跳ねの合計を撮影記録と照合。6番の跳ね返りでマスク後の半径が正の粒を集計し、台座・カメラ・投影の各行列から着水点と粒の深度を求めた。短径は半径の2倍に画素単位の焦点距離を掛け、深度で割った概算。遮蔽や露光後の実画素数は含まない。欠番を含む全時間の動作、別角度の接触、再描画、点火を早めた上映版、等速動画は未検証。

CUT spray03: FAIL | 4番の黒線と床まで伸びる三角の膜は解消。6番F136〜163の硬く折れる白い筋、着水点の跳ねと床反射の弱さが残る。
VERDICT: PASS 0 / 1
