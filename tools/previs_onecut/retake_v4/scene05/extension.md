# Scene 5 本番01　次の光路を復元する手順

[契約](../contract.md)・[本線](../../assets/v4_retake_assets/scene05/final01)・[引渡し](../../assets/v4_retake_assets/scene05/final01/handoff.json)・[静止時の光路検査](still01.md)。ここではS5の終端と既存の検査用ガードを扱う。S6の制作、月面の演技、旗竿先端の接地時刻は未確定。

## 時計とカメラ

1. 独立審査後に [bridge05.verify_master()](bridge05.py) で本番の承認・原画・MP4・復号・スクリプトと参照素材のSHAを照合する。ファイル台帳は tools/previs_onecut 基準。撮影ソースは本番フォルダの sources にも保存。S5 f263=次の t0=G2315、通し番号2314、秒2314/30。発射時計n=360+t、組立K=899+t、グローバルG=2315+t。次の映画に収録するのは t1 以降。t0 は同時刻露光の検査専用。
2. 主光路は煙の中を動くカメラ。S5終端の世界は右手系、Z上、カメラ正面−Z、上+Y。camera_world は列ベクトルへ左から乗算する行配列。stage.world_from_pad は発射台から世界への変換で、終端ガードでは実寸・不動。煙は終端の世界位置と姿勢を持つ親なしのルートで、カメラと一緒には動かさない。
3. Blenderを新規起動し、S5と同じ入力原板で [plate05.empty](plate05.py) により1280×720のシーンを用意。実際の復元検査は [transfer_test05.py](transfer_test05.py)。フレームを0へずらした実FCurveは [layer05.restore](layer05.py) がmotion02のtrackとoutgoingから複製する。本番のqa/track.jsonとqa/handles.jsonに同じバイト列を保管。t−16〜16を1/8f刻みで復元し、左右の実ハンドル、露出、投影、レンズ、両画角、合焦を照合してから解像度を変える。0の両隣は時間幅0.125fのBEZIER区間で、FREEハンドルを保持する。行列を再補間してカメラを作り直さない。t16より先に煙が見える間は最後の区間の進行方向と速度を保って延長し、最終キーを定数延長しない。
4. handoff.actual が同時刻の実接線。位置速度 (0,0,0.949859619140625)m/s、世界角速度 (0.00899688374056561,−0.0038189675528847522,0.0000026099705051816806)rad/s。四元数はwxyz。レンズ30mm、両画角・合焦・絞り・露出の変化率は0。設計値 analytic、実キーの actual_one_sided、1/8f中央差分の terminal と samples、片側3点差分の one_sided、最後1枚の平均 last_interval は使い分ける。samples は時刻順でガードを含むので、終端は frame==263 で選ぶ。露光範囲は時刻±0.25f。

## 煙、火の粉、粒子

```python
import bridge05, plate05
h = bridge05.verify_master()
sc = plate05.empty('Smoke transfer', 1280, 720)
cam, terminal = bridge05.restore_guard(sc, new_folder, h)
holder = bridge05.front(sc, h)
front = bridge05.step(sc, holder, t)
field, film = bridge05.grain(t, 1280, 720)
```

- new_folder は書き込み可能な新しい検査先、tは整数の相対時刻。これは光路の状態検査用で撮影や合成を実行しない。復元順は [layer05.session](layer05.py) を参照。t0の煙の見た目の対照は [proof_clamp05.py](proof_clamp05.py)。本線は適応上限32・下限8・閾値0.031、クランプ直接13、間接6、seed=0、Light Tree有効、体積8反射・ステップ率0.35・上限88。S5は射場を残した。煙単独との光と抽選の差は [lightpaths.json](../../assets/v4_retake_assets/scene05/final01/qa/lightpaths.json) に保存。背景の差を透過率や露出変更の指示と取り違えない。
- [smoke05.Eclipse.front](smoke05.py) が既存のVeilを各時刻の絶対状態へ戻してから吸収深度・密度・散乱・照り返しを制御。offset=360、t0で深度7.2。煙、2つの渦、すす、火の粉、逆光の実変換と光、形状、VDBはlayer01/survey_bの番号263+tのJSONに記録。キャッシュの実体とSHAはscene05/input.json。依存グラフ更新前の vfx.flow には順序によって古い値が残る。撮影直前の再評価済み行列を [proof/transfer.json](../../assets/v4_retake_assets/scene05/final01/proof/transfer.json) と照合。特にf261=t−2とf263=t0。t29の消灯試験は空の検体であり、移動のガードではない。
- 粒子場はGをseedに使う。n340〜376でσ0.016→0.022、t0は0.019619875、t1は次の種2316。周辺減光を含む乗算場を同じ解像度で生成し、透過合成のあと一度だけ適用。カメラを揺らさない。光彩は0.14、AgX Medium High Contrastも一度だけ。撮影原画のフィルム効果を合成後に重ねない。

## 固定月面と透過率

- lunar は移動光路とは独立した固定カメラの測光。倍率14.5、初期太陽方向 (0.679,0.805,−1)、強さ7.247。 [plate05.fixed](plate05.py) の定数とlunar.fixedの世界・投影・光を使用し、実変位した地表5点の位置と投影を照合する。5点のうち1点は画面外。ガード261時刻はt−16.25〜16.25、位置差0.000mm、投影差0px。初出の露光開始以前から、後続で実測する旗竿初接地の露光終了まで完全固定を延長する。人物、旗、影、地表、粉塵は静止画に焼き込まない。接地後の月カメラはゼロ接線から発進する。
- 線形合成は浮動小数のRGBで F+T×L。Fは黒い背景に対する散乱と火、Lは同時刻の月面、Tは背景光だけの同一レイと解析積分を用いたRGB透過。 [beer05.py](beer05.py) と [beam05.py](beam05.py) を参照。吸収板を二重に通さない。時刻t0の照合原板 [primary_beer/0263.npz](../../assets/v4_retake_assets/scene05/layer01/qa/primary_beer/0263.npz) にはF/T/L/result。bridge05.combine は入力の有限性と透過域を検査し、この合成だけを行う。t0のT最大3.08038×10⁻⁷、Lの寄与最大2.43425×10⁻⁷。黒白の別撮りで残る単一画素の1/32を透過として採らない。
- このNPZのFとLは固定32標本・直接光上限なしの測光用。撮影済み本線と粒子を含む表示画は線形の原板に使えない。本番設定で移動光路単独と新しい月面を別途撮影し、現場でのt0、t1からの全フレームと境界を改めて比較する。現在の計測にはS6の人物や旗が作る遮蔽は含まれない。
