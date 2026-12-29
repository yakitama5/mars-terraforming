# ゲームと OP の並行制作

[資料トップ](README.md) ／ [ゲームの進捗](game/TASKS.md) ／ [OP の進捗](opening-previs/TASKS.md) ／ [モデルの入口](assets/models.md)

`main` を統合先にする。ゲームと OP はそれぞれ専用の Git Worktree で作業し、完成した単位で `main` へ PR を出す。旧 `develop` を経由する手順は2026年12月29日で終了。両方の作業場所にリポジトリ全体があるが、未コミットのファイルとビルド結果は共有しない。

| 作業 | ブランチ | この制作機のフォルダ | 確認コマンド |
| --- | --- | --- | --- |
| OP | `develop-op` | `mars-terraforming/` | `bash tools/check.sh op` |
| ゲーム | `develop-game` | `mars-terraforming-game/` | `mise exec -- bash tools/check.sh game` |
| 統合 | `main` | PR で統合。必要なら別の作業場所を用意 | `mise exec -- bash tools/check.sh` |

## 作業を開始する

1. エディタやチャットごとに担当のフォルダを開く。`git status --short --branch` と `git worktree list` で作業場所と未コミットの変更を確認する。他のセッションが使用している作業場所ではブランチを切り替えない。
2. `git fetch origin` で先端を確認する。変更がない状態で担当ブランチを `git pull --ff-only` し、`origin/main` の統合済みの変更を取り込む。自分の作業が進んでいれば `git merge origin/main` で履歴を残す。
3. 小さい変更は担当ブランチで作業する。別々にレビューする場合は短期の作業ブランチを使い、担当ブランチに戻す。担当内で並行作業するときは必要な数だけ別の Worktree を使う。

別の制作機で新たに用意する場合、すでにある作業場所やブランチを確認し、未作成のものだけを追加する。下記は `main` を新規に取得したリポジトリから2つとも作る例。

```bash
git fetch origin
git worktree list
git worktree add --track -b develop-op ../mars-terraforming-op origin/develop-op
git worktree add --track -b develop-game ../mars-terraforming-game origin/develop-game
```

### OP

- [撮影と編集](../tools/previs_onecut/README.md)、[制作資料](opening-previs/README.md)、[撮影用モデル](assets/op/models.md)を更新する。Tripo の入力、撮影用のモデルと付属品は [OP の復元手順](assets/README.md#制作機での復元)に従う。
- 本人用の制作原本・連番・試写室はこの制作機の従来のフォルダに残す。撮影、GPU の使用、レンダー結果の整理は OP 側で実行する。Git 管理外の素材は別 Worktree に自動で現れない。
- 採用する版をゲームへ渡すときは、ファイル名、版、尺・フレームレート、音声仕様、SHA-256 と受け渡し先を記録する。撮影素材や復元用 ZIP をアプリに入れない。

### ゲーム

- `lib/`、`test/`、`assets/`、[ゲーム資料](game/README.md)、[ゲーム用モデル](assets/game/README.md)を更新する。ゲーム内の導入、動画の再生、スキップ、既読保存やセーブ移行もゲーム側で扱う。
- 新しい作業場所で `mise exec -- flutter pub get --enforce-lockfile` を実行し、[起動手順](game/development.md#起動と遊び方)から対象の起動口を選ぶ。Flutter のビルド結果や IDE の設定を別の作業場所からコピーしない。
- ゲーム用 Tripo は `docs/assets/game/tripo.json` で管理する。原本は `.game-models/`、採用した軽量 GLB は `assets/game/models/`。OP の作業場所を参照する絶対パスを持たせない。

## どちらの作業にも関わる変更

- [資料トップ](README.md)、[共通方針](project-memory.md)、[開発ガイド](../AGENTS.md)、CI、台帳の生成器は共通。両方で使う修正は、どちらかの PR か `main` から切った短期ブランチの PR にまとめる。
- 台帳の競合は担当側の入力を先に確認する。[ゲーム用の制作記録](assets/game/README.md)と [OP の撮影入力](assets/README.md#台帳の更新)をそれぞれ更新し、`python3 -B tools/model_catalog.py --scope game` または `--scope op` で担当分だけ作り直す。OP 原本の Drive ID は[台帳の更新手順](assets/README.md#台帳の更新)に従って保持する。
- 2026-12-29 の移行検証では、一時的な作業ツリーにゲームのテスト用モデルを登録し、別の作業ツリーで OP の参照画像の説明を変更した。相手側の台帳に差分は発生せず、どちらを先に取り込んでも統合後のファイルが一致した。

## 統合と配信

- [検査](../.github/workflows/check.yaml)は3つのブランチへの push と、それらを宛先にする PR が対象。短期ブランチは PR で検査する。`main` とその宛先の PR は全検査。開発ブランチでは[変更範囲](../tools/ci_scope.py)が担当だけなら対象を絞り、複数領域・共通・判定不能なら全検査する。モバイルのビルドは関係する PR で追加する。`required-checks` で選択した検査の成否を確認する。
- マージ前に変更と検査を確認し、継続する開発ブランチは履歴がつながるマージコミットで取り込む。マージ後は両方の作業場所で最新の `origin/main` を取り込む。長く使う2枝は削除しない。
- `main` の更新だけでは配信しない。[モバイルの内部配信](game/release/mobile-cd.md#配信経路)と[Pages](game/release/github-pages.md)は `main` から手動実行する。Pages の通常版は `main`、試遊用は `develop-game` からビルドし、試遊の URL `/develop/` と保存用の識別子は維持する。OP の試写は引き続き本人用 Drive で管理する。
