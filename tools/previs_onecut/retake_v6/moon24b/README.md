# 月と窓　初回差し戻しへの修正

[初回審査](../reviews/moon01.md) ／ [左がC/01、右が今回の候補](../../assets/v6_retake_assets/moon24b/compare.mp4) ／ [240px比較](../../assets/v6_retake_assets/moon24b/compare.png) ／ [窓への接続](../../assets/v6_retake_assets/moon24b/links.png)

初版を保持し、S3 F97〜277（G1181〜1361）の181枚のみを再作成。1始まり、30fps、G1261が00:42。前後はC/01原板を使用。

## 雲と引き

初回は夕空側の露光を落としたあと、似た形の雲の濃度を上げていた。今回は寄りで谷の雲が画面下を抜けるまで追い、海上の雲は引きで左端を通るようにした。既存の3D密度を使い、2つの群れを別の光路で積分。奥行きによって画角から抜ける速度と向きを変えた。時間を圧縮した演出のため、移流は実風速の再現を意図していない。既存の空と月面への合成は初版の方法を使用。

連続画　[G1181〜1220](../../assets/v6_retake_assets/moon24b/arrival.png) ／ [G1221〜1260](../../assets/v6_retake_assets/moon24b/clouds.png) ／ [G1261〜1300](../../assets/v6_retake_assets/moon24b/pullback.png)

F124から192まで単一の五次曲線で月の見かけの半径を指定し、海が写る直前に元の水平線から求めた値と速度を合わせた。以降は水平線と月の仰角から焦点距離を逆算。半径の縮小速度は5コマ平均で設計値の山が1回。初回と再撮影の同じ輪郭検出法による測定は次の通り。

|始点 G|初回 px/コマ|今回 px/コマ|
|---|---:|---:|
|1246|1.389|1.447|
|1254|1.020|1.520|
|1267|2.174|1.609|
|1277|1.696|1.701|

[速度と復号](../../assets/v6_retake_assets/moon24b/motion.json) ／ [各コマの実測](../../assets/v6_retake_assets/moon24b/track.json) ／ [月面を半径96pxに正規化](../../assets/v6_retake_assets/moon24b/surface.png)

G1261 の中心は (639.49, 303.75)px、半径187.98px。G1261〜1384の仰角は7.595〜7.604°、基準星1点の投影残差は最大0.496px、月面右上の暗部は半径96px換算で最大0.171pxのずれ。海が見える区間で水平線以下の差は0。G1384→1385の中心は (640.30,213.73)→(640.23,213.55)px。比較動画はG1085〜1624、18秒、全復号540枚固有。納品映像の音、実時間再生時の表示落ち、独立再審査、監督採否は別途確認。

## 再現

tools/previs_onecut から実行。初版と同じ素材、C/01 の原板、B/01 の復号、前回測定の moon24/track.json を使用。CPU 2並列で原板181枚を21.07秒で処理。[各枚の処理秒数とSHA-256](../../assets/v6_retake_assets/moon24b/exposures.json)。

```sh
bash retake_v6/py.sh retake_v6/moon24b/render.py
bash retake_v6/py.sh retake_v6/moon24b/proof.py
bash retake_v6/py.sh retake_v6/moon24b/continuity.py
```

統合時は [出力済み原板](../../assets/v6_retake_assets/moon24b/plates/) を通し番号で使うか、[anchor.py](anchor.py) の `apply(bgr,s,f)` に C/01 の現像後の 1280×720 BGR uint8 と章番号、章内コマを渡す。初版の出力を入力にしない。

- anchor.py SHA-256 `67392c48f40c9985daf53c4410f5698e2fe8aee4127ad5f6fce55481fb9a7971`
- compare.mp4 SHA-256 `d028d4db4ce9f7baae9aad38da26fa980297ccea9b8c3ae9b4cfc76a9d21e37d`
