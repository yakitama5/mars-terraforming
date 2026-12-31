# Dear Mars　通し本編 v4　結合と検査 01

[V4〜V6 の保管先と閲覧手順](../../../../docs/opening-previs/render-inputs.md#v4v6-の試写版の復元)

[本編 107.833333秒](../../assets/v4_retake_assets/Dear_Mars_720p30_mb_v4.mp4) ／ [重点3件の動作と拡大画](focus.md) ／ [設計](design.md) ／ [監督指示](../../../../docs/opening-previs/TASKS.md#2026-12-23-通し映像-v4) ／ [検査ファイルのSHA](../../assets/v4_retake_assets/master/01/verification.json)

原画3,235枚、1280×720、30fps、映像のみ。本編 SHA-256 `813da9c83fa71679872af50d4a359b049d7911b18a28f40347a0eb5c71fea8fa`。全7章の[審査記録と承認SHA](../../assets/v4_retake_assets/master/01/approvals.json)を照合し、Scene 2は本番02、他は本番01を採録。各章の合格は独立審査による。通し版の目視審査と監督の採否は別工程。

## 結合と復号

- 各章と本編で表示順の全PTSは k/30 秒。原画Gは1始まり、k=G−1、最終107.8秒。各章のF0は同時刻の対照のみ。復号順DTSも1/30秒刻み。先頭は独立復号可能。H.264 High、SAR 1:1、TV yuv420p、BT.709行列・原色、IEC 61966-2-1伝達、moov先頭配置。各入力と出力のavcC、17か所のIDRに付くSPS/PPSが一致。Annex Bから開始符号を除いた全3,235スライスの種類・長さ・順序とバイト列のSHA-256を照合。[結合記録](../../assets/v4_retake_assets/master/01/assembly.json) の連結SHAは `a4db9fac405d6ba3467a794f9848fd93122fffb334aff6622c433b7f3353c81e`。
- [全コマの対応表](../../assets/v4_retake_assets/master/01/frames.json) で frame・decoded・pts は章内、G・k・global_pts は通し。全原画、全YUV、全RGBは各3,235種類。入力7本と出力の復号ハッシュ、キー位置、画種が全件一致。原画から各章MP4への輝度平均絶対差は全体0.7313/255。章別認定済みの測定値を原画SHAと復号RGBの一致で引き継いだ。結合による追加差は0。
- FFmpegの読出し倍率1で7本、続いて本編を全復号。本編は[107.345秒](../../assets/v4_retake_assets/master/01/timed8.json)。表示時間との差はバッファを含む実行時間。各章の先頭を含む全17キーへ新規プロセスからシークし、通し順のYUVと照合。機械の等速復号と画面での等速視聴は区別した。

## 撮影時間

採用した光路だけで **27,315.619秒、平均8.444秒/枚**。全長で約7時間35分16秒。既撮は各採用テイク以前に撮った原画と補助光路。再撮影前の失敗分、検査用F0、起動、符号化、結合時間は除外した。平均は丸め前の計測秒数を全枚数で割った値。

|章|通しG|既撮枚 / 新規枚|既撮秒|新規秒|合計秒|秒/枚|計時回数 / GPU光路数|
|---|---:|---:|---:|---:|---:|---:|---:|
|1|1〜360|0 / 360|0|372.587|372.587|1.035|360 / 466|
|2|361〜1116|755 / 1|5826.555|10.780|5837.336|7.721|756 / 756|
|3|1117〜1416|90 / 210|628.474|1208.804|1837.277|6.124|300 / 300|
|4|1417〜2052|76 / 560|483.990|3013.062|3497.052|5.499|636 / 735|
|5|2053〜2315|137 / 126|4219.807|3871.410|8091.217|30.765|263 / 263|
|6|2316〜2675|187 / 173|4062.669|784.546|4847.215|13.464|418 / 418|
|7|2676〜3235|381 / 179|2110.941|721.993|2832.934|5.059|560 / 606|
|全編|1〜3235|1626 / 1609|17332.436|9983.182|27315.619|8.444|3293 / 3544|

[光路別のログ行・秒・ハッシュ](../../assets/v4_retake_assets/master/01/cost.json)。Blender 5.3.1、ローカルApple M5 Pro、Cycles MetalとOpenImageDenoise Metal、AgX、中央露光0.5f。3,544回の経路追跡、デノイズ機器、OIDN種別の実ログが揃う。1は船の局所106回を主画の計時に含める。4の追加99回と7の反射等46回も同様。6は月面360回に前景29回と透過29回の独立した計時を加算。既撮の補助58回は枚数に加えない。7章の入力・設定・保存ソースは master/01/inputs1.json 〜 inputs7.json に照合結果を保存した。

## 六つの接続

各行の動画は実際の本編から復号した末尾15枚＋次章先頭15枚。可逆H.264で再保存して全YUV・PTSを再確認した。High 4:4:4 Predictiveプロファイルの再生に対応しない環境では本編の同区間または一覧を使う。各フォルダにG別の等倍PNG、色差・時刻・ハッシュの clip.json、全標本と実接線の motion.json がある。

図はG=Bの共有時刻Tを中央とし、±15fの31中心時刻を含む1/8f刻み。中央露光±0.25fを網掛け。位置・速度は共通の撮影世界で示す。動く舞台の拡縮をカメラ移動に含めない。加速度は評価後の速度から算出。下表の加速度は区間の1/8f標本最大値と、露光を4,097点に細分したT付近の最大値を併記。投影は同じ被写体または基準点のT→F1の画面移動、輝度は復号の前・境界・後の隣接平均絶対差。所見は連続画と各章の接続審査に基づく。

|境界と資料|最低速 m/s（Tからのf）|実接線左右差|加速度 m/s² 区間 / 露光|投影 px|輝度 /255 前→境界→後|所見|
|---|---:|---:|---:|---:|---|---|
|1→2 映像（V4試写 `Dear_Mars_review_v4/media/edges/12/boundary.mp4`） 図（V4試写 `Dear_Mars_review_v4/media/edges/12/motion.png`） 一覧（V4試写 `Dear_Mars_review_v4/media/edges/12/grid.png`）|前0、後0.00779（0）|例外|前0、後77.08 / 対象外|火星0.0005|0.274→1.830→0.280|題字と火星の弧を保ち、明るさに小さな段差|
|2→3 映像（V4試写 `Dear_Mars_review_v4/media/edges/23/boundary.mp4`） 図（V4試写 `Dear_Mars_review_v4/media/edges/23/motion.png`） 一覧（V4試写 `Dear_Mars_review_v4/media/edges/23/grid.png`）|15.258（+15）|0|24.69 / 307.34|頭7.082|7.979→8.017→8.004|引きと追走が続き槍は草へ|
|3→4 映像（V4試写 `Dear_Mars_review_v4/media/edges/34/boundary.mp4`） 図（V4試写 `Dear_Mars_review_v4/media/edges/34/motion.png`） 一覧（V4試写 `Dear_Mars_review_v4/media/edges/34/grid.png`）|2.192（−10）|0|0.86 / 28.48|月0.189|3.921→3.943→3.833|月と反射が対応し、波と窓台の視差が続く|
|4→5 映像（V4試写 `Dear_Mars_review_v4/media/edges/45/boundary.mp4`） 図（V4試写 `Dear_Mars_review_v4/media/edges/45/motion.png`） 一覧（V4試写 `Dear_Mars_review_v4/media/edges/45/grid.png`）|0.336（−15）|0|168.46 / 253.10|発射台4.763|8.964→8.886→8.831|塔・機体の組立と寄りを継続|
|5→6 映像（V4試写 `Dear_Mars_review_v4/media/edges/56/boundary.mp4`） 図（V4試写 `Dear_Mars_review_v4/media/edges/56/motion.png`） 一覧（V4試写 `Dear_Mars_review_v4/media/edges/56/grid.png`）|0.950（+3.625）|0|13.97 / 2.46|煙幕0.857|7.121→6.555→6.737|左の逆光と右の火が動き、煙が透ける|
|6→7 映像（V4試写 `Dear_Mars_review_v4/media/edges/67/boundary.mp4`） 図（V4試写 `Dear_Mars_review_v4/media/edges/67/motion.png`） 一覧（V4試写 `Dear_Mars_review_v4/media/edges/67/grid.png`）|20.606（+4.625）|0|47.23 / 7.38|金面0.508|10.784→10.921→11.020|金面と旗の位置を保ち、顔へ寄る|

### 同時刻と1コマ後を区別する

- 唯一のマッチカット1→2は非停止・C1の対象外。前作のカメラは静止し、火星の投影は微動する。検査用F0と終端の原画輝度差1.458、実際のF1への原画差1.665。復号像の火星中心差0.323px・径差+0.564px。[船の遠近縮小](../../assets/v4_retake_assets/scene01/final01/qa/tail321.png) ／ [明暗境界](../../assets/v4_retake_assets/scene01/final01/qa/limb.png) ／ [天の川と火星](../../assets/v4_retake_assets/scene02/final02/qa/shared/match.png) ／ 題字（V4試写 `Dear_Mars_review_v4/media/scene02/final02/qa/shared/title.png`）。
- 2→3以降は後続の同時刻F0と前章末で世界行列、位置、四元数、投影、両画角、合焦、絞り、露出が一致。5→6は煙の前景で照合。各10系統のFCurve実ハンドルから時間微分し、角速度は単位四元数の世界角速度に変換。速度XYZ、角速度XYZ、両画角変化率等の左右差と次章の実接線との差は全成分0。四元数の符号を合わせ、最短回転で片側二次差分を0.25fと0.125fで検算。丸めを含む差分と実接線は区別した。C1は加速度連続を保証しない。
- 同時刻F0との差は順に原画輝度0.04099、0.00691、0.01779、0.20711、0.01403。次のF1への原画差は8.035、3.834、8.856、6.522、10.898。2→3の露光内拡大（V4試写 `Dear_Mars_review_v4/media/scene03/final01/qa/entry_exposure.png`）ではF755.96265付近で加速度が高まり、100m/s²超は合計0.59ms。補正前後の投影差0.00785px未満。[走者・獣・槍](../../assets/v4_retake_assets/scene03/final01/qa/edge_subjects.png)を照合した。
- 3→4は[月光帯](../../assets/v4_retake_assets/scene04/final01/qa/lunar_entry.png)の復号値151.50→152.16。[窓](../../assets/v4_retake_assets/scene04/final01/qa/window.png)の出現に伴う局所的な遮蔽と区別。4→5は[440物体とカウント](../../assets/v4_retake_assets/scene05/final01/qa/shared.png)を引き継ぐ。0.125fの左差分と実接線に0.00555m/sの差があり、警戒値0.003を超える。[細分検査](../scene04/final01.md)では1/8192fで左右差1.97×10⁻⁷m/sまで収束。露光内（V4試写 `Dear_Mars_review_v4/media/scene05/final01/qa/entry_exposure.png`）の100m/s²超は0.895ms、評価面の投影差は0.0731px未満。
- 5→6は[煙と火の粉](../../assets/v4_retake_assets/scene05/final01/qa/smoke_02.png)、前景と透過（V4試写 `Dear_Mars_review_v4/media/scene06/final01/qa/transmission.png`）、[月面単体](../../assets/v4_retake_assets/scene06/final01/qa/compare_lunar_01.png)、[合成](../../assets/v4_retake_assets/scene06/final01/qa/reveal_01.png)を分けた。月面固定図（V4試写 `Dear_Mars_review_v4/media/edges/56/fixed.png`） の885標本で接地露光末まで変位0.000mm、地表9点の投影差0px。6→7は[65骨と金面](../scene06/final01.md)、[頭を追うカメラ](../../assets/v4_retake_assets/scene07/final01/qa/67_optics.png)、[反射](../../assets/v4_retake_assets/scene07/final01/qa/same_time_crop.png)、記録調の減衰（V4試写 `Dear_Mars_review_v4/media/scene07/final01/qa/film_exit.png`）を照合。

## 全31画と出典

絵コンテv5、[v3原本](../../assets/v2_gallery_models/_pipeline_runs/v3/Dear_Mars_720p30_mb_v3.mp4)、本編の順に幅240pxで比較。01〜08（V4試写 `Dear_Mars_review_v4/media/compare/cuts1.png`） ／ 09〜16（V4試写 `Dear_Mars_review_v4/media/compare/cuts2.png`） ／ 17〜24（V4試写 `Dear_Mars_review_v4/media/compare/cuts3.png`） ／ 25〜31（V4試写 `Dear_Mars_review_v4/media/compare/cuts4.png`）。各等倍PNGは[対応表](../../assets/v4_retake_assets/master/01/cuts.json)と同じ場所の cut01_v4.png 〜 cut31_v4.png。主題を基準に代表時刻を選び、各章の尺の違いを保持した。v3は3,388枚、112.933秒、SHA-256 `4a23fa3f48c67f20fc145496ff9ca28717738d7004365581daeab26442ed4d34`。本編は153枚、5.1秒短い。旗は絵コンテの星条旗から指定の国際探査旗に変更済み。

星空は ESO/S. Brunier [The Milky Way panorama](https://www.eso.org/public/images/eso0932a/) を回転・色・輝度調整。[ESO利用条件](https://www.eso.org/public/outreach/copyright/)。African Elephant Bull 3D model v3.0 by [AnimalAnimator.com](https://animalanimator.com/)、[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[03_Run](https://github.com/animalanimator/african-elephant-rig-blender/releases/tag/v3.0) をマンモスに移植し、位相・接地・二次動作を変更。Hutchinsonほかの実写、NASAの接写と資料は検証参照。研究用実写・比較画・study_onlyは配布対象外。[素材の原典・利用条件と復元](../../../../docs/opening-previs/render-inputs.md#通し映像-v4-の出典と復元)。

## 再実行

リポジトリ直下、ffprobe 9.0.2がPATHにある環境で実行する。FFmpegは scene01/ffmpeg.path の9.0。Python 3.14、NumPy、PillowとmacOSのヒラギノ角ゴシックを使用。01は今回の出力。再実行は未使用の番号へ。既存本編のSHAと異なる場合は上書きせず停止する。照合用文書のリンクは今回の01を指す。

```bash
set -e
export PYTHONPATH="$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv"
number=02
base=tools/previs_onecut
export TMPDIR="$PWD/$base/assets/v4_retake_assets/master/$number"
mkdir "$TMPDIR"
for task in assemble ledger motion evidence verify
do
  /opt/homebrew/bin/python3.14 -B "$base/retake_v4/master/$task.py" "$number" >"$TMPDIR/$task.log" 2>&1
done
```

承認SHA、原画・入力・実ログ、枚数・時刻・色、スライス・復号一致、接線、正の主光路速度、固定値、リンクに不整合があれば検査を停止する。非有限の測定結果は保存しない。Scene 6・7の撮影順と番号順が違うためFで対応付ける。境界の可逆符号化は色の転送情報が欠落した初回を破棄し、setparamsで原色と伝達特性を指定して再検査した。結合済み本編は再圧縮していない。再撮影・Drive転送・試写HTML・実機再生・独立最終審査はこの工程では未実施。
