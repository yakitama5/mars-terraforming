# 月と窓　谷の雲を別の密度場で描く

[2回目の審査](../reviews/moon02.md) ／ [C/01 と候補の比較動画](../../assets/v6_retake_assets/moon24c/compare.mp4) ／ [谷と海の見比べ](../../assets/v6_retake_assets/moon24c/repeated.png) ／ [夕空から接写まで](../../assets/v6_retake_assets/moon24c/dusk.png)

通し番号 G と章番号 F は1始まり。30fps。S3 F32〜277（G1116〜1361）の246枚を出力した。初回と2回目の候補は保持。

## 雲の分離

[谷の雲](valley.py) に対し、細い雲底、風下で立ち上がる房、手前と奥にずらした雲塊を4つの粒度の乱流で崩し、3次元の密度と遮光を焼いた。夕空で最初に形の差が見える F32 から、谷の雲が下端を抜けるまで同じ体積を使う。月の前の薄雲や海側の風は前回のまま。雲の背後の夕焼けは、雲が遮らない同じ仰角の原画から推定した。

連続画　[夕空1](../../assets/v6_retake_assets/moon24c/enter0.png) ／ [夕空2](../../assets/v6_retake_assets/moon24c/enter1.png) ／ [寄り](../../assets/v6_retake_assets/moon24c/arrival.png) ／ [海上の雲](../../assets/v6_retake_assets/moon24c/clouds.png) ／ [引き](../../assets/v6_retake_assets/moon24c/pullback.png) ／ [窓への接続](../../assets/v6_retake_assets/moon24c/links.png)

G1187 の (138,399) から391×197pxを取り、海側の左上550×330pxで最も似る位置を探した。前回の審査と同じグレースケール、平行移動、0.55〜1.15倍の61段階、TM_CCOEFF_NORMED。左が谷、中央が海で最も似た範囲、右は絶対差の3倍。[前回](../../assets/v6_retake_assets/moon24c/moon24b-comparison.png) ／ [今回](../../assets/v6_retake_assets/moon24c/moon24c-comparison.png) ／ [照合値と位置](../../assets/v6_retake_assets/moon24c/correlation.json)

|海側の G|前回の相関|今回の相関|
|---|---:|---:|
|1288|0.873|0.604|
|1294|0.989|0.589|
|1300|0.990|0.592|
|1306|0.991|0.578|
|1320|0.991|0.570|
|1336|0.991|0.562|
|1344|0.965|0.562|

[前回とのSHA-256照合](../../assets/v6_retake_assets/moon24c/identity.json) でG1221〜1361の141枚すべてが同一。G1261〜1384で月の仰角7.595〜7.604°、基準星のずれ最大0.496px、月面右上の海の位置は半径96px換算で最大0.171px差。海面の画素差は0。[各コマの測定](../../assets/v6_retake_assets/moon24c/track.json) ／ [初回からの速度の改善](../../assets/v6_retake_assets/moon24c/motion.json)。比較動画はG1085〜1624、18秒、全復号540枚固有。実時間再生の表示落ち、音、最終版の通し、独立審査と監督採否は未確認。

## 再現

tools/previs_onecut から、前回と同じ環境と原板で実行。原板246枚の処理は CPU 2並列で35.57秒。[各コマの処理秒とSHA-256](../../assets/v6_retake_assets/moon24c/exposures.json)

```sh
bash retake_v6/py.sh retake_v6/moon24c/valley.py
bash retake_v6/py.sh retake_v6/moon24c/render.py
bash retake_v6/py.sh retake_v6/moon24c/proof.py
bash retake_v6/py.sh retake_v6/moon24c/continuity.py
bash retake_v6/py.sh retake_v6/moon24c/correlation.py
bash retake_v6/py.sh retake_v6/moon24c/dusk.py
```

統合には [通し番号の原板](../../assets/v6_retake_assets/moon24c/plates/) を使うか、[anchor.py](anchor.py) の `apply(bgr,s,f)` へ C/01 の現像済み1280×720 BGR uint8、章番号、章内コマを渡す。前回の出力に重ねて処理しない。

- anchor.py SHA-256 `167acdc171303d1a9046494c3f6548df91a2032a2a0367c81fa3f3b347ae7978`
- compare.mp4 SHA-256 `9913e59d00f22255af2503e6c7d0542bc311fd1b71630a741307f5cbf903f383`
