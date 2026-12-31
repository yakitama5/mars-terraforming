# Dear Mars v4 のローカル試写

[保存した試写室の取り出し方](../../../../docs/opening-previs/render-inputs.md#v4v6-の試写版の復元) ／ [本編](../../assets/v4_retake_assets/Dear_Mars_720p30_mb_v4.mp4) ／ [添付用クレジット](../../assets/v4_retake_assets/Dear_Mars_credits_v4.txt) ／ [結合と検査](final01.md) ／ [重点資料](focus.md)

## 操作

1. HTMLをローカルのChromeで開く。サーバー不要。ファイル相互の位置を保つ。表紙は本編G3055、再生はG1から。再生中に画面に文字やボタンを重ねない。
2. 「全編・章」「重点」「境界」から選ぶと先頭で停止。再生バーは選択区間を示す。時刻は分・秒・コマ。Gは通し、Fは各章の1始まりの原画番号。17区間の先頭・末尾は含め、その次のコマは含めない。Kで再生・停止。空白はボタンにフォーカスがある場合はボタンを押す。左右キーで1コマ移動、HomeとEndで両端、Sで等速・半速・1/4速、Lで区間ループ、Fで全画面、?で操作説明。
3. 「重点」は追走と投擲G890〜1116、両手と鉛筆G1503〜1734、旗と通信G2295〜2735。最後の区間には記録調の出入りを見るため第5章末の21コマと第7章冒頭の60コマを含める。月面の第6章はG2316〜2675。拡大画の「原寸」で1画像ピクセルを1 CSSピクセルで確認し、スクロールで移動する。「本編 G…」で対応時刻に戻る。
4. 「境界」は前後15コマずつの実MP4区間と資料。可逆動画の再生互換性に依存しない。速度図の網掛けは中央露光。1→2はマッチカット、5→6では動く煙と固定した月面の図を分けた。「31カット」から代表画を選ぶと本編の該当時刻と、絵コンテv5・v3・v4の比較、等倍画像を確認できる。代表画からの再生範囲はその章。
5. クレジットの外部URLだけが明示操作でブラウザの別タブを開く。通常の閲覧はすべてローカル。HTMLは検査用で、本編の配布時には添付用クレジットを使う。検証参考の実写、転載画像入りの比較、研究用キャッシュは配布対象から外す。

## 再現

リポジトリ直下、既存のChromeとPlaywrightを使用。試写用一時プロファイルはmaster/screening01/profile。環境変数を指定して1本ずつ実行する。再生成時は同じ試写ページ・サムネイル・テスト結果を更新する。既存の本編、master/01、各章、v3には書き込まない。

```bash
set -e
src="$PWD/tools/previs_onecut/retake_v4/master"
cache="$PWD/tools/previs_onecut/assets/v4_retake_assets"
export TMPDIR="$cache/master/screening01"
mkdir -p "$TMPDIR"
export PYTHONPATH="$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv"
export NODE_PATH="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules"
/opt/homebrew/bin/python3.14 -B "$src/screening.py"
node "$src/screening_test.cjs" controls
node "$src/screening_test.cjs" playback
swift -module-cache-path "$TMPDIR/SwiftModules" "$src/screening_av.swift" "$cache/Dear_Mars_720p30_mb_v4.mp4" >"$TMPDIR/av.json"
/opt/homebrew/bin/python3.14 -B "$src/screening_check.py"
```

## 検証記録

[専用の試験結果](../../assets/v4_retake_assets/master/screening01/controls.json)。macOSのGoogle Chrome 159.0.8154.113、Playwright 1.62.1。専用の永続プロファイルでヘッドレス起動し、ネットワークを無効にして file:// から実MP4を再生した。最初にサンドボックス内で起動が制限されたため、ブラウザ試験は通常の権限確認を経て実行。試写HTMLのSHA-256は `330f68ab44623b8ee562576b8b28d7306511a0b16c264873bf3745ca63747e3c`、クレジットは `9b6d272893837eac64683b4bcab3804a5da3a3b40fc6d7bdef52e89702bb094a`。

- 17区間の両端、1コマ後退・前進、31カット、重点の8・10・12点を試した。重点を第5章末に広げた際にテスト側で第6章単独の期待時刻まで変え、G2316の確認が一度タイムアウトした。章単独と重点の期待値を分けて最初から再検証した。第6章はG2316〜2675、重点はG2295〜2735で一致。
- 実提示の requestVideoFrameCallback.mediaTime、プレーヤーの表示番号、目標番号を照合。第6章の末尾から後退14回・前進9回の連打でG2670、続けて8回連続シークしてG2468に着地。全6境界で前後30コマの提示が連続し、直後に先頭へ復帰。6→7は1/4速でもG2661〜2690を順に提示し末尾停止。低速・ループ操作とシークは本編の映像を使うため、ループの飛び戻りに復号待ちが生じうる。
- 画面とリンクを確認。[1350×850](../../assets/v4_retake_assets/master/screening01/desktop.png) ／ [重点](../../assets/v4_retake_assets/master/screening01/focus.png) ／ [境界](../../assets/v4_retake_assets/master/screening01/boundary.png) ／ [412×800](../../assets/v4_retake_assets/master/screening01/mobile.png) ／ [タッチで半速再生](../../assets/v4_retake_assets/master/screening01/touch.png) ／ [拡大](../../assets/v4_retake_assets/master/screening01/viewer.png) ／ [850×390](../../assets/v4_retake_assets/master/screening01/landscape.png) ／ [320×700](../../assets/v4_retake_assets/master/screening01/narrow.png)。全幅でページの横あふれなし。狭幅の区間リストは横スクロール。タッチはChromeのエミュレーション。Tabでフォーカス移動、キーボードで操作説明の開閉、全画面の出入りを確認。ローカルの参照先163件を照合。外部URL9件の遷移は未実施。
- [Chrome等速](../../assets/v4_retake_assets/master/screening01/playback.json) は3,235コマ、ドロップ0、提示通知の欠番0。[提示時刻記録](../../assets/v4_retake_assets/master/screening01/presentation.json) の最初から最後の通知まで107.8289秒、最終PTSは107.8秒、時刻表示01:47:24。動画ファイルの尺は107.833333秒。
- [AVFoundation](../../assets/v4_retake_assets/master/screening01/av.json) はmacOS 26.7.3、Swift 6.4.4。制限下ではデコーダーが起動せず Cannot Decode で停止したため、権限確認後に同じ検査で再試行。AVAssetReaderで映像を全復号し、1280×720、30fps、420vの有効画素をSHA-256で数え、3,235枚すべて固有。各PTSが k/30 に一致、最終107.8秒。等速制限なしの読込・計算時間2.802秒。FFmpegとの画素単位の比較はこの検査に含めていない。
- [検証したファイルとSHA](../../assets/v4_retake_assets/master/screening01/proof.json)。本編は平均約45.5 Mb/s。Chromeでの試験はヘッドレスの提示通知まで。物理画面のちらつきや独立審査、実機のiOS・Safari・QuickTime Player、すべての端末での再生性能や他のデコーダーのレベル制限は未検証。
