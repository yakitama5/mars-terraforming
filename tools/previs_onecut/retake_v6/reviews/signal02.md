# signal02　発射塔頂部の赤い設備室

2026-12-27、Gate B 前の独立検査。第5章、朝の海を背に立つ機体と発射塔。[前回の指摘](signal01.md)は解消。**F17（G1950）のみ差し替え可**。再撮影した F18〜20 は比較用に留める。

## 比較と判定

[試写 Before](../../assets/v6_retake_assets/B/01/signal02/before/1950.png) ／ [After](../../assets/v6_retake_assets/B/01/signal02/after/1950.png) ／ [F13〜24 の左右比較12組](../../assets/v6_retake_assets/B/01/signal02/pairs/)を原寸で確認。[幅240px一覧](../../assets/v6_retake_assets/reviews/signal02/overview.png)でも明るい機体と発射塔の位置が追える。

- [設備室の8倍拡大](../../assets/v6_retake_assets/reviews/signal02/stripe.png)は上から F16・17・18、左が旧版、右が候補。中段だけにあった青黒い横帯が消え、壁の赤と下端の影が前後に続く。左右の手すり、クレーンの格子、橙色の小灯が残った。
- [480pの塔全体、左から F15〜19](../../assets/v6_retake_assets/reviews/signal02/tower.png)と[720pの F16・17・18](../../assets/v6_retake_assets/reviews/signal02/join.png)で、頂部の白灯から斜材、機体側へ伸びる腕、脚元まで追った。塔の輪郭や格子に瞬間的な欠け、機体へのめり込み、背景の跳びは見られない。機体下段の金色の細線は F15〜16 で薄れ F17 で消え、以降も戻らない。旧試写にもある変化。720pの接続比較は [F16 の v5 原板](../../assets/v5_retake_assets/C/01/plates/1949.png)、新 F17、旧 stockSignal01 の F18 から切り出した。
- [検出記録](../../assets/v6_retake_assets/B/01/signal02/light.json)の壁内19×8画素（F17 左上 x497、y88）の平均グレー値は F16 が19.84、F17 が11.03→19.36、F18 が19.30。前後平均との差は約44%から約1%に縮小。[10×4画素の暗斑検出](../master/dark_patch.py)は旧 F17 が11.925、変更後は前後のある全10コマで閾値5未満。[比較記録](../../assets/v6_retake_assets/B/01/signal02/compare.json)と各画像の SHA-256 を照合し、G1946〜1957 のうち G1950 だけが変わることを確認した。

## 原画での再検査

[旧設定](../../assets/v6_retake_assets/scene05/stockSignal01/patina.py)から[面取り幅の下限を F18 に合わせた設定](../scene05/patina.py)への変更。各解像度4組ずつ原寸で比較し、原画16枚の SHA-256 が各撮影記録と一致。対応する記録は source、sha256、seconds 以外が同一。表は固定範囲の赤チャンネル平均（8ビット）を独立に集計した値。

| 原画と測定位置（原点0） | F17 | F18 | F19 | F20 | F17 描画秒 |
|---|---:|---:|---:|---:|---:|
| 480p、上限10サンプル、x497〜515・y88〜95 [Before](../../assets/v6_retake_assets/scene05/previewV6_01/frames/0017.png) ／ [After](../../assets/v6_retake_assets/scene05/previewSignal02/frames/0017.png) | 25.57→47.44 | 46.76→46.65 | 47.90→47.88 | 48.74→48.73 | 5.409→4.974 |
| 720p、上限32サンプル、x746〜771・y130〜139 [Before](../../assets/v6_retake_assets/scene05/stockSignal01/frames/0017.png) ／ [After](../../assets/v6_retake_assets/scene05/stockSignal02/frames/0017.png) | 24.60→52.09 | 51.58→51.58 | 51.46→51.46 | 51.00→51.00 | 7.555→7.439 |

[720pの5倍拡大](../../assets/v6_retake_assets/reviews/signal02/native.png)は上から F17〜20、左が旧版。F17 の色の落ち込みが原画段階で解消した。法線パスと別角度での接触は未確認。今回の判定は提出済みの連番に限る。次は F17 のみ反映した試写を圧縮後に等速で確認し、Gate B 全編での判定を行う。

CUT signal02: PASS | F17の横斑は両解像度で消失。塔の手すり・小灯と前後のつながりを保ち、F17のみ差し替え可。
VERDICT: PASS 1 / 1
