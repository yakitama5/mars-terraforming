# 第2章　草原の原板切替　grass03

[V4〜V6 の保管先と閲覧手順](../../../../docs/opening-previs/render-inputs.md#v4v6-の試写版の復元)

2026-12-27、Gate B 前の独立検査。**合格**。草原から手前の穂へ寄る途中、G730→731（F370→371）の反射と空の粒度がつながる。[前回](grass02.md)の G735〜738 で下辺を上がっていた横線と穂への細線の巻き込みは消えた。480pの指定区間に限った判定。

[変更前 G731](../../assets/v6_retake_assets/B/01/grass03/before/0731.png) ／ [前回 G731](../../assets/v6_retake_assets/B/01/grass02/after/0731.png) ／ [今回 G731](../../assets/v6_retake_assets/B/01/grass03/after/0731.png) ／ G736 変更前後（V6試写 `B/01/grass03/pairs/0376.png`） ／ G738 変更前後（V6試写 `B/01/grass03/pairs/0378.png`） ／ [等速比較](../../assets/v6_retake_assets/reviews/grass03/triple.mp4) ／ [幅240pxの全24組](../../assets/v6_retake_assets/reviews/grass03/overview.png)

## 原寸と細部

以下の比較図は原則、左から変更前、grass02、grass03。座標は左上原点。8bit RGB の Y′ は係数0.2126、0.7152、0.0722で換算。細部は全画面のY′からガウスぼかし（草σ3px、空σ1.5px）を引いた値の標準偏差。

- [下辺原寸](../../assets/v6_retake_assets/reviews/grass03/low.png)と[細部5倍強調](../../assets/v6_retake_assets/reviews/grass03/sharp.png)は上からG732〜739。G736のx=230〜699で、y=410〜419と440〜449の細部は変更前5.52→4.99、前回11.62→5.83、今回6.50→5.87。前回の上側だけ鋭い帯が消えた。[処理](../master/leaf_dof.py)と[記録](../../assets/v6_retake_assets/B/01/grass03/light.json)では、下48行の旧原板の混合係数の平均がG732〜736で0.845→0.280→0.032→0.001→0に下がる。
- [穂の2倍拡大](../../assets/v6_retake_assets/reviews/grass03/stalk.png)はG732〜739。前回の巻き込み位置を含むx=518〜553、y=340〜369のG738の細部は変更前2.81、前回6.96、今回3.33。ぼけた穂を横切る弧や重なった輪郭は認めない。
- [右の反射](../../assets/v6_retake_assets/reviews/grass03/right.png)と[左右の端](../../assets/v6_retake_assets/reviews/grass03/edge.png)、[空の細部24倍強調](../../assets/v6_retake_assets/reviews/grass03/sky.png)はG729〜739。右手前の斜めの光はつながり、複製された葉や端での折り返しは見えない。[右端の暗点の3倍拡大](../../assets/v6_retake_assets/reviews/grass03/spot.png)はG730〜736、変更前、同時刻のv5原板を面積縮小した像、前回、今回。G732の小さな暗点は旧原板でも見え、葉に沿って移動する。

| G730→731 | 変更前 | grass02 | grass03 |
|---|---:|---:|---:|
| 草 y=230〜479 の平均Y′の増減 | −5.72 | −0.84 | −0.84 |
| 右手前 x=625〜809、y=255〜344 のY′上位1%境界 | 131.44→91.54 | 131.44→128.34 | 131.44→128.19 |
| 右手前の細部 | 9.16→5.03 | 9.16→9.27 | 9.16→9.27 |
| 空 y=0〜31 の細部 | 0.82→1.28 | 0.82→0.83 | 0.82→0.83 |
| 草の動き補償後の平均絶対差 | 6.64 | 4.36 | 4.36 |
| 右手前の補償後の細部相関 | 0.46 | 0.77 | 0.77 |

## 動きと検査範囲

[23遷移の数値](../../assets/v6_retake_assets/reviews/grass03/motion.json) ／ [右手前 G729〜740](../../assets/v6_retake_assets/reviews/grass03/motion0.png)・[G741〜751](../../assets/v6_retake_assets/reviews/grass03/motion1.png) ／ [穂と右端 G729〜740](../../assets/v6_retake_assets/reviews/grass03/border0.png)・[G741〜751](../../assets/v6_retake_assets/reviews/grass03/border1.png)

各版ごとに前コマと次の補償像を並べた。行番号は後のG。OpenCV DIS Mediumで各版別に往復し、画面内かつ往復差1px未満を集計。補償像の画面外は黒。G731の草の98.1%、右手前の100%が有効。草の変位中央値はG730〜732で11.05→10.40→9.49px/コマ。G729〜741の下端（x=230〜699、y=410〜479）と左右60px（y=220〜479）の有効画素に0.5px/コマ未満はなく、停滞は認めない。G738下端の有効率は64.5%まで下がるため原寸を併用した。G747〜751は変更前と画素一致し、最後の減速も共通。

G728〜751（F368〜391）の854×480 PNG各版と比較24組のSHA-256、比較の左右の画素を照合。3列可逆RGBを30fps、0.800秒で等速機械復号し、[PTS 0〜23の全24枚](../../assets/v6_retake_assets/reviews/grass03/triple.md5)が固有で連結元と一致。目視は連続静止画で実施。実画面の等速鑑賞、三次元形状、音、監督の採否は未確認。次は通しの圧縮版と720pで、同じ反射・粒度と穂の輪郭を再確認する。

CUT grass03: PASS | G730→731の反射と空の粒がつながり、G735〜738で下辺の横線・穂の巻き込み・二重像・停滞を認めない。
VERDICT: PASS 1 / 1
