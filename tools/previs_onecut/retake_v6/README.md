# Dear Mars　v6 撮影・試写記録

[V4〜V6 の保管先と閲覧手順](../../../docs/opening-previs/render-inputs.md#v4v6-の試写版の復元)

[各版の制作手順](../README.md) ／ [V7 の監督試写](../retake_v7/README.md) ／ [作品の現在地](../../../docs/opening-previs/TASKS.md) ／ [v5](../retake_v5/README.md) ／ [実写と物理量の確認](design/README.md) ／ [nanolizeの採用箇所](design/nanolize.md) ／ [審査記録](reviews)

## v6 完成版　2026-12-29（日本時間）

音声入り（V6 `Dear_Mars_720p30_mb_v6_sfx.mp4`） ／ 無音マスター（V6試写 `Dear_Mars_720p30_mb_v6.mp4`） ／ [監督試写室の取り出し方](../../../docs/opening-previs/render-inputs.md#v4v6-の試写版の復元) ／ 別の場所で開くためのZIP（V6 `Dear_Mars_v6_review.zip`）

全7章、1280×720、30fps、中央露光0.5。音声はAAC、48kHzステレオ。独立審査は [A](reviews/A02.md) 10/10、[B](reviews/B02.md) 10/10、[C](reviews/C01.md) 11/11、[D](reviews/D01.md) 9/9、[E](reviews/E01.md) 5/5。[35項目の変更前後](reviews/highlights.md) から章ごとの3列比較と独立審査205回の記録へ進める。

試写室で「比較」を選ぶと左にv5、右にv6が出る。境目をドラッグして同じ場所を見比べる。音はv6。発射台では出来事に合わせて左の再生速度が変わる。元のテンポを聴くときはv5を選ぶ。「審査」から各ゲートの判定、足音と振動、上昇高度と煙幕の音量、原音別の使用位置を確認できる。時刻表示は分・秒・コマ。

このページから開く試写室は制作機の元動画と比較画像を相対位置で参照する。ほかの場所に持ち出すときは約9.65GBのZIP全体を展開し、先頭の `index.html` を開く。展開用の空き容量は約9.66GB。動画3本と4,028組の比較画像が入っている。テスト用の初回120秒版や制作原板は入っていない。

[納品4ファイルのSHA-256](../assets/v6_retake_assets/master/SHA256SUMS.txt) ／ [照合の結果](../assets/v6_retake_assets/master/delivery.json) ／ [3種類の試写室の操作検査](../assets/v6_retake_assets/master_tests/bundle_check.json)。元の制作機の納品フォルダから `shasum -a 256 -c SHA256SUMS.txt` で確認できる。展開したZIP内のHTMLは同梱素材への相対パスに変えてある。

## 監督再試写の映像と音

[撮影・編集の時計](director/README.md) ／ [指摘別の測定記録](reviews/verification.md) ／ [効果音と監査](rescore/README.md) ／ [反復と採否](reviews/README.md)

30fps、3,456コマで115.200秒。初回の480p試写から発射台での待ちを144コマ詰めた。旋回中に点火し、支持を解いた後は実時間の運動を保つ。

v5音入り完成版とその採用原画3,116枚を照合する。変更前の評価用映像の SHA-256 は `f93f0d18a4a4cbd3e19c2e27efb662bb976709e6dbe81b8ec1e21bfcd75551e9`。[入力台帳](../assets/v6_retake_assets/baseline/v5_plates.json) に採用原画とそのハッシュを保存する。第5章は点火と初動の間隔および塔を通過する高さに合わせて延長する。第6章以降の演技の間隔は維持する。

| 章 | G（1始まり） | 開始秒 | 長さ | 変更範囲 |
| --- | --- | ---: | ---: | --- |
| 1 | 1〜360 | 0 | 360 | 船体の陰影、天の川・火星・題字の保護 |
| 2 | 361〜1084 | 12 | 724 | [穂、圧力、マンモス、狩人、投げ槍](scene02/readme.md) |
| 3 | 1085〜1384 | 36.133 | 300 | 暮れ方の階調、月面模様と雲の立体 |
| 4 | 1385〜1933 | 46.133 | 549 | [木部、室内の光、研究者の演技](scene04/README.md) |
| 5 | 1934〜2536 | 64.433 | 603 | [発射台、支持腕、射点の煙、噴射と上昇](scene05/README.md) |
| 6 | 2537〜2896 | 84.533 | 360 | [粉の堆積・重力、布と金属](scene06/README.md) |
| 7 | 2897〜3456 | 96.533 | 560 | [金面、AURORAの白い塗装と細線、火星の階調](scene07/README.md) |

[上映時計](../assets/v6_retake_assets/director/times.json) の F は章内1始まり、G は全編1始まり。毎秒30コマ。Gの開始は録音の (G−1)×1,600 標本、映像の (G−1)×512 ティックで合わせる。音声は48 kHz、映像のタイムベースは1/15,360。[音源・処理・ライセンス](rescore/README.md)を参照。

[初回の台帳](../assets/v6_retake_assets/clock.json)と[初回音響](audio/README.md)は120秒の時計に対応する。比較用原画のファイル名にはこの番号が残る。第5章の比較には、同一画角を基準にするものと、離床の同じ物理時刻を基準にするものがある。

## 実行と再現

[撮影、光学処理と審査](master/README.md) に、原板を引き継ぐ範囲と全数検査の順序を記載する。

起点は tools/previs_onecut。バイナリと比較画像、音声・キャッシュ、生成した数値ログは [v6専用のローカル出力](../assets/v6_retake_assets) に置く。旧版のキャッシュから原画を読み、元ファイルと未コミットの変更をそのまま保つ。版の違いを検出したらそのテイクを上書きせず、別名で開始する。

- [GPUの排他](serial.py) は旧版とv6の双方をロックする。超過した待ち時間を撮影時間には含めない。[時刻、PID、開始・終了・終了コード](../assets/v6_retake_assets/cycles.lock)を記録。レンダーは Apple M5 Pro、Blender 5.3.1、Cycles Metal、OpenImageDenoise、中央露光0.5、試写854×480、本番1280×720。実装、調査、計測、音声と判定は分ける。
- [nanolize](nanokit.py) は既存キットをバージョン固定して照合。Gitのblob、長さ、SHA-256を検査後に参照。計測は proofs、仕上げは lensfilm、検出は qc、材質は craft の該当機能を実行する。カードとシーン固有の処理は各記録で区別する。原典、比較原画、既存モデル、音源等のバイナリはローカルに必要。
- [原画台帳](master/timeline.py) は出所とハッシュ、[光学処理](master/stock.py) は表示光の変換と光学効果を担当。AgXで現像したPNGのsRGB符号化を戻した表示光に適用し、シーンのHDRを復元したとは扱わない。カメラのずれ、画角変更、画像の平面変形は追加しない。
- [原版の検出記録](../assets/v6_retake_assets/baseline/qc/qc.md)は自動検出の候補。旧G573→574は実カメラが太陽を横切る箇所で、全画面の平均輝度差は0.99/255。旧G692・700・708・716は草原を通過する区間。[切り出し](../assets/v6_retake_assets/baseline/flags.jpg)と本編を照合して判断する。一時停止と自動検出のヒット数は別に数える。

```sh
bash retake_v6/py.sh retake_v6/nanokit.py
bash retake_v6/py.sh retake_v6/master/timeline.py
bash retake_v6/py.sh retake_v6/master/finder.py
bash retake_v6/py.sh retake_v6/master/wedge.py pilot
```

## 審査の単位

[担当と検証の分担](design/team.md) と [Claude Code の計算・表示とローカルでの照合](design/opus.md) に、制作と検査を分けて記録した。

I01〜I10の番号は対象を示す。並行の作業があるため時系列と異なる。試行が失敗したときは同番号に英字を付け、比較素材と判定を両方残す。試行前の設定確認、表示テスト、計算精度の変更だけでは改善回数に加算しない。I01は穂、I02は草原の材質、I03は握り、I04は投げ、I05は木部と小道具、I06は月光とランプ、I07は顎・筆記と袖、I08は打ち上げ、I09は月面、I10は全編の光と音を対象とする。追加の改修にも別の審査官を割り当てる。

ゲートは A が静止画と比較、B が480p試写、C が720p本番と全境界、D が音と監査、E が両版通し。独立した審査で欠番や未確認の対象があれば合格扱いしない。同じ問題で3回続けて落ちたら方法を変更する。各ゲートの上限は50回。

追加したI11ではバイザーから船・火星への反射と遮蔽、I12では星野・月・雲・窓の光路、I13では槍を投げて遠ざかるときの毛艶と革の照りを扱った。I10の色と光は[7章の現像](reviews/I10.md)で、音は[先行試聴](reviews/IFX3.md)と本編のDで確認する。改善台帳は英字を含む試行ごとに変更前後の画像、参照した nanolize、審査結果と次の課題を収録する。

事前試写で残った箇所をI14〜I16に追加。I14では青空を横切る暗線の検出と散乱光の補間を比較。I15で原因を草の移植時の地形座標まで追い、原画を直したので本編の空は補間していない。I16では右の3歩、I16bでは着陸船からの左経路を含めて[同じ靴型を押し込んだ地形](scene06/README.md)にした。

I16cでは足跡の溝を斜面の接平面に沿わせた。[I17](reviews/I17.md) では寸法の換算を検算し、[図面の活字](scene04/README.md) を2字訂正した。比較の全件と採用した版は[改善の記録](reviews/README.md)で確認できる。
