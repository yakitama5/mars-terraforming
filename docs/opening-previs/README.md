# Dear Mars OP 制作資料

[資料トップ](../README.md) ／ [ブランチと作業場所](../branches.md) ／ [制作進捗](TASKS.md) ／ [決定事項](decisions.md) ／ [旧版の履歴](history/README.md)

**現行は [V7 の監督試写版](TASKS.md#2026-12-29-通し映像-v7)**。全7章、3,200コマ、30 fps、106.667秒。制作側の検品は完了し、監督本人の最終採否は試写後に決める。

- **試写する**　制作機では [V7 試写室](../../tools/previs_onecut/assets/v7_retake_assets/master/index.html) を開く。別の端末では[復元方法](render-inputs.md#v7-試写版の復元)に従い、個人用の非共有 Drive「OP制作 / V7」から試写 ZIP を取得して展開する。上映動画と音源は公開リポジトリに含めていない。
- **修正箇所を見比べる**　[5件の確認時刻](TASKS.md#指摘箇所と確認時刻)と [V6・V7 の対応表](../../tools/previs_onecut/retake_v7/review/README.md#見比べる位置)を使う。管制は01:05、煙から月面への切り替えは01:16、旗の接地は01:19.100。
- **制作を再開する**　[7章と上映時刻](scenes/README.md)から担当箇所の資料へ進み、[撮影設計](../../tools/previs_onecut/retake_v7/design/README.md)、[撮影と現像](../../tools/previs_onecut/retake_v7/README.md)、[音源と処理](../../tools/previs_onecut/retake_v7/sound/README.md)を確認する。

新規の撮影は `develop-op` の作業ツリーで行い、[OP 用モデル一覧](../assets/op/models.md)と[撮影入力の配置](render-inputs.md#作業ツリーと制作素材)を確認する。変更の統合先は `main`。納品時の V7 の照合には[固定版の台帳](render-inputs.md#v7-試写版の復元)を使う。

## シーン別

[V7 の7章](scenes/README.md)は、[絵コンテ v5](storyboard-v5/README.md) の全31コマに対応する。発射の終わりと月面の入り方は[V7 の指示](decisions.md#通し映像-v7-の制作指示)を優先する。8シーンは[旧絵コンテ v4 の記録](scenes/README.md#v4-のシーン区切り記録)。

## 分野別

| 分野 | 資料 |
| --- | --- |
| 制作進捗 | [現在地と次の作業](TASKS.md) |
| 方針・採用 | [決定事項と制作ルール](decisions.md) |
| 絵コンテ | [v5 全31コマ（制作の基準）](storyboard-v5/README.md) ／ [v4 全編と各パート](storyboard-v4/README.md) |
| 素材を探す | [Tripo の参照画とモデルの対応](tripo-refs/README.md) ／ [再利用ガイド](../assets/reuse.md) ／ [素材全体の案内](../assets/README.md) |
| 素材を復元する | [OP の制作資産と復元手順](render-inputs.md) ／ [V7 試写版の照合値](render-outputs-v7.sha256) |
| 外部 Skill の検討 | [常設を見送った経緯](nanolize-audit.md) ／ [v6 での nanolize の使用箇所と検証](../../tools/previs_onecut/retake_v6/design/nanolize.md) |
| 描画・検品 | [V7 の審査と検査結果](../../tools/previs_onecut/retake_v7/review/README.md) ／ [旧絵コンテ v4 の検証](v4-qa/README.md) |

## 比較元と過去の制作

[版別の履歴](history/README.md)に V2〜V6 の撮影、審査、当時の課題をまとめた。旧版の動画と試写室へのリンクは制作機用。

- [V6 監督修正版](TASKS.md#2026-12-28-通し映像-v6-の監督修正) は115.2秒。[V6 試写室](../../tools/previs_onecut/assets/v6_retake_assets/master/index.html) ／ [指摘箇所と時刻](../../tools/previs_onecut/retake_v6/reviews/verification.md) ／ [35項目の改善前後と評価](../../tools/previs_onecut/retake_v6/reviews/highlights.md) ／ [音響と使用条件](../../tools/previs_onecut/retake_v6/rescore/README.md)
- [通し映像 V5](TASKS.md#2026-12-26-通し映像-v5) には効果音入りと無音の本編、修正8点、7章の効果音と検査記録、[通し映像 V4](TASKS.md#2026-12-26-通し版の検証)と並べて再生する試写室がある。
