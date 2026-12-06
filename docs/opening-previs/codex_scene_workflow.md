# Dear Mars OP 制作フロー（Codex 実装 → Antigravity 全体統括）

制作の起点は `origin/develop`。最終更新は 2026-12-06。

Scene 1（採用版）で確立した **「Codex によるシーン単体 Look-Dev・レンダリング → パッチ＆1080p クリーン版 MP4 共有 → Antigravity による全体統括レビュー＆合流」** の運用を Scene 3〜8 へ展開するためのガイドです。Scene 1・2 は採用済みです。

---

## 1. 役割分担と 1 シーンの基本フロー

1. **Codex（シーン制作・反復 Look-Dev 担当）**
   - `origin/develop` の最新 HEAD から作業用ブランチ／worktree を作成。
   - 対象シーンの絵コンテ v4・直前シーン採用版動画・既存コード／Tripo アセットを確認。
   - Blender 4.5 LTS（Google Colab GPU: L4 推奨／T4 可）でキーフレーム描画 → 絵コンテ上下比較 QA を反復し、「絵コンテと比較して遜色なし／さらに良い」水準までブラッシュアップ。
   - 合格水準に達したら **1080p（1920×1080）・24fps・全フレーム固有・クレジット表記なしのクリーン版通し MP4** を生成し、全秒の動き・質感・前シーン接続を目視検品。
   - 成果物 4 点（クリーン MP4・上下比較ボード・Colab コード ZIP・バイナリ合流パッチ）を出力し、**Colab セッションを必ず全終了（アクティブ 0 件確認）** してユーザーへ報告。
2. **ユーザー（確認・橋渡し）**
   - Codex の通し動画を確認し、OK なら Codex の共有サマリと成果物パスを Antigravity へ渡す。
3. **Antigravity（全体統括・品質保証・合流担当）**
   - バイナリパッチを `git apply --check --binary` → `git apply --binary` で適用前に確認し、`develop` 向けの作業ブランチで検品して合流。
   - 動画・コード ZIP・作業ツリーの一致確認、前後シーンとの連続性・ルック統一・クレジット管理をチェック。
   - `docs/opening-previs/TASKS.md` / `docs/project-memory.md` を更新し、コミット＆プッシュして次シーンの土台を確定。
   - 全 8 シーン確定後、OP 全体の結合・音響／クレジット整理を実施。

---

## 2. 全シーンの現行タイムラインと連続性

タイムライン定義は `tools/previs_onecut/v4/spec.py`、絵コンテ正本は [絵コンテ v4](storyboard-v4/README.md) を参照。全編 89.5 秒、24fps で 2,148 コマ。

| Scene | `scene_id` | Block | 時間 / コマ数 | 絵コンテ Frame | 接続 | 重点課題・再利用ポイント |
|---|---|---|---|---|---|---|
| **Scene 1（確定）** | `s01_space_aurora_mars` | A | 0.0–11.0s (264f) | 01–04 | 開始 | 採用版基準：`docs/opening-previs/v4-qa/s01_space_aurora_mars/dear_mars_scene1_1080p_24fps_clean.mp4` |
| **Scene 2（確定）** | `s02_mars_sun_savanna` | A | 11.0–37.5s (636f) | 05–10 | **S01 F04 から連続** | 火星発火・緩い降下 → 草の静止した画 → マンモスの踏み込み・股下通過 → 狩人 3 人の追走。[完成動画](https://drive.google.com/file/d/13xR13_L9vwor8ep1e_d2rKfKjqlPPGL5/view?usp=drivesdk) |
| **Scene 3（次）** | `s03_hunt_moon_sea` | A | 37.5–45.5s (192f) | 11–13 | **[S02 最終フレーム](v4-qa/s02_mars_sun_savanna/scene2_last.png) から連続** | 夕暮れ太陽→満月変容 → NASA LRO 4K/16bit 満月アップ → Blender Ocean Modifier の波＆銀色月光ロード |
| **Scene 4** | `s04_workshop_to_pad` | A | 45.5–57.5s (288f) | 14–18 | **S03 F13 から連続** | 窓後退→密閉 1950 年代木製書斎＆フォン・ブラウン着想設計者 → 設計図 45° 肩越し → 真俯瞰 → 軸一致（誤差極小）で海岸岬サターン V 発射台へ実体化 |
| **Scene 5** | `s05_launch_multicut` | B | 57.5–67.5s (240f) | 19–22 | **意図的マルチカット** | 密閉アポロ船内ペア（反射ゴールドバイザー全閉）∥ F-1 エンジン 5 基極近＆Principled Volume 炎煙 ∥ 海岸ロケットロード ∥ 地球弧＆S-IVB 分離 |
| **Scene 6** | `s06_csm_to_moon` | C | 67.5–73.5s (144f) | 23–24 | **S05 F22 から連続** | 連続ワンカメラ回帰。CSM＋金箔 LM ズームイン → ズームアウトでクレーター月出現（S01 の天の川・金箔シェーダ活用） |
| **Scene 7** | `s07_lunar_landing_visor` | C | 73.5–81.0s (180f) | 25–27 | **S06 F24 から連続** | NASA LRO 月面地形＆月塵ボリュームでの LM 着陸 → 旗立てペア（国際探査旗）→ 鏡面ゴールドバイザー極近ピボット |
| **Scene 8** | `s08_aurora_mars_finale` | C | 81.0–89.5s (204f) | 28–32 | **S07 F27 から連続** | AURORA 3 面透過窓引き → 追い越し回り込み → 火星接近 → S01 F04 と完全対称の火星＆`Dear Mars` エンド（S01 の AURORA/火星/天の川/タイトルを再利用） |

---

## 3. 全シーン共通の必須ルール

- **変更禁止領域**: Flutter アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は一切変更しない。
- **ルック基準**: Civilization VI オープニング調のスタイライズド 3D CGI（手描き感ある PBR・強い明暗対比・NASA 実写動画不使用）。Scene 1 採用版と絵コンテ v4 を品質基準とする。
- **プリミティブ背景禁止**: 単色板・むき出しの球／箱／円錐は禁止。NASA/ESO/Poly Haven（CC0）などの高品質素材、Geometry Nodes、Ocean Modifier、Principled Volume を使う。
- **素材クレジット方針（Scene 1 で確定）**:
  - 動画ファイル本体には **クレジット文字を焼き込まない（クリーン版）**。
  - 新規に CC BY 等の外部素材を採用した場合は、**作品名・作者・改変内容・原典 URL・ライセンス** を共有メモへ明記する（OP 全体の最後またはゲーム内クレジット画面に集約するため）。
- **ローカルの追加造形**は [Forma v0.4.2](https://github.com/wrong-nebula/forma/releases/tag/v0.4.2) を使う。
  - Codex は `~/.agents/skills/forma/`、Antigravity は `~/.gemini/config/skills/forma/` の公式 Skill を参照する。ローカルの CLI は `~/.local/bin/forma`。
  - 金具・配管・パネル枠などは `.forma` を編集元にし、`forma eval --strict --out part.glb --render preview.png part.forma` で書き出す。追加部品を Blender に取り込み、実寸・向き・取り付け位置・材質をショットで確認する。
  - 既存 GLB は `load()` で形状を参照できる。元の UV・テクスチャは Blender 側で保持し、既存メッシュが `--strict` を通らない場合は追加部品を別メッシュで組み込む。
  - 既存モデルの質感、草・土煙、照明、カメラ、アニメーションとレンダリングは Blender の工程で仕上げる。
- **アセット＆コード再現性**:
  - 新規テクスチャは `tools/previs_onecut/assets/textures_v4/` 等へ配置し、`tools/previs_onecut/v4/spec.py` の `TEXTURE_ASSETS` に登録する。
  - [制作資産の配置と復元](render-inputs.md) を参照して、対象シーンの GLB を揃える。
  - `python3 tools/previs_onecut/v4/colab_bundle_v4.py code --scene <scene_id>` で生成した ZIP を作業ツリーと照合する。
  - 静止画の反復出力先には、`COLAB_SCENE_OUTPUT_DIR` で `.previs_colab_dist/` 配下を指定できる。採用した比較ボードと接続用静止画を制作記録へ残す。
- **Colab GPU 運用**:
  - 既存の `tools/previs_onecut/v4/run_scene_colab_cli.sh` と `tools/previs_onecut/v4/make_compare_board.py` を活用し、まずは静止画キーフレーム＋絵コンテ上下比較で高速反復する。
  - 完了時は必ず Colab セッションを終了し、`colab --auth=oauth2 sessions` で **アクティブ 0 件** を確認する。

---

## 4. Antigravity への引き渡し標準フォーマット

各シーン完了時、Codex には以下の 4 点＋共有テキストを出力してもらう：

1. **通し動画（クリーン版・1080p・24fps）**: `dear_mars_scene<N>_1080p_24fps_clean.mp4`
2. **絵コンテ上下比較ボード**: `compare_<scene_id>.jpg`（およびキーフレーム PNG）
3. **採用版 Colab 用コード ZIP**: `previs_v4_code.zip`
4. **ベース HEAD からの合流パッチ**: `s0<N>_from_base.patch`（`git diff --binary` 生成・`git apply --check --binary` 確認済み）
5. **共有メモ**:
   - 変更ファイルと主な改善ポイント
   - 直前シーン最終フレームとの接続確認結果
   - 実施した検証／未実施の検証（Colab セッション 0 件確認を含む）
   - 新規外部素材のクレジット情報（CC0 以外、または記録推奨のもの）
   - 大容量モデルを外部保管する場合は、そのファイルの配置先とチェックサム

---

## 5. 次の着手は Scene 3

1. [Scene 3 の絵コンテ Frame 11〜13](storyboard-v4/part2_moon_workshop_launch.md) と [Scene 2 完成動画](https://drive.google.com/file/d/13xR13_L9vwor8ep1e_d2rKfKjqlPPGL5/view?usp=drivesdk) の終端を確認する。
2. `s03_hunt_moon_sea` の冒頭を Scene 2 終端の構図・向き・光に合わせる。サバンナ・マンモス・狩人を引き継ぐときは、Scene 2 の採用コードとモデルを再利用する。Scene 3 の現行コードは接続を調整するための土台とする。
3. 地平線の光が満月へ移る見せ方、クレーターが読み取れる月面、波に伸びる月光をキーフレームで比較する。全体の 37.5〜45.5 秒に当たる 192 コマで通しを確認する。
4. `dear_mars_scene3_1080p_24fps_clean.mp4`、`compare_s03_hunt_moon_sea.jpg`、`previs_v4_code.zip`、`s03_from_base.patch` と共有メモを、前節の形式で引き渡す。
