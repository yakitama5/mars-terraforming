# I21f　発射台の加圧水と床の独立審査

旧時計の14組で差し戻し。左手前7番の白い紐と6番の小石状の跳ねは解消した。右奥4番の水が白い蒸気の前で折れ、灰色の針金に見える。

[幅240pxでの前後比較](../../assets/v6_retake_assets/reviews/spray06/all.png)で主題の機体と支持腕が先に読める。旧G＝1933＋F。原寸は上から表のF順、左から[前回](spray05.md)、今回、撮影原画。床のみ前回と今回の2列。

| 旧F | 左手前 | 右手前 | 右奥 | 中央 |
| --- | --- | --- | --- | --- |
| 136、145、156、161、165 | [7番](../../assets/v6_retake_assets/reviews/spray06/left1.png) | [6番](../../assets/v6_retake_assets/reviews/spray06/right1.png) | [4番](../../assets/v6_retake_assets/reviews/spray06/far1.png) | [床](../../assets/v6_retake_assets/reviews/spray06/floor1.png) |
| 184、189、195、199、207 | [7番](../../assets/v6_retake_assets/reviews/spray06/left2.png) | [6番](../../assets/v6_retake_assets/reviews/spray06/right2.png) | [4番](../../assets/v6_retake_assets/reviews/spray06/far2.png) | [床](../../assets/v6_retake_assets/reviews/spray06/floor2.png) |
| 258、286、295、365 | [7番](../../assets/v6_retake_assets/reviews/spray06/left3.png) | [6番](../../assets/v6_retake_assets/reviews/spray06/right3.png) | [4番](../../assets/v6_retake_assets/reviews/spray06/far3.png) | [床](../../assets/v6_retake_assets/reviews/spray06/floor3.png) |

## 原寸で見える違い

- [7番の旧F136、156、184、195、199を2倍で比較](../../assets/v6_retake_assets/reviews/spray06/tower.png)。扇の上縁の山形、赤い斜材を横切る波線、下縁の階段が消えた。口元から支柱の前まで太い流れが続き、赤い梁の前では細かな飛沫の間から背景が見える。支柱と水の間に新しい空隙は見えない。
- [6番の旧F184、189、195、199、207を2倍で比較](../../assets/v6_retake_assets/reviews/spray06/hit.png)。左が前回、右が今回。床の継ぎ目を越えるときも低い飛沫の間に床色が透ける。灰白の丸い粒が列になる症状は戻っていない。F136〜165の黄線の奥の短い映り込み、F258以降の支柱の暗い反射と橙の照り返しを保つ。
- [旧F184の全景](../../assets/v6_retake_assets/director/spray06/after/2117.png)で、右の支持腕の先から右上へ伸びる灰色の筋に水平な段が入る。F189は途中が鋭く下に曲がり、[F195](../../assets/v6_retake_assets/director/spray06/after/2128.png)は弧の上に角が立つ。周囲の飛沫が短く散る中で数本だけが太さを保って折れる。前回にもある。旧F156で問題になった霧の下側の黒い横線は再発していない。

## 右奥の形状と次の修正

[旧F136、184、189](../../assets/v6_retake_assets/reviews/spray06/rear1.png)と[旧F195、199、258](../../assets/v6_retake_assets/reviews/spray06/rear2.png)は左から仕上げ、原画と中心線の重ね合わせ、中心線のみの2倍表示。[形状復元](../waterline49/geometry.py)で水柱を取り出し、撮影記録の台座・カメラ行列で各断面の7頂点を投影。4番を3色で交互に描いた。[計測表](../../assets/v6_retake_assets/reviews/spray06/rear.tsv)は右奥で最大半径0.5px以上の3断面をつなぎ、前後の線分の向きの差を記録。座標は左上原点、筋と断面は0始まり。露光中心の見かけの角度で、粒の進路の変化量とは異なる。

| 旧F | 4番の筋／断面 | 座標 px | 向きの差 |
| --- | --- | --- | --- |
| 184 | 11／17 | 1138、326 | 59.6° |
| 189 | 13／14 | 1094、369 | 84.2° |
| 195 | 13／16 | 1123、346 | 29.4° |

次は4番の口元と膜の透明面の処理を保ち、下流の折れが出る手前から各筋を異なる時点で細くし、放出時の速度を継ぐ飛沫に分ける。[7番の処理](../surf59/jet.py)を参考に、白い蒸気に対する水の濃さと広がりを維持する。旧F184〜207を連続で、旧F136・145・155〜157・258も同条件で再撮影し、灰色の角、黒線の再発、支柱や配管との干渉を確認する。6・7番と床の反射は維持する。

[撮影記録](../../assets/v6_retake_assets/director/spray06/light.json)と[比較記録](../../assets/v6_retake_assets/director/spray06/compare.json)で14組の原画・個別記録・設定・変更前後・比較画像のハッシュを照合。1280×720、30fps、中央露光0.5コマ、24サンプル。前回とカメラ、照明、乱数種、既存の追加水、膜、6番の跳ねと床反射の制御値が一致。6・7番の粒のマスク署名と6番の跳ねの個数をCPUで再照合した。見える範囲の水束を対象とし、遮蔽された箇所、別角度の干渉、欠番、等速動画、新時計、再描画は未確認。

CUT spray06: FAIL | 7番の白い紐と6番の小石状の跳ねは解消。旧F184・189・195で右奥4番の灰色の水筋が蒸気の前で折れる。4番の下流を折れの手前から飛沫へ分ける。
VERDICT: PASS 0 / 1
