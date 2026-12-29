# Scene 2　風の中の穂から投げ槍へ

[前版の構成](../../retake_v5/scene02/readme.md) と原板時計を継承。Scene 2 の F は1始まり。全724枚、接地 F541、離手 F688。F371〜705だけが撮り直し対象。前後は通し担当が **v5 の本編原画** を引き継ぐ。特に冒頭の星野は本ディレクトリの対象外。原板は読み取り専用の v4 motion01/stage.blend。v5 の踏圧、実頂点の横風、Metal・OIDN、中央露光0.5コマを共用する。

## 再現方法

起点は tools/previs_onecut。先頭のコマ指定には単一、カンマ列、連続範囲が使える。preview なら854×480 / 12 spp、final なら1280×720 / 32 spp。いずれも30 fps。最後の引数は変更を入れる番号の列で、0はv5再現、1は穂と振動、2は肌・革・毛と自然光、3は握り、4は構えと投げ。既存テイク名のまま設定・コードを変更すると拒否する。引数の @ に続けて指定したコマは握りの検査用で、主観とは別に2方向から撮影。末尾に @ だけを付けると評価メッシュ計測のみ追加する。

```sh
python3 -B retake_v6/serial.py python3 -B retake_v6/scene02/run.py oat04 526,451,541,525,527,538,536,539,540,537,542,391,522,523,524,528,529,530,535,545,383,386,388 preview 1
bash retake_v5/py.sh retake_v6/scene02/ground_check.py oat04
bash retake_v5/py.sh retake_v6/scene02/board.py oat04 383,386,388,391,451,521,522,523,524,525,526,527,528,529,530,531,532,533,534,535,536,537,538,539,540,541,542,543,544,545,546,547,548,549,550,551,552,553,554,555,556
bash retake_v5/py.sh retake_v6/scene02/pairs.py oat04 comparison 521 556
```

生成先は [v6 の scene02](../../assets/v6_retake_assets/scene02/)。各テイクの take.json に追加コードの SHA-256、settings.json に原板・v5共通コード・機器設定、frames/ に描画秒数と画像ハッシュ、terminal.json と trajectory.json に実際の終端・左右微分・軌道、foot.json に足底と草の評価頂点、wind.json に走路沿いの穂4本の根・長さ・スクリーン投影を記録する。qa/comparison.png は目次、各 comparison-FFFF.png が原寸の左右比較。レビューと監督採否を分ける。

## I1　接地より先に、遠くから振動が届く

### 旧案 oat01〜03

v5の44 mmから31.5 mmへ。主役の籾に合わせて焦点距離を固定し、風の奥行きに合わせて合焦距離だけを変える。左右に9本を追加し、同じ風を違う位相で受ける。右前足の評価底面を包む円と最近接の追加株の根は45.76 mm以上離れる。足より先に群落を縮めない。F390.75〜535.75は姿勢、レンズ、カメラXYを固定。F397、437、470、498、522、541で鉛直に衝撃を与え、押し下げと反発を減衰させる。最初の5回の実振幅は1.36、2.02、3.23、4.54、6.36 mm。範囲内の1,161標本でZ曲線の誤差は0.001 mm未満。接地F541の直後は12 mm下がる。

初回 oat01 はF541で足先が切れた。oat02は調査用モジュール名が旧版と衝突して停止。oat03は姿勢の切り替えをF535.75〜540.75の5コマに収め、F541で旧画角に戻す。別の調査モジュールで投影・材質を記録し、F541の右前足先と草を目視確認。F541までの先行倒れ0、足底ギャップ −0.0097 mm、終端左右微分の差0。

[oat03の独立審査](../reviews/I01.md) は不合格。F526の原画が全面で黒く、F536〜541の引きで背景が流れる。旧三脚はF526の鼻端骨から39.5 mm付近にある。足先の見切れだけを解消した段階では照合不足だった。原画と比較・ログを保持。

### I01b　oat04

三脚と穂の群れを右・手前へ移し、25.65 mm のまま接地まで収める。F390.75〜545.25のカメラは上下だけ動かし、風に揺れる籾から踏み込む足へF526〜541の15コマでピントを送る。F545.25から9.5コマを使って旧版の見上げと合流。再検査では F521〜556 を自動で指定リストに補い、近面中心から最寄りのマンモスの評価済み体表頂点までの距離と、画面内の体表頂点数を1/4コマ刻みで記録する。これは頂点の検査であり、全三角形の連続衝突を解いたものではない。

[oat04の独立審査](../reviews/I01b.md) は不合格。[v5と比較した36枚](../../assets/v6_retake_assets/scene02/oat04/qa/comparison-0521-0556.mp4)と[変化点の等倍比較目次](../../assets/v6_retake_assets/scene02/oat04/qa/inspect.png)。F526の黒転とF536〜541の急な引きは解消。F535.75で近面中心と評価体表頂点まで6.64 mm、F536の輝度が前後平均より37.01低い。主穂の根は足底外にあり、脚の手前で直立している。見上げはF551付近で回転と引きが重なった。F532、547、552、553での中心コマの輝度差は−0.61、+0.18、+2.03、−2.42。鼻と脚の進入、砂煙、腹側をくぐる視点の切り替わりを確認した。

### I01c の再撮影設計

三脚を動かせる範囲と主役の根の位置を分ける。足底の左手前の外周に近い実三角形3670の重心を採り、真下からのレイで再確認。三脚は21候補の実体表と近面中心との距離、32×18本の視線の遮蔽率で選ぶ。F535、536、537の各露光につき5時点で体表・上毛・下毛・足首の毛の三角形を実近面と交差判定する。見上げの回転とレンズには別の時間曲線を与える。

主穂と評価体表の三角形が交差した場合だけ、その時点から茎を押しのける。1/8コマ刻みで、風だけの場合の交差数・前回の曲げを保持した場合の交差数・追加回転・根の圧力・変形後の残存交差数を reed.json に保存する。折り曲げられた茎に復元力は与えない。F541まで根への踏圧は0、F541.5で0.55、F542で1。周囲の追加9株は接地円外で風だけ。地表4層と複製5種は引き続き v5 の足底マスクと評価頂点の検査を使う。審査用側面は本番の構図とは別の正投影。

```sh
python3 -B retake_v6/serial.py python3 -B retake_v6/scene02/run.py oat05 535,536,537,541,542,451,526,539,540,545,391,383,387,538,530,532+sun01:541,552,579,600,612,624,639,642,649,655,664,680,685,687,688,690@639,685 preview 1
bash retake_v5/py.sh retake_v6/scene02/ground_check.py oat05
bash retake_v5/py.sh retake_v6/scene02/lighting_check.py oat05
bash retake_v5/py.sh retake_v6/scene02/impact_report.py oat05
```

撮影の履歴はテイクごとに保持。過去の番号は設計変更後に同じ名前で上書きしない。I01cで計測した rail.json と reed.json は後続のI02〜04でも共通使用する。

I01c の測定結果。21候補から選んだ三脚は、F535〜537 の15標本で体表と近クリップ面の交差なし。F535/536 の体表遮蔽率13.5/24.7%、平均輝度84.36/77.37。F537は遊脚が右から入り46.51、右側の暗さは接地後まで持続する。F532/547/552/553 の輝度と前後平均との差は2.25/1.67/1.98/2.17。姿勢変化の最大はF550の6.97°、画角変化の最大はF548の6.07°。主穂にF538.5で初接触、F540に45°、根に踏圧のかかったF542で94°。計測標本で接触せずに加えた曲げ0、踏圧の先行0、接地前の倒伏0、変形後の主穂の体表交差0。足裏ギャップ −0.0097 mm、倒伏後の根からの残高77.8 mm。原寸側方6枚は qa/side.png。審査で主穂が小さく背景が強いとの指摘あり。

## nanolize の使用箇所

[固定版原典とカードの索引](../design/nanolize.md)。原典そのものの実行は [evidence.py](evidence.py) から [nanokit](../nanokit.py) で Git blob 照合後に行い、qa/nanolize.json にコミット、使用スクリプトの SHA-256 と計測値を記す。各比較の lensfilm.compare は通し担当が独立して行う。以下のカードに基づく設計と、実際の Python 実行を分ける。

- I01、I01b、I01c は camlike・lens で三脚と絞り、nature・course・compose で風、地表、足と穂の接触、motion・proof・qc で画面移動と振動を検査。原典 proofs.shift を連番の木・中央・右の3領域へ、proofs.ringdown を実カメラの240 HzのZ軌跡に適用。F397の支配成分7.83 Hz、減衰比0.207、決定係数0.918。原典の one_mode は偽で、2成分の混合と時間窓があるので単振動の固有値とは解釈しない。接地後は移動を始めるためF541は単独の推定対象外。
- I02 は real・light・sky で被写体の材質ごとの粗さと逆光、空からの補助光を調整。frame の縮小比較と原寸を併記。同じカラー変換を一度だけ使う。3領域の暗部率・白飛び率は露出差の参考。画面の領域であってマテリアルIDではない。
- I03 は figure・compose・lens と people/REVIEW・closeup・operate の指示を、親指、指先、掌と柄の連続接触と別視点撮影に適用。I04 は motion・data・frame で肘・手・柄の軌跡と足の接地を比較。原典 people.routing.route では指が読める要件を明示。px=2160 は全身が画面高に相当する場合の振り分け条件であり実測値ではない。素手の接写が原典の保証外なので本作のリグで検査。proofs.ranges は保持中の評価標本の範囲だけを検査し、非等間隔列から速度を推定しない。

```sh
bash retake_v6/py.sh retake_v6/scene02/evidence.py oat03 oat04 oat05
```

### I01c の独立審査と I01d の変更

[不合格の理由](../reviews/I01c.md) は F539 以後に鼻と左の株へ主役が重なり、F542で画外に抜けること。I01c の三脚、足裏三角形、地面の変形を維持し、根から一斉に回転する方式を廃止。F371.25 に全穂を実寸へ戻して、カメラが降りる前に大きさを決める。主穂だけ下側の茎を短くし、実の付く上側の節を伸ばし、籾を広げる。右側の4株を低く、絞りはF1.32へ開く。

- branch_lab.py は v4 の原板から体表の評価メッシュを F536〜543 の1/8コマごとに保存。branch_fit.py は5区間の曲げ角を変えて、実際に脚が茎に当たったときに限り屈曲を進める。根の踏圧は引き続き F541 より後。各候補の曲げ量、節ごとの勾配、残存交差、穂先の投影位置を記録。bend_deg は屈曲を表す制御値で、個々の節の角度は curve。穂首を遅らせる設計で、粘弾性の実測値ではない。
- 追加撮影は同じ設定で再実行し、撮影済み原画は SHA-256 検証後に再利用。F521〜556 がすべて揃うと側方6枚を追加。試写で明らかな問題が出れば本数を増やす前に別テイクへ進む。

## I02　日向の皮膚と日陰の毛

I02 は sun01。F541・552 を oat05 と、F579〜690 の14枚を v5 と比較。各16組でカメラ行列、合焦、絞り、シャッター、解像度、サンプル数が一致。[独立審査](../reviews/I02.md) は不合格。F600/624の前腕の反射が白く帯状に伸び、F639 は肘に毛が掛かる。F541の足首は表示輝度の中央値8、95百分位14。同時撮影した握りの別視点はシャッター0.5コマで手が流れたため審査用には使えない。

```sh
bash retake_v6/py.sh retake_v6/scene02/board.py sun01 541,552 oat05 close
bash retake_v6/py.sh retake_v6/scene02/board.py sun01 579,600,612,624,639,642,649,655,664,680,685,687,688,690 v5 focus
bash retake_v6/py.sh retake_v6/scene02/evidence.py sun01
```

I02b は腕の骨ウェイトに沿って衣装の毛を短くし、手首から肘の肌の色を合わせ、コート層を外して粗さを上げる。マンモスは毛根を維持して、上毛と下毛で異なるまとまりと飛び出しをつける。既存の光源と受光範囲を使い、足元に地面反射を戻す。実キット craft.curves で光源のアクションスロットを特定、craft.principled と craft.vary で柄の材質に決定的な濃淡と粗さの差を加える。I03〜04 は craft.curves で握り中の槍の位置キーを採取。各回の changes.json、ik.json に craft.py の SHA-256 を残す。

### I01d / I02b　初回の検査

branch01 に原板の位置、根からの相対体表57点、穂の頂点・面、初期6案（candidate）、圧力下の節を調整した6案（flex）を収録。初期版は initial_fit.py と initial_flex.py に退避。oat06 は根元の断面にある地中の3頂点だけ曲げに入らず、先端まで倒れた時の重心ずれ1.02 mmで実撮前に停止。第1節の負の高さまで含めて補正し oat07。F538.5、538.625、538.75 と上部への実接触3回。方位42°で根から順に63.6、52.1、27.1、17、9.7°。風を残して体表と分離。実際の形状キー適用後も57標本で体表交差0。F542で根元から高さ139.40 mm、根元の誤差0.000015 mm。F451の主穂の画面高は36.14%（籾と芒を含む頂点の0.3〜99.7百分位）、F539〜541は44.9%。露光中の遮蔽率は含まない。F539以後の軸上端は x321〜325、y205付近。F538に前脚が手前をかすめ、F541の明部が少ない。stalk.json に実頂点で測った投影を記録。連番検査はこの段階では未実施。

I02b は sun02。審査指定の領域で F541 の毛の表示輝度の中央値7.6→18.9、95百分位13.9→38.7。F600、624の10×10px前腕の平均RGBは (193,164,146)→(187,131,96)、(187,155,137)→(188,133,99)。毛根の移動を伴わず、2層計62,891束の毛の向きと厚みを変更。F639の肘に繊維の質感が一部残る。sun02/views/ の別視点は露光中も検査用のカメラを柄に追従。測定用の58 mmでは被写界深度を外し、シャッターは本番と同じ0.5。握りの向き、指の厚み、爪の見え方は主観の最終判定と分ける。

```sh
python3 -B retake_v6/serial.py /Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b assets/v4_retake_assets/scene02/motion01/stage.blend --python-exit-code 1 -P retake_v6/scene02/branch_lab.py
python3 -B retake_v6/serial.py /Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b --python-exit-code 1 -P retake_v6/scene02/branch_fit.py
python3 -B retake_v6/serial.py python3 -B retake_v6/scene02/run.py oat07 451,538,539,540,541,542,383+sun02:541,600,624,639,612,649,685@639,685 preview 1
bash retake_v6/py.sh retake_v6/scene02/board.py oat07 383,451,538,539,540,541,542 v5 gate
bash retake_v6/py.sh retake_v6/scene02/board.py oat07 451,538,539,540,541,542 oat05 angle
bash retake_v6/py.sh retake_v6/scene02/board.py sun02 541 oat07 close
bash retake_v6/py.sh retake_v6/scene02/board.py sun02 600,612,624,639,649,685 v5 focus
bash retake_v6/py.sh retake_v6/scene02/board.py sun02 600,612,624,639,649,685 sun01 reform
bash retake_v6/py.sh retake_v6/scene02/surface_report.py sun01 sun02
bash retake_v6/py.sh retake_v6/scene02/evidence.py oat07 sun02
```

環境の初期化時だけ branch_lab.py を使う。既存の branch01 は上書きしない。撮影には oat05/rail.json、branch01 の屈曲候補と体表が必要。採用する節の曲率の変更時は測定を先に行う。撮影自体の再現では既存の実測記録を読み込む。初期状態で三脚の選択を再現する場合は lens_clearance.compare の結果を同じ rail.json と照合する。

### I01d・I02bの審査後

[独立審査 I01d](../reviews/I01d.md) で F538.5〜538.75 の曲げが露光間に収まり、その後は F541 まで同じ形で、F542 では倒れた穂が画面外に消えた。I01e では同じ三脚、風、茎の節と籾を使い、根を踏む位置と倒れる方位を再探索。settle.py の12候補を branch02/rank.json に残し、足底三角形3694の方位121度を採った。接地前に根を動かさない。実際の茎との接触 F538.625 から穂先の慣性遅れを作り、根を押すのは F541 の足裏から。afterstep.py は測定したものと同じキーを原板に適用し、シャッター内の変化と地表への最短距離を再評価する。再現前に settle.py で保存した実測結果と照合する。

[独立審査 I02b](../reviews/I02b.md) で F639 の肘と毛が区別しにくく、足首は縦筋、背には硬い段が残る。I02c の probe_coat.py は肘の該当690画素をレイで調査。どのレイも衣装でなく腕のウェイトを持つ肌に当たったため pelage.py では上腕と前腕の領域を切り分けて肌の陰影を作った。毛は肩から背、足首の別々の方向場に沿わせる。sun04 は絞り・カメラが同一になるよう sun02 と同じ I01d を使う。oat08 の F539、541、542、543 と sun03 は手前の倒れた実、地表と足の見え方を I02b の光で比較する組。I02c の比較ではない。

## I03　右手首と握り

[初稿の等倍比較目次](../../assets/v6_retake_assets/scene02/grip01/qa/grip.png) と [親指側](../../assets/v6_retake_assets/scene02/grip01/qa/contact-0639-thumb.png)。[審査 I03](../reviews/I03.md) は不合格。F639 は掌を内向きにする際に手首が折れ、F685 は再び外へ向いた。柄の貫通は158標本で0だったが、指先がつながった旧形状では母指の腹で押せていなかった。

I03b の方針は [投擲実写と指導資料](../design/README.md) に従う。柄を掌の中で斜めに通す。右手の親指を示指へ対向させ、各指の巻き始めと開き始めをずらす。体幹と腕の長さは元のリグから取る。alignment.py の2関節解は手首を無理に返さず、前腕を軸方向に回して上腕の向きを先に整える。opposition.py は現在の手首の断面から先だけを既存の grip_skin の等値面計算で張り替える。指ごとの節と母指球を形にし、巻き革の実断面に沿って皮膚を押し戻す。離手で小指の先が革を横切ったため、開く時の母指と四指の境界をそれぞれの高さに変更した。manus.py は掌の位置に追従する爪と関節の折れ目を加える。

pad_check.py はF587の実メッシュで母指末節と対向する示指の腹の頂点群を決め、腕の姿勢が変わっても同じ頂点を追う。柄の座標に戻した各頂点の三角形までの距離、両接点の円周角と指先の交差を測る。母指の末節と四指の腹の指定範囲だけが指間判定の対象。皮膚全体の自己交差や圧力を保証しない。F600 と612も含む160標本のうち、最後の11コマは1/8刻み。材質とモデルの条件が一致するように同じ旧原板を照合し、本番カメラに加えて同じ方向・焦点距離で撮った柄追従の2方向と比較する。

## I04　追走と投げ

[初稿の等倍比較目次](../../assets/v6_retake_assets/scene02/cast01/qa/chase.png)、[等速の離手比較](../../assets/v6_retake_assets/scene02/cast01/qa/full-0680-0693.mp4)、[肩までの距離と速度](../../assets/v6_retake_assets/scene02/cast01/qa/motion-grip01.png)。[審査 I04](../reviews/I04.md) は不合格。F649 の寄り始めから F688 は39コマだが判読できる寄りが短い。肘と柄が同時に加速し、柄の速度が F686.125〜686.875 で8.30→7.10m/s に落ちた。F690 は振り抜く右手が先行走者と重なる。

I04b は F643〜657 で全身から肩越しへ寄り、F688 まで同じ原板時計で進む。近づき始めから45コマ、寄り終わりから31コマ。振り抜きは同じ半径で右へ15度の弧を描き、前腕を下げる。左脚の回転キーの長さがゼロに近い点で評価時刻のわずかな差が足首の位置に出ていた。block.py は支持前後の左脚の四元数だけを正規化し、股関節は元の軌跡のまま F684.375〜688 の足首のワールド座標と向きを固定した。lash.py は柄を引いた位置から離手の位置と速度に滑らかにつながる5次曲線を作り、pole_fit.py は同じ手首に届く肘の向きを比較する。手首が動き始める前から肘が常に最大限に突き出ている状態を避ける。接触を別の指標とし、物理的な圧着を推定しない。

### 検査と再現

nanolize の I01〜04 各カードは上記の手順を各修正回でも継続する。I03・I04 の回転と接触位置の計測では nanokit が検証した craft.curves から槍の実キーの始点終点を取る。evidence.py は原典 proof の範囲検査で把持中の柄との交差、ずれ、最短距離、休止からの手首角を比較する。母指と示指の個別の距離と角度、左足の1/8ごとの揺れ、柄の減速は stroke_report.py で別に判定する。

作業起点は tools/previs_onecut。GPU撮影はすべて serial.py の中で行う。過去の撮影済みテイクは上書きせず、take.json と同じ SHA-256 の保存時点のコードを参照する。次のコマンドは撮影時の設定。比較画像の再作成は各テイクの qa/ が対象。

```sh
python3 -B retake_v6/serial.py python3 -B retake_v6/scene02/run.py oat08 451,538,539,540,541,542,543,544,382,383,384,385,386,387,388,389,390,391,392,521,522,523,524,525,526,527,528,529,530,531,532,533,534,535,536,537,545,546,547,548,549,550,551,552,553,554,555,556+sun03:539,541,542,543 preview 1
python3 -B retake_v6/serial.py python3 -B retake_v6/scene02/run.py sun04 639,541,600,612,624,649,685@639,685 preview 12
python3 -B retake_v6/serial.py python3 -B retake_v6/scene02/run.py grip01 639,685,600,612,624,649,654,655,656,664,670,677,680,683,684,686,687,688,689,690@639,685 preview 123
python3 -B retake_v6/serial.py python3 -B retake_v6/scene02/run.py cast01 639,649,655,664,680,685,687,688,645,652,654,656,659,670,677,681,682,683,684,686,689,690,691,692,693@639,685 preview 1234
python3 -B retake_v6/serial.py python3 -B retake_v6/scene02/run.py grip02 639,685,600,649,655,658,664,686,688,690@639,685 preview 123
python3 -B retake_v6/serial.py python3 -B retake_v6/scene02/run.py cast02 655,658,664,685,686,687,688,689,690,691,692,645,680@685 preview 1234
bash retake_v6/py.sh retake_v6/scene02/board.py grip01 600,612,624,639,649,685 sun02 grip
bash retake_v6/py.sh retake_v6/scene02/board.py cast01 639,649,654,655,656,664,670,677,680,683,684,685,686,687,688,689,690 grip01 chase
bash retake_v6/py.sh retake_v6/scene02/grip_board.py grip01 cast01
bash retake_v6/py.sh retake_v6/scene02/casting_report.py grip01 cast01
bash retake_v6/py.sh retake_v6/scene02/stroke_report.py cast01/grip.json
bash retake_v6/py.sh retake_v6/scene02/evidence.py grip01 cast01
```

CPU幾何だけの事前計測は、原板を読み込んで wrist_lab.py、wrist_check.py、同じ wrist_check.py に `-- --whip` を渡す順。bake前の計測や pose の試行用には skin_probe.py、squeeze.py、brace_lab.py、block_lab.py、stroke_lab.py、chase_lab.py を使える。出力は wrist01/ に保存。実装の動作確認と撮影時の検品は分離する。撮影時の値は各テイクの grip.json に残る。

### I01e の計測

[11枚の降下](../../assets/v6_retake_assets/scene02/oat08/qa/descent-0382-0392.mp4)、[36枚の足の通過](../../assets/v6_retake_assets/scene02/oat08/qa/comparison-0521-0556.mp4)、[前稿との比較](../../assets/v6_retake_assets/scene02/oat08/qa/follow.png)、[接触と圧力の区別](../../assets/v6_retake_assets/scene02/oat08/qa/scope.png)。F390.75〜545.25で1237標本を取り、水平移動・回転・焦点距離は不変。上下残差は最大0.000953mm。地面に対する F541 の実足裏ギャップは−0.00972mm。風以外で触れずにたわむ株、接触前の根の押し込み、草原の先行倒れ、15標本の近面交差はすべて0。足が茎に触れた後、F539〜543の穂先が(351,135)、(224,182)、(199,194)、(129,286)、(80,394)pxへ移る。F543に茶色の前景1株が主穂に重なるが、軸と横たわった実は残る。実の地表間隔は最小10.9mm。顕著な明暗差は F536→537 の脚の進入。表示輝度の隣接平均との差はF526、532、547、552、553で−0.04、+2.72、+1.94、+1.72、+2.13。シャッター両端の全三角形を連続的に解いた結果ではない。終端と前後の左右微分はv5と一致。

### I01f　実が支えられる層

[I01eの判定](../reviews/I01e.md) は不合格。F543で主穂の地表からの高さが中央値77.8mm、軸先80.3mm。足元が暗く実だけが浮き、F543以降の戻りがない。bedding.py で茎の支持点を2箇所に分け、49本の小穂が地面に触れると穂軸まわりに回って逃げるように変更した。支えの間と浮いた枝には振幅が減る戻りを加えている。左の5株の根元と周辺に275株の短草を作り、風を別の形状キーで与えた。下草と茎の交差をF542で検出し、根から実までの空間を取り直した。縁光は F541 に従来と同じ強さで、実が倒れるに従って落とす。地表に触れる材質と落ちる影の検査は、カメラ、照明、シャッターをそろえる。

[実リグの測定](../../assets/v6_retake_assets/scene02/branch03/measured.json) は F541〜546 を1/8コマで41標本。主穂とマンモス、主穂と新しい草、新しい草とマンモスの交差は0。F543 の外周2点の高さはそれぞれ0.25mm、実は最小0.28mm、中央値16.19mm。実の各枝の最低点が0.55mmより低い場合を接触と数えると、F543に5本、F543.5で18本。軸先は F543→543.5→544.5→545 で地上11.81→18.17→9.38→11.08mm。F542〜547は全実が画面内。根の方位と足裏の三角形は I01e と同じ。支持剛性や衝撃力の推定は行っていない。

再現時は CPU 専用の rest_lab.py、bed_check.py をこの順に v4 の motion01/stage.blend で実行する。前者は branch03/support.json、後者は branch03/measured.json を出力。I03b は palm_fit.py、projection.py で投影を確認し、F687.125までは親指と示指が両側から革を押さえる形に変更した。wrist_check.py では F639 で休止から13.08°、投影では6.6°。I04b の試算は左足の移動最大0.030mm/1⁄8コマ、肩→肘→柄の最大速度がF685.875、686.25、688。F684.125以降の柄の速度は単調増加した。これは撮影前の幾何測定であり独立採否は別途記す。

```sh
python3 -B retake_v6/serial.py python3 -B retake_v6/scene02/run.py oat09 543,544,545,542,541,451,535,536,537,538,539,540+sun05:536,537,538,539,540,541,542,543,544,545 preview 1
bash retake_v6/py.sh retake_v6/scene02/receipt.py sun04 grip02 cast02 oat09 sun05
```

receipt.py は引数ごとに独立して実行可能。sun04 は sun02 対比 reform、grip02 は sun04 対比 grip、cast02 は grip02 対比 chase と v5 対比 full。oat09 は oat08 対比 bed と側面9枚、sun05 は oat09 対比 close。個別の光の変更と握りの変更を分けるため、sun04、grip02、cast02 は I01d の明るさと絞りを保持。最終合成の新規名称では I01f、I02c、I03b、I04b が各段階の指定で有効になる。追加した顔と手の投影確認は projection.py、槍と指の個別接触は stroke_report.py、投影での前腕の折れ角は wrist_report.py に切り分けた。

### 2026-12-26　I01g・I02d・I03c・I04c の撮影前検査

直前の判定は [I01f](../reviews/I01f.md)・[I02c](../reviews/I02c.md)・[I03b](../reviews/I03b.md)・[I04b](../reviews/I04b.md) ともに FAIL。以下は静的計算および Blender の評価メッシュで得た結果。新原画の見栄え、等速でのつながり、音と合わせた揺れ、720p、本番の採否は未確認。比較の構成と再現手順をここに残す。座標は Scene 2 ローカル、左上原点の854×480。出力先は [scene02](../../assets/v6_retake_assets/scene02/)。

#### I01g　小穂の幅を保ち、跳ね返りを露光に入れる

oat09 の [stalk.json](../../assets/v6_retake_assets/scene02/oat09/stalk.json) の `tip_z` は全頂点の最高点から株の原点を引いた値（m）。F543 は小穂の頂点8959が最高、根から78.699mm、その直下の地表から74.327mm。茎先は頂点282〜287の平均。根から17.691mm、その直下の地表は根より5.883mm高く、残り11.808mmが [measured.json](../../assets/v6_retake_assets/scene02/branch03/measured.json) の `tip_mm` になる。全小穂と地面の最小間隔は0.277mm。[stalk_report.py](stalk_report.py) で同じ形状キーを再計算。F542〜543の9時点で撮影時の最高点に対する差は最大0.0012mm、軸先は最大0.0022mm。[検算](../../assets/v6_retake_assets/scene02/oat09/qa/stalk-height.json)

旧形状は地表からの距離ごとに頂点を押し上げ、頂点7754と7758の間がF543.125、543.5、544.25で7.46、14.73、5.74mmに伸縮した。[lodgings.py](lodgings.py) で各小穂183頂点を一つの剛体にし、49本それぞれの付け根から回転。元の稈の屈曲と着地姿勢の回転差を補間し、[平面での最初の接触角](../design/support_plane.py) を初期区間の分割点として、起伏のある地面との距離を再計算した。軸の2つの支持は残した。穂首の戻りはF544の露光で最大になる。

- [実リグでの検査](../../assets/v6_retake_assets/scene02/branch04/measured.json) はF539〜547の1/8刻み65時点。主穂と体、主穂と下草、下草と体の三角形交差は各0。F543〜545の茎の支持点は2点とも約0.252mm、軸先の高さは11.81→24.72→13.92mm。F543のカメラに固定した軸先はy=424.28→418.66→423.36px。[指定断面](../../assets/v6_retake_assets/scene02/branch04/kernels.json) のF543以降は7.445〜7.448mm。
- [計算上の形状](../../assets/v6_retake_assets/scene02/branch04/rigid.json) では各小穂の重複を除いた計22,197辺の長さを各キーで保持。キー中間の線形補間で最小0.993倍。実リグは風も含むのでF539〜547の全標本を合わせると原型比0.946〜1.040倍。小穂と小穂の相互干渉、標本間全時刻の衝突は未保証。

#### I02d　着衣と肌、背の段をまたぐ毛

[underfur.py](underfur.py) で腕の骨ウェイトから背と肩の衣装を分離し、革の縁の膨らみを抑え、肩だけ刈った毛を戻した。マンモスの近くを通る既存毛87,713束に長さと方向の差を与え、背・腰・脚に評価後の頂点と法線を参照する26,800束を加えた。位置は Geometry Nodes で同じ体表に固定。sun04 のカメラから投射した [旧属性](../../assets/v6_retake_assets/scene02/anatomy01/layers.png) と [新属性](../../assets/v6_retake_assets/scene02/anatomy04/layers.png) を照合した。左列は両方とも sun04 の原画であり新しい光の撮影結果は含まない。

- F639の肩掛け（177,199から30×25）の腕補正は素体750画素で平均0.884、修正後は素体747画素で0.044。残り3画素は毛。腕の2領域は0.996と1.000。地肌に直接当たる画素はF541の黒帯で3,924→567、F612の背で1,115→498、F649で1,014→473。[領域ごとの記録](../../assets/v6_retake_assets/scene02/anatomy04/patches.json)
- 初稿はF536.125で新毛の2面が近面を横切った。鼻と脚の内側に相当する部分を短くした。[再検査](../../assets/v6_retake_assets/scene02/anatomy03/clear-v2.json) はF534.75〜537.25の1/8刻みとF538〜545の整数コマ、近面35mmと変更した2種類の毛の交差0。黒帯、脇の潰れ、毛の逆光やちらつきは原画の審査対象。

#### I03c・I04c　手首の継ぎ目と離手直後

[carpus.py](carpus.py) は前腕から手根の断面を楕円に近づけ、節と爪床を各指で分け、接触領域を残して爪の側を平らにした。旧衣装 [carpus03](../../assets/v6_retake_assets/scene02/carpus03/grip.json) と新衣装 [carpus02](../../assets/v6_retake_assets/scene02/carpus02/grip.json) はともに cast02 の投擲で160時点を評価。柄と肌の交差、母指先と四指の指定領域の交差は各0。F685までの母指腹と柄の最大距離は0.235mm。F685の示指との対向は177.52°、肘→手首→握りの世界角は36.68°、手首の静止姿勢からの回転は48.08°。旧 grip02 の58.58°、76.26°からの変化は投げ方による。手の造形差は cast02 との比較を優先する。

[transition.py](transition.py) で腕の2本の骨長を固定し、肘の回転と伸展を離手の前後でつないだ。[follow.py](follow.py) で左の蹴り出しと遊脚の足先を平滑化し、膝と足首を解き直した。[follow03の記録](../../assets/v6_retake_assets/scene02/follow03/qa/follow.json) でF687.875→688→688.125の肘前方が108.73→113.09→118.03mm。F689.875まで前進、内角はF689.125に157.99°で一度だけ最大。cast02に対し160時点で柄の位置差0、接触検査の交差0。F690.5→690.625→690.75の世界Y変化は−18.37→＋27.30mmから＋4.44→＋4.87mm。F689.25〜707.5は全歩で前進、1/8コマの左足先の位置の二階差分ノルム最大は51.29→3.71mm。次の接地を含めるとF708.125で23.30mmの変化が残る。足裏の実圧力は求めていない。

#### 再現

作業起点は `tools/previs_onecut`。CPU 検査は1本ずつ。各検査が既存と同名の測定JSONを出力するため、撮影中の再計算を避ける。

```sh
scene2_geometry() {
  /Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b assets/v4_retake_assets/scene02/motion01/stage.blend --python-exit-code 1 -P "retake_v6/scene02/$1.py" -- "${@:2}"
}
bash retake_v6/py.sh retake_v6/scene02/stalk_report.py
bash retake_v6/py.sh retake_v6/scene02/strain.py
bash retake_v6/py.sh retake_v6/scene02/strain.py --new
scene2_geometry panicle_lab
scene2_geometry panicle_check
bash retake_v6/py.sh retake_v6/scene02/panicle_report.py
scene2_geometry anatomy_lab
scene2_geometry anatomy_lab --new
scene2_geometry coat_lab
bash retake_v6/py.sh retake_v6/scene02/anatomy_map.py anatomy04
scene2_geometry carpus_lab --new --cast
scene2_geometry follow_lab follow03 --full
bash retake_v6/py.sh retake_v6/scene02/follow_report.py follow03
```

撮影は親の直列キューだけで行う。sun06 と sun06cast は衣装・被毛のみ。前者は sun04、後者は cast02 の動きと比較。grip03 は cast02 の衣装と投げ方を維持し、手の形を検査。真横と上の2枚をF685に追加する。追記は同じ撮影条件で原画6枚だけを追加し、`@` を省いて既存の握り検査を保持する。oat10 は oat09 と同じ光とカメラ、側面9枚も記録。cast03 は grip03 の手と衣装を維持し、振り抜きと遊脚を変更。F685・687・688・689・690・691の側面全身も出力する。新規名称で段階1234を指定すると各修正が統合される。

```sh
scene2_preview() {
  python3 -B retake_v6/serial.py python3 -B retake_v6/scene02/run.py "$1" "$2" preview "$3"
}
scene2_preview sun06 639,541,600,612,624,649,685 12
scene2_preview sun06cast 655,685,686 1234
scene2_preview grip03 639,655,685,686@639,685 1234
scene2_preview grip03 687,688,689,690,691,692 1234
scene2_preview oat10 538-545 1
scene2_preview cast03 655,658,664,680,684,685,686,687,688,689,690,691,692,693,694,695@ 1234
bash retake_v6/py.sh retake_v6/scene02/receipt.py sun06 sun06cast grip03 oat10 cast03
```

receipt.py は指定のテイクごとに比較と nanolize キットの検査を実行。I01g は形状と支持に加えて ringdown で上下動を照合。I02d〜I04c は人物の対象判定・露出と画面内のずれを検査する。cast03 の arc は cast02 比、throw は grip03 の追記がある場合の同じ手での比較。上記の撮影・撮影後の検査・独立採否は親の作業待ち。アプリ本体の変更はなく、Flutter と iOS は対象外。

### 2026-12-27　I01h 籾同士の接触、I03d 指腹と手の開き

[I01g](../reviews/I01g.md) では原型から別の小穂の籾同士が交差した。I01h は [grains.py](grains.py) で49本の小穂の各3粒を独立に扱う。初期配置から両者の籾本体の投影を分離し、移動中は前時刻のずれと小穂の向きから初期値を決め、隣の籾や地表の拘束と両立する位置まで反復する。負荷は小枝がたわんで左右に逃がす。各籾の断面を保ち、芒は同じ変位、枝は別メッシュ147本で元の節から各付け根へ接続した。特に向きの変化が大きいF541.25〜543は1/32刻み。他は1/8刻み。粒の破砕と圧力を予測するモデルにはしていない。

[branch05の検査](../../assets/v6_retake_assets/scene02/branch05/summary.json) はF536〜547の実リグ131時点。F542・543・544・545の別小穂間の中央断面辺と三角形の交差は旧版26・104・87・104組から全て0組。F544の小穂47籾2と小穂48籾1の中心は9.99mm離れた。さらに同一小穂内を含む全10,731組で籾本体の全45頂点について区間両端で共通の分離方向を確認。難しい区間は線形補間を再分割。風のみの形状は2係数の範囲の四隅で分離を確認した。収縮・拡大の共通倍率は除いた。実メッシュと地面の間隔は穂最小0.223mm、小枝3.208mm。F543以降の指定断面は7.445〜7.448mm。F543、544、545 の軸先高さは11.81、24.72、13.91mm。F543のカメラで固定投影したyは424.28、418.66、423.37px。

[評価頂点](../../assets/v6_retake_assets/scene02/branch05/actual.npz) と [三角形検査](../../assets/v6_retake_assets/scene02/branch05/measured.json) で、F538.625で直前形状を据えた場合の体との交差は39組、たわんだ後は0。主穂・追加小枝と体・短草の交差、短草と体の交差は各0。[実足底](../../assets/v6_retake_assets/scene02/branch05/foot.json) でF541までの草の先行倒れ0、F541.5では1,856本、範囲外0。体・地面・短草は標本間の全時刻、芒や小枝相互の交差、光や質感の見え方は未保証。oat10 と lens01 の原画と計測値を保持。新しい段階1では [キャッシュ](../../assets/v6_retake_assets/scene02/branch05/grains.npz) と検査時のSHA-256を照合する。

[I03c](../reviews/I03c.md) の示指の卵形の縁を [press.py](press.py) で局所平滑化し、指腹の接触域を革巻きへの放射線と表面の間隔で広げた。末節の両脇へ厚みを逃がし、母指の側縁と関節のしわを追加。旧形状では離手時の母指球が折り返したため、末節の解放に伴う母指側の移動を45.5%に抑えた。旧手と新手の [全手の自己交差](../../assets/v6_retake_assets/scene02/press04/self.json) は隣接三角形を除く手首より先でF639とF685.75〜688.25の1/8刻み22時点を検査。F687.875・688・688.125に旧手294・461・507組、新手はいずれも0。[実リグ](../../assets/v6_retake_assets/scene02/press04/grip.json) 160時点の肌と柄、指先の指定領域の交差0。F685の母指・示指は柄の断面上で174.38°、各最小距離0.233・0.234mm。示指腹で0.5mm以内は28→313頂点。nip.py は同じ指腹の三角形のうち重心が0.5mm以内または1mm以内の面積を合算する。実際の握力・圧力ではない。以下は tools/previs_onecut 起点で、前節のシェル関数を使用。各測定と撮影は別に実施する。

```sh
bash retake_v6/py.sh retake_v6/scene02/grains.py
bash retake_v6/py.sh retake_v6/scene02/grain_clear.py
scene2_geometry grain_check
bash retake_v6/py.sh retake_v6/scene02/grain_report.py
scene2_geometry contact_self --old press00
scene2_geometry contact_self press04
scene2_geometry press_lab press04
scene2_preview oat11 538-545 1
scene2_preview grip04 639,655,685,687,688@639,685 1234
bash retake_v6/py.sh retake_v6/scene02/receipt.py oat11 grip04
```

oat11 の比較元は oat10、grip04 の比較元は grip03。光・投げ方をそろえ、握りは従来の正面2方向と、F687.125・687.5・687.875・688に柄に追従する掌側を撮影する。新規統合テイクでは段階3にこの手を使い、grip04にはI04dを適用しない。撮影とnanolizeの原画判定、720p・等速確認は別途親が担当。

### I04d　上腕を引いて肩から肘、手首へつなぐ

[I04c](../reviews/I04c.md) の離手直後の肘の跳ねと、踏み込み中の短い引きに対し、[transfer.py](transfer.py) で肩の周りの腕の向きと肘の回転を拘束した。離手まで右手と柄を同じ量だけ移し、離手後は上腕の球面上をたどる肘から前腕長を使って手首を決める。cast04 だけがこの投げ方を使用。旧原画と同じ絞り・光・カメラ、手は grip04 と同じ。F680、685、687、688、689、690 に草と他の走者を検査カメラから除く固定側面を併記。cast03 は指の形も異なる。grip04 と重なる時刻を優先して投法の差を比較する。

[実リグの試算](../../assets/v6_retake_assets/scene02/transfer02/qa/transfer.json) はF680で手首の肩から後方への距離278.75→354.99mm、肘内角115.6→140.4°、上腕の投影14.4→26.9px。F685では350.04mm、138.2°、28.1px。初回の試算で手首の静止姿勢との差が90°に達したため、肘を後ろへ移してF685で53.5°に抑えた。F686.625で最大75.3°。F687.875→688.25の肘世界Zは＋28.44→−4.66mm。F687.25から689.25の1/8刻みでは全て下降。F686〜689.875は肩に対して前進。速度の最大はF685.875（肩）、F687.375（肘）、F688（手首）。F684.25〜688の柄の速度増分は最小＋0.079m/s。160時点で肌と柄および母指先と四指の指定領域の交差0、離手までの保持位置のずれ最大0.0043mm。手と顔・衣装の相互干渉、固定側面の見え方、投げの力や圧力、720pでの等速再生は未検査。

```sh
scene2_geometry transfer_lab transfer02 --full
bash retake_v6/py.sh retake_v6/scene02/transfer_report.py transfer02
scene2_preview cast04 655,664,672,680,684,685,686,687,688,689,690,691,692,693,694,695@ 1234
bash retake_v6/py.sh retake_v6/scene02/transfer_report.py cast04
bash retake_v6/py.sh retake_v6/scene02/board.py cast04 655,664,680,684,685,686,687,688,689,690,691,692,693,694,695 cast03 reach
bash retake_v6/py.sh retake_v6/scene02/board.py cast04 655,685,687,688 grip04 release
bash retake_v6/py.sh retake_v6/scene02/pairs.py cast04 reach 684 695
bash retake_v6/py.sh retake_v6/scene02/receipt.py cast04
```

## I01i　穂軸から芒までの接触

oat12 は oat11 と同じ光、三脚、足音の拍、地面、F541の足底を使う。[主穂](stem_model.py) は49小穂の分岐、147本の支持枝と147粒、147本の芒を同じ座標系で設計し直した。以前の丸い籾は指定断面を7.45から4.73mmに絞った。節35より上は一緒に風に流れ、接地時は穂首と芒先がそれぞれ回る。地表付近の草は [110株の元の位置](../../assets/v6_retake_assets/scene02/branch06/locations.json) を控え、Steppe 0 の19,200株から穂と干渉した株だけを初期配置から植え直した。荷重の内外を各55株に分けて圧力を再計算している。周囲の9穂の形状は旧版のまま。

[実リグの検査](../../assets/v6_retake_assets/scene02/branch06/summary.json) で旧稿のF538〜545の芒の縦5辺対ほかの籾72三角形の交差を8、8、9、8、11、33、32、38組と再現し、新稿は8コマとも0組。支持枝の最大変動幅は11.45から0.0052mmに下がった。F543に接触前の2倍を超えた10本も0本。F536〜547の182時点において、[評価メッシュ](../../assets/v6_retake_assets/scene02/branch06/actual.npz) を稈47節・枝49・支持枝147・籾147・芒147のカプセルで覆い、接合部を除く143,362組について区間両端を同じ平面で分離できることを調べた。最小余裕0.285mm。両端間の頂点線形補間に適用できる。証明の分類0〜4はこの順。1mm以上の余裕は一律1と記録した。風のみの場合も揺れ幅の四隅と稈の節順を確認した。

[接触の前後](../../assets/v6_retake_assets/scene02/branch06/measured.json) は風のみのF538.551636の形を据えるとF538.551697で4面が接触。変形後は0面。連続する2時点の最大変位0.0213mm。Blenderの近接キー丸めを含めて1/16384コマ単位で標本化した。体、短草パッチと主穂・支持枝は182時点、[周辺9穂とSteppe四層](../../assets/v6_retake_assets/scene02/branch06/neighbors.json) は125時点で主穂との交差0。芒を含む穂の最小床間隔0.288mm、支持枝4.675mm。地中の根を除きF543の稈支持2点は0.439、0.479mm。F543〜545の軸先は地上10.34→23.23→13.57mm、F543の固定投影でy=424.91→419.32→423.49px。[実足底](../../assets/v6_retake_assets/scene02/branch06/foot.json) の指定三角形中心と根の水平差0、F541の足裏と地面の差−0.0097mm。F541まで先行0%、F541.5以降1,856本、範囲外0。体・草・地面との非貫通を標本間の任意時刻や別の植生ノードにまで保証していない。実写らしさ、旧稿との画の差、MB、全編、音は撮影後の審査項目。

既存記録は `tools/previs_onecut` で次のコマンドから再検算できる。

```sh
bash retake_v6/py.sh retake_v6/scene02/stem_report.py --verify
```

キャッシュを作り直す場合は撮影中を避け、上の scene2_geometry と scene2_preview 関数を使う。branch05/grains.npz の稈の節運動と同版の actual.npz を比較元とする。最初の2回は干渉株の同定、次の2回は植え直した評価。撮影は親の直列キューからだけ行う。

```sh
bash retake_v6/py.sh retake_v6/scene02/stem_model.py
(cd retake_v6/scene02 && bash ../py.sh -c 'import stem_model as s;s.cache()')
scene2_geometry stem_check --identify
scene2_geometry stem_neighbors --identify
scene2_geometry stem_check
scene2_geometry stem_neighbors
bash retake_v6/py.sh retake_v6/scene02/stem_report.py
scene2_preview oat12 451,538,539,540,541,542,543,544,545 1
bash retake_v6/py.sh retake_v6/scene02/board.py oat12 538,539,540,541,542,543,544,545 oat11 joints
```

## 気流、腕、握りの再検査

- [風に煽られる穂](gust.md)を撮影した[I01j](../reviews/I01j.md)では、軸と籾を分けて揺らすことで横移動が12.50から34.83 pxに戻った。踏まれた直後の茎には角が残った。[節ごとの曲率を分散する版](bow_model.py)の[形状検査](../../assets/v6_retake_assets/scene02/branch08/readme.md)では、F544の最大曲率が28.53から9.91/m。最初の接触はF538.551697、接触前に倒れる草は0。
- [I02g](../reviews/I02g.md)で旧リグと新リグの見え方を切り分けた。[肌の三角形の追跡](../../assets/v6_retake_assets/scene02/reach08/README.md)によると、旧画角のF639の突起は手前の前腕の奥に出た上腕。投擲を統合したリグでは屈曲の最大値が95.57°になり、同じ突起は確認できなかった。旧姿勢専用の補正は採用しない。腰を追う反射板は投げ手だけを照らし過ぎたため、走路に沿って固定した草地からの反射に替える。
- [I03f](../reviews/I03f.md)で指だけを滑らかにした版の離手を調べた。手首の位置を直しても、柄から離れた瞬間の相対速度が急変する。[I04e](../reviews/I04e.md)の肘の外回しと仰角変化は[肩・肘・穂先の計測](../../assets/v6_retake_assets/scene02/coil02/summary.json)を別に記録した。投擲を判定する際は握っている時刻に加え、離れた先の手の減速も調べる。

## 投擲の速さと指

[木槍の実写と関節位置](../design/arm-speed.md)を照合した。握り中心の速度は18.26 m/s。投げ出した時刻を変えず、手の急な減速と肘の遅れを別々に追った。競技のやり投げと狩猟用の木槍では質量・距離・狙いが異なる。計測値を実際の人体に掛かる荷重とはみなさない。

- [離手前後の401標本](../../assets/v6_retake_assets/scene02/whip04/trials.md)でF688とF688.125の相対速度の接線差がそれぞれ3.598→0.049、3.051→0.024m/sに縮小。回転は肘の軌道と姿勢を分け、骨長を保って補間した。
- [指と柄の実面](../../assets/v6_retake_assets/scene02/press10/README.md)の204時点は貫通なし。示指、親指、掌の順で離れた。同じ0.5mmの距離で比較した。
- [右鎖骨からの補正](../../assets/v6_retake_assets/scene02/extend15/README.md)では、肘の速度ピークを手首より17.7ms前から35.9ms前へ移した。握り中心と飛翔は共通。振り抜いた後の肘の内側の重なりと、毛皮を含む別素材との交差は独立に調べる。

## 前後のコマと横から見た姿勢の再検査

- [I01lの葉](../reviews/I01l.md)では、奥の穂先の浮きは消えたが、中央と端で同じ距離の葉の見えが分かれた。[I01mの全面処理](meadow.py)では画角で葉を選ばず、株の位置に応じて5万9,230枚へ厚みと乾きの分布を付けた。[同じ距離に合焦する場所の比較](../../assets/v6_retake_assets/scene02/meadow01/README.md)を残した。
- [I02hの指摘](../reviews/I02h.md)を受けた[捕捉した脚と腰革](mane.py)では、7,662本の毛を耳へ足し、反転する微小面から独立した近傍面で毛の向きを決めた。先行者の右腿の元キーは回転量の表現に使う四元数の長さが区間の両端で極端に違った。遊脚期だけで補間を改め、F656.208付近の1/1024コマの差が1.488→0.022pxになった。[腰革を含む交差検査](../../assets/v6_retake_assets/scene02/mane01/combined.json)は変更箇所と原板からの重なりを分けて読む。
- [I03g](../reviews/I03g.md)で加速中に指の挟みが抜けると判定された。次の[細分検査](../../assets/v6_retake_assets/scene02/pinch02/README.md)ではF688の親指と示指の対向角が172.57°。掌、示指、親指がF688.0039、688.0195、688.0273の順に離れた。上の press10 の値は旧案。
- [I04fの指摘](../reviews/I04f.md)で肘と手首の位置関係に加えて、踏み込みと胴の前進を再設計。[前脚と骨盤](brace.py)で左足先を固定したまま、離手時に左すねが前に傾く角度を48.2→20.2°に減らす。伸ばし切る前に飛び出す槍の姿勢、速度と接触を、側面と本画角で照合する。

撮り直し時は1回に1プロセス。[比較生成](receipt.py)は以下のとおり。

```sh
bash retake_v6/py.sh retake_v6/scene02/receipt.py oat16
bash retake_v6/py.sh retake_v6/scene02/meadow_report.py oat16
bash retake_v6/py.sh retake_v6/scene02/receipt.py cast07
```

## 走者と耳、槍を送り出す腕

- [腰革と耳の比較](../../assets/v6_retake_assets/scene02/mane02/README.md)。前回の逆光で耳の縁が連続した明るい帯に見えた。耳の産毛7,662本のうち251本を長さとたなびきの違う4房にまとめ、足首の内側は長く横向きに伸びた毛を下へ寝かせた。先を走る狩人は右腿が上がると革の先だけが押し返される。旧版との差はF657の先端で最大20.82mm。171時点で交差や面の反転は増えていない。
- [指の爪](../../assets/v6_retake_assets/scene02/pinch06/README.md)は、皮膚と同じ変形では開くときに約50%伸びていた。四指の爪床を末節とともに回転する剛体に変更。[投げる腕と合わせた実測](../../assets/v6_retake_assets/scene02/pinch10/README.md)で示指中央の231面は81.9850〜81.9875mm²。F688の近接面積は示指29.21mm²、母指43.21mm²。柄との接触を失う順は掌、示指、母指。F687.8125〜689.125を1/256コマ間隔で確認し、柄への再接触は0。
- [離手時の手首](../../assets/v6_retake_assets/scene02/extend34/README.md)では、手と柄を投げ手の胴に対し前へ出す。飛行中の槍は元の世界座標のまま。手首は肘の52.78mm後ろから54.24mm前へ出た。手首の速さが最大になるのはF688。減速は前回より強いので、接写と引きで振り抜きを検査する。競技の実写から同じ計測点と時間幅の加速度は得られていない。
- [左手首と左前腕の境界](../../assets/v6_retake_assets/scene02/extend35/README.md)では、肘をならす処理が手首の折り返しまで及んでいた。前腕の1頂点で作用を元の1%に抑えた。[469時点の検査](../../assets/v6_retake_assets/scene02/extend38/test.json)で、変更頂点に隣接する面と身体の交線は0。

### 耳に当たる逆光と離手した指

[耳の毛の再配置](../../assets/v6_retake_assets/scene02/mane03/README.md) は 8か所に4〜11本、計59本。爪に見える3本の長い輪郭をなくすため、鉛直方向へ寝かせ、根元の密度と毛束の長さを変えた。足首と腰革の処理は維持する。

指の変形は [末節と付け根の比較](../../assets/v6_retake_assets/scene02/pinch17/README.md) で組み直し、[新しい振り抜き](../../assets/v6_retake_assets/scene02/extend50/README.md) と [統合して手と柄を再計測](../../assets/v6_retake_assets/scene02/pinch18/README.md)。左足、頭、離手以前の柄、飛行中の槍の軌道は維持した。肩と肘と手首が速さの頂点に達するのは順にF686、686.828、688。F688で面積重心の対向角168.20°、最近接部は172.58°。F689の同じ指腹の面積比は示指3.31→1.007、中指3.38→1.008。手の甲まで含む広い範囲には変形が残る。

[内角の別計算](../master/swing_test.py) はF687.5〜691の1/8コマ幅で折り返し17.77→0°。1/98秒幅の伸展角速度は4,286→3,372°/秒。実写から検証できるのは持ち方と順序・シルエットで、石器時代の木槍の正確な上限値は分からない。衣装や重複した見えない面と、露出している腕の交差は区別して記録した。

### 指の背と振り抜き直後の腕を別々に確認

- [掌の修正](../../assets/v6_retake_assets/scene02/pinch23/README.md) は指全体の断面と関節のひだを組み直した。F689で柄に面する皮膚に沿った長さの最大倍率は示指が2.62→1.73、中指が2.67→1.77。末節だけを固めた前版より末節の面積変化は増えた。柄や指同士の交差、再接触は検査した297時点で0件。
- [背側の確認](../../assets/v6_retake_assets/scene02/pinch24/README.md) はF689で元の面積の1/2.25未満になった469面の可視性を検査。各画角21,105本の視線と64×64の副画素で、この面は手の奥に隠れていた。肌の圧縮自体は残っている。
- [投げ腕の修正](../../assets/v6_retake_assets/scene02/extend52/README.md) は手が前へ出てから下を向き始める順序に合わせて、肘の曲げ面の折り返しを抑えた。F689の露光内は60.96→3.89°。手の角速度最大は3,598→2,792°/秒。1/64コマで測る肘加速度は857→1,034m/s²と増加しており、側面と等速映像で折れを点検する。

### 指の幅と爪の外縁

- [爪の溝の形状比較](../../assets/v6_retake_assets/scene02/pinch26/README.md) では、爪側の削れが急な初案と、幅を広げて皮膚へつないだ案を比較。[採用した輪郭](../../assets/v6_retake_assets/scene02/pinch26/soft/README.md) では297時点で隣り合う面の最大角が71.07→18.50°。槍の支持と開放時刻は変わらない。[I03l](../reviews/I03l.md) の判定は、爪と二重の皺が揃いすぎて不合格。
- [指ごとに直した表面](../../assets/v6_retake_assets/scene02/pinch27/README.md) は、爪の縁をわずかに欠き、根元と肌の境界、反射、関節ごとの枝線に違いを付ける。[材質の展開図](../../assets/v6_retake_assets/scene02/pinch27/chart.png) と撮影を区別した。169,321点の静止位置、49個の形状キー、動作曲線は変更前後で一致。

### 爪を横切る縞と示指の節

- [皮膚の擦れ](../../assets/v6_retake_assets/scene02/pinch28/README.md)で、曲げた側と伸ばした側の肌理を分けた。[I03n](../reviews/I03n.md) は四指に同じ弧が残り、差し戻し。
- [腱と腹の外形](../../assets/v6_retake_assets/scene02/pinch29/README.md)では2,966点の位置を変え、示指と中指で節の高さをずらした。[I03o](../reviews/I03o.md) は爪の半月の繰り返しと縦の筋、示指の白い平面で差し戻し。
- [根元の反射と指側面の断面](../../assets/v6_retake_assets/scene02/pinch30/README.md)で、母指以外は半月を狭め、縦筋を爪の中央付近に限った。示指は上の隆起と手前の谷を作り直した。指腹の接触面積の差は297時点で最大1.14×10⁻¹³mm²。柄への食い込みと指同士の交差は0件。形状からの明度予測とは別に、撮影画像でも判定する。

### 投擲後に草原が遠ざかる区間

F706で遠景に戻したときだけ毛と革の照りが変わった。F706〜721も新しい光で撮影し、[同じ時刻で照明をつなぐ処理](../master/grass_exit.py) を入れた。各コマで原板時刻、カメラ行列、画角、焦点、レンズシフトを照合し、5次の補間で線形光の寄与を移す。F706は新しい光が100%、F714は50%、F722で以前の光が100%。離手や槍の飛翔の速さは変えない。

### 再び爪床の反射と掌の形を分ける

[I03p](../reviews/I03p.md) は爪板が平らになり、示指の赤みが浮いたため差し戻し。[次の試行](../../assets/v6_retake_assets/scene02/pinch31/README.md) では、中・薬指の基節を異なる角度で造形し、示指の赤い斑は色相の変化を伴わない陰に置き換えた。爪の凸面に沿って視線で反射が変わる。[掌の折れ目の露光中央の投影](../../assets/v6_retake_assets/scene02/pinch31/palm_plot.png) の赤は位置表示。F687.125からF688で主線・枝の重心は(420,368)から(423,400)へ移る。F688の対向は165.08度。接触検査の297時点では、柄との交差・手指同士の交差は0、両指が離れるのはF688.027344。

[I03q](../reviews/I03q.md) は掌の陰が太く、二本の爪の照りが点状に揃ったため差し戻し。[爪の周囲の景色と掌の谷の修正](../../assets/v6_retake_assets/scene02/pinch32/README.md) は、反射する景色の方向と爪ごとの曲率を使い、小指で幅15画素の片側に明るさの勾配を付けた。掌の谷を先に向かって狭め、照り返しを片側に加えた。F687.125の手のひらの[投影図](../../assets/v6_retake_assets/scene02/pinch32/palm_plot.png)で主線の位置を照合。297時点の接触の検査を再実行した。

[I03r](../reviews/I03r.md) で薄くなった中指と薬指の反射は[実測した照りから補正](../../assets/v6_retake_assets/scene02/pinch33/README.md) した。幅方向の明度分布と掌の折れの比較は[測定結果](../../assets/v6_retake_assets/master_tests/gloss/grip15.json)を参照。[I03s](../reviews/I03s.md) では爪と掌は改善したが、柄の下の四指に同じ曲がり方が残った。

[骨頭と手背の重なり](../../assets/v6_retake_assets/scene02/pinch34/README.md)ではF685の切っ先側から見た面を柄の座標に戻し、骨頭の中心を示指から8.5、16.2、11.6、20.8mmの位置に分けて造形。指腹の面、掌の線と爪の領域を保護した。

### 174枚の移植葉と足元

[空の筋の調査](../../assets/v6_retake_assets/scene02/sky_line/findings.md)で、草原を高さ方向に0.001倍に縮めたF1の座標で植え替えていたことを特定。地形の高低差を移植先に加えるとき、Zの差が1,000倍になり、122枚は浮き、52枚は地中に埋まっていた。[修正](bow_rig.py) では3工程とも、測定に用いたF541の実寸の座標系を評価し、植え直した後で元の時刻と端数を復元する。

[撮り直した12組](../../assets/v6_retake_assets/scene02/rootplate01/planting.json)は1280×720、中央露光0.5。174枚の根元は地表下13.060〜14.915mm。空に抜けるはずの2,744本の視線と移植葉の交差は74→0。[表示状態の506時点](../../assets/v6_retake_assets/scene02/sky_line/smoke/evaluated.json)で主穂・枝との交差は0、F541までの押圧は0。非表示の葉から得た初回の時刻列は無効で、根の静止座標だけを利用した。

F541の地表接触に先立ち、上に伸びる草に足が入る。移植したうち踏圧対象は63枚で、[最初に測定した接触](../../assets/v6_retake_assets/scene02/sky_line/first.json)は体表F537.375、足底F537.625。F539.625は三角面の交差250組。踏圧用の形状キーで草を倒す方式のため足と葉の内部の重なりは残る。[可視性の検査](../../assets/v6_retake_assets/scene02/sky_line/visibility.json)では、F540.5までは足に隠れ、F541では184組のうち5組が可視候補。撮影原画の該当位置も照合する。

[I03t](../reviews/I03t.md) の示指の根元と薬指の皺を[輪郭の修正](../../assets/v6_retake_assets/scene02/pinch35/README.md)で調整。F685で示指の外縁を4.47画素内側に戻し、掌と爪は維持した。[I03u](../reviews/I03u.md) では示指の白浮きと、節間を横切る粗い繊維の反射が残った。

[繊維の範囲](../../assets/v6_retake_assets/scene02/pinch36/README.md) を骨頭全体から短い折れ目と縁だけに変更。節間は元の肌と同じ毛穴に戻し、白い照り返しに代えて側面の曲率で光を変えた。603ノードに無効リンクなし。繊維の凹凸と粗さを与える範囲は10,949→505頂点、面重心22,029→1,116点。49個の形状キーと動作曲線を再照合した。
