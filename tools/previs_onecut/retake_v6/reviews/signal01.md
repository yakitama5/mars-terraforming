# signal01　発射塔頂部の赤い設備室

2026-12-27、Gate B 前の独立検査。第5章の主題は朝の海を背に立つ機体と発射塔。F17（G1950）でクレーン直下の赤い壁が一瞬黒ずむ。**差し戻し**。この候補は試写に反映しない。

## 比較した画

- [Before](../../assets/v6_retake_assets/B/01/signal01/before/1950.png) ／ [After](../../assets/v6_retake_assets/B/01/signal01/after/1950.png) ／ [左右比較12組](../../assets/v6_retake_assets/B/01/signal01/pairs/)を F13〜24、G1946〜1957 の順で原寸確認した。[幅240の一覧](../../assets/v6_retake_assets/reviews/signal01/overview.png)でも機体と塔の位置関係は保たれる。[F16・17・18 を上から順に8倍拡大](../../assets/v6_retake_assets/reviews/signal01/stripe.png)すると、中段左右とも壁中央から右に青黒い帯が出る。下端の橙色の小灯は残る。
- F17〜20 の[旧原画480p](../../assets/v6_retake_assets/scene05/previewV6_01/frames/0017.png)と[再撮影原画720p](../../assets/v6_retake_assets/scene05/stockSignal01/frames/0017.png)の4組も原寸確認した。[720pの6倍拡大](../../assets/v6_retake_assets/reviews/signal01/native.png)では左上の F17 だけに暗帯があり、F18〜20 は赤い面が連続する。面積平均と合成の前から発生している。

## 測定と判断

[処理](../../assets/v6_retake_assets/B/01/signal01/program.py)・[検出結果](../../assets/v6_retake_assets/B/01/signal01/light.json)・[比較記録](../../assets/v6_retake_assets/B/01/signal01/compare.json)のハッシュの対応、12組と原画8枚の SHA-256 を照合。変更は F17 だけ。再撮影4組のカメラ行列、焦点距離、シフト、合焦距離、絞り、露出と灯具設定は各組で一致。F17 の描画は上限10→32サンプル、5.409→7.555秒。

- 480p の設備室内19×8画素（F17 は左上 x497、y88、原点0）の平均グレー値は F16 が19.84、F17 が11.03→10.51、F18 が19.30。After は前後平均より46%低い。[検出器](../master/dark_patch.py)で x497〜506、y88〜91 の40画素すべてが前後の両方より暗い。暗さの差の平均は11.925→11.450で、閾値5を超える。
- 別途、720p原画の固定範囲 x746〜771、y130〜139 を RGB で読み、赤チャンネルの平均を算出した。F17〜20 は順に24.60、51.58、51.46、51.00。高密度露光でも赤成分が一時的に半減している。

## 原因候補と次の検査

[F16 は v5 原板](../../assets/v6_retake_assets/B/01/log/1949.json)、[F17 から v6 撮影](../../assets/v6_retake_assets/B/01/log/1950.json)。両撮影で保存した[旧版](../../assets/v6_retake_assets/scene05/previewV6_01/patina.py)と[再撮影時の設定](../../assets/v6_retake_assets/scene05/stockSignal01/patina.py)は同一。塔の塗膜変化は F26 以降で、F17・18 とも追加金具は非表示。一方、[塔の面取り](../scene05/structure.py)は F17 が幅0、F18 は実寸約9.00µm。幅ゼロと微小幅の間で壁の頂点法線の補間が変わる可能性が高い。次は F17 だけ面取り下限を F18 とそろえ、同じ画角・サンプル数・露光で原画を再比較する。暗帯の消失、手すりと小灯の保持、F16→18 の連続性を両解像度で再検査する。

今回は提出済み連番の検査のみ。法線パス、面取り変更後の出力、圧縮後の等速再生、Gate B 全編は未確認。

CUT signal01: FAIL | F17の設備室に横斑が残り、720p原画でも赤成分が半減。面取り幅のゼロ切替を解消して再検査。
VERDICT: PASS 0 / 1
