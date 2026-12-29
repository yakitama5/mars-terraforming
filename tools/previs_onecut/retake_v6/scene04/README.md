# 第4章　月を見上げてから図面に戻る設計者

窓の月と設計者の横顔が主題。机の傷は、視線が月から手元に戻るときに初めて気づく細かさにする。横顔と手元に加えて、俯瞰へ移るときの机の反射を同じ照明で確認する。

## 撮影

現在の候補は末尾の I05g・I06f・I07b。以前の試行のコマンドは当時の実行記録。現在のスクリプトを既存のtake名で再実行せず、既存takeのコードはそのtakeのcode/で照合する。

`tools/previs_onecut` を起点に、ひとつのジョブだけが旧版とv6の排他を保持。原板はv4で接触を検査した既存の研究者v40と工房。原画は `assets/v6_retake_assets/scene04/<take>/<group>/FFFF.png` と同名JSON、ログは `<take>/studio.log`。新しい撮影は別のtake名にする。先頭が `preview` のときは試写、ほかは1280×720。露光は中央0.5、30fps。原寸の本編画角は32サンプル、手の拡大は旧検査用カメラと同じ設定。

```bash
bash retake_v6/py.sh retake_v6/scene04/walnut.py
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 walnut01 studio 5 frames:120,325,230
bash retake_v6/py.sh retake_v6/scene04/compare.py v5 walnut01 frames:120,230,325
```

`studio` の次の引数は段階。4は比較用の元の工房、5は机・室内小物を変更。6で夜の灯りと肌を調整し、7で演技と衣装、鉛筆の軌跡を加える。時刻は章内の1始まり。F368〜423はv5のカメラ関数と室内時計を使用。F424〜549は原板のK511〜636で、入口と出口の接線を再構築して確認する。F120・230・325の比較元はv5の [選択処理](../../retake_v5/master/clockwork.py) に従い、v4の `scene04/final01/frames` 原寸を直接参照。比較処理は画角、露光、サンプル数、バウンス、画像ハッシュを照合する。`compare.png` は左が前、右が後。`thumb.png` は幅240px。定量比較は `metrics.json`。輝度は表示RGBに対する重み付き和（0〜255）、hot_pixelsは170超、textureは縦方向の2階差分の絶対値の平均。影やノイズも拾うので等倍原画と併用する。

## I5　天板と小物

[木取り](walnut.py) による6枚の板目。断面の年輪に沿って導管の凹凸と晩材色を重ね、節回りに繊維を迂回させた。1.90×1.24m、1画素約0.44mm。Rに濃淡、Gにラフネス（5・50・95百分位は0.423・0.548・0.672）、Bに高さを格納。手前と紙の縁の摩耗、カップ跡、道具の周囲の92本の切り傷。深いものは [メッシュの差分](joinery.py) で実際に0.43mm刻み、細いものは導管と合わせて法線に反映。棚の模型に真鍮の名札と鋲を追加し、書籍、模型、カップ、コンパスの素材を変化させた。NVlabs nanolize の `real.md` に沿って物ごとに変化幅を付け、原典の `craft.vary` と `craft.bevel` を利用。参照ファイルは読み込み前に版を照合する。

[原画比較](../../assets/v6_retake_assets/scene04/walnut01/compare.png) と [測定](../../assets/v6_retake_assets/scene04/walnut01/metrics.json)。F120で机の反射領域の輝度95百分位は176.0→134.0、F325は208.9→146.8、F325の木目領域の縦2階差は1.19→5.45。切削は23本。撮影はF120が初回72.46秒、F230は6.61→7.82秒、F325は6.54→7.53秒。GPU MetalとOpenImageDenoiseを3枚で照合済み。画面での個々の切削の識別は未確認。

## I6　窓の月と読書灯

月を背負う薄い寒色の輪郭を髪・肩・机に残し、顔と筆先に近い紙を照らすのは緑の笠の下の電球と紙面からの反射光とする。原典の `light.md` に沿い、見える発光面と直射光源を分離。ガラスの透過、紙から顎への照り返し、窓の斜光、衣服と肌の法線を比較する。

### I05再検査とI6の撮影手順

初回I05の独立審査でF120の前縁・マグカップの縦方向の明暗が指摘された。長辺の面取りに沿い、平面上の模様からXZ面の板目に滑らかに接続。短辺はYZ面の年輪断面に切り替える。カップは頂点を結合しカスタム法線と鋭辺指定を解除、面の再計算・平滑化と2段細分を適用。`walnut01/code/` に初回の実装を保存し、以後は撮影時に `code/` と `recipe.json` に処理とSHAを残す。

```bash
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 night01 studio 6 'frames:120,230,325,110,130,190,270,290,307,350;jaw:120;side:325;point:290'
bash retake_v6/py.sh retake_v6/scene04/compare.py walnut01 walnut02 frames:120,230,325
bash retake_v6/py.sh retake_v6/scene04/edge.py
bash retake_v6/py.sh retake_v6/scene04/compare.py walnut02 night01 frames:120,230,325
bash retake_v6/py.sh retake_v6/scene04/photometry.py walnut02 night01
```

`night01` は同一ジョブの冒頭で第5段階の修正版 `walnut02` を先に撮影し、そのまま光を変更。原板設定の参照先は `night01/settings.json` で共通。別名で再現する場合は `studio 5 frames:120,230,325` と `studio 6 …` をそれぞれ実行する。`edge.png` の中段は表示RGB4倍での検査。比較画の増感は原画には適用しない。`photometry.json` は表示RGBのsRGB逆変換後の比較。シーン内部の放射輝度とは区別する。

### I05c と I06 の修正再撮影

I05bで前縁の縦縞相関は0.743→0.005、マグ胴の列平均二階差の標準偏差は2.266→0.633に改善。一方、F120の口縁は内壁側で曲線が乱れ、[再検査](../reviews/I05b.md)で差し戻し。`walnut03` で細分だけを外し、`walnut04` で旧マグの高さと直径、別の連結成分である把手を残して720pでも滑らかに見えるよう全周144分割に変更。厚さ5.5mm、口縁の丸み1.4mmは支給モデル寸法で、場面内では104/102倍。液面の中心を持ち手込みの矩形中心から器の軸心へ移す。

[初回の照明判定](../reviews/I06.md)ではF120の銀色域の表示輝度0.665が紙の0.516を超え、木の面を広く覆った。初回を `night01` に保存。次の `night02` では月の照り返しを24.08Wから0.448Wへ、広がりを92°から62°へ絞り、構えている肩と頭頂、笠とその近くの本を個別に調整。笠の下端を発光管に近い乳白の合わせガラスとして扱う。1回の撮影ジョブで `walnut03`、`walnut04`、`night02` をこの順で出力。設定の共通参照先は `night02/settings.json`。

```bash
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 night02 studio 6 'frames:120,230,325,110,130,190,270,290,307,350;jaw:120;side:325;point:290'
bash retake_v6/py.sh retake_v6/scene04/compare.py walnut02 walnut03 frames:120
bash retake_v6/py.sh retake_v6/scene04/compare.py walnut02 walnut04 frames:120,230,325
bash retake_v6/py.sh retake_v6/scene04/rim.py
bash retake_v6/py.sh retake_v6/scene04/compare.py walnut04 night02 frames:120,230,325
bash retake_v6/py.sh retake_v6/scene04/photometry.py walnut04 night02
```

### I05d と I06c の比較条件

マグの口縁を修正した後、計算尺が底を横断していたため I05c は差し戻し。原板に含まれた配置も含め F120 で再検査する。計算尺を机の長辺に沿うように −5°にし、左の取手を含むカップを天板上で +12、−39mm 移動。液面はカップの子要素。計算尺・カップ・ランプ・製図用コンパス・三角定規・本・方位磁針・図面の8群の最下点と全28組の三角形同士の離隔を [fitdesk.py](fitdesk.py) で測る。上面図は100mm方眼、平面上で重なっても実際に部材同士が交差した組だけを赤で表示。図面は原板で厚みの表現用に2.5mm高い一枚の面として扱う。

[I06b の独立審査](../reviews/I06b.md) で月側の髪と肩、ガラス内面と本の背の光が不足。人物と髪に限定した月側の2灯、骨の原型に対して位置を決めた爪・関節・肘の色差、表面反射の細かな変化、笠内面と合わせガラスの乳白層の暖かい透過、笠下から左の棚の背表紙に当たる光を調整。机の銀色の反射を含むそれ以外の照明は night02 と同一。

```bash
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 night03 studio 6 'frames:120,230,325,110,130,190,270,290,307,350;jaw:120;side:325;point:290;cuff:270,325'
bash retake_v6/py.sh retake_v6/scene04/layout.py walnut05
bash retake_v6/py.sh retake_v6/scene04/compare.py walnut04 walnut05 frames:120,230,325
bash retake_v6/py.sh retake_v6/scene04/compare.py walnut05 night03 frames:120,230,325
bash retake_v6/py.sh retake_v6/scene04/compare.py night02 night03 frames:120,230,325 revision-
bash retake_v6/py.sh retake_v6/scene04/photometry.py walnut05 night03
```

## I07　左手の支持、描線と折り返し

[実写観察](../design/README.md) の定規を押さえる手と作図中の頭部の動き、[原板の接触検証](../../retake_v4/scene04/final_gestures.md) を参照。原板の手指可動域、手根の姿勢制御、三角形ごとの衝突判定を利用。顎の高さと肘の接地は残し、左手首の曲げを軽くして、人差し指の屈曲を基節と中節に振り分ける。薬指と小指は時差をつけて曲げておき、顎が浮くタイミングに合わせてほどく。定規を押さえる左中指は人差し指とは別に荷重を抜く。接触は幾何学的な近接の計測であり、力の計算は行っていない。

鉛筆先と肩を通る軸で右上腕を送り、肘から筆先へ向かう軸で前腕をわずかに返す。長い描線の後半に首を傾け、紙から筆先が離れてから戻す。手首が大きく返るときは前腕の回転成分をそのまま巻袖へ伝えず、肘から手根までの方向に沿う補助骨に布のウェイトを移す。袖の折り返しは既存の右前腕をF325で輪切りにして80方向、26段で採寸し、対応する細分面上の重心座標を固定。Geometry Nodesで骨変形後の位置と法線を補間し、サブフレームでも同じ面に沿わせる。元々閉じている袖と素肌の内側に重なる面は、原板の規約どおり overlaps に残し、新しい折り返しの食い込みとは区別する。

### I05e　計算尺と I06d　灯りの内壁

I05dでは再配置前のマグと尺が1,019面対、尺とランプが111面対で交差。変更後は全28組で交差0、最小離隔51.73mm。[机上投影](../../assets/v6_retake_assets/scene04/walnut05/top.png)。前に出た計算尺の赤い刻線と窓の不一致、目盛りの回り込み、滑尺と端金の一体化で差し戻された。

[計算尺](slider.py) は支給品の幅42mm、固定尺長296mm、滑尺の張り出し11mmと場面内の1.1倍を維持。左右の支えの下をつなぐ端金と下唇で滑尺の通り道を確保。窓の下に幅0.45mmの朱線を置いた。計27部品を面取り後に評価し、相互の351組と机上8群の28組に分ける。[目盛り](graduation.py) はA/Bの二桁とC/Dの一桁を同一有効長250mmに割り振り、主・副の長さと太さを変えた。マップは水平上面だけに貼り、面取りは素地。刻印マップの数字はmacOS付属のTimes New Roman Boldを使用。

I06cの[原寸比較](../../assets/v6_retake_assets/scene04/night03/revision-compare.png)では前髪に冷色が戻った一方、笠の左端は平面的な白帯となり支柱とつまみまで橙色に光った。I06dは旧来の高さ・色で一つの発光面を選ぶ方法を外した。支給ランプを [断面](../../assets/v6_retake_assets/scene04/lamp_section.png) で採寸。長手u、短手v、高さhの局所座標（単位mm）で、縁を h ≈ 0.0565u + 0.0808v − 4.17 と近似し、ソケット・金具、元の電球、傘の二重壁を [法線と位置で分類](glassmap.py)。[面の分布](../../assets/v6_retake_assets/scene04/lamp_faces.png) は緑が外ガラス、黄土が内側の乳白層、茶が金属、淡黄が電球。元メッシュの凹凸と肉厚を残して外壁をIOR 1.517の透過面、体積吸収795/m、内側は球までの距離で透過と明るさを変えた被せガラスとした。支柱と台座の真鍮は非発光。棚の本へのスポットは受光対象から金具とガラスを外し、窓の細い反射に別の縦長面光源を使う。F110,120,130,190はカメラの移動による映り込みの変化を追う。肌は初回の爪マスクの誤補間を修正し、F325の白い棒に見えた鉛筆先の木には杉の木目を追加。

```bash
bash retake_v6/py.sh retake_v6/scene04/graduation.py
(cd retake_v6/scene04 && bash ../py.sh -c 'import glassmap; glassmap.survey(); glassmap.check()')
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 night04 studio 6 'frames:120,230,325,110,130,190,270,290,307,350;jaw:120;side:325;point:290;cuff:270,325'
bash retake_v6/py.sh retake_v6/scene04/layout.py walnut06
bash retake_v6/py.sh retake_v6/scene04/parts.py walnut06
bash retake_v6/py.sh retake_v6/scene04/compare.py walnut06 night04 frames:120,230,325
bash retake_v6/py.sh retake_v6/scene04/compare.py walnut06 night04 lamp:120 lamp-
bash retake_v6/py.sh retake_v6/scene04/compare.py night03 night04 'frames:110,120,130,190,230,325' revision-
bash retake_v6/py.sh retake_v6/scene04/photometry.py walnut06 night04
```

night04 の初回はスポットライトに面光源用の size を指定して撮影前に停止。最初の検査記録は first-attempt/ に保管。上記の再撮影では尺の拡大対照 rulercontrol、I05e の walnut06、I06d の night04 の順に出力。支給物の版と撮影機の設定は night04/settings.json を共用。

### I05f　重心と支持面

I05eの製図コンパスは机の上で一方の脚が5.4mm浮き、1mm以内の支持点を囲む多角形から体積重心がはみ出した。[支持面検査](seattools04.py)で机座標に直した全三角形と各群の仮原点から符号付き四面体を積算し、等密度の重心を得た。重心の真下を含む下側凸包の候補面を探し、面を貫く頂点がなくなるまで更新。最後に支持面の法線を鉛直へ回し、天板に合わせる。支持判定は下端から0.01 / 0.1 / 0.5 / 1mmの4通りで再測定。合成素材の密度差、装丁の弾性、摩擦は計算しない。図面は面だけなので、図面上面の高さが天板上2.5mmとなる原板の仕様を維持。

### I06e　金具と笠の切り分け

I06dは自己発光により黄緑が平板になり、旧電球に金属やガラスが混ざる点で差し戻し。[組み直し](opaline.py)では旧球の5,513面を除去。三重辺から突き出す独立三角形を除去し、開いた76辺をつないで塞いだ。ガラスと真鍮の境界216辺は分岐なし。ガラスの外面から乳白の内層へは頂点属性でぼかし、縁の距離と電球からの距離を使って自己発光を抑えた。吸収は852/m。軸方向に真鍮の座金と口金を旋削し、支給物の透明な電球とタングステン線を合わせ直した。

[組み立てたメッシュの正投影と断面](../../assets/v6_retake_assets/scene04/fit13/lamp_depth.png)は画素ごとに奥行きを判定。金色は内層比率50%超、緑はそれ以外のガラス、茶色は金属、薄黄は透明球とコイル。[交差](../../assets/v6_retake_assets/scene04/fit13/lamp_cross.json)の添字は0が既存の笠・支柱、1が口金、2が座金、3が電球、4がフィラメント。金具の取り付け部分は重ねてある。電球と口金、電球とフィラメント、電球と既存メッシュの交差はいずれも0。組み立て前の元ランプの重心はI05fで検査。全金具の密度を考慮した重心の再計算は含まない。

I06d以前の照度計測で注釈の枠線と文字が後から測った領域に混入したため、[測光](photometry.py)の描画を別画像に分離し、night01〜04を元PNGから再計算。photometry-original.jsonは混入のあった旧記録。

### I07　演技の再検査

[人体計測](actorprobe.py)の既存原板を読み出し、F80〜407を整数時刻で調べ、姿勢の切り替わりでは1/2、描線は1/8、接触開始・終了は最小1/32フレーム間隔を追加。1,244時刻の検査で motion01 の違反は0。v5の旧検査と照合できるのは1,220時刻。[接触の図](../../assets/v6_retake_assets/scene04/motion01/motion.png) と [数表](../../assets/v6_retake_assets/scene04/motion01/contacts.json) は極小、中央値、極大の順。F110〜130の左手首は18.42〜18.46°から12.40〜13.10°、顎と人差し指の最短距離は0.23〜0.37mm。顎と親指は0.85〜0.93mm、左肘の支持は0.47〜0.51mm。身振りの参照は[実写の記録](../design/README.md)。

F269〜307.5の393時刻で芯と紙の距離0.032〜0.037mm、定規移動0mm、左示指と中指の定規までの距離は各0.396mm、0.336mm。[筆跡材質](leadmark.py)にはF270〜307.5の1/8フレームごとに長さを入れ、接触座標と材質上の先端との距離を再計算する。紙面上の誤差は最大0.010mm。長さ158.204mm、平均126.56mm/s。筆跡は図面の既存の消失に合わせて消す。motion01は鉛筆の把持と前腕の姿勢を変えたが、机または紙から下腕までの距離は1.43〜4.06mm残る。

袖は [実断面](../../assets/v6_retake_assets/scene04/motion01/elbow.png) と [全身の接触検査](../../assets/v6_retake_assets/scene04/motion01/contacts.json) を併用。新たな折り返しと皮膚の距離は0.76〜1.00mm。独立した折り返しの自己交差は代表8時刻を検査。元の閉じたシャツ内側には重なる面が残る。F325の右側は衣服内233組・素肌側359組。組み立て後の袖と腕は手元の別角度と本編の両方で確認する。比較用の窓側からの拡大 cuff と紙越しの scribe は固定。旧作の side、jaw、point は旧検査のレンズ指定を使用。

```bash
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 gesture01 studio 7 'frames:120,230,325,110,130,190,270,290,307,350;jaw:120;side:325;point:290;cuff:270,325;scribe:270,290,307'
bash retake_v6/py.sh retake_v6/scene04/performance_review.py motion01
bash retake_v6/py.sh retake_v6/scene04/tailoring_review.py motion01
bash retake_v6/py.sh retake_v6/scene04/articulation.py motion01
```

gesture01の同一ジョブ内で、製図コンパス調整前のstandcontrol、I05fのwalnut07、I06eのnight05、I07のgesture01の順に原画と計測を出力。各撮影時のコードを各takeのcodeに保存し、recipe.jsonで入力内容を確認できる。

### I07　肩からの支持を追加した撮影候補

gesture01の撮影対象はmotion02。旧案motion01をCPU計測で比較してから鎖骨基部と芯を結ぶ軸も使い、左右の振れを抑えながら肘を下ろした。F269〜307.5の393標本で最短距離0.246〜0.551mm。1/60秒標本では、F269で袖の下の天板、F283で袖の下の図面、F286で右手側の図面が最も近い。全1,244時刻で旧作の検査基準と袖口の追加検査を通過。図面と芯は0.032〜0.037mm。F270〜307.5の芯と描線の平面上の差は最大0.00966mm。前腕を動かす長い一筆で、旧版の肘移動205.41mmから169.95mmへ減らした。左手の形と荷重のかけ替えは両案で共通。

- [近接と把持](../../assets/v6_retake_assets/scene04/motion02/contacts.json) と [支持距離の推移](../../assets/v6_retake_assets/scene04/motion02/motion.png)
- [肩・肘・手首・芯の速さ](../../assets/v6_retake_assets/scene04/motion02/articulation.png) と [左指の角度](../../assets/v6_retake_assets/scene04/motion02/articulation.json)
- [各指と顎の最近点の断面](../../assets/v6_retake_assets/scene04/motion02/jawcontact.png)。示指、親指の順で顔に近い。中指は5.6〜7.0mm浮かせ、薬指と小指はさらに曲げて離す。
- [右肘の断面](../../assets/v6_retake_assets/scene04/motion02/elbow.png) と [追加した折り返しの接合](../../assets/v6_retake_assets/scene04/motion02/overlap.json)。負は交差対数、30mmは探索上限。折り返しの根元は元の袖に被せている。13時刻で折り返しと腕・胴は交差なし。
- [室内組み立ての確認](../../assets/v6_retake_assets/scene04/fit14/assembly.json)。静止画を描かずメッシュ比較と筆跡の材質キーを確認。F367,368,423,424,549で人物が見切れている時刻には比較メッシュを要求しない。

```bash
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b assets/v4_retake_assets/scene04/hand02/animated.blend -t 2 --python-exit-code 1 -P retake_v6/scene04/contact/inspect04.py -- motion02 verify
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene04/assemblycheck.py -- fit14
for check in performance_review articulation jawcontact overlaps tailoring_review
do
  bash retake_v6/py.sh "retake_v6/scene04/${check}.py" motion02
done
```

### 原寸での照合

I05fは [本編](../../assets/v6_retake_assets/scene04/walnut07/compare.png)、[製図コンパスの拡大](../../assets/v6_retake_assets/scene04/walnut07/gauge-compare.png)、[支持位置](../../assets/v6_retake_assets/scene04/walnut07/grounded.png) を比較。奥脚が下がり、支持余裕は13.210mm。同時に三角定規7.376mm、書籍2.563mm、ランプ27.189mm。8群の28組で交差なし。厚みのある7群の下面高さ誤差は最大0.000687mm。

I06eは [I05fからの変化](../../assets/v6_retake_assets/scene04/night05/compare.png)、[I06dとの比較](../../assets/v6_retake_assets/scene04/night05/revision-compare.png)、[F110〜190の下縁](../../assets/v6_retake_assets/scene04/night05/rim.png) を確認。冠部はRGB 62/171/20から3/84/24へ。下縁は40/134/42、机の暖色域は178/90/39。笠表面の明暗、電球に近い縁の透け、丸く連続した座金の輪郭を確認。色は原画の表示RGBの平均値。

```bash
bash retake_v6/py.sh retake_v6/scene04/layout.py walnut07
bash retake_v6/py.sh retake_v6/scene04/grounded.py walnut07
bash retake_v6/py.sh retake_v6/scene04/compare.py walnut06 walnut07 frames:120,230,325
bash retake_v6/py.sh retake_v6/scene04/compare.py standcontrol walnut07 gauge:120 gauge-
bash retake_v6/py.sh retake_v6/scene04/compare.py walnut07 night05 frames:120,230,325
bash retake_v6/py.sh retake_v6/scene04/compare.py night04 night05 frames:120,230,325 revision-
bash retake_v6/py.sh retake_v6/scene04/photometry.py walnut07 night05
bash retake_v6/py.sh retake_v6/scene04/lamploupe.py night04 night05
```

## I05g・I06f・I07b

I05fでは机上群間の衝突と天板への接地を調べたが、各群の内部で離れた部品を見落とした。I06eでは拡大画の引き鎖に天井側の受けがなかった。I07は同じ形の二重輪に見える右袖、顎を点で支える示指、指の静止と急な離紙を再検討した。

### 計測と変更

- [部材の分割](islands04.py)で同じ位置の頂点をまとめ、面を共有する連結成分を分ける。[面間の実距離](seams04.py)と[重心と投影](stability.py)は0.01mm以内を接合または接触の許容差にした。内部の軸や座金など接合する金具は重ね、動く尺は隙間を確保。交差数と接続関係を分けて記録した。
- [マグの溶着と器具の軸](joint04.py)。1.200mm離れていた取手は胴に食い込ませてからブーリアン和を取り、内側に余分な面を残さない。初期の三角化では切り口で辺の重複があり、胴の長い辺を35分割し、支給形状の取手との接合部で頂点を整理した。取手付きの陶器1成分、三角形28,670、非多様体辺0、オイラー標数0、自己交差0。コーヒー上面は別成分。方位磁針もガラス・針・文字盤が筐体内部で重なる原板の構造を保持。製図コンパスの0.528mm離れたねじには軸を追加。
- [三角定規](squareseat.py)は下から上・上から下への両方向のレイキャストに、投影上の稜線の交点を加えた。0.538mm浮いた小定規を剛体のまま下の定規の面に載せ、重心の真下に支持多角形ができるまで反復。机の天板から直接支える部材と、下の定規から支える部材を区別。部材間の最短距離は0.001mm未満。支持余裕は3.81mm。
- 支給の[真鍮定規](straightedge.py)は全長455.6mmを残し、440mmのミリ目盛りと17インチの1/16目盛りを上面に刻んだ。端の摩耗、面ごとの反射の変化も加えた。鉛筆と定規の接触メッシュは変更なし。計算尺の27部品の組み付けは最大0.008mm未満の隙間で接続し、部材同士の351組で面の交差は0。
- [ランプの受け](joint04.py)は既存の鎖上端から鉛直にレイを飛ばし、笠の内面まで玉鎖と戻しばねのケースを追加した。材質別の[組み立て後の断面](../../assets/v6_retake_assets/scene04/fit23/lamp_depth.png)と[交差数](../../assets/v6_retake_assets/scene04/fit23/lamp_cross.json)で、5が追加金具。既存の鎖・笠に接続し、電球、口金、コイル、座金との交差は0。顔と手は爪床・甘皮・爪先に色と反射の違い、関節付近に赤みを足した。
- [I07bの動作](candidate.py)と[指の補正](rehearsal.py)。指骨と鉛筆の距離を支給原板の細分後の面で評価し、三本の指を少しずつ違う時刻に曲げる。描線中の軸に沿う把持点の移動は示指0.260、親指1.666、中指0.483mm。離紙後は腕・胴の親・定規・鉛筆のキーを同期して、65mmの上げを5から16.5フレームに伸ばし、F362までに原板時刻へ戻す。最初に胴の親を含めなかった試行ではF340〜355に把持が崩れた。修正後の[速度と指の屈曲](../../assets/v6_retake_assets/scene04/motion03/release.png)では離紙時の鉛直最高速度727→220mm/s、F312の高さ64.54→8.59mm。
- 左示指の指節を曲げ直して親指にも顎を預けた。さらに近接する指腹の頂点だけを頬の形に沿わせ、面を広げた。[指腹と顔の間隔](../../assets/v6_retake_assets/scene04/motion03/jawcontact.png)と[面積](../../assets/v6_retake_assets/scene04/motion03/pressure.json)。各三角形を256分割し重心標本で集計。F120に顔から0.5mm以内の示指2.83→33.86mm²、親指0→37.25mm²。近接距離に基づく面積の近似で、圧力や荷重を推定するものではない。
- 袖は[折り返しの縫い位置](contact/creases.py)を角度ごとに変え、肘の内側を縮めて袖の皺と重ねた。天板に最も近い部分の位置を保った。布の厚みと縦皺の深さを部位ごとに変え、織り目を頂点に固定。[折り返しの投影](../../assets/v6_retake_assets/scene04/motion03/profile.png)と[右肘の断面](../../assets/v6_retake_assets/scene04/motion03/elbow.png)。元の袖は閉じたメッシュで、F325の右肘に残る内部の重なりは自己294組、素肌側347組。追加の折り返しは元の袖の上に重ねる。腕と折り返しの隙間はF190〜350で0.66〜0.88mm。
- [1,610時刻の接触計測](../../assets/v6_retake_assets/scene04/motion03/contacts.json)で違反0。F268〜363直前を1/8間隔とし、接触切り替え前後は従来どおり1/32も含む。F269〜307.5の393標本で筆線と芯の投影差は最大0.00966mm、紙から芯の隙間は0.032〜0.037mm、支持点と机・図面の隙間は0.246〜0.551mm。筆跡の幅は1.05mmにした。既存の検査用視点では手が線を隠すため、別途俯瞰のtraceを用意。
- master/blocker.pyをlevel 7の本編画角F248までに組み込んだ。旧版の原画・撮影プログラムに変更なし。[組み立て試験](../../assets/v6_retake_assets/scene04/fit23/assembly.json)では5時刻で人体と追加袖を含むマスクの出力とSHAを確認。

### 実行記録

```bash
bash retake_v6/py.sh retake_v6/scene04/straightedge.py
(cd retake_v6/scene04 && bash ../py.sh -c 'from contact.creases import bind; bind()')
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene04/squareseat.py -- walnut07
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b assets/v4_retake_assets/scene04/hand02/animated.blend -t 2 --python-exit-code 1 -P retake_v6/scene04/contact/inspect04.py -- motion03 verify
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene04/pressure.py -- motion03
for check in performance_review articulation release jawcontact overlaps tailoring_review clothprofile
do
  bash retake_v6/py.sh "retake_v6/scene04/${check}.py" motion03
done
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 gesture02 studio 7 'frames:120,230,325,270,290,307;trace:290,307,325;side:325;cuff:325;jaw:120'
```

最後のジョブはhandlecontrol（取手の対照）、walnut08（I05g）、night06（I06f）、gesture02（I07b）の順。追加の検査時刻もstudio.pyに固定している。分離した本編撮影では別take名にして、段階7、framesだけを指定する。

### I07b 原寸確認と I05h・I06g の引継ぎ

[原寸の比較](../../assets/v6_retake_assets/scene04/gesture02/compare.png)と[別角度](../../assets/v6_retake_assets/scene04/gesture02/details-compare.png)を照合。11+8対でカメラ、解像度、シャッター、サンプル数、バウンス、クランプが一致。F110・120・130・190・230の前景マスクはfit23のCPU組立結果と画素単位で一致した。[筆跡の測定](../../assets/v6_retake_assets/scene04/gesture02/trace.png)では、紙面158.2mmを901点に分けて撮影後のカメラで再投影し、線を引き終えたF325で全点の明度低下が25階調を超えた。手による遮蔽のあるF290、307は82.7%、85.4%。離紙後は芯と線末端との距離を接触判定に使わない。F367以降のGPU再撮影と549コマ連続撮影は未実施。F424以降の時計は据え置き。

I05gの残件は元データの方位磁針。真鍮ケースに一体成形されていた幅76.2mmの針が赤い針と重複し、球状ガラスと盤面も212対交差した。I05hでは同じ位置・外形に合わせケースを旋削し、盤面の受け11.2mm、単一の赤銀針の軸17.1mm、ガラス載せ面23mmを設けた。fit25の四部品間に交差がなく、支持部の間隔は最大0.00477mm。I06gでは既存フィラメントの子になっている二本の導線をガラスの封止位置から金具の内側まで延長。口金と球首の隙間0.339mmに対してfit24の口金は356対交差したので、fit25では金具の内側三段の輪郭を補間し直し、0.00669mmかつ交差ゼロにした。導線は電気接続部のみ意図的に埋め込む。断面図の緑の線は導線の投影。fit23の断面で導線を表示していないのは子オブジェクトの採取漏れによるもの。

- [機構の断面](../../assets/v6_retake_assets/scene04/fit25/instrument.png)　[支持判定](../../assets/v6_retake_assets/scene04/fit25/stability.json)　[口金と導線](../../assets/v6_retake_assets/scene04/fit25/socket.json)。socketの1は口金、2は耳軸、3は球、4はフィラメント、6は導線。負の値は三角形対の交差数、正は距離mm（30で打ち切り）。
- 追加撮影は親担当。compasscontrol→walnut09→night07。計測済みのfit25に対し、新しい撮影の画面は未確認。下記は tools/previs_onecut 起点。

```bash
(cd retake_v6/scene04; set -e
bash ../py.sh compare.py night06 gesture02 'frames:110,120,130,190,230,270,290,307,312,325,350'
bash ../py.sh compare.py night06 gesture02 'jaw:120;cuff:307,325,350;side:325;trace:290,307,325' details-
bash ../py.sh compare.py gesture01 gesture02 'frames:110,120,130,190,230,270,290,307,325,350;jaw:120;cuff:325;side:325' revision-
bash ../py.sh inspect_trace.py night06 gesture02
)
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene04/assemblycheck.py -- fit25
bash retake_v6/py.sh retake_v6/scene04/stability.py fit25 motion03
bash retake_v6/py.sh retake_v6/scene04/instrument.py fit25
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 night07 studio 6 'frames:120,230,325;lamp:120;rose:120;neck:120'
bash retake_v6/py.sh retake_v6/scene04/instrument_report.py
```

### I07c　外側の二指をほどく動き、爪と指腹、折り返しの再調整

[独立審査](../reviews/I07b.md)に記載の実写で見た、定規側を止めて鉛筆側を引き、親指・示指・中指で軸を持ったまま掌側の二指が別に動く様子を参照。角度と時刻は原板のリグから求めた演出値。荷重、血流、組織の変形係数を測った値ではない。

- F307.5まで軸と定規の支持を維持。離紙に合わせ右薬指から小指へ基節、中節、末節を順に緩めながら開く。左手も示指・中指の角度を変えずに薬指と小指を少し開く。[実効角と時刻](../../assets/v6_retake_assets/scene04/motion05/easing.json)は局所Xの角度変化が0.25°を超えた標本で初動を比較。
- 右手の四指の末節を細め、示指だけ評価後の鉛筆に対する面距離に応じて指腹をならす。study31は軸と4対交差、study32でも最小距離が閾値を下回った。study33では誘導率を0.61に、補間の目標距離を0.61mmに変更。実際の最近点は頂点間の面にある。[指腹の近接面積](../../assets/v6_retake_assets/scene04/motion05/pad_area.json)は各三角形256標本で、0.25・0.50・0.75・1.00mm以内の順。爪は末節座標に固定し、爪床・遊離縁・甘皮・縦筋の境界を設けた。爪の内側は元肌の凹凸を遮断。PIPとDIPの背側に浅い皺を加えた。[緑の範囲](../../assets/v6_retake_assets/scene04/motion05/digits-small.png)は撮影用の連続マスクを三角形単位に二値化した形状検査。色、材質の見え方は撮影確認が必要。
- 右袖口を上袖の谷で折り、織り目の明度を下げた。study30ではF350で4対の自己交差が出た。折れを浅くしたDで解消。DではF325の内側の山が半月状に突き出したため、投影で特定した内層をE、Fの順に寝かせた。[同一画角の形状比較](../../assets/v6_retake_assets/scene04/motion05/cuff-delta.png)は旧版motion03と今回のmotion05。F307と325の半月を検査する。原板の上袖と腕の内部交差は残る。途中計測motion04はDの検査で、長時間計測の終了時に保存したソース控えはFに移行済みだった。最終撮影はmotion05とturnbackF.npzのみを参照する。
- 指の補正は評価後の法線、鉛筆との相対座標に依存。原板単体と書斎内のCPU組立の照合でfit33では0.00749mmの差が出た。94m地点の単精度で1 ULPが約0.00763mm。指の変形対象頂点に限り照合上限を0.010mmとした。ほかの頂点・道具・袖は0.001mmを維持。接触検査と把持の判定値は変更なし。

### I05h・I06gの撮影前確認

- fit29の方位磁針では、円盤の144角形の自動分割によって風防と盤の中央に各1枚の面積ゼロの三角形があった。中央を明示した扇に変更。短い導線の逆折れを解消し、導線とフィラメントは端面を溶接した。[変更前](../../assets/v6_retake_assets/scene04/mechanics/fit29.json)と[変更後](../../assets/v6_retake_assets/scene04/mechanics/fit40.json)を比較。磁針先端の鋭角には法線内積が負になる隣接面が2組ある。開辺、自己交差、退化、巻き方向の誤りはいずれもゼロ。
- 親担当のopaline.repair_interiorによる被せガラスの補修を維持。fit29で隣接3面すべてとの法線内積が−0.86未満で面積0.006mm²未満の内壁4面を追加補修。fit39で物体空間の法線判定だけでは丸め誤差により抽出できなかったため、fit29の同じ三つの頂点で識別する。[fit40の検算](../../assets/v6_retake_assets/scene04/fit40/liner_check.json)では4頂点だけを動かし、机座標での変位0.0254〜0.0316mm、全12隣接対の法線内積が0.995以上。支給ランプ本体のほかの非多様体辺16本、自己交差14対は維持。機構の表面検査の負数は交差対数。正数の距離は30mmで打ち切る。

### 再現手順

tools/previs_onecut起点。旧takeの上書きを避け、実撮影は親担当の排他キューで行う。下記の後半は引継ぎ用。CPU測定は描画を行わず原板の保存も行わない。

```bash
(cd retake_v6/scene04 && bash ../py.sh -c 'from contact.creases import bind; bind("turnbackF")')
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b assets/v4_retake_assets/scene04/hand02/animated.blend -t 2 --python-exit-code 1 -P retake_v6/scene04/contact/inspect04.py -- motion05 verify
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene04/assembly_tips.py -- fit41
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene04/pad_area.py -- motion05
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene04/pressure.py -- motion05
(cd retake_v6/scene04
set -e
for check in performance_review articulation release easing_review jawcontact overlaps tailoring_review clothprofile cuff_delta
do
  bash ../py.sh "$check.py" motion05
done
bash ../py.sh digits.py motion05 fit41
bash ../py.sh stability.py fit41 motion05
bash ../py.sh instrument_faces.py fit29 fit41
bash ../py.sh instrument.py fit41
bash ../py.sh liner_check.py fit41
bash ../py.sh verify_final.py motion05 fit41
)
spec=$(bash retake_v6/py.sh retake_v6/scene04/gesture_report.py spec)
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 night08 studio 6 "$spec"
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 gesture03 studio 7 "$spec"
bash retake_v6/py.sh retake_v6/scene04/gesture_report.py gesture03 night08
```

本編10枚と別角度11枚を各段階で比較。sideは実際には手の位置を追うため、各JSONのmacro欄のlocal、target、lensを使用。角度と焦点距離が同一でもカメラの平行移動量は別途macro.jsonに記録する。I07bのgesture02との比較には小物と照明修正の差も含む。

### 最終CPU検査　motion05・turnbackF・fit41

[接触と組立](../../assets/v6_retake_assets/scene04/motion05/verification.json)の1,610時刻で既定のissuesとinsideはいずれも0。[緩みの前後](../../assets/v6_retake_assets/scene04/motion05/easing.png)で右薬指と小指のPIP変化が0.25°を超えるのはF310.875と313.375。F307.5〜325の振れ幅は8.69°と11.17°。描線中の左定規は移動0mm。F198〜350の示指と鉛筆の最小間隔0.0544mm。F307で軸から0.5mm以内の示指面積は6.65→9.21mm²。袖と腕の間隔はF190〜350の標本で0.707〜0.832mm。F325では追加した袖と上袖の境界に867対の交差があり、折り返しは原型と溶接せず重ねている。

[fit41](../../assets/v6_retake_assets/scene04/fit41/assembly.json)の23時刻中、比較メッシュを保存した17時刻では原板座標との最大差が人物0.007804mm、折り返し0.000348mm、鉛筆0.000215mm、定規0.000174mm。ほか6時刻は時計・筆跡の状態を確認。F549の線の不透明度0。機構は[断面](../../assets/v6_retake_assets/scene04/fit41/instrument.png)、[内壁の差分](../../assets/v6_retake_assets/scene04/fit41/liner_check.json)、[各部の面検査](../../assets/v6_retake_assets/scene04/mechanics/fit41.json)で再確認した。原寸の見え方、露光中の接触、全編の速度と受け入れ判定は親担当の撮影と独立審査に引き継ぐ。

### I05i・I06h　方位磁針の軸受けとランプの絶縁座

旧版のコードは[前回の控え](../../assets/v6_retake_assets/scene04/before09/)と各take/codeに保持。[I05h](../reviews/I05h.md)・[I06g](../reviews/I06g.md)を受け、光源・画角を維持して形状と材質を変更。最終の描画前検査は **fit43**。以下は機構の静的検査で、強度・導電・温度・回転中の摩擦は評価していない。

- 短軸方向122°の[断面](../../assets/v6_retake_assets/scene04/fit43/seating.png)と[移動検査](../../assets/v6_retake_assets/scene04/fit43/seating.json)。支点は上端半径0.372mmのテーパ、受けは深さ0.83mmの円錐。上面中央に真鍮の膨らみを設けた。平らな頂点側の小面で最短0.00381mm。1mmずらすと面交差が起きるため、横に動かすには最低0.826mmの持ち上げが必要。中央時の風防との最短は5.904mm、持上げ後も5.116mm。
- 真鍮の筒内に磁器を置き、二つの離れたニッケル接点を立てた。電球の外壁と内壁は192分割の回転体。旧原板の軸と発光コイルを保持。両導線は各接点に1.097mm入り、端面まで0.897mm以上残る。導線から真鍮筒まで最短7.896mm。球首と磁器0.00175mm、接点間2.022mm、ガラス封止部と両接点は0.00298・0.00422mm。[距離](../../assets/v6_retake_assets/scene04/fit43/socket.json)の7は絶縁座、8・9が負側・正側の接点。符号は位置を表す。導線は球封止部と接点に意図的に埋まる。
- fit42の細い磁針軸は単精度で14三角形が潰れ、受けの接続部には球の首が食い込んだ。fit43で軸先半径と首径を調整。[機構検査](../../assets/v6_retake_assets/scene04/mechanics/fit43.json)で磁針4部品・球・導線・両接点・磁器・真鍮の筒は自己交差、開辺、面積ゼロ、巻き方向の異常が0。支給ランプ本体の自己交差14対、非多様体辺16はそのまま。
- 風防の二重反射は旧マテリアルの最低反射率16%を外し、外面と裏面でフレネル反射の比率と粗さを変更。笠は巻き縁の粗さを変え、既存の補修箇所を含め乳白層の法線と被覆を再評価。照明を消しての反射源の分離、白帯・黒点・コイルの連続性と磁針の判読性は原寸審査に引継ぎ。旧night07で判定式を再実行した際、F230の該当画素1,474、線形輝度0.57165、笠右縁の白飛び642、内壁の小領域175.0・最低144.96。

tools/previs_onecut起点の手順。撮影は親担当で直列投入済み。

```bash
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene04/assembly_tips.py -- fit43
(cd retake_v6/scene04
bash ../py.sh instrument_faces.py fit43
bash ../py.sh instrument.py fit43
bash ../py.sh stability.py fit43 motion05
bash ../py.sh liner_check.py fit43
bash ../py.sh contact_sections.py fit43
)
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 walnut10 studio 5 'frames:120,230,325;rose:120;neck:120;lamp:120'
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 night09 studio 6 'frames:120,230,325;rose:120;neck:120;lamp:120'
bash retake_v6/py.sh retake_v6/scene04/after09.py
```

### I07d　紙と芯、定規の当たり

[I07cの指摘](../reviews/I07c.md)を受け、原板の鉛筆・線・手をそのままに、定規の原点を幅方向に2.55mm動かした。時刻によって量を変える試作では押さえている間にも手に対して滑るため、全時刻を同じ机座標の並進にした。接合は段階7だけ。示指の爪は甘皮側の曲率・ぼかしと近傍の肌の凹凸だけを調整。左の二指の緩み、顎の面支持、折り返しは再び形を変える必要が明確ではないためI07cの検査済み形状を保持した。上袖と追加した布の重なりは残る。

- 以前の鉛筆対定規は探索上限2mm。motion06以降は既存の検査を変えず、別に30mmまで探索した値をguide_mm、両面の最近点をguide_xyzに記録する。上限値は下限の証拠として扱う。押さえる二指と左腕全体の当たり、離紙後の開き、保存メッシュからの独立距離も検査。
- [位置変更だけのmotion06](../../assets/v6_retake_assets/scene04/motion06/guidance.json)では芯と縁は0.0608〜0.0708mm離れた。ただし尺の縁が3.752mm厚く、紙に投影した縁がF325で筆線中央より0.775mm先、traceでは0.354mm先に達した。幅1.05mmの線が見えなくなる恐れがあり、そのままの撮影は見送った。
- motion07では同じメッシュの芯側だけを面取り。縁厚0.36mm、上面の後退幅4.34mm。定規の中心位置、全幅、全長、目盛り間隔、手と鉛筆の位置はmotion06と同じ。F325の射線を測る際は、紙面を高さ782.5mmとして縁を中心線に直交する方向に投影。負の値は中心が見える側。これは幾何的な上限であり、陰影や手の重なりを含む画素輝度ではない。
- 本番と検査原画の起動条件はready07.py。検査レポートの完成を最大240秒待ち、1,610時刻の既定検査、描線393標本の芯対尺、コード6件、メッシュ10件を照合。旧検査への自動切り替えは行わない。fit44はmotion06、fit45はmotion07の途中確認用。

tools/previs_onecut起点。撮影は親担当。履歴を残すため既存の出力名を再実行で上書きしないこと。

```bash
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b assets/v4_retake_assets/scene04/hand02/animated.blend -t 2 --python-exit-code 1 -P retake_v6/scene04/contact/inspect04.py -- motion07 blade
python3 -B retake_v6/scene04/ready07.py
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene04/assembly_tips.py -- fit46
(cd retake_v6/scene04
for check in performance_review easing_review guide_check guide_panel
do
  bash ../py.sh "$check.py" motion07
done
bash ../py.sh digits.py motion07 fit46
bash ../py.sh verify_final.py motion07 fit46
)
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 gesture04 studio 7 'frames:120,230,270,290,307,312,315,318,325,350;trace:290,307,325;side:307,312,315,318,325;cuff:307,325,350'
bash retake_v6/py.sh retake_v6/scene04/guide_check.py gesture04
```

撮影後はgesture03とgesture04の本編10対と別角度11対を照合する。trace.pngの両画像はともに線を引いた状態で、定規の位置が変わる。trace.jsonの暗化は線の有無を示す統計ではない。照明と方位磁針の変更も映り込む。

motion07の[断面比較](../../assets/v6_retake_assets/scene04/motion07/edge.png)と[測定値](../../assets/v6_retake_assets/scene04/motion07/guidance.json)を保存。全1,610時刻で指摘0、線引き393時刻は定規移動0、芯側隙間0.060797〜0.070834mm、左示指0.39577mm・中指0.33569mm。[fit46照合](../../assets/v6_retake_assets/scene04/motion07/verification.json)は23時刻のうち原板との共通17時刻で最大差が定規0.000149mm、鉛筆0.000215mm、人物0.007804mm。定規が線中心を覆う投影量はF270で+0.111mm、F290で+0.016mm、F325で−0.038mm。断面図はF290の芯を固定した模式図。実写角度での視認性と爪境界はgesture04審査待ち。

## I05j・I06i　窓台の出、丸背と巻き縁

[変更前fit47](../../assets/v6_retake_assets/scene04/fit47/room.json)では左の上段546・1644対、下段628・232対の列間貫通、さらに下段Bと窓台407対。fit48では右棚と窓上の蛇腹に41対残った。fit49は[評価済み123物体のBVH](../../assets/v6_retake_assets/scene04/fit49/room.json)、[断面](../../assets/v6_retake_assets/scene04/fit49/books.png)、[支持](../../assets/v6_retake_assets/scene04/fit49/books.json)で確認。

- preset 5以上の[bindings04.py](bindings04.py)で窓台を避けた凹形の側板と背板、机の上から立つ手前側板、奥行きを縮めた右の棚板を使用。左のA/C/B中心はY695/1020/1345mm、幅は元の89.1%。10列とも交差0。列間のY方向最小余裕8.504mm、左側板まで10.254mm、窓台まで29.015mm。棚面との差0.006〜0.010mm、底面から1mm以内の支持多角形に対する等密度重心の余裕15.309mm以上。棚と机・壁・窓の相互貫通0。名札の鋲6本は棚板に差し込んだ。建物の継ぎ目、脚と幕板、留め具・圧入部、支持面の丸め誤差もroom.jsonに記録。人物と筆記用具の時系列は別測定。旧版の窓投影は流用せずoccupied.pyで再取得する。
- 革の同一点の面積加重法線を統合し、曲率を考慮して周囲と平均。法線マップ1.45→0.18。金帯のマスクで革と艶を区別。preset 6以上では真鍮の筒を192分割して外周の稜を丸め、山の磨きと谷の酸化膜で粗さと色を変更。[筒と導線間](../../assets/v6_retake_assets/scene04/fit49/socket.json)は7.900mm。[機構検査](../../assets/v6_retake_assets/scene04/mechanics/fit49.json)で新しい筒の自己交差・巻方向の誤り・非多様体・潰れ0。支給本体の自己交差14対、非多様体16辺、巻方向の不整合17組は残る。
- [面光源の断面](../../assets/v6_retake_assets/scene04/fit49/plane.json)では直径221mmのGreen shade returnが元の笠を53三角形で横断。新しい位置では全体が光源の背後53.499mm以上に収まる。机の照り返し用の仮想面を鏡面・透過から除外。窓の縦桟光と内壁の発光は個別に無効化できる。巻き縁で透過色が深くなるよう変更。矢じりの画素を通る位置は22923・18466番の外壁、周囲3mmの面も外壁。外壁の法線のみ追加平滑化。撮影前に白帯の原因を断定しない。
- 未確認は原寸の反射・金帯・箔状の折れ・動きの中のちらつき。after10.pyの旧night09で白248以上が接写589画素、F325の左端51画素を再現。新しい原画と対照画像は親担当が撮影し比較。stripoffとmilkoffは任意。対照を追加したらafter10.pyを再実行する。

作業ディレクトリはtools/previs_onecut。fit49は保存済みで、CPU検証を再現する場合は別名で書き出す。

```bash
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene04/stackcheck.py -- repeat49
(cd retake_v6/scene04
for check in seams04 instrument instrument_faces liner_check
do
  bash ../py.sh "$check.py" fit49
done
bash ../py.sh stability.py fit49 motion07
bash ../py.sh planecheck.py
bash ../py.sh after10.py cpu
)
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 walnut11 studio 5 'frames:120,230,325;rose:120;lamp:120;neck:120'
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 night10 studio 6 'frames:120,230,325;rose:120;lamp:120;neck:120'
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 stripoff studio 6 'lamp:120;frames:325'
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 milkoff studio 6 'lamp:120;frames:325'
bash retake_v6/py.sh retake_v6/scene04/after10.py
```

## I07e　顎の中節支持と定規の退避

[repose08.py](repose08.py) は motion07 の肘の軸と支給手指の実効角を起点にする。motion07 の数値・旧原画・撮影スクリプトのスナップショットは上書きしない。

1. [腕と指の検討](handfit08.py)で左手首と示指の曲げの組合せを比較。F135〜137で中指が頬に入ったhand08aを棄却。hand08bでは離す瞬間に尺屈方向を先に戻し、中指の腹を頬から離した。示指の中節と末節の境界で顎を受ける。[輪郭と3D間隔](../../assets/v6_retake_assets/scene04/motion08/bearing.png)は同じF120のカメラでF110・120・130の各部を色分けして重ねた図。面の前後関係を描く本編とは異なる。
2. 定規に示指と中指を残し、薬指を紙へ、小指を時間差で曲げた。離紙中は指先から順に力を抜き、同時に左肘を支点に尺と前腕を同じ角度で平面内に振る。hand08bの最大15.1°を14.15°に調整。F311〜332は手元に引き、F334〜359は次の回転中に尺が線の中央を覆うのを短くし、F377までに元の持ち替えへ合流する。尺の縁高さ0.36→0.11mm、芯側から0.0255mm引いた。線自体の太さと濃度、右腕・肩・首のキーは維持。
3. [線幅](stroke08.py)は紙面へ尺を投影し、0.05mmごとに線幅1.05mmのどれだけが露出するか測る。F270はまだ線がないため最初の0.05mmの見込み値。gesture04で未撮影の角度はF350固定、比較原画のある角度は各撮影カメラを使う。尺以外の遮蔽、焦点と露光、画素上のコントラストは含まない。[手の追従](limbs08.py)は左手基点を尺のローカル座標へ戻し、motion07からの差を計測。動的な圧力・摩擦は推定しない。旧版の服内部の既知の重なりはreport.jsonのoverlaps欄で独立記録する。

CPU原板検査はtools/previs_onecutから実行済み。保存済みのmotion08を再生成する場合は出力名を変更する。比較コマンドの最後の1行は撮影後に行う。

```bash
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b assets/v4_retake_assets/scene04/hand02/animated.blend -t 2 --python-exit-code 1 -P retake_v6/scene04/contact/inspect08.py -- motion08 blade
python3 -B retake_v6/scene04/ready08.py
for check in performance_review proof08 limbs08
do
  bash retake_v6/py.sh retake_v6/scene04/"$check.py" motion08
done
bash retake_v6/py.sh retake_v6/scene04/proof08.py motion08 gesture05
```

motion08の[検査記録](../../assets/v6_retake_assets/scene04/motion08/contacts.json)は1,610時刻でissues・inside 0。線引き393時刻の尺移動0、芯と定規0.0892〜0.0993mm。[紙面近傍](../../assets/v6_retake_assets/scene04/motion08/response.png)で薬指の最低点は0.280〜0.357mm、小指1.238〜4.298mm。離紙F307.5〜325に左薬指と小指の第二関節の変化幅4.32°・5.40°。F120示指中節12.629→0.091mm、親指との開き15.814→4.775mm。[肘](../../assets/v6_retake_assets/scene04/motion08/limbs.json)は左右とも退避中の基準軸位置の差0。左手と尺の相対位置の差は最大0.052mm。F269〜307.5の頭・右肩・右肘・右手移動は64.24/62.16/165.03/168.86mm、右の支持面距離0.246〜0.660mm。

[筆跡](../../assets/v6_retake_assets/scene04/motion08/width.json)はF290で59.87%、F307で61.2%、F312で66.0%、F315・318・325・350で100%露出。F350固定カメラの退避後半で最小はF359.625の71.12%。この時点では45.70mmの区間で線中心を一時隠す。F365は100%。旧版の折り返しと爪は保持。撮影中のpreset 5/6と入力を共有するため、親担当の連絡後にのみstudio.py・acting.pyを接続する。未確認は接続後の書斎での座標一致、原寸の視認性、全区間の動画。

### I07e 接続後の確認

preset 7の[撮影](studio.py)・[演技](acting.py)をmotion08へ接続し、[起動前](ready07.py)にmotion07とmotion08の両方の原板を照合する。[署名](input08.json)は両検査記録、折り返し、31時刻の評価メッシュを含む。棚の座り、窓マスク、灯具は親担当版を維持。fit51ではF312の定規に0.001937mmの差が残った。定規を合わせるときだけ原板と同じ回転基準に戻し、処理後に復帰することで既存の0.001mm基準を維持した。

[fit52の26時刻](../../assets/v6_retake_assets/scene04/fit52/assembly.json)のうち[人物と道具を直接比較した20時刻](../../assets/v6_retake_assets/scene04/motion08/verification.json)の最大差は人物0.007812mm、袖0.000348mm、定規0.000174mm、鉛筆0.000253mm。F17/110/120/130/230の前景は既存のカメラ記録で60物体1,561,712三角形を評価し[マスク](../../assets/v6_retake_assets/scene04/fit52/mattes/)の生成を確認。F17は人物の原板比較対象外。実写角度での画質・連続性と最終マスクは撮影後の判断。

```bash
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene04/assembly08.py -- fit52
bash retake_v6/py.sh retake_v6/scene04/easing_review.py motion08
bash retake_v6/py.sh retake_v6/scene04/digits.py motion08 fit52
bash retake_v6/py.sh retake_v6/scene04/verify_final.py motion08 fit52
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 4 gesture05 studio 7 'frames:17,110,120,130,230,270,290,307,312,315,318,325,350,360,365;trace:290,307,325;side:307,312,315,318,325;cuff:307,325,350'
bash retake_v6/py.sh retake_v6/scene04/proof08.py motion08 gesture05
```

fit52のマスク5枚のSHA-256一致。被覆画素数はF17から順に0、638593、648950、655345、657493。F17は旧記録のfully_open=1.0と矛盾しない。

## 支持面、ランプのガラス、筆記の再検査

[I05k](../reviews/I05k.md)で本棚の10列すべてに重心を支える底面が確認できた。天板から浮いていた2枚の紙には、[積層紙の小口と軌道図の切り欠き](vellum.py)を付けた。[支持6面の検査](../../assets/v6_retake_assets/scene04/vellum01/check.json)で上下の隙間は0。印字・上面・UVは保存した。

[I06jの巻き縁・金具と断面](I06j.md)は笠の上下と巻き縁を一体にし、窓の反射を切った版、乳白層の発光を切った版の両方を撮影した。[対照画像の同じ位置での測光](../../assets/v6_retake_assets/scene04/fit56/afterJ.json)では、右肩の表示光を線形化した値が通常0.238、窓の細い反射なし0.219、乳白層の発光なし0.116。露光や焦点距離は同じ。

[I07e](../reviews/I07e.md)で左手と顎が改善した一方、右薬指と小指は描線中の屈伸が止まっていた。[I07fの指と袖](I07f.md)で、右小指が先に緩む動きと袖口を皺の谷へ収める形を組み合わせた。旧演技の補足撮影には gesture05R を使い、図面・ランプの版をそろえて支持点の切り替えを照合する。

### 紙と引き鎖

[I05l](../reviews/I05l.md)で、天板に重ねた紙と下絵の厚みを直した。紙の上面と鉛筆の位置は保ち、机からの浮き2.50、1.20mmを解消。6面の接触、端の断面、棚に並ぶ本を検査した。

[I06j](../reviews/I06j.md)で笠の形は改善し、プルチェーンの節が一体の鋳物に見えると指摘を受けた。[中空の真鍮の玉と軸](pullK.py)を別々に組み、[受け口と運動範囲](../../assets/v6_retake_assets/scene04/fitChain02/I06k.md)を検査した。照明へ組み込んだ後は [fitChain03 の断面](../../assets/v6_retake_assets/scene04/fitChain03/section.png)で再測定した。軸の幅は接写で7.08→2.02px、玉の最大幅は14.87→14.85px。12度傾いた状態も含めた656例に干渉なし。振り子運動の計算は含まない。統合後は [pullCheck](pullCheck.py) が撮影用の夜間照明から直接読み込む。

```sh
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene04/pullCheck.py -- fitChain03
bash retake_v6/py.sh retake_v6/scene04/pullTest.py fitChain03
mkdir -p assets/v6_retake_assets/scene04/fitChain04
cp assets/v6_retake_assets/scene04/{fitChain03,fitChain04}/assembly.npz
bash retake_v6/py.sh retake_v6/scene04/pullSection.py fitChain04
```

検査用に作った旧図の拡大断面と上下座標の誤りを直した。[修正後の断面図](../../assets/v6_retake_assets/scene04/fitChain04/section.png)と[投影値](../../assets/v6_retake_assets/scene04/fitChain04/projection.json)は03の実測と同一の形状を使っている。画像左上を原点として軸の幅はy310で7.121→2.023px、y328で7.140→2.029px。原画と鎖の接続検査への影響はない。

## I07h　窓から手元へ視線を戻す

[I07gの指摘](../reviews/I07g.md)は、手を下ろす直前まで眼球が月の方を向き、頭と肩が一体で持ち上がること。肩と頭を同じ軌道で送る制御を分けた。首が先に動き、両肩の位置が上昇の中点を通るまでの差は約0.26→2.00コマ。F110〜130には顎と示指の距離が0.059〜0.171mm、肘と支持面が0.468〜0.508mm。両腕の基点は維持した。左手は定規を支えた後、中指と母指の力が抜けるタイミングをずらした。

[1,968時刻の比較と再現手順](../../assets/v6_retake_assets/scene04/motion11/I07h.md) ／ [本画角と接写](../../assets/v6_retake_assets/scene04/gesture08/thumb.png) ／ [虹彩の投影](../../assets/v6_retake_assets/scene04/motion11/iris.json) ／ [原画を使った照合](../../assets/v6_retake_assets/scene04/motion11/gesture08-pixels.json)。

F138の手前の虹彩中心は眼裂の中央に対し右9.49px、下3.05pxへ変化。実際の接写の高輝度点でも右9.34px、下2.75pxへ動いた。高輝度点には角膜の映り込みも含まれるため、眼球の回転そのものはリグで確認する。窓と顔が重なる箇所は[手前の遮蔽と現像後の輪郭](../../assets/v6_retake_assets/scene04/gesture08/window/edges.png)でも確認する。

## I07i　顎から手を下ろし、尺を送る

[左手と前腕](motion12Film.py) を顎に触れる間と手を下ろす間に分け、左肘を支点に手を体側へ引く。比較用正面レンズでF150の顎との隙間が2.24から25.05pxに増え、F156も26.08pxを保つ。定規を送る時は示指を残して中指を浮かせ、左手首の角度変化を0.055から1.744°、示指第二関節を0.76から8.76°とした。示指と定規の隙間は0.301〜0.376mm。[検算](../../assets/v6_retake_assets/scene04/motion12/I07i.md) は1,968時刻と組み込み後の44時刻。指の実荷重やすべての露光中の接触は推定していない。

撮影後は [元の色分け](motion12Pixels.py) と [黒い背景を除く再測定](../master/chin.py) を併用。元の色分けだけではF156で手と肩が背景を回り込んでつながる。Rが18超の画素でR−Bの下限を0〜25まで5ずつ変えたところ、F150は2.24〜3.16から24.84〜25.46px、F156は一続き〜2.24から25.50〜26.40px。距離は画面上の画素の中心間隔。[測定条件と全結果](../../assets/v6_retake_assets/master_tests/chin.json)。

## I07j　指節の皮膚と爪の反射

[両手のシェーダー](nail_bed.py) は骨に対する指の長さと幅に沿って爪床と爪縁を決め、毛穴、指紋と関節の曲がりに沿う細かい筋を分けた。爪の先端の明るい遊離縁は爪全体の左示指6.32%、中指5.23%、右示指5.32%。[6時刻の組み込み](../../assets/v6_retake_assets/scene04/nail_bed02/notes.md) で人体メッシュと骨、露光・光源14灯の差は0。元の凹凸が残るかを同じ接写と [画素の色と細部](../master/hand_surface.py) で照合した。

## I07k　爪の曲面に沿う白い縁

[爪の投影検査](../../assets/v6_retake_assets/scene04/nail_bed05/notes.md) で、左親指の白い縁の重心の二階差は、F290の中央で最大1.12→0.24px。右中指の節に残る直線については [I07k](../reviews/I07k.md) で差し戻し。[陰影検査](../master/crease.py) の13地点で8px幅のG平均値の差は16.52→11.32、両外側から推定した勾配を引いた折れの絶対値は19.09→12.52階調。[F307での記録](../../assets/v6_retake_assets/master_tests/hands_gesture11/crease.json) に全地点を残した。

## I07l　変形後の中指の曲率（不採用）

F307で線に重なる辺の両側の2三角形は平滑指定で、共有点のUVと法線も一致した。面法線の開きは11.91°。右中指をリグの変形後に2段細分し、各頂点の接平面と線形補間との差を使って中節を膨らませる。末節と根元は変位をゼロに戻す。既存の接触検査は従来の動作頂点で行い、描画時にはその後段に [微細造形](nail_bed.py) を加える。

[この版のCPU検査](../../assets/v6_retake_assets/scene04/nail_bed08/finger_check.py) では描画用モディファイアを評価し、F120、150、270、290、307、325で元の111,079点がすべて同じ場所に残ること、全123,679点で材質用属性が時刻間で一致すること、14灯の設定と露光を確認した。F307の膨らみは最大0.183mm。[検査値](../../assets/v6_retake_assets/scene04/nail_bed07/compare.json) の数値は元の頂点位置と追加した面の変位。すべての追加点での道具との離隔はこの値だけでは保証できない。

追加で描画側の中指を再評価し、変位0.0002mm超の点を含む面と鉛筆・定規との三角形交差を [146時点で検査](../../assets/v6_retake_assets/scene04/nail_bed08/tools.json) した。F230〜367の各コマ、F136・150とF307・315・325の前後0.25コマの合計で、延べ1,434,967面の交差は両方とも0件。検査面の頂点から鉛筆まで最短2.576mm、定規まで36.249mm。数値は細分部分からの距離で、元の指先の握り面は含めない。

[I07lの審査で不採用](../reviews/I07l.md)。実際にレンダリングすると、細分域を再結合した時に頂点番号が入れ替わり、袖が全く違う位置の皮膚を参照して顎とペンを隠した。中指の斜め線も残った。元の各点が同じ場所に存在することだけでは袖への受け渡しの証明にならない。細分版は以後の撮影から外した。

## I07m　袖の索引を固定し、中指の中節だけ皮膚の拡散を独立させる

[皮膚の処理](nail_bed.py) は I07k の形と爪を使い、右中指の中節だけ別の皮下散乱モデルに切り替える。変形前の骨に沿う座標を残し、旧テクスチャや指以外の鏡面設定を引き継がない。根元と末節は元の肌に連続させ、指先や顎に触れる手を変えない。

[頂点順の照合](../master/cuff_lock.py) を追加。[袖の復元位置](../../assets/v6_retake_assets/scene04/nail_bed09/bindings.json) は、失敗版で2,080点中2,080点が旧位置から外れ、位置差の中央値324.644mm、最長辺962.648mm。I07mの再構成では0点、中央値0mm、最長辺14.869mm。[撮影前の確認](finger_check.py) では6時点で全身の同じ番号の頂点と照明、袖の320点を比較した。

[I07mの判定](../reviews/I07m.md) では袖と顔の復旧を確認したが、中指に平たい帯がまだ見えた。I07j以降の連続した差し戻しを受け、面や肌の調整から光源の幾何検査に切り替えた。

## I07n　指に重なる発光面の移動

[灯体と人体の検査](../../assets/v6_retake_assets/scene04/light_cone/README.md) で、紙からの返りを近似する直径650mmの面光源が、F307の右中指の線と66行すべてで1.4px以内に一致した。机の上方へ位置を移し、光軸、出力、色、時間関数を維持した。手、顔、鉛筆、定規、袖は423時点、机と紙、小物を含む面の接触はF307で確認。

[分解試験](digit_probe.py) は [変更前の照明](../../assets/v6_retake_assets/scene04/shade01/code/lighting.py) を起点に、同じ露光のまま1灯だけ消す、位置を変える、色や法線だけを表示する、影を外す等を比較した。[比較画像](../../assets/v6_retake_assets/master_tests/hands_shade01/cross.png) と [測定値](../../assets/v6_retake_assets/master_tests/hands_shade01/profiles.json) で、y310〜375の66行を縁に合わせ、左右各4px離れた位置の緑の平均値を比較。中央の段差は旧+14.15、消灯−1.97、移動後−1.77階調。元の位置で均一な拡散材にすると+19.08で、自分の影だけを除いても+19.06だった。新位置は書斎座標で（−0.270, 0.470, 1.047）m。

[I07nの独立審査](../reviews/I07n.md) は28組で合格。斜めの帯の広い部分は、±12pxで+20.03→−3.26階調、±4pxで+14.14→−1.74階調に変わった。[本番と同じ光の再撮影](../../assets/v6_retake_assets/master_tests/hands_gesture14/profiles.json) と [袖の参照番号の再検査](../../assets/v6_retake_assets/scene04/nail_bed09/bindings.json) を保存した。

### 全長の単位と紙面　I17

図面の全長は 110.54 m。363 FT 0 IN は 110.6424 m で差が 102.4 mm あった。原図を残し、`dimension.py` で同じ活字の「2」「8」を STA 2184.0 の位置から読んで 362 FT 8 IN（110.5408 m）に揃えた。印刷と反射の両方で参照を更新。drawing01 は画像参照が複数あるため描画前に停止、drawing02 で参照元と接続を確認して両方に適用。gesture14 と同じ露光で F307、318、325、350 を比較。RGB いずれかで差が 16 階調以上の画素は順に 40、47、50、93。変更領域は `scene04/drawing02/deltas.json`。

全章の原寸比較では F120、136、137、138、150、165、230、270、290、311、315 も再撮影し、合計15枚を同一設定で現像した。`scene04/drawing02/full_delta.json` に15組の差分を保存。動作の途中で旧表記を挟まない。
