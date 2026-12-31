# Dear Mars v5　独立検品

[V4〜V6 の保管先と閲覧手順](../../../../docs/opening-previs/render-inputs.md#v4v6-の試写版の復元)

[制作設計](../design.md)・[絵コンテ](../../../../docs/opening-previs/storyboard-v5/README.md)・[OPの現在地](../../../../docs/opening-previs/TASKS.md)。2026-12-26 の指示で、接続の検査範囲を火星のマッチカットも含む6区間に広げた。独立検品はユーザーの監督採用とは区別する。

映像・音・画像と検査用の大きなデータは [検査フォルダ](../../assets/v5_retake_assets) に置く。比較元は v4 の通し本編（V4 `Dear_Mars_720p30_mb_v4.mp4`） と元の原画。新しい各ゲートの資料はゲート名と2桁の回数で区別する。実装側の撮影テイク番号は審査回数に含めない。審査官の回答を A01.md などへ保存する。判定は各回、別コンテキストの Astra 6.3 High が行う。画像不足、違和感、v4からの品質低下、数値違反、未検証は次のゲートへ進めない。3回連続不合格なら調査・設計へ差し戻し。上限は各50回。

## 審査履歴

司令塔が配分、全体の撮影キューと結合を担当。初期調査と月面の別案は `design`（Astra 6.3 High）、草原の操演・撮影と撮影後の足裏・手指・前景の検査は `visual`（同 Medium）、CC0 録音の選定と音響は `sfx`（同 Medium）。`gate_*` はいずれも各回限りの別コンテキストの High。提出前の試し撮り、対照撮影、診断中の停止は下表の件数に含めない。

| 独立審査・原文 | 判定 | 指摘と対応、または確認結果 |
|---|---|---|
| [gate_a01](A01.md) | FAIL 4/9 | 火星の境界で星が急にぼける。穂と木、槍先と獲物、走者同士が重なり、踏圧に円形の余分な領域がある。地球と旗、手袋と着陸船も重なる。星図を統一し、穂の表面に合焦。接地は実際の足裏に限定し、肩越しの位置と月面の軌道を設計し直した。 |
| [gate_a02](A02.md) | FAIL 8/9 | 月面で着陸船の脚が背中から急に現れ、地球を旗の裾と竿が横切る。2回目で `design` を再招集し、[検討した別軌道](../scene06/research/README.md)を参考に早い段階で目線を上げ、地球と着陸船をそれぞれの奥行きで分離。 |
| [gate_a03](A03.md) | PASS 9/9 | 旗の圧入・離手・通信と地球の視認性を再検査。252,813本の視線で地球の遮蔽0。変更しなかった他の画、手指、接地、フィルム等も再審査した。 |
| [gate_b01](B01.md) | PASS 10/10 | 480p で全編を試写。並走1.70秒、離手と着地、紙面直後の立体化、地球と旗と通信の動きを確認。全3,116枚に重複なし。前後15コマの本編との一致は6区間180枚、全境界で停止0・接線差0。[試写動画](../../assets/v5_retake_assets/B/01/Dear_Mars_480p30_mb_v5.mp4) |
| [gate_c01](C01.md) | PASS 11/11 | 720p 無音版を等速で試写。6境界の実画、接線、速度と全章の仕上がりを確認した。穂が樹冠を横切るのはピントを奥へ送るときの視差。旗の初接地、地球、着陸船、粒状感の出入り、全7章の光や質感を維持。 |
| [gate_d01](D01.md) | FAIL 7/9 | G929〜933の股下にジェット由来の笛音。G2115の離床直後が最大音量で、煙幕の音量が及ばない。風の元録音の変更、噴流と離床の音量曲線の再設計を `sfx` に差し戻した。 |
| [gate_d02](D02.md) | PASS 9/9 | 股下を実録の風に替え、最大音量を煙幕に移した。等速復号と全編同じゲインでの試聴、176キュー、服内の静けさ、全境界、原音とキャッシュ、映像の再検査を通過。 |
| [gate_e01](E01.md) | PASS 5/5 | 無音・効果音入りを全編等速で独立審査。両版の映像、音の意味と同期、8点と前作の維持、試写室4版、全キューとクレジット、ZIPの全8ファイルが合格。 |

全5ゲート、別コンテキストで計8回審査した。連続不合格はAの2回が最多。3回連続の差し戻し条件、各ゲート上限50回にはいずれも達していない。Aでは2回目で調査担当を再招集した。監督の採否は未決定。

最終判定後に [全8回の照合](../../assets/v5_retake_assets/verify-E.log) を実行。提出目録の延べ10,957件と同梱8ファイル、ZIP、台帳と音声キャッシュのハッシュが一致した。完成版の識別には [配布目録](../../assets/v5_retake_assets/E/01/archive.json) を使う。

## A　原寸、連続原画、実測

各回の番号の下の各章に `evidence.json` を置く。Fは1から始まる章内コマ、Gは1から始まる通しのコマ、Kはv4の対応する原板時刻。動画開始時刻は (G−1)/30 秒。画角などを変更したテイクはv4の同時刻と見比べる。旧指示を踏襲する箇所も比較する。

| 番号 | 検査する内容 | 主な資料 |
|---|---|---|
| 01 | 天の川、火星と題字、AURORAの消失点、原板間の同時刻と実接線 | 01 の sequence、details、glint、comparison、shared と step、motion。原寸は scene01 の out / in テイク |
| 02 | F451付近の風を受ける穂が中央近くに収まり、木と山が美しくぼけるか | 02 の pollen、seed、test/frames と test/qa |
| 03 | F526〜540で先行倒れ0%、F541の右前足の接地、半径と範囲外の倒伏 | 02 の fifteen、foot-1〜3、pressure、test/foot.json、control の対照4枚と露光 |
| 04 | 投げ手のすぐ右後ろに肩・槍が入り、奥の獲物、砂塵、3人の動き、疾走感と握りを損なわないか | 02 の action、throw、chase、test/qa と control/grip.json |
| 05 | 肩越し並走は1.5〜2.0秒か。引き、振り抜き、離手、横俯瞰を区別 | 02 の action、chase、test/qa/tps.json、関係する動作スクリプト |
| 06 | 顔と三指の鉛筆把持を保ち、設計図が収まった直後に立体フレームが現れ、途切れず発射台につながるか | 04 の scene、drawing-native、wire-native、wire-1〜2、holdout、rail と before。原寸は scene04/native01 と v4 |
| 07 | 乾いた細粒、靴溝、旗の根元と飛砂、圧入、初接地までの変位0.000mm | 06 の sand-native、contact、settle、press、dust、reverse、plates/fixed.json |
| 08 | 宇宙飛行士の周りの明確な視差、手を離して胸元へ移る通信、地球・旗・着陸船と金面の読みやすさ | 06 の orbit、grip、wide、radio、radio-native、visibility、rail、plates/frames |
| 09 | 粒状感、にじみ、軟焦点、色収差、ビネット、黒と白の階調が見え、煙幕で入り、金面で抜けて操縦席がクリアか | 06 の film-1to1、film-full、film-entry、film-exit、envelope、film.json、film/ |

02 の test と control、06 の plates は元の撮影データへの相対リンク。06 の film がフィルター適用後の原寸。S2の操演、S4の組み立て、S6の回り込みの実時間の見え方は B でも検査する。静止画だけで動画審査を済ませない。

### A　02 で増やした資料

- 天の川の原寸 [星野の調査](../scene01/stars.md)。星と火星の同時刻対照は `01/stars.json`、`milky.png`、`skyline.png` と `twilight.png`。撮影原画は `scene01/out03` と `scene01/stars01`。入側 F0 は同時刻の測定専用。軌道は入側 F12 まで、星図の原寸撮影は F217 まで。F186〜217 では同一時刻、同一カメラの露光2枚から滑らかに旧原画へ戻す。
- `02/test/qa` の `footprint.json` と同名の図は足裏の実メッシュと根の照合。`separation.json` は木々と穂、肩越しでの槍と獲物、走者の頭の位置。風のみの対照、俯瞰、握りは `02/control`。接地の数コマにある固定構図と、章をまたぐカメラの連続性は別に調べる。
- 月面の手元と着陸船の関係は `06/separation.png` と `separation.json`。投影した外接凸包の分離軸から隙間の下限を出す。図は整数コマの中央時刻。地球に向けた視線の通り方は `visibility.png` と撮影番号に対応する `scene06/sight*/visibility.json`。軌道の切り替えと対照撮影は `06/camera_split.json`。

### A　03 の月面

- [画づくりと実測方法](../scene06/README.md)。第1〜3回の構図は `06/arc-history.png`、円盤の遮蔽率は `06/occlusion.png` で比較。地球の出現は `06/emerge.png`、前回隠れた16枚は `06/pass-3.png`、F159〜178の全体は `06/switch.png`。F213以降の回り込みは `06/depart.png`、`06/space-2.png`。同時刻の無加工原画と現像後の原寸は `06/plates/frames` と `06/film`。
- 宇宙服全体と着陸船の位置は `06/blocking-1.png`、`06/blocking-2.png`、`06/backdrop.png`、`06/blocking.json`。手袋は別途 `separation.json`。球から月の稜線・着陸船までの下限は `terrain.json`。宇宙服と旗を通る実際の視線は `scene06/sight09/visibility.json`。軌道の1/8コマ評価は `06/plates/orbit.json`。
- Scene 1、2、4 の原画と検査は第2回から変更なし。各ファイルの同一性は第2回の提出目録で再照合。

## B　480p での動き

通しを等速で再生し、見逃しやすいコマは拡大・スローでも確認する。時刻の対応は `frames.json` の `G`、`scene`、`frame`、`old_G`。動きの比較元は v4 の完成動画と同じ動作のコマ。`comparison` 内に旧通しの抜粋と絵コンテ31カットを並べる。前後の接続は 12、23、34、45、56、67 の各フォルダにある。

| 番号 | 再生で見ること |
|---|---|
| 01 | 宇宙船の消失、火星の明暗とタイトル、天の川、草原の空への抜け。境界とテイクの切り替えでの鮮明さ |
| 02 | 穂先への寄りと風、事前倒伏、力の乗り方、足と地面の位置 |
| 03 | 股下から右肩への流れ、肩と手、獲物と走者、揺れや疾走感、足運びと砂煙 |
| 04 | 並走と引き、投擲、横俯瞰のテンポ。離手から次章の着地まで |
| 05 | 立体雲と月から海と書斎へ。顔、定規と手首、三指把持と筆先 |
| 06 | 描き終わりから紙面、立体、起立、発射台まで。紙の静止や不自然な加速の有無 |
| 07 | 散水・点火・離床、チルトアップ、煙幕から月面の砂、フィルターの入り方 |
| 08 | 静止から旗の接地、圧入、飛砂、離手、通信。オービットの速度や切り返し、地球と着陸船の視差 |
| 09 | バイザーへの寄り、フィルターの抜け、反射と船内、船外の AURORA、火星とタイトル |
| 10 | 全編の尺と時間軸、境界の速度と連続性、重複フレーム、その他の v4 からの後退 |

### 章内での原板の切り替え

B と C は境界6区間と別に、撮り直しの始点と終点、星の露光と軌道、走路の横風、月面の原板やフィルターが切り替わる14か所を調べる。[章内の照合](../master/rejoins.py) が作る `joins.json` の G は受け側の先頭。`joins/s04-424/view.png` などの上2段と下2段を比較する。同じ場所の `light.png` は復号後の輝度、微細な明暗、前コマからの変化と移動を補償した後の残差。被写体が別のものを隠す変化や飛砂も残るため、残差の大きさだけで合否を決めない。

本編の `approach.png` は接地前の15枚、`pressure.png` は右前脚の6枚。`approach.json` には旧版時計と現行時計が一致する区間だけを用い、4層の倒伏数と追加5種の圧力、各コマの復号ハッシュを記録する。走路の草を直す前後は `crosswind.png` を縦方向に6コマずつ見る。該当する画は G970〜975。カメラの移動中も草が手前を横切るが、画面上の空に大きな筋が出ないかを確認する。

予備試写で見つかった解像度の混在は独立判定に提出する前に修正した。[設計図の比較](../../assets/v5_retake_assets/qa/daily/comparison-4.png)・[設計図の時系列](../../assets/v5_retake_assets/qa/daily/sharpness-4.png)では、F395〜414 で隣接する輝度ラプラシアン標準偏差の差の最大値が 10.84 から 1.05 に減少。[固定中の砂](../../assets/v5_retake_assets/qa/daily/sharpness-6.png)では、フィルム処理前の F28→29 で平均絶対差が 3.73 から 1.37 に減少した。ここでの差分は8 bitの輝度値。高さ方向の撮影寸法は [Scene 2 の試写検査](../scene02/preview.py) で 854×480 の表示比に対応した値を検証し、実カメラを変更せず検査側でも同じ寸法で接線を比較する。

## C　配布解像度の原画と境界

全編の等速試写に加え、各境界は送り15コマと受け15コマの実映像をつないだ `boundary.mp4`、`transition.png`、`edge.png`、`motion.png` と `motion.json` を参照。動画が同一の画素列かは `excerpt.json` と本編の復号ハッシュで照合。煙中に切り替わる固定の月面カメラは煙を追うカメラと別に測る。

- [撮影原画の検査](../master/exposure.py) は各コマの PNG ヘッダー、撮影設定、露光、元の撮影票まで戻る。各テイクの処理装置はログの Path tracing on と Denoising on で確認し、設定や記録の照合値とともに `exposure.json` に保存。ログに含まれる対照写真や再撮影は本編枚数から除く。
- [復号した画の比較](../master/legacy.py) が作る `preserved.json` の `copied` はスライスを再使用した枚数。`reencoded` は原画を保ち、周りの画が変わるため原画から新たに符号化した枚数。各成分の誤差が v4 より大きいコマは `higher` に G で記録。`preserved` 内のグラフは同じ原画を用いる区間ごとに分ける。復号器を通した粒状感は `quality.json` の `grain` に記録。傾きの小さな中間調で、粒を加える前の同一画像からの差に対する回帰係数を使う。

| 番号 | 審査対象 |
|---|---|
| 01〜06 | 各境界を順に個別判定。位置・姿勢・接線、レンズと画の連続性、停止や逆行、境界の前後の主役の読み取り |
| 07 | 1280×720、30fps、MB 0.5、Metal と OIDN、音声なし、PTS・全コマと実時間再生 |
| 08 | Scene 2 の4点、走者・獲物と槍の前後、風・足元と合焦の原寸検査 |
| 09 | Scene 4 の顔と三指、紙からの立体化、勢いを保った切り替え |
| 10 | Scene 6 の細かい砂・軌道・フィルター、停止と圧入、離手と通信、金面への移動 |
| 11 | 既存7章のルック、光や運動、原板再使用と再圧縮による v4 比の劣化の有無 |

### C　01 の照合記録

本編（V5試写 `Dear_Mars_review_v5/Dear_Mars_720p30_mb_v5.mp4`）を実時間で復号。全3,116コマで時刻の抜けなし、YUV と RGB それぞれで画の重複0。[撮影票](../../assets/v5_retake_assets/C/01/exposure.json) の対象は14テイク。試写と本番の両方で撮った751コマは[同時刻のカメラを照合](../../assets/v5_retake_assets/C/01/sampling.json)し、世界行列、レンズ、被写体までの合焦距離、絞り、露出の差が0。表示アスペクト比をそろえる際の縦画角差は最大4.23×10⁻⁸ rad未満。

| 前後15コマの動画 | 本編 G | 対象 | カメラ速度の最小値 | グラフ |
|---|---:|---|---:|---|
| [1 → 2](../../assets/v5_retake_assets/C/01/12/boundary.mp4) | 346〜375 | 火星と題字 | 0.1304 m/s | [位置と接線](../../assets/v5_retake_assets/C/01/12/motion.png) |
| [2 → 3](../../assets/v5_retake_assets/C/01/23/boundary.mp4) | 1070〜1099 | マンモスと飛ぶ槍 | 15.2575 m/s | [位置と接線](../../assets/v5_retake_assets/C/01/23/motion.png) |
| [3 → 4](../../assets/v5_retake_assets/C/01/34/boundary.mp4) | 1370〜1399 | 月と窓 | 2.1924 m/s | [位置と接線](../../assets/v5_retake_assets/C/01/34/motion.png) |
| [4 → 5](../../assets/v5_retake_assets/C/01/45/boundary.mp4) | 1919〜1948 | 発射台 | 0.3362 m/s | [位置と接線](../../assets/v5_retake_assets/C/01/45/motion.png) |
| [5 → 6](../../assets/v5_retake_assets/C/01/56/boundary.mp4) | 2182〜2211 | 煙幕 | 0.9499 m/s | [位置と接線](../../assets/v5_retake_assets/C/01/56/motion.png) |
| [6 → 7](../../assets/v5_retake_assets/C/01/67/boundary.mp4) | 2542〜2571 | 金バイザー | 20.6064 m/s | [位置と接線](../../assets/v5_retake_assets/C/01/67/motion.png) |

[接続の数値](../../assets/v5_retake_assets/C/01/continuity.json) は各境界で実際に使った主カメラを前後15コマにわたり1/8コマ間隔で測定。6箇所の停止0、同時刻の接線差0。抜粋は復号YUVの一致を180コマで確認した。煙の向こう側の月面カメラは[露光内の測定](../../assets/v5_retake_assets/C/01/56/fixed.json)と[採用した94コマの撮影票](../../assets/v5_retake_assets/C/01/sampling/fixed-camera.json)で0.000mm。[章内の14箇所](../../assets/v5_retake_assets/C/01/joins.json)では切替時の動きを補償した明暗の残差が周囲の最大値を超えた箇所は0。

v4 と同一の原画は2,052枚。独立してそのまま使える1,041枚は圧縮スライスと復号画が一致。[原画から符号化した1,011枚](../../assets/v5_retake_assets/C/01/preserved.json)は同じ原画に対する輝度・青色差・赤色差の実効誤差が増えたコマがそれぞれ0。復号した RGB の輝度の平均絶対差は 0.6834 → 0.5524。[月面の粒状感](../../assets/v5_retake_assets/C/01/preserved/meter.png)は最大強度を保つ295コマで復号後に平均99.23%残った。比較シート作成時は、854×480 と1280×720 の縮小結果の高さが1pxずれたところで検査を停止。シートの列幅を768pxにそろえて資料生成を再開し、動画・原画は変更していない。

## D　効果音入りマスター

[素材の台帳](../audio/sfx_cache/sfx_manifest.json) と [イベント](../audio/audio_cues_v5.json) を個別に照合。入力ファイル内で音が始まる位置と、映像イベントの開始コマの両方を確認する。比較は、音量を場面ごとに自動調整しない等しいゲインの再生でも行う。

| 番号 | 審査対象 |
|---|---|
| 01 | 7章の開始位置、フレーム番号と48000 Hz音声の対応、撮影・演技からの抽出根拠、重複や取りこぼし |
| 02 | 宇宙の低域と船の減衰。草風、踏み込み、股下、足音、砂塵、獲物の声と槍 |
| 03 | 静まる風、波、書斎、筆記、定規、起立と5秒前の合図 |
| 04 | 散水、蒸気、点火と上昇、煙幕でのピークと急な減衰 |
| 05 | 真空での服内音だけの静けさ、旗が当たる瞬間の低域、胸の操作と短いビープ・ノイズ |
| 06 | 船内、計器と船外の推進、火星と題字での余韻と末尾 |
| 07 | 実際に復号した音のクリップ、音圧と帯域、全境界、ループの継ぎ目、急な途切れや雑音 |
| 08 | 無音版との映像同一性、全パケット・復号画・時刻、音声の先頭と末尾 |
| 09 | CC0 原典、加工と生成履歴、キャッシュ SHA、CLI 監査と再生成手順 |

### D01 の提出資料

- [全キューと調達元](../../assets/v5_retake_assets/D/01/input/cues.md) と [開始点の抽出](../../assets/v5_retake_assets/D/01/studio/anchors.json)。章ごとに5、125、5、14、14、5、8件の合計176件。[録音と加工の照合](../../assets/v5_retake_assets/D/01/studio/rights.json) は原音25件と加工145件。実使用は23原音と108加工音。[CLI 監査](../../assets/v5_retake_assets/D/01/sound/audit.json) の空配列は指摘なし。
- [全体の波形](../../assets/v5_retake_assets/D/01/sound/all.png) ／ [点火・離床](../../assets/v5_retake_assets/D/01/sound/launch.png) ／ [無響の月面](../../assets/v5_retake_assets/D/01/sound/landing.png) ／ [画と効果音の対応11枚](../../assets/v5_retake_assets/D/01/sound/timeline)。最終AACは48kHz・2ch、4,985,600サンプル、余白とクリップ0、4倍補間の最大値−2.2584dBFS、EBU R128で−23.2 LUFS、最大−2.3dBTP。発射直後のG2167〜2196は−14.82dBFS、旗の接地前G2201〜2281は−56.82dBFS（実効値）。月面の空気の音は付けず、服内の呼吸と装置だけにした。G2290の竿は155Hzで高域を落とし、G2408の操作音は1,800Hz・119ms。
- [音の位置](../../assets/v5_retake_assets/D/01/sound/alignment.json) はキュー開始と各秒・章の変わり目の計221箇所で、非圧縮の合成音と復号AACの相互相関を測定。最大ずれ0サンプル、最小相関0.99878以上。これは再符号化のずれを調べるもので、録音内の物音の始まりは別に[全キューを一音ずつ測定](../../assets/v5_retake_assets/D/01/sound/stems.json)。個別の音を加算した結果と圧縮前の合成音との差は最大6.99×10⁻⁸。さらに[原音だけを複製した再制作](../../assets/v5_retake_assets/D/01/recovery.json)では候補を含む全加工音、時刻、非圧縮音、音声入りMP4全体が一致。
- 本編から切り出した境界の音は前後2秒ずつ。[1 → 2](../../assets/v5_retake_assets/D/01/sound/12.wav) ／ [2 → 3](../../assets/v5_retake_assets/D/01/sound/23.wav) ／ [3 → 4](../../assets/v5_retake_assets/D/01/sound/34.wav) ／ [4 → 5](../../assets/v5_retake_assets/D/01/sound/45.wav) ／ [5 → 6](../../assets/v5_retake_assets/D/01/sound/56.wav) ／ [6 → 7](../../assets/v5_retake_assets/D/01/sound/67.wav)。[映像の比較](../../assets/v5_retake_assets/D/01/masters.json) はH.264のストリーム、復号YUV、各サンプルの時刻・サイズ等が一致。

### D02 の提出資料

- [再配置した音と原音](../../assets/v5_retake_assets/D/02/input/cues.md) ／ [映像・音声の位置](../../assets/v5_retake_assets/D/02/sound/timeline) ／ [初回との差](../../assets/v5_retake_assets/D/02/sound/crest.json)。176件すべての開始コマは同じ。15番と159〜163番だけを修正。圧縮前の差はG914〜957とG2077〜2196に限られ、残る2,952コマのサンプルは左右とも完全一致した。
- [股下の風](../../assets/v5_retake_assets/D/02/sound/wind.png) は換気口を通る実録の風に変更。480Hz以上に対する2,700〜2,880Hzの割合はG931で31.15%→0.53%、G929〜933の最大でも1.36%未満。2,790Hzだけを測った場合はG931で0.094%。足裏の衝撃、足音、鼻息、槍の風切りは保持した。
- [点火から煙幕](../../assets/v5_retake_assets/D/02/sound/dynamics.png) では点火を少し下げて離床音の立ち上がりを長くし、煙幕の噴流を強めた。1コマの実効値はG2172、最大振幅はG2187、400msの瞬間ラウドネスはG2193が最高で、すべて煙幕の中に収まった。[月面](../../assets/v5_retake_assets/D/02/sound/landing.png) に入るG2197で遮断。直前1秒からG2201〜2281の服内音へ41.96dB下降。旗はG2290、胸の操作音と無線はG2408。全体−23.9 LUFS、4倍補間ピーク−1.7315 dBFS、クリップ0。
- [映像の照合](../../assets/v5_retake_assets/D/02/masters.json) ／ [221箇所の同期](../../assets/v5_retake_assets/D/02/sound/alignment.json) ／ [音声の波形](../../assets/v5_retake_assets/D/02/sound/all.png) ／ [個別の復元](../../assets/v5_retake_assets/D/02/sound/stems.json) ／ [スキルの監査](../../assets/v5_retake_assets/D/02/sound/audit.json)。原音25件と加工音146件、監査指摘0。25原音から[別フォルダに作り直した結果](../../assets/v5_retake_assets/D/02/recovery.json)は非圧縮音もMP4全体も一致。全3,116コマの映像と時刻は無音版と一致し、AACの最大ずれは0サンプル。音の境界は [1 → 2](../../assets/v5_retake_assets/D/02/sound/12.wav) ／ [2 → 3](../../assets/v5_retake_assets/D/02/sound/23.wav) ／ [3 → 4](../../assets/v5_retake_assets/D/02/sound/34.wav) ／ [4 → 5](../../assets/v5_retake_assets/D/02/sound/45.wav) ／ [5 → 6](../../assets/v5_retake_assets/D/02/sound/56.wav) ／ [6 → 7](../../assets/v5_retake_assets/D/02/sound/67.wav)。

## E　完成版の通し試写

| 番号 | 審査対象 |
|---|---|
| 01 | 無音版を全編等速で試写。尺、構図、動き、接続と余韻 |
| 02 | 効果音版を全編等速で試写。映像との一致、音圧と静寂、音の意味と同期 |
| 03 | 再生ファイルの同一性、意図しない劣化・重複・停止、監査と各ゲートの整合 |
| 04 | 比較版は左が v4、右が v5。旧時計の再生、音声版の再生、目次、修正8点とコマ送り、SE一覧とクレジット |
| 05 | 全体の演出、v4の維持事項と8点の仕上がり、未解決の違和感の有無 |

### 提出前に見つけた試写室の問題

1. 初回の比較専用MP4で、左右の画をパイプで渡した際に原色と伝達特性の情報が落ちた。[当時のメタデータ](../../assets/v5_retake_assets/baseline/missing-colour-tags.json)。両側の原画と同じ属性をYUVの各フレームに指定して書き出し直し、全3,116コマの属性・時刻を確認。マスターはこの工程を通らない。
2. 区間の再生終了時に、Chromeで停止位置の次を1コマ見せてから戻っていた。[修正前の表示時刻](../../assets/v5_retake_assets/baseline/preflight-edges/edges.json)。指定した最後のコマの提示通知で止めるように変更した。更新したHTMLを同じ保存先に置き、ZIPを作り直して展開後の操作も再検査。撮影済みの本編・比較動画・境界動画の尺は変えていない。

### E01 の提出資料

| 確認箇所 | 制作機での検査 |
|---|---|
| [無音](../../assets/v5_retake_assets/E/01/play-silent.json)と[音声入り](../../assets/v5_retake_assets/E/01/play-sfx.json) | FFmpegで各3,116コマを別々に等速復号。[映像と時刻の一致](../../assets/v5_retake_assets/E/01/masters.json)を再検査。 |
| [macOSのAVFoundation](../../assets/v5_retake_assets/E/01/native.json) | 有効画素を行ごとに読み取り、両版とも3,116枚すべて固有、画素列一致。音声は0秒始まり、ステレオ4,985,600サンプル、クリップ0。 |
| [左右比較の計測](../../assets/v5_retake_assets/E/01/comparison.json)と[画面](../../assets/v5_retake_assets/E/01/ui/pair.png) | 左右を同期した別の2560×720の動画。左はv4の時刻対応表で選んだ画、右はv5。全フレームの時刻と色指定を検査。再符号化した比較版と元の復号画の輝度の平均絶対差は左0.578、右0.618。効果音はv5から無変換で複写し、AACの全パケットと時刻の一致を確認。 |
| [Chromeの操作記録](../../assets/v5_retake_assets/E/01/ui/browser.json)と[WebKit](../../assets/v5_retake_assets/E/01/ui/webkit.json) | Chromeは7章と全176キューへの移動、再生位置を保った版の切り替え、区間反復、速度・消音・コマ送りを確認。WebKitは各修正点のコマと4版への移動、冒頭の再生。幅320〜1440pxで横方向のあふれ0。[表紙](../../assets/v5_retake_assets/E/01/ui/desktop.png) ／ [月面の5件](../../assets/v5_retake_assets/E/01/ui/radio.png) ／ [狭幅の表示](../../assets/v5_retake_assets/E/01/ui/phone.png) |
| [区間の表示時刻](../../assets/v5_retake_assets/E/01/ui/edges.json) | 全6境界それぞれ30コマを監視し、範囲外と欠落0。煙幕の反復ではG2182〜2211を2周してG2182に戻ることを確認。v4の単独再生は元の尺で3,235コマの提示を確認。 |
| [Chromeでの全編等速再生](../../assets/v5_retake_assets/E/01/ui/projection.json) | 更新後のHTMLで[効果音入り](../../assets/v5_retake_assets/E/01/ui/clock-sfx.json)、[無音](../../assets/v5_retake_assets/E/01/ui/clock-silent.json)、[左右比較](../../assets/v5_retake_assets/E/01/ui/clock-pair.json)を連続して再生。読み込み時に提示した最初のコマから最終コマまで、各3,116枚の通知を計測。画面のコマ番号と表示時刻のずれ、ドロップ、破損、途中での読み込み待ちは各0。[最終照合](../../assets/v5_retake_assets/E/01/inspection.json) |
| [ZIPの内容](../../assets/v5_retake_assets/E/01/archive.json)と[展開検査](../../assets/v5_retake_assets/E/01/unpacked/result.json) | 8ファイルを個別にSHA-256で照合。日本語と空白を含む一時フォルダに展開し、[操作検査](../../assets/v5_retake_assets/E/01/unpacked/browser.json)を繰り返した。 |

画面操作と提示枚数は制作機上のヘッドレスChromeと非表示のWKWebViewによる検証。外部ディスプレイ、実機のスピーカー、劇場の音量、iOS実機、監督による視聴と採否は対象外。
