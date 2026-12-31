# V7 月面の接写と回り込み

章6 F1〜360 は通し G2281〜2640、30fps の12秒。旧版の [suit54B](../../assets/v6_retake_assets/scene06/suit54B/) を比較元とする。V6のシーン、FBX、旧原画を書き換えない。V7の煙は前章と共通の仕上げで重ねるため、月面の生原画では全コマとも旧発射場の発光を0、透過を1に固定した。Cycles の光学、AgX、ゲートの粒状感は残した。[実装前の設計](../design/README.md)と、[現像・録音・試写の手順](../README.md)を参照。

## 採用カット

| 章内 | 通し | 使用テイク | 枚数 |
|---|---|---|---:|
| F1〜5 | G2281〜2285 | 本編は煙だけ。原画試写では横移動の連続性を確認するためSlide01を使用 | 5 |
| F6〜87 | G2286〜2367 | [Slide01](../../assets/v7_retake_assets/lunar/scene06/Slide01/frames/) | 82 |
| F88〜96 | G2368〜2376 | [Landing01](../../assets/v7_retake_assets/lunar/scene06/Landing01/frames/) | 9 |
| F97〜178 | G2377〜2458 | [Retreat02](../../assets/v7_retake_assets/lunar/scene06/Retreat02/frames/) | 82 |
| F179 | G2459 | Landing01 | 1 |
| F180〜343 | G2460〜2623 | [Traverse01](../../assets/v7_retake_assets/lunar/scene06/Traverse01/frames/) | 164 |
| F344〜360 | G2624〜2640 | Landing01 | 17 |

冒頭でカメラを3.5mmだけ横に移動し、F87.5で元の位置に戻す。F94で旗が接地し、F101.25まで寄りを保つ。F179では前後のカメラの露光が重ならない。通話では手と紋章を優先し、周回では全身と影を見せる。F344から先は第7章につながるカメラを共有する。

[上映用の現像](../finish/grade.py)では、F6〜28 は煙の Key05 と Slide01 を合成する。復元資料の `records/order.json` ではこの23枚を `take=Key05`、`underlay=Slide01` と記録した。F29〜87 の59枚は `take=Slide01`。

## 採用版の検査結果

[採用版の原画試写](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat02_Slide01_Traverse01/qc/lunar.mp4) ／ [統合検査票](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat02_Slide01_Traverse01/qc/qc.json) ／ [試写 ZIP](../../../../docs/opening-previs/render-inputs.md#v7-試写版の復元) 内の音声付き抜粋 `clips/Dear_Mars_v7_Moon.mp4`

- 12秒の原画試写は全360枚が異なり、PTSの誤差は0。原画から復号後までのRGB平均絶対差の最大は2.08階調。[接続画像](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat02_Slide01_Traverse01/qc/joins.jpg) と[復号結果](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat02_Slide01_Traverse01/qc/preview.json)
- 露光の変更後も竿の先端はF90に入り、F94で接地、F114で人影が入る。最大速度3.359 m/s。金の刺繍の面積変動は95パーセンタイル0.966%、最大4.462%。F360の余白は8.73 pxで、次の章へ続く寄りの中で旗が右端へ抜ける。第7章との原画のRGB平均絶対差は前10.68、境界10.80、後10.88階調だった。
- 試写室の抜粋は煙が晴れた G2309〜2660 の352枚。[煙と次章を含めた制作中の試写 Luna03](../../assets/v7_retake_assets/tests/Luna03/clips/Dear_Mars_v7_Moon.mp4) は G2257〜2672 の416枚。煙で隠す最後の発射場から、旗を刺し、飛行士の通信を経てバイザーが迫るまでを確認。旗の接地と空が画面に入る瞬間を、前後のコマ、波形、試写の順で確認した。

## 再撮影の順序

1. [地形と基準撮影](#再撮影)で Landing01 を全360枚用意する。以下の比較ではこれを A と呼ぶ。
2. [横移動の Slide01](#冒頭の横移動の比較)（D）、[引きの Retreat01](#引きの比較)（B）、[周回の Traverse01](#通信から全景への回り込みの比較)（C）をそれぞれ A と比べる。
3. [飛砂の露光](#飛砂の露光)で B の軌道を引き継ぎ、Retreat02 を撮る。F97〜178 の82枚すべてにこのテイクを使う。
4. [採用区間を合わせた検査](#採用区間を合わせた検査)で章内の原画を照合し、[発射場と共通の煙](../pad/README.md#氷片と煙)を重ねた後に本編で接続を確認する。

## 最初の撮影 Landing01

[代表コマの抽出](review_pack.py)と [cross.json](../../assets/v7_retake_assets/lunar/scene06/Landing01/qc/cross.json) の説明は Landing01 専用。F104「左上から人影が入る」はこの撮影での位置を示す。採用した引きでは [F114 が影の入り始め](#採用版の検査結果)になる。

[原画](../../assets/v7_retake_assets/lunar/scene06/Landing01/frames/) は4桁の章内番号で、F1〜360のPNGと線形原画、各露光の記録を同名で残した。V6との比較は[接写](../../assets/v7_retake_assets/lunar/scene06/Landing01/qc/entry.jpg)、[引き](../../assets/v7_retake_assets/lunar/scene06/Landing01/qc/pull.jpg)、[通信と周回](../../assets/v7_retake_assets/lunar/scene06/Landing01/qc/orbit.jpg)の順。[代表28コマの索引](../../assets/v7_retake_assets/lunar/scene06/Landing01/qc/cross.json)には通し番号、秒、撮影条件、浮遊粒子数とファイルの照合値がある。

[単独試写](../../assets/v7_retake_assets/lunar/scene06/Landing01/qc/lunar.mp4)は追加現像と音入れの前の12秒。[復号結果](../../assets/v7_retake_assets/lunar/scene06/Landing01/qc/preview.json) で1280×720、30fps、360コマすべて異なる画像、PTS誤差0を確認。sRGB伝達、BT.709原色と行列、リミテッドレンジ。原画と復号後のRGB平均絶対差は最大1.90階調。

[原画の検査結果](../../assets/v7_retake_assets/lunar/scene06/Landing01/qc/qc.json) は接地F94.00000048、露光始端と終端で先端と地面の間隔が+4.93mmから−5.28mm。左端の暗部の連結領域が画面の0.4%を超えるのはF105。F136〜344で金刺繍の上端と右端の最小余白はV6の0.11pxから58.24pxへ増えた。見かけの面積の1コマごとの変化は95パーセンタイルで1.48%から0.78%。重心移動は同じ統計量で0.77mmから0.78mmとほぼ同じ。

[第7章とのつなぎ](../../assets/v7_retake_assets/lunar/scene06/Landing01/qc/handoff.jpg)で、前・境界・後の隣接画像のRGB平均絶対差が10.68、10.80、10.88階調。F360をV6単体と比べると0.020階調。AではF120のブーツの進入が1コマの平均絶対差35.05階調で最大だったため、引きの別案を撮る。

## 演出と検査の基準となるA

| 区間 | 実装 | 検査 |
| --- | --- | --- |
| F1〜89 | [カメラ](lunar_rail.py) は接地点まで約312mm、115mmレンズ。手前の角礫から接地点まで27mmだけ焦点を送る。 | 撮影位置、レンズ、投影は接地の露光終了まで固定。[投影検査](lunar_coverage.py)で画面の四隅と±10mmの高さの範囲、余白4mmを取り、靴型と太陽の影を確認。 |
| F90〜96 | 竿の位置を両腕の逆運動学と共有。画面の中央やや左から突き込み、接地直後の2コマはカメラを動かさない。 | 旗先端の三角形と実地形の交差で初接触を求める。手袋の把持と竿の貫通は別に測る。 |
| F94〜144 | [月面](soil_cache.py) は0.48mm格子で微細な高さを追加し、法線でさらに細かい凹凸を表現。圧入で押し出す45.42cm³の土を分散し、土手の最高点を32.44mmから10.79mmにした。初撃と押し込みの砂を月重力1.62m/s²の弾道で飛ばす。 | 第一飛行と跳ね返りを変形中の地面で再計算。各粒で地形との着地誤差、区間内31時点のめり込みを検査する。 |
| F96.25〜151 | 滑らかな加減速で引き、左上から人影、次に飛行士と旗を入れる。小さな地球と着陸船を見せて回り込む。 | 引き量と位置の速度、影の入りを追う。 |
| F136〜344 | [布と金属](lunar_detail.py) は刺繍内の動きを並進に制限し、自由端まで徐々に元の変形に戻す。通話動作では画面右の環を見切れさせない。旧衣装の屈曲マスクを使い、肘や膝の浅い折り目と金蒸着面の反射を調整。 | 原形とUV、2つの振動モードの変位のばらつきを記録。金の領域は旗の基準面上に戻して読む。 |
| F344〜360 | カメラと動作の終端から前後16コマは7章の継承データを固定。変更した衣装、刺繍の色、バイザーの応答はF343で元に戻す。 | V6のF360と画面、人物、旗、背負い装具、反射面を照合。第7章F1との切り替わり前後で平均絶対差を測る。 |

## 撮影前の比較

- V6に接写レンズだけを適用すると、飛砂が接地点を覆い、引き始める直前に画面左上へ人影が入った。実測で写幅97.54mmに絞り、下降区間の位置を調整した。[接写試料](../../assets/v7_retake_assets/lunar/scene06/Detail01/sample.jpg)
- 飛行士の全身を一つの輪郭で囲うと腕と靴の間も影になるため、三角面ごとに判定した。[Detail01の実測](../../assets/v7_retake_assets/lunar/scene06/Detail01/clearance.json)でF1〜94の露光の開始・中央・終了計282時点における離隔の下限は13.105mm。画角の高さを余分に取った範囲で靴型の荷重属性に入る点は0。旗竿自身の影は残す。
- [別角度と飛砂の有無](../../assets/v7_retake_assets/lunar/scene06/Detail01/qc/control.jpg)で握りと飛砂を確認。竿の先端に暗い金属の層と縦傷を入れ、F94の竿と左隣の砂の平均明度差が約5から46階調になった。[両手](../../assets/v7_retake_assets/lunar/scene06/Detail01/gloves.json)は271時点で竿との三角面交差0。近い手袋頂点までの最短距離は左0.385mm、右0.399mm前後。
- 同じ露光で飛砂だけを消した検査に対し、右側の領域（x600〜1124、y28〜656）でRGBの平均絶対差が12階調を超えた画素はF98で12.61%、F101で11.90%。[比較結果](../../assets/v7_retake_assets/lunar/scene06/Detail01/qc/qc.json)は粒の影と反射も含む。
- [地形](../../assets/v7_retake_assets/lunar/regolith02/bed10/geometry.json)で細粒を41,429個増やし、さらに角礫を207個配置。[弾道](../../assets/v7_retake_assets/lunar/regolith02/flights10/evidence.json)は初撃24,405粒、二度目101,100粒。初撃の初回飛行時間の中央値は0.269秒、上昇高の中央値は14.1mm。
- [旗の2モード](../../assets/v7_retake_assets/lunar/scene06/Detail01/details.json)は刺繍範囲2,910頂点の平均からの変位差が最大9.446／18.068mmから、ともに0.001mm未満になった。形状キーの振幅1.0で測った値で、映像上の見かけの歪みとは別に検査する。

## 再撮影

`tools/previs_onecut` から実行する。Apple MetalのGPUを使用。カメラと地形は既存シーンを読み込んでから組み立てる。初回の地形生成は [V6の地形と経路](../../assets/v6_retake_assets/scene06/) を使う。生成済みの [regolith02](../../assets/v7_retake_assets/lunar/regolith02/) があれば最初の行を省く。

```sh
bash retake_v6/py.sh -B retake_v7/lunar/soil_cache.py
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/lunar/run.py Landing01 1..360
bash retake_v6/py.sh -B retake_v7/lunar/quality.py Landing01
bash retake_v6/py.sh -B retake_v7/lunar/preview.py Landing01
bash retake_v6/py.sh -B retake_v7/lunar/review_pack.py
```

撮影を分割する場合は同じテイク名で区間を指定する。画像・浮動小数原画・撮影条件の署名が一致したコマは再利用する。撮影条件を変えた場合は新しいテイク名で撮る。少数コマの検査では `quality.py` に `--sample` を付ける。

```sh
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/lunar/run.py Detail01 90,91,93,94,98,101,105,114,126,131,215,359,360 tips:91,94,136 rear:94,136 nodust:98,101
bash retake_v6/py.sh -B retake_v7/lunar/quality.py Detail01 --sample
```

## 検査範囲

[原画検査](quality.py) の画質、連続性、紋章は仕上げ前のRGB画像に対する測定。[試写検査](preview.py) は同じ原画からの単独無音試写で全コマを復号する。F94の接触時刻は実三角形に対する数値解。手袋の近接は手の表面のうち竿の軸に最も近い24頂点から旗の三角形までの距離、貫通は両方の実三角形の交差数。飛砂は粒の有効半径を使った地面との接触で、飛び交う粒同士の衝突と真空中の気流は扱わない。月面の変更がカメラから外れる終端も、反射の微差が残りうる。

## 冒頭の横移動の比較

幅240pxの縮小試写では、焦点を27mm送るだけだと冒頭の約2秒が止まって見えた。比較用のD `Slide01` は、[光軸に直交する横移動](slide_rail.py) を加える。センサー右方向に3.5mm移した位置からF0.75で動き出し、F87.5に元の位置へ戻る。始点と終点の速度・加速度をともに0にした5次曲線を使う。焦点距離、被写体までの奥行き、ピント、絞り、姿勢、露光はAと同じ。引きはBのF101.25から。

[投影検査](slide_stage.py) は露光の開始・中央・終了の計282時点で視錐台と地形の高さの上下限を交差させた2,256個の頂点を使い、画面の移動範囲全体で影と靴型のないことを調べる。[画像検査](slide_check.py) は原画内の42区画で対応する粒模様を探索し、画面内の水平と垂直の移動を測る。探索の初期位置はカメラの計算値を使わない。

最初の5コマは本編で煙だけを見せるため、横移動を通して検査する目的で月面原画を撮る。F6〜87が本編で使用できる原画で、F88は変更していない方の接合確認用。

```sh
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/lunar/slide_run.py Slide01 1,6,19,29,39,54,70,83,87,88
bash retake_v6/py.sh -B retake_v7/lunar/slide_check.py Slide01 --trial
```

[冒頭](../../assets/v7_retake_assets/lunar/scene06/Slide01/qc/slide1.jpg)、[減速から合流](../../assets/v7_retake_assets/lunar/scene06/Slide01/qc/slide2.jpg)、[幅240pxの比較](../../assets/v7_retake_assets/lunar/scene06/Slide01/qc/small.png) は左A、右D。最後の板は上からF6、19、29、39、54、70、83、87。接地点の投影は45.99px、最大速度はF44.125で0.994px/コマ。F29では0.767px/コマで動いている。F29からF87までの移動は、[粒模様で照合した実測](../../assets/v7_retake_assets/lunar/scene06/Slide01/qc/review.json) で幅240px換算6.81px。人物の影との離隔は13.105mm以上、靴型との交差は0点。この案を採用した。F88の確認用を含む88枚すべてで42区画を照合し、移動量の中央値が45.29px、縦方向の変化の95パーセンタイルは最大0.107px。次のコマンドで残りの露光と全コマ照合を行う。

```sh
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/lunar/slide_run.py Slide01 changed
bash retake_v6/py.sh -B retake_v7/lunar/slide_check.py Slide01
```

## 引きの比較

最初のテイクAの `Landing01` に対し、比較用のBは `Retreat01`。AはF96.25で動き始め、F138にかけて引く。[別案のカメラ](retreat_rail.py)はF101.25まで接地した砂を見せた後、F169にかけて約2.26秒で引く。引きながら旗の注視点を移し、F150から元のカメラの横移動を重ねる。F178.75から元のカメラと同じ軌道になる。1/8コマの制御点を含めてF96.25までとF178.75以降を保持するため、0.5コマの中央露光で違いが出る範囲は**F97〜178の82枚**。投影の比較にはその前後のF96とF179も撮影する。

```sh
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/lunar/retreat_run.py Retreat01 96,98,101,104,108,113,118,123,128,132,136,138,141,144,148,151,154,157,160,164,168,174,178,179
bash retake_v6/py.sh -B retake_v7/lunar/retreat_check.py Retreat01 --trial
bash retake_v6/py.sh -B retake_v7/lunar/retreat_dust.py Retreat01
```

[比較検査](retreat_check.py) は各コマの人物、旗、地形、砂の粒の運動と露出を照合する。手前の靴は最初のF96で右足の高さ140mm未満の頂点を選び、各露光の開始・中央・終了に変形後の位置を採取する。地面は画面上の36×20点から地表に光線を伸ばし、土の変形を露光中央値に固定する。その上でAとBのカメラに再投影して露光中の移動量を比べる。画面内の99パーセンタイルの最大を採用。遮蔽判定を行わないため、値は画面内の動きに対する幾何学的な見積もり。

[飛砂の検査](retreat_dust.py) は同じ三次元軌道をAとBに投影し、露光中ずっと飛んでいた粒を集計する。[投影結果](../../assets/v7_retake_assets/lunar/scene06/Retreat01/qc/dust.json) でF101の粒の見かけの移動量は90パーセンタイルで28.65pxから54.11px。Bで接写を保つため、個々の飛砂自体の軌跡は長くなる。粒をその場に固定した場合のカメラだけによる流れは26.01pxから0px。F132の押し込みでは、公称の直径が1px以上に映る位置にある粒が0個から11,554個になる。粒の中心が画面に入るかを判定した値で、被写界深度、遮蔽、太陽と旗竿による陰影を含めない。

同じ時刻でAとBを並べた [初撃](../../assets/v7_retake_assets/lunar/scene06/Retreat01/qc/time1.jpg)、[影の進入](../../assets/v7_retake_assets/lunar/scene06/Retreat01/qc/time2.jpg)、[押し込み](../../assets/v7_retake_assets/lunar/scene06/Retreat01/qc/time3.jpg)、[全身](../../assets/v7_retake_assets/lunar/scene06/Retreat01/qc/time4.jpg) では、Bで接地後の細粒とF128〜141の二段目が読み取れる。ほぼ同じ写幅で比べた [近景](../../assets/v7_retake_assets/lunar/scene06/Retreat01/qc/angle1.jpg)、[ブーツから全身](../../assets/v7_retake_assets/lunar/scene06/Retreat01/qc/angle2.jpg) で地面の流れを確認した。

[撮影時の実測](../../assets/v7_retake_assets/lunar/scene06/Retreat01/qc/review.json) は手前の靴の1,717頂点を使い、F96〜179の84コマで3時点ずつ照合。[軌跡の記録](../../assets/v7_retake_assets/lunar/scene06/Retreat01/qc/motion.json) に秒間の移動速度と露光内の移動量を残した。

| F96〜179 | A | B |
|---|---:|---:|
| 最大速度 | 6.25m/s | 3.36m/s |
| 最大加速度 | 31.56m/s² | 8.32m/s² |
| 地面の移動量の99パーセンタイルが最大の時刻 | F104で53.74px | F136で35.97px |
| ブーツの移動量の99パーセンタイルが最大の時刻 | F120で59.54px | F141で32.20px |
| ブーツの投影が初めて画面内に入る時刻 | F118 | F136 |

起動スクリプトではシステムのPython 3.9と同梱のNumPyの組み合わせで読み込みが失敗した。撮影範囲の定義を純粋なPythonに分け、NumPyを使う軌道計算はBlender内で実行するようにした。

F101で接地後の土を見せ、F132〜141で影を背にした飛砂、F160で両手との接触が読めるため、Bのカメラ軌道を採用した。以下は比較元 Retreat01 の本撮影と検査。撮影済みのフレームはBlender側の署名照合後に再利用する。上映用の原画は同じ軌道で[飛砂の露光](#飛砂の露光)を調整した Retreat02 を使う。

```sh
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/lunar/retreat_run.py Retreat01 changed
bash retake_v6/py.sh -B retake_v7/lunar/retreat_check.py Retreat01
```

## 通信から全景への回り込みの比較

比較用のCは `Traverse01`。Bとは別にAだけを元にし、F179とF344の両端を共用する。Cで画像が変わる範囲は **F180〜343の164枚**。通しではBがG2377〜2458、CがG2460〜2623。その間のG2459はAを使う。

[カメラ設計](traverse_rail.py)では飛行士の骨盤の真上に基準点を置き、半径・方位角・注視点を変えながら左の着陸船を見せる。通信の手と旗を同時に見せるため、通信中もレンズを28mm前後に保ち、少し寄って地球を頭から離す。全景で旗の見かけの縮小を抑え、前半ほど急に引かずに回り込む。終盤は元と同じバイザーへの寄りに引き継ぐ。

[軌道の検査](../../assets/v7_retake_assets/lunar/scene06/Traverse01/qc/plan.json) と [グラフ](../../assets/v7_retake_assets/lunar/scene06/Traverse01/qc/rail.png) の上段は焦点距離mmをBlenderの合焦距離mで割った指標。実際の旗や人物の大きさは向きと距離の影響も受け、別に実投影を確認する。下段は月面の実寸に換算した速度。

| F179.25〜343.75 | A | C |
|---|---:|---:|
| 通信の指標の最大 | 0.984 | 0.742 |
| 全景の指標の最小 | 0.296 | 0.443 |
| 最大と最小の比 | 3.33倍 | 1.67倍 |
| 引く間の1コマ当たりの対数変化の最大値 | 0.0307 | 0.0123 |
| 最大速度 | 2.60m/s | 1.73m/s |
| 水平・垂直方向の回転速度の合成値の最大 | 12.38度/s | 8.26度/s |

設計軌道のF179.5〜202とF316〜343.5は両端の位置・速度・加速度を合わせた5次曲線。四つの接続点では周囲7点から一次、二次導関数を再計算した。Blenderの実キーは他のテイクと同じ1/8コマ間隔の線形補間を使う。第7章との共有区間F344〜360はAの値を保持する。

```sh
bash retake_v6/py.sh -B retake_v7/lunar/traverse_check.py Traverse01 --plan
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/lunar/traverse_run.py Traverse01 179,190,202,212,221,232,249,264,280,298,314,327,338,344
bash retake_v6/py.sh -B retake_v7/lunar/traverse_check.py Traverse01 --trial
```

[実投影の採取](traverse_stage.py)はF179〜344を各露光の開始・中央・終了の498時点で評価する。飛行士、両手、ヘルメット、バイザー、背嚢、ブーツ、旗布、紋章、地球、着陸船の頂点をBlenderの行列で投影する。影は人物の頂点を間引き、太陽中心の光線を地表高で3回補正して着地点を見積もる。各物体の外接矩形と実画を合わせて検査する。外接矩形だけでは隠れた面や半影の見え方までは判別できない。

原寸14コマの比較は左A、右Cで [通話まで](../../assets/v7_retake_assets/lunar/scene06/Traverse01/qc/angle1.jpg)、[手を戻す](../../assets/v7_retake_assets/lunar/scene06/Traverse01/qc/angle2.jpg)、[周回](../../assets/v7_retake_assets/lunar/scene06/Traverse01/qc/angle3.jpg)、[終盤](../../assets/v7_retake_assets/lunar/scene06/Traverse01/qc/angle4.jpg)。[実投影の結果](../../assets/v7_retake_assets/lunar/scene06/Traverse01/qc/review.json) は498時点で地球の余白65.16px以上、ヘルメットとの離隔25.06px以上、旗布34.62px以上、両手71.76px以上。F212では通信装置と左の着陸船が読み取れ、F250〜326には全身と人物の影が収まる。F189〜249の通信は操作する手を優先し、F327〜344は次章のバイザーに視線を移すため、どちらも足元と影の一部を構図から外す。F339以降は着陸船の上端、F344で左端も約5px切れる。共有するF179、344のカメラ・人物・旗は同一で、再撮影によるRGB平均絶対差は0.027、0.015階調。

通話中の手と紋章を同時に残し、全身を見る時間も確保できたのでCを採用。本番164枚と前後2枚を照合した。F179〜344で金色の抽出領域の最小余白はAの58.24pxからCの139.49pxへ増え、面積の1コマ差の95パーセンタイルは0.804%から0.566%に減少した。最大は両方とも1.708%。再撮影は以下で行う。Cは範囲内だけ `Traverse01/frames/` を使い、F344から先はAのままとする。

```sh
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/lunar/traverse_run.py Traverse01 changed
bash retake_v6/py.sh -B retake_v7/lunar/traverse_check.py Traverse01
```

## 飛砂の露光

幅240 pxで試写すると、旗が刺さった直後の砂が背景と同化した。[Retreat02 の露光曲線](pulse.py)は、F97〜110の14コマに限ってシャッターが開いている時間の中央に感度を寄せた。露光の両端、カメラ、ポールの圧入、月面重力での飛翔はそのまま。F99〜102が最も短く、感度の分布の標準偏差を矩形シャッターに換算すると約66.8度相当。F111で通常の180度の均一な感度に戻る。

[対照撮影](pulse_reference.py)と[飛砂の比較](pulse_audit.py)では、F98、100、102、105、108の5枚で、均一な感度と中央に寄せた感度のそれぞれについて、砂粒だけを隠した原画も撮った。幅240 pxに縮めて輝度差が12階調を超えた面積は平均2,269から2,707画素へ増加。F100に空中にある粒はどちらも22,980個。陰影やノイズ除去による差も含むため、面積から粒数を求めることはできない。[復元 ZIP](../../../../docs/opening-previs/render-inputs.md#v7-試写版の復元) にある比較表 `review/Sensitivity.png` の右端だけは確認用に差を3倍にした。

[比較検査](pulse_audit.py)は `Retreat01/frames/` の5枚を参照する。比較用の撮影名は `RetreatControl01`。変更した露光の試料を検査後、`changed` で F97〜178 を揃える。

```sh
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v7/lunar/pulse_run.py Retreat02 97..110 nodust:98,100,102,105,108
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v7/lunar/pulse_reference.py
bash retake_v6/py.sh retake_v7/lunar/pulse_audit.py Retreat02 --trial
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v7/lunar/pulse_run.py Retreat02 changed
bash retake_v6/py.sh retake_v7/lunar/retreat_check.py Retreat02
bash retake_v6/py.sh retake_v7/lunar/retreat_dust.py Retreat02
bash retake_v6/py.sh retake_v7/lunar/pulse_audit.py Retreat02
```

## 採用区間を合わせた検査

[通し検査](review_set.py) では原画が揃った採用テイク名だけを引数にする。Landing01 を基準とし、以下の3区間を差し替える。出力は `Review_Retreat02_Slide01_Traverse01/qc/`。原画の照合だけを行うときは `--check-only` を付ける。

```sh
bash retake_v6/py.sh -B retake_v7/lunar/review_set.py Retreat02 Slide01 Traverse01
```

撮影票で各コマの時計、露光、人物、旗、飛砂、光源、画像のハッシュを確認し、各採用区間の先頭と末尾をまたぐ4コマを並べる。[連続性と構図の集計](sequence_metrics.py) は採用コマの露光と1/8コマ刻みの軌道を照合する。引きの長さが変わるため、刺繍の検査格子全体が最初に入った時刻から章末までの集計と、A、B、Cで比較できる共通区間F158〜344の集計を分ける。連番の一時リンクで月面12秒の原画試写を作り、全コマを復号して時刻と原画との差を照合する。公開映像の煙、現像、音入れは全体の仕上げ工程で行う。


| 統合検査 `qc/qc.json` の主な項目 | 内容 |
|---|---|
| `shots`、`frames`、`unique_png` | 使用テイクの章内・通し区間とコマ数。コマ別の原画と照合値は同じフォルダの `frames.json` |
| `slide` | 横移動の距離、速度、停止コマ、合焦と回転、実画の粒模様で照合した移動量、靴型と影の安全域 |
| `gold`、`gold_common` | 金刺繍の検査可能区間と共通区間。 `area_percent_step` は前コマからの面積差の絶対値を前コマの面積で割った%の中央値、95パーセンタイル、最大値。 `minimum_image_margin_px` は抽出した金色と上・右の画面端までの最小距離 |
| `contact.first_contact`、`shadow.first_entry` | 竿の接地時刻。左382列からグレー24未満の連結領域を測り、画面の0.1%を超えた最初のコマを影の進入の指標とする。0.4%を超えた最初のコマも `first_shadow_over_04pct` に残す |
| `camera.max_speed_mps`、`camera.max_speed_at` | 月面の実寸に換算したカメラの最大移動速度。1/8コマの両端の差分で測り、その区間の中間時刻を付ける |
| `joins`、`handoff` | テイクを切り替えたコマの前・境界・後のRGB平均絶対差。第7章との接続の実測と姿勢・速度の照合結果 |

## 横移動と引きの先行検査

以下は飛砂の露光を調整する前の Retreat01 を使った比較。RunA の測定値は[採用版の検査結果](#採用版の検査結果)にまとめた。

[月面の原画試写](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat01_Slide01_Traverse01/qc/lunar.mp4) は3つの変更区間をつないだ12秒の無音試写。煙、追加の現像、録音は全編の仕上げ側で確認する。[検査票](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat01_Slide01_Traverse01/qc/qc.json) で各採用区間と計測値、[原画一覧](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat01_Slide01_Traverse01/qc/frames.json) でコマごとの入力と照合値を確認できる。

- [復号結果](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat01_Slide01_Traverse01/qc/preview.json) は1280×720、30fps、全360枚を照合し、重複0、PTS誤差0。復号画像と原画のRGB平均絶対差は最大2.09階調。
- [接続部](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat01_Slide01_Traverse01/qc/joins.jpg) で、横移動を加える前と比べて変わった原画はF1〜87のみ。F88に戻る前・境界・後のRGB平均絶対差は1.611、1.608、1.603階調。影や靴型との離隔の検査をすべての撮影位置に広げた。接地点を通る撮像面に平行な面の写幅は97.423mmで変わらない。接地時の斜距離に基づく基準写幅は97.538mm。
- [影と旗の進入](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat01_Slide01_Traverse01/qc/marks.jpg) を確認。横移動はF87.5までに収まり、F94で接地、F101.25から引く。左上の影はF114、最大速度3.359m/sはF148.94、最大加速度8.321m/s²はF157.5。姿勢・光学を含む第7章への継承差0。
- [紋章の原寸](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat01_Slide01_Traverse01/qc/gold_entry.jpg) では初めて全体が入るF156からF163にかけてブレが減る。F156〜360の金色部分の面積差は95パーセンタイル0.966%、最大4.462%がF159。最小余白はF360で8.73px。次版で右端の余裕を増やす場合は、第7章の冒頭と共通のカメラを合わせて設計する。

[引きと周回を採用した通し検査](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat01_Traverse01/qc/qc.json) と [原画試写](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat01_Traverse01/qc/lunar.mp4) は横移動の比較元。露光中の人影の進入はF114で約0.15%、F115で約0.70%。[テイク間のつながり](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat01_Traverse01/qc/joins.jpg) は各境界前後で確認した。隣接コマのRGB平均絶対差の最大はAのF120で35.05階調から、採用版のF151で26.03階調になった。

[紋章進入時の原寸](../../assets/v7_retake_assets/lunar/scene06/Review_Retreat01_Traverse01/qc/gold_entry.jpg) ではF156〜163にかけて引きの減速とともに輪郭が鮮明になる。金色の抽出面積はF158から159で4.462%減少した。F156〜360では変動の95パーセンタイルが0.966%、上・右の最小余白はF360の8.73px。F158〜344の共通区間は最小余白がAの58.24pxから74.65pxに増えた一方、変動の95パーセンタイルが0.694%から0.864%に増えた。引きの終わりに一時的にブレが残るため、刺繍の形そのものの安定性とは分けて扱う。
