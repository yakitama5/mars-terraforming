# Dear Mars OP 制作フロー

制作の起点は `origin/develop`。最終更新は 2026-12-11。Scene 1〜4 は採用済み。次は [Scene 5 再開ガイド](scene5_handoff.md)。

次の担当者は [TASKS.md](TASKS.md) を開き、対象シーンの状態、制作ガイド、検証記録をたどる。進捗と次の作業は TASKS に、採用の根拠と成果物の場所は検証記録に残す。

---

## 1. 1 シーンの基本フロー

1. `origin/develop` の最新 HEAD から専用の作業用ブランチと worktree を作る。TASKS に起点のコミットを記録し、対象の絵コンテ、前シーン採用動画、既存コードと素材を確認する。
2. Blender 4.5 LTS と Colab GPU でキーフレームを描画する。絵コンテを上段、描画を下段とした比較ボードと、**`720p × 12fps`（`previs_12fps`）の確認用通し試写**で担当者が確認する。
3. 自分の確認と独立した Opus 5.5 レビューで問題を見つけ、指摘に対応した版を再検証する。**ユーザーの確認・承認が出るまでは `1080p × 24fps` マスターを作成せず、`720p × 12fps` の確認版をユーザーへ提示する**（確認待ちの間は Colab GPU を停止する）。ユーザー承認後に `1080p × 24fps`・固有フレームのクリーン版マスターを描画し、全尺と前後の接続を目視する。[Opus レビューの手順](scene4_handoff.md#opus-との二重レビュー)
4. 成果物を保管し、対象の絵コンテフレームとの対応、採用版、取得先、検証結果を記録する。使用した Colab セッションを終了し、`colab --auth=oauth2 sessions` で今回のアクティブが 0 件になったことを確認する。
5. 採用した変更と記録を `develop` へ取り込み、TASKS の進捗を更新する。全 8 シーンが確定したら OP 全体を結合し、音響とクレジットを整理する。

---

## 2. 全シーンの現行タイムラインと連続性

タイムライン定義は `tools/previs_onecut/v4/spec.py`、絵コンテ正本は [絵コンテ v4](storyboard-v4/README.md) を参照。全編 101.5 秒、24fps で 2,436 コマ。

| Scene | `scene_id` | Block | 時間 / コマ数 | 絵コンテ Frame | 接続 | 重点課題・再利用ポイント |
|---|---|---|---|---|---|---|
| **Scene 1（確定）** | `s01_space_aurora_mars` | A | 0.0–11.0s (264f) | 01–04 | 開始 | 採用版基準：`docs/opening-previs/v4-qa/s01_space_aurora_mars/dear_mars_scene1_1080p_24fps_clean.mp4` |
| **Scene 2（確定）** | `s02_mars_sun_savanna` | A | 11.0–37.5s (636f) | 05–10 | **S01 F04 から連続** | 火星発火・緩い降下 → 草の静止した画 → マンモスの踏み込み・股下通過 → 狩人 3 人の追走。[完成動画](https://drive.google.com/file/d/13xR13_L9vwor8ep1e_d2rKfKjqlPPGL5/view?usp=drivesdk) |
| **Scene 3（確定）** | `s03_hunt_moon_sea` | A | 37.5–51.5s (336f) | 11–13 | **[S02 最終フレーム](v4-qa/s02_mars_sun_savanna/scene2_last.png) から連続** | 緩やかな夕暮れ太陽→満月変容 → NASA LRO 4K/16bit 満月アップ → 緩やかな海面引き（Blender Ocean Modifier）。[完成動画](https://drive.google.com/file/d/1mSGffK7YmDaDrYrTg6KGWJx4MOvWy1H9/view?usp=drivesdk) |
| **Scene 4（採用済み）** | `s04_workshop_to_pad` | A | 51.5–69.5s (432f) | 14–18 | **[S03 最終フレーム](v4-qa/s03_hunt_moon_sea/scene3_last.png) から連続** | 窓後退→密閉 1950 年代木製書斎＆設計者（`char_von_braun_v40`）→ 設計図 45° 肩越し → 真俯瞰 → 軸一致（誤差極小）で海岸岬サターン V 発射台へ実体化。[採用版](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view?usp=drivesdk) |
| **Scene 5** | `s05_launch_multicut` | B | 69.5–79.5s (240f) | 19–22 | **意図的マルチカット** | 密閉アポロ船内ペア（反射ゴールドバイザー全閉）∥ F-1 エンジン 5 基極近＆Principled Volume 炎煙 ∥ 海岸ロケットロード ∥ 地球弧＆S-IVB 分離 |
| **Scene 6** | `s06_csm_to_moon` | C | 79.5–85.5s (144f) | 23–24 | **S05 F22 から連続** | 連続ワンカメラ回帰。CSM＋金箔 LM ズームイン → ズームアウトでクレーター月出現（S01 の天の川・金箔シェーダ活用） |
| **Scene 7** | `s07_lunar_landing_visor` | C | 85.5–93.0s (180f) | 25–27 | **S06 F24 から連続** | NASA LRO 月面地形＆月塵ボリュームでの LM 着陸 → 旗立てペア（国際探査旗）→ 鏡面ゴールドバイザー極近ピボット |
| **Scene 8** | `s08_aurora_mars_finale` | C | 93.0–101.5s (204f) | 28–32 | **S07 F27 から連続** | AURORA 3 面透過窓引き → 追い越し回り込み → 火星接近 → S01 F04 と完全対称の火星＆`Dear Mars` エンド（S01 の AURORA/火星/天の川/タイトルを再利用） |

---

## 3. 全シーン共通の必須ルール

- **変更禁止領域**: Flutter アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は一切変更しない。
- **ルック基準**: Civilization VI オープニング調のスタイライズド 3D CGI（手描き感ある PBR・強い明暗対比・NASA 実写動画不使用）。Scene 1 採用版と絵コンテ v4 を品質基準とする。
- **プリミティブ背景禁止**: 単色板・むき出しの球／箱／円錐は禁止。NASA/ESO/Poly Haven（CC0）などの高品質素材、Geometry Nodes、Ocean Modifier、Principled Volume を使う。
- **素材クレジット方針（Scene 1 で確定）**:
  - 動画ファイル本体には **クレジット文字を焼き込まない（クリーン版）**。
  - 新規に CC BY 等の外部素材を採用した場合は、**作品名・作者・改変内容・原典 URL・ライセンス** を検証記録に残す（OP 全体の最後またはゲーム内クレジット画面に集約するため）。
- **ローカルの追加造形**は [Forma v0.4.2](https://github.com/wrong-nebula/forma/releases/tag/v0.4.2) を使う。
  - Codex は `~/.agents/skills/forma/`、Antigravity は `~/.gemini/config/skills/forma/` の公式 Skill を参照する。ローカルの CLI は `~/.local/bin/forma`。
  - 金具・配管・パネル枠などは `.forma` を編集元にし、`forma eval --strict --out part.glb --render preview.png part.forma` で書き出す。追加部品を Blender に取り込み、実寸・向き・取り付け位置・材質をショットで確認する。
  - 既存 GLB は `load()` で形状を参照できる。元の UV・テクスチャは Blender 側で保持し、既存メッシュが `--strict` を通らない場合は追加部品を別メッシュで組み込む。
  - 既存モデルの質感、草・土煙、照明、カメラ、アニメーションとレンダリングは Blender の工程で仕上げる。
- **アセット＆コード再現性**:
  - 寄りや見せ場で質感が不足する素材は Tripo で 4K の PBR テクスチャを試す。形状も不足する場合はモデルを再生成し、絵コンテと同じ画角で従来版と比較して採用を判断する。
  - 新規テクスチャは `tools/previs_onecut/assets/textures_v4/` 等へ配置し、`tools/previs_onecut/v4/spec.py` の `TEXTURE_ASSETS` に登録する。
  - [制作資産の配置と復元](render-inputs.md) を参照して、対象シーンの GLB を揃える。
  - `python3 tools/previs_onecut/v4/colab_bundle_v4.py code --scene <scene_id>` で生成した ZIP を作業ツリーと照合する。
  - 静止画の反復出力先には、`COLAB_SCENE_OUTPUT_DIR` で `.previs_colab_dist/` 配下を指定できる。採用した比較ボードと接続用静止画を制作記録へ残す。
- **確認版の解像度・フレームレート方針（2026-12-07 ユーザー確定・Scene 4 以降必須）**:
  - ユーザー確認・承認が出るまでは **`1080p × 24fps` マスターを作成しない**。
  - ユーザー確認用の試写動画は **`720p × 12fps`（`previs_12fps`）** で作成し、ユーザー OK を得た後に `1080p × 24fps` の本描画へ進む。
- **Colab GPU 運用**:
  - 既存の `tools/previs_onecut/v4/run_scene_colab_cli.sh` と `tools/previs_onecut/v4/make_compare_board.py` を活用し、まずは静止画キーフレーム＋絵コンテ上下比較で高速反復する。
  - レンダーに使用した Colab セッションの終了状態を検証記録に残す。

---

## 4. 成果物と検証記録

| 成果物 | ファイル名と保管先 |
| --- | --- |
| クリーン版の通し動画 | `dear_mars_scene<N>_1080p_24fps_clean.mp4`。大容量のマスターは [既存の Dear Mars Drive フォルダ](https://drive.google.com/drive/folders/1vBDg0GYUITXYmk4-QuDY7UjTYCHV5YG6) を利用し、検証記録に再生リンクを記す。 |
| 絵コンテとの比較と接続フレーム | `compare_<scene_id>.jpg`、採用キーフレーム PNG、最終フレーム PNG を `docs/opening-previs/v4-qa/<scene_id>/` に収録する。 |
| 採用版のコード ZIP | `previs_v4_code.zip`。生成した作業ツリー、保存先、SHA-256 を記録する。 |
| 起点からのバイナリパッチ | `s0<N>_from_base.patch`。着手時の SHA から `git diff --binary` で作り、その基点で `git apply --check --binary` を確認する。 |

- **[TASKS.md](TASKS.md)** に状態、基点コミット、直近の結果、次の作業を記す。検証記録ができたら対象シーンの項目からリンクする。
- **`docs/opening-previs/v4-qa/<scene_id>/review.md`** に採用コミット、前後の接続確認、担当者と Opus の判定、実施・未実施の検証、外部素材の出典・ライセンス・改変、Colab の終了確認を記す。成果物の保存先と SHA-256 もここにそろえる。
- 大容量の追加モデルは [制作資産の配置と復元](render-inputs.md) に取得先とチェックサムを記録する。承認済みの内容と保管場所を、担当者が同じ資料から確認できるようにする。

---

## 5. 次の着手は Scene 5

[Scene 5 再開ガイド](scene5_handoff.md) に採用済み Scene 4 の動画・終端 ZIP、既存仮版、4K 素材、接続方針をまとめる。現在地は [TASKS.md](TASKS.md) を参照する。ユーザーホームに `previs-colab-render`・`previs-motion-qa`・`previs-scene-handoff` がある場合は任意の補助として参照できる。
