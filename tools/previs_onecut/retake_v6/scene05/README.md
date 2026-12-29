# 第5章　噴射から塔を抜けるまで

[実写と史料](../design/README.md) ／ [数値積分](ascent.py) ／ [追尾と支持腕](optics.py) ／ [塗膜と熱変色](patina.py) ／ [蒸気・煤の移流](boil.py) ／ [炎と照明](blast.py) ／ [露光時の実測](launch.py)

## 何を「塔を越えた」とするか

離床前の機体先端はすでに地上約110.54 m。ノズル下端の初期位置をゼロにし、同じ台の座標で最上部の標識灯を含む塔の高さ121.70 mを測った。[Blenderの原寸境界](../../assets/v6_retake_assets/scene05/survey01/bounds.json)を参照。機体の最下端が標識灯の高さを通過するまでを比較する。チルトにより機体が画面を横切る時間とは別に扱う。

v5では第5章が263コマ。v6は747コマで、G1934からG2680まで24.900秒。後続は484コマ、16.133秒遅れる。通しの時刻は (G−1)/30 秒。

| 動作 | 章内 F | 通し G | 秒 | 機体下端の高さ |
| --- | ---: | ---: | ---: | ---: |
| 中央の点火基点 | 144 | 2077 | 69.200 | 0 m |
| 全基の推力確認 | 288 | 2221 | 74.000 | 0 m |
| カウントのゼロ | 336 | 2269 | 75.600 | 0 m |
| 支持腕解放・初動 | 345 | 2278 | 75.900 | 0 m |
| アンビリカル離脱の時計 | 355 | 2288 | 76.233 | 約0.011 m |
| 初動の1秒後 | 375 | 2308 | 76.900 | 0.378 m |
| 2秒後 | 405 | 2338 | 77.900 | 2.429 m |
| 3秒後 | 435 | 2368 | 78.900 | 6.360 m |
| 5秒後 | 495 | 2428 | 80.900 | 20.073 m |
| 塔頂通過 | 688.072 | 2621.072 | 87.336 | 121.700 m |
| 音の減衰開始 | 703 | 2636 | 87.833 | [曲線](../../assets/v6_retake_assets/scene05/integration/ascent.json) |
| 最終露光 | 747 | 2680 | 89.300 | 171.760 m |

## 採用した近似

[NASAのApollo 11時計表](https://www.nasa.gov/wp-content/uploads/static/history/SP-4029/Apollo_11i_Timeline.htm)に合わせ、中央点火と初動を6.7秒離す。推力は[プレスキット](https://www.nasa.gov/wp-content/uploads/static/apollo50th/pdf/A11_PressKit.pdf#page=113)の7,653,854 lbf相当、約34.05 MN。初動質量2,938 t、流量12.9 t/sは[調査メモ](../design/README.md)の機体規模に合わせた代表値。軌道はこの画の鉛直1軸の近似で、固有機のテレメトリ再現ではない。初動後は推力を一定とし、横風、ヨー、空気抵抗、発射台との弾性振動を省略する。

- 自由加速度は推力を質量で割り重力9.81 m/s²を引く。TWRは約1.181、解放時質量での自由加速度は約1.778 m/s²。実際に与える正味加速度は初動の0から0.33秒時に0.6867 m/s²（荷重1.07 g）へ、0.69秒時までに自由加速度へ5次曲線でつなぐ。
- 中点の加速度で速度と変位を毎秒2,400回積分。各刻み内は変位に速度×時間と加速度×時間の2乗の半分を加える。最初の0.33秒の抵抗と質量減少を含め、初動から約11.436秒、F689が初めて塔頂を超す整数露光となる。[秒ごとの値](../../assets/v6_retake_assets/scene05/integration/metres.csv)と[収束試験](../../assets/v6_retake_assets/scene05/integration/PROOF.md)を照合する。
- nanolize の proof、sim、motion に従い [proofs.converge と repeat](check_ascent.py) を実行。1,200・2,400・4,800 Hzの比較で実用刻みと倍精度刻みの最大高度差は 1.36×10⁻⁸ m、同じ刻みの再実行で高度・速度は全点一致した。Blender には1/8コマ刻みで焼き付け、実カメラと評価メッシュ側の位置も検査する。計算精度と史実との差は別の量。
- medium、wet、real に従い火、機体に付く照明、台に残る反射、粒の軌跡、蒸気、手前の幕を別の座標で進める。放水開始時の既存の流れから、点火以降400コマ分の密度、霧、水蒸気、熱と速度を60 Hzで計算。Apple M5 Pro Metalで320×216×144の格子、Jacobi 12回を使用。[各コマのハッシュと極値](../../assets/v6_retake_assets/scene05/trench/simulation.json)を照合。ボクセルは0.224 mで、それより細い波紋は移流する材質と実飛沫で補う。燃焼計算は演出用で実機の流体・化学反応を予測しない。

## 再検査

起点は tools/previs_onecut。依存と別テイクの全原板が必要。排他中は後続の撮影が待機する。

```sh
bash retake_v6/py.sh retake_v6/nanokit.py
bash retake_v6/py.sh retake_v6/scene05/check_ascent.py
python3 -B retake_v6/serial.py python3 -B retake_v6/scene05/boil.py compute
/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 -B retake_v6/scene05/boil.py convert
/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 -B retake_v6/scene05/wake_grid.py
python3 -B retake_v6/serial.py python3 -B retake_v6/shoot.py 5 previewVerify launch frames:134,345,405,689,747
```

## I08 の撮影検査

[初稿の審査](../reviews/I08.md) では、離床の重さに比べて足元の散水が早く消える。塔の錆、5本に分かれた噴射、煙の中での急な視点移動も差し戻し。

- [塔の補強](structure.py) は旧モデルの長い鋼材の1,198面を測り、左右のフランジ、継ぎ板、留め具など153,344頂点を追加。[塗膜](patina.py) は鋼板を横切る同じ縞を外した。
- [水と噴流](wake.py) は支持腕解放後まで水の流れと跳ね返りを更新。5基それぞれの熱源と共有する下流の体積を分け、[192×192×436の密度・混合層・煤](wake_grid.py) と噴流に乗って動く法線方向の渦を利用。
- previewJet02では[離床直後](../../assets/v6_retake_assets/scene05/previewJet02/frames/0355.png)と[2秒後](../../assets/v6_retake_assets/scene05/previewJet02/frames/0405.png)を撮影。後流がカメラに入るF505でBlender 5.3.1が終了した。[停止位置](../../assets/v6_retake_assets/scene05/previewJet02/land.crash.txt)は体積出力の最適化中のMixNode。煙の色を混ぜるMixRGBを差分ベクトルの積和で置き換えた。途中終了は改善回数に含めない。
- [実カメラ](../../assets/v6_retake_assets/scene05/previewJet02/qa/camera.json) のF731→732での移動速度は初稿の0.0168→0.95m/sから0.949→0.950m/sへ。F134以降の最大姿勢差は0.3913°/コマ、最小並進速度は0.166m/s。末尾8コマは旧版と同じ座標系と光学設定に接続する。

## 翼と発射塔、支持腕の再検査

[外装と塔の水平離隔](passage.py)は翼端と縁の5,912面、鉄骨と添え板の526,884面を同じ尺度で比較する。鉛直に上昇する間の離隔は最低0.770698m。[実際の姿勢](../../assets/v6_retake_assets/scene05/previewJet12/qa/sweep.json)と[カメラを含む通過記録](../../assets/v6_retake_assets/scene05/previewJet12/qa/rail.json)にも照らした。標識灯の高さ121.70239mをノズルが通過するのは離床から11.43582秒。F689が初めて通過後の整数コマになる。[別計算](../design/flight_oracle.py)は3,217時刻を照合し、最大の高さの差は1.82×10⁻⁸m未満。

[I08i](../reviews/I08i.md)では、支持腕の先端が外皮を横切らなくなった一方、退避する筒の端が閉じていた。[新しい受け](jaws.py)は中空で、開口から底まで連続する。支持から退避に至る[4基、425時点の実面検査](release_contact.py)は固定筒内の寸法、可動部と外皮の離隔、遮熱面への支持と退避中の移動量を区別する。時間刻みは1/32コマ。退避しない対照でも検査を行う。

[翼根の下面](heatshield.py)に熱色の違う金属板と重なりを作り、発射台の鋳鋼端面の粗さを側面から分けた。水蒸気は同じ密度・水分・速度格子の中で、広い渦と細かくほぐれる縁の尺度を分けている。[撮影記録の画素比較](../master/skirt_check.py)はF347〜349の金具、F478・505の右下面を同じ座標で測る。

## 取付側の光と蒸気の撮影

[13の停止箇所](../../assets/v6_retake_assets/scene05/previewJet13/land.crash.txt)はF405の準備中。シェーダーが蒸気の着色で再びMixNodeをたどっていた。二つのRGB混合を同じ比率のベクトル積和で書き、[接続試験](heatcheck.py)に体積用マテリアルに混合ノードが残らないかの検査を追加した。試写途中で停止した13を改善回数には含めない。

[支持腕の投影検査](../master/glint.py)ではF348の明るい276画素を全てPad_Clamp_11の取付側の端面に逆投影できた。ヒンジ座標でX = −0.75。先端だけの表面処理では変わらない理由が分かった。14は両端に鋳鋼の梨地を付け、警戒色が塗られた側面は残した。

## 散水の初速と露光

[I08j](../reviews/I08j.md)で、減圧中のF405にある飛沫6,491粒のうち262粒で鉛直速度の符号が位置差分と逆になった。加圧中と減圧中の両方で、[放出時の圧力](drizzle.py)を使って初速と初期半径を決めた。外へ押す力は[空中にいる時間だけ積分](wind_integral.py)する。二次飛沫は7コマ遅れの水量を参照する。配管の減圧後も各粒の寿命または着水まで追跡する。

[背景検査](drip_test.py)は元の配管10本と同じシードの28,952粒、二次飛沫12,860粒をBlender内で評価し、465時刻で位置を前後0.001コマずつずらした。周期が替わる標本と半径0を除く一次8,046,673件、二次3,544,703件で速度差の最大はそれぞれ8.78×10⁻⁹、9.64×10⁻⁹ m/s未満。F405の元の6,491粒が全て残り、符号の逆転は0、形状キーの速度と計算値との差は一次で最大4.85×10⁻⁵ m/s。[保存記録](../../assets/v6_retake_assets/scene05/mist01/audit.json)と撮影時の署名は[別の照合](spray_proof.py)で確認する。

```sh
bash retake_v6/py.sh retake_v6/scene05/wind_integral.py
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/scene05/drip_test.py -- mist01
bash retake_v6/py.sh retake_v6/scene05/spray_proof.py previewJet15R mist01
```

## 水滴が引き込み中の支持腕を通過する問題

[I08kの指摘](../reviews/I08k.md)の420点を[支持腕の実面](../../assets/v6_retake_assets/scene05/previewJet15R/release.npz)に再投影した。試写で近接を調べた420点を含め、露光中央で腕の内部に中心がある一次飛沫が延べ22,514粒。高さと位置から画面にマスクを置くと移動する腕に破綻が出る。

[接触時刻の計算](deluge_bake.py)で4本の支持腕の20部品に対し、動く面と水滴の最初の接触を求める。細長い粒を丸ごと含む球に2mmの余裕を持たせ、1/4,096コマまで区間を絞る。[撮影時の処理](deluge.py)では露光の終端までに触れるものを、当該露光からその放出が終わるまで取り除く。支持腕が受け止める水の量、膜の流れや再飛散を流体力学で解いたものではない。安全側の判定なので金属の少し手前で見えなくなる。

- [独立な距離確認](deluge_check.py)では最初の接触6,880軌道と、床に入る前に止まる746軌道を照合。放出点から再計算した距離の差は最大0.375mm。通常の二次飛沫は上端2.966mで支持腕下端3.542mに届かない。[集計](../../assets/v6_retake_assets/scene05/deluge02/checks.json)は露光始端、中央、終端で腕に重なる粒が吸収後0。
- [粒の寿命](../master/drop_history.py)は[元の粒](../../assets/v6_retake_assets/reviews/I08k/inside.npz)の位置・速度・時刻・径を照合して420点が全て消えたことを確認。全463コマのうち床の跳ね返りは225コマ、元画像に現れる一次と床の飛沫を延べ255,982粒と13,694粒除いた。床への入射が止まる746軌道のうち実際に正の半径を持っていた743軌道に効いた。次の周期と同じ粒の復活は区別して数える。
- [再計算](../master/water_compare.py)は最終処理を組んだ現行の撮影コードで吸収前の弾道からもう一度接触表を作る。[4配列と表全体が一致](../../assets/v6_retake_assets/scene05/deluge02/equal.json)。F405の6,491粒のうち6,388粒が残り、速度と残像の逆転は0。[露光照合](spray_proof.py)は撮影時の両系統と床の位置、速度、径、放出時刻、粒IDを照合する。

```sh
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P retake_v6/scene05/drip_test.py -- mist02
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P retake_v6/master/drop_history.py -- life02 final
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P retake_v6/master/water_compare.py -- deluge02
bash retake_v6/py.sh retake_v6/scene05/spray_proof.py previewJet16 mist02
```

## I08m　塔、給水管、床、上昇中の機体に当たる飛沫

旧版のF405に20,076粒のうち鉄骨を通過する48粒があった。[衝突面](steel_geometry.py) 187部品、4,585,824面を設定。水滴の軌跡は露光中に動く長さを含め、長軸半径で膨らませて検査。先に調べた支持腕20部品との接触も重ね、先に当たった方で水滴を止める。放水口に重なる送水主管の4材種は放出域に含め、最初に外へ出たときから表示。水膜、氷や蒸気の接触はこの検査に含まない。

- [形状と検査域の記録](../../assets/v6_retake_assets/scene05/steel01/steel_proof.json)。[露光時の再計測](../../assets/v6_retake_assets/scene05/steel01/clearance.json) では10,898,929件の交差は0件。
- [同一周期での再出現検査](../../assets/v6_retake_assets/scene05/life03/history.json) と [描画用の飛沫を復元した検査](../../assets/v6_retake_assets/scene05/mist03/audit.json)。改善前の48粒のほか、支持腕の420点も残っていないことを別途確認。
- [実装](deluge.py) に読み込む接触表は固定。再計算は背景起動したBlenderで steel_geometry.py、steel_tracks.py、同梱Pythonで steel_bake.py、背景起動したBlenderで steel_exposures.py、同梱Pythonで steel_check.py の順。

## I08n　上昇中の右側の水蒸気

[流体の深さ](steam_depth.py) ではF478とF505で、試写の右下300×90画素から6画素間隔で格子へ光線を通した。射点の座標系に戻し、水分量と煤、移流速度を集計。F478の奥行き15〜25mと25〜35mでは格子の平均上昇速度が0.6と2.8m/s。F505では同じ帯で0.3と0.7m/s。計測の範囲は両方とも左上(554,286)。[元格子との対応](../../assets/v6_retake_assets/scene05/previewJet17/qa/depth.json)。

機体が離れたときだけ、[濃い蒸気と先にちぎれる水滴](heatshield.py) の速度差と陰影を射点座標で分けた。元の格子、速度、露光とカメラは同じ。画面の比較は [指摘の領域](../master/steam_edge.py) に合わせてF478では(554,180)、F505では(554,286)から取り、隣のコマとの変化も記録。

## 積分の刻みを変えた原寸比較

[積分条件](launch.py) は発射台に煙が集まる間、8次散乱を維持したまま光路に沿うサンプル間隔の係数を0.35から最大0.78に変える。分割上限は88から最小56。F135〜231で移行し、F576〜686で旧条件へ戻す。遷移の重みは両端で速度・加速度がゼロになる五次式。前景を煙が覆う部分は旧条件のまま。カメラ、流体、軌道、光、乱数、サンプル数、露光は同条件で撮影した。

- [比較した6組](../../assets/v6_retake_assets/scene05/stockJet02/integration/compare.json) で369.71→202.79秒。最大負荷のF478は198.31→95.83秒、全画面のRGB平均絶対差は1.06階調、SSIMは0.9918。軌道、カメラキー、支持腕の実測座標は同一ファイルハッシュ。新条件でも425コマ×4組の支持腕で交差0件。
- [静止画の追加独立審査](../reviews/volume01.md) は合格。右上の細かい明暗の標準偏差は9.07→8.30。左の床の32px角の反射には最大+13.22階調の変化がある。[時間方向の確認](../master/steam_pulse.py) はその局所変化を対象とする。積分比較は改善回数に含めない。
