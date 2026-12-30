# Dear Mars OP 制作資料

[資料トップ](../README.md) ／ [制作進捗](TASKS.md) ／ [決定事項](decisions.md) ／ [制作資産と復元](render-inputs.md) ／ [旧版の履歴](history/README.md)

**現行は [V8 の監督試写版](TASKS.md#2026-12-30-通し映像-v8)**。全7章、3,184コマ、30 fps、106.133秒。監督本人の最終採否は試写後に決める。

- **試写する**　制作機では [V8 試写室](../../tools/previs_onecut/assets/v8_retake_assets/master/index.html) を開く。別の端末では[復元方法](render-inputs.md#v8-試写版の復元)に従い、個人用の非共有 Drive「OP制作 / V8」から試写 ZIP を取得して展開する。上映動画と音源は公開リポジトリに含めていない。
- **修正箇所を見比べる**　試写室で「左右比較」を選ぶと、[同じ動作のV7とV8](../../tools/previs_onecut/retake_v8/review/README.md#見比べる位置)をV8の音で見られる。最初の five は01:01.867、点火は01:06.867、月面は01:15.467、旗の接地は01:18.567。
- **制作を再開する**　[7章と上映時刻](scenes/README.md)から担当箇所の資料へ進み、[撮影と現像](../../tools/previs_onecut/retake_v8/README.md)、[管制と効果音](../../tools/previs_onecut/retake_v8/sound/README.md)、[比較と検品](../../tools/previs_onecut/retake_v8/review/README.md)を確認する。

撮影前に [OP 用モデル一覧](../assets/op/models.md)で使うモデルを特定し、[撮影素材の準備と検査](render-inputs.md#撮影素材の準備と検査)に従って必要な入力を揃える。納品時の V7 の照合には[固定版の台帳](render-inputs.md#v7-試写版の復元)を使う。

## シーン別

[V8 の7章](scenes/README.md)は、[絵コンテ v5](storyboard-v5/README.md) の全31コマに対応する。発射の終わりと月面の入り方は[V8 の指示](decisions.md#通し映像-v8-の制作指示)を優先する。8シーンは[旧絵コンテ v4 の記録](scenes/README.md#v4-のシーン区切り記録)。

## 分野別

| 分野 | 資料 |
| --- | --- |
| 制作進捗 | [現在地と次の作業](TASKS.md) |
| 方針・採用 | [決定事項と制作ルール](decisions.md) |
| 絵コンテ | [v5 全31コマ（制作の基準）](storyboard-v5/README.md) ／ [v4 全編と各パート](storyboard-v4/README.md) |
| 第3章の追加制作 | [航海と天体観測・A案採用](storyboard-v5/voyage/README.md) ／ [HTML レポート](storyboard-v5/voyage/index.html) ／ [制作開始用プロンプト](storyboard-v5/voyage/README.md#制作開始用プロンプト) |
| 素材を探す | [Tripo の参照画とモデルの対応](tripo-refs/README.md) ／ [再利用ガイド](../assets/reuse.md) ／ [素材全体の案内](../assets/README.md) |
| 素材を復元する | [OP の制作資産と復元手順](render-inputs.md) ／ [V8 試写版の照合値](render-outputs-v8.sha256) |
| 外部 Skill の検討 | [常設を見送った経緯](nanolize-audit.md) ／ [v6 での nanolize の使用箇所と検証](../../tools/previs_onecut/retake_v6/design/nanolize.md) |
| 描画・検品 | [V8 の審査と検査結果](../../tools/previs_onecut/retake_v8/review/README.md) ／ [旧絵コンテ v4 の検証](v4-qa/README.md) |

## 比較元と過去の制作

[版別の履歴](history/README.md)に V2〜V6 の撮影、審査、当時の課題をまとめた。旧版の動画と試写室へのリンクは制作機用。

- [V7 監督試写版](TASKS.md#2026-12-29-通し映像-v7) は106.667秒。[V7 試写室](../../tools/previs_onecut/assets/v7_retake_assets/master/index.html) ／ [当時の検品結果](../../tools/previs_onecut/retake_v7/review/README.md) ／ [V7の復元](render-inputs.md#v7-試写版の復元)
- [V6 監督修正版](TASKS.md#2026-12-28-通し映像-v6-の監督修正) は115.2秒。[V6 試写室](../../tools/previs_onecut/assets/v6_retake_assets/master/index.html) ／ [指摘箇所と時刻](../../tools/previs_onecut/retake_v6/reviews/verification.md) ／ [35項目の改善前後と評価](../../tools/previs_onecut/retake_v6/reviews/highlights.md) ／ [音響と使用条件](../../tools/previs_onecut/retake_v6/rescore/README.md)
- [通し映像 V5](TASKS.md#2026-12-26-通し映像-v5) には効果音入りと無音の本編、修正8点、7章の効果音と検査記録、[通し映像 V4](TASKS.md#2026-12-26-通し版の検証)と並べて再生する試写室がある。
