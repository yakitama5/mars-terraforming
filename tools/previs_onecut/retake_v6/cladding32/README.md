# 第1章　AURORAの断熱箔

2026-12-28 の撮影候補。主題は「星を背に視界を横切る機体」。[G106の銀箔](../../assets/v6_retake_assets/reviews/survey26/foil.png)の照りが楕円の白い塊になる。金帯の隣の銀色円筒だけを対象に、[第7章の同じ船体](../../assets/v6_retake_assets/reviews/survey26/foil_end.png)と折り返し、粗さ、反射をそろえる。原板どおり硬い太陽光と深い影を残し、カメラ、被写界深度、露光、星、火星、題字、翼や金帯に手を加えない。

第1章は v4 の `retake(sc)` と `look.optics(sc)` を利用する。第7章と共通の `shuttle.protect` に同じ材質順の種628を渡す。第7章では 14.5 倍の世界座標を使用し、`orbital_ship.flight_materials` で `weather` の微細な凹凸だけ拡大済み。第1章では原型と追加した折返しの Bump 距離だけ 14.5 で割る。各距離は原型 5.52mm、微細 0.19mm、折返し 11.4mm。メッシュの変位量ではない。

## 手順

`tools/previs_onecut` から実行する。1行目は描画なしの CPU 検査。2行目は撮影担当用。3行目は撮影後に現行の `stock.finish` で現像し、C/01 と比較する。

~~~sh
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b assets/v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend --python-exit-code 1 -P retake_v6/cladding32/silver.py -- verify
python3 -B retake_v6/serial.py python3 -B retake_v6/cladding32/run.py cladding32A picks final
bash retake_v6/py.sh retake_v6/cladding32/compare.py cladding32A picks
~~~

- `picks` は G90,99,106,115,140,180。F=G。カンマと範囲指定に対応し、重複と G56〜254 の範囲外は拒否する。再撮影候補は `80-254`。銀箔は G83 に下端へ初めて投影され、G254 では幅2px。G255以降の面積積分と題字区間は原板を使用する。翼による遮蔽や映り込みを含まない[外接矩形](../../assets/v6_retake_assets/cladding32/probe/bounds.json)なので、G79/80 と G254/255 の明滅は要確認。
- 出力は `assets/v6_retake_assets/cladding32/cladding32A`。未現像の原画と撮影票は `frames`、Metal の実行記録は `silver.log`。既存の `master/negative.py` へ渡す場合は、s=1 のときだけ `cladding32.negative01.fresh(folder,s,f,proxy)` を呼び、戻り値をそのまま `select_plate` で扱う。既存の撮影表と現像処理は未変更。
- 撮影後の `inspection/wide.png` は幅240px、`inspection/detail.png` は左から C/01、候補、差分3倍。G90の画面下の継ぎ目、G106の肩の照り、G140/180の金帯と星を見る。`metrics.json` は所要秒数、外接矩形から32px以上離れた領域の差分、G106の銀の照りと金帯の矩形測光を記録する。

## 確認

Blender 5.3.1 の描画なし検査で元の blend、星図、旧スクリプトのハッシュ、銀色円筒以外が材質を共有しないことを確認。[半コマ間隔719時点](../../assets/v6_retake_assets/cladding32/probe/camera.json)と[章末の状態](../../assets/v6_retake_assets/cladding32/probe/end_state.json)は v4 final01 とファイル単位で一致した。旧原画の推奨6枚を現行の処理で再現像し、全枚 C/01 と画素差0。撮影指定の連番・飛び番・重複・範囲外を確認。新材質の GPU 撮影、撮影票の実データ検査、実画の比較、等速再生、採否は撮影担当に引き継ぐ。

## 照りの分布

[最初の試験](../reviews/silver01.md)は折り返しのある銀面が遠くで滑らかな樹脂に見えた。[再試験](folded.py)は第7章と同じ法線を使い、折り目の高さから山、谷、丸めた端を区別する。圧延の向きにある細かな潰れを nanolize の craft._noise で物体に固定し、下地と保護膜の粗さだけを変えた。
