# Dear Mars　監督試写 V7

[各版の制作手順](../README.md) ／ [設計時の担当と方針](design/README.md) ／ [指摘と検査](review/README.md) ／ [監督の指示](../../../docs/opening-previs/decisions.md#通し映像-v7-の制作指示) ／ [制作進捗](../../../docs/opening-previs/TASKS.md)

監督試写の採用版は **RunA**。[制作機の試写室](../assets/v7_retake_assets/master/index.html) ／ [別の環境での試写と復元](../../../docs/opening-previs/render-inputs.md#v7-試写版の復元) ／ [再撮影の前提](#撮影と現像)

比較元は [V6 監督修正版](../retake_v6/director/README.md)。115.200秒から256コマを詰め、30 fps、1280 × 720、全3,200コマ、106.667秒に編集した。通し番号 G と章内番号 F は1始まり。上映時刻は (G − 1) ÷ 30 秒。音は 48 kHz ステレオ。ここでの時刻は分・秒・コマの順。

| 章 | 時刻 | G | 内容 |
| --- | --- | --- | --- |
| 1 | 00:00:00 | 1〜360 | [探査船の銀箔と太陽電池](hull/README.md)から火星へ |
| 2 | 00:12:00 | 361〜1084 | [山肌と霧](basin/README.md)、[草の揺れと足音](basin/reeds.py)、追走 |
| 3 | 00:36:04 | 1085〜1384 | [夕日の縁と薄雲](skies/README.md)、[水平線から続く月光](ocean/README.md) |
| 4 | 00:46:04 | 1385〜1933 | [顎を支える左手と製図](workshop/README.md)、図面から実景へ |
| 5 | 01:04:13 | 1934〜2280 | [発射場の周囲](cape/quay.py)、[管制音](sound/README.md)、[点火、離床と氷片](pad/README.md) |
| 6 | 01:16:00 | 2281〜2640 | [砂の接写、旗の圧入、飛砂と人影](lunar/README.md)、通信と全景 |
| 7 | 01:28:00 | 2641〜3200 | [バイザーの光](helmet/coating.py)から操縦席へ、船体と火星 |

## 時計と出典

復元資料の `records/order.json` で通し番号 `G` を引くと、章内の `F`、音声の開始標本 `sample`、元の原画 `origin`、採用テイク `take` が分かる。撮り直した原画は `negative`、煙の下の月面は `underlay`、海面の差分は `waves` に記録した。`records/color.json` の `shots` は、各コマを最終の `take` で一度ずつ集計したもの。

[clock7.py](clock7.py) が7章の時刻を作る。点火と離床は V6 より45コマ後ろへ移し、以降の月面と船内は256コマ繰り上げた。V6の場面に合わせる左右比較用の時刻と、V7の実レンズに与える時間曲線は別に管理する。[再生用の検算](review/test_delivery.py) は素材を読まずに全コマの標本区間と映像 PTS を割り直す。

[基本の編集](finish/edit.py) は、研究者の左手133枚、発射347枚、月面360枚を新たに現像する。ほかの区間は V6 監督修正版の全コマ記録と原画の SHA-256 を照合する。[撮り直した区間](finish/regions.py)、[書斎の表情と布](workshop/cloth/README.md)、その姿勢に合わせた海の反射、[煙の陰影](pad/sidelight.py)、空、船体を選び分け、[最終の色](finish/grade.py) を決める。[色の応答](finish/response.py) は暗部、日なた、色の濃さ、細かな起伏を上映時刻で連続補間する。煙の真ん中は色を変えない。記録映像の粒と傷は月面の接写で弱くし、バイザーに近づくにつれて戻す。

### 基本の編集から上映まで

`edit.py` が使う Support02・Flight02・Landing01・Silver02 は中間版 `splices/Cut02` の入力。各章の比較を経て [grade.py](finish/grade.py) が次の順で画を選ぶ。再現時は中間版の入力も必要になる。

- 船体は Hull01 の569枚を基に、[翼の細線を再撮影した Integral02](hull/optics/README.md) で G221〜254 を差し替えた `Refined` を使う。
- 空は [Gold03 の上に Sable02](skies/README.md) を重ねる。書斎は Cradle01 の姿勢を継いだ [Cloth02](workshop/cloth/README.md) と [silver03 の海面](ocean/CRADLE.md) を組み合わせる。
- 発射は [Flight02・点火直後の Flash01・煙の Key05](pad/README.md)。G2286〜2308 は Key05 の下に Slide01 が入り、G2309 から月面だけになる。
- [月面の採用カット](lunar/README.md#採用カット)は Slide01・Landing01・Retreat02・Traverse01。先行試写の Retreat01 は飛砂の露光を比較するときにも使う。

### 図面から海辺の発射場へ

第4章末の62枚と第5章冒頭の81枚では[同じ地形に設備を配置](cape/quay.py)する。組立棟の扉と庇、桟橋、取水管、追跡アンテナと安全灯に4,922頂点、3,346面を使用。模型から実寸へ拡大する途中も、地面と海面の基準を一つにした。[潮風と波](cape/marine.py)の時刻はG1933で0秒、G1934で1/30秒。新しい金物と扉にも遠景の塩霧を通し、塗料の摩耗と錆びの筋を分ける。

### バイザーから操縦席へ

[第7章の寄り](helmet/port.py)では前章の宇宙服の織りとシワを使い、[帽体とバイザー](helmet/coating.py)に研磨痕と薄膜を加えた。最初の16コマは接続用に保持。F17〜110（G2657〜2750）で入射角に沿って金の色と表面の光沢を調整し、船内へ切り替える前に元の反射特性に戻す。

## 撮影と現像

撮影時点のコードとモデル台帳は[制作素材の再利用ガイド](../../../docs/assets/reuse.md)の固定版を参照。復元 ZIP 内の `catalog/` は撮影時の記録で、その後の制作で更新した台帳とは版が異なる。RunA の制作コード181件は、復元資料を展開してリポジトリのルートから `shasum -a 256 -c 展開先/Dear_Mars_v7_recovery/records/scripts.sha256` で照合できる。

作業場所は `tools/previs_onecut`。[各章の入力](../../../docs/opening-previs/render-inputs.md#素材を復元するときの参照先)、V4〜6 の撮影素材と原画、制作時の Python 環境、Apple clang++、Blender 5.3.1、ffmpeg 9.0.2 を使用した。Blender はローカルの Metal と OpenImageDenoise を使い、[V6 と共通の排他](../retake_v6/serial.py)を取る。試験用の少数コマから同じ設定で本撮影を再開できる。撮影条件を変更して再試行する場合はテイク名を分ける。完成版と試作は別のディレクトリに書き出す。

手、発射、月面は上表の各章の手順を参照。先に `bash retake_v6/py.sh retake_v7/clock7.py` で時計を記録する。Python の実行環境は [V6 の起動スクリプト](../retake_v6/py.sh)から [V5 の設定](../retake_v5/py.sh)に渡り、別の環境では `PREVIS_PYTHON` と `PREVIS_PYTHONPATH` で指定できる。草原では地形の原版を共有し、発射場では4章末と5章頭の海岸線を同じ座標で組み立てる。

```sh
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v7/basin/run.py Terrace04 218..370
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v7/basin/forefield.py Tension02 371-556
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v7/cape/film_site.py Jetty01 1872..2014
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v7/helmet/run.py Shield01 17..110
```

[各テイクの割り当て](finish/grade.py)と[音響の手順](sound/README.md)を確認してから以下を実行する。`Check01` は再現試験の出力名。以下のコマンドは制作機の中間素材を使う。上映原画からの再出力には[復元用のコマンド](../../../docs/opening-previs/render-inputs.md#v7-試写版の復元)を使う。

現像を分割する場合は、下の `grade.py "$take"` に `--spec 1..1277,1629..3200` を付けて、海面と重ならない2,849枚を先に現像できる。書斎と海面の現像票が揃ってから、同じ版名で `--spec` を外して実行する。先に書いた原画と撮影条件を全枚照合し、残りの351枚を加えた時点で初めて上映用の `order.json` を作る。

```sh
bash retake_v6/py.sh retake_v7/finish/edit.py
for name in Terrace04 Tension02 Jetty01 Flash01 Slide01 Retreat02 Traverse01 Shield01
do
  bash retake_v6/py.sh retake_v7/finish/regions.py "$name"
done
take=Check01
bash retake_v6/py.sh retake_v7/finish/grade.py "$take"
bash retake_v6/py.sh retake_v7/finish/master.py "$take"
bash retake_v6/py.sh retake_v7/review/segments.py "$take" all
bash retake_v6/py.sh retake_v7/review/cadence.py "$take"
bash retake_v6/py.sh retake_v7/review/boards.py "$take"
bash retake_v6/py.sh retake_v7/review/summary_sheet.py "$take"
bash retake_v6/py.sh retake_v7/review/details.py "$take"
bash retake_v6/py.sh retake_v7/review/fall.py "$take"
bash retake_v6/py.sh retake_v7/review/screen.py "$take" film
bash retake_v6/py.sh retake_v7/review/timing.py "$take"
```

## 試写と復元

[上映用MP4の検査](finish/master.py)では、映像の全パケット、表示時刻、音声の長さ、同一コマ、原画からの劣化、6境界の前後を確認する。比較表と[コマ送り](review/boards.py)は両版の上映ファイルから復号し、全編検査と同じ非圧縮画素のハッシュを照合する。[等速検査](review/screen.py) と [ブラウザーでの連続再生](room/playthrough.cjs) を分けている。

```sh
bash retake_v6/py.sh retake_v7/room/media.py
bash retake_v6/py.sh retake_v7/room/media.py --take "$take"
bash retake_v6/py.sh retake_v7/room/preview.py "$take"
bash retake_v6/py.sh retake_v7/review/screen.py "$take" preview
bash retake_v6/py.sh retake_v7/review/screen.py "$take" pair
bash retake_v6/py.sh retake_v7/room/build.py --take "$take"
bash retake_v6/py.sh retake_v7/room/package.py "$take"
python3 -B retake_v7/review/verify_room.py "assets/v7_retake_assets/unpacked/$take/Dear_Mars_v7_review"
bash retake_v6/py.sh retake_v7/room/recovery.py "$take"
bash retake_v6/py.sh retake_v7/room/recovery.py "$take" --originals
```

改訂5点の[比較シート](../assets/v7_retake_assets/master/Dear_Mars_v7_changes.jpg)は、両方の上映ファイルから取り出した13枚と実際の無線音声の波形を使う。試写室の「修正箇所」では14箇所・24組の静止画を見比べられる。左手は顎を支える、離す、下ろすの3つの姿勢。氷片は同じ上映時刻に加えて、V6を45コマ戻した同じ画角を選べる。画像横の両版の時刻を押すと個別に開く。「本編のこのコマへ」で、選択中の瞬間に移って停止する。左右比較は各版の時刻と通し番号を並べ、操作と音をV7に合わせる。V6の点火までの75コマは120コマに延ばし、離床後のG2236〜2536の301コマを省いて月面の冒頭を合わせた。V6を単独で再生すると元の音と尺に戻る。

[試写室の操作検査](room/check.cjs) と [WebKit 検査](room/webkit.js) は画面の操作、再生位置、比較、音声、参照先を扱う。採用した版だけを `room/package.py` の `--release` で `assets/v7_retake_assets/master` に配置する。公開用のコードと個人用の原画を分け、確定版について `bash retake_v6/py.sh retake_v7/room/archive.py "$take"` で Drive 用の案内と SHA-256 一覧を作成する。映像、音声、ZIP、ローカルのアップロード一覧には公開設定を付けない。[復元](room/restore.py) では上映用動画、連番原画、音声と付属資料の版を照合する。復元に必要な素材は [入力と保管先](../../../docs/opening-previs/render-inputs.md) を参照。
