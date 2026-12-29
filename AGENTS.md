# 火星開発計画の開発ガイド

会話と記録は日本語、識別子は英語。[資料トップ](docs/README.md) と [共通方針](docs/project-memory.md) を起点に、対象分野の決定事項・進捗と関連資料を読む。
ゲーム本体の作業では [企画書](docs/game/game-design.md) を通読し、[実装](docs/game/development.md) と [判断](docs/game/decisions.md) を確認する。
ユーザーの今回の指示は企画書内の過去の依頼文より優先する。

依頼と作業内容に応じて [.agents/skills](.agents/skills) の説明から該当する手順を選び、必要なら併用する。質問だけなら更新しない。

- [並行制作の手順](docs/branches.md)に従い、作業開始時に `git status --short --branch` と `git worktree list` で担当を確認する。`develop-game` でゲーム、`develop-op` で OP を制作し、`main` に PR で統合する。他の作業場所の変更やブランチを切り替えない。
- モデルの登録先は[ゲーム](docs/assets/game/README.md)と[OP](docs/assets/README.md#台帳の更新)に分かれる。`python3 tools/model_catalog.py --scope game` または `--scope op` で担当分だけを生成する。本人用の原本や試写映像を Git に追加しない。
- 未コミットの変更を保持し、企画書の推奨案を完成仕様として固定しない。
- Flutter と依存の採用版は `mise.toml` / `pubspec.yaml` / `pubspec.lock` に残す。
- 進行処理は `lib/domain`、時刻と操作は `lib/application`、保存は
  `lib/infrastructure`、画面は `lib/presentation`、Scene は `lib/rendering`。
- 数値の調整は `lib/domain/game_content.dart`。描画・UIに進行計算を複製しない。
- OP は [現在地](docs/opening-previs/TASKS.md) を確認する。新規モデルは基本 Tripo で作り、仕上げは Blender で行う。
- OP の構図・光・質感・動きを新規に作る、または改善するときは [previs-look-craft](.agents/skills/previs-look-craft/SKILL.md) を使う。
- サブエージェントへ委譲する際は、対象・完了条件・返答形式を依頼に明記する。
  前置きやログ全文は省き、未確認事項や失敗理由は残す。OP 制作の分担と書式は
  [previs-orchestration](.agents/skills/previs-orchestration/SKILL.md) を参照する。
- `bash tools/check.sh game` または `bash tools/check.sh op` で担当を検査し、共通変更や統合時は `bash tools/check.sh` と必要なiOS検証を実行する。
- 時間、保存、反復の変更では一括/分割、再起動、二重付与、時計前後退、
  異常終了を重点的にテストする。
- 火星復元・全球判定・周回継承・収益化の未決定ルールは着手前に相談する。
- 作業終了時に実施/未実施検証、制約、次の判断を docs に残す。
  分野をまたぐ方針変更や継続する評価は `docs/project-memory.md` にも反映し、過去の案と区別する。

`material_github_searcher` の責務分離・依存検査・版固定・検証ハーネスを参考にした。
試作の間は1パッケージとし、空の多層パッケージやコード生成は導入しない。
