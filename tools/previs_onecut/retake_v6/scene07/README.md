# 第7章　月面の反射と船体

[実写・模型の観察](../design/optics.md) ／ [初回審査](../reviews/I11.md) ／ [窓と断熱材の審査](../reviews/I11b.md) ／ [6→7の接続検査](../master/visor_test.py)

## 月面を渡す

第6章の旗、手、月面、飛散粒子、衣装、照明を [第7章の冒頭](approach.py) でも評価。月面のF360と、機内へ向かうカメラの試験時刻F0は同じ時刻である。本編ではF0を省き、必ずF1からつなぐ。月面と船内への遷移では同じ軌道の前後16コマを1/8コマ刻みで257点確認する。第5章の延長でずれた全編の時計だけを補う。画面に映る位置、手袋や旗、宇宙服の樹脂面の応答はこの接続で保存する。

- exchange03の月面はsand03、exchange04はsand04。撮影した月面と船側で参照した原画・材質は `surface.json` および `guard/transfer.json` で照合する。
- [exchange04](../../assets/v6_retake_assets/scene07/exchange04/qa/blend.json) はsand04と衣装・土壌の記録、最終姿勢が一致。境界の確認用原画で照合した平均絶対差は0.015階調。全編の境界は審査用動画で別に検査する。

## 窓、印刷、金の断熱材

I11では [船の外板と断熱材](shuttle.py) に、nanolize の craft、real、light の手順を適用。既存の傷に艶のむら、吹き付けた塗装のざらつき、金箔の折り返しと粗さを加えた。初回は右側のガラスから反射が消え、操縦室の中央枠の白い筋が波打った。

I11bでは [実際の窓の三角面](glazing_survey.py) から角度を出し、斜めのガラスに映り込む4枚の照明板を設けた。船体の子で、反射光線だけに見える。操縦者への照射やカメラの視線は遮らない。中央枠と反射面の法線を別々に扱い、船名・細字に対応する5,681頂点には旧塗膜の反応を残した。[右窓の投影](../master/glass.py) は画面の固定枠で測らず、各時刻のガラス面を投影して記録する。

I11cでは [窓の外周処理](laminate07.py) の範囲を見直した。F179の外板（x550〜679、y114〜144）に投影される62三角形で、枠の処理の中央値は0.95だったが、原板の金属度の中央値は0。支柱は1.00。距離だけの判定は外板を巻き込む。そこで、原板の4096四方の金属度と8192四方の地色を照合し、枠上の金属に処理を限定。[24本の留め具](../master/rivets.py) についてはF179から射線を戻して一番手前の実三角形と交差させ、船体の局所座標で頭部を除外した。反射板とカメラは固定。

```sh
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene07/glazing_survey.py -- --measure --samples chartPort02
bash retake_v6/py.sh retake_v6/master/rivets.py chartPort02
bash retake_v6/py.sh retake_v6/master/visor_test.py sand04 exchange04
bash retake_v6/py.sh retake_v6/master/glass.py exchange04 exchange03
```

上2行は撮影を禁止した部材調査と原画上の測定。後2行は保存済みの出力の照合。検査資料の生成時は対象テイクの組に合わせる。

## I11e からの切り分け

[I11e](../reviews/I11e.md)で右支柱の下端はつながった。残った斜めの模様と左下の鋲の黒い尾は、灯りや画角を変えずにF156、179、184、197の4コマを使って切り分けた。[計測](../master/washers.py)では6個の頭を各露光の機体座標で追い、接平面から円周128方向に沿って色を取得する。平滑な照りの成分を除いた座金のばらつきは、[左下の鋲のF156](../../assets/v6_retake_assets/scene07/exchange07/frames/0156.png)で15.42。表示用の8ビット輝度であり、材質固有の粗さではない。

| 比較 | 直前からの変更 | 左下の座金のばらつき |
| --- | --- | ---: |
| [drySeat](../../assets/v6_retake_assets/scene07/drySeat/frames/0156.png) | 頂点の汚れを切る | 15.30 |
| [bareSeat](../../assets/v6_retake_assets/scene07/bareSeat/frames/0156.png) | 頭からの実距離で以前の塗膜を覆う | 14.23 |
| [turnedSeat](../../assets/v6_retake_assets/scene07/turnedSeat/frames/0156.png) | 旋削した外輪と頭を別の表面に分ける | 5.83 |

[座面の検査](../master/bearing.py)では、沈めた旧形状の三角形が溝の最低部を突き抜けていないか調べた。各8,280標本、内外の境界を除く半径0.75〜0.97倍の範囲。光が当たる方向と視差で見かけの陰影は変わるため、数値だけで合否は決めない。

```sh
bash retake_v6/py.sh retake_v6/master/ring_metrics.py
bash retake_v6/py.sh retake_v6/master/washers.py exchange06 exchange07 drySeat bareSeat turnedSeat
bash retake_v6/py.sh retake_v6/master/bearing.py chartPort06
```

## 左下の鋲の外に残った筋

[I11f](../reviews/I11f.md)の[共有辺の重ね合わせ](../../assets/v6_retake_assets/reviews/I11f/tri.png)と、別に行った[画素ごとの照合](../master/seat_trace.py)で同じ場所が見つかった。左下の座金の外側の暗部がF179、181、184、190で同じ三角面113238に投影される。F179の(810,478)は柱の下端に近く、研磨した面に与えた重みが三角形の重心でもう0.708まで低下していた。鋲からの距離を機体上で測って端面を延長し、左下の法線だけを変更する対照と、左右両端の素地と法線を連続させる条件を撮影する。中段と上段には適用しない。

```sh
bash retake_v6/py.sh retake_v6/master/front_faces.py
bash retake_v6/py.sh retake_v6/master/seat_trace.py exchange08 179 181 184 190 197 156
```

### I11h　窓の柱に鋲をかしめた跡

[09の比較](../reviews/I11g.md)で左右の拡張が目地の底を丸めていたため、[10](brush07.py)では三角面113238と113236の共有辺を横切る左下の狭い楕円だけで磨き面の法線をならした。右柱と溝には手を加えていない。[22枚の比較](../../assets/v6_retake_assets/scene07/exchange10/vs09/qa/pairs.json)のうち目地の明るさを8、9、10の順で測ると、F156（y655、x958〜994）の最小値は61→127→61、F179（y463、x829〜841）は43→114→43。画素は8bitグレー変換。暗さの復元と、端の影が自然に続くかを別々に確認する。

### I11i　窓枠の地金と消灯時の白色灯

- [I11h](../reviews/I11h.md)では法線が既に同じ範囲でも、座金下の三角面が隣より暗いと判定された。[表面の色だけ](laminate07.py)を連続させる seatColor と、粗さ・金属度を連続させる seatGloss を別々に同じ角度で撮影する。比較位置はF179の(816,480)からF197の(914,396)まで5地点。左右4pxとの輝度差が正なら中央の方が暗い。
- [原板の白色灯](../../aurora_assembly_v2.py)は周囲12分割、上下8段。球の発光量は撮影時刻で決まる。[組み直した灯具](beacon07.py)は同じノードと半径120mmを使い、128分割・42段の乳白カバー、縁を丸めた金属の押さえ輪と黒いパッキンを[断面から旋削](lathe07.py)した。同一の閉じた形状で、面を重ねていない。[取付部の測量](../../assets/v6_retake_assets/scene07/dome04/seat.json)でシールの外周を1,024点で測り、0.50〜2.94mmの押し代を確保。消灯中のF190・197・204に加えてF205〜211の発光とF212の戻りを調べる。

```sh
bash retake_v6/py.sh retake_v6/scene07/lathe07.py
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P retake_v6/scene07/beacon_survey.py -- dome04 fit
bash retake_v6/py.sh retake_v6/master/beacon.py exchange10
```

### I11j　鋲の下の影と白色灯のレンズ

F184の左窓枠に残る三角形を同じ露光で比較。鋲の影を切っても左右4pxの平均と中心との明度差は25.1のまま、鋲を取り外しても24.6。外周の鋲15個と下地の断面、日光と補助光2灯への [遮蔽を調査](../../assets/v6_retake_assets/master_tests/washer/sections/contact.json)。[窓下辺へ続く押し型](brush07.py) の法線を、鋲の周囲から外側へ幅39mmの曲面でつないだ。F179、181、184、190、197での落差は14.5、17.5、25.1、23.7、19.5から−1.0、0.6、−2.2、−4.5、−3.7へ変化。

[白色灯の乳白レンズ](beacon07.py) は光源の出力、発光するタイミング、消灯時の金属輪を保ち、カメラに入る発光面の輝度をレンズの向きに応じて変えた。

### I11k〜l　火星の縁と夕暮れ側

大気と題字を載せた最終章で [原画のカメラと球の見え方](../master/skyplate.py) を検算し、[窓から火星までの32枚](../master/port_exposure.py) を比較。薄い大気を重ねただけでは昼夜の境目に暗い線が残った。外気が暗い場合も内側の地表に当たる光を局所的に積分し、散乱分を加えて連続させた。夜側を一様に明るくせず、昼側の白い縁の抑制と分けた。F489 y118のx399、404、407は表示輝度56、44、83から50、71、82。F530 y624のx853、848、845は81、56、75から56、68、73。位置を動かさず、薄明部を決める光量は暗転の露出に対する相対値を使う。

### I11m　左上で星に接する箇所

I11l では、F489のy140、F530のy138にごく短い暗い内縁が残った。画素が暗いと散乱を止める方式から、光線と球の接線で決まる大気内の光路長を使う方式に変更した。接線のすぐ内側の地表を法線方向へ投影して各方位の光量を計算し、夜側に日向の色が広がらないようにしている。F489のx384→385は23→45から41→42、F530のx386→387は25→51から46→47。全編確認に先立ち、v5の原画と同じカメラで [F314〜560の247枚](../../assets/v6_retake_assets/master_tests/mars17/test/measures.json) を処理した。[変更前と試験後の動画](../../assets/v6_retake_assets/master_tests/mars17/test/time.mp4) の左が原画、右が大気処理後。新撮素材の等速試写とは区別する。
