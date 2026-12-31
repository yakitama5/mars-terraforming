# Dear Mars v4　閲覧02

[V4〜V6 の保管先と閲覧手順](../../../../docs/opening-previs/render-inputs.md#v4v6-の試写版の復元)

本編（V4 `Dear_Mars_720p30_mb_v4.mp4`） ／ 試写室（V4試写 `Dear_Mars_review_v4/Dear_Mars_review_v4.html`） ／ [クレジット](../../assets/v4_retake_assets/master/02/Dear_Mars_credits_v4.txt) ／ ローカル試写用ZIP（V4 `Dear_Mars_v4_review.zip`） ／ [全検査の索引](../../assets/v4_retake_assets/master/screening02/proof.json)

映像のみ、1280×720、30fps、3,235コマ、107.833333秒。ZIPを展開し、Dear_Mars_review_v4 フォルダ内でHTMLを開く。media フォルダは同じ場所に保つ。通信は不要。可逆境界動画に非対応の環境でも、本編から同じ30コマを再生できる。全編と7章、重点3区間、6境界、31カットの[操作方法](screening01.md)は直結版と同じ。配布・アップロードは未実施。

## 変更点

[直結版01](final01.md) は原板7本とH.264設定まで一致する保存原本。01の本編SHA-256は `813da9c83fa71679872af50d4a359b049d7911b18a28f40347a0eb5c71fea8fa`。閲覧02の本編は `c9c28de843094a201fbfd63b26c7ab87af62233629882a4865b814898576f89f`。どちらも613,222,526バイト。平均45.491 Mb/s。01の宣言High 3.1は一画面の大きさと連続供給量の制約を満たさない。4.2でも終盤のVCLに必要な容量に届かないため、[事前測定](level_design.md) に従ってHigh 5.0を宣言した。旧端末では宣言によって受け付けられない場合がある。画質や速度の向上を目的にした変更ではない。厳密なHRD適合、全マクロブロック・全機器の検証はしていない。

- [構造・全差分](../../assets/v4_retake_assets/master/screening02/level.json)。直下のMP4と master/01/assembly.mp4 の同一inodeには書き込まず、別inodeに生成。MP4ボックス、stcoの655チャンク、stsc、stsz、各標本の長さ付きNALを解析した。初回の1チャンク想定では出力前に停止し、全チャンクのオフセットと標本数を照合するように修正。変更は先頭0起点でavcCの554、同梱SPSの562、17か所のIDR前SPS、計19バイトの 0x1f → 0x32。全バイトの差分集合が一致し、メモリ上で戻した結果も01と完全一致。
- [復号・シーク](../../assets/v4_retake_assets/master/screening02/movie.json)。全3,235 VCLの長さ、順序、内容、17組のSPSのレベル以外とPPS、7 SEIが同一。VCL連結SHA-256は `a4db9fac405d6ba3467a794f9848fd93122fffb334aff6622c433b7f3353c81e`。avcCのSHAは01の `a184ebc2ce7a682983e0fa7e5099bdcba3b5f016e3e0723c9745828f21c737b7` から `6253a2b623a3c43660718bb3bbec96bd5cba89c28b5a5f3244697f13d61d4258` へ変更。再多重化・再圧縮はしていない。
- SAR 1、TV yuv420p、BT.709原色と行列、IEC 61966-2-1伝達。時基準1/15360秒、表示順PTSはk×512、復号順DTSは(n−2)×512。全PTS・DTS、キーと画種、全YUV・RGBの復号ハッシュを照合し、17キーに別プロセスから移動して各先頭のYUVが一致。各章の承認済み復号記録、[6境界](final01.md#六つの接続)各30枚、[重点](focus.md)のG890〜1116、G1503〜1734、G2295〜2735も一致。撮影時間の再計上なし。
- [FFmpeg等速](../../assets/v4_retake_assets/master/screening02/timed.json)。FFmpeg 9.0 の `-readrate 1` で107.493秒。YUV・RGBの各3,235枚、[6,470件のハッシュ](../../assets/v4_retake_assets/master/screening02/timed.sha256)も比較した。読み取りの速度指定であり、ブラウザの実提示は別に確認した。

## 試写用フォルダ

[素材一覧](../../assets/v4_retake_assets/master/screening02/package.json)に01からの移動表、元検査のSHA、02の全ファイルのSHA-256、既存天体テクスチャのSHAを保存した。試写HTMLは `4df31db0436dbefde37bc877ed011e076fe12cb9717864f8048a0f8e312e803b`、クレジットは `8021323429bc2313c7350a2f95715d015c1c98171de44d6f52f19dbc1b52ccd0`。試写室の検査欄には両版の本編SHAと変更点を併記した。境界動画や比較画は全コマの一致を確認した01の資料を使用した。

- [天体の記録](../../../../docs/game/title/title-assets.md) と火星・地球の5ファイルを照合。火星の色と標高由来の法線、地球の昼と雲を記載。[地球の生成処理](../../v4/blender_common.py) では夜の地図を使わない。月は支給された moon.jpg のSHA-256 `1318334a5089fb186d39996f60677b5f5b42cde74158ceff97b3e2283bfd41d4` と監督側で照合した NASA / Johnson Space Center の AS11-44-6665。検証用の実写・足跡等は参考資料として区別した。外部15リンクは明示操作用で、疎通試験はしていない。
- [ZIP検査](../../assets/v4_retake_assets/master/screening02/archive.json)。821,512,313バイト、SHA-256 `7bb30889e99d5d72b72f5289f83015cd8b9b5f0ccdd22bac453d583268cd25bd`。Dear_Mars_review_v4/ の下に本編・HTML・クレジットと参照する映像・画像161点だけを無圧縮で格納。全164件の名前、CRC、別フォルダへ実展開した全SHAを照合した。研究専用の転載画、モデル、テストデータ、コード、プロファイルは含めていない。

## 再生の確認

[Chrome操作](../../assets/v4_retake_assets/master/screening02/chrome_controls.json) は macOS 上の Google Chrome 159.0.8154.113 を Playwright でヘッドレス起動し、試写専用プロファイルで file:// から実行した。17区間の先頭・末尾、1コマ送り・戻し、31カット、重点8・10・12点、Scene 6 の連打後など計166回を提示時刻で照合した。許容差は0.01ミリ秒未満。6境界の30コマと折り返し、1/4速、全画面、タッチ模擬も確認。

[全幅1350×850](../../assets/v4_retake_assets/master/screening02/desktop.png) ／ [縦412×800](../../assets/v4_retake_assets/master/screening02/mobile.png) ／ [横850×390](../../assets/v4_retake_assets/master/screening02/landscape.png) ／ [幅320](../../assets/v4_retake_assets/master/screening02/narrow.png) ／ [拡大](../../assets/v4_retake_assets/master/screening02/viewer.png) ／ [境界](../../assets/v4_retake_assets/master/screening02/boundary.png)

[ZIP実展開後の確認](../../assets/v4_retake_assets/master/screening02/chrome_archive.json) は展開先の実URLと本編SHA、相対参照163件すべてのSHAを検査した。冒頭を再生し、旗と通信の G2295・2735、金面の G2661・2690、資料から G2675 に戻る操作を[展開先](../../assets/v4_retake_assets/master/screening02/unpacked.png)で確認した。全操作と展開後試験で提示時刻の誤差は最大0.34マイクロ秒未満。試写ページからフォルダ外への要求とページエラーは0件。オフライン指定を使い、ブラウザ自体の全通信をパケット解析したわけではない。

初回の等速試験はChromeの総コマ数3,235、落ち0。メタデータ取得後に監視登録したため、最初に記録できたのは2コマ目だった。検査スクリプトの等速試験のみ loadstart で提示監視を開始するよう修正し、実ファイルを変えずに再試験した。初回の記録も検査索引の previous/ 以下に残した。

- [Chrome等速再試験](../../assets/v4_retake_assets/master/screening02/chrome_playback.json)。3,235コマ、落ち0、[全提示時刻](../../assets/v4_retake_assets/master/screening02/presentation.json)の欠番0。最初と最後の通知間隔107.8456秒。最終PTSは107.8秒、表示は01:47:24。画面出力の物理的な測定は含まない。
- macOS 26.7.3のAVFoundationで[直結01](../../assets/v4_retake_assets/master/screening02/av1.json)と[閲覧02](../../assets/v4_retake_assets/master/screening02/av2.json)を順に実測した。AVAssetReaderで420vのY面・UV面の各行の余白を除いてSHA-256を計算。各版3,235枚が固有で、全画素ハッシュとPTSの値・時基準が逐枚一致。等速制限なしでの復号と計算は01が2.814秒、02が2.819秒。AVFoundationとFFmpegのデコーダー間の色差は未測定。

## 再現

同じMacでリポジトリのルートから順番に実行する。FFmpeg 9.0、FFprobe 9.0.2、Apple Swift 6.4.4。実行ファイルとライブラリの版・検査結果のハッシュは冒頭の索引と等速記録を参照。01の本編、試写ページ、資料、原板の検査記録をすべてローカルに保つ。新たな試行はこれらを含む作業用コピーで02・screening02・ZIPがまだない状態から行う。ZIPの時刻情報は作成時のファイルに従うため、再作成時は各メンバーのSHAを照合する。Pythonの最適化は無効にする。

```bash
set -e
base="$PWD/tools/previs_onecut"
export A="$base/assets/v4_retake_assets"
export TMPDIR="$A/master/screening02"
mkdir -p "$TMPDIR"
cd "$base/retake_v4/master"
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv"
export NODE_PATH="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules"
/opt/homebrew/bin/python3.14 level02.py
/opt/homebrew/bin/python3.14 package02.py
/opt/homebrew/bin/python3.14 tests02.py
node "$TMPDIR/chrome.cjs" controls
node "$TMPDIR/chrome.cjs" playback
node "$TMPDIR/chrome.cjs" archive
swift -module-cache-path "$TMPDIR/SwiftModules" "$TMPDIR/av.swift" "$A/Dear_Mars_720p30_mb_v4.mp4" 813da9c83fa71679872af50d4a359b049d7911b18a28f40347a0eb5c71fea8fa >"$TMPDIR/av1.json" 2>"$TMPDIR/av1.log"
swift -module-cache-path "$TMPDIR/SwiftModules" "$TMPDIR/av.swift" "$A/master/02/Dear_Mars_720p30_mb_v4.mp4" c9c28de843094a201fbfd63b26c7ab87af62233629882a4865b814898576f89f >"$TMPDIR/av2.json" 2>"$TMPDIR/av2.log"
/opt/homebrew/bin/python3.14 certify02.py
```

元SHA、容器の構造、差分集合、復号、時刻、試写用のファイル集合、ZIP展開後のSHA、提示順・欠落、純正復号の画素比較のどれかが異なる場合は採用を止める。独立した通し審査とリポジトリ全体の検査は別工程。Safari、QuickTime Player、iOS実機や別のGPUは今回の試験対象外。
