# Scene 7 本番01　CUT26〜31

[V4〜V6 の保管先と閲覧手順](../../../../docs/opening-previs/render-inputs.md#v4v6-の試写版の復元)

[本番映像](../../assets/v4_retake_assets/scene07/final01/scene07_720p30_final01.mp4) ／ [6→7の30枚](../../assets/v4_retake_assets/scene07/final01/qa/boundary.mp4) ／ [確認用の6＋7](../../assets/v4_retake_assets/scene07/final01/qa/codec/compatibility.mp4) ／ [末尾の記録](../../assets/v4_retake_assets/scene07/final01/handoff.json) ／ [証拠索引](../../assets/v4_retake_assets/scene07/final01/qa/validation.json)

1280×720、SAR 1、30 fps、560枚、18.666667秒。本番はG2676〜3235、フレームは1始まり。原画 frames/0001.png〜0560.png に復号 decoded/0000.png〜0559.png が対応。f0はG2675で本番収録外。末尾の黒を含む。MP4のSHA-256は `a7ed86ac14958e3f4aee8edff2527f9de212bd09fe3556fd79dee7a30a117201`。以下の資料名は特記しない限り本番01のqa配下。

## 見返す箇所

- [同時刻](../../assets/v4_retake_assets/scene07/final01/qa/same_time_crop.png) ／ [動く接続](../../assets/v4_retake_assets/scene07/final01/qa/seam_motion.png) ／ [速度・角速度・加速度](../../assets/v4_retake_assets/scene07/final01/qa/67_velocity.png) ／ [光学](../../assets/v4_retake_assets/scene07/final01/qa/67_optics.png) ／ [実撮影の整数時刻](../../assets/v4_retake_assets/scene07/final01/qa/joint_actual.png)
- 煙と月面（V4試写 `Dear_Mars_review_v4/media/scene07/final01/qa/film_entry.png`） ／ 月面と金面（V4試写 `Dear_Mars_review_v4/media/scene07/final01/qa/film_exit.png`） ／ [第1枚の粒子](../../assets/v4_retake_assets/scene07/final01/qa/sensitivity_joint.png) ／ 通常への復帰（V4試写 `Dear_Mars_review_v4/media/scene07/final01/qa/grain_exit_3.png`）
- [金面の開口](../../assets/v4_retake_assets/scene07/final01/qa/visor_native.png) ／ [窓と後壁](../../assets/v4_retake_assets/scene07/final01/qa/window_native.png) ／ [計器の消灯差](../../assets/v4_retake_assets/scene07/final01/qa/proof_lights.png) ／ [手と固定環](../../assets/v4_retake_assets/scene07/final01/qa/pilot_01.png) ／ [銘板](../../assets/v4_retake_assets/scene07/final01/qa/name_01.png)
- [灯の通過](../../assets/v4_retake_assets/scene07/final01/qa/lamp_01.png) ／ [3本の噴流](../../assets/v4_retake_assets/scene07/final01/qa/jets_01.png) ／ [星の追跡10倍](../../assets/v4_retake_assets/scene07/final01/qa/star_native.png) ／ [IDRの比較](../../assets/v4_retake_assets/scene07/final01/qa/key_change.png) ／ [題字と暗転](../../assets/v4_retake_assets/scene07/final01/qa/all_28.png)
- [試写との比較](../../assets/v4_retake_assets/scene07/final01/qa/proxy_patches.png) ／ [実画の変化](../../assets/v4_retake_assets/scene07/final01/qa/screen.png) ／ [機体と視線の時刻](../../assets/v4_retake_assets/scene07/final01/qa/clocks.png) ／ [全560枚の先頭](../../assets/v4_retake_assets/scene07/final01/qa/all_01.png)。all_01〜28 は表示順、xcheck は試写復号・本番原画・本番復号。old はv3との対応時刻。視覚確認の対象はこれらの抜粋。全枚はプログラムで調べた。

## 6→7 の実接続

[前作の実曲線](../../assets/v4_retake_assets/scene06/final01/handoff.json) ／ [転写した実接線](../../assets/v4_retake_assets/scene07/final01/entry.json) ／ [照合表](../../assets/v4_retake_assets/scene07/final01/qa/joint_actual.json) ／ [境界の原動画と表示順](../../assets/v4_retake_assets/scene07/final01/qa/edge.json)

1. 前作の時刻を360枚ずらし、機体を追加したセットで−16〜+16枚の257時点を復元。65骨と反射、金面と身体、旗、地表、光、投影、時刻の照合は [再読込検査](../../assets/v4_retake_assets/scene07/recheck01/loaded.json)。撮影した両側の整数位置31時刻と1/8刻み241時点を前作の実投影に照合した。最小速度20.6064 m/s、最小角速度.023424 rad/s。CG世界は実寸の14.5倍。実カメラの世界行列と焦点を実寸へ戻すときは距離を14.5で割る。
2. f0の実FCurve左・右で世界速度 (1.73996, 21.02417, .58044) m/s、世界角速度 (−.011006, .000034, .024000) rad/s、レンズ+4.00085 mm/s、水平・垂直画角 −.068980/−.043406 rad/s、合焦 −21.31531 m/s、絞り+.020685/s、露出0 EV/s。実左右差は全成分0。加速度は速度列の差分。収録端の露光±.25枚に次の動きを含む。前作t360と本作f0は同じ金面・身体・旗の評価行列とジオメトリ、同一光学状態。別起動原画のY絶対平均差は.01403階調。
3. 前作本番t346〜360と本番f1〜15を復号順に取り出してCRF0で検査用の30枚を作成。G2661〜2690。元のYUVと再復号後の全30枚が一致し、RGB SHAも一致。t359→360、360→1、1→2の復号Y絶対平均差は10.784、10.921、11.020。カメラが寄る流れの中で顔の大きさと旗の移動がつながる。同時刻f0を差し込んでいない。

## 煙と月面から金面へ続く記録調

[実画の数値](../../assets/v4_retake_assets/scene07/final01/qa/film.json) ／ [境界差](../../assets/v4_retake_assets/scene07/final01/qa/film_delta.json) ／ [全長の粒子](../../assets/v4_retake_assets/scene07/final01/qa/sensitivity_long.png) ／ [別GOP](../../assets/v4_retake_assets/scene07/final01/qa/reset.json)

5本番f243〜263、6本番t1〜29・324〜360、7本番f0〜65・97・140、計155点を対応。grain_entry、grain_joint、grain_exit の各シートは煙、月面、バイザーを等しい画素窓で拡大。N/A は別撮りの無い対照。裸の画像と通常粒子を別に置いた。f0の復号欄だけ独立の短いGOP。実収録f1以降には本番全長の復号値を使用。

| 時刻 | 付加率 | σ | 隣接係数 | 原画の回帰成分 | 復号の回帰成分 |
|---|---:|---:|---:|---:|---:|
| 5 f243 |0|.0160|0|.7131|.2914|
| 5 f263 |.6033|.0196|.0658|.8439|.5517|
| 6 t1 |.6534|.0199|.0712|.8479|.5683|
| 6 t29 |1|.0220|.1090|.9156|.8434|
| 6 t324 |1|.0220|.1090|.9193|.8466|
| 6 t360 |.7248|.0203|.0790|.8725|.7873|
| 7 f0 同時刻 |.7248|.0203|.0790|.8723|収録外|
| 7 f1 |.7074|.0202|.0771|.8773|.7787|
| 7 f35 |.1148|.0167|.0125|.8631|.7802|
| 7 f60 |0|.0160|0|.8311|.7546|
| 7 f140 |0|.0160|0|.7607|.6775|

- 既知粒子場を各時計で再生成し、撮影時のハッシュと照合。表示Yの高域を取り、原画で低域35〜227、高域絶対値6未満に入る画素集合で既知場への回帰成分を測る。明るさ・画角や色変換の影響を受ける。付加率と回帰成分は別の量。暗転の低信号時は保持率を報告しない。
- 5→6の高域標準偏差差は原画−.00043、復号−.00801。6→7同時刻では+.00005、+.00521。実際の6→7で−.01950、−.01440。f1→2は−.04091、−.05867。通常に戻るf59→60は+.05506、+.05166。f60から付加率0、通常粒子σ=.016を維持し、通常撮影対照の粒子画像ハッシュと一致。f60で通常対照の回帰成分.8310、粒子なし−.0596。
- 6終端の保持率.90233、7 f0の別GOP .89082、実f1〜3は.88771、.90350、.8968。実f1〜65の平均.91390、最も大きな隣接差はf47の.01774。試写の先頭48枚で符号量を変えた設定は使わず、[静止時の16候補](../../assets/v4_retake_assets/scene07/still01/qa/gop.json) から選んだ steady を全長に適用。
- f450〜452 の保持率は.9719、.9850、.9594。高域標準偏差の復号−原画は+.0153、+.0160、+.0144。画面平均Yは31.033、30.986、30.968。IDRのf451で通常粒子の保持低下は確認されず。火星の縁や色の細部には圧縮差がある。Q値の部分変更や原画差替えはしていない。

## 画と運動の検査

- [動作](../../assets/v4_retake_assets/scene07/final01/qa/cast.json) と [承認した光線と限界値](../../assets/v4_retake_assets/scene07/motion04/limits.json)。全561時刻で頭、金面と殻、機体中心の変位差0、頭部の正規化行列差最大1.99×10⁻⁷。頭の向きは約30.21°戻り、最高51.76°/s。首支点の誤差は最大.0611mm、合焦差最大28.56mm、船殻・ガラスとの余白は最小.2168mと.1634m。手元と首・関節の詳細および殻の内部で残る重複は [静止時の検査と制約](still01.md) を参照。全身の接触計算の再実行はせず、同一の演技・形状・評価状態と露光時刻を照合した。
- 月面から機内への二光路はf70〜115で一台のカメラから同時刻に評価し、重みはf69の0からf116の1へ単調。傷、暖点、内側の青い表示灯を拡大。f108/121/140で計器を消した対照との反射域の平均絶対差は原画33.39/31.14/27.75、復号33.17/30.95/27.58。内布なしのf108/121/135で原画2.84/3.06/2.97、復号2.49/2.76/2.63。暖点が移動してもボディと固定環は同じ輪郭で続く。
- 金面の重心を追った90×75mm半径の楕円でf135〜161の隣接差最大は原画.64074、復号.66676、v3 .64509、いずれもf155。復号は目安.67に近い。中心の狭い円は動く反射により最大1.358。f159→160 は36標本だけなら13.257→13.290、72標本だけなら13.710→13.670。本線の72→36切替で−.419、復号−.408。暗部は標本数の影響が残る。同時に窓上部の星背景の復号Yは2.762→3.008、左壁は5.238→5.333。固定した窓の奥やヘルメット全体が同時に暗くなる現象は見当たらない。[別標本](../../assets/v4_retake_assets/scene07/final01/qa/sample_control.png) ／ [実測窓](../../assets/v4_retake_assets/scene07/final01/qa/tracking.json)。
- 船の時刻はu=f+40。カメラはf206で3.55枚遅れ、f277で4枚先行。時計の進みは.7894〜1.2033、窓への注視遅れ1.5枚、火星への遅れ2枚。船名、窓枠、翼の前後を追跡。f205〜208の航法灯は2.277、11、19.723、22W。Y≧250の白は原画最大.1772%でf206、復号.1764%でf207。f203〜214で灯の窓外に該当画素なし。復号の全画面Yは88.10、87.17、86.41、85.83と連続して下がる。
- 3本の噴流軸は画角にf288、289、285から入り、f301〜540の全240枚で3軸を計測。復号の各軸で喉付近の最高Yの最小値219.89、218.77、217.92、青−赤の最大値の最小は79.38、76.01、85.00。画外に出る尾の長さは3軸で異なる。[消灯対照](../../assets/v4_retake_assets/scene07/final01/qa/nozzle.json) の3軸共通の二階差はf380で20.89、口から1.625mのベル縁。開口縁を除く区間の最大は11時刻で1.39、f380では.660。拡大では青白い尾を横断する縞は見当たらない。
- 復号の空を再投影した153組63,937候補で、候補6以上の各組の7px窓平均変化の95百分位は最大1.66。最も明るさが変わったf445→446の星は1画素ピーク113.34→76.28、背景を引く7px窓積算397.21→331.93。原画でも113.55→76.34、405.46→337.05で、次のf447は104.6、366.1。星が数画素にまたがると点の強さが変わる。小さなまたたきが残る可能性あり。IDRに先行し、10倍の追跡画で点自体は消失していない。銀河の凹凸も含む候補数。
- f459〜533の円盤高.93276〜.93928H。f503の題字差分は幅496px、中心(640,333.5)、基準線365。f474〜545の72枚で±2pxのテンプレート追跡にずれなし。f533〜560は余弦で線形光量を落とし全28枚の平均Yが原画・復号とも狭義単調減少。f559/560の復号Yは.12062/.08260、最終Y最大2、RGB最大3。フェード係数0で原画のRGBには0〜1の量子化残差がある。映像末尾を黒画像で差し替えていない。
## 採用原画と実績

[承認入力](../../assets/v4_retake_assets/scene07/final01/approval.json) ／ [静止との一致](../../assets/v4_retake_assets/scene07/final01/reuse.json) ／ [撮影全光路](../../assets/v4_retake_assets/scene07/final01/qa/capture.json) ／ [採用560枚の秒数](../../assets/v4_retake_assets/scene07/final01/qa/cache.json) ／ [標本別の比較](../../assets/v4_retake_assets/scene07/final01/qa/delivery_check.json)

- [設計](design.md)、[静止01](still01.md)、[試写01](preview01.md)、[独立審査の承認時点](review.json)。6試写・本番、7静止・試写の8,421ファイルをSHA照合。撮影は完全直列。Blender 5.3.1、Apple M5 Pro、Cycles Metal、OpenImageDenoise GPU、GPU合成、Light Tree有効、Persistent Data無効、AgX Medium High Contrast。中央露光.5枚、seed 0固定、直接13・間接6クランプ。灯の実送信数は月面1、機内11、f136から12、f154から14。
- セットを別起動し [全561時刻](../../assets/v4_retake_assets/scene07/recheck01/evaluated.json) の撮影前状態、実投影、物体、レイヤー、粒子、光学を照合。静止の本線382時刻のうちf0は新規撮影。残る381枚は状態・再評価・撮影スクリプト・入力・実ログ・PNGとJSONのSHAを検証してそのまま複製した。source.jsonは14入力中4行の順が変わる。キーと値が完全一致し、承認時の順に戻すとバイト列も一致。両方の元ファイルのSHAを保持。capture_origins.json の元グループ main は本番台帳で source_group とし、配置先を frames と記載。試写の画素は採用していない。
- 別起動でのf0と14枚の抜取でY絶対平均差最大.02454階調。逆順28枚は最大.02447、20px区画で最大.14410。状態は同一でもGPU再計算の微差がある。再開時にf0・175・177と追加の451のSHAを照合し二重撮影なし。撮影ログで本線606光路、対照込み703光路のパストレースとデノイズがすべて同じM5 Pro Metalであることを確認。起動時間とQAは下表に含まない。

| 本番区間 | 上限/下限 | 適応閾値 | 枚数 | 光路数 | 実秒 | 秒/枚 |
|---|---|---|---:|---:|---:|---:|
|1〜16|36/8|.024|16|16|56.210|3.513|
|17〜69|72/16|.015|53|53|252.338|4.761|
|70〜115|72/16|.015|46|92|556.359|12.095|
|116〜159|72/16|.015|44|44|331.442|7.533|
|160〜249|36/8|.024|90|90|374.388|4.160|
|250〜560|40/12|.024|311|311|1262.196|4.059|
|採用合計|||560|606|2832.934|5.059|

静止採用381枚の元実績2110.941秒、新規179枚721.993秒。採用時刻中央値4.141秒、最長13.610秒。対照とガード89枚465.715秒は除外。今回の新規撮影は対照込み268枚1187.708秒。

## 符号化・末尾・制約

- [レシピ](../../assets/v4_retake_assets/scene07/final01/qa/encode.json) は libx264 medium CRF8、`keyint=450:scenecut=0:mbtree=0:ipratio=1.0:pbratio=0.94387:zones=0,0,b=1.68179/1,559,b=2.0`。SAR1、16:9、YUV420p、TV、原色・行列BT.709、伝達IEC61966-2-1。I/P/Bは2/209/349。全560枚の表示PTS・色・YUV MD5・RGB SHAと原画を検査。560固有。Y絶対平均差.47968階調、最大.73007。静止由来の381枚は採用元との差0。試写と本番は解像度・標本・投影丸め・粒子画素を除いた両撮影状態が全件一致。本番を試写画素数にLanczos縮小したY絶対平均差は原画1.555、復号2.022。復号の最大区画差18.24はf144の金面の小さな計器像と縁付近。
- [無再圧縮の検証](../../assets/v4_retake_assets/scene07/final01/qa/codec/copy.json) では6本番360枚と7本番560枚を `-c:v copy` で連結。両本番と試験連結の全SPS/PPSは一致。Annex BのVCLスライス連結SHA-256 `7c8e7021dc550505dd61daf9804792c5022fd9cd3f804acf3102e26b7f0c6c22` が元2本の順次読出しと一致。920枚のPTSは連続し、色、SAR、I/P/B種、全表示YUVおよびRGBがそれぞれ元本番と一致。FFmpeg通常と等速読出しを照合。等速の実時間は本作18.253秒、境界.643秒、6＋7が30.262秒。先読みを含む。
- [handoff.json](../../assets/v4_retake_assets/scene07/final01/handoff.json) は最終画を相対時刻0で明示した。G3235、通し添字3234、時刻107.8秒。f544〜561.875の1/8刻み144時点、船・カメラ・窓・火星の時計、姿勢・実投影・光学変化、188物体と65骨の末尾8時点、最終照明、反射・噴流、原画と復号SHA、ソースを保持。最終露光は559.75〜560.25。f560の世界位置(−4636.670,−167.346,1146.122)、レンズ36.95mm、中心差分速度(−170.977,−40.582,91.289)m/s。後続なし。最終黒の両側1/8枚は承認した線形キーを使用。左右の実勾配差は速度.367253m/s、角速度.00004154rad/s、焦点.234375m/sで、片側3点差分と直前1枚の平均速度も別に記録。ここはC1接続の対象外。前作からの継ぎ目f0の実C1は前述の通り。
- 独立審査と監督採否、有人の等速全編視聴は未実施。6＋7は互換確認用で、全7作の結合とマスター作業は未実施。アプリ・iOSに変更なし、アプリテスト未実施。

## 再現と再開

同じディレクトリ構成の別作業コピーを使い、承認した6本番・両試写・7静止、motion04等の測定、既存の撮影入力とソースを固定する。approval.json は本番審査前のreview.jsonを参照する。追記後は当時の承認記録を使用する。新規作業コピーではfinal01とrecheck01を空から作成。撮影済み工程を再開する場合、同一の引数で撮影を再実行すると完了フレームを照合しスキップする。撮影ログに追記されるので確定済みの本番ディレクトリでは行わない。全工程は順番に実行。

```sh
cd tools/previs_onecut
set -e
P=/opt/homebrew/bin/python3.14
D=retake_v4/scene07
LIB="$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv"
PYTHONPATH="$LIB" "$P" -B "$D/accept07.py" final01 native
"$P" -B "$D/base07.py" shoot07_local final01 native 'frames:0,175,177;pick:1,16,17,69,97,116,121,159,160,206,301,389,494,560'
"$P" -B "$D/base07.py" recheck07 recheck01
export PYTHONPATH="$LIB"
"$P" -B "$D/native07.py" final01
"$P" -B "$D/native07.py" final01 shoot
"$P" -B "$D/intake07.py" final01
"$P" -B "$D/match07.py" final01
"$P" -B "$D/rate07.py" final01 steady
"$P" -B "$D/stream07.py" final01 steady
for step in connection07 stock07 sensitivity07 screen07 rush07 audit_movie07 detail_movie07 delivery_check07 compat07 deliver07 native_details07 audit_movie07
do
    "$P" -B "$D/$step.py" final01
done
```

最初のaudit_movie07が抜粋用の測定点を作る。最後のaudit_movie07で全資料を署名し、validation.jsonに記録する。
