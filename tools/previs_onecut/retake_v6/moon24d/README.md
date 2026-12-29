# 月と窓　夕空の水平な発光を除く

[3回目の審査](../reviews/moon03.md) ／ [C/01と今回の比較動画](../../assets/v6_retake_assets/moon24d/compare.mp4) ／ [夕空と雲](../../assets/v6_retake_assets/moon24d/dusk.png) ／ [窓への接続](../../assets/v6_retake_assets/moon24d/links.png)

通し番号 G と章内 F は1始まり、30fps。S3 F32〜277（G1116〜1361）の246枚を出力した。前3案の原板は保存。

## 合成と検査

前回は風下の雲や月の残光が混ざり得る原板を仰角で区切り、開けた空の色を推定していた。寄りで標本が減ると雲の隙間が不自然に明るくなった。今回は [twilight](anchor.py) に仰角と時刻だけを渡し、青い空と低空の残照を連続した関数で計算する。夜になる時刻と高度の減衰は [元の空](../../retake_v4/scene03/night03.py) と共通。現像後の明度と色応答は近似した。線形化した背景に、前回の [谷の雲](valley.py) を体積の光学厚と散乱光に分けて合成する。元の原板は変更する領域とその外側をつなぐときだけ使う。

[前回・今回・絶対差](../../assets/v6_retake_assets/moon24d/before-after.png) ／ [原寸16枚](../../assets/v6_retake_assets/moon24d/band.png) ／ [同じ範囲の動画復号](../../assets/v6_retake_assets/moon24d/bandmp.png) ／ [緑チャンネルの実測](../../assets/v6_retake_assets/moon24d/band.json)

[谷と海の見比べ](../../assets/v6_retake_assets/moon24d/repeated.png) ／ [同一領域の相関](../../assets/v6_retake_assets/moon24d/correlation.json) ／ [前回と同じファイル](../../assets/v6_retake_assets/moon24d/identity.json) ／ [月と星の測定](../../assets/v6_retake_assets/moon24d/track.json) ／ [引きと復号](../../assets/v6_retake_assets/moon24d/motion.json)

## 再現

tools/previs_onecut から実行。初版と同じ原板とCPUライブラリを使い、過去3案を比較対象とする。

```sh
bash retake_v6/py.sh retake_v6/moon24d/valley.py
bash retake_v6/py.sh -W error retake_v6/moon24d/render.py
bash retake_v6/py.sh retake_v6/moon24d/correlation.py
bash retake_v6/py.sh retake_v6/moon24d/proof.py
bash retake_v6/py.sh retake_v6/moon24d/continuity.py
bash retake_v6/py.sh retake_v6/moon24d/dusk.py
bash retake_v6/py.sh retake_v6/moon24d/band.py
```

[出力済み原板](../../assets/v6_retake_assets/moon24d/plates/) は通し番号で取得。再計算する場合は [anchor.py](anchor.py) の `apply(bgr,s,f)` に C/01 現像後の1280×720 BGR uint8 と章番号、章内コマを渡す。前回案に重ねて処理しない。[処理秒とSHA-256](../../assets/v6_retake_assets/moon24d/exposures.json)。

## 最終候補の記録

G1171〜1186で前回審査と同じ雲の隙間を追うと、緑成分の平均は前回23.36〜56.00、今回は原板21.14〜21.91、比較動画の右側を復号した画では20.36〜22.09。原板と復号の連続画で横帯は見えない。G1178 の x432〜476 では次の値になった。

| y | 前回 | 今回 | 右の空 x1090〜1134 |
|---|---:|---:|---:|
|375|56.04|21.53|22.00|
|381|51.76|21.96|22.67|
|385|56.07|22.44|23.02|

F32〜111 の各コマで雲を除いた空の仰角の正弦を0〜0.3まで3,001点で調べた。上方へ明度が逆転する点はゼロ。G1195〜1361 の167枚は前回とSHA-256同一。雲の相関はG1294で0.589、G1306で0.578。G1261〜1384の月の仰角7.595〜7.604°、海面画素差ゼロ。原板生成は2並列で25.28秒。比較動画18秒は全復号540枚固有。実時間再生時の表示落ち、納品版の音と通し、独立審査、監督の採否は未確認。

- anchor.py SHA-256 `517873f18ccf82b010b335d4dda5fe2c30d9c278c35f3180328daf2db9204c05`
- compare.mp4 SHA-256 `65770b170e652d7f4165f99d3bec2e24cfa94d9a5b07d3da8b8005f61f3f842a`
