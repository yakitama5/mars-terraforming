# Dear Mars OP の制作進捗

[OP 資料トップ](README.md) ／ [V7 の7章と時刻](scenes/README.md) ／ [決定事項](decisions.md) ／ [過去の制作記録](history/README.md)

## 2026-12-29 通し映像 v7

**V7 の監督試写版を完成。監督本人の最終採否は試写後。** 制作コードと記録は[コミット 8d57212](https://github.com/yakitama5/mars-terraforming/tree/8d57212a6189329162881cc12f9d76a03154f9de)、試写室と復元用のファイルは本人用の非共有 Drive「OP制作 / V7」に保管した。[別の端末で試写する手順](render-inputs.md#v7-試写版の復元)

**制作機のファイル**　[V7 試写室](../../tools/previs_onecut/assets/v7_retake_assets/master/index.html) ／ [章付き軽量版](../../tools/previs_onecut/assets/v7_retake_assets/master/Dear_Mars_v7_preview.mp4) ／ [音声入り本編](../../tools/previs_onecut/assets/v7_retake_assets/master/Dear_Mars_720p30_mb_v7_sfx.mp4) ／ [新旧の比較シート](../../tools/previs_onecut/assets/v7_retake_assets/master/Dear_Mars_v7_changes.jpg) ／ [試写ZIP](../../tools/previs_onecut/assets/v7_retake_assets/master/Dear_Mars_v7_review.zip)

[撮影計画と分担](../../tools/previs_onecut/retake_v7/design/README.md) ／ [7章の撮影と編集](../../tools/previs_onecut/retake_v7/README.md) ／ [監督指摘と審査](../../tools/previs_onecut/retake_v7/review/README.md) ／ [制作資産と復元](render-inputs.md)

全7章、1280 × 720、30 fps。V6 から発射の後半を256コマ短縮し、全3,200コマ、1分46秒20コマ。発射場以前の時刻は固定し、点火を45コマ後ろへ送った。月面以降は8秒16コマ早い。V6 と比較するときは同じ上映時刻と同じ演技の時刻を区別する。

## 指摘箇所と確認時刻

G は1始まりの通し番号。時刻は分と秒で、小数部は秒の端数を示す。

| V7 時刻 | 変更点 |
| --- | --- |
| 00:49 | G1471 前後の[左手の5指と前腕](../../tools/previs_onecut/retake_v7/workshop/README.md)を調整。顎を下から支え、指を緩めながら図面に戻す。袖と肘の接触も再確認 |
| 01:05 | Google AI Studio の無料利用で生成した [Gemini TTS の英語6語](../../tools/previs_onecut/retake_v7/sound/README.md) を無線音に加工。G1951 で five が始まり、G2053（01:08.400）の点火に ignition の強勢が重なる |
| 01:14 | [大小の霜](../../tools/previs_onecut/retake_v7/pad/README.md)が機体に沿って落ち、日射と噴射光を拾う。旧版の同じ演技はG2176、新版はG2221 |
| 01:16 | カメラが真下に入る前に発射を終了。[煙だけで覆う8コマ](../../tools/previs_onecut/retake_v7/pad/README.md#氷片と煙)（G2278〜2285）の途中、G2281 で月面の章に移る |
| 01:19.100 | G2374 で[旗竿の先端が地面に届く](../../tools/previs_onecut/retake_v7/lunar/README.md)。飛砂と盛り上がりを見せてから引き、人影、宇宙服、旗、着陸船を順に入れる |

## 完了した検証と保管

- [独立審査と制作側の確認](../../tools/previs_onecut/retake_v7/review/README.md)では、Claude Code Opus 5.6 が追加3枚を含む比較表41枚を7項目で確認し、要修正0件。Codex が映像、音、全コマの時刻、6境界、比較試写、復元を確認した。個別の目視は重点区間と抽出画像に限る。
- 船の外装と翼、草原の山と霧、地面の振動、夕雲と月光、研究者の服、発射場遠景、宇宙服とバイザーも調整。旗は金色の部分の変形を抑え、縁に布の動きを残した。地面からの引きで画面内の移動のピークは1コマ94.55画素から57.40画素へ下がった。
- 本編、軽量版、左右比較を等速で復号。重複、欠落、音声の時間ずれはいずれも0。試写室とZIP展開物をChromeとWebKitで操作。全3,200枚と復元用の音源を展開し、同じ環境での再出力は本編と全バイト一致。[照合値](render-outputs-v7.sha256)
- `bash tools/check.sh` で解析、Python 34件、Flutter 974件が通過。V7 の CI も成功。ゲーム本体に変更はなく、iOS実機への組み込みや別端末での再撮影は未実施。
- [V7 納品時の統合台帳](render-inputs.md#v7-試写版の復元)はゲームのタイトル用を含む201件。配管の原本と台帳を個人用Driveに保存し、[撮影素材の保管先](../assets/TASKS.md)を照合した。公開リポジトリには本編、連番原画、録音や試写ZIPを含めない。

### 素材と履歴の整理

同日、[章別の再利用ガイド](../assets/reuse.md)から生成時の画像、モデル、材質、音源と制作コードをたどれるようにした。試写映像と納品時の照合表は固定し、[用途別の台帳と検索用 ZIP](../assets/TASKS.md#2026-12-29-用途別の台帳と作業場所)は別に更新した。旧版の進捗は[制作履歴](history/README.md)へ移し、以前の見出しからも参照できる。

新しい撮影は [`develop-op` の作業ツリー](../branches.md)で進める。[OP 用台帳](../assets/op/models.yaml)の配置先と [入力の復元手順](render-inputs.md#作業ツリーと制作素材)を確認する。ゲーム用の台帳は[別に管理](../assets/game/README.md)する。

台帳を分ける際に、制作機で [V7 の納品物10件](render-outputs-v7.sha256)と制作コード181件の SHA-256 を再照合した。復元 ZIP 内のモデル一覧・YAML・素材照合表はコミット `8d57212` の3ファイルと一致。分離直後の OP 198件とゲーム3件を合わせた全201件の配置先と SHA-256 は納品時の統合台帳に一致した。納品時の ZIP と検査記録は保持した。

## 次の判断

まず監督が音声入りの本編を通しで見て、気になる動きを[左右比較の対応表](../../tools/previs_onecut/retake_v7/review/README.md#見比べる位置)で照合する。採否と修正対象が決まったら、対象の G と判断を[決定事項](decisions.md#未決定)に記録する。

**V8 の候補**　顎を支える指と皮膚の柔らかい接触、月の砂粒が戻って地表に残す小さな崩れを実寸の寄りで検討する。小型端末では、明るい環境での暗部と低い音量での管制の聞こえ方を試写してから調整する。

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
