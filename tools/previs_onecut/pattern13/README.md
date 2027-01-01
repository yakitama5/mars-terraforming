# 『Dear Mars』第3章　パターン13

[進捗](../../../docs/opening-previs/TASKS.md) ／ [監督原稿と12枚](../../../docs/opening-previs/storyboard-pattern13/issue_71_comment.md) ／ [撮影原本](../../../docs/opening-previs/render-inputs.md) ／ [残る6章と第3章前後](../current/README.md)

V9 改訂1のうち、上映G1291〜2370の1,080枚を別テイクとして撮る。帆の表面に乗って船を発見し、航海士の目から吊り環と読み取りの指を経て灯へ寄る。海から工房へ炎を渡し、レンズの拡大像、研磨、月を捉える瞳と接眼部を一つの運動にする。月の高地へ入り、再び高度を上げてG2371で先の引きへ合流する。

## 時計と撮影担当

本撮影のサンプル上限は[撮影割り](schedule.py)に合わせ、海上128、工房160、窓辺128、月面256とする。分割した撮影でも、原画寸法を1280×720に、Blenderの時計を30 fpsに揃える。実際の上限、カラーマネジメント、撮影コードの版は露光ごとに `take.json` を参照する。

上映Gは1始まり。00:43:00から01:19:00の直前まで。撮影でもGをそのまま Blender のフレームに使う。表の両端を含む。寸法は月球がkm、それ以外はm。月面上の小さな形状は演出用。

| 露光 | 上映G | 枚数 | コード | 注視点 |
| --- | --- | ---: | --- | --- |
| Sea | 1291〜1710 | 420 | [海と甲板](sea/README.md) | 改訂1の帆の縫い目、月と主船、二孔、読み取り、船尾の灯火 |
| Bench | 1711〜2010 | 300 | [机と光学](bench/README.md) | 同じ気流の炎、手とガラス、天文学者の視線、研磨、柱 |
| Window | 2011〜2313 | 303 | [窓と鏡筒](window/observation.py) | 柱からの移動、観測姿勢、焦点を送る指、右眼、絞り環 |
| Camera | 2266〜2370 | 105 | [月面](optics/moon.py) | 対物レンズの先の満月、湾曲する地平線と衝突孔、改訂1への接続 |

G2266〜2313は二重露光。G2266から対物レンズの投影位置に合わせて別撮りの月を通し、ガラスを抜ける直前に屈折と反射を消す。1,128回の露光から1,080枚の上映原画を作る。12の番号は絵コンテ上の区分。照準と時代の移動を画面内で繋ぐ。撮影現場の時間の経過を、炎の接写と机の端の柱で省略する。

月を正面に捉えている間は太陽高度を83.5度に保ち、ガラスを抜けて近づく間に時間を進める。G2310までは[対物からの軌道](optics/path.py)を保つ。[低空飛行](optics/graze.py)で主孔へカメラを傾け、G2332の最接近で影が最も長くなる。G2353から元の軌道に戻す。[同じ月面の立体](optics/impact.py)の上をカメラが横にかする。元の月面へ戻すため、引きで解像できなくなる部分の細かい変位と光を徐々に減らす。現像では旧作の同名の光学処理と混ざらないよう、雲を用意する前にパターン13の光学系を読み込む。

## 撮影前と検証

`tools/previs_onecut` を起点とする。改訂1と同じ Blender、Python、FFmpeg、本人用原本に加え、[人物4点](../../../docs/opening-previs/render-inputs.md#パターン13の人物)が必要。途中の演出確認は640×360で行い、監督確認用は1280×720、毎秒30コマ。大きな画寸での全編撮影は承認後。

- `film.py` が読み込んだ制作コードと撮影条件を `take.json` に、カメラ・接触・入力の照合値を各コマの撮影票に記録する。資材は `assets/v9_retake_assets/Pattern13` 以下。出力名は英字で始め、変更時は新しい名前を使う。中断時は同じ撮影条件とコードで同じ範囲を指定する。露光済みの原画を照合してから続ける。
- `--blend` で画像を内蔵したセットを同じフォルダに残す。カメラと動きの確認にはセットを使い、光の変動、フレームごとの状態、レンダーの再現には Python を使う。机と窓、船上灯と蝋燭で共用するファイルは、そのファイルを使うテイクの撮影中に変更しない。
- `measure13.py` に `--room` を付けると、窓の実セットを組み、月の中心と外周8点、対物の中心と円周16点、天文学者の指と鏡筒、身体と記録台の距離を実測する。省略時は演者と撮影機の動きだけを検査する。
- `develop13.py` で現像し、`sound13.py` で効果音と音の編集票を作る。音は48 kHzステレオ。1コマ当たり1,600標本。圧縮前の対象外の区間は改訂1の波形と比較する。月面では音を引き、既存の夜の音へ渡す。
- `rehearsal.py` で前後を含む試写を作り、実時間の全コマ復号、静止画比較、音付き試写を併用する。全編統合は `current/edit.py` の上映順を引き継ぐ。V8 と改訂1の原画・撮影票・音は保持する。

## 修正と再撮影

`tools/previs_onecut` で次の順に使う。テイク名は例。すでに登録された出力先は変えない。制作機の設定は[改訂1の手順](../current/README.md)と共通。撮影の実行には Blender を使う。Mac以外での実行は、Blender の実行ファイルを環境変数 `PREVIS_BLENDER` で指定し、Metal がない場合は `--cpu` を付ける。

```sh
bash retake_v6/py.sh pattern13/produce.py GlassTest 2300
bash retake_v6/py.sh pattern13/produce.py GlassTest 2300 --run
bash retake_v6/py.sh pattern13/produce.py NewPrint all --check-code --run
bash retake_v6/py.sh pattern13/sound13.py NewSound
bash retake_v6/py.sh pattern13/concert.py NewScreen NewPrint NewSound
bash retake_v6/py.sh pattern13/concert.py NewScreen NewPrint NewSound --run
```

- 初めの2行は細部の確認用。G2300は鏡筒と月面の2枚を撮る。最初の行で計画を表示し、2行目で撮影し、現像・照合して上映表を作る。Gの範囲を指定する場合は `1709..1712,2010..2012` のように書く。
- 3行目は新たに36秒すべてを撮る場合。完了済みの露光は `--reuse sea=SeaTake --reuse bench=BenchTake --reuse window=WindowTake --reuse moon=MoonTake` のように担当別に指定できる。撮影条件と内蔵画像付きセット、上映G、露光・現像原画の照合値を検査する。`--check-code` は撮影後にコードが変わっていないことも検査する。
- 4行目は全編の音声を新調する場合のみ。原音の位置、摩擦の計算、パンと音量は [sound13.py](sound13.py) と [acoustics.py](acoustics.py) から辿る。
- 最後の2行は全章の照合と書き出し。V8と改訂1の原画、第3章の現像済み1,080枚、全編の音声を直接読む。`Show` に音付き本編、無音本編、章付き軽量版と上映表を作る。パターン13内だけをさらに修正する場合は両行に `--replace assets/v9_retake_assets/Pattern13/Print/GlassTest/index.json` を加える。範囲外の修正は従来どおり `current/reshoot.py` で撮り、同じ2行に `--other assets/current/テイク名_order.json` を加える。複数の上映表を渡す場合、同じGを二度修正する指定は拒否する。
- `bash retake_v6/py.sh pattern13/excerpt.py NewScreen --run --check` は上映済み順の原画G1231〜2550を使う44秒の試写。新しい36秒の前に2秒、後に6秒を残す。全編の浮動小数音声から切った2,112,000標本と、部分試写の圧縮前の音声の一致を検査する。
- 監督の通し確認前は720pを維持する。承認後の画寸変更は全4,504枚の同一画寸の登録が必要。


## 仮組みと窓辺

[作業台の検査](bench/audit.py) でG1711〜2010の手と布、炎、風防、光学面を計測する。研磨したレンズは[G1985で下受けに載せ](bench/saddle.py)、指の圧をゆるめて縁に沿って手を離す。口金の先端から32 mmの位置で仮合わせする。締結は手前の柱を横切る間の時間省略に含める。G1711〜1743の炎に対する指の遮りは `flame_screen` に残す。炎の底から先に複数の直線を引き、撮影機の位置から手の表面までの交差を数える。光学転換の二像は[光路の検査](bench/rays.py)で実炎と風防の反射へ逆に辿る。人の目で読む炎の形、反射の強さ、像が残る時間は動画で確認する。

[窓辺](window/observation.py)では右眼を光軸へ入れ、覗いている間は左眼を閉じる。発見の瞬間には瞬きで表情を隠さず、瞼と眉を上げてから息を吸う。手元から暗い筒へは、カメラと筒口の距離、前腕と鏡筒、角膜と接眼部の余裕をそれぞれ検査する。

[窓の光路と撮影票の照合](window/review.py)は、撮影と同じ Blender と本メッシュで工房を組み直す。最初の250コマは窓の外に月が見えるか、鏡筒内に遮蔽がないか、覗いた眼が外れていないか、指が金具に入っていないかを動作の区間ごとに調べる。離れる右眼は2 px間隔で撮影機から光線を飛ばす。屈折と睫毛の透過は含まない。G2261以降の対物面と月への接続は現像後の画で判定する。

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P pattern13/measure13.py -- RoomCheck 2011..2260 --room --full-mesh
bash retake_v6/py.sh pattern13/window/review.py WindowTake RoomCheck --hold
```

新08〜10の窓では、横顔から光軸までを[撮影機の動き](window/tracking.py)と[演技](window/observation.py)で合わせる。右眼が接眼部に合うG2135のあともG2145まで月、鏡筒、横顔を同時に残す。気づきは手よりも先に瞼、眉、口元に出す。目元から離れたら頬をかすめ、接眼部の手前で撮影機を止めずに絞り環へ進む。

[窓の検査](window/review.py)の `--hold` はG2038〜2145の月の全周64点と上映枠、月と対物の背景各9点、G2154〜2237の壁の抜け、G2241〜2259の接眼環の拡大率を調べる。月の縁は歪み補正前のカメラ投影で判定する。壁が背景を覆うG2157〜2236の80コマは全画面を調べる。その前3コマと後1コマは、画面右に本来の夜空が映る。石枠の投影に露光中の横移動と被写界深度によるぼけの分を加味し、左の壁だけを検査する。検査幅と窓側の透明面積を撮影コマ別に記録する。撮影票と別計測の値は、G2232以降、伸縮筒から1 mm超離れた手の指別距離に限り1 µmの丸め差を許し、当該コマと差を記録する。接触判定、最短距離、姿勢は完全一致が必要。

合焦環を回す版は `window/review.py` に `--adjust` を付けて、指腹が当たっている間の環の角度と接眼筒の移動量、停止後の開瞼を照合する。工房は `bench/review.py` の `--survey` で別に測った300コマの姿勢と露光時の両眼、指、手首、肘、レンズを突き合わせる。G1866〜2002では布と研磨皿、机のすき間を測る。検査のやり直しは保存した JSON と比較し、値が変わった場合は前の測定票を残して止める。

[手元と効果音の同期](sync13.py)も同じ制作機で調べる。次の例の順に、音、海上の本撮影と `audit.json`、工房の `contacts.json`、窓の `theatre.json`、検品記録名を渡す。音の配置と波形を原音から再現する。指針、研磨皿、下受けは最初の接触と効果音のピークが1コマ以内かを測る。布と指の擦れは、こすっている間と金具から離れていく間で判定する。画を見ながら聴くときは、風や海の奥から聞き取れるか、月に寄って空気の音が消えるかを確かめる。

```sh
bash retake_v6/py.sh pattern13/sync13.py FoleyTake ShipTake ContactCheck RoomCheck CheckTake
```

## 人物と撮影セットの確認

新しい人物は [Tripoで8Kを生成](../../../docs/opening-previs/render-inputs.md#パターン13の人物)。撮影では、色8192×8192・法線と粗さと金属度4096×4096の4枚を持つ原本の形状へ変形ウェイトを移す。軽量版の外観を取り込まない。顔の表情、角膜、接触する左右の手、袖口と細毛はBlenderで作り込む。

下記の名前を実際の担当名とテイク名に置き換える。保存時と別のプロセスで読み込む。外部画像・ライブラリ、リグと表示形状、実際のシェーダー出力につながる埋め込み画像を原本と照合する。眼の検査は1コマごとに撮影位置からまぶたと肌の重なりを測り、おおよその投影面積を出す。目が見えない原因を探す補助手段で、前景の遮りや最終的な表情は動画で判断する。

```sh
python3 -B retake_v6/serial.py /Applications/Blender.app/Contents/MacOS/Blender -b -t 6 -noaudio --factory-startup --disable-autoexec --python-exit-code 1 -P pattern13/inspect_set.py -- ReopenA Sea/SeaTake Bench/BenchTake Window/WindowTake Camera/MoonTake
python3 -B retake_v6/serial.py /Applications/Blender.app/Contents/MacOS/Blender -b -t 6 -noaudio --factory-startup --disable-autoexec --python-exit-code 1 -P pattern13/eyeplate.py -- EyesA Sea/SeaTake 1487,1548,1565
```

[天文学者の毛際](people/elder.py)は、肌の赤みと白髪の色を使って額の毛の太さと長さを加減する。毛を植えるときだけ8Kの色から小さい見本を作り、その場で破棄する。撮影用の材質には8K原本を使う。接眼の内部では、[手前の筒](optics/barrel.py)にも旋削跡を置き、[現像](develop13.py)で対物の縁に小さい色のずれを残す。窓と対物の内側の星は同じ[星野](sea/sky.py)を撮影機の向きと画角に応じて投影する。

## 地平線と引きの検査

[対物と月縁の確認](optics/limb.py)は `bash retake_v6/py.sh pattern13/optics/limb.py NewPrint` で行う。G2307は月の上端と下端が露光原画の外へ出始める。屈折による縮小はその前に終え、上下端に月を含む原画では適用しない。G2307〜2309の上下26行を調べ、細部が縦に引き伸ばされていないか照合する。G2315の暗部を半径1,737 kmの球に投影し、G2321までの位置、画面内の点数と明度も残す。岩の高さと局所の影はこの近似に含めず、実際の映像と併せて評価する。

`bash retake_v6/py.sh pattern13/optics/review.py NewPrint` でG2314〜2347について、撮影票のカメラ姿勢と注視点、露光・現像原画の照合値を調べる。地平線は明るさで区切ると影まで空に入るため、露光原画のアルファから測る。画面上端から地面までの距離が中央値36画素以上の区間、月の基準球からの高度、太陽高度、地面の明暗を `horizon.json` に残す。部分試写に限り `--samples` で存在するコマを測れる。連続性の検査は省かれる。

## 本編と部分試写の検品

[全編の照合](verify13.py) は原画と復号画、音の対応を検査する。試写では上映用の音付きMP4そのものを通常の速さで再生する。以下はMac用。環境変数 `MOVIE` に音付き本編の絶対パスを渡す。試写ごとに未使用の検品名を使う。部分試写は末尾の `1` と `4504` を開始Gと枚数に置き換える。44秒版は `1231` と `1320`。

```sh
base="$PWD/assets/v9_retake_assets/Pattern13"
proof="$base/Check/ScreenTest"
mkdir -p "$proof"
swiftc -O -parse-as-library pattern13/theatre.swift -o "$proof/player"
"$proof/player" "$MOVIE" 1 "$proof/show" --window
bash retake_v6/py.sh pattern13/projection.py "$MOVIE" "$proof/show" 1 4504 "$proof/projection.json"
bash retake_v6/py.sh pattern13/verify_screen.py "$MOVIE" 1 "$proof/seek.json"
bash retake_v6/py.sh pattern13/movement.py "$MOVIE" 1 "$proof/movement.json"
```

- [試写機](theatre.swift) は等速表示中にAVPlayerから受け取った表示時刻と、音量調整前の再生音を記録する。スピーカーも使うときのみ `--room` を付ける。標準では出音を止め、聞き取りには採取した `tap.f32` を左・右の順、48 kHz、32 bit浮動小数点で使う。マイクや他アプリの音は取り込まない。
- [試写の照合](projection.py) は時刻の抜けと重複、再生速度、左右別の再生音を検査する。音の相関は1秒ごとに計算し、最後の端数も含める。無音の区間は差の大きさで調べる。プレーヤーからの受け取りを記録するもので、物理ディスプレイ上の全更新や音響機器の特性までは測れない。
- [動きの検査](movement.py) は、連続する2コマの移動と、前後の両方から予測しにくい1コマの明滅を計測する。512×288で往復追跡し、対応のよい範囲で明暗の差を計算。位置と速度は1280×720の画素に換算する。最も大きな変化と前後6コマに比べて飛び出した変化を選び、該当の上映Gへ戻って原因を確かめる。重なりや速い接近では追跡を失うため、数値だけで採否を決めない。検査前に人工の移動画を使い、速度、重複、明滅とその位置を検証する。
- [独立レビュー用の読取](movie_review.py) は指定した1本のみに限定する。Claude Codeへ渡すMCPの `screen` は本編の上映G、枚数、間隔で復号した画と音量の推移を表示する。上が左、下が右。発行したページの識別子は同じ実行環境で `bash retake_v6/py.sh pattern13/movie_review.py "$MOVIE" 1 --verify 1540 20 1` のように再検査できる。レビュー担当が実際に音を聞いたとは扱わない。
- レビューの照合には環境変数 `REVIEW` に新しい検査名を入れて本人用の `Reviews/$REVIEW` を作り、サーバー起動時だけ `--record "$REVIEW"` を追加する。検査名は英数字と `_`、`-` を使う。成功した読取ごとにフレーム範囲と波形付き画像のSHA-256を記録する。同じMP4で `--repeat "$REVIEW"` として再現を検査できる。Claude CodeのJSON応答を同じ場所の `review.json` に受け、[照合プログラム](critic.py)を `bash retake_v6/py.sh pattern13/critic.py "$MOVIE" 1 "$REVIEW" "$proof/review.json"` として動かす。提示されたコマと、回答が識別子で参照したページのコマを分ける。照合に通っても、指摘の解消や作品の承認を意味しない。
- 同一の本編について複数の検査を行ったときは、上の照合で出力を別名にして末尾に `--also` と残りの検査名を付ける。本編、新01〜12の全体、各カットごとに、提示および回答内で参照された枚数を重複なく集計する。画像の提示がない部分も上映Gで残す。音付き部分試写は別の映像として扱う。
- [表示検査の試験](verify_screen.py) は欠落・時間ずれ・左右入れ替え・音の変化を検出できることを確認し、頭出しによる抽出結果を先頭からの順次復号と全画素で照合する。一連の検査とは別に、等速での間、動線、感情のつながりと効果音を評価してから監督に回す。
