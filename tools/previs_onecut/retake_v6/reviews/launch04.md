# I26c　旋回から離床へ

CUT launch04: PASS | G2065の右奥で折れた灰色の筋と、G2189で二股に角張った白線が消えた。水は口元から扇に広がり、蒸気の中で細かく分かれる。旋回中の点火と実時間の上昇を保った。撮影と現像の28組を判定した。

[旋回](../../assets/v6_retake_assets/reviews/launch04/all0.png) ／ [離床と上昇](../../assets/v6_retake_assets/reviews/launch04/all1.png) は幅240pxで左から初回の近い画角、launch03、今回の原画、launch04。Gは上映通番、Pは原画番号。以降の3列は初回を除いた同じ並び。

## 散水と床

- [右奥の蒸気を3倍で比較](../../assets/v6_retake_assets/reviews/launch04/rear.png)。G2065の灰色の角が短い筋に分かれた。G2077、2084、2098でも手前の配管の奥に水が広がる。左上原点の x1070〜1234、y322〜456 で、8ビット輝度と半径4pxのガウスぼかしの差が絶対値で5を超える割合は、前回から順に1.64→1.50%、2.85→2.80%、2.61→2.61%、3.26→3.31%。薄い筋が残るかを見る補助値で、蒸気も含む。
- [右脚の脇を4倍で比較](../../assets/v6_retake_assets/reviews/launch04/rear2.png)。G2153〜2189の4番は濃い筋が減った。G2170で右へ流れる短い白い筋はあるが、口元から硬い線でつながらない。[等倍の右側前半](../../assets/v6_retake_assets/reviews/launch04/righta.png) ／ [後半](../../assets/v6_retake_assets/reviews/launch04/rightb.png) で、蒸気越しに口元の白さと扇の幅を保つ。手前の6番は床で飛沫が低く広がる。
- [旋回中の中央](../../assets/v6_retake_assets/reviews/launch04/middle.png) ／ [右](../../assets/v6_retake_assets/reviews/launch04/fast.png) ／ [左](../../assets/v6_retake_assets/reviews/launch04/leftfan.png) は蒸気が手前を横切る。各口を目視で分離できない箇所がある。[左側前半](../../assets/v6_retake_assets/reviews/launch04/lefta.png) ／ [後半](../../assets/v6_retake_assets/reviews/launch04/leftb.png) は7番の下流で赤い斜材と配管が透ける。[濡れた床](../../assets/v6_retake_assets/reviews/launch04/deck.png) は左が前回、右が今回。脚の下の暗い反射と橙の照り返しに目地が残る。
- [投影記録](../../assets/v6_retake_assets/aerosol68/projection.json) の新時計21点でカメラと台座行列が今回と一致。[判定条件](../aerosol68/README.md) に該当する折れは0、1、2、4、5、8、9番の順に192、63、106、392、140、35、6点から全口0点。追加飛沫の処理中に撮った23点で[再計算](../aerosol68/jet.py)した粒数と署名が撮影記録に一致。液量の保存は検証していない。

## 点火、材質と上昇

[点火](../../assets/v6_retake_assets/reviews/launch04/ignition.png) はG2008、2012、2018、2027で発光の記録が0、1、3、5基。塔が右から機体の後ろへ回る間に支持脚の奥が橙に変わる。[カメラ時計](../ignition26/trackclock.py) の1/8コマ検査を通過。解放G2134からG2153、2170、2231、2316、2415までの高度は0.088、0.640、7.553、30.694、78.938 m。全28点で前回のカメラに一致し、[上昇](../scene05/ascent.py) の高度、速度、加速度が30fpsで撮影記録に一致。

[右脚を2倍で比較](../../assets/v6_retake_assets/reviews/launch04/hardware.png) すると、縦管の細い反射、金色の継手、取付板の陰が分かれる。全点で配管の内蔵画像は8192角の記録。[塔の原画と現像後を2倍で比較](../../assets/v6_retake_assets/reviews/launch04/tower.png) し、継ぎ板のボルト頭と座金の陰を確認。[機体とベル](../../assets/v6_retake_assets/reviews/launch04/nozzle.png) は外板の艶と暗い噴口の縁が分かれる。[氷片](../../assets/v6_retake_assets/reviews/launch04/chips.png) は[再計算](../ignition26/brine.py)した生存数が全点で一致。G2153まで0片。G2231は591片のうち遮蔽前の中心16点が画内で、胴の右の空に細長い白い片と短い橙の片が見える。

[露光](../../assets/v6_retake_assets/director/launch04/light.json) と [比較](../../assets/v6_retake_assets/director/launch04/compare.json) の原画、撮影記録、前後画像、比較画像のハッシュと左右の全画素を照合。1280×720、24標本。連番の等速再生、氷片の剥離の瞬間、実写との同期比較は未実施。次の連番審査でG2153〜2189の水の濃さの変化を確認する。噴流合成後の塔と噴口の輪郭はplume04で別判定。

VERDICT: PASS 1 / 1
