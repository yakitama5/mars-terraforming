# Dear Mars OP Scene 3 の制作・再開ガイド

> **旧絵コンテ v4 の Scene 3。** 以下は当時の採用と引き継ぎの記録。開始文、Colab のコマンド、検品の依頼先も当時のもの。V7 の第3章は[夕景と雲](../../tools/previs_onecut/retake_v7/skies/README.md)、[月光と海](../../tools/previs_onecut/retake_v7/ocean/README.md)、[OP の進捗](TASKS.md)を参照。

[採用 v2 の検証記録](v4-qa/s03_hunt_moon_sea/review.md) では、更新後の尺14秒・336コマと前後接続を確認できる。

## コピペ用の開始文（初回着手時）

```text
Dear Mars の OP Scene 3 を再開してください。
最新の origin/develop の docs/opening-previs/TASKS.md を読み、Scene 3 の制作・再開ガイドに沿って作業してください。
次の Scene 4 で寄りに映る研究者は、既存モデルを使って先に Tripo で 4K の PBR テクスチャに張り替えてください。ほかの素材も、寄りで質感や造形が不足する場合は Tripo で再生成してください。
現在地と次の作業は TASKS.md に、Opus レビューの結果と成果物の保存先はガイド指定の検証記録に残してください。
```

## 起点と接続に使う資料（初回着手時）

- 最新の `origin/develop` から専用 worktree と作業ブランチを作り、着手時のコミットを記録する。既存の未コミット変更は保全する。
- 対象は `s03_hunt_moon_sea`、絵コンテ Frame 11〜13、全編の 37.5〜45.5 秒。8.0 秒・24fps・192 コマの Block A ワンカメラを制作する。全体の尺とコマ指定は [spec.py](../../tools/previs_onecut/v4/spec.py) で確認する。
- 絵コンテの構図・色・動きは [Part 2 の Frame 11〜14](storyboard-v4/part2_moon_workshop_launch.md) を確認する。Frame 14 は次の Scene 4 への接続基準にする。
- Scene 2 の採用動画の最後の 1〜2 秒と最終フレームを照合する。絵コンテの Frame 10 も参照し、実際の入りは採用済み映像に合わせる。[Scene 2 採用動画](https://drive.google.com/file/d/13xR13_L9vwor8ep1e_d2rKfKjqlPPGL5/view?usp=drivesdk) · [最終フレーム](v4-qa/s02_mars_sun_savanna/scene2_last.png) · [Scene 2 上下比較](v4-qa/s02_mars_sun_savanna/compare_s02_mars_sun_savanna.jpg)
- 実装の起点は [Scene 3 の現行コード](../../tools/previs_onecut/v4/scenes/s03_hunt_moon_sea.py)。作業範囲は Scene 3 の制作、必要な共通処理、次の Scene 4 の研究者素材の先行準備。制作基準、保護するアプリ領域と素材クレジットは [OP 制作ルール](decisions.md#制作ルール) に従う。

## 演出と前後の接続

構図、光、距離感、質感は絵コンテと採用済み映像を品質の基準にする。

1. **Scene 2 終端から Frame 11 へ**

   カメラの位置・向き・画角・動く速さ、山稜と草地の奥行き、太陽の光と影を引き継ぐ。マンモスと狩人 3 人は前の動きから走り続ける。マンモスの体重移動と接地、狩人の槍と手の接触を連続コマで確認する。追走から空へ視線を導き、暖かい光が藍色の夕闇に変わるなかで、太陽と同じ方向に銀白の満月を見せる。太陽や雲の見え方はカメラ移動に対して自然につなぐ。[Frame 11](storyboard-v4/part2_frames/frame_11_hunt_dusk_sun_to_moon.png)
2. **Frame 12 の満月**

   同じ月へ穏やかに寄り、中央で月の海とクレーターの起伏が読める露出にする。Scene 3 の現行の月はプロシージャルな土台。既存の [Colab 環境素材取得スクリプト](../../tools/previs_onecut/colab/bootstrap_v4_env_assets.sh) で取得する NASA LRO の正距円筒色マップと標高マップを月面に適用し、向き、陰影、光輪を描画結果で確認する。[Frame 12](storyboard-v4/part2_frames/frame_12_full_moon_night_closeup.png)
3. **Frame 13 の海から Scene 4 へ**

   月から穏やかに引き、深い藍の空、水平線、波に途切れながら伸びる銀色の反射を見せる。Blender の Ocean Modifier などで波を立体的に作り、月と海面反射の水平位置を合わせる。月面の向きと薄雲は前のコマから引き継ぐ。Scene 4 の三連窓越しに同じ景色が見えるよう、Scene 3 の最終 PNG とカメラの位置・向き・焦点距離を記録する。[Frame 13](storyboard-v4/part2_frames/frame_13_moonlit_ocean_pullback.png) · [Frame 14](storyboard-v4/part2_frames/frame_14_window_pullback_workshop.png)

## Scene 4 の研究者素材を先行準備

Scene 3 の着手時に、次の Scene 4 で寄りに映るフォン・ブラウン着想の研究者の素材を準備する。製図中の顔と手元、肩越しの画で肌・髪・服の質感が読み取れるようにする。[Frame 15](storyboard-v4/part2_frames/frame_15_engineer_drafting_blueprint.png) · [Frame 16](storyboard-v4/part2_frames/frame_16_camera_rising_over_desk.png)

1. 共通モデル ZIP の `char_von_braun.glb` をベースに、顔立ち・髪型・衣装を引き継いで Tripo で 4K のテクスチャを作る。Tripo Studio MCP では `tripo_texture_model` の `texture_quality="detailed"` を使い、必要に応じて Tripo の PBR マップ生成も行う。[研究者の四面図](tripo-refs/batch_a1_characters/char_von_braun_4view.png) · [共通モデル ZIP の復元手順](render-inputs.md)
2. 従来版を保全し、既存の UV とリグを維持する。生成で UV が変わった場合は元の UV に焼き直す。Blender に読み込んでベースカラー・粗さ・法線の設定を確認し、Colab に渡す素材でも 4K（4096 px）が維持され、描画に使われることを確かめる。
3. Frame 15・16 相当の画角・照明をそろえた従来版と 4K 版を絵コンテと比較する。顔や目、髪、布目と艶、製図する手と肩の変形を確認し、Opus にも比較画像を渡す。比較画像、採用判定、テクスチャの解像度、生成元、採用素材の取得先と SHA-256 を検証記録に残す。

ほかの人物・小物・背景も、寄りや見せ場で質感が不足するものは Tripo で 4K の PBR テクスチャを試す。形状やシルエットの不足が残る場合はモデル自体も再生成し、実際の画角で比較して採用を判断する。

## 素材の復元とColab

- [制作資産の配置と復元](render-inputs.md) にある共通モデル ZIP と Scene 2 追加モデル ZIP を取得し、SHA-256 を照合する。採用済みのマンモスと対応する走行クリップ、狩人 3 人、アカシアと砂岩、草原のルックを優先して再利用する。
- 現行の Scene 3 用 ZIP は旧マンモスを読み込む構成。Scene 2 採用モデルを使う実装に合わせて、[Colab 梱包スクリプト](../../tools/previs_onecut/v4/colab_bundle_v4.py) と [シーン別レンダーハーネス](../../tools/previs_onecut/v4/run_scene_colab_cli.sh) に、実際に参照する GLB とクリップが入ることを確認する。
- L4 を優先し、T4 でも作業できる。既存の Colab 環境とキャッシュを活用する。Mac で Blender を使う場合は同時に 1 プロセスとする。追加造形は必要な箇所に Forma や Tripo の高品質設定を使う。

リポジトリのルートからキーフレームと上下比較ボードを生成する。

```bash
COLAB_SCENE_OUTPUT_DIR="$PWD/.previs_colab_dist/s03-review/keyframes" \
  bash tools/previs_onecut/v4/run_scene_colab_cli.sh s03_hunt_moon_sea L4 keyframe_qa dear-mars-s03
```

## Opus との二重レビュー

1. Frame 11〜13 の上下比較と Scene 2 終端対 Scene 3 冒頭を担当者が目視する。静止画が揃ったら `previs_12fps` などで 720p の軽量プレビューを作り、全 8 秒の動きを確認する。
2. Claude Code で **`claude-opus-5-5`** を指定する。依頼文には、作業版を照合できるコミットまたは差分、絵コンテ PNG、上下比較、Scene 2 終端と Scene 3 冒頭の比較、全尺のコンタクトシート、変化点の連続コマ、Frame 14 の参考画像の絶対パスを入れる。レビューでは画像を実際に開き、前後の接続、演出、質感、動きを項目別に `PASS` または `REVISE` で判定する。指摘にはコマ番号か時刻と修正案を添える。
3. `modelUsage` で実行モデルを照合し、判定と確認した画像を検証記録に残す。指摘対応後は採用候補の画像を作り直して再レビューする。担当者の確認と Opus の両方が合格した版をマスター描画へ進める。モデルを利用できない場合は、Opus の確認を保留として記録する。

依頼文を `.previs_colab_dist/s03-review/opus-request.md` に用意して、Scene 3 の作業ツリーから実行する。

```bash
claude -p --model claude-opus-5-5 \
  --restricted --strict-mcp-config --tools Read --permission-mode plan \
  --no-session-persistence --output-format json \
  < .previs_colab_dist/s03-review/opus-request.md \
  > .previs_colab_dist/s03-review/opus-result.json
```

## マスターの確認と成果物

- Colab 上で `run_v4.py` の `--mode render --profile master_1080p --scenes s03_hunt_moon_sea` を使う。1920×1080、24fps、8.0 秒、固有 192 コマを確認する。全尺を再生し、前シーンとの境界、太陽から月への変化、海への引きを連続コマでも確認する。
- 完成動画はクリーン版。素材クレジットは OP の最後かゲーム内へ集約できるように、作品名・作者・原典・ライセンス・改変内容を記録する。
- 成果物は `dear_mars_scene3_1080p_24fps_clean.mp4`、`compare_s03_hunt_moon_sea.jpg` とキーフレーム PNG、`scene3_last.png`、`previs_v4_code.zip`、`s03_from_base.patch`。完成動画の再生リンクは [既存の Dear Mars Drive フォルダ](https://drive.google.com/drive/folders/1qJvAAyR7lDammOG7T9nkyc-SDbKPV1uE) を起点にたどれるようにする。
- `colab_bundle_v4.py code --scene s03_hunt_moon_sea` で採用版を再梱包して作業ツリーと照合し、Python の構文検査を通す。変更ファイルを揃えて記録した着手コミットからバイナリ差分を作り、基点側の作業ツリーで `git apply --check --binary` を通す。
- 今回使った Colab セッションを終了し、`colab --auth=oauth2 sessions` で今回の稼働が 0 件になったことを確認する。

## 進捗と検証の記録先

- 当時は [TASKS.md](TASKS.md) に状態、着手時のコミット、直近の結果、詰まっている点、次に行う作業を記録する運用だった。採用された336コマは [Scene 3 の検証記録](v4-qa/s03_hunt_moon_sea/review.md)からたどる。
- **`docs/opening-previs/v4-qa/s03_hunt_moon_sea/review.md`** に採用コミット、自己レビューと Opus の結果、前後の接続確認、実施・未実施の検証、外部素材の出典と改変、Colab の終了確認を残す。
- 同じ検証記録で、各成果物のファイル名、保存先へのリンク、必要な場合はローカルパス、SHA-256 を一覧にする。比較ボードと接続用 PNG は Scene 3 の検品ディレクトリに収録する。大きい動画やモデルは Drive の保存先または取得元がここから分かるようにする。
