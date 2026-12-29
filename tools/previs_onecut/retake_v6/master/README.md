# 原画から試写室まで

[全体](../README.md) ／ [改善台帳](../reviews/README.md) ／ [実写と物理量](../design/README.md) ／ [審査項目](gates.py)

## 監督再試写で採用する上映時計

初回の試写と撮影は120秒。[監督試写後の仕上げ](../director/README.md)では発射台の構えを144コマ詰め、旋回中の点火と上昇を連続させた。上映は115.200秒。[新しい現像](../director/show.py)は初回の3600枚を残し、再撮影の審査に合格した部分と共用する原画を上映順に3456枚揃える。第2章から第3章に渡す斜面の風、煙幕の光と機体、月面とバイザーの新しい撮影元も[境界の照合](../director/boundaries.py)で検査する。

音は[新しいミックス](../rescore/README.md)を使う。両版の [MP4 のパケット](../director/dub.py)に加え、[復号した全画素](decoded_match.py)を本番検査の各コマと照合する。試写室は[組み立て](room.py)、[再生検査](room_test.cjs)、[一式の配布検査](parcel.py)に分けた。以下の記録で120秒の範囲やフレーム番号を使う項目は初回の制作過程に対応する。

## 監督修正後の検証方法

納品映像の再検査は tools/previs_onecut から実行する。元の採用原画と照合記録を保管している制作機用で、比較用 ZIP の展開先には不要。無音版は [Cの合格原画](../../assets/v6_retake_assets/C/01/show/order.json) を使い、音声入りはその映像とAACを無再圧縮で合成した。新しい審査に関する資料は[初回版との比較](../reviews/highlights.md)と[測定記録](../reviews/verification.md)へ。

```sh
bash retake_v6/py.sh retake_v6/master/av_grid.py
bash retake_v6/py.sh retake_v6/master/timed_av.py 1 1 check
bash retake_v6/py.sh retake_v6/rescore/mono_check.py assets/v6_retake_assets/master/Dear_Mars_720p30_mb_v6_sfx.mp4
python3 -B ../../.agents/skills/sfx-pipeline/scripts/sfx_cli.py audit --cache-dir assets/v6_retake_assets/rescore/sfx_cache
```

[等速検査](timed_av.py)は C と D の審査番号を受け取る。初回に `run` を使って映像と音声を一緒に実時間の入力速度で処理し、以後は `check` で既存の[出力記録](../../assets/v6_retake_assets/master_tests/timed_av.framehash)を検証する。映像の1コマは音声1,600標本分。先頭PTSと継続時間、再生順、画素のハッシュと音声の標本を照合。ffmpegは最初に読み込み分の余裕を持つため、処理所要時間と作品の尺は異なる。画面・音響装置での同時視聴とは分けている。

[素材の自動検出](../reviews/final-qc.md) は音入りMP4全長に `qc.py shot` を実行。v6の旧時計で残した初回用コマを誤参照しないよう、[候補の確認処理](../director/qc_neighbors.py) は上映用の復号画像と音声のハッシュを照合する。

## 旧版と共有する部分

[章とコマの割付](timeline.py) で3,116枚のv5原画を照合した。[撮影区間](shots.json) の外は、動きと画角を保った原画を引き継ぐ。第2章371〜721、第4章17〜546、第5章17〜747、第6章1〜360、第7章1〜560の計2,532枚が新規の撮影区間。残り1,068枚も同じ光学処理を通す。最終版に試写の拡大画像は含めない。時刻と出典は各版の `order.json` で追える。

第4章の原板にある `global_frame` は、雲・星・粒子の位相を引き継ぐための旧撮影時計。F120の値は1,536。v6の再生時計は `order.json` の `G` を使い、同じ画面はG1504、50.100秒。F395〜423で模型の演出時計を87コマ進める間も再生時刻は1/30秒ずつ増える。[原画の検査](negative.py)で両方の値を照合する。

## 天体、雲、窓枠

- [火星の光路](skyplate.py) は実シーンの球半径、中心位置、カメラ、焦点距離を使う。第2章で縮小する球は [撮影元の取得コード](sight_mars.py) で166コマ測った。接線をまたぐときの大気の明るさを補い、題字、星、船体を動かさない。
- [月の前を通る雲](skylight.py) は、撮影に使った [5層のVDB](vapour.py) を同じ空間で復元する。層の間の [密度の変更](detach.py) を、カメラから見て [光路ごとに積分](scatter.cpp) する。[照合](sky_test.py) の第3章では旧原板の透過率を独立に再計算。月面模様が直接見える範囲と、雲で光の広がる範囲を分離する。I12gの試験は [535コマの比較](../../assets/v6_retake_assets/master_tests/haze07/test/time.mp4)。
- 第4章では [室内の58物体](sight_room.py) と、撮影ごとの [研究者と袖](blocker.py) を [4×4の副画素](aperture.cpp) で遮蔽判定。原板の再構成時に木部に回った旧空の光も扱う。暗い空の手前に光る棚先と、明るい雲の手前の窓枠は逆向きの照明条件なので、背景光の入れ替えで説明できる範囲を比較した。[F110〜125の棚先と窓枠](rebound.py) は同じ入力で前の処理を再現し、保存済みのF120との一致を調べる。
- [全編の現像](stock.py) は nanolize の lensfilm を使用する。細い星、白い文字、月面粒子、記録調のフィルム粒子を守る。第5章の最後から第6章と第7章の始めにまたがる記録映像の処理は、v5の演出時計を引き継いでから一度だけ適用する。

### 窓際の再検査

[I12hの独立判定](../reviews/I12h.md)は [535コマ](../../assets/v6_retake_assets/master_tests/haze08b/test/time.mp4) の光学試験に対するもの。新しい人物の動きは本番原画ごとの遮蔽で再確認する。[窓枠と棚の縁](edge_test.py) は第4章の249コマで空の側の暗点・明点を調べた。F136、137の柱外に現れた暗点は、輝度46、50から59、60へ変わり、隣に見える空と連続した。F114〜116で光る棚の先端、F120の柱上の反射を同時に残した。

## 撮影・審査の順序

起点は `tools/previs_onecut`。以下の番号は最初の試写の例。合否を回数から推定しない。審査ごとに `gates.py` で審査資料のハッシュを確定し、独立した審査記録が揃った後に次へ進む。審査後に資料が書き換われば照合が失敗する。

1. [比較台帳](rounds.py) と [現像の比較](wedge.py) を確認する。Gate A では絵、造形、全改善とその独立審査を扱う。
2. [撮影](roll.py) を実行。Gate Bは試写の30fps、Gate Cは本番の30fpsを別々に判定する。どちらもカメラの移動、接触、境界を検証。[原画確認と現像](negative.py) の末尾に `available` を付けると、撮影済みの単位だけを先に現像できる。確定には省略した全数検査が必要。
3. [符号化](encode.py) 後、[境界](continuity.py) ではカメラや対象の接線、前後各15コマ、座標原点、煙の基準位置、月面から船への姿勢を照合する。[復号](watch.py) でYUVと輝度の重複、時刻、画素差・動きの谷と急変を確認。数値による候補を独立審査で実画に照らす。
4. [音声](../audio/README.md) の監査、合成と試聴がGate D。Gate Eで両方の全編、映像の同一性、[試写室](room.py) の比較と音を確認する。最終版では試写室の参照先をすべて相対パスにして、元の3本の動画と改善記録を展開先でも開ける構成にする。

```sh
bash retake_v6/py.sh retake_v6/master/rounds.py final
bash retake_v6/py.sh retake_v6/master/roll.py B 1
bash retake_v6/py.sh retake_v6/master/negative.py B 1 3 available
# F391までが揃った初回の現像で実施。試写と本番それぞれの画素から計算。
bash retake_v6/py.sh retake_v6/master/grass_entry.py prepare B 1 grass03
bash retake_v6/py.sh retake_v6/master/entry_test.py B 1 grass03
bash retake_v6/py.sh retake_v6/master/grass_entry.py use B 1 grass03
bash retake_v6/py.sh retake_v6/master/sole_window.py previewV6_01
bash retake_v6/py.sh retake_v6/master/negative.py B 1 3
bash retake_v6/py.sh retake_v6/master/encode.py B 1
bash retake_v6/py.sh retake_v6/master/continuity.py B 1
bash retake_v6/py.sh retake_v6/master/seams.py B 1
bash retake_v6/py.sh retake_v6/master/quake.py B 1
bash retake_v6/py.sh retake_v6/master/metal.py B 1
bash retake_v6/py.sh retake_v6/master/serialcheck.py B 01
bash retake_v6/py.sh retake_v6/master/watch.py B 1
bash retake_v6/py.sh retake_v6/master/watch.py B 1 timed
```

[章内部の6か所](seams.py)は、撮影を切り替える前後の姿勢6標本を旧作と照合する。第5章は採用テイクに [実カメラと塔の測量](../scene05/survey_rail.py) を実行し、試写室で塔通過時刻の参照に使う。音声を入れてから [時刻の再検査](clockcheck.py) に動画名、3600、結果ファイル名を渡す。

[画面振動](quake.py) は全1,237標本で固定したカメラの姿勢・水平位置・焦点距離を確認し、足音以外に鉛直の入力がないかを検査する。復号した映像でも、画面左の遠景と近景の草を [局所的な勾配の相関](registration.py) で追跡する。映像の測定値は風と被写体の動きを含む。まず無地やノイズだけの領域、前景の一部が動く0.35pxと11.5pxの合成テストを行い、[抜粋を実測した](../../assets/v6_retake_assets/master_tests/camera_response.json)。

[見込み時間](forecast.py) は抜粋の実測からの補間で、撮影後の確定値は [排他履歴](../../assets/v6_retake_assets/cycles.lock) と各フレームの記録を使う。

### 比較画面の表示と検査

轟音のグラフは2種類の値を区別する。線は48 kHz・ステレオの再生音を復号し、各コマの中央から前後50 msにある帯域別電力を表示する。下の文字は[劇中音の設計](../audio/studio.py)と[処理対象6音源](../../assets/v6_retake_assets/sound/sfx_cache/sfx_manifest.json)から各コマ冒頭の低域通過フィルターの設定と振幅の補正量を示す。最後の45コマは72,000標本で、始点を0、終点を1とする時刻比を t とする。周波数の設定は 20500 × (55 / 20500)^(t(2−t)) Hz、振幅は cos³(πt/2)。最終コマの先頭は −87.4 dB、最終標本で振幅がゼロに達する。

操作の試験は WebKit と Chromium で別に行う。WebKit はテスト用のウィンドウで動作し、非表示かつ消音。アプリの音量は変更しない。下記のパスは tools/previs_onecut 起点。試験用HTMLを納品先にコピーしない。

```sh
v=assets/v6_retake_assets
w="$v/master_tests/webkit"
mkdir -p "$w/rules"
swiftc -parse-as-library -module-cache-path "$w/swift-cache" retake_v6/master/room_native.swift -o "$w/test"
"$w/test" assets "$v/master_tests/room" retake_v6/master/room_web.js "$w/rules" > "$w/trial.json"
"$w/test" assets "$v/master" retake_v6/master/room_web.js "$w/rules" > "$w/final.json"
swift -module-cache-path "$w/swift-cache" retake_v5/master/native.swift 3600 "$v/master/Dear_Mars_720p30_mb_v6.mp4" "$v/master/Dear_Mars_720p30_mb_v6_sfx.mp4"
```

### 撮り直した画と従来の画の接合

[場面内5か所](cut_flow.py)で接合前後の3組を前作の同じコマと比較する。動き補償の誤差が大きい場所は灰色、元の画素値で4〜48の色差は濃紺から黄。その領域の色差上位5%平均、輝度差と有効画素率を記録する。照明や反射が大きく変わる場所は元画像も確認する。撮影時のカメラと接線は引き続き別検査。

```sh
bash retake_v6/py.sh retake_v6/master/flow_residual.py
bash retake_v6/py.sh retake_v6/master/cut_flow.py lens03
bash retake_v6/py.sh retake_v6/master/cut_flow.py B 1
bash retake_v6/py.sh retake_v6/master/cut_flow.py C 1
```

[一瞬だけ明るくなる場所の検出](blink.py)は、復号した各コマのバイト列を検査した後、前後のコマの模様を中央のコマに合わせる。[局所の差](flash.py)の大きい場所を各章で最大6つ選んで前後の原寸と並べる。細い槍などが画面を横切る場合も候補に含む。検出値は目視の補助に使う。watch.pyで全ての復号画像を保存した後に実行する。

```sh
bash retake_v6/py.sh retake_v6/master/blink.py B 1
bash retake_v6/py.sh retake_v6/master/blink.py C 1
```

### 草原から月へ渡す前の毛皮と革

[I10の審査](../reviews/I10.md) ではF705から706でマンモスの尻に横線が現れ、艶と革の明るさが変わった。既存の動きの検出だけでは見つからなかった。F706から721も同じ3Dシーンを撮影し、[照明の受け渡し](grass_exit.py) で、原板時刻、カメラ行列、焦点距離、ピント、シフト、露光の一致を確認する。F706で新規原画100%、F714で新旧半分、F722で継承原画100%。対応する同一時刻の光を線形化し、五次の重みをかけてから全編の色処理へ進む。フレーム番号や再生時刻をずらさない。F705前後に加え、F721前後でも [カメラ](seams.py) と [動きに沿った残差](cut_flow.py) を測る。

### 全画面の瞬間的な増光と減光

[同時に明るさが変わる領域の検査](exposure_watch.py)で、復号済みの全コマを16×9区画に分ける。各区画の前後両方より暗いか、両方より明るいかを1階調単位で調べる。片側が25%以上の画面を占めたコマと、各章で最も広く変化したコマを、動き補償を使った局所検査とは別に確認する。

```sh
bash retake_v6/py.sh retake_v6/master/tile_delta.py
bash retake_v6/py.sh retake_v6/master/exposure_watch.py B 1
bash retake_v6/py.sh retake_v6/master/exposure_watch.py C 1
```

### 納品直前の照合

[納品用の照合](delivery.py)はCで承認されたファイルを無音版の出所とし、Eの前にDで監査した音声入りファイルの3,600個の映像パケットと無音版を比べる。表示時刻順に並べたハッシュ列と、全復号のフレーム属性を照合する。Eを通過して試写室と持ち出し用ZIPを作成してから、2本のMP4、HTML、ZIPの[チェックサム](checksums.py)を作り、macOS標準の shasum でも再確認する。

```sh
bash retake_v6/py.sh retake_v6/master/checksums.py
bash retake_v6/py.sh retake_v6/master/delivery.py silent
bash retake_v6/py.sh retake_v6/master/delivery.py films 1
bash retake_v6/py.sh retake_v6/master/delivery.py final
```

### 草原の空の暗線を原画まで追う

F371の地平より上、F600で狩人の上に、青空を横切る筋があった。I14では[青空を限定して散乱光を復元する案](clear_sky.py)を試験。薄雲と足元を保護して[原寸5組の検査](../reviews/I14.md)を通過した。続く幾何の調査で、174枚の葉を場面転換中の縮小した座標で移植していたことが判明した。

I15では[原寸の地表で植え直す](../scene02/bow_rig.py)。3Dの原画を直したため、**I14の補間は本編には適用しない**。[植え替えの比較](planting.py) は同じカメラで撮った12組の原画を照合する。[上空の再検査](sky_film.py) は検出器だけを使い、該当する領域の原画、現像、復号を同じ順に並べる。

```sh
bash retake_v6/py.sh retake_v6/master/planting.py rootplate01
bash retake_v6/py.sh retake_v6/master/sky_film.py B 1
bash retake_v6/py.sh retake_v6/master/sky_film.py C 1
```

### 助走の左足

[左足の投影](sole_window.py) は F667.5〜669.5 の9時点で足先の追跡点を本編カメラの座標に移し、下端からの距離を出す。足首と爪先の間を93%進んだ点が標点。[メッシュの最下端](../scene02/contact_check.py)の地形との隙間は別の測定値。整数フレームでは描画時の行列と照合し、試写と本番の丸め誤差も確認する。靴の全頂点を投影した結果とは区別する。

### 480pで追加した第18項目　草原に入る光

[最初の17項目](../reviews/summary.md) に加え、連続再生で見つけた第2章F370から371への接続を修正した。各試行とも比較対象は F368〜391 の24組。補正は F371〜388、試写で画素が変わったのは16枚。原画台帳は Gate A の時点のまま保存し、[試写室用の追加記録](supplement.json) に3回の審査を収録した。合計18項目146回、差し戻し128回、比較2,398組。

| 審査と判定 | 主な変更と所見 | 原寸の左右比較 |
|---|---|---|
| [I18　FAIL](../reviews/grass01.md) | 露光差を線形光で追跡。草の明度の段差は縮んだが、葉の反射が消えた。 | [F371](../../assets/v6_retake_assets/B/01/grass01/pairs/0371.png) |
| [I18b　FAIL](../reviews/grass02.md) | 旧原画の同じ時刻から反射を取り出し空の粒を整えた。画面の下に解像度の境が残った。 | [F376](../../assets/v6_retake_assets/B/01/grass02/pairs/0376.png) |
| [I18c　PASS](../reviews/grass03.md) | 近い穂と遠い草を区別し、光の模様を二つの大きさに分け、動きが速く対応の崩れやすい場所で早めに引き継いだ。 | [F371](../../assets/v6_retake_assets/B/01/grass03/pairs/0371.png) ／ [F376](../../assets/v6_retake_assets/B/01/grass03/pairs/0376.png) |

[比較と測定](entry_test.py) は nanolize の lensfilm.compare と動き補償による明度差を併用。撮影時刻が異なる画素は合成しない。[現像記録](grass_entry.py) と [ピントの扱い](leaf_dof.py) は露光ごとの画素と参照原画のハッシュを保存する。480pの補正値は720pへ持ち込まず、各解像度で再計算する。

### 発射台の座標の検算

試写の第5章F17。初回の撮影直前、単精度の逆行列でワールド変換を相殺したところ、静止している機体の横位置に0.2136mmの差が出て検査が停止した。[当初の記録](../../assets/v6_retake_assets/B/start-check/launch17/launch.log) は保存。Gate A の [撮影処理](../scene05/launch.py) を保持し、[計測部を変更した版](../scene05/measured.py) で発射台基準の評価後の位置を直接読んだ。局所誤差の判定は0.1mm未満を維持。さらに世界座標を倍精度で照合し、[別の実装](world_test.py) で並進を先に差し引いて逆算する。[独立検算](../reviews/meter01.md) で軌道・設定など16ファイルのハッシュは一致。第2・4章の撮影手順も変えていない。試写用の先行1,949枚は新しい撮影記録で現像し直し、[最初の現像](../../assets/v6_retake_assets/B/start-check/plates) と全件一致。

### 第19項目　発射塔の赤い設備室

G1950（第5章F17）は、v5の原画から新規撮影に切り替わる最初のコマ。[同一時刻の高密度露光](../reviews/signal01.md)でも設備室だけ暗く沈んだ。F17で塔の角の面取り幅が0になり、面法線の重み付けが後続と異なっていた。[面取りの下限をF18と同じにした結果](../reviews/signal02.md)、前後の平均との明度差は44%から1%になった。[F16](../../assets/v6_retake_assets/B/01/signal02/pairs/0016.png)、[F17](../../assets/v6_retake_assets/B/01/signal02/pairs/0017.png)、[F18](../../assets/v6_retake_assets/B/01/signal02/pairs/0018.png)。F18〜20の再露光は検査用に留め、480pはF17の全画面だけを新しい原画で現像。720pは修正後の原画を使う。

```sh
bash retake_v6/py.sh retake_v6/master/gantry_patch.py prepare 1 previewSignal02 signal02
# 上記の独立審査を経て、コマ順確定前に使う
bash retake_v6/py.sh retake_v6/master/gantry_patch.py use 1 signal02
# BとC、それぞれの現像版と復号版で設備室の内部を測る
bash retake_v6/py.sh retake_v6/master/gantry_patch.py scan B 1 plates
bash retake_v6/py.sh retake_v6/master/gantry_patch.py scan B 1 decoded
```

試写室では第19項目から、問題のコマを選んだ状態で左右同じ位置を拡大表示できる。「全景に戻す」で周囲も比較できる。画素の選択と試写室の表示は [座標試験](twin_test.cjs) と [ブラウザ試験](room_test.cjs) で確認する。

### 草原の終わりに増えた再撮影の照合

6境界を各30コマずつ事前検査したところ、[境界の比較](continuity.py) が第2章G1070で停止した。撮り直したコマを第4章以降と想定したのが原因。草の形と光を変えた第2章のF710〜721も撮影済みのため、旧作と同じ原画を使う検査とは分けて、旧原板の時刻（F+32）、原画・撮影記録のハッシュ、照明引き継ぎ、カメラ16項目の完全一致を必須にした。F722〜724は引き続きv5の原画そのものをハッシュで照合する。Bの180コマが通過。動画・撮影設定は変更していない。

中間の独立審査で、G1070で元のv5原画と再利用の指定を同時に与えた模擬記録を、単独の照合関数が受理した。そこで照合の最初に全6境界の撮り直し区間を確認し、[入れ替え試験](boundary_test.py) を加えた。180枚すべてで撮影区分とコマ番号を入れ替えた記録を拒否。新規露光はv5の正しいハッシュを添えても旧原画への差し替えを拒否した。

### 第20項目　塔頂灯の明滅

予告なく光が弱くなった第5章F644・645・657を前後のコマと比較。[1コマにつき5時点の遮蔽](../reviews/marker01.md) を測ると、塔の梁から見える球の縁は広がっていた。F633〜684の52枚は [画角を固定した部分撮影](marker_pass.py) を追加した。1,280×720の同一光路、0.5のシャッター、発光材、鉄骨、ボリューム、ピント、レンズ応答はそのまま。128×128の範囲に各画素384サンプルを置いた。撮影とデノイズは本体と同じ機材で行い、[ログ](../../assets/v6_retake_assets/scene05/markerLens01/marker_pass.log) を1コマずつ照合した。

[最初の案](../reviews/marker02.md) は物体の欠落を直したが、縮小後に灯火の芯がF667・672で鈍くなった。そこで暗部と明部を線形の表示光に戻し、[光が広がる幅と1画素の開口](lamp_filter.py) を同じ座標で積分。別時刻からの補間はしない。試写は854×480への変換時だけ積分し、720pは追加露光を縮小せず使う。半径7画素までは別露光、16画素までに元の解像へ戻す。強い光が出るF639〜678は全量を用いる。前後の6コマで露光の切り替えをなだらかにした。

[再審査](../reviews/marker03.md) では、480pの灯火の最大輝度の隣接差が138.5から16.1階調、予測位置との差の最大値が1.64から0.50画素になった。F667とF672ではピークが上下の画素に分散しても、連続した受光面での変動は前後とつながる。新たな白飛びは0。変更前後は [最初の案](../../assets/v6_retake_assets/B/01/marker02/optic_proof.png) と [採用案](../../assets/v6_retake_assets/B/01/marker03/optic_proof.png) に記録。

```sh
bash retake_v6/py.sh retake_v6/master/marker_light.py prepare B 1 markerLens01 marker03
bash retake_v6/py.sh retake_v6/master/marker_test.py B 1 marker03
# 独立審査後、コマ順を確定する前に適用
bash retake_v6/py.sh retake_v6/master/marker_light.py use B 1 marker03
bash retake_v6/py.sh retake_v6/master/marker_test.py B 1 marker03 plates
# 圧縮後の画を検査
bash retake_v6/py.sh retake_v6/master/marker_light.py scan B 1 decoded
bash retake_v6/py.sh retake_v6/master/marker_test.py B 1 marker03 decoded
```

`B` を `C` に替えると本番用の検査になる。審査資料の [改善履歴](../reviews/README.md) は原画と追加分を [journal.py](journal.py) でまとめる。

章内では[再撮影の入りと抜けの照合](seams.py)が、再利用したv5の現像版と同じ場所にカメラ記録を探し、G728で停止した。再利用部はv5の採用記録を経由して原板までたどり、画像と撮影記録のハッシュが両方とも一致することを確認する。撮影後に調べる章内の区切りは第2章F370・705・721、第4章F16・546、第5章F16の6か所。

### macOSでの全長再生

[WebKitの検査](room_native.swift) の末尾に `full` を指定すると、初回の120秒版、または監督修正後の115.2秒版の再生試験を最後まで実行できる。[検査ページ](fullview.py) が照合済みの動画だけを参照し、[再生計測](fullview.js) は先頭から末尾まで1倍、消音、反復なしで測る。音声の検査と視聴は別の工程で行う。例はBの初稿。CとDは引数とフォルダを同時に替える。

```sh
w=assets/v6_retake_assets/master_tests/webkit
bash retake_v6/py.sh retake_v6/master/fullview.py B 1
"$w/test" assets/v6_retake_assets "$w/B01" retake_v6/master/fullview.js "$w/rules" full > "$w/B01/tested.json"
```

### 試写と本番のカメラ

[カメラの照合](reel_match.py) では、章ごとに試写と本番の撮影記録を原板のハッシュと突き合わせる。720pは正方画素、854×480は非正方画素で表示比率を16:9にそろえてある。画素形状の変更に伴う投影行列と垂直画角の丸めだけを分け、位置・姿勢・焦点距離・ピント・露出・シャッターを含む16項目を完全一致で照合する。試写の四隅を本番の画角に戻したときの誤差を720pの画素単位で記録する。第2章は時間を8分割した2,841時点も比較する。

```sh
bash retake_v6/py.sh retake_v6/master/changed_leaves.py
bash retake_v6/py.sh retake_v6/master/reel_match.py C 1
```

### 第21項目　散水扇の先端と着水

本番で見つかった[前景と右端の水の折れ](../reviews/spray01.md)は、第5章の4番と6番の放水口に起因した。番号は0始まり。[空中で受けた風、飛沫と床での反跳](../spray21/flow.py)を放出時刻から計算する。[膜の形](../spray21/ribbon.py)は水圧が変わる時期に別の軌道へ横切らないよう、先端が裂ける位相と軌道を切り替える時間を分ける。

- [飛沫の接触計算](../spray21/clearance_bake.py) と[接触表](../../assets/v6_retake_assets/scene05/spray21check/result.json)で、粒の1,170,159回の露光候補から鉄骨、配管、口金、床で吸収された分を除く。表示1,166,179のうち189,310は床で跳ねた後。半径と露光時の伸びも含めて再検査した。
- [膜の検査](../spray21/facet.py)は両方の対角線で四角形を割り、シャッターの開閉時刻とその間で設備や機体との干渉を検査する。[全323コマ分](../../assets/v6_retake_assets/scene05/spray21check/facet.json)で、切り替えを分ける前に6番のF98〜105で配管を通った65四角面を再現。変更後は画面内の干渉0、未判定0。形状の検査と煙や屈折を含む映像での審査は別に行う。
- [撮影と比較](../spray21/review.py)は初回と同時刻の全画面を同じ露光で撮影し、初回の画像と撮影記録を保持。水膜の形・速度・液相の割合、粒の表示半径を別プロセスで再計算し、露光の記録と照合。圧縮前の前後比較には nanolize の `lensfilm.compare` を使用。採用時も、元の全画面と撮影記録は保存する。ピクセル単位の部分合成は行わない。
- [初動の感度検査](resistance.py) は別の運動計算で支持による抵抗が続く距離と、発射塔の最高点をノズルが通る時刻を検証する。
