# Dear Mars OP の制作進捗

[OP 資料トップ](README.md) ／ [V8 の7章と時刻](scenes/README.md) ／ [決定事項](decisions.md) ／ [過去の制作記録](history/README.md)

## 2026-12-30 第3章の追加制作（A案採用）

[Issue #91](https://github.com/yakitama5/mars-terraforming/issues/91) で [絵コンテとHTMLレポート](storyboard-v5/voyage/index.html) を作成し、監督が [A案を採用](decisions.md#第3章に航海と天体観測を追加)。次は [制作開始用プロンプト](storyboard-v5/voyage/README.md#制作開始用プロンプト) を使い、Codex 主担当・Claude Code Opus 5.6 クロスレビューで05〜08の無音仮撮影から始める。白点と山腹がつながる瞬間、満月からV8への復帰を先に試す。新規3D映像と音の検証は未実施。

## 2026-12-30 通し映像 v8

[Issue #74](https://github.com/yakitama5/mars-terraforming/issues/74) ／ [制作機の試写室](../../tools/previs_onecut/assets/v8_retake_assets/master/index.html) ／ [章付き軽量版](../../tools/previs_onecut/assets/v8_retake_assets/master/Dear_Mars_v8_preview.mp4) ／ [別の端末で試写する](render-inputs.md#v8-試写版の復元)

V7 を比較元に残し、全7章で近景の重なり、視差、材質、合焦、動きと音を調整した。全3,184コマ、1280 × 720、30 fps、1分46秒04コマ。点火までを46コマ短くし、離床後を30コマ長くした。月面の開始から終幕まではV7より16コマ早い。[撮影と現像](../../tools/previs_onecut/retake_v8/README.md) ／ [全編の検品と比較記録](../../tools/previs_onecut/retake_v8/review/README.md)

| V8 の上映時刻 | 試写の目印 |
| --- | --- |
| 00:03.500、00:26.667 | 太陽電池が居住区の前を通る。草原では風にしなる穂と奥の木の間隔を見る |
| 00:38.167、00:49.000 | 夕暮れの丘、月光の海、窓の内側の横顔から手元へ視線を移す |
| 01:01.867 | G1857。機体が図面から起きている間に five が始まる。one まで1秒ごと |
| 01:06.867 | G2007。ignition の強勢で中央に点火し、衝撃音が入る |
| 01:11.067、01:14.367 | G2133 で固定解除。G2232 から比較画面の左に高さが出る。手前で煙が巻き上がるまで機体が上昇する |
| 01:15.467、01:18.567 | 煙だけの G2262〜2269 の中で G2265 から第6章。G2358 で旗が接地する |
| 01:27.467、01:31.300 | バイザーに操縦席が映る。G2740 でスイッチが入り、表示灯が明るくなる |

### V8 の検証と保管

- 全編試写で指摘を戻し、骨組みの陰影、周回、踏み込みと槍の離れ、煙の巻き上がり、旗を押し込む音、雲の色を順に再調整した。最終版は独立審査と統括の試写、Claude Code Opus 5.6 のクロス審査が全7章で合格。未解決・新規の指摘はともに0件。クロス審査には比較写真・連続画像・波形・検査票を使い、映像と音声の直接視聴は独立審査と統括が行った。
- 本編、軽量版、左右比較を全編復号し、欠落・重複・時刻の飛びは0件。音の19区間で遅延0標本。保存用の抜粋4本も全1,152コマと左右計160区間を照合した。試写室で V7 も含む4版を等速再生し、Chrome の操作38件、WebKit の22件が通った。
- 試写室の147件、現像原画3,184枚、復元資料2,784件を展開し、制作コード104件と照合した。同じ制作機で同梱の `restore.py` を使って再出力した本編は全バイト一致。背景と管制音から組み直した音も左右各5,094,400標本が一致した。
- 本人用 Drive「OP制作 / V8」に照合表を含む11件（計7,653,215,200バイト）を保管した。フォルダと11件の閲覧者は所有者のみで、Drive 上の各ファイルの容量と SHA-256 が制作機のものと一致した。
- `bash tools/check.sh op` の72件は、制作機と Git 対象だけを取り出した環境の両方で合格。`bash tools/check.sh` の静的解析と Flutter 974件、Web プレビューのビルド、`python3 -B tools/check_docs.py --local` も通った。

検査の詳細は[検品記録](../../tools/previs_onecut/retake_v8/review/README.md)、成果物の使い分けは[V8の復元手順](render-inputs.md#v8-試写版の復元)を参照する。ゲーム本体やiOSアプリへの組み込み、監督本人の採否は今回の対象外。

## 2026-12-29 通し映像 v7

**V7 の監督試写版を完成。監督本人の最終採否は試写後。** 制作コードと記録は[コミット 8d57212](https://github.com/yakitama5/mars-terraforming/tree/8d57212a6189329162881cc12f9d76a03154f9de)、試写室と復元用のファイルは本人用の非共有 Drive「OP制作 / V7」に保管した。[別の端末で試写する手順](render-inputs.md#v7-試写版の復元)

**制作機のファイル**　[V7 試写室](../../tools/previs_onecut/assets/v7_retake_assets/master/index.html) ／ [章付き軽量版](../../tools/previs_onecut/assets/v7_retake_assets/master/Dear_Mars_v7_preview.mp4) ／ [音声入り本編](../../tools/previs_onecut/assets/v7_retake_assets/master/Dear_Mars_720p30_mb_v7_sfx.mp4) ／ [新旧の比較シート](../../tools/previs_onecut/assets/v7_retake_assets/master/Dear_Mars_v7_changes.jpg) ／ [試写ZIP](../../tools/previs_onecut/assets/v7_retake_assets/master/Dear_Mars_v7_review.zip)

[撮影計画と分担](../../tools/previs_onecut/retake_v7/design/README.md) ／ [7章の撮影と編集](../../tools/previs_onecut/retake_v7/README.md) ／ [監督指摘と審査](../../tools/previs_onecut/retake_v7/review/README.md) ／ [制作資産と復元](render-inputs.md)

全7章、1280 × 720、30 fps。V6 から発射の後半を256コマ短縮し、全3,200コマ、1分46秒20コマ。発射場以前の時刻は固定し、点火を45コマ後ろへ送った。月面以降は8秒16コマ早い。V6 と比較するときは同じ上映時刻と同じ演技の時刻を区別する。

### 指摘箇所と確認時刻

G は1始まりの通し番号。時刻は分と秒で、小数部は秒の端数を示す。

| V7 時刻 | 変更点 |
| --- | --- |
| 00:49 | G1471 前後の[左手の5指と前腕](../../tools/previs_onecut/retake_v7/workshop/README.md)を調整。顎を下から支え、指を緩めながら図面に戻す。袖と肘の接触も再確認 |
| 01:05 | Google AI Studio の無料利用で生成した [Gemini TTS の英語6語](../../tools/previs_onecut/retake_v7/sound/README.md) を無線音に加工。G1951 で five が始まり、G2053（01:08.400）の点火に ignition の強勢が重なる |
| 01:14 | [大小の霜](../../tools/previs_onecut/retake_v7/pad/README.md)が機体に沿って落ち、日射と噴射光を拾う。旧版の同じ演技はG2176、新版はG2221 |
| 01:16 | カメラが真下に入る前に発射を終了。[煙だけで覆う8コマ](../../tools/previs_onecut/retake_v7/pad/README.md#氷片と煙)（G2278〜2285）の途中、G2281 で月面の章に移る |
| 01:19.100 | G2374 で[旗竿の先端が地面に届く](../../tools/previs_onecut/retake_v7/lunar/README.md)。飛砂と盛り上がりを見せてから引き、人影、宇宙服、旗、着陸船を順に入れる |

### 完了した検証と保管

- [独立審査と制作側の確認](../../tools/previs_onecut/retake_v7/review/README.md)では、Claude Code Opus 5.6 が追加3枚を含む比較表41枚を7項目で確認し、要修正0件。Codex が映像、音、全コマの時刻、6境界、比較試写、復元を確認した。個別の目視は重点区間と抽出画像に限る。
- 船の外装と翼、草原の山と霧、地面の振動、夕雲と月光、研究者の服、発射場遠景、宇宙服とバイザーも調整。旗は金色の部分の変形を抑え、縁に布の動きを残した。地面からの引きで画面内の移動のピークは1コマ94.55画素から57.40画素へ下がった。
- 本編、軽量版、左右比較を等速で復号。重複、欠落、音声の時間ずれはいずれも0。試写室とZIP展開物をChromeとWebKitで操作。全3,200枚と復元用の音源を展開し、同じ環境での再出力は本編と全バイト一致。[照合値](render-outputs-v7.sha256)
- `bash tools/check.sh` で解析、Python 34件、Flutter 974件が通過。V7 の CI も成功。ゲーム本体に変更はなく、iOS実機への組み込みや別端末での再撮影は未実施。
- [V7 納品時の統合台帳](render-inputs.md#v7-試写版の復元)はゲームのタイトル用を含む201件。配管の原本と台帳を個人用Driveに保存し、[撮影素材の保管先](../assets/TASKS.md)を照合した。公開リポジトリには本編、連番原画、録音や試写ZIPを含めない。

### 素材と履歴の整理

同日、[章別の再利用ガイド](../assets/reuse.md)から生成時の画像、モデル、材質、音源と制作コードをたどれるようにした。試写映像と納品時の照合表は固定し、[用途別の台帳と検索用 ZIP](../assets/TASKS.md#2026-12-29-用途別の台帳と検索用-zip)は別に更新した。旧版の進捗は[制作履歴](history/README.md)へ移し、以前の見出しからも参照できる。

台帳を分ける際に、制作機で [V7 の納品物10件](render-outputs-v7.sha256)と制作コード181件の SHA-256 を再照合した。復元 ZIP 内のモデル一覧・YAML・素材照合表はコミット `8d57212` の3ファイルと一致。分離直後の OP 198件とゲーム3件を合わせた全201件の配置先と SHA-256 は納品時の統合台帳に一致した。納品時の ZIP と検査記録は保持した。

## 次の判断

まず監督が V8 の音声入り本編を通しで見て、気になる動きを[左右比較の対応表](../../tools/previs_onecut/retake_v8/review/README.md#見比べる位置)で照合する。採否と修正対象が決まったら、対象の G と判断を[決定事項](decisions.md#未決定)に記録する。

修正項目は OP の親 Issue に紐づくサブ Issue で管理する。撮り直すときは [OP 用台帳](../assets/op/models.yaml)で配置先を確認し、[撮影素材の準備と検査](render-inputs.md#撮影素材の準備と検査)に沿って必要な入力を揃える。

**V7 時点の検討案**　指と皮膚の柔らかい接触、砂粒が地表に戻った後の小さな崩れも候補にあった。今回の範囲は [V8 の指示](decisions.md#通し映像-v8-の制作指示)に記載した。小型端末の屋外での暗部や小音量での聞こえ方は別途実機で判断する。

## 過去の版を調べる

[版ごとの尺と照合先](history/README.md)からもたどれる。以下は旧版の記録で、制作中の指示や未完了欄は当時のもの。

### 2026-12-28 通し映像 v6 の監督修正

[V7 の比較元になった3,456コマの検査・試写室・音響](history/v6.md#2026-12-28-通し映像-v6-の監督修正)

### 2026-12-27 通し映像 v6 の初回試写

[3,600コマの初回試写と差し戻し](history/v6.md#2026-12-27-通し映像-v6-の初回試写)

### 2026-12-26 通し映像 v5

[音声入りと無音の両マスター](history/v5.md#2026-12-26-通し映像-v5) ／ <a name="監督レビューの反映"></a>[監督指摘](history/v5.md#監督レビューの反映) ／ <a name="撮影と原画の使い分け"></a>[原画](history/v5.md#撮影と原画の使い分け) ／ <a name="7章の音響"></a>[音響](history/v5.md#7章の音響) ／ <a name="検査と残る判断"></a>[検査](history/v5.md#検査と残る判断)

### 2026-12-23 通し映像 v4

[絵コンテ v5 を使った7章の撮影](history/v4.md#2026-12-23-通し映像-v4) ／ <a name="v4-の依頼と進め方"></a>[依頼と進め方](history/v4.md#v4-の依頼と進め方)

#### 2026-12-26 通し版の検証

[3,235コマの通し検査と比較資料](history/v4.md#2026-12-26-通し版の検証)

#### v4 の検証

[章ごとの原画・審査・接続と素材の使用範囲](history/v4.md#v4-の検証)

### 2026-12-21 全7シーンのリテイク v3

[7章のリテイク](history/v3.md#2026-12-21-全7シーンのリテイク-v3) ／ <a name="2026-12-23-全編確認"></a>[全編確認](history/v3.md#2026-12-23-全編確認) ／ <a name="1440p移行の試験"></a>[1440p 試験](history/v3.md#1440p移行の試験)

章別　<a name="scene-1"></a>[1](history/v3.md#scene-1) ／ <a name="scene-2"></a>[2](history/v3.md#scene-2) ／ <a name="scene-3"></a>[3](history/v3.md#scene-3) ／ <a name="scene-4"></a>[4](history/v3.md#scene-4) ／ <a name="scene-5"></a>[5](history/v3.md#scene-5) ／ <a name="scene-6"></a>[6](history/v3.md#scene-6) ／ <a name="scene-7"></a>[7](history/v3.md#scene-7)

### v2 以前の制作記録

[絵コンテの移行期](history/v2.md#v2-以前の制作記録) ／ <a name="v5-への移行"></a>[絵コンテ v5 への移行](history/v2.md#v5-への移行) ／ <a name="tripo-v2-参照画像-79-件の重複棚卸し2026-12-19"></a>[Tripo 棚卸し](history/v2.md#tripo-v2-参照画像-79-件の重複棚卸し2026-12-19) ／ <a name="その他のシーン"></a>[旧シーン](history/v2.md#その他のシーン) ／ <a name="共通-v2-アセットローダー2026-12-19"></a>[素材の読込](history/v2.md#共通-v2-アセットローダー2026-12-19)

<a name="scene-1-v2frame-0104組み直し--ローカル検証版"></a>[第1章の試作](history/v2.md#scene-1-v2frame-0104組み直し--ローカル検証版) ／ <a name="scene-1-v2-本番出力済み上記ローカル検証版を更新"></a>[第1章](history/v2.md#scene-1-v2-本番出力済み上記ローカル検証版を更新) ／ <a name="scene-2-v20510本番出力済み"></a>[第2章](history/v2.md#scene-2-v20510本番出力済み) ／ <a name="scene-3-v2"></a>[第3章](history/v2.md#scene-3-v2) ／ <a name="scene-4-v2"></a>[第4章](history/v2.md#scene-4-v2) ／ <a name="scene-5-v2"></a>[第5章](history/v2.md#scene-5-v2) ／ <a name="scene-6-v2"></a>[第6章](history/v2.md#scene-6-v2) ／ <a name="scene-7-v2"></a>[第7章](history/v2.md#scene-7-v2) ／ <a name="2026-12-21-全7シーンの本番と再開手順"></a>[全7章の本番](history/v2.md#2026-12-21-全7シーンの本番と再開手順)

#### Scene 7（v4 基準・v5 採用で方針を置き換え）

[バイザー用の参照画と当時の計画](history/v2.md#scene-7v4-基準v5-採用で方針を置き換え)

#### Scene 6（v4 基準・作り直し対象）

[CSM・LM の構図と接続試験](history/v2.md#scene-6v4-基準作り直し対象)

#### Scene 5（v4 基準・作り直し対象）

[独立6カットの試写と旧完成版](history/v2.md#scene-5v4-基準作り直し対象)
