# ゲーム用 3D モデルの管理

[ゲーム制作](../../game/README.md) ／ [モデル一覧](models.md) ／ [台帳](models.yaml) ／ [Tripo の制作記録](tripo.json) ／ [OP のモデルを探す](../op/models.md)

`develop-game` の作業場所で実行する。タイトル用の既存3点は [NASA 由来の GLB と出典](../../game/title/title-spacecraft-assets.md) から照合する。ゲーム用の新しい Tripo モデルは [tripo.json](tripo.json) に登録する。生成しただけではアプリに組み込まれない。

## 保管先

| 内容 | 制作機での配置 | 保管 |
| --- | --- | --- |
| Tripo の参照画像・書き出し原本・Blender 編集版 | `.game-models/<asset_id>/` | 本人用 Drive の `Dear Mars/ゲーム制作/3Dモデル/<asset_id>/`。Git 管理外 |
| ゲームに入れる軽量版 | `assets/game/models/<asset_id>.glb` | 公開できることを確認した GLB を Git に登録 |
| タイトル用の既存素材 | `assets/title/spacecraft/` | Git。上の出典を維持 |
| 状態・取得 ID・照合値 | `docs/assets/game/tripo.json` | Git。モデルごとの記録 |
| 一覧と台帳 | `docs/assets/game/models.md` と `models.yaml` | [生成器](../../../tools/model_catalog.py)で更新 |

[ビルドフック](../../../hook/build.dart)が変換対象を探すため、制作原本は `assets/` の外に置く。公開リポジトリに署名付き URL、アカウント、認証情報や非公開の画像を記録しない。Drive は本人だけがアクセスできる状態を維持する。

## Tripo の制作から実装まで

`tripo.json` の `models` に制作 ID ごとに1件ずつ追加する。小文字の英字で始まる英数字と `_`、`-` を使う。例えば `habitat_a_v01` とする。形や用途の異なる版を残すときは別 ID とする。

| status | 対応する記録 |
| --- | --- |
| `planned` | `asset_id`、`category`、`status` を記録。まだないファイルや ID は省略する |
| `generating` | 発行された `tripo_task_id` を記録。生成元の画像があれば `references` の配列に登録する |
| `ready` | `tripo_model_id`、`drive_folder_id`、`source` を記録。Blender 編集版は `edit` に記録できる |
| `adopted` | `runtime` に Git 管理の軽量版の相対パスを追加。ゲーム本体への読み込み、縮尺、マテリアル、性能は実装側で確認する |

分類は `buildings`、`vehicles`、`characters`、`environments`、`props`、`spacecraft`、`celestial_bodies`、`other` から選ぶ。参照画像はテキスト入力だけで生成した場合は省略できる。

`source`、`edit`、`references` の各ファイルには下記の4項目を記入する。ファイルを登録する時点で、制作 ID ごとの親フォルダの `drive_folder_id` も必要になる。画像と GLB の対応は制作 ID と完全な相対パスで照合する。

| 項目 | 内容 |
| --- | --- |
| `file` | そのフォルダに置くファイル名。英数字、ピリオド、ハイフン、下線を使用。原本は FBX または GLB、編集版は BLEND、画像は PNG、JPEG、WebP |
| `drive_id` | 個々のファイルの取得 ID。ファイル名や親の ID とは区別する |
| `bytes` | 実ファイルのバイト数を整数で記録 |
| `sha256` | 取得したファイルを照合した SHA-256（小文字64桁） |

以下は計画中の1件を登録する書式。計画を決めてから登録し、生成を依頼されたときに Tripo を使う。

```json
{
  "asset_id": "habitat_a_v01",
  "category": "buildings",
  "status": "planned"
}
```

生成後は本人用フォルダに原本を保存し、親・ファイル名・サイズ・非共有・SHA-256 を確認する。軽量版は Blender で縮尺と原点、形状、法線、UV、材質を確認して書き出す。加工元は `source` → `edit`（ある場合）→ `runtime` の順で一覧に反映される。OP の制作表と棚卸しを更新する必要はない。

[登録検査](../../../tools/game_models.py)では、手元の絶対パスや一時 URL が埋め込まれた GLB、外部のテクスチャやバッファに依存する GLB、台帳にある非公開原本と同一のファイル、元の参照画像と完全に一致する埋め込み画像を検出する。圧縮や再加工でバイト列が変わると同一性の照合はできない。コミットする前にモデルとテクスチャの公開範囲を確認する。

## 更新と確認

軽量版を追加した場合はその GLB だけを先に `git add --` してから、リポジトリのルートで次のコマンドを実行する。台帳の登録だけで生成・課金・配信は発生しない。

```bash
python3 -B tools/model_catalog.py --scope game
python3 -B tools/model_catalog.py --scope game --check
git diff -- docs/assets/game
```

[生成器の検査](../../../tools/game_models_test.py)で、生成中、原本保管、軽量版採用の各段階と不正な組み合わせを確認できる。通常の検査は Drive に接続しない。生成された2ファイルと制作記録を一緒にコミットする。

## 原本を復元する

[台帳](models.yaml)の `storage` が `drive` のモデルと画像を `drive_id` で取得する。本人用の対象フォルダを確認し、別の一時領域でサイズと SHA-256 を照合してから記録の配置先に置く。手元で異なる内容のファイルがある場合は残す。既存のタイトル用 GLB と採用した軽量版は Git から復元する。

```bash
python3 -B tools/model_catalog.py --scope game --check-local
```

[検索用 ZIP](../../../tools/pack_asset_guide.py)は `python3 -B tools/pack_asset_guide.py --scope game` で作成する。展開した `Dear_Mars_game_assets/index.html` から検索できる。制作原本は本人用 Drive へのリンクで参照する。
