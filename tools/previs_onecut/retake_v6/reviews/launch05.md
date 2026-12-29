# I26c　旋回点火から煙幕までの連番審査

CUT launch05: PASS | 上映G1984〜2529の現像原板546枚を確認。旋回中に支持脚の奥が光り、離床時は濡れた床に脚の反射が残る。G2153〜2189の右奥で水が蒸気に隠れても、折れて残る白線や一斉に消える飛沫は見えなかった。放射と追加蒸気の判定はplume07に分けた。

## 旋回と離床

[点火の前後](../../assets/v6_retake_assets/reviews/launch05/turn.png) は左が初回の近い画角、右が今回、番号は上映G。原板のファイル番号はG＋144。G2008は全基消灯。撮影記録ではG2009、2015、2021に発光が1、3、5基へ増える。塔が機体の後ろに回る間に脚の奥から橙が広がる。G2027〜2035は手前の蒸気で噴口が一時隠れる。

[旋回の減速](../../assets/v6_retake_assets/reviews/launch05/slow.png) はG2061〜2065で左の斜材の流れが短くなり、固定脚のボルトと水が見えてくる。動きは急に緩むが、脚が跳ね戻るコマはない。[カメラ時計](../ignition26/trackclock.py) の1/8コマ検査を通過。G1984〜2154の171点でカメラ位置は撮影用の制御値と一致、焦点距離と合焦距離の差は各0.000001 mm、0.000008 m未満。

[飛行記録](../../assets/v6_retake_assets/director/plume07/flight.csv) の全603点で上映・撮影・物理の時刻、音の開始標本、圧力、高度、速度、加速度を再計算し一致。G2134に解放。撮り直した432枚の評価済み高度と計算値の最大差は0.004 mm未満。同一カメラで台座原点と機体の高度に移した点を投影した。

| G | 高度 m | 台座に対する上方変位 px |
|---|---:|---:|
| 2153 | 0.088 | 2.3 |
| 2170 | 0.640 | 16.5 |
| 2189 | 1.958 | 50.5 |
| 2231 | 7.553 | 198.0 |

## 水、金物、機体

- [右奥](../../assets/v6_retake_assets/reviews/launch05/rear.png) のG2060〜2071は細く短い灰色の筋。[右脚の37枚](../../assets/v6_retake_assets/reviews/launch05/right.png) ではG2167〜2173に蒸気が口元を覆い、G2174以後は徐々に下の管が見える。4番の水は蒸気越しに扇の先で分かれる。右脚の縦管に細い反射が通り、金色の継手と暗い取付板が分かれる。再撮影432枚でマニホールド内蔵画像は8192角の記録。
- [左脚](../../assets/v6_retake_assets/reviews/launch05/left.png) はG2177〜2189で蒸気が横切る間も7番の口元に白さが残る。[中央](../../assets/v6_retake_assets/reviews/launch05/center.png) と [床](../../assets/v6_retake_assets/reviews/launch05/deck.png) は6番の飛沫が着水して低く広がり、照り返しの中に目地と配管の陰が残る。
- [追加飛沫の再計算](../aerosol68/jet.py) はG1984〜2278の295枚で[7口の粒数](../../assets/v6_retake_assets/reviews/launch05/jets.csv)の合計と署名が毎回撮影記録に一致。[既存の投影検査](../../assets/v6_retake_assets/aerosol68/projection.json) は新時計21点でカメラと台座行列が今回と一致。0、1、2、4、5、8、9番の折れは192、63、106、392、140、35、6点から各0点。全口を同時に肉眼で分離できる場面はない。
- [塔](../../assets/v6_retake_assets/reviews/launch05/tower.png) は赤い板から頭と座金の影が浮き出る。[噴口と胴](../../assets/v6_retake_assets/reviews/launch05/shell.png) は外板の縦の擦れ、ベルを巻く帯と根元の細い管が分かれ、G2315〜2317で右噴口の下に黒点は見えない。氷片の生存数は再撮影432枚で[計算](../ignition26/brine.py)と一致。G2156から生じ、[G2228〜2235の右の空](../../assets/v6_retake_assets/reviews/launch05/ice.png) で白い片と短い橙の片が別々に落ちる。

## 連続性と次の確認

[全長の縮小連番](../../assets/v6_retake_assets/reviews/launch05/all0.jpg) は同じフォルダの all0.jpg〜all9.jpg、幅240px。1280×720の546枚は全て固有。[露光](../../assets/v6_retake_assets/director/launch05/light.json) の原画と撮影記録、比較前後のハッシュ、[比較52組](../../assets/v6_retake_assets/director/launch05/compare.json)のハッシュと左右全画素を照合。再撮影432枚は24標本。残り114枚は初回原板を使用。[G2391〜2415](../../assets/v6_retake_assets/reviews/launch05/upper.png) では同じ画角で初回へ戻るためlaunch04の抜き取り28枚中G2415だけが異なる。二重の輪郭は見えない。[塔頂通過](../../assets/v6_retake_assets/reviews/launch05/exit.png) は解放11.4358秒後、G2477.075。

[隣接差](../../assets/v6_retake_assets/reviews/launch05/motion.csv) は8ビット全色平均で2.89〜19.97。[G2522〜2523](../../assets/v6_retake_assets/reviews/launch05/sky.png) の増加は煙が橙に染まり、火の粉が流れる区間。飛行記録の pan_deg が0のG2153、2525も、姿勢を正規化し前後の四元数の内積の絶対値で求めた回転は各0.053°、0.045°。G2524の符号反転でも姿勢の飛びはない。

[比較動画](../../assets/v6_retake_assets/director/plume07/both_480p30_sfx.mp4) はG1954〜2536、1708×480、30fps、BT.709、19.433秒。583枚を全復号し全て固有、PTS差は各512/15360秒。[12箇所のつなぎ](../../assets/v6_retake_assets/director/plume07/joins.json) と[抜き取り](../../assets/v6_retake_assets/reviews/launch05/mp.jpg)を確認。右は追加合成後。次は合成後の噴口・塔・水の輪郭と、通しの等速再生で減速の体感を確認する。今回の目視は連番と等倍切り抜き。実時間再生、聴取、別角度での接触、氷の剥離瞬間、液量保存、実写との同期比較は未確認。

VERDICT: PASS 1 / 1
