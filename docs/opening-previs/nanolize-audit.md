# nanolize（nano-code2video）の精査と見送り

[OP 資料トップ](README.md) ／ [決定事項](decisions.md)

この記録は外部 Skill の常設を見送った判断に関するもの。後日の [V6 での使用と検証](../../tools/previs_onecut/retake_v6/design/nanolize.md)と、OP 共通の [previs-look-craft](../../.agents/skills/previs-look-craft/SKILL.md) はそれぞれの資料を参照する。

2026-12-25、ユーザーの依頼で [NVlabs/nanolize](https://github.com/NVlabs/nanolize) の Skill `nano-code2video` を精査し、`mise.toml` に追加した。同日、ユーザーの判断で外した。

対象は `nano-code2video/skill`（Apache-2.0）、コミット `1eabee609a29f047d9212e2050ff4a72708984c3`。

## 見送った理由

- 24〜60秒ほどの映像を、少ないコードと少ないやり取りで一から作る手順。画質を高めるノウハウは少ない。
- 途中再開、記録、補助スクリプトを省く方針で、長い工程を記録しながら進める OP と合わない。
- 説明文が「動画や Blender の依頼では常に使う」と広く、`previs-*` と同時に選ばれうる。

同じリポジトリの harness は、Slurm クラスタ、CUDA GPU、Linux の bubblewrap が前提で macOS では動かないため導入していない。付属のノウハウ集だけを OP 用に書き直し、[previs-look-craft](../../.agents/skills/previs-look-craft/SKILL.md) とした。

## 精査結果

不正な指示、外部送信、難読化されたコードは見つからなかった。安全性は見送りの理由ではない。

| 範囲 | 方法 |
| --- | --- |
| Skill（全8ファイル） | 全文を目視 |
| リポジトリ全体（2,204ファイル） | 不可視文字・双方向制御文字、指示の上書き、権限の迂回、通信先、認証情報、常駐化、長い Base64、pickle を機械検査し、該当箇所を確認 |
| harness | 起動、サンドボックス、認証情報の受け渡し、素材取得のコードを目視。役割別プロンプトは語句検査と一部の通読 |

harness のコードとテストの全行は目視していない。この Skill を使った描画は試していない。

## 再び使う場合

mise 2026.12.10 の実験的機能 `[skills]` で、上のコミットを指定して `.agents/skills` へリンクできることは確認した。`auto_sync` を使うときは `builtin = false` も指定する。指定しないと、mise 自身の Skill がホームディレクトリの `~/.agents/skills` にもリンクされる。新しい版を使うなら差分を精査する。
