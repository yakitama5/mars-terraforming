# nanolize（nano-code2video）の導入と精査

[OP 資料トップ](README.md) ／ [決定事項](decisions.md)

2026-12-25、ユーザーの依頼で OP 制作用に [NVlabs/nanolize](https://github.com/NVlabs/nanolize) の Skill を `mise.toml` に定義した。

- 対象: `nano-code2video/skill`（Apache-2.0）、コミット `1eabee609a29f047d9212e2050ff4a72708984c3`。
- 導入: リポジトリ直下で `mise install`（2026.12.10 で確認。`[skills]` は実験的機能）。
  `.agents/skills/nano-code2video` に端末ごとのリンクができ、`.claude/skills` からも同じものが見える。リンクは Git に含めない。
- 新しい worktree でも `mise install` が必要。
- 既存の `previs-*` と [決定事項](decisions.md) を優先し、この Skill はコードで描く小品や試作の書き方の参考に使う。

## 精査結果

不正な指示、外部送信、難読化されたコードは見つからなかった。

| 範囲 | 方法 |
| --- | --- |
| 導入した Skill（全8ファイル） | 全文を目視。導入後の実体と精査した版の一致を `diff` で確認 |
| リポジトリ全体（2,204ファイル） | 不可視文字・双方向制御文字、指示の上書き、権限の迂回、通信先、認証情報、常駐化、長い Base64、pickle を機械検査し、該当箇所を確認 |
| harness | 起動、サンドボックス、認証情報の受け渡し、素材取得のコードを目視。役割別プロンプトは語句検査と一部の通読 |

harness のコードとテストの全行は目視していない。

## 使用時の注意

- Skill は `README` や `.gitignore` を作らず、`rm -r build` と作業ファイルの削除で終える前提。OP の原画、検査ログ、ハッシュの保管と衝突するため、既存の制作フォルダでは従わない。
- 説明文が「動画や Blender の依頼では常に使う」と広く、`previs-*` と同時に選ばれうる。
- `assets/capture.cjs`（Three.js 用）は Chromium を `--no-sandbox` で起動する。自作の `scene.js` だけに使う。Linux 向けの指定で、macOS では未検証。Skill には「失敗するまで読まない」とあるが、内容は精査済み。
- 例は `ffmpeg` が PATH にある前提。`mise.toml` で固定した版を `mise exec --` 経由か、mise を有効にしたシェルで使う。

## 導入しなかったもの

- **harness**: Skill ではなく、Slurm クラスタ、CUDA GPU、Linux の bubblewrap が前提。Codex と Claude の権限確認を外して起動し、アクセストークンの写しを各セッションへ渡す（リフレッシュトークンは空にする）。隔離を前提にした設計で不正ではないが、macOS では動かない。付属のノウハウ集だけは OP 用に書き直し、[previs-look-craft](../../.agents/skills/previs-look-craft/SKILL.md) とした。
- **nanolize 本体の4 Skills**: 既存コードを縮小する用途。別途 CLI と MCP サーバーが必要。
- **nano-coding**: 常時適用のコーディング規約で、`AGENTS.md` と重なる。

## 更新手順

`ref` は自動で進まない。新しいコミットとの差分を精査してから `mise.toml` の `ref` とこの記録を変え、`mise install` を実行する。

## 検証

`mise install` によるリンクの再作成、Flutter 3.47.7 の維持、Codex CLI 0.179.0 と Claude Code 2.1.358 での認識を確認した。この Skill を使った描画、他のエージェントでの認識、Flutter のテストは未実施。
