# Dear Mars 資料室

[共通方針](project-memory.md)と、担当分野の現在地を確認してから作業を始める。

| 分野 | 仕様・採用判断 | 現在地 |
| --- | --- | --- |
| [ゲーム開発](game/README.md) | [企画](game/game-design.md) ／ [決定と保留](game/decisions.md) ／ [起動と検証](game/development.md) | [ターン制 M1 と旧体験版](game/TASKS.md) |
| [OP 制作](opening-previs/README.md) | [演出の決定](opening-previs/decisions.md) ／ [全体の絵コンテ v5](opening-previs/storyboard-v5/README.md) ／ [第3章の新コンテ・パターン13](opening-previs/storyboard-pattern13/README.md) ／ [V9 の7章と上映時刻](opening-previs/scenes/README.md) | [現行試写の修正と再撮影](opening-previs/TASKS.md) ／ [試写・案内の照合値](opening-previs/render-outputs-current.sha256) |
| [制作素材](assets/README.md) | [再利用ガイド](assets/reuse.md) ／ [モデル一覧](assets/models.md) ／ [ゲーム](assets/game/models.yaml)・[OP](assets/op/models.yaml)の各台帳 ／ [Tripo の参照画像](opening-previs/tripo-refs/README.md) | [保管と復元の確認](assets/TASKS.md) |

## 比較と履歴

- ゲームの見え方を比較するときは[画面別の索引](screenshots/README.md)と[導入・表情の動画](videos/README.md)を使う。記録当時の仕様は撮影時の資料に戻って確認する。
- OP の変更経緯は[版別の制作履歴](opening-previs/history/README.md)、[旧絵コンテ v4](opening-previs/storyboard-v4/README.md)、[旧シーンの検品](opening-previs/v4-qa/README.md)からたどる。
- 過去の依頼と経緯は[セッション履歴](archive/README.md)を参照する。採用日・理由・対象版は各分野の `decisions.md`、次の作業と完了条件は `TASKS.md` に残す。

## 資料の検査

[通常の検査](../tools/check.sh)で相対リンク・見出し・資料トップからの到達性と、モデル台帳・ギャラリーの再生成結果を照合する。資料だけを確認する場合はリポジトリ直下で `python3 tools/check_docs.py` を実行する。本人用 Drive から復元した素材も含めて検査するときは[素材の手順](assets/README.md#制作機での復元)を参照する。

## AI からの利用

[開発ガイド](../AGENTS.md)と[共通の手順](../.agents/skills)を参照する。資料を[探す](../.agents/skills/mars-doc-query/SKILL.md)・[更新する](../.agents/skills/mars-doc-write/SKILL.md)手順と、モデルを[照合する](../.agents/skills/mars-model-query/SKILL.md)・[登録する](../.agents/skills/mars-model-write/SKILL.md)手順がある。OP の[分担](../.agents/skills/previs-orchestration/SKILL.md)、[画づくり](../.agents/skills/previs-look-craft/SKILL.md)、[音の制作](../.agents/skills/sfx-pipeline/SKILL.md)も同じ場所で管理する。
