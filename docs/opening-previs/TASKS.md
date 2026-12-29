# Dear Mars OP の制作進捗

[OP 資料トップ](README.md) ／ [決定事項](decisions.md)

## 2026-12-29 通し映像 v7

**監督試写用として承認。** [最新の試写室](../../tools/previs_onecut/assets/v7_retake_assets/master/index.html) ／ [章付き軽量版](../../tools/previs_onecut/assets/v7_retake_assets/master/Dear_Mars_v7_preview.mp4) ／ [音声入り本編](../../tools/previs_onecut/assets/v7_retake_assets/master/Dear_Mars_720p30_mb_v7_sfx.mp4) ／ [新旧の比較シート](../../tools/previs_onecut/assets/v7_retake_assets/master/Dear_Mars_v7_changes.jpg) ／ [試写ZIP](../../tools/previs_onecut/assets/v7_retake_assets/master/Dear_Mars_v7_review.zip)

[撮影計画と分担](../../tools/previs_onecut/retake_v7/design/README.md) ／ [7章の撮影と編集](../../tools/previs_onecut/retake_v7/README.md) ／ [監督指摘と審査](../../tools/previs_onecut/retake_v7/review/README.md) ／ [試写と復元](render-inputs.md)

全7章、1280 × 720、30 fps。v6から発射の後半を256コマ短縮し、全3,200コマ、1分46秒20コマ。発射場以前の時刻は固定し、点火を45コマ後ろへ送った。月面以降は8秒16コマ早い。v6と比較するときは同じ上映時刻と同じ演技の時刻を区別する。

| v7 時刻 | 変更点 |
| --- | --- |
| 00:49 | 左手の5指と前腕を調整。顎を下から支え、指を緩めながら図面に戻す。袖と肘の接触も再確認 |
| 01:05 | Google AI Studioの無料利用で生成したGemini TTSの英語6語を管制音に加工。01:08.400の点火に最後の強勢を合わせる |
| 01:14 | 大小の霜が機体に沿って落ち、日射と噴射光を拾う。旧版の同じ演技はG2176、新版はG2221 |
| 01:16 | カメラが真下に入る前に発射を終了。G2278〜2285の8コマを煙だけで覆い、砂の接写に移る |
| 01:19.100 | 旗の先端が地面に届く。飛砂と盛り上がりを見せてから引き、人影、宇宙服、旗、着陸船を順に入れる |

- [独立審査と制作側の確認](../../tools/previs_onecut/retake_v7/review/README.md) は Claude Code Opus 5.6 の7項目、追加3枚を含む比較表41枚で要修正0件。Codex が映像、音、全コマの時刻、6境界、比較試写、復元を確認した。監督本人の最終採否は試写後。
- 船の外装と翼、草原の山と霧、地面の振動、夕雲と月光、研究者の服、発射場遠景、宇宙服とバイザーも調整。旗は金色の部分の変形を抑え、縁に布の動きを残した。地面からの引きで画面内の移動のピークは1コマ94.55画素から57.40画素へ下がった。
- 本編、軽量版、左右比較を等速で復号。重複、欠落、音声の時間ずれはいずれも0。試写室とZIP展開物をChromeとWebKitで操作。全3,200枚と復元用の音源を展開し、同じ環境での再出力は本編と全バイト一致。[照合値](render-outputs-v7.sha256)
- `bash tools/check.sh` で解析、Python 34件、Flutter 974件が通過。ゲーム本体に変更はなく、iOS実機への組み込みや別端末での再撮影は未実施。
- [モデル台帳](../assets/models.yaml)201件。配管の原本と台帳を個人用Driveに保存し、[撮影素材の保管先](../assets/TASKS.md)を照合した。公開リポジトリには本編、連番原画、録音や試写ZIPを含めない。

**v8 候補**　顎を支える指と皮膚の柔らかい接触、月の砂粒が戻って地表に残す小さな崩れを実寸の寄りで検討する。小型端末では、明るい環境での暗部と低い音量での管制の聞こえ方を試写してから調整する。

## 2026-12-28 通し映像 v6 の監督修正

**2026-12-29（日本時間）完成。** [音声入り](../../tools/previs_onecut/assets/v6_retake_assets/master/Dear_Mars_720p30_mb_v6_sfx.mp4) ／ [無音マスター](../../tools/previs_onecut/assets/v6_retake_assets/master/Dear_Mars_720p30_mb_v6.mp4) ／ [監督用の比較試写室](../../tools/previs_onecut/assets/v6_retake_assets/master/index.html) ／ [持ち運び用ZIP](../../tools/previs_onecut/assets/v6_retake_assets/master/Dear_Mars_v6_review.zip)

全7章で115.200秒、1280×720、毎秒30コマ、全3,456コマ。初回試写の監督指摘を受け、草原の画面全体の6拍、逆手での投擲、月の固定、F-1の引出線を修正。旋回中に噴射を始め、離床までの待ちを144コマ短縮した。離床後は塔の通過まで11.436秒。機体と塔の表面、煙・炎・水、遠景の草、机とランプ、布と細砂、銀箔、探査船の噴流も見直した。[指摘別の照合](../../tools/previs_onecut/retake_v6/reviews/verification.md) ／ [上映の時計](../../tools/previs_onecut/retake_v6/director/README.md) ／ [音と権利](../../tools/previs_onecut/retake_v6/rescore/README.md)

[35項目の比較早見表](../../tools/previs_onecut/retake_v6/reviews/highlights.md) ／ [全205試行と差し戻し170回](../../tools/previs_onecut/retake_v6/reviews/README.md) ／ [担当と独立判定](../../tools/previs_onecut/retake_v6/design/team.md) ／ [Opus 5.6の検証](../../tools/previs_onecut/retake_v6/design/opus.md)

- 独立審査は[A](../../tools/previs_onecut/retake_v6/reviews/A02.md) 10/10、[B](../../tools/previs_onecut/retake_v6/reviews/B02.md) 10/10、[C](../../tools/previs_onecut/retake_v6/reviews/C01.md) 11/11、[D](../../tools/previs_onecut/retake_v6/reviews/D01.md) 9/9、[E](../../tools/previs_onecut/retake_v6/reviews/E01.md) 5/5。6境界は接線差0、停止0。音の有無で復号画に差はなく、クリップとライセンス監査の指摘も0。
- ローカルの試写室とZIP展開後でChromeとWebKitの操作・再生を確認。`bash tools/check.sh` は解析・OP仕様・Flutterテスト722件を通過。モデル台帳200件と新しいTripo 8Kの[入力ハッシュ](render-inputs-v6.sha256)を照合。バイナリのコミットと外部配布はしていない。
- 実機のスピーカーによるステレオ通し上映、iOS実機上の再生、画面から隠れた形状を含む全メッシュの再検査は未実施。最初の2歩は縮小すると控えめで、塔頂付近では炎の下端が淡くなる。監督本人の採否とゲームへの組み込みは別途判断する。

## 2026-12-27 通し映像 v6 の初回試写

[v6 撮影記録](../../tools/previs_onecut/retake_v6/README.md) ／ [比較と独立審査](../../tools/previs_onecut/retake_v6/reviews/README.md) ／ [実写と資料](../../tools/previs_onecut/retake_v6/design/README.md) ／ [Claude Code の分担](../../tools/previs_onecut/retake_v6/design/opus.md)

監督が指定した v5 音入り版を起点に、草原の接近と投擲、書斎の光と作図、打ち上げ、月面の粉と布を再撮影中。第5章を484コマ延長した。全3,600コマ、30fps、120秒。月面は1分29秒10コマ、船内へ向かう第7章は1分41秒10コマから。時刻の目盛りは1始まりの通しコマ G で換算し、音は48kHz、1コマ1,600標本。

[17項目の早見表](../../tools/previs_onecut/retake_v6/reviews/summary.md) に各項目の採用候補、独立審査143回と差し戻し126回、比較画像2,326組を記録した。[Gate A](../../tools/previs_onecut/retake_v6/reviews/A01.md) は全7章84組で10項目に合格。480pの試写で草原への入り、塔の角と灯火の3項目を追加。合計20項目、独立審査150回、比較2,534組。試写で見つけた箇所と撮影範囲を[監督指摘の検証](../../tools/previs_onecut/retake_v6/reviews/verification.md)にまとめた。

[Gate B](../../tools/previs_onecut/retake_v6/reviews/B01.md) は10項目すべてに合格。[無音の試写](../../tools/previs_onecut/assets/v6_retake_assets/B/01/Dear_Mars_480p30_mb_v6.mp4) は全3,600枚が固有で、等速再生中の脱落・重複は0。6境界で接線の差は0。Apple M5 Pro の Metal を1プロセスずつ使用し、720pの本番を撮影中。

## 2026-12-26 通し映像 v5

**[最終独立審査は5/5で合格](../../tools/previs_onecut/retake_v5/reviews/E01.md)。** 監督による採否は未決定。Aは4/9・8/9の2回不合格後に9/9、Bは10/10、Cは11/11、Dは7/9の不合格後に9/9、Eは5/5。各回独立した Astra 6.3 High が担当した。調査・月面軌道の再設計は High、草原実装・撮影と音響はそれぞれ別の Medium、排他管理・最終統合・提出資料の照合は司令塔。[担当と不合格理由、各回の原文](../../tools/previs_onecut/retake_v5/reviews/README.md#審査履歴)。

[効果音入り完成版](../../tools/previs_onecut/assets/v5_retake_assets/master/Dear_Mars_720p30_mb_v5_sfx.mp4) ／ [無音マスター](../../tools/previs_onecut/assets/v5_retake_assets/master/Dear_Mars_720p30_mb_v5.mp4) ／ [監督試写室](../../tools/previs_onecut/assets/v5_retake_assets/master/Dear_Mars_review_v5.html) ／ [試写一式 ZIP](../../tools/previs_onecut/assets/v5_retake_assets/Dear_Mars_review_v5.zip) ／ [クレジット](../../tools/previs_onecut/assets/v5_retake_assets/master/Dear_Mars_credits_v5.txt)

1280×720、30fps、1分43.867秒。全7章。試写室は「v5 効果音」が初期状態。左にv4、右にv5が並ぶ「比較」では同じ動作をそろえ、音はv5に合わせる。「v4」で元の尺も再生できる。「修正8点」の下の比較画像は各章の開始から同じ時間でそろえた。[草原の4点](../../tools/previs_onecut/assets/v5_retake_assets/master/media/changes-1.png) ／ [設計図と月面の4点](../../tools/previs_onecut/assets/v5_retake_assets/master/media/changes-2.png)。

K または空白で再生・停止、左右で1コマ、S で等速・半速・1/4速、L で反復、M で消音、F で全画面。「境界」は前後15コマずつ。「SE」は章で絞り、項目を選ぶと音の少し前、矢印で開始コマへ。ほかの端末に移す際はZIPをフォルダごと展開し、HTMLと2本の本編・クレジット・`media` の相対位置を保つ。

### 監督レビューの反映

[撮影設計](../../tools/previs_onecut/retake_v5/design.md) ／ [撮影時計・生成・再検査](../../tools/previs_onecut/retake_v5/README.md) ／ [独立審査の経過](../../tools/previs_onecut/retake_v5/reviews/README.md) ／ [480p 試写・第1回](../../tools/previs_onecut/assets/v5_retake_assets/B/01/Dear_Mars_480p30_mb_v5.mp4)

フレーム番号は章内が F、通しが G。どちらも1始まり。30fpsの時刻は分・秒・コマで表示する。v4 の 3,235 枚から追走を32枚、紙面への移動を87枚短縮し、通し3,116枚。絵コンテの版と動画の版は別に記録する。

| 要望 | 画面での変更と検査 | 主な根拠 |
|---|---|---|
| 1　草の接写 | 00:27:00、G811。低い位置から風を受ける穂の表面にピントを合わせ、木と山をぼかした。1280px幅で穂先は横667.6px、合焦距離0.628m。最寄りの樹冠と36.6px離した。 | [穂と背景](../../tools/previs_onecut/assets/v5_retake_assets/A/03/02/pollen.png) |
| 2　踏み込み | 00:30:00、G901。実際の前足裏3,766面を地表へ投影。直前15コマは各0/130,858株。F541の中心まで圧力0、最初の1/8コマ後に動き始め、F542で1,856株と追加21株、範囲外0株。 | [足裏の投影](../../tools/previs_onecut/assets/v5_retake_assets/A/03/02/test/qa/footprint.png) |
| 3　右肩越し | F598〜649 は投げ手の右肩から1.50〜1.62m。近景で槍先と獲物が最も近いときも92.6pxの間隔。密着中だけ後方の3人目が左の画外に出る。 | [投影と走者](../../tools/previs_onecut/retake_v5/scene02/readme.md) |
| 4　槍を放つまで | 肩越しから引き腕まで51コマ、1.70秒。F678で振り抜き、F688から離手。F702〜706では3人の隊列を見せる横俯瞰へ。 | [近景から俯瞰](../../tools/previs_onecut/assets/v5_retake_assets/A/03/02/action.png) |
| 5　設計図 | F423で全体が収まり、次のF424で骨組みが浮かぶ。G1808、01:00:07。旧版から通しで119枚前へ。立ち上がる角度はF434で正になりF498で90°。 | [紙面と起立](../../tools/previs_onecut/assets/v5_retake_assets/A/03/04/wire-native.png) |
| 6　月の砂 | 16万7千個の細かな塊と23万9,340粒の飛砂で、靴の溝と竿の根元に堆積や崩れを表現。G2290、01:16:09に旗先が接地。露光末尾まで885時点のカメラ変位0.000mm、地表9点の投影差0px。 | [乾いた表層と飛砂](../../tools/previs_onecut/retake_v5/scene06/README.md) |
| 7　月面の回り込み | 飛行士を中心にF121〜344で方位を31.97°変え、足元から地球と着陸船を見せる。F143で深さ222mm、F212で胸元を操作、F275付近で広く見せ、金面へ寄る。 | [地球と旗の位置](../../tools/previs_onecut/assets/v5_retake_assets/A/03/06/visibility.png) ／ [軌道](../../tools/previs_onecut/assets/v5_retake_assets/A/03/06/evidence.json) |
| 8　記録フィルム | 煙幕で粒状、光のにじみ、色ずれ、周辺減光と階調処理を入れる。月面F212は原画で粒状の標準偏差5.62、周辺減光11.77%、赤の最大ずれ0.53px。金面へ寄りながら徐々に抜き、Scene 7のF60で効果0。 | [時間変化](../../tools/previs_onecut/assets/v5_retake_assets/A/03/06/envelope.png) |

### 撮影と原画の使い分け

調査担当が開始時に確認した環境では、`nanoskills` という名称のスキルは未登録だった。残っていた `nano-code2video` の参照例と [nanolize の24項目](../../tools/previs_onecut/retake_v5/design.md#先に調べた手法) を調べ、OP用の [previs-look-craft](../../.agents/skills/previs-look-craft/SKILL.md) を通して適用した。外部の実行環境は再導入していない。

- `frame`・`lens`・`light`・`sky` で穂と樹冠、槍と獲物、地球と旗を分離。火星をつなぐ星図の解像をそろえ、月と雲、散水、煙、バイザーの反射は同時刻で比較した。
- `motion`・`figure`・`compose` で、足裏・握り・図面・旗・通信の動きとカメラの時計を合わせた。`nature`・`density`・`real`・`sim` で靴跡や飛砂を実寸で扱い、`lensfilm` で粒状、にじみと階調を砂の凹凸とは別に制御した。
- `data`・`proof`・`qc` で確認した[原画と通しの対応](../../tools/previs_onecut/assets/v5_retake_assets/master/frames.json)では、撮り直し985枚、旧原画2,131枚。うち79枚は記録調の出入りに使い、元の画のままの2,052枚は[旧版との圧縮誤差も比較](../../tools/previs_onecut/assets/v5_retake_assets/C/01/preserved.json)した。M5 ProのBlender 5.3.1、Cycles Metal、OpenImageDenoise、中央露光0.5。全撮影を直列化し、GPUの同時実行は最大1。接続6箇所の停止0、同時刻の接線差0。

### 7章の音響

[全176キューと原音のURL・作者](../../tools/previs_onecut/retake_v5/audio/cues.md) ／ [自動抽出した開始コマと音量](../../tools/previs_onecut/retake_v5/audio/audio_cues_v5.json) ／ [台帳](../../tools/previs_onecut/retake_v5/audio/sfx_cache/sfx_manifest.json) ／ [音響の作り方](../../tools/previs_onecut/retake_v5/audio/README.md) ／ [再審査用の音と計測](../../tools/previs_onecut/retake_v5/reviews/README.md#d02-の提出資料)。

無音マスターを確定後、撮影・演技のスクリプトと実測から開始コマを読み、48kHzのステレオに1コマ1,600サンプルで配置した。FreesoundのAPIキーがないため、公式の公開検索と各詳細画面でCC0を照合し、公式の高音質MP3プレビューを `sfx-pipeline` の取得・変換処理へ渡した。録音原本の非圧縮データは取得していない。原音25件から加工音146件を作り、実際に使ったのは23原音・108加工音。候補も含む171件で [sfx_cli.py audit](../../tools/previs_onecut/assets/v5_retake_assets/D/02/sound/audit.json) の指摘0。音楽・台詞・外部生成音は使っていない。

| 章 | 開始件数 | 同期の基準 |
|---|---:|---|
| 1 | 5 | 船の初出G61から推進音、パンが最大になるG156から遠ざかる音へ。 |
| 2 | 125 | 穂が近づくと地響き。G901の踏圧、G914の股下、四肢の支持と走者の接地、G958の咆哮、G1038の振り抜き、G1048の投擲。 |
| 3 | 5 | G1087で槍が地面に落ちる。風が静まり、海が見えるG1246から波。 |
| 4 | 14 | 窓越しの波と室内音、G1575・1716からの定規、G1654の筆記、G1808の骨組み。G1927から点火まで30コマ間隔で5拍。 |
| 5 | 14 | 残る4拍と、G2000散水、G2017蒸気、G2077点火、G2085離床。G2172〜2196の煙幕で音量を最大にする。 |
| 6 | 5 | G2197で遮断して呼吸と装置音だけを残す。直前1秒との差は約42dB。G2290の竿を155Hzでローパス処理し、G2408の胸の操作に1,800Hz・119msのビープと無線雑音。 |
| 7 | 8 | 服内音から機内へ。G2672で計器、外装が端に映るG2690で船外の推進音。G3015の題字から暗転まで減衰。 |

AAC-LC は全体−23.9 LUFS、4倍補間の最大値−1.73dBFS。4,985,600サンプルでクリップ0、圧縮前後の221地点で最大ずれ0サンプル。`-c:v copy` で合成し、[両マスターの映像](../../tools/previs_onecut/assets/v5_retake_assets/D/02/masters.json)は全3,116コマの圧縮データ、復号画、時刻が一致。H.264ストリームのSHA-256は `43163109f5357c4a100a766057656fd4964e027b0b1f5418ed5dd298ac4e3908`。

### 検査と残る判断

- [境界の前後15コマと速度グラフ](../../tools/previs_onecut/retake_v5/reviews/README.md) ／ [足が触れる前の15コマ](../../tools/previs_onecut/assets/v5_retake_assets/A/03/02/fifteen.png) ／ [月面の回り込み](../../tools/previs_onecut/assets/v5_retake_assets/A/03/06/orbit.png) ／ [本番の撮影条件](../../tools/previs_onecut/assets/v5_retake_assets/C/01/sampling.json)。
- [最終ファイルの照合](../../tools/previs_onecut/assets/v5_retake_assets/E/01/inspection.json)では、Mac標準のAVFoundationで両版の全画素列と時刻を比較。ヘッドレスChromeで4版を通して再生し、コマの欠落・破損は各0。WKWebViewで冒頭の再生と修正点への移動を確認。区間再生の事前試験で1コマ進みすぎたため停止処理を直し、6区間すべて30コマのみを表示することを確認した。[配布目録](../../tools/previs_onecut/assets/v5_retake_assets/E/01/archive.json)の全8ファイルを実際に展開し、SHA-256と操作を再検査した。
- [リポジトリの標準検証](../../tools/previs_onecut/assets/v5_retake_assets/baseline/repository-check-sfx.log)は `bash tools/check.sh` 合格。Flutter 722件、既存のPython 14件、解析・整形を含む。別に[映像・音響の回帰試験](../../tools/previs_onecut/retake_v5/master/test_retake.py)21件と[キュー時刻の試験](../../tools/previs_onecut/retake_v5/audio/test_sync.py)2件が合格。動画や原画、音源と照合に必要な大きなファイルは[制作機内に保存](render-inputs.md#通し映像-v5-の出典と復元)。Gitの対象とする音声データは台帳とイベント表のJSONだけ。
- ゲーム本体への組み込み、iOS実機、外部ディスプレイ・実スピーカーや劇場の再生、外部公開は未実施。次の判断は監督による本編と音響の採否。特に飛行士の身体を通して聞こえる衝撃と、発射後の静けさの対比を実際の視聴環境で確認する。

## 2026-12-23 通し映像 v4

### 2026-12-26 通し版の検証

[本編 MP4](../../tools/previs_onecut/assets/v4_retake_assets/master/02/Dear_Mars_720p30_mb_v4.mp4) ／ [ローカル試写室](../../tools/previs_onecut/assets/v4_retake_assets/master/02/Dear_Mars_review_v4.html) ／ [試写一式 ZIP](../../tools/previs_onecut/assets/v4_retake_assets/Dear_Mars_review_v4.zip) ／ [添付用クレジット](../../tools/previs_onecut/assets/v4_retake_assets/master/02/Dear_Mars_credits_v4.txt)

[仕上げの設計](../../tools/previs_onecut/retake_v4/master/design.md) ／ [各章・境界・撮影時間の検査](../../tools/previs_onecut/retake_v4/master/final01.md) ／ [重点3件と拡大連続画](../../tools/previs_onecut/retake_v4/master/focus.md) ／ [閲覧版の検査と再現手順](../../tools/previs_onecut/retake_v4/master/final02.md)

**[通し版の独立審査](../../tools/previs_onecut/retake_v4/master/review.json) は31/31カット、6/6境界、重点3/3件、試写室とZIPが合格。** 設計・審査は Astra 6.3 High、制作・実行は Astra 6.3 Medium。独立審査では完成版の全編を等速で機械復号し、絵コンテ・前作との比較、15コマごとの全景、境界全コマ、動作の拡大連続画と別角度を目視確認した。監督による等速鑑賞と採否の判断は未実施。

絵コンテ v5 の全31カット。1280×720、30fps、中央露光のモーションブラー0.5、無音。3,235枚、1分47.833秒。v3より153枚（5.100秒）短い。各シーンの本番を再圧縮せずに結合し、符号化した映像データ、復号後のYUVとRGBが全枚一致。画面の欠落や重複は0件。[原画と通し復号番号の対応](../../tools/previs_onecut/assets/v4_retake_assets/master/01/frames.json) ／ [結合検査](../../tools/previs_onecut/assets/v4_retake_assets/master/01/assembly.json)。動画・原画・参照素材はローカルキャッシュに保持する。

ローカルの試写室は K で再生・停止、左右で1コマ、S で速度、L で反復、F で全画面。表紙はG3055、再生開始はG1。時刻表示は分・秒・コマ。重点3件の画像を押すと拡大し、「本編 G…」で該当コマに戻る。境界タブでは本編から該当する1秒を再生できる。別の場所で試写するときはZIPを展開し、本編・HTML・クレジット・`media` の相対位置を維持する。外部への転送は行っていない。

**本編と試写には `master/02/` を使う。** MP4は613,222,526バイト、SHA-256 `c9c28de843094a201fbfd63b26c7ab87af62233629882a4865b814898576f89f`。[データ量の実測](../../tools/previs_onecut/retake_v4/master/level_design.md) に合わせ、H.264のレベル宣言をHigh 3.1から5.0へ変更した。差はavcCとSPSの計19バイト。再圧縮せず、全コマの表示・復号時刻と画素が直結版と一致。試写用ZIPは[164ファイルを照合](../../tools/previs_onecut/assets/v4_retake_assets/master/screening02/archive.json)。821,512,313バイト、SHA-256 `7bb30889e99d5d72b72f5289f83015cd8b9b5f0ccdd22bac453d583268cd25bd`。

[無再圧縮の直結版01](../../tools/previs_onecut/assets/v4_retake_assets/master/01/assembly.mp4) は613,222,526バイト、SHA-256 `813da9c83fa71679872af50d4a359b049d7911b18a28f40347a0eb5c71fea8fa`。キャッシュ直下の同名MP4も直結版。

[試写01](../../tools/previs_onecut/retake_v4/master/screening01.md) と [閲覧版02](../../tools/previs_onecut/retake_v4/master/final02.md#再生の確認) の両方で、本機のChromeの等速提示は3,235枚、ドロップ0。閲覧版の初回は先頭の提示通知を取り逃したため、再生前に計測を開始して全枚を確認した。AVFoundationでも両版の有効画素と時刻が一致。17区間、重点30箇所、31カット、6境界のループ、実際にZIPを展開した場所での再生と163件の相対参照を確認した。Chromeの狭幅とタッチは模擬試験。映像の物理的な画面出力、iOS実機、Safari、QuickTime Playerは未確認。

[採用分の撮影時間](../../tools/previs_onecut/assets/v4_retake_assets/master/01/cost.json) を実行ログから集計。計時3,293回、光線追跡とデノイズの照合3,544組。局所撮影・別撮りの時間を含む。設定と入力が一致した承認済み原画は、最初の撮影時間を一度だけ数えた。試写、不採用、符号化、検査や待ち時間は含めない。秒数は未丸めの値で集計してから表示した。

| Scene | 先頭の時刻 | 通し原画 G | 枚数 | 合計秒 | 秒/枚 | 変更と素材 |
| --- | --- | --- | ---: | ---: | ---: | --- |
| 1 | 00:00.000 | 1〜360 | 360 | 372.587 | 1.035 | 既存の天の川、AURORA、火星。遠ざかる船を局所拡大で撮影 |
| 2 | 00:12.000 | 361〜1116 | 756 | 5,837.336 | 7.721 | 草の穂を越え、踏み込みで固定。ゾウの走行を移植、右後ろから投擲を追走 |
| 3 | 00:37.200 | 1117〜1416 | 300 | 1,837.277 | 6.124 | 月の輪を除去し、望遠の頂点を短縮。立体雲と海面を調整 |
| 4 | 00:47.200 | 1417〜2052 | 636 | 3,497.052 | 5.499 | 支給の v40 で両手と鉛筆を再制御。引き続ける窓、組立中に始まるカウント |
| 5 | 01:08.400 | 2053〜2315 | 263 | 8,091.217 | 30.765 | 散水・炎・煙を保持。前進から直接見上げる |
| 6 | 01:17.167 | 2316〜2675 | 360 | 4,847.215 | 13.464 | 既存の飛行士と旗。粉状の地面、両手の打ち込み、弾道飛砂と通信、記録調 |
| 7 | 01:29.167 | 2676〜3235 | 560 | 2,832.934 | 5.059 | 金面への寄りで記録調を消し、操縦席、船体、噴流と火星へ |
| 全編 | | 1〜3235 | 3,235 | 27,315.619 | 8.444 | 約7時間35分16秒 |

各境界を[接続規約](../../tools/previs_onecut/retake_v4/contract.md)に従って測定した。動画は前後15枚ずつ、グラフは前章末の時刻 T から前後15コマを1/8コマ間隔で表示。1→2はマッチカット。残る5境界は同時刻の位置・姿勢・画角、実際の補間曲線から求めた速度ベクトル・角速度・画角変化率が一致し、一時停止0件。最低速度は描画座標での値。5→6では移動する煙を引き継ぎ、[月面のカメラ](../../tools/previs_onecut/assets/v4_retake_assets/master/01/56/fixed.png) は別に固定した。2→3と4→5には露光中に1ミリ秒未満の加速度の山があり、接線補正による投影差はそれぞれ0.008px、0.074px未満。加速度の連続までは保証しない。

| 接続 | 本編の G | 境界動画 | 位置・速度・加速度・画角 | 最低速度 m/s |
| --- | --- | --- | --- | ---: |
| 1→2 | 346〜375 | [火星と題字](../../tools/previs_onecut/assets/v4_retake_assets/master/01/12/boundary.mp4) | [前後別の測定](../../tools/previs_onecut/assets/v4_retake_assets/master/01/12/motion.png) | 対象外 |
| 2→3 | 1102〜1131 | [狩りから夕景](../../tools/previs_onecut/assets/v4_retake_assets/master/01/23/boundary.mp4) | [追走](../../tools/previs_onecut/assets/v4_retake_assets/master/01/23/motion.png) | 15.258 |
| 3→4 | 1402〜1431 | [海と窓](../../tools/previs_onecut/assets/v4_retake_assets/master/01/34/boundary.mp4) | [月](../../tools/previs_onecut/assets/v4_retake_assets/master/01/34/motion.png) | 2.192 |
| 4→5 | 2038〜2067 | [模型から実機](../../tools/previs_onecut/assets/v4_retake_assets/master/01/45/boundary.mp4) | [発射台](../../tools/previs_onecut/assets/v4_retake_assets/master/01/45/motion.png) | 0.336 |
| 5→6 | 2301〜2330 | [噴流から煙幕へ](../../tools/previs_onecut/assets/v4_retake_assets/master/01/56/boundary.mp4) | [移動する煙幕](../../tools/previs_onecut/assets/v4_retake_assets/master/01/56/motion.png) | 0.950 |
| 6→7 | 2661〜2690 | [旗からバイザー](../../tools/previs_onecut/assets/v4_retake_assets/master/01/67/boundary.mp4) | [金面](../../tools/previs_onecut/assets/v4_retake_assets/master/01/67/motion.png) | 20.606 |

[素材の出典と変更点](render-inputs.md#通し映像-v4-の出典と復元) ／ [H.264 の宣言の検査](../../tools/previs_onecut/assets/v4_retake_assets/master/screening02/level.json)

**監督試写の見どころと残る点**。この表は本編の分・秒・コマ表示（30fps、末尾は0〜29）。上の先頭時刻の小数は秒。

| 本編 | 原画 G | 確認点 |
| --- | ---: | --- |
| 00:30:00 | 901 | マンモスの踏み込み。支持の間は固定し、股下で見上げる。実写で足が隠れる部分は左右や支持率を断定していない |
| 00:35:29 | 1080 | 槍の離手。手は露光で流れ、2コマ後に柄と分かれる。槍は次章で草に隠れる |
| 00:53:21 | 1612 | 鉛筆を二指から三指の支持へ素早く移す。紙に新しい線は残さない。袖の内側に既存の重なりがある |
| 01:08:05 | 2046 | 組立中の「5」から1秒ずつ機体・設備の動きで刻み、01:13:05で点火。字幕と音声は入れない |
| 01:20:08 | 2409 | 初接地の露光末まで月面カメラの変位0.000mm。G2422〜2426の引きで飛行士の脚が強く流れる |
| 01:21:20 | 2451 | 両手で押し込む間の2回目の飛砂。竿の根元と影を確認 |
| 01:24:02 | 2523 | 胸の操作部に右示指が届く。後半の右前腕と腰の服が内部で一部重なるが、主画に露出せず、確認した反射経路からも見えない |
| 01:31:04 | 2735 | 金面の寄りで記録調の付加粒子が消える。終盤G3120→3121は、原画でも小さな星が一瞬またたく |

シーンごとの独立審査は静止・動作、480p試写、720p本番の順。Scene 1 は2・1・1回、Scene 2 は6・2・2回、Scene 5 は1・2・1回、ほかは各1回。Scene 2 は静止05までの連続不合格を受け、[実写・動作資料・制作手法・素材の再調査と再設計](../../tools/previs_onecut/retake_v4/scene02/redesign.md) を実施した。研究用の[実写359コマの観察ログ](../../tools/previs_onecut/assets/v4_retake_assets/scene02/references/study_only/observations.json) と[本番02の位相比較](../../tools/previs_onecut/assets/v4_retake_assets/scene02/references/study_only/comparison/final02_phase.json) はローカルでの検証に限り、実写入りの資料を試写室や本編に含めていない。

[回帰・整合検査と再実行手順](../../tools/previs_onecut/retake_v4/master/checks.md)。初回は生成済みの設定に Rive が含まれず解析で停止した。検証用コピーで差分が出ないことを確認してから、実作業環境で `flutter --no-version-check pub get --offline --enforce-lockfile` を実行し、採用版を変えずに設定を復元した。`bash tools/check.sh` は静的解析と Flutter 722件を含めて合格。v3 回帰129件、v4 の異常検出4件、承認記録と成果物の SHA-256 照合3,045件も合格した。

### v4 の依頼と進め方

監督レビューを基に [v3](#2026-12-23-全編確認) から再撮影。今回は絵コンテ v5 を使った映像の第4版で、旧絵コンテ v4 は変更しない。v3 の実尺は112.933秒。時刻は指摘の目安で、原画の動作を基準とする。監督の採用判断と独立審査は別に記録する。

- 制作条件は Blender 5.3.1、ローカル M5 Pro、Cycles と OpenImageDenoise は Metal GPU、AgX、30fps、中央露光のシャッター0.5。シーン順に設計、静止画と動作計測、480p 試写、1280×720 本番を直列で実施する。設計と独立審査は Astra 6.3 High、実装と実行は Astra 6.3 Medium。各ゲート最大50回。5回連続不合格のたびに実写、専門家の手法、モーション素材を再調査し、手法を変更する。
- 作業場所は `tools/previs_onecut/retake_v4/`、原画、動画、素材とキャッシュは `tools/previs_onecut/assets/v4_retake_assets/`。既存の未コミット変更、v3の原本、Driveを保持する。全6境界の前後15コマずつを映像と速度・加速度グラフで検証する。1→2を除き共通時刻で位置、姿勢、画角、速度ベクトル、角速度を引き継ぐ。5→6は動き続ける煙幕と旗の接地まで動かない月面を分けて検査する。
- 演出の基準は場面ごとの感情に合ったレンズと視線の変化、呼吸と追従のわずかな遅れ。踏み込みと月面の固定区間に揺れを加えない。高品質な既存素材と光を維持する。

| シーン | 監督レビューによる修正と検査の重点 |
|---|---|
| 1 | 天の川・火星を維持。10.5〜11秒の船の突然の消失を解消し、消失点への遠近縮小と微弱な距離減衰で見送る。 |
| 2 | 密な草原の穂先越しに見通す。等倍の踏み込みを固定で捉え、股下で視線を上げる。投げ手の右後方へ回り、走る揺れと遅れを付けて3人を寄りで撮る。振り上げ、投擲、飛翔を見せ、横俯瞰に素早く引いて夕景へ。旧マンモス走法は不採用。先に商用可の実アセットを探し、適合すればリターゲット。不適合なら実写のゾウ疾走と生体力学をコマ単位で比較し、足・肩・腰・頭・鼻・毛を再構築する。**実写比較ログ、追走軌道、投擲の拡大連続画を必須とする。** |
| 3 | 月の白いモヤ・リングを除去。地上が消え次第、寄りから引きへ素早く移り、夜の海へ。雲に厚みと奥行きを与え流れを落ち着かせる。 |
| 4 | 海の引きの勢いで窓を抜ける。提供された v40 の顔と服、デスクランプ、海を維持。右手は机で休ませてから鉛筆を拾い把持し、作図する。左手は顎に添え自然な指と手首に直す。骨格の制約と接触を検査し、必要ならモキャップを調査・転用する。**両手首・指の角度と机置きから把持の拡大連続画を必須とする。** 模型の組み立て中から5カウントの緊張を出し、発射台へ動き続ける。 |
| 5 | 散水、蒸気、炎と煙幕を保持。点火・離床時の余分な横移動をなくし、寄りからそのまま見上げる。煙の中で月面のフィルム調を徐々に加える。 |
| 6 | 低角度の鋭い影と微細な変位で粉状レゴリスを見せる。両手で国際探査旗を突き刺し、真空低重力の放物運動で細粒を舞わせる。離した両手、通信機か胸への手、重心と視線で演じる。ヘルメットの向きと金面反射は維持。**旗の接地まで変位0.000mm、両手・砂塵・通信・控えめな記録フィルム調の出入りを計測し、拡大連続画を必須とする。** |
| 7 | バイザーへの寄りを継続し、月面末尾から記録フィルム調を徐々に消す。操縦席では鮮明に戻し、金面反射、AURORA、青白い炎、火星と題字を保つ。 |

### v4 の検証

[撮影と接続](../../tools/previs_onecut/retake_v4/contract.md) の共通時刻は前作最終原画と同時刻の次作 F0。F0 は検査専用。次作の収録は 1/30 秒進んだ F1 から始める。

1. [Scene 1 の設計](../../tools/previs_onecut/retake_v4/scene01/design.md) ／ [独立審査](../../tools/previs_onecut/retake_v4/scene01/review.json) ／ [本番](../../tools/previs_onecut/assets/v4_retake_assets/scene01/final01/scene01_720p30_final01.mp4) ／ [再現手順](../../tools/previs_onecut/retake_v4/scene01/finish.py)。v3 は F360 でも幅22.4pxの船が残り、画面切り替えで消えていた。追従を解いた視点から慣性飛行する船を見送り、終端の幅を約1.14pxにした。初回の点滅を船の周囲だけ縦横16倍の面積平均で修正。F316〜331の船なし対照との差は最大値の範囲が2.93〜63.14から20.51〜27.37階調へ。F249の中央の反射は翼と船体の連続を別に確認。静止画2回、試写1回、本番1回で各4カット合格。360枚の本番と106回の局所撮影でMetalとOIDNを検証し、復号後360枚固有・PTS連続、平均1.035秒/枚。天の川は ESO/S. Brunier [The Milky Way panorama](https://www.eso.org/public/images/eso0932a/) の回転・色・輝度調整版。

2. [Scene 2 の設計](../../tools/previs_onecut/retake_v4/scene02/design.md) ／ [初期の動作検査](../../tools/previs_onecut/retake_v4/scene02/report.md) ／ [再調査と撮影方法の変更](../../tools/previs_onecut/retake_v4/scene02/redesign.md) ／ [独立審査](../../tools/previs_onecut/retake_v4/scene02/review.json)。旧走行を外し、[AnimalAnimator の走行クリップ](render-inputs.md#通し映像-v4-の出典と復元)から足運びと体幹、頭、鼻、耳、尾の動きを移植。実写359コマを記録し、逆光や重なりで判別できない左右や関節位置は欠測扱いとした。静止04の合格を撤回。試写01は前半のカメラ位置の記録不良で235枚で停止。静止05で前半の座標を修正し、後半の順序依存の明暗差を検出。5連続不合格後の再設計では、露光中央と前後で照明・形状を再評価し、発光を含む10群の線形値を照合。Light Tree と Persistent Data をともに外して F341、694 を同順、逆順、再起動、単独起動で確認した。

   [静止06の記録](../../tools/previs_onecut/retake_v4/scene02/still06.md) ／ [照明の検証](../../tools/previs_onecut/retake_v4/scene02/light06.md)。本カメラ188枚ほか計323枚の描画・デノイズとハッシュを照合。反復と起動順を変えた対照など47組で平均絶対差は全画面で最大0.041、対象別で最大0.054階調未満。F341までは旧版の降下位置を復元。F347の旧版差6.184階調は新軌道と樹木、光量の漸進的な変化。F541の踏み込み前後77時点でカメラ変位ゼロ。F720で離手し、槍はマンモスの手前を通って飛び続ける。次作F2.8656付近が初接地の予測。静止06は全6カット独立審査合格。

   [試写02](../../tools/previs_onecut/retake_v4/scene02/preview02.md) は全756枚を撮影し全6カット合格。[本番01](../../tools/previs_onecut/retake_v4/scene02/final01.md) はF756の設計曲線を実際のカメラに移す際に1/8コマ刻みの直線補間で左右に0.02158m/sと0.001986rad/sの差が出たためCUT10不合格。[本番02](../../tools/previs_onecut/retake_v4/scene02/final02.md) は中央の左右2区間をベジェに変更して再撮影。Blenderの実ハンドルから求めた位置・姿勢・レンズ・合焦・絞りの微分差0。露光中に局所的な加速度の山があるが、投影差は最大0.008px未満で停止・逆行なし。検査用カメラへの時刻移動後も257点×10成分が一致。全756枚固有、PTS連続。5,837.34秒、平均7.721秒/枚。6カット合格。実写は照合専用。

   [Scene 2 本番](../../tools/previs_onecut/assets/v4_retake_assets/scene02/final02/scene02_720p30_final02.mp4) ／ [1→2 境界](../../tools/previs_onecut/assets/v4_retake_assets/scene02/final02/qa/edge.mp4) ／ [速度と画角](../../tools/previs_onecut/assets/v4_retake_assets/scene02/final02/qa/edge.png) ／ [追走軌道](../../tools/previs_onecut/assets/v4_retake_assets/scene02/final02/qa/rail_run.png) ／ [離手拡大](../../tools/previs_onecut/assets/v4_retake_assets/scene02/final02/qa/follow_hand_721.png) ／ [投擲の連続比較](../../tools/previs_onecut/assets/v4_retake_assets/scene02/final02/qa/throw.mp4) ／ [実写との位相照合](../../tools/previs_onecut/assets/v4_retake_assets/scene02/references/study_only/comparison/final02_phase_1.png)。

3. [Scene 3 の設計](../../tools/previs_onecut/retake_v4/scene03/design.md) ／ [静止・動作](../../tools/previs_onecut/retake_v4/scene03/still01.md) ／ [試写](../../tools/previs_onecut/retake_v4/scene03/preview01.md) ／ [本番検査](../../tools/previs_onecut/retake_v4/scene03/final01.md) ／ [審査](../../tools/previs_onecut/retake_v4/scene03/review.json)。槍の初接地はF2.86569。F4〜6で細い柄の一部が草に紛れる。走者の足の沈みは可視露光中で約0.11px以下。地上の最後はF98、月の最大径はF124、最大の99%以上は5コマ。月縁の発光と外側の白いモヤを除去し、濃い雲で月が黒く欠ける現象も透過の調整で解消した。雲の体積を3種類作り5か所に配置、風を1.3〜2.1m/sに抑えた。F196から海が見え、最後の15区間で月の直径は158.02→150.14px、水平線は436.55→422.71px。旧波形と反射の連続を確認。窓側の時刻へ移す際に生じた0.18EV差を修正。転写257時点で光学・露出一致、海の再撮影差は平均0.0161階調。各工程3カット合格。全300枚固有、PTS連続。1,837.28秒、平均6.124秒/枚。

   [Scene 3 本番](../../tools/previs_onecut/assets/v4_retake_assets/scene03/final01/scene03_720p30_final01.mp4) ／ [2→3 境界](../../tools/previs_onecut/assets/v4_retake_assets/scene03/final01/qa/edge.mp4) ／ [速度と画角](../../tools/previs_onecut/assets/v4_retake_assets/scene03/final01/qa/edge.png) ／ [窓への延長](../../tools/previs_onecut/retake_v4/scene03/extension.md)。両本番の実接線と同時刻の行列・27灯・露出が一致。移動速度15.258〜22.851m/s。試写の2→3のみ、前作の本番補正前の実接線差0.01393m/sが残る。

4. [Scene 4 の設計](../../tools/previs_onecut/retake_v4/scene04/design.md) ／ [静止](../../tools/previs_onecut/retake_v4/scene04/still01.md) ／ [試写](../../tools/previs_onecut/retake_v4/scene04/preview01.md) ／ [本番検査](../../tools/previs_onecut/retake_v4/scene04/final01.md) ／ [審査](../../tools/previs_onecut/retake_v4/scene04/review.json)。支給v40と4枚のマップを使用。両手首と左右の指を動かす計30本の指骨に回転制限を設定。左を顎の支持から定規へ、右を机上の紙で休ませてから示指と母指でつまみ、中指で支えて作図へ。可動域と面の検査6,401時点で制限超過・手の交差0件。元の袖内の重なりは画面に出ないことを確認。定規固定で158.204mmの作図、離紙は65mm。紙に新しい線は残さない。F196の持ち替えは速いが支持は継続した。[両手・道具の重点報告](../../tools/previs_onecut/retake_v4/scene04/final_gestures.md) ／ [接触と角度](../../tools/previs_onecut/retake_v4/scene04/gestures.md) ／ [持ち替えの拡大](../../tools/previs_onecut/assets/v4_retake_assets/scene04/final01/qa/pencil.mp4)。

   窓の月光帯に出た段差を同時刻の海と室内の2光路で修正し、起動時の光源の登録順を固定。前作末尾とF0のRGB平均絶対差0.00782階調、境界の最低速度2.192m/s。F570、600の予拍から下段組み立て中のF630で「5」、F633から明瞭。字幕・音声は加えない。F636時点で外板が動いたまま、440物体×257時刻で転写を確認。終端の接線補正による投影差は0.059px未満。各工程5カット合格。全636枚固有、PTS連続。3,497.052秒、平均5.499秒/枚。

   [Scene 4 本番](../../tools/previs_onecut/assets/v4_retake_assets/scene04/final01/scene04_720p30_final01.mp4) ／ [3→4 境界](../../tools/previs_onecut/assets/v4_retake_assets/scene04/final01/qa/edge.mp4) ／ [速度と画角](../../tools/previs_onecut/assets/v4_retake_assets/scene04/final01/qa/entry.png) ／ [射場への延長](../../tools/previs_onecut/retake_v4/scene04/extension.md)。

5. [Scene 5 の設計](../../tools/previs_onecut/retake_v4/scene05/design.md) ／ [静止と動作](../../tools/previs_onecut/retake_v4/scene05/still01.md) ／ [審査](../../tools/previs_onecut/retake_v4/scene05/review.json)。組立と波の時計を前作の636から、旧発射効果を97から継続。前作の終端とF0のRGB平均絶対差は0.019階調。F47に38取付点が揃い、F49から塔腕を開く。F24、54、84、114の各拍からF144で点火、F151.5で離床へ。点火前に方位94°へ揃え、低い位置から軸上を36cm前進してから真下へ。旧版の再旋回と逆チルトを廃止。[新旧の仰角](../../tools/previs_onecut/assets/v4_retake_assets/scene05/still01/qa/pitch_vs_v3.png) ／ [ノズルの拡大](../../tools/previs_onecut/assets/v4_retake_assets/scene05/still01/qa/ports_frames_1.png)。機軸投影の横ずれ最大0.000258px。F235〜241の7枚連続で5口を識別。散水と濡れた床、蒸気、炎、逆光の渦は既存の流体・機材を再使用。

   静止01は主画138枚、検査含め400枚のGPUとハッシュを照合、4カット合格。F261で再表示直後に残る渦2個の古い変換は、撮影直前の評価で一致。煙は移動、地表は固定の別光路とした。煙の奥を通る光線が1画素だけ残るため、均質な吸収層の透過だけを光路長から積分し直し、終端の検査用地表の最大寄与は線形値で2.43×10⁻⁷。照明上限を外した対照は右下の炎で本線と40px区画差6.55階調。次作では同じ上限でも測る。

   [試写01・02の比較](../../tools/previs_onecut/retake_v4/scene05/preview02.md)。01は点火の外板7区画のうち1つで1コマの明度変化が4.134階調、復号4.052となり不採用。02はF134〜155を一続きで上限32サンプルにして、原画2.880、復号2.676と基準の4未満を確認。前後も含め全4カット合格。

   [Scene 5 本番](../../tools/previs_onecut/assets/v4_retake_assets/scene05/final01/scene05_720p30_final01.mp4) ／ [4→5 境界](../../tools/previs_onecut/assets/v4_retake_assets/scene05/final01/qa/boundary.mp4) ／ [速度と画角](../../tools/previs_onecut/assets/v4_retake_assets/scene05/final01/qa/entry.png) ／ [本番検査](../../tools/previs_onecut/retake_v4/scene05/final01.md) ／ [煙と月面の復元](../../tools/previs_onecut/retake_v4/scene05/extension.md)。4→5の最低速度0.336m/s、両端の実接線差0、同時刻の前作との差0.018階調。点火時の外板段差は原画2.800、復号2.837。離床F151→152で20px幅の縦筋に4.567階調の差があるが、80pxでは0.913。煙だけを同じ上限で再撮影した差は平均0.207階調。光彩の初期化を直し、時刻を移した運動、光、煙と粒子を再評価。263枚すべて固有でPTS連続、8,091.217秒、平均30.765秒/枚。全条件・ログを照合した静止137枚と新規126枚の合計。

   本番01の独立審査は4カット合格。4→5の30枚は本編の各映像から抽出したYUVと復号後も一致。合計2,315枚、77.166667秒。

6. [Scene 6 の設計](../../tools/previs_onecut/retake_v4/scene06/design.md) ／ [静止と動作の重点報告](../../tools/previs_onecut/retake_v4/scene06/still01.md) ／ [審査](../../tools/previs_onecut/retake_v4/scene06/review.json)。[アポロ資料](render-inputs.md#scene-6-の照明動作の参照) を参照し、中心格子0.48mmの実変位と59,385個の小塊、太陽高度27.8°で淡い粉と影を作った。黒背景の前景と透過を別に撮影し、同時刻の地表を線形で合成。透過のみF10〜20を32から128標本へ増やしてノイズを低減。非表示から復帰する渦2個を撮影直前に再評価。移動煙の入口速度0.94986m/sを維持。[月面の固定](../../tools/previs_onecut/assets/v4_retake_assets/scene06/measure06/fixed.json) は変位後地表への初刺入F94の露光末まで、両解像度それぞれ885時点で変位0.000mm、地表9点の投影差0px。

   旧位置からは右手が届かないため足場と胸の向きから変更。支給された女性飛行士の65骨、青と金の国際探査旗を使用。両手と膝、竿の根元を同時に見せて148mm押し込んだ。初撃と圧入を合わせ239,340粒の弾道・再衝突を検証。3,621時点で手袋と腕の折り返し、竿や装具への貫通を検査。右、左の順に離し、F208〜219で示指を胸の操作部へ当てる。地球はバイザーの視野外のため、周囲を見回して通信へ戻る。独立審査で静止01の全3カット合格。

   [初撃](../../tools/previs_onecut/assets/v4_retake_assets/scene06/still01/qa/impact_02.png) ／ [圧入](../../tools/previs_onecut/assets/v4_retake_assets/scene06/still01/qa/load_02.png) ／ [飛砂](../../tools/previs_onecut/assets/v4_retake_assets/scene06/still01/qa/plume_02.png) ／ [通信](../../tools/previs_onecut/assets/v4_retake_assets/scene06/still01/qa/speak_02.png) ／ [記録調の強度](../../tools/previs_onecut/assets/v4_retake_assets/scene06/still01/qa/film.png)。

   [試写01の記録](../../tools/previs_onecut/retake_v4/scene06/preview01.md) ／ [試写](../../tools/previs_onecut/assets/v4_retake_assets/scene06/preview01/scene06_480p30_preview01.mp4) ／ [5→6の試写境界](../../tools/previs_onecut/assets/v4_retake_assets/scene06/preview01/qa/boundary.mp4)。煙と地表を854×480で再撮影。全360枚を復号し、初撃F98と圧入F136で砂のある原画と対照の輝度差が大きい画素を比較。圧縮後の回帰係数0.967、0.953。F108の明るさの変化は左から入る脚に集中。地球の再遮蔽なし。終端で粒状感は圧縮により弱まる。境界の高域標準偏差は1.195→1.193。試写の独立審査は全3カット合格。

   [Scene 6 本番](../../tools/previs_onecut/assets/v4_retake_assets/scene06/final01/scene06_720p30_final01.mp4) ／ [5→6 境界](../../tools/previs_onecut/assets/v4_retake_assets/scene06/final01/qa/boundary.mp4) ／ [速度と画角](../../tools/previs_onecut/assets/v4_retake_assets/scene06/final01/qa/entry.png) ／ [本番の重点報告](../../tools/previs_onecut/retake_v4/scene06/final01.md) ／ [次作への復元手順](../../tools/previs_onecut/retake_v4/scene06/extension.md)。実カメラで固定を再確認。360枚、月面187枚を承認静止から再使用し173枚を新規撮影。煙と透過58枚を含む4,847.215秒、平均13.464秒/枚。射場と月面の本番623枚を無再圧縮で連結し、全枚のYUVとPTSを確認した。入口の煙は最低速度0.94986m/s、別カメラの月面はF94の露光末まで静止。全3カットと5→6の実接続、終端257時点の実接線と65骨の復元で独立審査合格。ここまで2,675枚、89.166667秒。

   [両手と荷重](../../tools/previs_onecut/assets/v4_retake_assets/scene06/final01/qa/pressure_02.png) ／ [初撃の飛砂](../../tools/previs_onecut/assets/v4_retake_assets/scene06/final01/qa/compare_nodust_01.png) ／ [圧入の飛砂](../../tools/previs_onecut/assets/v4_retake_assets/scene06/final01/qa/compare_nodust_02.png) ／ [胸の操作](../../tools/previs_onecut/assets/v4_retake_assets/scene06/final01/qa/radio_02.png) ／ [記録調の入り](../../tools/previs_onecut/assets/v4_retake_assets/scene06/final01/qa/stock_edge.png) ／ [終端100枚](../../tools/previs_onecut/assets/v4_retake_assets/scene06/final01/qa/stock_end.png)。同じ360枚を8通りに圧縮し、煙が晴れるにつれて記録する情報量を増やす設定を選択。入口の輝度高域の差は−0.008階調、末尾100枚で粒子成分の保持率平均は66.4%から92.2%へ、隣接変動は0.217から0.009へ改善。先頭だけがキーフレームのため、途中への移動は再生環境によって待ちが生じうる。

7. [Scene 7 の設計](../../tools/previs_onecut/retake_v4/scene07/design.md)。月面の終端で既に約3mまで接近している。最初の16枚は同じ軌道と65骨を引き継ぎ、首の戻りに少し遅れて視線が追いつく。後半は船とカメラの時計を分けて船名を読ませ、翼を追い越し、噴流を見送ってから火星を捉える。

   **Scene 6 後半の追加検査**。[右前腕と腰の拡大](../../tools/previs_onecut/assets/v4_retake_assets/scene07/waist01/projection.png) ／ [月面](../../tools/previs_onecut/assets/v4_retake_assets/scene07/waist01/waist6.json) ／ [バイザーへの寄り](../../tools/previs_onecut/assets/v4_retake_assets/scene07/waist01/waist7.json)。前作の腕・脚の検査域を腰高まで広げ、1/4コマごとに検査。月面F237.5〜246、324.25以降と寄りで右前腕側と腰の衣服が一部重なる。主画に出る交点は0件。手袋と指は含まない。[月面45時点](../../tools/previs_onecut/assets/v4_retake_assets/scene07/mirror01/paths6.json) と [寄り116時点](../../tools/previs_onecut/assets/v4_retake_assets/scene07/mirror01/paths7.json) で、理想鏡面から当該領域へ向かう候補39,937本も全て固定環で遮蔽。主画の輪郭と接続を保ち、見えない服の重なりは残した。着座姿勢は別に検査する。

   [静止・動作とフィルムの重点報告](../../tools/previs_onecut/retake_v4/scene07/still01.md) ／ [審査](../../tools/previs_onecut/retake_v4/scene07/review.json)。本線382枚と対照266枚の計731光路を照合。前後257時点の転写と実接線一致、前作本番と同時刻の原画との差は平均0.01385階調。F60で月面の付加粒子はゼロ。F97で最接近、同じ金面に映る地平を暖色の灯と計器の反射に重ね、F116で機内へ移る。着座922時点で座席や窓との交差0。手の支持は最大0.357mmの隙間。船尾、噴流、火星を省略せず、反射と照明を維持。F160の標本切替の差は動く縁に集中し、F206の白画素0.177%は白灯内だけ。F432から題字のない火星全景を27枚、暗転中も船は進む。静止01の全6カットが独立審査合格。

   [試写01の検証](../../tools/previs_onecut/retake_v4/scene07/preview01.md) ／ [試写](../../tools/previs_onecut/assets/v4_retake_assets/scene07/preview01/scene07_480p30_preview01.mp4) ／ [6→7の試写境界](../../tools/previs_onecut/assets/v4_retake_assets/scene07/preview01/qa/boundary.mp4)。560枚・18.667秒、30枚の試写境界と全6カットが合格。F160の金面の変化は復号時+0.737階調。下側と右側を動く反射の影響が大きい。F451で圧縮により通常粒子の保持率が一時的に下がるが、星・火星に閃光なし。72枚で題字の位置ずれ0、暗転まで船の縮小を確認。

   [Scene 7 本番](../../tools/previs_onecut/assets/v4_retake_assets/scene07/final01/scene07_720p30_final01.mp4) ／ [6→7 境界](../../tools/previs_onecut/assets/v4_retake_assets/scene07/final01/qa/boundary.mp4) ／ [速度・加速度](../../tools/previs_onecut/assets/v4_retake_assets/scene07/final01/qa/67_velocity.png) ／ [光学](../../tools/previs_onecut/assets/v4_retake_assets/scene07/final01/qa/67_optics.png) ／ [本番検証と記録調の重点報告](../../tools/previs_onecut/retake_v4/scene07/final01.md)。前後241時点で移動速度が描画座標で20.6064m/s以上。実接線の左右差は全成分0、次作F0と前作の輝度平均絶対差0.01403階調。金面の復号隣接差は最大0.66676階調。翼を追い越すまでにカメラを3.55コマ遅れから4コマ先行へ、火星を捉える視線は2コマ遅らせた。青白い3本の噴流を維持。題字の位置ずれは72枚で0。最終画の復号輝度最大2。F445→446で[微小な星のまたたき](../../tools/previs_onecut/assets/v4_retake_assets/scene07/final01/qa/star_native.png)が原画にも残る。F451の圧縮切替での粒子低下は解消。560枚のうち承認静止381枚を再使用し179枚を新規撮影。606光路で2,832.934秒、平均5.059秒/枚。前作との920枚を無再圧縮で実結合し、全枚一致。本番6カットと6→7の実接続は独立審査合格。

   [煙幕から月面](../../tools/previs_onecut/assets/v4_retake_assets/scene07/final01/qa/film_entry.png) ／ [月面から金面](../../tools/previs_onecut/assets/v4_retake_assets/scene07/final01/qa/film_exit.png) ／ [境界の拡大](../../tools/previs_onecut/assets/v4_retake_assets/scene07/final01/qa/grain_joint_2.png) ／ [金面の拡大](../../tools/previs_onecut/assets/v4_retake_assets/scene07/final01/qa/visor_native.png)。実際の煙幕・月面・寄りを通し原画番号で照合した。月面に加える粒子はScene 5のF243から増え、Scene 6のF16〜324で最大。Scene 7のF60で付加分が消える。入口65枚で粒子保持率の最大隣接差0.01774。操縦席に移る前から通常処理と一致。

## 2026-12-21 全7シーンのリテイク v3

旧24fps版は比較用に保持。現在の制作条件はローカルのBlender 5.3.1、M5 Pro Metal、CyclesとOpenImageDenoise、AgX、30fps、シャッター0.5。既存のパック済み原本を読み取り、出力は `tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/` に分離する。元のDriveフォルダとTripo v2は変更しない。

### Scene 1

- [設計](../../tools/previs_onecut/v3/scene01/design_plan_v3.json) と [独立審査](../../tools/previs_onecut/v3/scene01/review.json)。天の川は ESO/S. Brunier の [The Milky Way panorama](https://www.eso.org/public/images/eso0932a/) を回転し色と輝度を調整。船と火星の照明から分離した。船は等速で進み、追従カメラが減速する。翼根を補い、既存3基のベルを開口して内壁と口縁を修正。
- 静止画は3回目に4カット合格。原画 `k04/` 16枚、別角度 `i05/` 9枚。半コマごとの投影検査で船体25,502点の最接近は5.06m。元の画角外から通過後に機体全体が消える箇所はない。f42と360の再実行で再描画0枚。
- 試写は2回目で4カット合格。初回の前後端の補間誤差を前後10枚の追加キーで修正。719標本で船速285.988〜286.011m/s。試写は `s01p02.mp4`。本番は `scene01_720p30_mb_v3.mp4`、12秒、360枚、平均0.795秒/枚。全枚で光線追跡とデノイズのMetalログを照合し、MP4は全枚固有・PTS連続。試写と本番の対応180枚で平均絶対輝度差1.42/255。各シーンのhandoff.jsonは出力ディレクトリに保存し、レビューJSONにも値を収録する。
- リポジトリ直下から `python3 tools/previs_onecut/v3/run.py scene01 final scene01_720p30_mb_v3 all` で同一条件のPNGを再開。結合はBlender同梱Pythonで `tools/previs_onecut/v3/encode.py scene01_720p30_mb_v3 360`。スクリプトと入力のSHAが変わった場合はこのシーンの制作コミットを使用する。
- `bash tools/check.sh`（Flutter 711件）、ゲート6件、Python構文検査合格。人間による等速鑑賞、実行中の強制終了、iOS、1440p実測は未実施。Scene 2以降と接続は未検証。独立審査とユーザー採用を区別する。

### Scene 2

- **2026-12-22 再審査と本番完了**。旧試写2回目までの合格は撤回。旧本番の664枚は `s02superseded664` に分け、再開対象から除外した。槍が動きを先導する4か所の握り、3人の異なる走法、元の穂の高さと股下通過、マンモスの体重移動および柱状脚を維持した。
- [Scene 2 本番](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene02_720p30_mb_v3.mp4) の全718枚で光線追跡・デノイズのM5 Pro Metalとハッシュを照合。復号後も全枚固有で時刻は連続。原画23.933秒、平均7.715秒/枚、合計5,539.462秒。F0662保存前に約27時間の実時刻の空きがあり、集計は描画中の単調時計を使用。Scene 1からは題字のマッチカット。接続動画60枚で境界の平均輝度差2.598階調。動作確認用の62枚は `scene02_720p30_mb_v3_chase30.mp4`。本番からの拡大図 `runners_2.png` のF0703、0707、0718で先頭の槍は21.63°、25.58°、17.18°。
- 本番と同一の変形を計測した `skin_motion.json` の1ストライドの槍の仰角差は順に12.83〜12.84°、12.87〜12.88°、13.66〜13.67°。握り前後幅は14.53〜15.84cm、22.02〜24.46cm、39.47〜40.39cm。接地中の足底8,807点は1/8コマ刻みで最大水平変位0.020231mm未満。F0704に先頭の柄が薄く映るが連続している。1440p全編・人による実速鑑賞は未実施。v3テスト42件合格。Scene 3へ `handoff.json` の85点と露光中の速度、草の時刻、粉塵を引き継いだ。
- 柱状脚は原本の4本の脚の横軸を測り直し、作業リグを鉛直中立の1軸関節へ組み直す。原画全718枚と、動作中の0.25フレームごとの関節・足底を測る。肘と膝35°、手根と足根15°を上限として描画前に停止可能にした。計測結果は毎テイクの `column_check.json` と `limbs.json`。目視用には左右の前後脚について最大屈曲、着地前、着地、着地後の接写と関節線入りの2種類を作る。
- 静止画6回目で左右の付け根の伸縮、7回目で支持期を過ぎた直後の足裏の滑りと前足の縁の突起を検出。肩、腰ごとに上端を1対として固定し、着地と離地で足を水平に移動させない区間を追加。予定時刻から独立した `soil_contacts.json` も描画前に照合する。
- 8回目の脚の特写 `s02legs8` は原画32枚と `lateral.png`、`oblique.png`、関節線入りの2枚で合格。1,545時刻で膝・肘最大31.40°、足首14.51°未満、足の最高点は脚長の15.34〜15.36%。着地28回を抽出した。描画前は各足32〜33点の代表点で検査する。
- `pad_audit.py` で荷重パッド8,807頂点の全点をf442.75〜718.25で1/8フレームごとに検査した。中間の水平変位が最大0.124mmだったためキーの間隔を1/4から1/8フレームに変更。再測定の `s02pads8c/pads.json` では延べ19,419,435点で接地中の水平変位0.044mm未満、傾き0.00021°未満。連続時間の極値を証明したものではない。股下カメラは旧版の対応する85時刻で、奥行き0.25・1・20mの画面中心と四隅の投影差が720pで最大0.167px未満。
- [設計](../../tools/previs_onecut/v3/scene02/design_plan_v3.json) と [独立審査](../../tools/previs_onecut/v3/scene02/review.json)。旧636枚の時間配分を変更した。接地後に走行を加速し、23.93秒・718原画。手前4層の草を追加、既存の株はカメラ区間ごとの視錐台で間引いた。近景の脚に泥、爪、皺と13.5万本の毛を追加。脚の加速度と風を受ける減衰ばねを120Hzで積分。全毛束が相互衝突するシミュレーションは行っていない。
- 3人の重心移動・体幹の回旋と支持脚を調整した。元の手首から先を1.08mm間隔の距離場で再構成。柄と指の近接、本人・隣人・槍同士の面交差を評価後メッシュで検査。旧審査では静止画は5回目の主要27枚と別角度9枚で6カット合格。f617.75〜718.25の403時刻×3人で交差0件。指腹の4区間で最近接距離は最大0.2634mm。母指と掌の区別は目視。支持点は骨の計測と地表から足裏までの距離を分けて記録した。
- 動画初回で着地直前の足に光源の縁、腹下の濃い土煙、狩人の蹴り土不足を検出。面光源を走路外へ移し、マンモスの後脚が見えるよう濃度を変更。狩人の支持時刻から実際の足先の位置と進行方向を取り直し、VDBの粉塵と重力で飛ぶ土粒を分けた。試写2回目はf541から末尾まで再撮影。部分再撮影では `pickup.py` が前半の原画ごとの出所を保存し、`encode.py` が元ログまでたどってハッシュとMetal実行を照合する。

- 上半身と槍について追加の必須条件を受領し、静止画8回目の合格を撤回。試写 `s02p03` はf375まで188枚で停止。既存の一部素材として保存し、通し試写には数えない。草、砂塵、照明、股下通過、摺動しない4握りを比較基準にした。撮影前に `acting_report.py` で前脚の実着地から頷きまで、4節の鼻の巻き上げと戻し、背中と尾、走者3人の各着地と同足1周期を照合する。
- 牽制は一度。頭蓋と牙の向きを揃え、左の牙先に残った鼻のウェイトを除去。巻き上がる鼻の先が画面から切れたため、股下を抜けて横に回る箇所だけ向きと画角を調整。全718原画でカメラ位置と焦点面、露出、シャッターを維持。初回測定では振り向き+20°と−19°、頷きは着地から2〜3f、鼻の節間の遅れは3.25〜3.75f。前脚の接地に対する肩の沈み、後脚で押し上がる腰、尾の上下左右の動きと逆ロールを追加した。
- 走者は各自の足底が地表から3mm以内に入った時刻を着地とし、同じ足の着地間で1周期。腰と胸を逆相で回し、足と手のIKを再計算した。先頭の実測はf703→707→718で21.6°→25.6°→17.2°。一方、`s02k09` の1/4f検査で右前脚f485の荷重代表点が0.044258mm、左前脚の末端支点のXY範囲が0.044325mm。1/8f全面検査の最大値とも基準点が異なるので、いずれも0.044mm未満を要求する。
- 第10回は接地を改善。姿勢決定後に肩と腰の根元の残差を補正し、`s02k10/pads.json` は荷重全点の最大0.020231mm未満、軸のXY範囲は0.02360mm未満、角度・高さ違反なし。最後尾の頭と手がf658で入るよう、股下通過後に並走距離と向きを調整。股下85時刻の投影差は最大0.167px未満。f609の段差は異なる奥行きの2脚が重なる投影。牙を頭蓋に剛結し、1,004頂点で形状の変化は最大0.001mm未満。
- 別プロセスの `surface_check.py` と `compare_skin.py` が、変形後の皮膚と槍の断面をf639.75〜718.25で1/8フレームごとに測定。腰・頭の上下幅8.56〜10.53cm、胸郭と骨盤の回旋の相関−0.99〜−0.89。槍の仰角差は順に12.81〜12.83°、12.86〜12.88°、13.65〜13.67°。先頭の左手が前後14.53〜15.84cm動いた。実握りの追従、指と柄、槍とマンモスは別検査。
- 第10回の静止画は3/6。草の質感保持を満たさず不合格。光源・露出に変更がなくても、`grass_compare.py` で原画を画面の上中下に分けると7時刻全てで平均輝度がずれた。樹木の再配置、旧カリング、描画順、光源の受光グループを比較。専用ライトについて、配置オブジェクトと複製元の30組を同じ受光対象にそろえて再撮影する。終盤の胸毛、遊腕、旋回への影響を試写で再検査する。
- 第11回は前半の草の輝度差が全4時刻で0.86階調未満。最後尾の左手首が折れていることを12方向の接写で確認。後半の撮影を止めた。槍の中心・仰角・4つの握りを維持し、最後尾の槍と掌を一緒に軸まわりに30°回し、肘を手首の軸に沿う平面から後ろへ27°振った。腕全体を写すと接合面同士が374組重なったままだったので、手の甲から前腕にかけて13段を張り直した。
- 1/4fでは柄と身体の交差0件でも、間の364時刻に交差があった。手首の向きと位置を柄の支持点に合わせて1/8f刻みで解いた。再測定 `s02skin12c/wrist_surface.json` で3本と各人の面交差がf617.75〜718.25の805時刻で各0件。最後尾の左手と胴体、手首の非隣接面の交差も各0件、前腕と手首→握り中心の方向差70.30〜82.84°から21.24〜27.22°。指腹は4区間の近似で、母指は接写で別に確認する。
- f689〜695の左胸の輪郭に角があった。重みの急変で生じる変位を左肩の皮膚33,806点と毛束3,130本に同時補正。f692のy337→340の左端の差は9.5pxから0.2px。荷重する足の対象範囲外であることを再点検する。
- 第12回は5/6。F0689〜0695で左胸の段差、F0692で最後尾の手首のくびれが消えた。握り1,612組の検査で面交差なし。F0703、0707、0718の先頭の槍は21.63°、25.58°、17.18°。独立審査で3人の構えと鼻の巻き上げ・反動を確認した。沈み込みのリズムと旋回時のブレは動画で再確認する。
- `s02k12/pads.json` は実メッシュの足底8,807点を1/8フレーム刻みで検査。水平変位は最大0.020231mm未満、角度と高さの違反0。股下通過の85枚はカメラの再投影差0.167px未満。肩を補修した後に撮った `s02legs12` の側面と斜め32枚で、着地前後、最大屈曲時に下腿が折り返さないことを目視した。
- 草の影だけF0361で中央の平均輝度差が5.80階調。F0341でも下段に10.10階調差。地面と穂の受光の分離、照明の除外、影、鏡面反射を別々に試し、すべての草から影を除くとF0361の差を再現した。原因を1つに特定できていない。第13回から配置元と複製元で影を統一し、全工程で降下から追走まで先に陰影の一致を検査する。
- 第13回静止画の `s02k13`（48枚）と試写第3回の `s02p04.mp4`（359枚）は各6/6。F0659で手元の動きが速く、F0663〜0665から構えが読める。F0683、0691、0693で先頭の槍の明暗差が小さいが、復号映像で柄の軌道を追える。修正前の188コマに対する輝度差は上下中3帯で最大1.23。比較画像と復号コマ一覧は各テイク内、画面上の槍の角度は `screen_acting.json`、実際の槍の明度差は `shaft_contrast.json` で確認。
- F0718後半でカメラが止まることを試写用奇数原画の外で検出。第14回の事前検査で補正開始キーが上書きされていたため、生成前に停止、修正。補正後 `s02k14b` のカメラはF0717.25までの1,016時刻で以前と一致、F0718露光の前後半とも4.19m/s。ところがF0341の輝度が9.35階調ずれたため不採用。第15回は影響しない区間を採用原画のまま引き継ぎ、追走と終端を撮り直す。撮影設定とカメラ、演技、足底、出所、SHA、GPUログは `exit_pickup.py` で照合する。本番も初めに8地点を検査する。
- 第15回静止画は `s02k15` 49枚で6/6。F0717.25までの照合1,016時刻に差がなく、足・地表・演技の各記録のハッシュが一致。採用済み38枚と新撮11枚で照明差は最大0.964階調。F0680・0704の先頭の槍が草と重なるため、通し試写と併せてF0657〜0718の連続62枚を480p30で再撮影。両動画と追走の元画像・復号時刻の対応を `run.check_chase` で検査する。
- `motion_graph.py` でF0640〜0718の317時刻を同一目盛で比較。各列の縦線は実際の接地。上段は頭と鼻4節、背の傾斜と骨盤、下3段は槍・肩・骨盤・上下動。1/4コマごとの骨と槍の値は `acting_samples.json` と `limbs.json`、1/8コマの変形後の測定は `skin_motion.json`。測定点と標本間隔が異なるため混同しない。
- 動画第4回は6/6。全景 `s02p05.mp4` 359枚と追走 `s02p05_chase30.mp4` 62枚のPTS連続、重複なし。F0683・0685・0704は柄の明度差が小さい。復号した15枚の比較で柄と握りが一緒に動き、F0717→0718でも先頭の槍は21.3°→17.2°。試写と第15回静止画でカメラ・姿勢・接地・露光の記録9種が一致。比較シートは `s02p05/retake.png`、`runners_1.png`、`runners_2.png`、`resistance.png`。初回からの握りや照明の検証値は途中のものであり、最終採用値は第15回と動画第4回以降の記録を参照。
- `handoff.py` で承認済みのMP4・最終原画・引き渡し記録を照合する。終端原画を時刻0にして最初の3コマの位置、回転、速度、焦点、露出を比較。ガードフレームを最終原画として扱う誤り、接続時のシャッター途中の停止を試験に加えた。追走85点は前後1/4コマの中央差分と直前原画からの速度を別々に格納。
- [追走の本番62枚](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene02_720p30_mb_v3_chase30.mp4) と [牽制](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene02_720p30_mb_v3/resistance.png)、[三人の追走 1](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene02_720p30_mb_v3/runners_1.png)、[三人の追走 2](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene02_720p30_mb_v3/runners_2.png)、[動作の比較](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene02_720p30_mb_v3/motion_graph.png)。頭のヨーは−19〜+20°、前脚の接地から頷きまで2〜3コマ、鼻の4節のピークはF675.75、679.5、683、686.25。鼻先が上がり、牙の向きと背の傾きが変わったあとに戻る。
- [脚の検査](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene02_720p30_mb_v3/column_check.json) は全718コマと補間を含む1,545時刻で4脚に違反なし。1/8コマの足底の追加検査で8,807頂点、延べ19,419,435点を評価。足底の最大水平移動0.02023mm、支持中心の移動幅0.02359mm、最大屈曲は膝・肘31.400°、足首・手首14.505°未満。別視点の[屈曲と着地](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/s02legs12/lateral.png) と [斜めからのシルエット](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/s02legs12/oblique_axis.png) を照合。
- [骨とシャフトの記録](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene02_720p30_mb_v3/acting.json) と [変形後の表面](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene02_720p30_mb_v3/skin_motion.json)。頭と腰の上下幅は3人とも8.56〜10.53cmの範囲に入り、胸郭と骨盤の回旋の相関は全周期で−0.89以下。
- 高解像度の撮影は末尾の全編確認にある `edition.py` を使用する。Scene 3制作前のスクリプトを取得し、解像度に合わせて周辺光量と粒状感の画像を生成する。

### Scene 3

- [設計](../../tools/previs_onecut/v3/scene03/design_plan_v3.json) と [審査](../../tools/previs_onecut/v3/scene03/review.json)。旧版336枚の14秒を維持。時刻はScene 2につなげて走行823枚目相当をScene 3の105枚目とする。入口の0枚目は照合用。月を追う間に海側の座標へ移り、窓へ後退し続ける。草原はF0132まで、海は初出前のF0255から評価する。
- 最初の走路延長は左前脚の接地が0.0483mmずれたので棄却。旧露光後に限って肩と腰の位置補正を追加。別の試行では狩人の先の着地点を選び直した影響で左足の位置が約21cm変化。着地点を元のモーションから採り、草の風2系統、30群の内部時刻と12個の土煙を確定版から継承した。追走の再生成は `v3/run.py scene03 prepare` に重複しない `walk03` で始まるログ名を渡す。既存の承認済みフレームには上書きしない。
- 静止画1回目は3カット不合格。雲が稜線と海面の手前に浮き、夜の前景がつぶれた。2回目も不合格。天体と雲の前後は改善したが、丘の上に白い線、滑らかな白波と均一な光輪が残った。3回目は月と海の2カット合格。入口の稜線は20px角で最大平均差3.03階調未満に縮小。マンモス胴体と影の分離、見かけ上の槍先と尾の重なりが残る。F0070.75相当で実距離0.76mに対し投影差0.0435px。
- `v3/weather_grid.py` で三次元密度と光学厚をOpenVDBに保存し、6層を時間で移流。撮影前にBlenderで `v3/water_check.py` を実行し、33成分の海面を閉じた水塊として評価。形状、露光内の速度と順不同再開を照合。指標には月面の透過、海面の中央と左右の輝度、反射位置を含める。
- 投影位置を `v3/spacing.py` で1/4枚ごとに追跡し、確定済みの最終露光の後にだけ走者の加速を調整した。尾と槍は720p換算で最小10.92px、空間では0.824m。姿勢の継承85点は中心時刻で最大0.00097mm未満。確認範囲は走路の時刻713.75〜853.25、1/8枚間隔。検査 `v3/extension_check.py` は計983万7419頂点の足裏、最大滑り0.02961mm、傾き0.000210°、角度・高さ違反0件。手首・槍・胴との交差0件。槍の仰角幅12.84、12.88、13.67°、頭と腰の上下動9.07〜10.45cm。
- 第4稿で胴と脚は夜景でも判別でき、月・海も合格。入口の稜線は再び白くなった。設定が同じでも別プロセスで再現性が崩れたので `v3/ridge_audit.py` で照明パスを分解。草原用の逆光から遠景41点を外し、崖の専用灯で照らした。2つの比較原画で差55超の618画素を測定。線形輝度の中央値は正常時0.12716、白い筋があるとき0.35607、修正後2回は0.12721、0.12689。照合はBlender同梱Pythonの `v3/ridge_compare.py s03k03 s03k04 ridge04 ridge03 ridge05 ridge06`。次の試写の前に原画上240行で前作終端と同時刻の20px四方平均差が6階調以内、増分30超が125画素以内かを検査する。

- 第5回の原寸33枚 `s03k05` を独立審査し、3/3。入口の稜線は30階調超の上昇が2206から8画素、20px四方の最大平均差は1.48に低下。F55〜86の胴・前脚の追跡枠で中央値10.71〜14.06。終盤の月の反射と波の谷の青さ、薄雲の透過を確認。
- 動画 `s03p01` は14秒、15fps全210枚が固有でPTS連続。初回の接続審査は不合格。旧Scene 2試写の稜線に白い線があり、境界だけで消えた。以後は承認本編の奇数時刻から縮小して前作の検査映像を作る。`v3/review_edge.py 2 s03p01` の第2回は3/3。前作の本番から縮小した `s02_approved15_s03p01.mp4` は境界の平均差0.266/255。山麓のカメラ移動補正後に差30超の画素が山0、谷10。前作も本作も再着色なし。月を除外した雲の28組と海面の36組で双方向追跡が成立。波の時刻欠落と反転なし。静止画・試写・本番のカメラ、草、走路、間隔、受け渡しの6点は同一。

- 本番 `scene03_720p30_mb_v3.mp4` 14秒、420枚すべて固有でPTS連続、平均6.520秒/枚。両Metalログ、PNGとMP4のハッシュを照合。試写と対応する210枚の平均絶対輝度差1.845/255、白飛び最大0.00272%。Scene 2からの本番境界は輝度差0.319/255、移動速度偏差0、角速度偏差0.0000155rad/s。原画・コンタクトシート、復号した各フレームの縮小一覧、問題箇所の拡大を確認。雲57組、波73組で追跡成立。終端月光帯の10枚の最大隣接輝度差0.687/255。次の入りは同じ海・空の位相と反射を `v3/sea_link.py` と `v3/tide_match.py` で照合する。
- Blender同梱Pythonの `-m unittest discover -s v3` 53件と `bash tools/check.sh` （Flutter 711件を含む）に合格。iOS変更なし、実機と1440p本番は対象外。Scene 4以降と全編結合、ユーザーの採用判断は未確認。

### Scene 4

- [設計](../../tools/previs_onecut/v3/scene04/design_plan_v3.json) と [審査](../../tools/previs_onecut/v3/scene04/review.json)。旧人物と重ね着を取り除き、支給された `char_von_braun_v40` のFBX、8Kの色、4Kの法線・金属度・粗さの5ファイルを既存記録のSHA-256と照合した。元の服のまま髪の表層と肌の細部を追加。机の局所光、ガラスの内側のコイル、笠の内外の反射を分けた。
- 左肘を机につけ、左手の示指で顎を支えた姿勢から定規に移る。右手は3点で鉛筆を握る。旧版で芯側が広かった円錐を修正し、F270〜307.5に158.2mm動かしF312.5で芯を上げる。採用済みの演出に従い線は紙に残さない。各関節、指、机、顎、定規、鉛筆は変形後の頂点と面を1/8コマ刻みで検査。作業用データは `assets/motion_cache_v3/designer/`。
- Scene 3の波、法線、泡、月と空、露光を窓の向こうへ引き継いだ。紙のロケットから塗りを抜き、底部を軸に模型の骨組みを0〜90°へ起こす。骨組みと重ねる外板、艤装、5基のノズルはScene 5の機体原本を使用。室内の暗部と紙を別の時刻で朝の海岸に移行。F634以降は室内レイヤーを外し、発射場側で段間・支持部の実座標を測る。
- Tripoで支持脚と投光器を新規生成し `assets/v3_retake_models/` に保存。支持脚の追加PBR処理はサービス側で失敗。再発注せず、受領した8K色と形状にローカルで金属度・粗さ・細かな傷を追加した。投光器は色・法線・金属度・粗さを使用。キャッシュ識別子とハッシュを審査記録に保存。

- 静止画第5回までに人物、机、設計図、灯具、組み立てと接合を修正。F625〜635に旧海の格子の角が動くため5連続不合格。設計担当へ差し戻し、[SideFXの延長面](https://www.sidefx.com/docs/houdini/fluid/oceans.html) と [NASAの水平線の距離](https://spdf.gsfc.nasa.gov/pub/documents/archived_websites/pwg.gsfc.nasa.gov/stargaze/Shorizon.htm) を参照して遠海の形状を再設計した。`v3/ocean_edge.py` は沿岸44,421頂点を維持し、外周840点を共有して沖へ104周を追加。半径130km、遠方は地球の球面に沿わせ、天空を透かす。カメラの位置から求めた球面への接線と各フレームの33列の投影を比較。

- 第6回の `s04k06` 本編用105枚と `s04_macro06` 接写18枚で5カットの静止画に合格。F115のシェードから月の中心線まで146px、F164目元の最大輝度197.78。3,953時点で顎と指0.428〜0.504mm、左肘は最小0.412mm、鉛筆の三指は最大0.441mm未満。F510と511の投影差0.131px、F585で90°、F690で段間0mm、38点の取り付け位置のずれ0mm。F620〜648全29枚で水平線の角を解消。別角度の検査灯はF683・684だけ。

- 試写第1回 `s04p01.mp4` の全345枚・境界30枚の復号と5カットの独立判定に合格。別角度で接触を検査した人物・筆記具の動作が本編でも見える。F65〜71の局所変化は窓台を通る月の光。反射帯の差はScene 3本番の縮小版F419から1.83/255、12サンプルの試写同士で−0.28/255。白飛びは全編最大0.00122%。

- `scene04_720p30_mb_v3.mp4` は23.000秒、690枚すべて固有でPTS連続。両MetalログとPNGハッシュを検証。平均4.103秒/枚、合計2,831.278秒。試写との対応345点で平均絶対輝度差2.107/255、白飛び最大0.00228%。境界60枚を検査し、F420→1の輝度差は全体0.044/255、光帯は原画0.056/255、MP4で0.097/255。移動速度偏差0、角速度偏差は0.00000873rad/s未満。F620以降の全71枚で遠海の曲面への接線と33列の投影の差は0.0017px以内。
- 再開試験で原画を5枚指定、再描画は0枚。初回は設備名と光源名の列挙順だけが変わったため `run.py` で内容が同一なら元の順を保ち、値の違いならエラーにする。再検査で終端記録・引き渡し・設定・カメラ・原画の9件すべて同じSHA-256。再開は `python3 tools/previs_onecut/v3/run.py scene04 final scene04_720p30_mb_v3 all`、測定はBlender同梱Pythonで `v3/workshop_motion.py`、`v3/eye_track.py`、`v3/horizon_check.py` の各引数にテイク名。補助検査のNumPyは標準のmacOS Pythonにはない。

- `bash tools/check.sh`（Flutter 711件）、Blender同梱Pythonでの `unittest discover -s v3` 69件、`validate.py scene04`、`handoff.read(4)` の照合に合格。iOSの変更なし。実機、1440pでの本番計測、次シーンの接続とユーザーの採用判断は未確認。

- `git diff --cached --check` は `coastal.py`、`desk_check.py`、`erection.py`、`mobile.py` の末尾空行を検出。4本とも審査・収録済みのSHA-256と同じバイト列を再開に使うため維持。

### Scene 5

- [設計](../../tools/previs_onecut/v3/scene05/design_plan_v3.json) と [審査](../../tools/previs_onecut/v3/scene05/review.json)。Scene 4の発射台、38か所の接続、海面と朝の空を継承。24fps原本の周回を0.8枚刻みで採取し、塔頂灯を含める広角と灯器を避ける最大2.81mの弧を加えた。F241〜300は位置固定で上昇を追う。米国の発射資料にある[高度の概数](https://spacemath.gsfc.nasa.gov/engineering/8Page2.pdf#page=1)を目安に、F248.5の離床からF360の25.19mまでを加速。実機と同じ発射時系列の再現はしていない。
- [NASAの散水](https://www.nasa.gov/centers-and-facilities/kennedy/pad-39b-water-flow-test-comes-through-loud-and-clear/) と [DNEGの制作例](https://www.artofvfx.com/the-right-stuff-dan-charbit-vfx-supervisor-dneg/) を参照し、冷たい外板の結露、霜片、10本の圧力水膜と飛沫、熱せられた白蒸気、5基の噴流を分けた。排炎路と手前の煙はM5 ProのMetalで各320×216×144セル、60Hzの移流・渦度・圧力補正・燃焼を計算。キャッシュは `assets/motion_cache_v3/` 内の `runoff_*` 182枚と `vorticity_*` 69枚。生成はBlender同梱Pythonで `v3/pressure.py deck`、`v3/pressure.py`、`v3/boil_grid.py` 。既存ファイルのSHAを照合する。
- 静止画第1回は塔頂の見切れ、金具の最終キー不足、噴流の重なりと背景漏れで44枚で中止。第2回は手前の対称な泡、点火後の水の減り方と煙の照明差で12枚で中止。金具の動きを測り直し、左右の水を違う向きと圧力に変更。逆光側に発生していた背景有無の差は、発光面を光源に選ぶ処理と間接光を切り分けて修正した。
- 静止画第3回 `s05k03` 81枚、点検用の別角度 `s05_macro03` 18枚、同じ照明の対照 `s05_unmasked04` 2枚。点検カメラF220は塔の中に入り黒く、F244・250は水で遮られたため、`s05_macro_lens03` 6枚で散水口と4支点を追加確認。4カット独立審査合格。塔頂灯の上に17.65px以上。F0とScene 4の最終原画との同時刻の平均絶対明度差0.494/255。1,441時点で拘束を確認し、4支点がF248〜248.25に解除、最大段間隙間0.02mm、噴流の最大偏心0.00144mm以内。F329〜341の開口5基を測光し、うちF332〜338は口縁と熱芯を7枚連続で目視確認。F358・360の背景有無の差は0.81・0.80/255。

- 試写第1回 `s05p01.mp4` は12秒、180枚すべて固有でPTS連続。独立審査は全4カット合格。前作本番の奇数コマを縮小した境界30枚は明度差0.131/255、速度偏差0.000128m/s。F187の局所変化は手前を横切る灯器、F343の変化は左から射す逆光。逆側の煙、炎と粒子の動きは残る。点火前後の高さと速度、粒数、口縁の輝度、白・黒の割合を `pressure_checks.json` に記録。

- 本番の途中で単独撮影と順撮りの照明差を発見し、286枚で止めて静止画第3回・試写第1回の採用を撤回。F244では16灯に対して抽選対象が2,334,848になり、外板の同一区画で約35階調の差があった。撮影中の発光面抽選の切り替えを廃止。逆順に起動し直して同じF244を比較すると、同一区画の差0.826、全体の平均差0.005階調。原画ごとに光源数、発光面の抽選数、画像SHAを照合する。中止分と旧審査資料は履歴として別名で保存。

- 第4回は `s05k04` 81枚、`s05_macro04` 17枚、`s05_macro_lens04` 6枚に加え、散水内側から `s05_macro_inboard04` の4枚を撮影。水を残しF244の支持とF248〜250の退避を別角度でも確認した。独立審査は4カット合格。前作と同時刻の平均絶対輝度差0.943/255。F358・360の発射台の有無による平均絶対差は0.808・0.801。逆順 `s05_restart04` と比較したF244の外板の平均差1.04階調、80px区画の差は最大1.49。画素ごとの差は残るため、動画のちらつきと原画ログを再審査する。

- 第2回試写 `s05p02` では固定画角の外板がF240→241で約25階調暗転し、CUT21を不合格にした。第4回静止画の採用を撤回。点火前のF240に8灯を微小な出力で足した対照撮影でも暗転。全光源を一様に抽選した場合の反射の過小評価を避けるため、[CyclesのLight Tree](https://docs.blender.org/manual/en/5.3/render/cycles/render_settings/sampling.html)を全時刻に適用。F240→241で216.40→215.95に改善。F239〜244の上部外板をPNGと復号後の両方で追跡し、1フレーム換算で4階調以上の段差を不合格にする。

- 第5回静止画 `s05k05` 81枚、再開と背景の対照5枚、接写27枚で再審査合格。F239〜244の外板変化は0.853階調以内、F244で逆順との差0.05。F358・360で背景の有無による絶対差0.752・0.745/255。全原画で撮影前に発光面の扱いを固定し、各フレームのGPU、抽選方法、光源数、画像SHAを照合してから次へ進む。

- 第3回試写 `s05p03.mp4` は接続30枚を含む独立審査で4カット合格。本編180枚固有、PTSは連続。F239・241・243の外板はMP4で215.81→215.41→214.99。F187・311の局所差は画面手前を金具が通過したもの。前作からの明度差0.246/255、速度偏差0.00013m/s。F331〜337で5基の口縁を確認した。

- [Scene 5本番](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene05_720p30_mb_v3.mp4) は360枚・12秒、6,599.34秒、平均18.332秒/枚。全枚固有、30fpsでPTS連続。Metalの描画・デノイズ、SHA、発光源、点火、金具、距離、階調を検査。F244の保存でプロセスを閉じて再開し、F245から撮影。再開前後の外板は復号時213.35→212.95、逆順の別撮影との差はF244で0.05階調。F90・220・244の3点で逆順と照合。完了後6枚を再指定して再描画0枚。F332〜338は5基を識別。F333は画面左上から煙が抜け、F342は逆光が広がる。F359・360で全RGB≧250は8画素・3画素、完全な白はともに0画素。終端は30mm、合焦3.28m、f/1.35、−0.84EV、移動1.09m/s。
- [Scene 4→5の接続](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene04_720p30_mb_v3_scene05_720p30_mb_v3.mp4) は60枚。速度偏差0m/s、平均輝度差0.047/255、露光と画角に飛びなし。全本番と境界の独立最終審査合格。再現は `python3 tools/previs_onecut/v3/run.py scene05 final scene05_720p30_mb_v3 all`。結合はBlender同梱Pythonの `v3/encode.py scene05_720p30_mb_v3 360`。続けて `v3/launch_motion.py scene05_720p30_mb_v3`。単体83件、`bash tools/check.sh`（Flutter 711件）合格。iOS、強制終了、1440p実測は未実施。Scene 6で煙・火の粉とカメラの継続を確認する。

### Scene 6

- [設計と実装差分](../../tools/previs_onecut/v3/scene06/design_plan_v3.json) ／ [独立審査と実測](../../tools/previs_onecut/v3/scene06/review.json)。Scene 5の煙・逆光・火の粉を同じ撮影時刻で再構成し、その奥の月面までカメラを連続させる。F0は接続用の同時刻照合にだけ使用する。
- 静止画の第1回では煙の暗転、腕の影の途中出現、着陸船の接地を棄却。第2回では地表の流れ、旗影の欠け、手袋の薬指の厚み、画角外の反射を検出。第3回で煙からの移行と全景が合格。竿先の右に八面体の形が露出し、地面の近景だけ不合格。該当8画素の視線から元の三角面を特定した。
- 第4版で接写の礫には最大320面と7方向の破断面を用い、三角地形との高低差から地中に埋まる割合を石ごとに変えた。旗は原版19,931頂点を保ち、竿に合わせて肩・肘・手を解いた。手袋の縫い目周囲だけを細分化し、原本にあった薬指の潰れを修正した。ヘルメットの殻とレンズの前後を288本の光線で検査。布は支持部を留めたまま打撃後に減衰し、粉塵は重力1.62m/s²の真空弾道で移動し地面に戻る。

- 第4回の静止画合格後、第1回試写でF218の引きから寄りへの方向変化が1枚あたり67.4°となり、一瞬の停止感が残った。F185・231の位置と速度は維持し中間の加速度を連続にした。第5回静止画は主画49枚、別角度17枚、全表示の対照10枚。前作終端とF0の平均絶対差0.734/255、全表示と最大0.156/255未満。F105に靴は329.6px画角外、靴を囲む投影範囲はF132で画角に達する。旗影はF104・105・106・114・123で布の四隅とも右上に収まる。13万2873粒の弾道は発生からF157.46までに着地。
- [第2回試写](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/s06p02.mp4) は全120枚で合格。最大転向7.93°。F217→219の金面1.90px、旗標章1.77px。折り返しは前後相関で追跡し、F219からは地球・地形を除いた2領域で星のちらつきも確認する。

- [Scene 6本番](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene06_720p30_mb_v3.mp4) は240枚固有、8秒。M5 ProのMetalとGPUデノイズ、原画SHAを全数確認。合計1,547.042秒、平均6.446秒/枚。最初の28枚は36.514秒/枚、その後は2.475秒/枚。F217→218→219でバイザーは1.435→1.433px/枚。星空の明点184画素の隣接差は最大2/255。F1・105・218・240の再開時に再描画なし。
- [Scene 5→6の境界](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene05_720p30_mb_v3_scene06_720p30_mb_v3.mp4) は60枚。移動速度・露出変化率・レンズ変化率の差ゼロ、角速度差0.00000581rad/s未満。前作末尾→先頭の平均絶対差8.30/255。独立審査で本編と接続、全3カット合格。v3の100テスト、`bash tools/check.sh`（Flutter 711件）合格。実行中の強制中断、1440p実測、iOS実機は未実施。金面内部と次の接続はScene 7で確認する。

### Scene 7

- [設計と参照資料](../../tools/previs_onecut/v3/scene07/design_plan_v3.json) と [審査・計測記録](../../tools/previs_onecut/v3/scene07/review.json)。Scene 6 終端を同じカメラ・月面・太陽・殻・金面で再撮影。入口の11物体と65ボーンの行列差はゼロ。F0は検査専用で、直前の原画との平均絶対輝度差は0.253/255。頭の前面を288本、縁の嵌合を96方向から確認した。
- 30fpsの600枚に1/8コマまでの補間点を加え1,182時刻で検査。見回し角30.58度、金面までの最短距離はF137で0.588m、画面幅に対する金面の最大比率61％。頭とレンズを共通にした2つの光路をF109〜156で重ねてから一度だけレンズ処理。窓枠に隠れる手袋は別角度でも撮り、支持面まで左0.257mm、右0.348mm。着席姿勢の身体26,643頂点と座席、窓、計器、床など7対象で交差なし。
- 静止画は最初の3回を差し戻し。照明器具の矩形像、火星の光源による船の暗転、噴流を横切る縞を修正。計器の2面を58度起こし、左右のガラスに目盛を分けた。船尾39点を残してもF161の頭頂の局所差が84.64/255残った。ノズル3灯だけを復元すると0.05。船尾の不要な機器とプルーム体積を接写から外し、3灯と火星の反射を維持した。Cyclesの光源数と抽選数をレイヤー別に毎コマ照合する。
- 第4回 `s07k04` で6カット合格。主要112枚、逆順全表示34枚、別角度18枚、消灯など8条件22枚。20px四方の最大輝度差はF161で0.10、全34枚の最大はF200で8.83。内布を除くと3枚の比較領域が平均2.57〜2.83階調暗くなり、計器の消灯時は反射予測位置で27.70〜33.44階調低下。F472から26枚は火星の全景を見せ、F499から題字を出し、F600で暗転する。

- [試写](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/s07p01.mp4) は初回で6カットと接続が合格。全300枚と前作からの接続30枚を復号。白飛び率は最大0.153％未満。F177・189・201の局所的な明暗差は窓枠の移動によるもので、金面の露光に同期しない。前作の縮小映像F239→F1の速度偏差0.000177m/s未満、平均輝度差0.355/255。

- [Scene 7 本番](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene07_720p30_mb_v3.mp4) は20秒、600枚、平均2.554秒/枚。8地点で再開して再撮影0枚、最終状態のハッシュに変化なし。全600枚でMetalの光線追跡とデノイズ、およびレイヤー別の光源数を照合。試写との平均絶対差は1.878/255、承認原画111枚との平均絶対差は最大0.0165/255未満。MP4のF599と600は互いに固有で、最終画は全画素が輝度3以下。白飛び率は最大0.153％未満。
- [Scene 6→7の境界](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/scene06_720p30_mb_v3_scene07_720p30_mb_v3.mp4) は前後60枚。速度、露出変化率と焦点距離変化率の偏差はゼロ、角速度偏差0.00000164rad/s未満。平均輝度差0.102/255。金面の透過や星の微小な輝度差は原画と動画で別に確認した。

- 2026-12-23、本番6カットと境界の独立最終審査に合格。F175〜201の金面を追跡した隣接輝度差は最大0.67/255。F573〜600は平均輝度が単調減少する。完全に数値ゼロの終端ではなく、最終原画はRGB最大1。手袋と支持面の接触は本編の窓枠で一部が隠れるため接写と計測を併用。映像のみで、人による採用判断は別途。Blender同梱Pythonのテスト127件、`bash tools/check.sh` のFlutter 711件、`validate.py scene07` と `handoff.read(7)` に合格。iOS実機は未検証。

### 2026-12-23 全編確認

[通し版 MP4](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/Dear_Mars_720p30_mb_v3.mp4) ／ [試写ページ](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/Dear_Mars_review_v3.html) ／ [全6境界の比較](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/Dear_Mars_boundaries_v3.png) ／ [独立審査の記録](../../tools/previs_onecut/v3/master/review.json)

映像は1280×720、30fps、シャッター0.5、プログレッシブH.264、無音。3,388枚で112.933秒、148,534,088バイト。天の川はESO/S. Brunierの[原画](https://www.eso.org/public/images/eso0932a/)を回転し色と輝度を調整。配布時にもこのクレジットを添える。

| シーン | 通し原画番号 | 静止画審査 | 動画審査 | 秒/枚 | 採用した変更 |
|---|---:|---:|---:|---:|---|
| 1 | 1〜360 | 3 | 2 | 0.795 | 船体通過後の減速と天の川 |
| 2 | 361〜1,078 | 15 | 4 | 7.715 | 穂と股下通過を維持。接地、牽制、三人の走りと槍を連動 |
| 3 | 1,079〜1,498 | 5 | 2 | 6.520 | 追走から夕景、月夜への光の変化、6層の雲、吸収と泡のある海 |
| 4 | 1,499〜2,188 | 6 | 1 | 4.103 | 正規のv40、指と机の接触、設計図の起立、支持脚と投光器、遠海 |
| 5 | 2,189〜2,548 | 5 | 3 | 18.332 | 霜、散水、蒸気、点火、暖色の逆光と暗煙 |
| 6 | 2,549〜2,788 | 5 | 2 | 6.446 | 旗の接地、真空弾道、飛行士の登場順、金面の向きと反射 |
| 7 | 2,789〜3,388 | 4 | 1 | 2.554 | 視線とカメラの同期、計器の映り込み、噴流、火星と題字 |

- [集計](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/master/master_check.json) と [原画・撮影・時刻の検証](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/master/verification.json)。3,388枚すべてのPNGの番号、SHA-256、光線追跡とデノイズのM5 Pro Metalログを照合。7本を再圧縮せず結合し、[FFmpegのframemd5](https://ffmpeg.org/ffmpeg-formats.html#framemd5) で各シーンの復号画と全枚一致した。時基準1/15360秒、PTSは0から1,734,144まで512ずつ増加。重複・欠落なし。画面内の白飛び率は全編最大1.251%。
- [接続の数値](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/master/boundaries.json) と各2秒の境界動画、全編の独立審査で6境界が合格。境界の平均輝度差は順に2.598、0.319、0.044、0.047、1.735、0.102階調。意図した1→2のカット以外の5境界で移動速度、露出変化率と焦点距離変化率の偏差はゼロ、角速度偏差は0.0000155rad/s未満。終端は視覚上黒で最終復号画の最大輝度は3/255。
- 720pの原画作成は計21,073.808秒、約5時間51分14秒、全枚平均6.220秒。事前検査、再試行、エンコードや審査の待ち時間は含まない。画素数比4倍での1440p単純試算は84,295秒、約23時間25分。初期同期、適応サンプリング、体積、メモリ負荷により前後する。
- 試写ページは動画や原画と同じフォルダ構成でローカル利用する。全編のチャプター、Scene 2追走62枚、全境界の反復を切り替え、左右キーでコマ送り。時計は通しの分・秒・コマとシーン内の原画番号を併記。生成にはBlender同梱Pythonで `tools/previs_onecut/v3/finish.py`、次に `tools/previs_onecut/v3/screening.py` を実行する。

- 画面幅1,350pxと412pxのローカルChromeで全章・6境界の末尾と先頭・コマ送り・速度変更・3時刻の槍の表示・原画番号・計測値・比較画像リンクを各208項目検査し、全編、追走、つなぎの実再生も確認。Blender同梱Pythonのテスト129件と構文検査、`bash tools/check.sh` のFlutter 711件に合格。iOSは変更がなく実機検査は未実施。映像の最終採否は人による鑑賞で判断する。

#### 1440p移行の試験

[同一時刻の比較14組](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/Dear_Mars_resolution_v3.png) ／ [検査ログ](../../tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/master/resolution.json)

各シーン2枚を解像度2560×1440の同じ本番設定で個別に描画し、光線追跡とデノイズのMetalログ、PNG、カメラ、終端を照合。Scene 2では脚と演技、変形後の握りも原版と一致。比較用に各2×2画素を平均したとき、画面全体の平均輝度の差は最大0.610/255、各画素の絶対輝度差の平均は最大3.955/255。数値差が最大の飛沫、暗部の細線、毛、バイザーの計器像を含めて確認した。全編の1440p撮影は未実施。

| シーン | 原画番号 | 1440pの実測秒数（左の原画順） |
|---|---|---|
| 1 | F0117、F0296 | 7.000、3.555 |
| 2 | F0565、F0681 | 26.826、33.844 |
| 3 | F0114、F0355 | 18.011、12.889 |
| 4 | F0187、F0555 | 64.286、7.140 |
| 5 | F0244、F0334 | 62.114、129.936 |
| 6 | F0105、F0221 | 10.507、6.471 |
| 7 | F0148、F0420 | 30.942、5.731 |

1枚目は初期同期を含む。これら14枚は次回の連番に再利用可能。リポジトリ直下から `python3 tools/previs_onecut/v3/edition.py 1440 --check` で素材と承認版の照合のみ、`--check` を `--probe` に変えると代表原画の確認。オプションを外した `python3 tools/previs_onecut/v3/edition.py 1440` は7シーンを直列撮影し、結合と提示時刻の確認まで行う。特定シーンは `--scene 2` のように指定。元の連番は別名で保持し、初期2シーンはGitの `eecfece`、`9ea6294` を一時フォルダに復元する。Scene 1で固定されていた画素指定1か所だけを置換する。現行の承認素材、検査ログ、撮影時のコミットがローカルに必要。Tripoへの再発注もDriveの原本更新も行わない。

## v2 以前の制作記録

> 2026-12-18、[絵コンテ v5](storyboard-v5/README.md) を作成し、全31コマを個別ファイルにした。Drive の `絵コンテ/v5`（フレームは `v5/frames`）にフレーム31枚・一覧シート5枚・README を納品し、Drive のメタデータで全37件のファイル名とバイト数の一致を確認した。[v5（Drive）](https://drive.google.com/drive/folders/1Vvahokdx8uqGQ3mT8N7-axaQYGqzJHlP)
>
> 2026-12-18、ユーザーが v5 を制作の基準とし、Scene 5・6 の採用動画を作り直すと決めた。旗は国際探査旗、月面の飛行士は女性1人。Scene 4 は一部を作り直す（[決定事項](decisions.md#採用済み)）。

## v5 への移行

- [x] 2026-12-18、Scene 4 は最後の切り替わり（18）だけを作り直すとユーザーが決めた。
- [x] 2026-12-18、v5 のシーン区切り（7シーン）をユーザーが決めた。[spec_v5.py](../../tools/previs_onecut/v4/spec_v5.py) に定義し、[整合性テスト](../../tools/previs_onecut/verify/test_spec_v5.py)（8件）を `tools/check.sh` に追加して合格。v4 の spec.py は変更していない。
- [ ] v5 の 18（Scene 4 の最後）と Scene 5・6（19〜25）を制作する（設計図の実体化・組み立て・5カウント・点火・ホワイトアウト・月面）。20 は夕景で進める。
- [ ] Scene 7（26〜31）を Blender で制作する。モデルは基本 Tripo。26→27 は同じバイザーへのズームアップからズームアウトで場面を転換する。

## Tripo v2 参照画像 79 件の重複棚卸し（2026-12-19）

画像生成・Tripo 呼び出し・Drive 書き込み・`status` 変更は行っていない。Drive は読み取り専用（`gdrive files list/info` のみ）。

- [x] Drive 棚卸しを [gdrive_dearmars_inventory.json](../../tools/previs_onecut/assets/manifests/gdrive_dearmars_inventory.json) に保存（`python3 tools/gdrive_inventory.py` で再取得）。
  - **`DearMarsPrevis` 直下は空フォルダ `out_v4` と `cache` だけ**（ファイル 0）。3D 素材の実体は `21.App/Dear Mars/Assets/3Dモデル`（380 エントリ・315 ファイル・約 2.9 GB）にあり、`models.yaml` の `drive_folder_id` もここを指す。そのため両方を棚卸しの対象にした。
  - `tripo_v2` には p1_01〜p1_11 の FBX が 12 ファイルある。`p1_08_swing_arm_crew.fbx` は同名が 2 件重複。
- [x] 突合は [existing_assets.py](../../tools/existing_assets.py)（`models.yaml`・Drive 棚卸し・`tripo-refs/` から 112 グループを構築し、新規 79 件へ強/弱の候補を付ける）。候補ありは 72 件、候補なしは 7 件（p1_19〜p1_21、p2_14・p2_15、p4_11・p4_12）。強/弱は手書きヒントとファイル名の語の重なりによる**緩い判定**で、流用可否の結論ではない。
- [x] [review_gallery.html](tripo-refs/v2/review_gallery.html) に、既存候補の比較表示、フィルタ（重複候補あり・Drive実体あり・未仕分けのみ）、ビュー切替タブ、5 状態の仕分け＋メモ（`localStorage`）、Markdown コピーを追加。`python3 tools/build_ref_gallery.py` で再生成する（Drive へ接続せず、スナップショットだけで動く）。
- [x] 79件の重複棚卸し＆仕分け完了（新規3D化53件＋要リテイク4件[5モデル]＋生成済11件＋既存流用11件）。結果は [decisions.md](tripo-refs/v2/decisions.md)。`dearmars_assets_master.csv` の `status` に反映済み（`reuse`・`retake` を追加）。次は todo 53件の Tripo 3D 化と、retake 4件の参照画像修正。
- [x] retake 4件（5モデル）の参照画像修正・4面図が完了（2026-12-19）。p4_06 は 2 件に分割し、CSV は全 80 件（`done` 11 / `todo` 58 / `retake` 0 / `reuse` 11）。次は todo 58件の Tripo 3D 化。`_retake_backup/` は `.gitignore` で除外。
- [x] **Batch 1（2026-12-19）**: Phase 1 の残り 16 件（p1_12〜p1_23・p1_25・p1_28・p1_29・p1_32）を Tripo（HD v3.5 → Texture 3.5 → PBR → FBX、解像度は CSV 準拠: 1K は 1024 / 2K は 2048 / 4K は 4096 で書き出し）で 3D 化し、Drive の `tripo_v2` へ `<id>.fbx` でアップロード、CSV を `done` へ更新、`tripo_state.json` と `models.yaml` に Drive ID・SHA-256・Tripo ID を記録した。**Phase 1 の 3D 化は全 32 件で完了**（done 27 / reuse 5）。残りは Phase 2〜4 の todo 42 件。FBX 自体は Git に含めない（`tripo_v2/` は ignore）。
  - 1K（p1_22）は Tripo のテクスチャ生成が最小 2K のため、2K で作って 1024 で書き出した。4K（p1_23・p1_25）のテクスチャ生成は `detailed`（p1_09 の `extreme` より低コスト）。
  - 併せて `references.tsv` の未生成モデル欄（52 行）を空にし、p4_06 を p4_06a/b の 2 行へ分割して `tools/model_catalog.py` が通る状態に直した。
  - 未実施: 生成物のプレビューの目視レビュー（形状・テクスチャ）は行っていない。FBX の PBR 4 マップ名の有無のみ確認。Blender への読込は未検証。
- [x] **Batch 2（2026-12-19）**: Phase 2 の未生成 15 件（p2_01〜p2_15。p2_16 は既存流用）を Tripo（HD v3.5 → Texture 3.5 → PBR → FBX、解像度は CSV 準拠: 2K は 2048 / 4K は 4096 / 8K は 8192）で 3D 化し、Drive の `tripo_v2` に `<id>.fbx` で保管した（失敗 0 件）。`dearmars_assets_master.csv` は `done` 42 / `todo` 27（Phase 3〜4）/ `reuse` 11。ローカルは `tools/previs_onecut/assets/tripo_v2/lunar/`（Git 対象外）。
  - `p2_06_lunar_astronaut` は 4面図（front/right/back/left）のマルチビュー生成（HD v3.5・detailed・80000 面・三角形）→ テクスチャ 8K（4面図参照）→ PBR → Auto-Rig（biped・mixamo 規約）→ FBX（blender プリセット・8K・アニメーションなし）。FBX にスケルトン（ボーン 65 本）と PBR 4 マップ名を確認。CSV は quad 指定だが HD v3.5 は三角形のみのため三角形で生成した。
  - 未実施: 生成物のプレビューの目視レビュー（形状・テクスチャ）と Blender への読込・リグ動作確認。FBX の PBR 4 マップ名の有無のみ確認。
  - 解決済み: Drive の `p1_08_swing_arm_crew.fbx` 重複コピー（`13zYk1Gv9a4DfLzqxOfISUGklOMVIsH3M`）を、ユーザーの承認のうえ `gdrive files delete` で完全削除した（コネクタではゴミ箱移動が権限なしで拒否されたため）。台帳参照中の `1-NNW_5-oOChI1oatOXTHcfmPrM34a5xv` は残存を確認。`gdrive_dearmars_inventory.json` は次回の棚卸し再取得で重複が消える。
  - 残り: Phase 3〜4 の計 27 件。（→ Batch 3・4 で完了）
- [x] **Batch 3（2026-12-19）**: Phase 3 の未生成 19 件（p3_01〜p3_19）を Tripo（HD v3.5 detailed・三角形 → Texture 3.5 → PBR → FBX（blender プリセット・埋め込みテクスチャ）、解像度は CSV 準拠: 2K は 2048 / 4K は 4096 / 8K は 8192）で 3D 化し、Drive の `tripo_v2` に `<id>.fbx` で保管した（失敗 0 件・再試行 0 件）。ローカルは `tools/previs_onecut/assets/tripo_v2/aurora/`（Git 対象外）。`dearmars_assets_master.csv` は `done` 61 / `todo` 8（Phase 4）/ `reuse` 11。**残りは Phase 4 の計 8 件**（p4_06a・p4_06b・p4_07〜p4_12）。
  - `p3_04_aurora_pilot` は `p3_04_aurora_pilot_views/` の 4 面図（front/right/back/left）からマルチビュー生成（60000 面・三角形）→ テクスチャ 4K（4 面図参照）→ PBR → Auto-Rig（biped・mixamo 規約。p2_06 と同じ）→ FBX（blender プリセット・4K・アニメーションなし）。FBX にスケルトン（LimbNode 130 出現 = ボーン 65 本。p2_06 と同数）とスキンと PBR 4 マップ名を確認、アニメーションスタックは 0。CSV は quad 指定だが HD v3.5 は三角形のみのため三角形で生成した。
  - CSV と `references.tsv` の解像度の食い違いは CSV を優先した（`p3_17_sensor_mast` は CSV が 4K、`references.tsv` の注記が 2K だったため注記を 4K に直した）。`references.tsv` の p3 行は models 欄を埋めた。
  - 未実施: 生成物のプレビューの目視レビュー（形状・テクスチャ）、Blender への読込、窓ガラス・発光面の別作成が前提のもの（p3_01・p3_03）の確認、リグ動作確認。FBX の PBR 4 マップ名（basecolor / normal / metallic / roughness）の有無のみ確認。
- [x] **Batch 4（最終・2026-12-19）**: Phase 4 の未生成 8 件（p4_06a・p4_06b・p4_07〜p4_12）を Tripo（HD v3.5 detailed・三角形・単体画像 → Texture 3.5 standard + delight → PBR → FBX（blender プリセット・埋め込みテクスチャ））で 3D 化し、Drive の `tripo_v2` に `<id>.fbx` で保管した（失敗 0 件・再試行 0 件）。ローカルは `tools/previs_onecut/assets/tripo_v2/prehistoric/`（Git 対象外）。`dearmars_assets_master.csv` は **`done` 69 / `reuse` 11 / `todo` 0（計 80 件）**。
  - **全 Phase 完了**: v2 新規 69 件の 3D 化＋既存流用 11 件＝全 80 件。台帳は `models.yaml` 199 件で `model_catalog.py --check` 合格、`gdrive_dearmars_inventory.json` 439 件、`review_gallery.html` は 80 アセット・ローカル画像リンク 156 件で切れ 0。
  - 解像度は CSV 準拠（2K は 2048・1K は 1024 で書き出し。Tripo のテクスチャ生成は最小 2K のため p4_12 も 2K で作って 1024 で書き出した）。面数は CSV の `face_limit`（p4_06a/b 20000・p4_07 80000・p4_08 60000・p4_09 35000・p4_10/p4_11 30000）。
  - `p4_12_tall_grass_cluster` は CSV が quad 5000 面の超軽量だが、依頼が「アップ用高精細 1 モデル」であり、HD v3.5 は三角形のみのため **三角形 50000 面**で生成した（大量散布用ではなく、アップで映す 1 モデル）。散布に使うなら Blender 側で間引く。
  - 未実施: 生成物のプレビューの目視レビュー（形状・テクスチャ）、Blender への読込、スケール（CSV の `target_size_m`）の確認。FBX の PBR 4 マップ名（basecolor / normal / metallic / roughness）の有無のみ確認。次は `f3d` での一括目視確認。
- [ ] `models.yaml` の整合の確認: Drive に同名の重複がある `char_astronaut_apollo_female_4k.glb`・`char_astronaut_apollo_male_4k.glb`・`char_von_braun_v35_4k.glb`・FBX 1 件・`prop_f1_engine_bell_4k.glb`・`p1_08_swing_arm_crew.fbx`。台帳外のコピーなので、整理するかはユーザーが決める（今回は触っていない）。

検証: `build_ref_gallery.py` がローカル画像リンク 155 件の存在を確認（切れ 0）。ブラウザで 79 カード・既存 112 件の表示、フィルタ件数、仕分けの保存、画像の読み込みを確認した。`bash tools/check.sh` は実行していない（ゲーム本体に変更なし）。「Markdown でコピー」は、クリップボードを差し替えて出力内容（区分ごとの ID とメモ）を確認した。実際のクリップボードへの書き込みは未確認。

## Scene 7（v4 基準・v5 採用で方針を置き換え）

v4 の方針は[置き換えた判断](decisions.md#v5-採用で置き換えた判断)に移した。下のヘルメット参照画像は、v5 の 26 のバイザーで使える見込み。

- [x] 2026-12-18、F27 のバイザーアップ用ヘルメットの[参照画像 v01](v4-qa/s07_step_a/review.md)を Antigravity CLI の画像生成で作成した。Opus 5.5 High の独立検品で PASS。Tripo の入力として保存。
- [ ] ユーザーが参照画像 v01 から Tripo でヘルメットを制作する。
- [ ] 着陸形態の LM の参照画像を作る（v5 の 25 で使う）。

## Scene 6（v4 基準・作り直し対象）

- [x] 2026-12-18、ユーザーが承認した[参照画像](decisions.md#scene-6-の機体)から CSM・LM を Tripo Max 8K で再制作。[FBX 原本と部品の接触を調整した Blender 版](render-inputs.md#scene-6-の機体-v01)を Drive に保管し、テクスチャと SHA-256 を照合した。
- [x] 2026-12-18、調整版を Step A に組み込み、結合部のリング端面を接触させて [r04](v4-qa/s06_step_a/review.md#r04-の静止画と検品) の F23・F24 を同じ機体で描画した。Opus 5.5 High の独立検品で両コマ PASS（2 / 2）。
- [x] 2026-12-18、ユーザーが [r04 比較ボード](v4-qa/s06_step_a/r04/compare_board.png) の構図と新モデルを[承認](decisions.md#scene-6-の機体)した。
- [x] 2026-12-18、Step B の[試写 b06](v4-qa/s06_step_b/review.md)（720p・12fps・8秒）を制作。Opus 5.5 High の独立検品で b01〜b05 の指摘を修正し、b06 が PASS（1 / 1）。
- [x] 2026-12-18、ユーザーが b06 の動きと尺を[承認](decisions.md#scene-6-の機体)した。
- [x] 2026-12-18、b06 と同じ動作で 1080p・24fps の[完成版 m01](v4-qa/s06_step_b/review.md#完成版-m011080p24fps) を制作した。全192コマの機械検品と独立検品に合格。ローカル `.previs_colab_dist/s06_step_b/m01/out/scene6_step_b_m01.mp4`、SHA-256 `f907caf0…bd7a8e73f`。
- [x] 2026-12-18、ユーザーが m01 を Scene 6 の[採用版](decisions.md#scene-6-の機体)とした。
- [x] 2026-12-18、ユーザーが m01 を Drive の `OP制作/Scene06` に納品した。Drive のメタデータで保存先と 13,086,934 bytes の一致を確認。[完成版（Drive）](https://drive.google.com/file/d/1EsTpODXteJLFJ6KjQsesVF3ykvWrtepF/view)

[Step A r03 の比較ボード](v4-qa/s06_step_a/r03/compare_board.png)は旧機体の比較用の記録。

## Scene 5（v4 基準・作り直し対象）

- **完了** — Step A の全6カットは独立レビューに合格し、2026-12-17 にユーザーが構図を承認した。[r100 比較ボード](v4-qa/s05_step_a/r100/compare_board.png) ／ [検証記録](v4-qa/s05_step_a/review.md)
- **完了** — Step B の [統合試写 b05](v4-qa/s05_step_b/review.md#統合試写-b05)（720p・12fps）は、2026-12-17 にユーザーが内容を承認した。
- **完了** — 1080p・24fps の [完成版 m01](v4-qa/s05_step_b/review.md#完成版-m011080p24fps) を、b05 と同じ動作で制作した（2026-12-18）。全420コマの機械検品と、全6カットの独立検品に合格。ローカル `.previs_colab_dist/s05_step_b/m01/out/scene5_step_b_m01.mp4`、SHA-256 `8f081f92…c481ce4f8`。Colab は停止済み。2026-12-18 にユーザーが Scene 5 の採用版とした。[完成版（Drive）](https://drive.google.com/file/d/1Uw-_wwNAxL8F7jpcJgmzVhvjRELAiFBy/view)

## その他のシーン

- Scene 1〜4 は採用済み（Scene 4 は 18 だけを作り直す）。Scene 5・6 は v5 に合わせて作り直す。Scene 8 にあたる 26〜31 の映像化は未確定。[シーン一覧](scenes/README.md)
- [過去の進捗](https://github.com/yakitama5/mars-terraforming/blob/02672d3/docs/opening-previs/TASKS.md)
- [x] **FBX 7件リテイク（2026-12-19）**: 一次検品（[f3d_qa_report.md](tripo-refs/v2/f3d_qa_report.md)）と目視の結果を受け、`p1_07`（8K/10万面）・`p1_08`（4K/10万面）・`p1_10`（4K/10万面）・`p1_11`（8K/10万面）・`p4_05`（4K/5万面・`reuse`→`done`）・`p1_14`（4K/8万面）・`p3_10`（4K/8万面）を HD v3.5 `detailed`・単体参照画像で作り直した。いずれも `face_limit` 上限エラーなし（指定値のまま）。FBX は PBR 4 マップ埋め込みを確認し、Drive `tripo_v2` へ新規アップロード、`tripo_state.json`・CSV・`models.yaml`・`references.tsv`・ギャラリーを更新。**`done` 70 / `reuse` 10 / 計 80 件**。旧ローカル FBX は `tripo_v2/_retake_backup/`（Git 対象外）に退避。旧 Drive ファイルは自動削除せず、旧 File ID 一覧を [decisions.md](tripo-refs/v2/decisions.md) に残した（手動整理待ち）。未実施: Blender への実読込確認、各メッシュ工程のプレビュー目視（最終 f3d 比較のみ実施）。
- [x] **v2 全80件の Blender 5.3.1 実読込検証（2026-12-19）**: 読込 80/80 成功、PBR 4マップ接続・色空間（Base=sRGB、他=Non-Color）の異常 0。リグは p2_06・p3_04 が65ボーンで屈曲テストも破綻なし。金箔・バイザーはそのままで金属質、補正不要。p4_05 は約46°傾斜、p1_04 は約5°。glTF 読込のボーン球（Icosphere）除外と、reuse の原点・スケール差に注意。詳細は [blender_qa_report.md](tripo-refs/v2/blender_qa_report.md)。復元は `tools/sync_v2_assets_from_gdrive.py`、検証は `tools/validate_v2_blender_assets.py`、撮影は `tools/render_v2_blender_check.py`。肘・指までの詳細ポーズと本番ライティングでの質感確認は未実施。

## 共通 v2 アセットローダー（2026-12-19）

- [x] [v2_asset_loader.py](../../tools/previs_onecut/v2_asset_loader.py) を追加。`load_v2_asset(id, target_size_m=, scale_mult=, tilt_fix_deg=, ground=, center_xy=)` が root Empty を返す。階層は `root(スケール) > fix(傾き補正＋接地オフセット) > 取り込み物` で、Apply Scale を使わず「傾き補正 → 寸法スケーリング → 接地」の順を構造で固定する。ボーン球は `pose_bone.custom_shape` から厳密に特定して除外し、PBR は Base Color=sRGB・他3マップ=Non-Color を検査・修正する。傾き補正は `p1_04` Y+5°・`p4_05` X+46° を内蔵。
- [x] Blender 5.3.1 の実読込で確認（`p1_04`・`p4_05`・`p2_06`・`p3_04`・`p4_02`・`p1_08`）: 補正後の主軸の Z からのずれは p1_04 0.5°・p4_05 0.2°、接地後の底面 Z は 0、65ボーンの p2_06/p3_04 とボーン球を持つ reuse GLB（p4_02）も寸法が崩れず Icosphere は 0、PBR 異常 0。
- **既存 Scene 1 にロケットは登場しない**: Scene 1 は星空→AURORA→火星→タイトル（Frame 01〜04）。ロケット発射は **Scene 5（Frame 19〜22、組み立て→5カウント→点火→ホワイトアウト）**。Scene 1 v2 の組み直しは下記「Scene 1 v2」で着手済み（ローカル検証まで）。

## Scene 1 v2（Frame 01〜04）組み直し — ローカル検証版

- 実装: `tools/previs_onecut/aurora_assembly_v2.py`（AURORA 19 部品の組立モジュール・親 Empty 1 つ）/ `scene1_v2.py`（World・火星・ライト・カメラ・タイトル・出力）/ `scene1_v2_plan.py`（numpy のみの軌道計画と audit）。旧 `v4/scenes/s01_*` は無変更で比較用に残す。
- 実行: `blender -b --python tools/previs_onecut/scene1_v2.py -- all`（audit / turnaround / keyframes / playblast / encode 単独も可。約 11 分）。
- 出力（gitignore 済み・非コミット）: `tools/previs_onecut/assets/v2_gallery_models/_scene1_v2_check/` の `aurora_v2_turnaround.png` / `scene1_v2_keyframes.png` / `scene1_v2_motion_preview.mp4`。
- 設計: 船は 36m に正規化、機首 +Y・上 +Z。カメラは原点固定で回転・焦点距離・DoF・ロールのみ動かし、船が相対移動する（log 距離）。ライトは `light_linking` で Sun_Mars（火星のみ）/ Sun_Ship（船のみ）に分離。
- Gate 1（Opus）反映: 絵コンテ座標からの軌道逆算、ライト分離、方向 slerp 照準、タイトルの透明ミックスフェード、星 ~1px、ラジエーター/翼の配置、テクスチャ 2048 制限。
- Gate 2（Opus）反映: 大気リムの符号（位置ベクトルで昼側マスク化）、火星暗部のパレット補正と法線弱化、火星テクスチャ回転、タイトル幅 34%・字間・疑似グロー・フォント候補、ベル/翼の照り返し強化と背面リム Sun、船の姿勢を火星へ向ける、F3 までのパン緩和（ピーク約 31°/s）、F4 の遅いプッシュ、代表コマ差し替え。
- 未反映・先送り: ラジエーターを放熱フィンとして立てる造形（M5）、窓の暖色/シアンの透け、Sun_Ship 方向の定数化、後退速度の指数増加（慣性飛行との矛盾）、火星位相 58°→40〜45° の再検討。
- 未検証: EEVEE（試写は Cycles 10spp）、ffmpeg 不在のため Blender FFMPEG で mp4 化、コンソール/座席の内装配置の目視、Scene 2 開始状態との接続、`tools/check.sh`。MLI↔居住区A の隙間 0.49 units（浮いて見える可能性）。火星リムは f92 頃から右端に先出しされる（意図した予告）。
- 次の判断: ラジエーター造形の修正有無、火星位相、Colab 本描画へ移す時期。

### Scene 1 v2 本番出力済み（上記ローカル検証版を更新）

- v5 01〜04。旧組立・共通ローダーを使用。カメラの曲線移動、追尾遅延、MLI継手、尾灯の接地、噴口の陰影、遠景の機首方向を修正。非人型キーフレーム制御で Tripo モーション生成なし。
- 独立検品は Cycles 960×540 40 spp が3回目、EEVEE 854×480 12fps が初回で全4カット合格。ユーザー採用は別。L4切断後、Drive経由で Tesla T4 OptiX、Blender 5.3.1 Cycles 64 spp。全264枚と進捗ログを [Drive](https://drive.google.com/drive/folders/1bCWneYtMgknBOSeDaREf6thOlWX8Lo5w) に保存。MP4のSHA一致、全コマ復号・代表画確認、VM停止済み。
- 出力基点は `tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/`（Git対象外）。`scene01/` に `keyframes_iter_3.png`、`scene01_480p12_iter_1.mp4`、`motion_metrics_iter_1.json`、`review_log.json`、`scene01_720p24_final.mp4`、`handoff.json`。終端は36.5mm、AgX Medium High Contrast。次はScene 2の発光開始と照合。
- `bash tools/check.sh` 合格（Flutter 711件）。旧版SHAリストの91件はローカルに無く照合不可。今回のパックは再読込で未格納画像なし。遮蔽部全接触、VM消失後の途中再開、iOS実機は未検証。

### Scene 2 v2（05〜10）本番出力済み

- v2マンモス・狩人3人・槍・木・岩と旧版の走路を使用。Tripo生成の走りは20f以降に両足が止まるため、胸の前傾を既存走行に重ねた。`assets/motion_cache/scene02_p4_02_run.fbx`、同03・04を保存。以降はキャッシュを使う。
- 静止画5回目5/5、動画2回目6/6。岩・脚の裂け・鼻・槍と草の重なり、二重の太陽、急回転を修正。全318枚の復号とPTS・636原画の数値検査済み。等速目視と別角度の全接地実測は未実施。前作とのカメラ行列・レンズ差0。ゲーム変更なし、`bash tools/check.sh` 合格、iOS未実施。
- `_pipeline_runs/scene02/` の `keyframes_iter_5.png`、`scene02_480p12_iter_2.mp4`、`motion_metrics_iter_2.json`、`review_log.json`、`handoff.json` を参照。画像52・VDB5・外部参照0。[本番一式](https://drive.google.com/drive/folders/1pywY3InCmyBrZFxqn8GrX104PdV0Nbic) はgdriveで読み戻しSHA一致。共通の公式配布はRenderWork/_cacheに保存。
- Mac本番完了。636コマ、26.5秒。制作コミット `acec67c`。

### Scene 3 v2

- 11〜13。Scene 2 のマンモス・狩人3人・槍・走行FBXを継承。月面、走者の接地、波頭、終端減速を修正。静止画4回目5/5、試写2回目3/3。EEVEEの赤い閃光は再撮影で解消。168コマ復号、336原画検査。右母趾球の支持標本不足、等速目視は未実施。
- [Drive本番一式](https://drive.google.com/drive/folders/10NtjzmWTYPHnpJIJ83AwpkgEYgGKhLEc) をSHA照合。画像51、VDB4。前作との平均差1.36/255、旧Scene 4開始位置・レンズ差0。
- 検査記録は `_pipeline_runs/scene03/` の `review_log.json`、`motion_metrics_iter_2.json`、`handoff.json`。`bash tools/check.sh` 合格。iOS実機は対象外。次の接続条件は「Scene 4 は月・海・巻雲・World、43.5mmと波時刻7.66667を継承」。
- Mac本番完了。336コマ、14秒。制作コミット `a5ec537`。

### Scene 4 v2

- 14〜18。旧版の人物・完成動画は使わず、p4_04と既存工房・道具・図面で架空の設計者を構成。Tripo作図動作を胸などに反映。静止画4回目5/5、動画4回目5/5。前腕が一時的に主図を隠す。手首・鉛筆と衣装・塔腕の交差を修正し、試写の一過性発光は再描画比較で除外。全216枚復号、432原画検査。ユーザー採用は未確認。
- [Drive本番一式](https://drive.google.com/drive/folders/1wZQH52NuDp4K2IEU4KJsbwwQYQqN6rKK) はSHA一致、パック画像82、外部依存0。
- 検査記録は `_pipeline_runs/scene04/` の `review_log.json`、`motion_metrics_iter_4.json`、`handoff.json`。`bash tools/check.sh` 合格。iOS実機は対象外。次の接続条件は「Scene 5 は最終カメラ速度と各4mの段間、右の支持腕と機体の親子関係を継承」。
- Mac本番完了。432コマ、18秒。制作コミット `5db7ff9`。

### Scene 5 v2

- 19〜22。前作の段と右塔、v2機器、5基のノズルをキーフレーム制御。Tripo追加なし。噴流、放水、支持腕、灯具と終端の白を調整。静止画4回目4/4、動画4回目4/4。EEVEEで影バッファ警告と黄変があり、再描画照合で黄変を解消。全144枚と原画288コマの干渉を検査。試写の飛沫はやや粗い。
- [Drive本番一式](https://drive.google.com/drive/folders/1amoUSHFxEP8G604AJdD3uHhbln0ViHqD) はSHA一致、パック画像69、外部依存0。
- 検査記録は `_pipeline_runs/scene05/` の `review_log.json`、`motion_metrics_iter_4.json`、`handoff.json`。`bash tools/check.sh` 合格。iOS実機は対象外。次の接続条件は「Scene 6は試写f288の白から月面に移行。カメラは継承しない」。
- Mac本番完了。288コマ、12秒。制作コミット `eff0042`。

### Scene 6 v2

- 23〜25。v2着陸船、女性飛行士1人、青金の国際探査旗、月面と地球。Tripoの旗立てを胴・首・右腕に使用。静止画4回目5/5、動画2回目3/3。旗竿の継ぎ手、影、地球の出現を修正。96枚全固有、192原画で足滑り・握りの交差0、前作白と試写冒頭は画素一致。粉塵は控えめ。
- [Drive本番一式](https://drive.google.com/drive/folders/1_j0PVeqOVELi5TX0HYRGDTPVMLirrH7I) はSHA一致、画像52、外部依存0。再構築はscene6_v2、原画計測はscene6_metrics、2回目のカメラ補正はscene6_arc.py -- --saveの順。
- 検査記録は `_pipeline_runs/scene06/` の `review_log.json`、`motion_metrics_iter_2.json`、`handoff.json`。`bash tools/check.sh` 合格。iOS実機は対象外。次の接続条件は「Scene 7はScene 6 f191/192の65骨と金面・開口・殻・光源を継承し、同じバイザーへ接近」。
- Mac本番完了。192コマ、8秒。制作コミット `6d0cb79`。

### Scene 7 v2

- 26〜31。月面の最終姿勢からバイザーを抜け、操縦士、AURORA、火星と題字、暗転へ。Tripoの操縦動作を `assets/motion_cache/scene07_p3_04_pilot.fbx` に保存。握りと座席、バイザーの縁を修正。共通組立で見つけた前翼の約36mmの隙間に対し、Scene 7で4翼の取付金具を追加。Scene 1は既存版を保持。
- 静止画3回目と試写2回目で合格。全132コマ復号、264原画計測。バイザー通過付近の角加速度と遠景の加速は警告あり。比較画では動きの飛びなし。接触検査は全方向を網羅していない。
- [Drive本番一式](https://drive.google.com/drive/folders/12mm5c4N45eBVC5tsZvJHUBsxsV3_ovpL) はパック画像126、外部依存0。`_pipeline_runs/scene07/` の `keyframes_iter_3.png`、`motion_sheet_iter_2.png`、`motion_metrics_iter_2.json`、`review_log.json` に記録。最終カメラと累積FBX一覧は `handoff.json` に保存。
- Mac本番完了。264コマ、11秒。制作コミット `ae0ce3a`。

### 2026-12-21 全7シーンの本番と再開手順

- Drive接続待ちを解消し、Scene 2冒頭でユーザーの指示によりローカルに切り替えた。Colab L4を停止し、サーバー側の稼働セッション0を確認。Driveの書き込みはRenderWork内に限定。旧連番は残し、Scene 2から7までMacで1コマ目から順に描画。Scene 1のみT4版。再実行にColabは不要。
- MacのMetalを利用できる権限で、リポジトリ直下から `python3 tools/previs_onecut/previs_local.py` を実行。Blender 5.3.1、パック済み入力・監査JSON、Scene 1完成版、ffmpeg（環境変数 `FFMPEG` または `scene01/ffmpeg.path`）を使う。Scene 2初回は6.547秒。Cyclesの光線追跡とOpenImageDenoiseの両方がApple M5 Pro Metalで、CPUデバイスは無効。煙が重いScene 5は合計約9時間45分。
- 出力基点の `sceneNN/metal_frames/` にPNG、設定、進捗とSHA-256を保存。再実行時に全2,148枚を照合し再描画なしで結合。本番MP4は `sceneNN/sceneNN_720p24_final.mp4`。Scene 5の281〜288枚目とScene 6の冒頭にある白転中の同一復号画は、別々に描画したPNGに由来。全PNGのハッシュはシーン内で固有。
- `Dear_Mars_720p24_final.mp4` は無音、H.264、1280×720、24fps、2,412枚、100.5秒。全編復号、連続PTS、個別版との全フレーム一致を確認。`master_check.json` にSHA-256を保存。試写通し版は `Dear_Mars_480p12.mp4`（1,206枚）。
- `joins_720p.png` に全境界の前後を保存。Scene 4の最初の12枚は海面中央だけ前作終端から徐々に反射を強め、平均絶対輝度差を10.21から0.88へ軽減。全境界は順に0.49、4.35、0.88、1.99、0.01、1.42（255段階）。補正前の `Dear_Mars_720p24_direct.mp4` も保存した。
- 本番代表画と境界を目視し、Python構文検査と `bash tools/check.sh` 合格（Flutter 711件）。本番全編の等速目視、実行中の強制終了試験、iOS実機は未実施。ユーザーによる映像採用判断は別途。
