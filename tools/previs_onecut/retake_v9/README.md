# Dear Mars OP V9　航海と天体観測

[制作の現在地](../../../docs/opening-previs/TASKS.md) ／ [上映時刻](../../../docs/opening-previs/scenes/README.md#v9-の上映時刻と担当資料) ／ [絵コンテ](../../../docs/opening-previs/storyboard-v5/voyage/README.md) ／ [試写室](../assets/v9_retake_assets/master/index.html) ／ [復元手順](../../../docs/opening-previs/render-inputs.md#v9-試写版の復元)

[Issue #94](https://github.com/yakitama5/mars-terraforming/issues/94) の試写版。起点は `develop-op` の [d1c7aa3](https://github.com/yakitama5/mars-terraforming/tree/d1c7aa3e94e983344454aa4ea3e1289bf4c9602c)。監督が採用したのは挿入する8カットの構成。上映用の尺、造形と音を含めた採否は監督試写後に判断する。

**現行の修正は [改訂1の記録](revision1.md) と [全章の撮影・編集手順](../current/README.md) から開始する。** このページで `master`、`delivery` と記すのは初回試写で、現行は `masterR1`、`deliveryR1`。G番号は共通。帆船から月明かりの設計図までのつなぎは[パターン13の原稿と対照表](../../../docs/opening-previs/storyboard-pattern13/README.md)を参照。次の制作依頼まで演出は保留。

## 視線の受け渡し

1. **01〜02**　月を横切る索、透過光を受ける帆布、月光の筋を断つ船首。時代は16世紀の航海を想定した。[織り目](loom.py)と[縫い目の付いた帆](canvas.py)を接写し、[船体](hull.py)に[帆桁と索](nau.py)を取り付け、[風と海面の動き](tide.py)に沿って[船](ship.py)を浮かべた。[水面](ocean.py)と[空](weather.py)は03と共通。船尾の灯が手前の索に隠れると、周囲に広がる光も弱くなる。
2. **03〜04**　[真鍮の測角器](brass.py)の二孔が北極星の方向を向いた瞬間だけ、[回転定規](altitude.py)の揺れと木のきしみが収まる。G1620の定規とG1621の[ディバイダー](navigation.py)の脚は画面の傾きで約0.69°差。右針を支点に左針が下がり、G1713で[海図](portolan.py)の交点に触れる。
3. **05〜06**　G1740の針先から G1741の[月の素描](study.py)へ。針を上げて二つの素描を見せ、左の月の暗い側に残した白点に寄る。そこから手前の支点と[望遠鏡](tube.py)を経て接眼部の光に戻る。G1740/1741、1890/1891、2010/2011の各組で、次に目を留める場所を画面左から40%、上から50%に置いた。
4. **07〜08**　[朝の光](summit.py)を右側から当て、白点と山腹に光がつながるまで待ってから引く。[標高と山の造形](terrain.py)を5段、各2,049²格子に分け、[隣り合う領域を一つのメッシュに接続](rings.py)。主峰は基準半径から約2.99 km。朝の影、地球照、引きの途中の月相を540コマ連続で撮影し、[現像](develop.py)で手前の雲を流し、V8の満月へ模様と光を戻す。実在の観測記録の再現は意図していない。

### 音

[追加の効果音](foley.py)は既存素材のうち CC0 の録音と、綱・木の摩擦を計算した音を29か所に配置した。G1566 前後に波を最大5.4 dB下げる。接眼部からは架台の低い響きだけを長く残し、山腹がつながると視野の広がりに合わせて余韻が消える。G2364 前後の静けさは意図したもの。追加の声と楽曲はない。

V8 の「薄暮に鎮まる風」「夜の凪」が編集点をまたぐ。先頭19コマと末尾43コマの重ね合わせは追加区間の中に収めた。V8 の前半1,968,000標本と後半3,126,400標本は左右とも無変更。追加2,112,000標本、全7,206,400標本。V8 の素材は [当時の録音と送話条件](../retake_v8/sound/README.md)を引き継ぐ。

## 撮り直すとき

本編の再出力だけなら[原画 ZIP を使う](../../../docs/opening-previs/render-inputs.md#v9-試写版の復元)。以下は撮り直し用で、作業位置は `tools/previs_onecut`。制作機では Blender 5.3.1 の Cycles・Metal、Python 3.14.10、NumPy 2.5.5、OpenCV 5.1.0、Pillow 13 と macOS のヒラギノ・Georgia・Menlo（一覧画像用）、C++17、FFmpeg 9.0.2（x264 core 164 r3095 baee400、AAC）、Node.js と Playwright 1.62.1 および Chrome を使用した。別の Python 環境では [起動スクリプト](../retake_v5/py.sh)の `PREVIS_PYTHON` と `PREVIS_PYTHONPATH` を指定する。

| 配置先 | 復元元 |
| --- | --- |
| `assets/v8_retake_assets/prints/RunE/plates/` | V8 原画 ZIP の `plates/` 全3,184枚 |
| 同 `RunE/order.json` | V8 復元 ZIP の `records/order.json` または V9 復元 ZIP の `records/v8.json` |
| `assets/v8_retake_assets/landscape/shore/` | V9 復元 ZIP の `records/shore/`。旧版の月の投影位置を参照 |
| `assets/v8_retake_assets/sound/` | V8 復元 ZIP の `sound/`。音を再編集するときは `sfx_cache/` も必要 |
| `assets/v8_retake_assets/master/` | V8 の音付き本編。接続と比較の基準 |
| `assets/v9_retake_assets/source/` | V9 の Blender ZIP の `source/`。再計算する場合は[船体・月面の出典と取得先](../../../docs/opening-previs/render-inputs.md#v9-航海と天体観測の素材)を参照 |
| `assets/tripo_blender/` | [船体原本の取得 ID と照合値](../../../docs/assets/op/models.yaml)。`voyage_carrack_hull_8k.fbx` は別途取得 |

Blender ZIP の `sets/` は初期位置を保存した編集・確認用。07に08を含む。全テクスチャを同梱した7本を開き直し、画像・カメラ・尺・オブジェクト数を照合した。船やカメラの補間に加えてスクリプトが毎コマ更新する水面などがあるため、再撮影には `shoot.py` を使う。コードと原画、効果音、動画の保管先を分ける。制作機の既存のテイク名を再利用せず、空の場所か新しい名称で実行する。

### 準備と仮撮影

制作機と同じ GPU の撮影は [排他処理](../retake_v6/serial.py)を通す。新しい制作機だけは `assets/v5_retake_assets/cycles.lock` を先に空ファイルで用意する。同じ GPU に対して既存のロックがある場合はそのファイルを共用する。以下は Bash。月面と紙・布を再計算する場合に限り、入力 TIFF 2点と既存の `assets/planets/moon.jpg` を照合後、`terrain.py`、`loom.py`、`portolan.py`、`study.py` の順に実行する。

```bash
deliveries=assets/v9_retake_assets
run_voyage() { bash retake_v6/py.sh "retake_v9/$1.py" "${@:2}"; }
shoot_voyage() {
  python3 -B retake_v6/serial.py blender --background --factory-startup \
    --python-exit-code 1 --python retake_v9/shoot.py -- "$@"
}
run_voyage clock9
for i in 5 6 7; do
  shoot_voyage StudyTake "$i" all --width 640 --samples 16
done
run_voyage develop StudyTake StudyPrint 1741..2550
run_voyage screen StudyPrint --make
run_voyage screen "$deliveries/StudyPrint/Discovery.mp4" --first 1741 --count 810 --live
run_voyage screen "$deliveries/StudyPrint/Return.mp4" --first 1741 --count 1080 --live
node retake_v9/player-check.cjs "$deliveries/StudyPrint/Discovery.mp4" 1741 810 silent \
  "$deliveries/StudyPrint/Return.mp4" 1741 1080 silent
run_voyage rush_check StudyPrint StudyTake
```

これは現在の造形と動きから仮撮影し直す手順。先に審査を通した640×360の無音版2本は復元 ZIP の `proof/` に残した。前者は05〜08、後者は旧G1231以降の海と窓まで9秒長くつないだもの。03・04等を含めた本撮影の前に、峰が山腹とつながる間と、月相を送りながら満月へ引く速度を見る。

### 本撮影と現像

```bash
blender --background --factory-startup --python-exit-code 1 --python retake_v9/survey.py -- --full
blender --background --factory-startup --python-exit-code 1 --python retake_v9/survey.py -- --views
for pair in 1:56 2:64 3:64 4:56 5:48 6:48 7:52; do
  shoot_voyage PlateE "${pair%:*}" all --samples "${pair#*:}" --blend
done
blender --background --factory-startup --python-exit-code 1 --python retake_v9/sets.py -- PlateE SetsE
blender --background --factory-startup --python-exit-code 1 --python retake_v9/gauge.py -- SetsE PlateE CutE
run_voyage develop PlateE PrintE 1231..1320 --jobs 2
run_voyage develop PlateE PrintE 1321..1500 --jobs 3
run_voyage develop PlateE PrintE 1501..1620 --jobs 3
run_voyage develop PlateE PrintE 1621..1890 --jobs 3
run_voyage develop PlateE PrintE 1891..2280 --jobs 3
run_voyage develop PlateE PrintE 2281..2550 --jobs 2
run_voyage boundary CutE --take PlateE --edition PrintE
run_voyage foley FoleyD
run_voyage editor CutE picture --clip --edition PrintE
run_voyage editor CutE sound --clip --sound FoleyD
```

撮影は1280×720、30 fps。02と06はコマごとの `camera.shutter` に実際の露光時間を保存し、`stamp.shutter` にはセット初期化時の値を残す。シャッターは01で0.213コマ、波頭を越える02の冒頭で0.058から0.5、紙から筒へ振る06で最短0.313、他は0.5コマ。各テイクの `camera/` に G、セット内の F、カメラ・照準・接触点などの測定、コードと入力・原画の SHA-256、描画秒数を保存する。中断時は同じ入力と出力が一致する撮影票だけを再利用する。現像では同じGの範囲を二重に登録しない。06と07は G2010/2011 の双方を現像前に撮る。02〜03の空は [V7 の雲](../retake_v7/skies/troposphere.cpp)と [V9 の雲](cloudbanks.cpp)を現在の視線方向で計算する。01の月と空はV8の原画から取る。

### 試写と通し版

```bash
play_voyage() {
  run_voyage screen "$1" --first "$2" --count "$3" --live
  node retake_v9/player-check.cjs "$1" "$2" "$3" sound
}
play_voyage "$deliveries/CutE/Dear_Mars_v9_voyage.mp4" 1231 1320
run_voyage dailies CutE --take PlateE
run_voyage synchrony CutE --clip --sound FoleyD
run_voyage flicker CutE
run_voyage detail CutE
```

全8カットで指摘があれば同じGの前後で再撮影・再試写する。`revision.py CutE PlateE` は前4稿が制作機にある場合の比較用。通し版を作るときは圧縮済みの抜粋をつながずに全4,504枚を上映順に照合してから圧縮する。

```bash
run_voyage editor master picture --edition PrintE
run_voyage editor master sound --sound FoleyD
run_voyage editor master preview
play_voyage "$deliveries/master/Dear_Mars_720p30_mb_v9_sfx.mp4" 1 4504
play_voyage "$deliveries/master/Dear_Mars_v9_preview.mp4" 1 4504
run_voyage screen "$deliveries/master/Dear_Mars_720p30_mb_v9.mp4" --live
run_voyage dailies master --take PlateE --final
run_voyage flicker master --final
run_voyage detail master --final
run_voyage boundary master --take PlateE --movie master
run_voyage boundary master --take PlateE --movie preview
run_voyage synchrony master --sound FoleyD
run_voyage accents master
run_voyage audit master --clip CutE --edition PrintE
run_voyage room master --clip CutE --sound FoleyD
run_voyage folio master
node retake_v9/checkroom.cjs "$deliveries/master"
```

[音の再生成](foley.py)は V8 復元 ZIP から空の環境に164件を取り出して再試行した。音源台帳のキーの列挙順が制作機と異なるため、JSONのキーを並べて照合し、録音・加工素材158点はファイルごとに照合した。再生成した WAV 2本、配置表、使用条件、クレジットの全5件が制作機と同一。V8 の原本は更新していない。

[保管用 ZIP の生成](pack.py)には `originals`、`review`、`blender`、`recovery` の4種がある。`recovery` は仮撮影、艤装、復元、各審査の制作時の記録も収める。展開確認と再出力は [restore.py](restore.py) を使う。

## 検品と再審査

検品は制作担当の Codex、撮影・修正から独立した検品担当、Claude Code の3者で行う。最後に監督本人が採否を判断する。まず[無音の仮撮影](#準備と仮撮影)、続いて[全8カット](#追加44秒の検査)、その後に全7章を検査する。

Claude Code は実行ごとに `--model claude-opus-5-6`、読み取り専用の `Read` と JSON 出力を指定した。応答の `modelUsage` のキーを確認し、資料の読み出し、指摘、判断できなかった範囲を記録した。下表の番号は復元 ZIP 内の `review/cross/` の記録に対応する。各依頼の絵コンテ・検査対象・時刻・G、返答、元応答ファイルの SHA-256 を収録した。Opus の点数は実動画から取り出した連続画像、原寸画像、検査票の範囲。造形比較の回は現像した静止画だけを見た。動画の直接再生、運動の体感と試聴は含まない。

| 工程と審査順 | Opus の判定 | 独立検品と制作側の対応 |
| --- | --- | --- |
| 01　無音の05〜08 初稿 | 3/4。07の山が扇形に見える | 06冒頭の光点、月面、満月への戻りを再検査。紙と影の位置、稜線、朝の光の向き、縮小時の標本化を修正 |
| 02　同 第2稿 | 3/4。08の G2321 付近に縦筋 | 独立検品 4/4。格子を外周までつなぎ、月の濃淡をLROCから取得。06の振りも緩めた |
| 03　同 第3稿 | 4/4 | 独立検品 4/4。640 × 360 の試写で接眼部の最大移動は 20.48 → 14.95 px/コマ。05〜08の27秒と、海・窓へ9秒つないだ36秒をそれぞれ等速で確認 |
| 04　全8カット 初稿 | 7/8。04で G1714 の反射が1コマ落ちる | 独立検品 7/8。接地して静止する際の Cycles のデータ再利用を切り、04を全120コマ撮り直した |
| 05　同 第2稿 | 7/8。07の主な三つの孔が角張る | 独立検品 8/8。G1713〜1715 の針の明部は復号後984、960、931画素で暗転解消。孔を原寸で見直した |
| 06、07　月面の比較 | 0/1 → 1/1 | 櫛状の影と一様な縁を修正。三つの別々の実測断面を使い、手前の分割を細かくして再審査 |
| 08　全8カット 第3稿 | 8/8 | 独立検品 8/8。左の孔の影が直線的という指摘あり。右端の地形と小孔、08の暗部、布目・反射・針先も再確認 |
| 09　07と08の原寸比較 | 2/2 | 右の丘陵の起伏と、地球から見上げた月の手前で散乱する空の光を採用。左の孔の北西にある露頭を削り、影が二つの小丘を通るように変更 |
| 10　全8カット 第4稿 | 8/8 | 独立検品 8/8。両者から G1329、1332の波に短冊状の反射。Opus から G2010/2011の内側の光が消える速さ、G2550の月面の白斑の照合など。接眼部の反射と波、布目と灯りを再調整。白斑はV8にも同じ位置にある |
| [11　全8カット 第5稿](#第4稿から第5稿へ) | 8/8 | 独立検品 8/8。G1329、1332の四角い反射、G1566背後の月光、G1918の台の影、接眼部の内側の弧は改善。G2146〜2165左の暗部を別撮りして調査。G1327〜1330の反射、G1891〜1933の振りとG2009〜2016の光を等速でも確認した |
| 12　全7章 初回 | 6/7。第2章は保留 | 独立検品は7/7。Opus にはG497〜1084の画像などが不足。旧版との両接続、G2146〜2165の濃淡と山影、後半11地点は確認済み。保留を合格として数えず、同じ本編の全46面と抜粋96枚、原寸を追加 |
| [13　全7章 再審査](#通し試写と圧縮後の画) | 7/7 | 抜けていた槍の投擲、冒頭・末尾を含む全4,504枚の縮小連続表と原寸、接続と波形を再確認。G1889〜1892の検品画像の色味、G4060の灯りの明るさは引き続き測定 |
| 14　通し版の補足 | 2/2 | G1889〜1892 と検品表の色は同一Gで一致。G4060から3コマかけて明るくなる灯りはV8と同じ。Opus は画像と照合値を確認。画素差の計算・縮小連続表との比較・撮影時計の計算は Codex が担当 |
| 15　章付き軽量版 | 3/3 | 再圧縮後の全7章を独立検品して7/7。Opus は本編との原寸比較、終盤の画と時計・音の記録に限定。G3177は設計図の画に管制音声の five が入る箇所。G3919付近の砂の粒、G2263〜2271の月面の細かさを追加で調査 |

[等速復号](screen.py)は各 MP4 の先頭から最終コマまで、表示時刻と生の RGB 全画素、音付きでは同じ入力から出す PCM を取得する。[Chrome の試写](player-check.cjs)では 1 倍で末尾まで再生し、復号数・実時間・停止・欠落・音声の復号を記録する。出力先はヘッドレスの消音環境。動画要素の音声トラックは有効にしている。[検査票](dailies.py)は実動画を照合し、同じGを複数のパネルに載せたときは書き出し後の画素まで比較する。各検査と分割試聴、監督が実際の再生機器で見る試写を区別する。

[修正前後](revision.py)は同じGを旧稿と並べる。`needle` は初稿と第2稿、`moon` と `phase` は第2稿と第5稿、`light` と `detail` は第3稿と第5稿。`swell`、`instrument`、`eyepiece`、`shade` は第4稿と第5稿。画像下の秒数は当該コマの Blender 描画時間。露光量や上映時間とは関係しない。

### 第4稿から第5稿へ

- **透過光と反射**　01は帆幅と縫い目を変えず、塩染みと糸の方向を調整した。02は波頭の約10 cm間隔の格子を最短約1.5 cmにし、波長24.6、16.3、11.7 cmの風波を加えた。細分化だけでは短い長方形の光が残ったため、反射の粗さ、露光、微小な法線の向きの順に試した。G1332は同じ64サンプルで1.38秒から2.88秒、明るさ185を超える原画の画素は5,531から1,005に減った。03の照準の背後は月の反射を画面外へ逃がし、星と目盛りを追いやすくした。
- **影と接点**　04は海図の航程線を細くし、05は針の影を横に落とす窓の光を絞った。06のG1918で台から離れて見えた影は、袖が画面の外で窓の光を遮り続けた結果。紙を離れた袖を光の経路からも外した。
- **光学系と月面**　G2010/2011で接眼部の内縁を映す範囲、焦点、周辺減光を二つのセットで共有した。第4稿で指摘のあった内側の弧を外へ動かしながら減光する。07〜08の立体・光源・カメラは第4稿の撮影票とコード、入力、RGBAを照合して同一素材を使った。山と分かった後の影で地球照を強め、G2321〜2350では明部の中間調を広げた。第5稿には[接続部の月面の模様](boundary.py)をV8と並べた検品画像も収める。
- **再開時の注意**　08の中間処理で、明るさの配列が縦座標と同じ変数名になり、空の合成が始まるG2352でメモリ消費が急増して停止した。変数を分離し、合成前に2本の座標軸の形を検査するようにした。08を270コマすべて現像し直してから編集に使った。

### 追加44秒の検査

1. **帆と船**　G1261〜1272に索が月を横切り、帆が月を覆う割合はG1285で99.987%、G1286で100%。船首が画面中央を通るのは G1361、船尾は G1470、灯は G1472。[復号した画](dailies.py)の水平線近くの166 × 128画素で、暖色を除く明部を数えた。G1340〜1358、1415〜1455、1486〜1500の中央値は順に4,827、95、3,952画素。中央の約23%を占めた銀の帯が、船体の通過中だけ約0.45%まで減る。G1500と1501で手前の索は中央の高さで1.87 px移動し、傾きはほぼ等しい。
2. **照準と針先**　G1566で二孔を通る光線と北極星の角度差は0.000038°、画面上で0.000016 px以内。0.01°かつ0.2 px以内に収まるのはこの1コマ。右針は最初から接地し、G1713で左針が海図のもう一つの交点に着く。G1713〜1715の明部は原画1,000、979、962画素、[復号後](detail.py)は984、952、931画素。G1740/1741、1890/1891、2010/2011の3組は投影上どれも (512, 360) から0.001 px以内。
3. **山頂**　[白点と右の斜面がつながる時刻](dailies.py)は明るさのしきい値を24、40、54、72、88、110と上げると G2130、2134、2139、2145、2152、2164。G2190まで一度つながった部分は切れない。知覚の時刻は見る人や明るさ次第で変わる。目印は光と低い音の集まるG2138とした。
4. **動きと音**　44秒の MP4 を Chrome で1倍再生し、1,320コマを44.206秒で表示、落ちとコールバックの抜けは0。別途44.000秒で等速復号し、G1231〜2550を順に読み、同じ区間を音付きで分割確認した。G2013〜2014の右端で局所的な明暗の反転が大きい。接眼部の金色の縁が画面外へ抜けて月面が現れる間で、光点は保たれる。左右48 kHz各2,112,000標本、[追加29か所](synchrony.py)の元波形と復号音の遅延は0標本。最小相関0.99946、全体で−25.94 LUFS、真のピークは−9.08 dBTP。
5. **接地の再測定**　[Blender で保存した04と05を開き直し](gauge.py)、紙に対する座標を半コマ刻みで538時点調べた。先端の面取りがG1712に触れ、左針の中心はG1713〜1752で接地、G1752.5で離れた。紙の厚さ0.52 mm、最深部で0.01842 mm沈む。固定針のずれ0 mm、蝶番のずれ最大0.00475 mm未満。G1740と1741の左針の向きの差は測定上0°。

### 月の暗部と光源の分離

G2146〜2165の左に、山の影が二重に見えるかもしれないという指摘があった。保存した07の同じセットでG2146、2154、2165、2176、2201の太陽光と地球照を個別に切り、どちらも切った画とも比べた。すべて環境光と表面の微弱な発光は共通。復元 ZIP の `review/voyage/sun.png` は原画、太陽光、地球照を5倍、両方を切った画を12倍の順。`albedo.png` の右端は同じ位置に投影した月の濃淡マップ。`sun.json` に再撮影用コード、セットの照合値、検査範囲と数値を残した。

x=40〜315、y=260〜445 の暗部は、地球照だけを残した場合も両方を切った場合も、濃淡マップとの相関が0.958以上あった。G2146と2154では、地球照を切った画と、両方を切った画がこの範囲で同じ明るさだった。後から左へ延び、短くなる山影と別に、初めから表面に濃淡がある。黒一色にせず地球照の下の模様を残した。対照として2灯を点けたG2146、2165の再撮影も実施。元の撮影と同じ構図で、RGB の PSNR は86.29、89.69 dB。再撮影の結果にはわずかな画素差があり、上映原画の復元には原画 ZIP を使う。

### 満月と夜の海への接続

[接続検査](boundary.py)は G1219〜1242 と G2539〜2562 の各24コマ。原画・音付き本編・軽量版で、V8のG1230の月面と輪郭を基準に位置・縮尺・回転を求めた。中心と直径の誤差は各カットの撮影座標との最大差。残りは境界をまたぐ1コマの変化量。輝度は半径の90%以内の平均で、0〜255。単位のない位置と径は画素で示す。

| 検査対象 | 接続 | 中心誤差 | 径の誤差 | 中心移動 (x, y) | 径の変化 | 回転差 | 輝度差 |
| --- | --- | ---: | ---: | --- | ---: | ---: | ---: |
| 原画 | 1230→1231 | 0.0455 | 0.137 | +0.219, −0.570 | −2.163 | +0.0026° | −0.083 |
| 原画 | 2550→2551 | 0.0368 | 0.129 | +0.120, −0.506 | −2.253 | +0.0028° | −0.139 |
| 本編 | 1230→1231 | 0.0482 | 0.130 | +0.211, −0.568 | −2.169 | +0.0023° | −0.058 |
| 本編 | 2550→2551 | 0.0359 | 0.124 | +0.120, −0.508 | −2.258 | +0.0026° | −0.113 |
| 軽量版 | 1230→1231 | 0.0492 | 0.118 | +0.193, −0.554 | −2.185 | +0.0025° | +0.193 |
| 軽量版 | 2550→2551 | 0.0455 | 0.134 | +0.118, −0.511 | −2.261 | +0.0005° | −0.292 |

本編で月の直径は 462.28 → 460.11、462.26 → 460.00。いずれも前後23回の変化がすべて縮小方向。接続をまたぐ月の中心移動と直径の変化を、その前後の移動量の平均と比べると各成分の差は最大0.139 px/コマ。雲の移動量の中央値は、画面左で (+2.15, −1.25) と (+2.19, −1.31)、右で (−0.78, −0.76) と (−0.68, −0.86)。前後との差は各成分最大0.304 px/コマ。軽量版は圧縮の影響が大きく、入りの右側で最大0.606 px/コマだが、移動の向きは変わらない。

G2549〜2552の白斑を含む120 × 90画素と V8 の対応コマの相関は、原画0.99940以上、本編0.99920以上、軽量版0.99534以上。V8の模様が残る。復元 ZIP に `review/join1230.png`、`review/join2550.png`、`review/spot_master.png`、`review/spot_preview.png` と各コマの計測記録を収めた。

### 後半の同期

[音の配置と照合](synchrony.py)では V8 の PCM の前後を無変更で1,320コマ分開き、追加の PCM と両端を標本単位で比較した。各接続の直前と直後の振幅差は −69.57 dBFS。MP4 の AAC を復号して左右の合成波形を±1,024標本の範囲で照合した。既存の199か所、管制の6語、追加の29か所の計234か所に加え、各単語の全長と主要18地点で最小相関0.99877、時間差0標本。本編は−23.29 LUFS、真のピーク−1.56 dBTP。軽量版と本編で復号音も一致した。音源を個別に分離しての検査ではない。

さらに[旧版と新版の動作と波形](accents.py)を11地点で照合した。`review/countdown.png` と `review/accents.png` は、V8の対応コマ、V9の直前・当該・直後の3枚と、V8とV9の復号波形。どの地点も画像の差が前後より当該コマで小さく、波形の時間差は0標本だった。

| 動作・音 | V8 のG | V9 のG | 照合箇所 |
| --- | ---: | ---: | --- |
| five から one | 1857〜1977 | 3177〜3297 | 数字の語頭が30コマおき。設計図から立ち上がる機体と発射台 |
| ignition | 2007 | 3327 | 語頭は5,760標本先行し、強勢と光がそろう。ノズル付近の暖色は直前2,254、当該27,220、直後22,607画素 |
| 固定解除 | 2133 | 3453 | 上がる機体と足元の噴射。煙が画面を覆う8コマはG3582〜3589 |
| 竿の接地、押し込み | 2358、2389 | 3678、3709 | 先端と影が接し、砂が動く。接地音と押し込む音を分けて確認 |
| バイザー、スイッチ | 2625、2740 | 3945、4060 | 金色の反射から操縦席へ引く。右下の表示灯の変化と操作音 |

### 通し試写と圧縮後の画

[全編の照合](audit.py)で用いる39 dBの下限は、高画質で圧縮したV8とV9、挿入単体と本編の同一原画の比較に限った。章付き軽量版は高画質の本編から再圧縮するため、数値が低いコマとその前後を本編と並べ、見失うものがないかを確認した。

全編の出力は1280 × 720、30 fps、H.264、YUV 4:2:0、BT.709原色と行列、sRGB伝達特性、リミテッドレンジ。PTS は0から1/15,360秒の単位で512ずつ。全コマで解像度・色・持続時間を確認した。音付き本編と無音本編は映像ストリームが同一。章付き軽量版は本編の AAC をそのまま使い、各章の先頭をキーフレームにした。章の開始・終了時刻は上映時計から1 ms以内。音声の総標本数はチャンネルごとの値。

| 版 | 枚数・固有数 | 等速復号 | Chrome 1倍 | 音声の標本数 |
| --- | ---: | ---: | ---: | ---: |
| 本編 | 4,504 | 150.124秒 | 150.268秒 | 7,206,400 |
| 軽量版 | 4,504 | 150.119秒 | 150.306秒 | 7,206,400 |
| 無音 | 4,504 | 150.129秒 | 版の切替を確認 | なし |
| 追加44秒 | 1,320 | 44.000秒 | 44.206秒 | 2,112,000 |

Codex が本編を先頭から終端まで等速再生し、各コマの表示を記録した。音付き3本のブラウザ再生でコマ落ちと映像コールバックの欠落は0。別の等速復号で本編全4,504枚を順に一覧化し、対応する音をモノラルで約10秒ずつ全15区間確認した。追加44秒も同様に全5区間で再確認。音は帆が月光を隠す直前の綱、波が弱まる照準、針が触れる音、鏡筒の響きから月面の静けさへ移り、薄雲の手前で夜の環境音に戻る。映像と音声の同時復号・ブラウザの再生記録・区間ごとの視聴で評価した。制作機のシステム音量を変えず、ヘッドレス再生時の音は外に出していない。

復号した Y、Cb、Cr の全画素を同じ G で比較した。原画は同一でも圧縮前後の参照コマが変わるため、検査は同じ撮影素材を使った MP4 同士で実施した。画素差が最大の箇所を `review/worst.png` で拡大した。

| 本編と比較した対象 | 比較枚数 | PSNR の中央値 | 最小値 | 該当G |
| --- | ---: | ---: | ---: | ---: |
| V8 から残した区間 | 3,184 | 50.75 dB | 44.73 dB | 3684。旗竿と砂 |
| 追加44秒の単体版 | 1,320 | 57.44 dB | 49.85 dB | 2130。山腹に光が差す直前 |
| 章付き軽量版 | 4,504 | 45.36 dB | 36.64 dB | 2271。小さな起伏の輪郭がわずかに軟らかい |

独立検品は全7章の実MP4、既存31点と追加8点の絵コンテを使用した。等速復号と全コマの縮小連続表、原寸画像、両接続48枚の拡大と全編12分割の試聴で7/7。後半の9地点で左右とも遅れ0標本。`review/independent.json` に仮撮影から通し版までの判定と検査ファイルを記録した。

### 試写室の確認

[試写室](room.py)の静止画は本編の復号画像、波形は本編を復号した左右48 kHzの音量から作った。7章、8カット、20か所の目印を選べる。追加44秒だけの再生でも旧版を含めた本編の G を使う。画面下の時刻は分・秒・コマ。Gを入力して Enter、左右の矢印で1コマ、Shift と組み合わせると1秒、Kで再生・一時停止。オフラインで利用できる。

試写室の URL の末尾に `#g2138` のようにコマ番号を付けると、指定した位置で止まる。制作機の試写室、保管用の HTML、試写 ZIP の展開先で、オフラインの Chrome からそれぞれ16地点を新しいページで開いた。先頭、追加の両端、山頂、管制、点火、旗の接地、最終コマを含む全48回で、G と時刻の表示、実際に映ったコマが一致した。

[Chrome の操作検査](checkroom.cjs)は幅1366、390、320 px の3条件。制作機の4版の切替を含む48回、試写 ZIP を展開した軽量版で42回、各幅で再生位置、入力値と実際に提示したコマの時刻を照合した。画面外へのはみ出し、画像の欠落、通信や再生エラーは検出されなかった。[macOS の WebKit](webkit.js)でも8カット・主要8地点の頭出し、接地のコマ送り、末尾と先頭、版の切替を検査した。小型の実機、外光下の暗部の見え方、スピーカーやヘッドホンでの評価は監督試写に残す。

```bash
mkdir -p "$deliveries/tests/WK"
swiftc -parse-as-library -module-cache-path "$deliveries/tests/Modules" \
  retake_v6/master/room_native.swift -o "$deliveries/tests/Screening"
"$deliveries/tests/Screening" "$deliveries/master" "$deliveries/master" \
  retake_v9/webkit.js "$deliveries/tests/WK"
```

通し試験では外部通信を止めた macOS の WKWebView で試写室の映像と G・章・カットの表示を照合した。本編は 150.172秒、最終の試写 ZIP の軽量版は 150.177秒。各4,504コマ、表示の不一致・報告されたコマ落ち・コールバックの欠落は0。

圧縮指定の変更前の軽量版では、コールバックが全4,504回来ても終了時の `totalVideoFrames` が1を返した回と、総数4,504に対しコールバックが9回抜けた回があった。どちらも `droppedVideoFrames` は0。原因は未特定で、同じファイルの再試験では総数・コールバックとも4,504。復元 ZIP の `review/webkit*json` と `review/parallel_webkit*json` に全試行の結果を収録した。通しの記録には実行した試験コードと HTML・動画のハッシュも記載した。

### 追加の照合

- G1889〜1892 の素描は、望遠鏡へ振る際に紙の暖色が薄れる。再度本編を復号し、BT.709 で RGB に戻した後、面積平均で 384 × 216 に縮小した。4枚とも `panel14.png` の同じ G と画素差0。G1890と1891を再掲した `panel09.png` と `panel10.png` でも同じ。R と B の画面平均の差は順に22.76、14.71、7.39、1.70。暖色はGの進行に沿って変わる。縮小連続表の圧縮済み JPEG は160 × 90画素のうち番号と境界を除いた範囲で、復号・縮小直後の画と比べて各コマの平均絶対誤差が1.56〜2.10。
- G4060（[旧版](../retake_v8/clock8.py)の第7章の先頭から116枚目、G2740）のスイッチ音では指先を写さず、表示灯の反射がバイザーの右下で明るくなる。[V8 の演出](../retake_v8/orbit/signal8.py)に沿って x=735、y=480 から 178 × 130 画素の明るさを0〜255で測った。G4059から4063の97.5パーセンタイルは 163.94 → 167.43 → 199.53 → 217.60 → 218.62。旧 G2739〜2743 の 163.89 → 167.40 → 199.55 → 217.56 → 218.52 と同様、当該コマの変化は小さく、3コマかけて光る。180を超える画素は134から1,234へ増えた。復元 ZIP の `review/colour.png`、`review/lights.png` と `review/recheck.json` で比較できる。

### 監督試写へ

追加部では G1327〜1336 の寄りで波頭の反射が水面として読めるまでの間、G1891〜1933 の視線の振り、G2138 を中心に山と気づく時刻と余韻、G2175 付近の斜面の影と地表の暗部の重なりを確認する。G2415 近くの白斑や満月へ戻る速さも見る。波と月面の細部は高画質の本編を優先する。

既存部分では火星の縁に消える機体、谷の手前の形、槍がマンモスに重なる位置、鉛筆の見え方、空の白い粒、着陸から旗までの間と座席の影の縁が Opus から検討点に挙がった。G3453の固定解除音は噴射音に重なる。G4060は表示灯と操作音を合わせて見る。V8 の前後の画や音に手を入れず、今回の挿入とのつながりを評価した。

### 軽量版の再圧縮

初めて復元したときは本編と無音版が一致し、章付き軽量版のファイルだけが160バイト大きくなった。同じ音付き本編を同じ FFmpeg 9.0.2 からさらに2回、映像6スレッド・上限6.2 Mbit/s で圧縮した。音声パケットと章は一致し、映像パケットは最初の軽量版とそれぞれ1,249コマ、1,419コマで異なった。そこで[軽量版の映像](editor.py)だけを1スレッドに固定。独立に圧縮した2本はともに92,884,316バイト、SHA-256 が一致した。本編・無音・追加版・全編の音・上映時計・試写室 HTML は変更していない。

復元 ZIP の `review/encoding.json` に両条件での測定と版の識別情報がある。ファイル名が `parallel_` から始まるものは変更前の記録。審査13の補助資料のうち軽量版の比較を含むのは変更前の `parallel_audit.json`、`parallel_summary.json`、`parallel_worst.png`。審査の対象は音付き本編。最終の軽量版は改めて[通し試写の手順](#試写と通し版)で検査した。

最終の軽量版と音付き本編は、制作側で両方の復号結果を36地点で並べ、残りを含む全4,504コマの差を測った。軽量版変更前後で本編の各コマの YUV はすべて同一。独立検品は両方とも等速復号し、章の変わり目と圧縮で差の大きな地点を比較して7/7。G894〜896の草、G2271の月面、G3919の砂の微細な凹凸は軽量版でやや軟らかい。AAC の全7,039パケットの内容・時刻と、復号後の左右各7,206,400標本まで一致した。軽量版では聴覚による再審査を省いた。復元 ZIP の `review/optical01.png` から `optical09.png` が本編との原寸比較、`optical.json` が領域と再検査の処理、`compact_inspection.json` と `compact_*` が独立検品の測定と比較を収めている。

旗の足元の砂で細部が変化するという指摘を受け、軽量版の映像設定をさらに3通り試した。全4,504コマを本編と照合し、両接続各24コマ、月面58コマ、砂37コマを切り出した。細部の比は画面内の同じ範囲で、輝度からぼかしを引いた成分の標準偏差を本編と比較したもの。表の数値は各区間の中央値。音声と7章の位置は全案共通。

| 軽量版の条件 | 容量 | 全編の PSNR 中央値 | G2271 付近の月面 | G3919 付近の砂 |
| --- | ---: | ---: | ---: | ---: |
| 6.2 Mbit/s 上限、採用 | 92.88 MB | 45.36 dB | 89.2% | 78.2% |
| 8.8 Mbit/s 上限 | 106.75 MB | 45.41 dB | 89.4% | 80.8% |
| 6.2 Mbit/s 上限、コマ配分変更 | 107.45 MB | 45.63 dB | 88.5% | 77.7% |
| 8.8 Mbit/s 上限、コマ配分変更 | 122.70 MB | 45.67 dB | 90.0% | 81.6% |

最後の案では砂の細部の比のばらつきが標準偏差7.2から4.3ポイントに減る一方、月面は3.3から3.5ポイントへ増えた。両接続では全案とも94〜96%の範囲。容量に対する効果と見え方を比べ、持ち運ぶ試写用には最小のものを残した。復元 ZIP の `review/setting_comparison.json` と `review/temporal*.png` に各条件と比較を収録した。

### 保管と復元の検査

制作機では、撮影・現像・編集と各検査を終えてから次の順でまとめた。作業位置は `tools/previs_onecut`、`run_voyage` は[準備と仮撮影](#準備と仮撮影)で定義した関数。再度まとめるときは `--dest` に未使用の名前を指定する。

```bash
for kind in originals blender review recovery; do
  run_voyage pack "$kind" --dest delivery
done
run_voyage delivery --dest delivery
(cd assets/v9_retake_assets/delivery && shasum -a 256 -c V9_SHA256SUMS.txt)
```

[保管処理](pack.py)は制作時の `PlateE`、`PrintE`、`CutE`、`FoleyD`、`SetsE`、`master` を参照する。復元 ZIP の生成には当時の仮撮影 `Rush03`、艤装確認 `Drydock`、独立検品を含む `evidence`、審査依頼と応答の `cross` も使う。[配布用の照合](delivery.py)では原画番号と版、音、HTML の組合せまで確認する。第三者が上映用の3本を再出力するときは[復元手順](../../../docs/opening-previs/render-inputs.md#v9-試写版の復元)から始める。

| 本人用 ZIP | バイト数 | 同梱の照合表で確認した件数 |
| --- | ---: | ---: |
| 試写 | 94,337,572 | 5 |
| 追加原画 | 1,480,334,782 | 1,321 |
| 復元・検品 | 623,978,349 | 2,239 |
| Blender | 1,901,238,993 | 80 |

照合表の12件を `shasum -a 256 -c` で確認した後、各 ZIP を個別に空の場所へ展開し、全3,645件を再読込して照合した。撮影セット7本の照合値と制作コード60件は制作機のものと一致。復元 ZIP に無音仮撮影2本と、実モデル名を含むクロスレビュー15件を確認した。

復元 ZIP のコードと、V8・V9 の原画 ZIP を使い、制作機の Python 3.9.6 と FFmpeg 9.0.2 で `restore.py --encode rebuilt --strict` を実行した。無音・音付き本編・章付き軽量版の3本すべてで圧縮後の SHA-256 が[照合表](../../../docs/opening-previs/render-outputs-v9.sha256)と一致した。これは同じ制作機での再出力の結果で、別の環境での一致や Blender からの再撮影の一致を保証するものではない。

### 追加44秒だけを復元する

配布した44秒の映像そのものが必要なときは [音付き抜粋](../assets/v9_retake_assets/delivery/Dear_Mars_v9_voyage.mp4) を使う。制作機にある[この抜粋の無音原版](../assets/v9_retake_assets/CutE/Voyage_silent.mp4)（SHA-256 `2350863ee1c06100c88ba09b13b62c74b83209b25a25cc7feaaa87234c12cf38`）からも、映像を再圧縮せずに音を付け直せる。無音原版は13件の配布セットの外にある。新しい場所にこのファイルと `V9_SHA256SUMS.txt` を置き、復元 ZIP を展開して実行する。同じ制作機で2回とも音付き MP4 全体の SHA-256 が一致した。

```sh
PYTHONPATH=Dear_Mars_v9_recovery python3 -B - <<'PY'
from pathlib import Path
from clock9 import check, sha
from editor import CLIP, SILENT, mux
from restore import manifest
video = Path(SILENT)
check(sha(video)=="2350863ee1c06100c88ba09b13b62c74b83209b25a25cc7feaaa87234c12cf38","無音原版")
pcm = Path("Dear_Mars_v9_recovery/sound/insert.wav")
check(sha(pcm)=="042434a170cb7ddbcd7670e108a9fd27f09dacad18e381c854193558388b1e16","追加音声")
mux(video, pcm, Path(CLIP))
check(sha(Path(CLIP))==manifest(Path("V9_SHA256SUMS.txt").read_text())[CLIP], "音付き抜粋")
PY
```

#### 追加原画から圧縮し直す場合

原画と音は毎回照合できるが、映像の8スレッド並列圧縮には揺れがあった。最後の行は本編の `--strict` と同じく、圧縮後の差もエラーにする。エラー時には配布用の MP4 を保持して、再出力した MP4 を別途検査する。

空の作業場所に `Dear_Mars_v9_originals.zip`、`Dear_Mars_v9_recovery.zip` と `V9_SHA256SUMS.txt` を置く。2本の ZIP を[公開用の照合表](../../../docs/opening-previs/render-outputs-v9.sha256)と照合し、復元 ZIP だけを展開する。G1231〜2550はすべて今回の撮影なので、V8 の原画は使わない。以下は macOS で試した手順。

```sh
PYTHONPATH=Dear_Mars_v9_recovery python3 -B - <<'PY'
from pathlib import Path
import zipfile
import restore as r
from clock9 import CUT, LAST, check, load, sha
from editor import CLIP, SILENT, encode, mux
data = Path("Dear_Mars_v9_recovery")
rows = load(data/"records/order.json")[CUT:LAST]
check(len(rows)==1320 and all(not row["v8"] for row in rows), "追加44秒")
with zipfile.ZipFile("Dear_Mars_v9_originals.zip") as archive:
    encode(Path(SILENT), rows, zipfile.Path(archive,"Dear_Mars_v9_originals/plates/"), None)
pcm = data/"sound/insert.wav"
check(sha(pcm)=="042434a170cb7ddbcd7670e108a9fd27f09dacad18e381c854193558388b1e16","追加音声")
mux(Path(SILENT), pcm, Path(CLIP))
check(sha(Path(CLIP))==r.manifest(Path("V9_SHA256SUMS.txt").read_text())[CLIP], "44秒版の圧縮結果")
PY
```

初回は305,528,025バイトの音付き MP4 が配布版と一致した。手順書の再試行で247バイト増えたため、同じ入力からさらに5回検査。2回は4,589バイト、3回は511バイト増えた。最初の247バイト差の映像は一時出力のため、どのコマが違ったかは未確認。

後の2種類をそれぞれ配布版と比較すると、どちらも映像パケットと復号した画に差が出たのは G2387（01:19:16）の1枚。ほかの1,319枚、時刻と AAC の全パケットは一致した。G2387 の YUV 全画素の平均絶対差はそれぞれ0.091と0.047、PSNR は57.86と60.91 dB。[原寸比較](../assets/v9_retake_assets/evidence/repeat44/checks.png)と[差の18倍表示](../assets/v9_retake_assets/evidence/repeat44/grain.png)は左が配布版、中央と右が再圧縮の2種類。試写で使った抜粋と本編の差し替えは行っていない。
