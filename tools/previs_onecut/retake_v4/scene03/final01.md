# Scene 3 本番01　草原から月と海へ

[本編10秒](../../assets/v4_retake_assets/scene03/final01/scene03_720p30_final01.mp4)・[Scene 2からの境界1秒](../../assets/v4_retake_assets/scene03/final01/qa/edge.mp4)・[原画](../../assets/v4_retake_assets/scene03/final01/frames/)・[検査一式](../../assets/v4_retake_assets/scene03/final01/qa/)・[引渡し](../../assets/v4_retake_assets/scene03/final01/handoff.json)・[延長手順](extension.md)

[静止01d](still01.md)と[試写01](preview01.md)の演技、軌道、光に基づく独立審査用。F1〜300 は G1117〜1416、通し時刻37.2〜47.166667秒。検査用F0は前作終端と同時刻で、本編に含めていない。以下の輝度差は8ビット換算。

## 画と速度

- Scene 2本番02のF742〜756と本作F1〜15を連結した。30コマ全ての復号YUVが元の両作と一致。F756と本作F0で世界行列、投影、露出、27灯は同一。両原画のRGB平均絶対差は0.0438、マンモス、3人、槍の両端の投影差は最大0.000324px。前後15f、計241時刻を測定した。両本番の実ハンドルはC1。補間修正前の試写側との相違は別記した。露光中4097点の比較で修正による投影変化は最大0.00785px。C2は保証しない。瞬間加速度の最大は307.34m/s²、100m/s²超は計0.59ms。最低並進速さ16.90m/s、最低角速さ0.0899rad/sはこの露光区間の値。[入口](../../assets/v4_retake_assets/scene03/final01/qa/edge.png)、同所の edge_subjects、entry_exposure、same_time、continuity.json 参照。
- 投げ手Bは空手で走る。槍の初接地の設計値はF2.865591、評価後の全24,233頂点での実測はF2.8656883〜2.8656921。F1〜2の柄と穂先が前へ出てF3で草に沈む。細い柄は草とブレで追いにくくなり、F22で穂先の局所差は4.29。夕景でのマンモスはF55で輪郭と斜光が残り、F70〜78には暗いシルエットになる。走者の腕も重なって見える箇所がある。[穂先拡大](../../assets/v4_retake_assets/scene03/final01/qa/tip_detail.png)、release_detail、cast.json、dusk_* 参照。
- 地上の寄与はF98が最後。F99の地上なし対照との差は最大1。復号で全体の前後平均との差が最大となったF26は0.451で、稜線の上に明るい空が入る。局所最大はF100で15.543。F98から雲の縁が左の計測区画を横切る様子を原画と復号で確認した。セット切替F119、162で全体の突出は0.066、0.025、対照との差は最大1。local_*、brightness、control.json 参照。
- F98から26コマ後のF124で月の投影幅491.69px。最大の99%以上はF122〜126。F55〜300の雲の平均透過率は最低91.26%、局所最低25.6%。月なし対照で銀の縁と暗い雲腹の位置を照合した。外周の明るさは露光中央だけを使うと対照との差が最大39.03になる。露光中に月縁が通過する範囲を除いた外側の方位別中央値差は最大0.0722。復号の増分最大0.213。白い輪や黒い欠けが円盤に固定される状態は確認しなかった。5層の風は1.30〜2.10m/s。[月なし対照](../../assets/v4_retake_assets/scene03/final01/qa/cloud_comparison.png)、limb、rim_*、peak_* 参照。
- F195の海なし対照との差は最大3.072。F196に最下部32行で5を超す画素が475。最終F285〜300の復号月幅は158.02→150.14px、海面の端は436.55→422.71px。傾きは各−15.81、−27.42px/秒。15間隔全てで縮小と上昇が継続し、変化の最小は0.240、0.790px/コマ。反射帯の平均輝度70.96、両脇24.38。反射重心は月直下から画幅の+0.792%。[引きの測定](../../assets/v4_retake_assets/scene03/final01/qa/pull.png)、reflection、last_*、glitter_* 参照。
- 出口のカメラを別時計の0に復元。前後16f、257時刻で行列、光学、時刻の差0。月と雲も33時刻で差0。波の格子、速度、泡、風、灯、粒子と33時刻の記録は shift.json。再撮影のRGB平均絶対差0.0161。旧原板の露出曲線が残る問題を転写時に検出し修正した。室内局所では既に次の15fで1.125m後退する。旧版の窓軌道に戻すと逆走するため、[延長手順](extension.md)に実接線と位置を記した。handles、outgoing、retreat_guard、transfer 参照。

## 撮影と再現

Blender 5.3.1、M5 Pro、Cycles MetalとGPU OpenImageDenoiseを全コマのログで検査。1280×720、30fps、露光中央0.5f、AgX Medium High Contrast、標本上限32、最小8、閾値0.031、Light Tree と Persistent Data はOFF。静止01dの同一条件の本線90枚はソース、入力、設定、原画SHA、GPU実績を確認して採録。新規210枚で1208.80秒、静止分628.47秒、計1837.28秒、平均6.124秒、中央値2.774秒、95百分位12.925秒。F0の11.07秒、別起動で逆順に再撮影した10枚の71.95秒、起動時間は除外。再撮影のRGB平均絶対差は最大0.0434。F31後に終了し、先行32枚とメタデータのSHA・更新時刻・ログ先頭を照合してF32から再開した。receipt.json、resume.json、qa/capture.json、qa/repeat.json 参照。

H.264 CRF8、SAR1:1、DAR16:9、YUV420p、TVレンジ、BT.709行列と原色、IEC 61966-2-1伝達。300枚のPTSは連続、原画と復号は各300種類。全枚の原画から復号への輝度平均絶対差0.768、平均変化−0.379。FFmpegの読出し倍率1で全MD5一致。実行9.589秒はバッファを含む。試写と時刻、世界行列、横画角は全て一致し、縦画角差は最大3.44×10⁻⁸rad。本番を854×480に縮小して試写を引くと、輝度平均絶対差は原画1.386、復号1.977、平均変化は各−0.095、+1.293。試写の復号による暗化が本番より大きい。qa/checksums.json、decoded.json、timed.json、trial、sheets/ 参照。

再生成は入力原板、静止01d、試写01、前作本番02と検査素材を保持し、本番出力のない別コピーで順に実行する。撮影と転写にはローカルMetalを使用。QAのPythonと依存先は PREVIS_PYTHON、PREVIS_PYTHONPATH で指定できる。今回 prepare と transfer は同じラッパー内のPythonコマンドを直接実行。最後に試写比較を追加して package を再実行した。既存出力でのQAは検査資料や実測時刻を更新する。

```bash
bash tools/previs_onecut/retake_v4/scene03/final01.sh prepare
bash tools/previs_onecut/retake_v4/scene03/final01.sh shoot
bash tools/previs_onecut/retake_v4/scene03/final01.sh transfer
bash tools/previs_onecut/retake_v4/scene03/final01.sh qa
```

| 対象 | SHA-256 |
|---|---|
| 本編 | a8a3c528d9106c1185b6228bd0ce0eccd4be44ff5b02a23dc95094d80bc6043b |
| 境界 | 7e902521f19781dae3ef98172c7bb914fe5efca5eb938e65e06eccbc3cea7a49 |
| handoff.json | c6fa9552f345f4d49d938c8bccecdf405db5dec0c796966a145d3578e543adec |
| qa/validation.json、223件 | c58f9d324c7237a1c078bd171175e12e20d897c46f149ca5b241d50ee4d86d3c |

視覚確認は全復号コマの縮小一覧と重点区間の時系列・拡大。有人での等速通覧、他の表示機種、窓や室内を加えた実際の接続、独立審査は未実施。OP制作のみでFlutter・iOSの検証なし。
