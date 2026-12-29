# AURORA の外装と往復の連続性

[V7 の上映版](../README.md#基本の編集から上映まで) は [Refined の目録](../../assets/v7_retake_assets/hull/Refined/index.json)を使う。以下の Hull01 全569枚を収めた `Selected` から、遠い翼の格子が目立つ第1章 G221〜254 の34枚を [Integral02 の露光](optics/README.md) に差し替えた。再撮影では先に Hull01 を揃え、次に[光学系の検査と再撮影](optics/README.md#再検証)に進む。

主題は、星の前を通過した船が後半でも同じ機体に見えること。翼の根元の銀箔、太陽電池の青、白い居住区が画面で接する箇所を優先した。編集用の通算番号は [clock7.py](../clock7.py) の G、旧原板の番号は章内 F で照合する。

| 章 | 章内 F | V6 上映 G | V7 上映 G | V6 の原板 | 連番枚数 |
| --- | --- | --- | --- | --- | ---: |
| 1 | 61–79 | 61–79 | 61–79 | scene01/final01 | 19 |
| 1 | 80–254 | 80–254 | 80–254 | cladding32/cladding32F2 | 175 |
| 7 | 185–270 | 3081–3166 | 2825–2910 | scene07/masterV6_01 | 86 |
| 7 | 271–559 | 3167–3455 | 2911–3199 | scene07/aurora30D2 | 289 |

第7章の撮影票にある G は原版の撮影時計 F＋3040。現像時に V6 上映時刻 F＋2896 と V7 上映時刻 F＋2640 を照合する。シャッター前後の露光、乳剤・フィルム粒子の時計、画角、機体の姿勢や推力は原板を引き継ぐ。

## 本撮影の受け入れ結果

2026-12-29 に Proof02 の設定を承認し、Hull01 を Blender 5.3.1 と Apple M5 Pro の Metal で撮影。排他開始から終了まで34分7.58秒。[納品目録](../../assets/v7_retake_assets/hull/Selected/index.json) の569枚と [撮影記録](../../assets/v7_retake_assets/hull/Selected/receipt.json) を [受け入れ検査](../../assets/v7_retake_assets/hull/Selected/qa/acceptance.json) で照合した。目録の SHA-256 は `1b199b1543b7806e2144860ba82f147b904619220db5eb14c949e4b05389c36f`。

- [原寸3版比較](../../assets/v7_retake_assets/hull/Selected/qa/folds.png) と [第1章](../../assets/v7_retake_assets/hull/Selected/qa/surface-1.png) ／ [第7章](../../assets/v7_retake_assets/hull/Selected/qa/surface-7.png)。S1 F90 の肩の3点は221・200・230。S7 F262 で輝度245以上は182画素、255は0画素。光の帯の中にも折れと圧延筋が残った。S7 F331 と F405 は主噴流の白い芯3本と青い裾を確認し、既存の測点で各色の差は最大1階調。
- 同じ撮影条件での試料13枚との平均絶対差は最大0.0132階調。2階調を超えたのは S1 F99 の y=236、x=1021–1024 の4画素で、最大9階調だった。試料を本撮影へ混ぜず、すべて Hull01 のコマを採用した。
- [6接続](../../assets/v7_retake_assets/hull/Selected/qa/joins.json) で隣接平均絶対差の変化は最大0.064階調。[連番内567区間](../../assets/v7_retake_assets/hull/Selected/qa/steps.json) も最大0.138階調で、静止や飛びを認めなかった。箔の6,848点で2コマ・3コマ周期が出た最大点数は S1 が V6 の41・132から31・122へ、S7 が55・140から33・118へ減った。2コマ周期の一部は振幅が増えたが、[S1の再点検](../../assets/v7_retake_assets/hull/Selected/qa/recheck-1.png) と [S7の再点検](../../assets/v7_retake_assets/hull/Selected/qa/recheck-7.png) で面の明滅は見られなかった。各列の上が V6、下が V7。末段は部材の投影範囲外で最大差が出たトラスと噴口の周辺を示し、3行目は絶対差6倍。
- 音付きの [S1局所試写](../../assets/v7_retake_assets/hull/Selected/qa/flight-1.mp4) と [S7局所試写](../../assets/v7_retake_assets/hull/Selected/qa/flight-7.mp4) は全624枚の復号後も重複なし。輝度 PSNR 最低値は45.83 dBと46.32 dB。映像と音声に欠落や余剰標本はなく、時刻のずれは0標本。全画面の等速再生・実聴と全編の最終調色後の評価はこの検査の対象外。
- 次回は S7 F262 の銀箔が HDR ディスプレイや再圧縮後にも明るすぎないかと、S1 F231–232 で遠ざかる翼の細線を実機で確認する。[翼の3倍表示](../../assets/v7_retake_assets/hull/Selected/qa/distant-1.png) では V6 と同じ位置で格子がわずかに浮く。

## 質感

[coatings.py](coatings.py) は `AUR_silver_MLI`、`hab_A`、`hab_B` と4枚の翼だけを対象にする。他の物体と材質が共有されていたら処理を止める。窓、操縦士、船名、金帯、灯火、ノズルのメッシュと材質はそのまま。照り返しや間接光の変化はレンダーに含まれる。

- **銀箔**　[旧第1章の折り目](../../retake_v6/foil72/relief.py) を同じ円筒座標で第7章にも張る。1536×600 の展開図から周方向と軸方向の傾斜を取り、物体の姿勢に従って世界座標へ戻す。折り目の傾き係数は 0.84、折り込んだ谷は 1.00。谷の減光は最大25%、細かい圧延筋の強さは 0.51。第1章の大きな折り目と第7章の擦り傷を同じ面で読ませる。第7章は座標系が14.5倍なので、既存の3層のバンプ距離を実寸換算で照合する。
- **太陽電池**　Tripo 原本の線形 RGB から青成分の比率でシリコンセルを分離する。白い母線と取付金具には元の質感を残し、セルに限り屈折率1.46、粗さ0.167–0.248の薄い反射層を使う。長手方向の緩やかな面の差と入射角に応じて反射色が動く。
- **白い居住区**　原本の明度と金属度を組み合わせ、低金属度の塗膜、暗い目地、両端の接合部を塗り分ける。擦れる部分だけ艶を少し強め、目地は最大18.6%減光する。第1章の下地は第7章と同じ乱数種623、624の保護塗膜を使う。

## 再現手順

`tools/previs_onecut` から実行する。撮影に使う Blender は 5.3.1。重複撮影を避けるため、別設定の再撮影は新しいテイク名で行う。

1. Blender の描画を伴わない調査。両章の元ファイルから、部材ごとに面積比例で25,000三角形の UV を標本化し、材質とリンク構造を確認する。青い区画の面積比は元テクスチャの参考値。

~~~sh
blender=/Applications/Blender.app/Contents/MacOS/Blender
assets=assets/v2_gallery_models/_pipeline_runs
for scene in scene01 scene07
do
    "$blender" --factory-startup --disable-autoexec -b "$assets/$scene/colab_bundle/$scene.blend" --python-exit-code 1 -P retake_v7/hull/survey.py
done
"$blender" --factory-startup --disable-autoexec -b "$assets/scene01/colab_bundle/scene01.blend" --python-exit-code 1 -P retake_v7/hull/leaving.py -- test
"$blender" --factory-startup --disable-autoexec -b "$assets/scene07/colab_bundle/scene07.blend" --python-exit-code 1 -P retake_v7/hull/check_nodes.py
~~~

2. V6 最終版の現像と位置を照合。旧版の絵に V7 効果音を同期した対照用の試写も出す。

~~~sh
bash retake_v6/py.sh retake_v7/hull/develop.py control all
bash retake_v6/py.sh retake_v7/hull/review.py control
bash retake_v6/py.sh retake_v7/hull/preview.py control
~~~

3. [takes.py](takes.py) で選んだ13コマを本番と同じ解像度、シャッター、サンプル数で撮る。第1章は32サンプル、第7章は F249 まで36、以降40。各露光で Metal と GPU OIDN の実行ログを照合する。第7章 F271 以降は [aurora30 の D 系](../../retake_v6/aurora30/approach.py) の噴射とノズルを使う。初稿の原画があれば最後の比較も行う。

~~~sh
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v7/hull/run.py Proof02 both folds
bash retake_v6/py.sh retake_v7/hull/develop.py Proof02 folds
bash retake_v6/py.sh retake_v7/hull/review.py Proof02
bash retake_v6/py.sh retake_v7/hull/compare.py Proof01 Proof02
~~~

4. 試料を原寸で比較してから、別テイクで全コマを撮影。カメラ、露光、各時刻の状態、機材、素材の署名と原画 SHA-256 を照合する。`Selected/index.json` は G 順。各 `sha256` が `Selected/plates/{G:04}.png` の 1280×720、8ビット BGR の現像済み画像に対応する。再度フィルム処理をかけない。

~~~sh
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v7/hull/run.py Hull01 both all
bash retake_v6/py.sh retake_v7/hull/develop.py Hull01 all 3
bash retake_v6/py.sh retake_v7/hull/review.py Selected
bash retake_v6/py.sh retake_v7/hull/compare.py Proof01 Selected
bash retake_v6/py.sh retake_v7/hull/preview.py Selected
bash retake_v6/py.sh retake_v7/hull/accept.py Proof02
~~~

## 検査と限界

- 初稿 [Proof01](../../assets/v7_retake_assets/hull/Proof01/print/qa/surface-1.png) は `both picks` で29コマ、撮影184.59秒。傾き0.72、谷の減光18%では S1 F90 の輝度230以上が最大1368画素でつながり、S7 F262 の銀の肩も明るくなりすぎた。初稿のソースは `Proof01/code/` に保管し、2稿では谷の角度と深さを戻しながら銀箔の広い面の粗さを上げた。翼と白い居住区の設定は共通。
- 採用試料 [Proof02 の原寸比較](../../assets/v7_retake_assets/hull/Proof02/print/qa/folds.png) は左から V6、初稿、採用試料。撮影153.83秒。[測光結果](../../assets/v7_retake_assets/hull/Proof02/print/qa/folds.json) で S1 F90 の白は604と371画素に分かれ、S7 F262 の肩の輝度245以上は325から181画素に減った。同じ箇所のV6は58画素で、2稿でも銀の照りはやや強い。F279の箔の細部の標準偏差は V6 の12.1、初稿の12.3から12.5へ。青いセルを含む87×38画素のRGB平均は初稿と各色0.1階調以内の差だった。
- [旧原板の再現像](../../assets/v7_retake_assets/hull/survey/develop-all.json) は569枚すべてで V6 上映用 PNG と最大画素差0。試写用の旧原板は [第1章](../../assets/v7_retake_assets/hull/survey/control/qa/flight-1.mp4) と [第7章](../../assets/v7_retake_assets/hull/survey/control/qa/flight-7.mp4)。V7 の `sound/master.wav` から対応範囲を切り出している。
- [review.py](review.py) の `surface-1.png` と `surface-7.png` は左 V6、中央 V7、右は絶対差3倍。`pairs/` は左右原寸。`highlights.json` は V6 の [銀箔](../../retake_v6/reviews/silver07.md) と [噴流](../../retake_v6/reviews/aurora05.md) で使った同じ座標を検査する。
- `joins/` の各列は上 V6、下 V7。S1 の F61、80、255 と S7 の F185、271、560 の前後を照合。`distant-1.png` と `distant-7.png` は翼と3基の噴流を3倍表示する。
- `motion.json` はカメラと機体の行列で銀箔を逆投影し、同じ範囲64×107点を S1 の F98–161、S7 の F262–359 で追う。12コマ窓に含まれる2・3コマ周期の信号は移動や細線でも発生するため、明滅の判定には等倍画像と連番を併用する。展開面は円筒で近似し、前後の遮蔽やモーションブラーを含む。`coverage.json` の外側は対象物の投影矩形に24pxの余白を付けた範囲の外。
- [preview.py](preview.py) は前後の V6 原画を含め、S1 F49–272、S7 F161–560 の確認用 MP4 を作る。音声は48kHz、各フレーム1600標本、AAC の始終端を1024標本に合わせる。映像と音の全 PTS、復号した固有画像数、輝度 PSNR と圧縮後の同じ箔の測光結果を記録する。MP4 は本編の統合・最終承認に先立つ局所試写用。
