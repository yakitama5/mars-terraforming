# 靴跡と、旗竿が押し出した土

[実写の調査](../design/README.md) ／ [初稿の独立審査](../reviews/I09.md) ／ [圧入と飛砂の計算](deposit.py) ／ [表面の材質](powder.py) ／ [衣装と着陸船](canvas.py) ／ [次の章の光路](../scene07/approach.py)

月面はG2681から開始。F94がG2774で、時刻は92.433秒。時計はv5の月面圧入と同じ。カメラは初接触を含む露光の終了まで固定し、その後、後退と周回を始める。前の煙から地表が見える間は、前章から続く煙の視点と月面の固定視点を別々に追う。

## 形状と光

- NVlabs nanolize の course、density、real、light と proof を参照。カメラと手袋・竿の原板は固定。形状と法線、粒子の3つを分ける。45〜100µm級の粉は粗拡散と微細な法線、静止した粒の塊は実メッシュ、浮いた粉の着地は地表と同じ高さ関数を使う。自然の個々のレゴリスの粒径と、画で判別できる凝集体の径を区別する。
- sand01 は均しすぎて足跡の溝が消えた。[sand02の地面](../../assets/v6_retake_assets/scene06/bed02/geometry.json) は靴底が押した側に立った縁を残し、ブーツの溝へ片側から土を寄せた。旗の手前に崩れる扇と、靴周りの堆積縁を追加。圧入先端4mmと支持している靴底は初期高さを維持した。中央の格子間隔は0.48mm。高周波成分の標準偏差はv5の149µm、sand01の77µmに対してsand02は80µm。露光で見える凝集体は24万8,400個で径の中央値0.345mm、竿周囲の最大押上げ15.65mm。
- [再計算した飛砂](../../assets/v6_retake_assets/scene06/flights02/evidence.json) は合計239,340粒、真空・重力1.62m/s²で計算した放物運動。F94の中心では空中も着地も0、F104では空中134,030粒、最後の着地はF178.264。F183には3粒径区分すべてで飛翔終了。塵の動きが終わる前に次の章へ持ち替えない。
- [寄りで残す布の皺](../../assets/v6_retake_assets/scene06/sand02/surface.json) は支給リグの肘・膝などの影響に応じた22,096頂点の領域で変化。袖の折り目には暗い粉、膝下には砂を乗せ、糸の方向は骨の変形前に決定。着陸船の5材質に実キットの craft.vary と craft.grime を適用。上段の薄い被覆の折り返しを法線と反射率に反映し、実メッシュへ座面を投射した留め具を112個追加。
- [sand02の原寸A/B](../../assets/v6_retake_assets/scene06/sand02/qa/) はv5との比較、[初稿との比較](../../assets/v6_retake_assets/scene06/sand02/vs1/qa/) は同じ照明・カメラ・露光設定。[各領域の計測](../../assets/v6_retake_assets/scene06/sand02/qa/powder.json) は左上原点の表示RGB、同じ位置での比較。F94で手前の高周波成分は11.71→2.61→8.49、足跡の5〜95百分位幅は44.93→11.28→35.14。F183で近景と奥の平均輝度は初稿173.55と140.48から140.47と140.48へ。F360の袖のv5に対する平均絶対差は0.17から5.98階調。画質の点数は付けず、原寸・縮小と再生を照合する。
- [三脚](../../assets/v6_retake_assets/scene06/sand02/fixed.json) の実カメラはF−16.25から94.25までの885時点で最大変位0.000mm、9点の投影差は0px。480pと720pで検査。[先端の初接触](../../assets/v6_retake_assets/scene06/sand02/contact.json) はF94.00000048、露光開始で5.52mm浮き、終了で5.28mm押し込む。[周回の標本](../../assets/v6_retake_assets/scene06/sand02/orbit.json) はF169〜292の方位差25.388°。

## 再現

tools/previs_onecut から実行。土の変更時は未使用の番号を指定し、lunar.py と次章の approach.py の参照も合わせる。撮影は同じロックを通す。

~~~sh
bash retake_v6/py.sh retake_v6/scene06/deposit.py 2
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 6 sand02 lunar native frames:94,75,99,104,114,128,183,292,329,360
bash retake_v6/py.sh retake_v6/master/match.py lunar sand02 75 94 99 104 114 128 183 292 329 360
bash retake_v6/py.sh retake_v6/master/powder_test.py sand02 2 sand01
~~~

## I09e　押し固めた底と、竿から手前につながる砂

2026-12-26。主題は「竿を押し込んだ手応えが乾いた月面に残る」。[I09d 不合格](../reviews/I09d.md) を受け、固定した三脚と太陽、両手の把持、旗、オービット、着陸船の折り返しは維持。過去の bed04 と sand04 は読み取り専用。05 専用の地表および衣装を選択する。現時点では候補であり、独立審査と採用判断は別に行う。

- [地形の再構成](compaction.py) では従来の粒密度や円錐状の山の調整をやめた。荷重面を先に復元し、幅の異なる左右の斜面で溝を押す。縁に近づくほど前稿を残す。中央の溝の公称深さは6.21mm。接地点の同一座標を使って静止粒を砕き、圧密係数95%超の粒は10,045個。[材質](powder.py) は地形メッシュの頂点属性 Boot pressure で踏面内の粒由来の色と微細法線を最大94%・94.6%抑制。踏面外の塊の順序、方位、乱数、月面の硬い日照は維持。
- [砂山の断面](../../assets/v6_retake_assets/scene06/bed05/sightlines.json) は竿から手前へ曲げた107点の稜線の両側に砂を流し、立体積分を前稿と合わせた。45.424409cm³。最大押上げ点は竿から (39.36,−14.88)mm、高さ34.18mmから (25.44,−34.56)mm、高さ40.15mmへ。稜線に沿う測線の16〜48mm間、41点の最小押上げは19.01mm。靴跡中央4,550点のカメラ可視数は2,633から2,476へ減少した。見える溝幅は原画でも比較する。
- [飛砂](../../assets/v6_retake_assets/scene06/flights05/evidence.json) は重力1.62m/s²、239,340粒を再計算。最終着地F178.063。[支持点の再照合](../../assets/v6_retake_assets/scene06/bed05/support.json) で初回・跳ね返り後の各衝突の最大残差は0.00000825mm未満。F94・99・104・114・128・144・183の空中粒数は0・125,524・133,580・49,378・19,661・99,789・0。F144は二段目の押上げ完了時点で、まだ飛砂が残る。
- [圧縮皺](flexion.py) は元の65骨の姿勢から左右別々に上腕と前腕の角度を3,141時点で測り、内肘だけ幅と傾きが異なる三つの折れへ余りを逃すシェイプキーを追加。[屈曲記録](../../assets/v6_retake_assets/scene06/bed05/flexion.json) で0.5mm超の変位は右323頂点、左307頂点。最大9.64・9.71mm。右肘はF128で75.1°、駆動88.6%。F144で54.2°、27.5%。F329・360は0%。初回のCPU試験で折れの重なりが11.74mmに達したため、振幅を縮めて再検査した。
- [nanolize](../design/nanolize.md) の course・density・real・motion・proof を適用。原典1eabee6のキットを [nanokit.enable](../nanokit.py) で照合し、[衣装・着陸船](canvas.py) に実物の craft.principled、craft._source、craft.vary、craft.grime を継続利用。比較は [inspect05.py](inspect05.py) から master/match の lensfilm.compare を通す。飛砂を消す対照は同じ解像度、露光、カメラ、圧入時刻で撮る。

再現手順。最初の2行は空の出力先でのみ実行し、作成済みの台帳と原画を保つ。

~~~sh
bash retake_v6/py.sh retake_v6/scene06/compaction.py
bash retake_v6/py.sh retake_v6/scene06/flexion.py
bash retake_v6/py.sh retake_v6/scene06/inspect05.py physical
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 6 sand05 lunar native 'frames:94,128,183,360'
bash retake_v6/py.sh retake_v6/scene06/inspect05.py keys
bash retake_v6/py.sh retake_v6/master/visor_test.py sand05 exchange05
~~~

初回は隔離環境で Metal が見えず停止。14枚の再試行は自動承認審査で撮影の明示許可を確認できず拒否された。メインが通常の4枚に限定した申請は承認された。初回の4枚は手袋取付前の35,947点と取付後の39,743点で座標数が一致せず停止。2026-12-27、実際に採用した手袋込みの原板から肘の補正を計算し直し、全頂点を読み戻す検査を通してから [4枚を再撮影](../../assets/v6_retake_assets/scene06/sand05/lunar.log)。[比較](../../assets/v6_retake_assets/scene06/sand05/vs4/qa/) と [第7章への受け渡し](../../assets/v6_retake_assets/scene07/exchange05/qa/blend.json) を確認。全編の検証と独立審査は別に実施する。

## I09f　靴の型と袖の弛みを見える側へ回す

2026-12-27。[I09e の不合格](../reviews/I09e.md) を受けた造形候補。I09e の初回 CPU 記録にある323・307頂点は補修前の値で、撮影時に使った39,743頂点の型紙では右316・左300頂点。今回も同じ補修済み型紙を使う。

- [profile06.py](profile06.py) で足跡の底を抜き直し、3.9mmと1.2mm幅の平斜面を組み合わせた。6か所だけ溝の欠けを作り、静止粒753個で元の塊の大きさを部分的に戻した。[地形記録](../../assets/v6_retake_assets/scene06/bed06/geometry.json) の静止粒総数は266,615個、初期の竿の接地点は同一。[押上げと遮蔽の検査](../../assets/v6_retake_assets/scene06/bed06/sightlines.json) で靴跡の遮蔽率45.58→44.37%。太陽から遠い砂山の裾を幅の異なる4本の堆積扇に分けた。土量45.424409cm³を保ち、押上げ最大40.15→32.44mm、位置は竿から (19.20,−31.20)mm。
- [elbow06.py](elbow06.py) の cache(6) で右の上腕と前腕の側面へ布を逃がす。I09e と共通の [flexion.py](flexion.py) の転送処理と3,141時点の曲げ角を保ち、[canvas.py](canvas.py) と [powder.py](powder.py) で bed06 を有効にした。右602頂点で最大駆動時0.5mm超、最大9.78mm。F329・360の右皺の駆動はゼロ。左は維持。[計測値](../../assets/v6_retake_assets/scene06/bed06/flexion.json) はF128のカメラと姿勢で型紙を線形スキニングし、(682,354)から49×46pxで最前面の三角形を選んだ。皺を加えて法線が5°超変わる標本は1→1,216、15°超は0→376。Blender の最終評価や表示画素の差ではない。
- nanokit.enable で原典照合。course・real・motion・proof に沿って同じ地形、元の撮影角度と姿勢で測った。生成は未使用の bed06 に対して tools/previs_onecut から順に実施。CPUで両版の入力ハッシュ、39,743頂点、構文および変位量を照合。飛砂の再計算、撮影、別角度での貫通検査、投影後の三角影と内肘の視認性、次章への接続、全編再生はこの造形作業の検証外。ゲーム・iOS検証なし。次の判断はF94・128・183・360の原画比較と飛砂の検査結果による。

~~~sh
bash retake_v6/py.sh retake_v6/scene06/profile06.py
bash retake_v6/py.sh retake_v6/scene06/elbow06.py
~~~

## I09g　踏み固めた面と奥壁の角

2026-12-27。[I09f](../reviews/I09f.md) で丸い帯に見えた靴跡だけを [stamp07.py](stamp07.py) で再成形した。8本の台形断面を独立に置き、縁から7か所を崩した。外周は既存の砂へ連続させ、欠けを除く内側28,706格子点では旧地形を混ぜず、型との最大差0.00000047mm未満。[材質](powder.py) は荷重面で実三角形の法線を使い、奥壁と底の陰影が補間されるのを防ぐ。太陽とピントは据え置き。

- [F94の幅と遮蔽](../../assets/v6_retake_assets/scene06/bed07/sightlines.json) は中央4本の横位置−17、0、17mmの12断面。実カメラで段差の高さと手前の遮蔽を考慮した型の投影幅は底6.41〜7.65、奥壁7.04〜9.63、天端6.62〜8.14px。靴跡中央4,550点の視線遮蔽率は44.37→23.91%。幅は格子化とレンズぼけの前の値。
- 同じ12断面の各面99点ずつで、実格子の三角形を使い視線方向180mmを0.25mm刻みで検査。0.01mm超の遮蔽がなかった標本は各1,188点中、底795・奥壁1,188・天端1,174。可視点の法線と太陽方向の内積中央値は順に0.486・0.748・0.486。静止粒の影、材質と被写界深度を含む実画の明度は未確認。
- [地形](../../assets/v6_retake_assets/scene06/bed07/geometry.json) は bed06 の砂山の押上げ配列と初接触高を維持し、静止粒と衣装2ファイルのハッシュ同一。原典を nanokit.enable で照合。新規出力先での生成と測定は tools/previs_onecut から `bash retake_v6/py.sh retake_v6/scene06/stamp07.py`。構文確認済み。飛砂計算と撮影、接続、動画は本作業外。次はF94の原画で角の読みやすさと手前の欠けを確認する。

## I16　同じ靴で残した3歩

2026-12-27。bed07 の1歩目に対し2歩目の型が旧版の約23mmピッチだった。3歩目の中心付近は格子間隔が約15.8mmで、その型を正しく解像できなかった。[tracks08.py](tracks08.py) で2・3歩目の範囲を3.5mm以下に細分し、全ての元の格子点を保持。地形の三角形を内挿して、旧1歩目と同じ [8本の台形](stamp07.py) を元の歩幅・向きで押し、周囲の勾配に応じて深さを調整した。中心を固定するため負側の遠方にも同数の格子点を追加し、各軸1,987点から2,327点になった。細分部では元の格子点間の三角面の割り方が変わる。[powder.py](powder.py) で圧密と面法線の扱いも統一。砂山の変位、凝集粒と衣装のキャッシュ、[canvas.py](canvas.py) の圧縮皺は維持した。

- [旧版との周波数比較](../../assets/v6_retake_assets/scene06/bed08/sightlines.json) は各歩中央幅24mmを1mm刻みで平均し、長手方向±130mmを0.25mm刻みで計測。直線傾向を引き、ハン窓を掛け20〜53周期/mのピークを測った。1歩目33.992mmのまま、2歩目23.174→33.992mm、3歩目は粗い格子での見かけの48.617→33.921mm。設計ピッチは全歩34mm。
- [24本の断面と投影](../../assets/v6_retake_assets/scene06/bed08/audit08.json) では各溝の中央±4mmと、そこから両側13〜16mmの平均高さの差が全て2mm超。中央6溝は全歩で2.78〜3.50mm、両端は外周の盛り上がりも含む。旧sand07のF183カメラに新地形の溝中心を投影した隣接間隔は順に8.26〜8.32、8.93〜8.98、8.20〜8.27px。斜めの撮影と歩ごとの向きによる差がある。
- 両支持脚を中心とする各440mm四方の1mm刻みの高さと竿の初接触高は旧版と同一。飛砂は初速度、発生位置・時刻、粒径を維持して再計算。239,340粒中168粒で初回着地、261粒で停止時刻が変化した。[初回239,340・再飛翔234,603の127点検査](../../assets/v6_retake_assets/scene06/flights08/clearance.json) では許容0.00001mmを超える貫通0。[支持点](../../assets/v6_retake_assets/scene06/bed08/support.json) の初回・再着地最大残差は0.000000007mm未満。最終着地F178.06323。Scene 6 と7の指定はそれぞれ8。原画・次章の接続、動画での視認性は司令塔の試写で確認する。ゲーム・iOS変更なし。

未使用出力先での生成と CPU 検証。tools/previs_onecut から実行。

~~~sh
bash retake_v6/py.sh retake_v6/scene06/tracks08.py
bash retake_v6/py.sh retake_v6/scene06/reflight.py 8
bash retake_v6/py.sh retake_v6/scene06/bounce_check.py 8
bash retake_v6/py.sh retake_v6/scene06/inspect05.py physical 8
bash retake_v6/py.sh retake_v6/scene06/audit08.py
~~~

### I16 追加　着陸船から来た左24歩

2026-12-27。bed08 には [highlands.trail](../../v3/highlands.py) の長さ384mm、約29.22mmピッチの足跡が左に残った。[trail09.py](trail09.py) では当時の格子にこの24歩だけを再生成し、地形と明度から差し引いた。既存の外形・粒子・支持脚の検査を続けるため、旧格子点は全て残した。各軸2,327→2,935点となり、描画時のメモリと時間は要確認。

- 左側の手前6歩は歩幅・向きと現地の勾配を引き継ぎ、右3歩と同じ公称長306mm、8溝の型を押した。平面の傾きは各歩の周囲から推定し、土の崩れを変えた。[地形断面](../../assets/v6_retake_assets/scene06/bed09/sightlines.json) は左の手前2歩で29.205・29.050→33.992・33.992mm。左3〜6歩と右3歩を含め、中央24mm幅の測定ピッチは33.921〜33.992mm。奥18歩は格子が溝間隔より粗くなるため、同じ輪郭の圧密と崩れのみを残した。
- [投影検査](../../assets/v6_retake_assets/scene06/bed09/audit09.json) は sand08 F183 の1280×720カメラで計算。左の1歩目の中心 (546,604) で溝間隔5.36〜5.67px、2歩目 (401,567) で2.89〜3.08px。両支持脚440mm四方の1mm刻みの地表高と竿の初接触高は同一。砂山の変位と衣装、静止粒のキャッシュも保持。
- 発生位置・時刻・初速・粒径を維持して [飛砂を再計算](../../assets/v6_retake_assets/scene06/flights09/evidence.json)。初回衝突時刻95粒、停止時刻222粒で差があった。[初回239,340粒・再飛翔234,603粒の127点検査](../../assets/v6_retake_assets/scene06/flights09/clearance.json) で許容0.00001mm超の貫通0、[支持点の残差](../../assets/v6_retake_assets/scene06/bed09/support.json) は初回・再着地とも0.000000007mm未満。最終停止F178.06323。全ての時刻と粒の外形についての無貫通は未確認。
- [lunar.py](lunar.py) と [次章](../scene07/approach.py) が9を参照。試写後の `inspect05.py keys 9` で左の経路、1歩目と2歩目の同位置比較を出す。原画・接続・連続再生は司令塔が担当。ゲーム・iOS変更なし。

未使用出力先での生成と検証。tools/previs_onecut から実行。

~~~sh
bash retake_v6/py.sh retake_v6/scene06/trail09.py
bash retake_v6/py.sh retake_v6/scene06/reflight.py 9
bash retake_v6/py.sh retake_v6/scene06/bounce_check.py 9
bash retake_v6/py.sh retake_v6/scene06/inspect05.py physical 9
bash retake_v6/py.sh retake_v6/scene06/audit09.py
~~~

### I16b 再撮影用　斜面に沿う靴底の寸法

2026-12-27。[I16b](../reviews/I16b.md) では、先に水平面へ34mm刻みの型を置いてから高さを合わせたため、斜面上で左4歩目と6歩目の溝間隔が42.60mm、39.88mmまで伸びた。[slope10.py](slope10.py) は各歩の地面の傾きと進行方位から長手の単位ベクトルを作り、同じ斜面内で幅方向を直交化する。地形格子をこの座標に戻して外周、溝、欠け、荷重面の法線を配置した。全27歩の型は長さ306mm・中央幅148mm。奥18歩は細かな溝が解像できないため、同じ座標で圧密と崩れを残した。砂山の変位、凝集粒、衣装キャッシュ、竿の初接触高、両支持脚440mm四方の高さは前稿と同一。

- [接線基底と実地形の8点](../../assets/v6_retake_assets/scene06/bed10/audit10.json) は右3歩と左6歩。左4歩目の溝の平均実寸は34.051mm、左6歩目は33.955mm。9歩63区間の三次元直線距離は33.843〜34.179mm。型の溝ごとの深さと三角形補間で微差が残る。接線に沿う24mm幅の周波数測定は33.921〜33.992mm。左6歩目の1〜8溝の直線距離は237.684mm。[旧F183のカメラに再投影](../../assets/v6_retake_assets/scene06/bed10/checks10.json) した同区間は28.12→24.06px。画面上の遮蔽、影、レンズぼけはこの測定外。
- [飛砂の再計算](../../assets/v6_retake_assets/scene06/flights10/evidence.json) は発生位置・時刻・粒径・初速を保存し、初回着地10,715粒と停止時刻15,126粒に差が出た。F128の空中19,730粒、最終停止F178.06323。[初回239,340粒・再飛翔234,812粒の各127点](../../assets/v6_retake_assets/scene06/flights10/clearance.json) で許容0.00001mmを超える貫通0。[衝突時の支持点差](../../assets/v6_retake_assets/scene06/bed10/support.json) は最大0.000000007mm未満。全時刻の外形は未検証。
- Scene 6・7とも10参照。試写と次章接続は司令塔の担当。左6歩目の裾、F183とF360から次章F1への見え方、連続再生は原画で要確認。ゲーム・iOS変更なし。

未使用出力先での生成と検証。tools/previs_onecut から実行。撮影後に `inspect05.py keys 10` で旧版比較と左6歩目の拡大を作る。

~~~sh
bash retake_v6/py.sh retake_v6/scene06/slope10.py
bash retake_v6/py.sh retake_v6/scene06/reflight.py 10
bash retake_v6/py.sh retake_v6/scene06/bounce_check.py 10
bash retake_v6/py.sh retake_v6/scene06/inspect05.py physical 10
~~~
