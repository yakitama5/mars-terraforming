# Dear Mars OP Scene 4 の制作・再開ガイド

[OP の TASKS](TASKS.md) の Scene 4 から着手する。制作状況と次の作業は TASKS に記録し、検証結果や成果物は本書の記録手順に沿って残す。

## コピペ用の開始文

```text
Dear Mars の OP Scene 4 を再開してください。
最新の origin/develop の docs/opening-previs/TASKS.md を読み、Scene 4 の制作・再開ガイド（docs/opening-previs/scene4_handoff.md）に沿って作業してください。
研究者は Scene 3 で先行準備・Opus 5.5 合格済みの 4K PBR 版（char_von_braun_4k.glb）を使い、書斎小物や次の Scene 5（Frame 19・20）で極近に映る宇宙飛行士・F-1 エンジンベル等も寄りで質感や造形が不足する場合は Tripo で 4K PBR 化または再生成してください。
なお、こちらの確認・承認が出るまでは 1080p × 24fps のマスターは作成せず、確認用の通し試写は 720p × 12fps（previs_12fps）までで止めて確認を依頼してください（Opus 5.5 レビューとユーザー承認後に 1080p × 24fps マスターを描画する）。
現在地と次の作業は TASKS.md に、Opus 5.5 のレビュー結果と成果物の保存先はガイド指定の検証記録に残してください。
```

## 起点と接続に使う資料

- 最新の `origin/develop` から専用 worktree と作業ブランチ（例: `codex/opening-scene4`）を作り、着手時のコミットを記録する。既存の未コミット変更は保全する。
- 対象は `s04_workshop_to_pad`、絵コンテ Frame 14〜18、Block A 連続ワンカメラの最終区間（現行仕様の尺・コマ指定は [spec.py](../../tools/previs_onecut/v4/spec.py) で確認する。緩やかなカメラワークに尺延長が必要な場合は Scene 2・3 と同様に `spec.py` の時間定義を更新して調整してよい）。
- 絵コンテの構図・色・動きは [Part 2 の Frame 14〜18](storyboard-v4/part2_moon_workshop_launch.md) を確認する。Frame 18 の直後は Block B（Scene 5・Frame 19）への意図的ハードカットとなる。
- Scene 3 の採用動画の終盤 1〜2 秒、最終フレーム、終端カメラメタデータを照合し、実際の入りは採用済み映像に合わせる。[Scene 3 採用動画](https://drive.google.com/file/d/1mSGffK7YmDaDrYrTg6KGWJx4MOvWy1H9/view?usp=drivesdk) · [Scene 3 検証記録](v4-qa/s03_hunt_moon_sea/review.md) · [最終フレーム（scene3_last.png）](v4-qa/s03_hunt_moon_sea/scene3_last.png) · [終端カメラメタデータ（endpoint.json）](v4-qa/s03_hunt_moon_sea/endpoint.json) · [S03 終端 vs Frame 14 比較](v4-qa/s03_hunt_moon_sea/compare_s03_end_vs_s04_f14.jpg)
- 実装の起点は [Scene 4 の現行コード](../../tools/previs_onecut/v4/scenes/s04_workshop_to_pad.py)。作業範囲は Scene 4 の制作、必要な共通処理、次の Scene 5 向け極近素材の先行準備。制作基準、保護するアプリ領域と素材クレジットは [OP 制作フロー](codex_scene_workflow.md) に従う。

## 演出と前後の接続

構図、光、距離感、質感は絵コンテと採用済み映像を品質の基準にする。特にカメラの速度と切り替わりのテンポは、Scene 1〜3 と揃えた落ち着いた映画的ペースを意識する。

1. **Scene 3 終端から Frame 14（三連窓の後退）へ**

   `scene3_last.png` と `endpoint.json`（満月中央 `X=50%`, `Y≈30%`・水平線 `Y≈58%`・海面の銀色反射道・斜め巻雲）からシームレスに後退し、彫りのある木製三連窓の内側へ抜ける。窓外の満月・薄雲・海面反射と木枠の視差を自然に保ち、後退中にわずかにチルト調整するか窓台高さを馴染ませて Frame 14 の構図へ導く。左の本棚にロケット模型 3 基、緑シェードの真鍮バンカーズランプ、マグ、計算尺、コンパス、机上のクリーム白の図面、右に左向き横顔で左手に顎を支える設計者を配置する。[Frame 14](storyboard-v4/part2_frames/frame_14_window_pullback_workshop.png)

2. **Frame 15（設計者の製図）**

   同じ書斎・三連窓・小物・照明を維持したまま、設計者が身を乗り出し、右手の鉛筆と左手で押さえた真鍮定規でサターン V 設計図を作図する。Scene 3 で準備済みの 4K PBR 版 `char_von_braun_4k.glb` を使い、顔・目・銀交じりの髪・ツイードベスト・シャツの袖・手元の質感と、肩・肘・手首の自然な変形を確認する。[Frame 15](storyboard-v4/part2_frames/frame_15_engineer_drafting_blueprint.png)

3. **Frame 16（机上への上昇と反時計回り 45° 肩越し俯瞰）**

   机上から見て窓を 12 時、ランプを 9 時、設計者を 3 時とし、Frame 15 の 6 時から上昇しつつ反時計回りに 4 時半（俯角 50〜55°）へ回り込む。机と紙を同一平面に保ち、縁が画面水平に対して約 35〜45° に走る構図で、右上に窓台と海の反射・革本・真鍮コンパス箱、左側に緑のランプ・マグ・計算尺・コンパス、右下から設計者の左肩越しに両手と単色サターン V 図面（機首が左上・ノズルが右下）を収める。[Frame 16](storyboard-v4/part2_frames/frame_16_camera_rising_over_desk.png)

4. **Frame 17（製図紙の 90° 真俯瞰）**

   そのまま 3 時方向へ回り込んで 90° 真俯瞰に到達し、右手が鉛筆を置いて両手が紙の左右下隅から離れる。クリーム白の紙全面に 4K 単色サターン V 一般配置図（`tex_saturn_v_blueprint_clean.png`）を広げ、右上に淡い金色の朝の光を差す。機体軸 `x=56.5%`、先端 `y=9%`、ノズル出口 `y=84%`、最大幅 `8.5%` を目標とし、Frame 18 の実機輪郭と一致させる。[Frame 17](storyboard-v4/part2_frames/frame_17_white_blueprint_overhead.png)

5. **Frame 18（夜明けの海岸岬・サターン V 発射台への実体化）**

   Frame 17 の図面立面から同一投影・同一機体軸（脱出塔先端・段間・ロールパターン・尾翼・ノズル出口の誤差を最小化、目標 6px 以内）のまま、点火前の実機サターン V へ実体化させる。左に赤いオープン鉄骨トラス発射塔 LUT（3 本のスイングアームを機体へ正確に接続）、下部に段差のあるコンクリート発射台・火炎溝・防爆壁・配管・ホールドダウンアーム、周囲に草地と砂丘の海岸岬・弧を描く砂浜・白い砕波・深い青の海、朝焼けの巻雲と右上からの暖かい朝日を配置する。なお Frame 18 の終端は Block B（Frame 19）へのハードカットだが、Frame 21（ロケットロード）と同じ海岸岬・発射台・VAB 位置関係を意識して設計する。[Frame 18](storyboard-v4/part2_frames/frame_18_saturn_v_on_pad.png)

## 既存 4K 資産の活用と Scene 5 向け先行準備

1. **研究者 4K PBR の適用（準備済み）**

   Scene 3 で先行準備し Opus 5.5 `PASS` を取得済みの `char_von_braun_4k.glb`（BaseColor/ORM 4096×4096、78 ボーン・UV・法線ビット一致）を使用する。取得元・SHA-256・比較資料は [Scene 3 検証記録](v4-qa/s03_hunt_moon_sea/review.md#1-先行準備scene-4-研究者-4k-pbr-化char_von_braun_4kglb) および [render-inputs.md](render-inputs.md) を参照。
2. **Scene 4 書斎小物・実機サターン V の品質補強**

   `prop_bankers_lamp.glb`、`prop_model_rocket_1/2/3`、`prop_workshop_chair.glb`、`prop_workshop_books.glb`、`prop_holddown_clamp.glb` を実画角（Frame 14〜16・18）で確認し、寄りで質感や造形が不足する小物は Tripo 4K PBR 化・再生成、または Forma / Blender での精密造形（木枠三連窓・計算尺・真鍮定規・鉛筆・コンパス箱・赤い LUT 鉄骨トラス・発射台）で補う。実機サターン V は台座切り離しまたは `nasa_saturn_v.glb` ベースの Civ6 調ウェザリング PBR を検討し、絵コンテ Frame 18 のロールパターンと段間ディテールを再現する。
3. **Scene 5（Frame 19・20）極近素材の先行準備**

   次の Scene 5 で極近に映る `char_astronaut_apollo_female.glb` / `char_astronaut_apollo_male.glb`（Frame 19 司令船内）と `prop_f1_engine_bell.glb`（Frame 20 F-1 エンジン 5 基接写）について、寄りの画角で質感が不足する場合は Tripo で 4K PBR 化（従来版の UV・リグを保全）を先行して検証・記録する。

## 素材の復元と Colab

- [制作資産の配置と復元](render-inputs.md) に従い、共通モデル ZIP、`char_von_braun_4k.glb`、4K 設計図（`tex_saturn_v_blueprint_clean.png`）を揃えて SHA-256 を照合する。
- [Colab 梱包スクリプト](../../tools/previs_onecut/v4/colab_bundle_v4.py) と [シーン別レンダーハーネス](../../tools/previs_onecut/v4/run_scene_colab_cli.sh) の `s04_workshop_to_pad` に、実際に参照する `char_von_braun_4k.glb` 等の全 GLB・テクスチャが含まれることを確認する。大容量 ZIP の Colab アップロードが 400 エラーになる場合は 35 MB 程度の分割アップロード＋結合で回避する。
- L4 を優先し、割り当て待ちが長い場合は T4 で作業する。Mac で Blender を使う場合は同時に 1 プロセスとし、精密パーツの追加造形には Forma も活用する。

リポジトリのルートからキーフレームと上下比較ボードを生成する例：

```bash
COLAB_SCENE_OUTPUT_DIR="$PWD/.previs_colab_dist/s04-review/keyframes" \
  bash tools/previs_onecut/v4/run_scene_colab_cli.sh s04_workshop_to_pad L4 keyframe_qa dear-mars-s04
```

## Opus との二重レビュー

1. Frame 14〜18 の上下比較、Scene 3 終端対 Scene 4 冒頭（窓後退）、および Frame 17→18 マッチカットの機体軸誤差（目標 6px 以内）を担当者が目視・数値確認する。静止画が揃ったら **`720p × 12fps`（`previs_12fps`）** で確認用の通し試写を作り、全体の動きとカメラ速度を確認する。
2. Claude Code で **`claude-opus-5-5`** を指定する。依頼文には、作業版を照合できる差分またはコミット、絵コンテ PNG（Frame 14〜18）、上下比較ボード、Scene 3 終端→Scene 4 冒頭比較、Frame 16 回り込み＆Frame 17→18 軸合わせの連続コマ、全尺コンタクトシートの絶対パスを入れる。画像を実際に開いて項目別に `PASS` / `REVISE` で判定してもらい、指摘にはコマ番号・時刻・修正案を添える。
3. `modelUsage` で `claude-opus-5-5` 実行を照合し、判定と確認画像を検証記録に残す。指摘対応後は採用候補を作り直して再レビューし、**担当者＋Opus 5.5 双方の合格後、まずは `720p × 12fps` 試写版をユーザーへ提示して確認・承認を得る**。**ユーザー承認前には `1080p × 24fps` マスターを描画しない**（承認待ちの間は Colab GPU を停止しておく）。

```bash
claude -p --model claude-opus-5-5 \
  --restricted --strict-mcp-config --tools Read --permission-mode plan \
  --no-session-persistence --output-format json \
  < .previs_colab_dist/s04-review/opus-request.md \
  > .previs_colab_dist/s04-review/opus-result.json
```

## マスターの確認と成果物

- **重要（マスター着手の条件）**: **ユーザーの確認・承認を得るまでは `1080p × 24fps` を描画しない**。ユーザー確認は **`720p × 12fps`（`previs_12fps`）** の試写版で行い、OK が出てから初めて `1920×1080`・`24fps`・全フレーム固有の 1080p クリーン版マスター（クレジット焼き込みなし）を Colab 上で描画する。全尺・境界・窓抜け・肩越し回り込み・図面→実機マッチカットを連続コマで確認する。
- 成果物は `dear_mars_scene4_1080p_24fps_clean.mp4`、`compare_s04_workshop_to_pad.jpg` とキーフレーム PNG（`kf_14.png`〜`kf_18.png`）、`s04_f001.png`、`scene4_last.png`、`endpoint.json`、`previs_v4_code.zip`、`s04_from_base.patch`。完成動画や新規 4K モデルは [既存の Dear Mars Drive フォルダ](https://drive.google.com/drive/folders/1vBDg0GYUITXYmk4-QuDY7UjTYCHV5YG6) を起点にたどれるようにする（ローカル環境から未アップロードの場合はローカルパスと SHA-256 を明記し保管提案として記録）。
- `colab_bundle_v4.py code --scene s04_workshop_to_pad` で再梱包して作業ツリーと SHA-256 照合・構文検査を通し、基点コミットからのバイナリ差分 `s04_from_base.patch` がクリーンな基点で `git apply --check --binary` を通ることを確認する。
- 使用した Colab セッションを終了し、`colab --auth=oauth2 sessions` でアクティブ 0 件になったことを確認する。

## 進捗と検証の記録先

- **[TASKS.md の Scene 4](TASKS.md)** に状態、着手基点コミット、直近の結果、詰まっている点、次の作業を記録し、検証記録へのリンクを追加する。
- **`docs/opening-previs/v4-qa/s04_workshop_to_pad/review.md`** に採用コミット、自己レビューと Opus 5.5 の結果（`modelUsage` 含む）、前後接続と Frame 17→18 軸誤差計測、実施・未実施の検証、外部素材の出典と改変、Colab 終了確認、および全成果物の保存先・サイズ・SHA-256 一覧を残す。
- ユーザー方針や確定事項は [project-memory.md](../project-memory.md) と [render-inputs.md](render-inputs.md) にも反映する。
