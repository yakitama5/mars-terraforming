# Dear Mars OP Scene 4（`s04_workshop_to_pad`）検証記録（720p × 12fps 試写確認ゲート）

- **記録日**: 2026-12-08
- **対象シーン**: `s04_workshop_to_pad`（絵コンテ Frame 14〜18、全編 51.5〜69.5 秒、**18.0 秒・24fps 基準 432 コマ**・Block A 連続ワンカメラ終端）
- **作業ブランチ / worktree**: `codex/opening-scene4`（`.previs_colab_dist/worktrees/dear-mars-scene4`）
- **着手基点コミット**: `6b44ebf`（`origin/develop`）
- **現在ステータス**: **`720p × 12fps`（`previs_12fps`）確認用通し試写完了・Opus 5.5 R2 `CONDITIONAL PASS`（ユーザー承認待ち／`1080p × 24fps` マスターは未描画・ユーザー承認後に実施）・Colab アクティブ 0 件確認済み**

---

## 1. 4K PBR 研究者モデル引き継ぎ・Forma 造形小物・Scene 5 先行 4K PBR 準備

### 1-1. 研究者 4K PBR 採用モデル（`char_von_braun_4k.glb`）
- Scene 3 作業ツリー（`/Users/yakuran/.codex/worktrees/dear-mars-scene3/mars_terraforming/tools/previs_onecut/assets/tripo_blender/char_von_braun_4k.glb`）から本 worktree の `tools/previs_onecut/assets/tripo_blender/char_von_braun_4k.glb` へコピーし、[spec.py](../../../../tools/previs_onecut/v4/spec.py) および [run_scene_colab_cli.sh](../../../../tools/previs_onecut/v4/run_scene_colab_cli.sh) の読込先を `char_von_braun_4k.glb` へ切り替えた。
- **SHA-256 照合（[char_von_braun_4k_sha256.json](char_von_braun_4k_sha256.json)）**: `4925f26b7bacda640a5f93bcc15ec5c00f5c78053a593a56c288fe484f6ce4c4`（20,853,888 bytes、Scene 3 Opus 5.5 合格版とビット単位で完全一致）。

### 1-2. 書斎クローズアップ小物（Forma v0.4.2 厳密水密造形）
Frame 14〜16 で机上に寄りで映る計器・筆記具 6 点を Forma v0.4.2（`--strict`、`WT=ok NM=0`）でローカル造形し、`tools/previs_onecut/assets/forma_s04/` に `.forma` / `.glb` / `_preview.png` を格納（`colab_bundle_v4.py` の `S04_FORMA_ASSETS` としてコード ZIP へ自動梱包）。
- `s04_ceramic_mug.glb`（マグカップ）
- `s04_slide_rule.glb`（計算尺）
- `s04_drafting_compass.glb`（製図コンパス）
- `s04_brass_compass_case.glb`（真鍮方位磁針／ケース）
- `s04_brass_ruler.glb`（真鍮定規）
- `s04_drafting_pencil.glb`（製図鉛筆）

### 1-3. 次シーン Scene 5（Frame 19・20）極近素材の 4K PBR 先行準備
Scene 5 の極近アップに備え、従来 2K GLB を無改変保全しつつ Tripo Studio MCP で 4K BaseColor / ORM を生成し、[swap_glb_4k_textures.py](../../../../tools/previs_onecut/scripts/swap_glb_4k_textures.py) で画像 bufferView のみを差し替えた（全 3 体でジオメトリ・UV・法線・78 ボーンリグ・JSON `accessors/meshes/skins/nodes` のビット完全一致を検証済み）。

| モデル名（`tools/previs_onecut/assets/tripo_blender/`） | サイズ | SHA-256 | 解像度（BaseColor / ORM） | Tripo 生成履歴（Task → Model） | 同一性証明 |
| --- | ---: | --- | --- | --- | --- |
| `prop_f1_engine_bell_4k.glb` | 26,216,712 B | `4959139d97cd134bc90a5493829c7f9cb802e0d038bfa74397cf80d9589ded5b` | 4096×4096 / 4096×4096 | Texture `01a250db-e4cd-7acb-8ba1-98c998d09db9` → `01a250dd-810a-75e8-8058-0e8fb47f1b41`<br>PBR `01a250e9-f697-7657-bb01-d2397fdab907` → `01a250ea-c39b-7903-9105-0ef377dfaff9` | [f1_identity.json](s05_4k_prep/prop_f1_engine_bell_4k_identity.json) |
| `char_astronaut_apollo_female_4k.glb` | 26,033,900 B | `3eb8394931d237cc3a76cbc98e25e17fdb378a0d8cfc79be966204f03de2eea3` | 4096×4096 / 4096×4096 | Texture `01a250e9-f8b7-77a9-a612-08632dcc4fb4` → `01a250eb-792d-71b8-8920-801da98bf8d4`<br>PBR `01a250f6-6463-753d-bb15-1421914697dd` → `01a250f7-aabb-7bd5-b655-9788ca039c5d` | [female_identity.json](s05_4k_prep/char_astronaut_apollo_female_4k_identity.json) |
| `char_astronaut_apollo_male_4k.glb` | 24,027,308 B | `8b2b643c1fc9bbcbee2a7c1ee52d5f6d37d0d6e5432dc252e6583e7e8a2baccc` | 4096×4096 / 4096×4096 | Upscale `01a2513d-3c41-7c37-882c-8011a54acb9d` → `01a2513f-35b8-7059-aebf-27a62e808408`<br>PBR `01a25143-24e4-7691-8ff0-1d471dc931c0` → `01a25144-434e-79d1-b35a-8fcd72e2fe28` | [male_identity.json](s05_4k_prep/char_astronaut_apollo_male_4k_identity.json) |

※ Scene 5 着手時に Blender 上でのターンテーブル／ORM（Non-Color）レンダー確認を行う。

---

## 2. Scene 4 フル 3D 構築・演出構成（18.0 秒 / 432 コマ @ 24fps）

実装モジュール：[s04_workshop.py](../../../../tools/previs_onecut/v4/s04_workshop.py)（密閉木製書斎・4K 研究者 2-bone IK 4 ポーズ・Forma 小物）、[s04_launchpad.py](../../../../tools/previs_onecut/v4/s04_launchpad.py)（台座除去済み 110.54m サターンV・17 段赤色オープン鉄骨 LUT・20m コンクリート発射台と火炎溝・海岸砂丘と湾・VAB）、[s04_workshop_to_pad.py](../../../../tools/previs_onecut/v4/scenes/s04_workshop_to_pad.py)（連続ワンカメラ・光学ディゾルブ・マッチカット）。

- **冒頭シーム（`f=1` → `f=92` Frame 14）**: `Workshop_Root` を `MOON_AZIMUTH = 106°` へ整列し、カメラを `S03_CAM_LOC = (-25.3525, 16.5572, 250.4)`（三連窓の 0.36m 外側）から開始。`s03_moon_ocean.py` の満月・巻雲・Ocean Modifier（`time = 1.0 + 160/24` 継続）および Scene 3 コンポジター／露出（`+0.12`・`Moonlight_HaloBloom`・ASC CDL トーン一致）を引き継ぎつつ、三連窓を通して書斎内へ滑らかに後退。
- **書斎作図〜肩越し旋回〜真俯瞰（`f=92` → `f=172` F15 → `f=256` F16 → `f=328` F17）**: 12 時＝三連窓、9 時＝本棚（ロケット模型 3 機・革表紙書物）＆緑シェードのバンカーズランプ、3 時＝4K 研究者、中央＝サターンV 設計図の時計盤レイアウトを維持。2-bone IK で顎支え（F14）→作図（F15）→45°肩越し作図（F16）→両手退避（F17）を滑らかに補間。
- **設計図→実機サターンV マッチカット（`f=331` → `f=332..368` → `f=404` F18 → `f=432`）**: カメラ高さ `Z = 22.0m` の建築チルトシフト（`shift_x = -0.0615`, `shift_y = +0.18704`）により、海水平線を低い位置（`y ≈ 83%`）に抑えつつ、サターンV を垂直無歪みのまま **`axis_x_err_px = 0.01 / tip_err_px = 0.01 / bot_err_px = 0.01`（目標 ≤ 6px）** で設計図と重ね合わせ、カメラ固定の光学ディゾルブで実体化。

---

## 3. 720p × 12fps 確認用通し試写スペックと前後シーム実測

### 3-1. 試写動画スペック（[previs_verify.json](previs_verify.json)）
- **ファイル名**: `dear_mars_scene4_720p_12fps_previs.mp4`（クレジット焼き込みなしクリーン版）
- **ローカル保存先**: `.previs_colab_dist/worktrees/dear-mars-scene4/.previs_colab_dist/s04-previs/dear_mars_scene4_720p_12fps_previs.mp4`
- **解像度 / フレームレート / 尺**: `1280×720` / `12fps (12/1)` / **`18.000000s`** / **`216 frames`**
- **コーデック / サイズ / SHA-256**: `h264` (`yuv420p`, CRF 18, `+faststart`) / `5,784,640 bytes`（5.52 MiB） / `3b2dd6823f5adbdd5d66e9acb7c117d0b11aa8054a3c248318e3ae0db4a6629d`
- **固有フレーム数**: **216 / 216**（全フレーム SHA-256 固有・欠落/重複 0）
- **描画環境**: Google Colab Tesla T4 / Blender 4.5.17 LTS（Cycles OPTIX + GPU OIDN + AgX）
- **目視検品資料**: [絵コンテ上下比較](compare_s04_workshop_to_pad.jpg) ／ [16 コマコンタクトシート](previs_contact_sheet_16.jpg) ／ [肩越し旋回＆光学実体化ストリップ](orbit_and_materialize_strip.jpg) ／ [f317〜335 設計図シーム連番](f317_to_f335_blueprint_seam_strip.jpg) ／ [F17/F18 50% 重ね合わせ証明](matchcut_overlay_proof.jpg) ／ [S03 終端 vs S04 冒頭](compare_s03_end_vs_s04_start.jpg) ／ [MP4 直接抽出 4 コマ照合](mp4_extracted_verify_strip.jpg)

### 3-2. Scene 3 終端（`f=336`）→ Scene 4 冒頭（`f=001`）実測（[s03_to_s04_seam_metrics.json](s03_to_s04_seam_metrics.json)）

| 領域（1280×720） | Luma SSIM | PSNR | MAE | 平均輝度（S3 → S4 / 差） |
| --- | ---: | ---: | ---: | --- |
| 画面全体 | **0.958505** | 31.71 dB | 0.01417 | `0.1735 → 0.1721`（`-0.82%`） |
| 上半分（空＋満月） | **0.989094** | 39.04 dB | 0.00805 | `0.1366 → 0.1309`（`-4.19%`） |
| 満月枠（`x=40..60%, y=15..45%`） | **0.9882** | — | — | 位置・サイズ・ハロー一致 |
| 下半分（海面） | **0.927919** | 29.12 dB | 0.02029 | `0.2104 → 0.2133`（`+1.37%`） |

※ ユーザーへの事前開示事項：月光の道の付け根（地平線中央）に S04 側のみ小さな白い光だまりが残り、空領域の輝度差は `-4.19%`（赤チャンネル微差含む）。1080p × 24fps マスター描画前に `glint_light` と露出/色ずれをさらに詰めて解消する予定。

### 3-3. 設計図 3D→2D 切替（`f=331` → `f=332`）実測（[f331_to_f332_seam_metrics.json](f331_to_f332_seam_metrics.json)）
- **Luma SSIM**: **`0.979771`** / **PSNR**: **`29.18 dB`** / **平均輝度差**: **`-0.44%`**（`0.8528 → 0.8491`）
- **紙面平均 RGB**: `[0.9252, 0.8422, 0.7458]` → `[0.9186, 0.8384, 0.7503]`（位置・スケール・色調の段差ゼロを確認）

### 3-4. Scene 4 終端（`f=432`）→ Scene 5 引き継ぎ情報（[endpoint.json](endpoint.json)）
- `end_frame`: `432`、`transition_out`: `hard_cut`（Block A 連続ワンカメラ終端 → Block B 打ち上げマルチカット開始）
- `camera_location`: `[800.0, -262.5694, 22.0]`、`camera_lens_mm`: `36.0`、`camera_shift_x`: `-0.0615`、`camera_shift_y`: `0.187038`
- `match_cut`: `axis_x_err_px = 0.01`, `tip_err_px = 0.01`, `bot_err_px = 0.01`（`within_6px_target = true`）

---

## 4. Opus 5.5（`claude-opus-5-5`）独立レビュー履歴

全回次で `--model claude-opus-5-5 --restricted --strict-mcp-config --tools Read --permission-mode plan --no-session-persistence --output-format json` を実行し、`modelUsage: ["claude-opus-5-5"]` を照合済み。

| 回次 | 実行モデル | 総合判定 | 主な指摘と対処 |
| --- | --- | --- | --- |
| R1 | `claude-opus-5-5` | `REVISE`（ブロッカー 2 件：A・D） | A（S03→S04 露出 −21%・遠景発射台の地平線グリント・海面差）と D（`f=329→333` 設計図トーン跳び・`f=317..329` 確認要求・`f=351` 残留霞）を指摘。B/C/E は `CONDITIONAL PASS`、F/G は `PASS`。 |
| **R2（現行）** | **`claude-opus-5-5`** | **`CONDITIONAL PASS`（720p ユーザー提示承認）** | **D は完全解消で `PASS`**（`f=317..335` 連番・`f=331→332` SSIM 0.9798・`f=351` 霞解消）、**A はブロッカー解消で `CONDITIONAL PASS`**（全体 SSIM 0.9585・空 0.9891・発射台グリント消滅）、F/G は `PASS`（MP4 直接抽出 4 コマ照合・`char_von_braun_4k.glb` SHA-256 照合含む）。ユーザー提示時の明記条件 2 件（月光付け根の小さな光だまり／F18 朝焼けが途中段階であること）および 1080p マスター前持ち越し改善リスト（下記 §5）を確定。 |

---

## 5. ユーザー承認後の 1080p × 24fps マスター向け持ち越し改善候補（Opus 5.5 R2 整理）

ユーザー確認でのフィードバックと合わせて、1080p 本番前に優先度を決めて反映する：
1. **A（S03→S04 地平線光だまり・空 −4.19% 解消）**: `f=1..16` の `glint_light` と赤チャンネル微差をさらに調整し、24fps で S03 末尾 2 コマ＋S04 冒頭 2 コマを照合。
2. **E（F18 朝焼け強化＆実機質感）**: 太陽側からの暖色主光と長い影の強化、上空への朝焼けグラデーション拡大、サターンV S-IC 段の黒縦縞塗装、VAB スケール調整、後半ホールドの微小プッシュイン／雲流れ検討、画像エッジ検出ベースのマッチカット誤差再測定。
3. **B/C（人物寄り構図・質感の磨き）**: F14/F15 のわずかな寄り調整・顎下拳位置の微調整、F16 背後寄りの引きと髪／肌 SSS・冷たい月光リムの強化、F16 紙面ホットスポット緩和。
4. **D/F（24fps 細部照合）**: `f=332` 以降の暗部 B 値微調整、`f=332..335` 中間コマ確認、1080p 完成 MP4 での直接フレーム抽出＋固有性＋`ffprobe` 再検証。

---

## 6. 外部素材の出典・ライセンス・改変内容（クリーン版・クレジット集約用）

動画本体にクレジットは焼き込まず、OP 末尾またはゲーム内クレジット画面へ以下を集約する。

| 素材名 | 作者・提供元 | 原典 | ライセンス | 改変内容 |
| --- | --- | --- | --- | --- |
| CGI Moon Kit（`lroc_color_poles_4k.tif`, `ldem_4.tif`） | NASA SVS / LROC, LOLA | `https://svs.gsfc.nasa.gov/4720` | Public Domain (NASA) | Scene 3 と同一の正距円筒マッピング・露出・バンプ・光輪を継続使用。 |
| `char_von_braun_4k.glb` | Tripo Pro / Tripo Studio MCP | Tripo model `01a24b27-d651-7217-9727-e8a7a471ee5d` | Tripo 利用規約準拠 | Scene 3 で作成した 4K PBR 採用版をそのまま使用し、2-bone IK で書斎 4 ポーズをアニメーション。 |
| 書斎・ロケット既存 Tripo モデル（`prop_model_rocket_1/2/3_saturn_v`, `prop_bankers_lamp`, `prop_workshop_chair`, `prop_workshop_books`, `prop_holddown_clamp`） | Tripo Pro（Step 3 生成） | `tools/previs_onecut/assets/tripo/manifest.json` | Tripo 利用規約準拠 | サターンV 実機用は木製台座頂点（16,455 頂点）をトリムし実寸 110.54m へスケール。 |
| Scene 5 先行 4K PBR 3 体（`prop_f1_engine_bell_4k.glb`, `char_astronaut_apollo_female_4k.glb`, `char_astronaut_apollo_male_4k.glb`） | Tripo Pro / Tripo Studio MCP | 上記 §1-3 記載の Tripo model ID | Tripo 利用規約準拠 | 従来 2K GLB のジオメトリ・UV・法線・78 ボーンを無改変保持し 4K BaseColor/ORM のみ差し替え。 |
| 書斎小物 6 点（`tools/previs_onecut/assets/forma_s04/*.glb`） | 自作（Forma v0.4.2） | 本リポジトリ `tools/previs_onecut/assets/forma_s04/` | リポジトリ内制作物 | 水密検査（`--strict`）通過後に Blender PBR マテリアル付与。 |
| サターンV 設計図 2D（`tex_saturn_v_blueprint_clean.png`）・書斎建築・赤色 LUT・発射台・海岸岬 | 自作（Codex ImageGen / Blender プロシージャル） | 本リポジトリ `tools/previs_onecut/v4/s04_*.py` | リポジトリ内制作物 | — |

---

## 7. Colab 終了確認・実施／未実施の検証・成果物一覧

- **Colab GPU 終了確認**: `colab --auth=oauth2 stop -s dear-mars-s04` 実行後、`colab --auth=oauth2 sessions` で **`No active sessions found on server.`（アクティブ 0 件）** を確認済み。
- **実施済みの検証**:
  - `python3 tools/previs_onecut/v4/colab_bundle_v4.py code --scene s04_workshop_to_pad`（33 Python ファイル構文 OK・6 Forma GLB・25 テクスチャ確認、`previs_v4_code.zip` 62.34 MB 生成）
  - `previs_v4_code.zip` 内全 69 ファイルと作業ツリーの SHA-256 ビット完全一致確認（不一致 0）
  - `python3 tools/previs_onecut/v4/run_v4.py --mode dry_run` 通過（8 シーン・32 キーフレーム）
  - `dear_mars_scene4_720p_12fps_previs.mp4` の `ffprobe`・全 216 コマ SHA-256 固有性・`ffmpeg` 直接フレーム抽出 4 コマ照合
  - `claude-opus-5-5` 独立レビュー R1 → R2（`modelUsage: ["claude-opus-5-5"]` 確認済み、`CONDITIONAL PASS`）
  - Flutter アプリ領域（`lib/`, `test/`, `pubspec.yaml`, `assets/`）およびメインチェックアウトの未コミット変更が非変更であることを確認
- **未実施の検証・制約**:
  - `1080p × 24fps` マスター（`master_1080p`）描画はユーザー確認・承認前のため意図的に未実施。
  - Flutter アプリコードは非変更のため `bash tools/check.sh` および iOS/Android 実機検証は未実施。
  - Scene 5 用 4K PBR 3 体の Blender ターンテーブル目視検品は Scene 5 着手時に実施する。

### 主要成果物パス・サイズ・SHA-256

| 成果物 | パス（worktree 基点） | サイズ | SHA-256 |
| --- | --- | ---: | --- |
| Scene 4 試写動画（720p×12fps クリーン版） | `.previs_colab_dist/s04-previs/dear_mars_scene4_720p_12fps_previs.mp4` | 5,784,640 B | `3b2dd6823f5adbdd5d66e9acb7c117d0b11aa8054a3c248318e3ae0db4a6629d` |
| Scene 4 コード ZIP（全 69 ファイル照合済） | `.previs_colab_dist/previs_v4_code.zip` | 62,335,058 B | `91bdc3d181256955c2f12f0b61272f7c9abdbd275803fd6115cc3498de997b8b` |
| 研究者 4K PBR（Scene 3 承認版） | `tools/previs_onecut/assets/tripo_blender/char_von_braun_4k.glb` | 20,853,888 B | `4925f26b7bacda640a5f93bcc15ec5c00f5c78053a593a56c288fe484f6ce4c4` |
| Scene 5 先行 F-1 ベル 4K PBR | `tools/previs_onecut/assets/tripo_blender/prop_f1_engine_bell_4k.glb` | 26,216,712 B | `4959139d97cd134bc90a5493829c7f9cb802e0d038bfa74397cf80d9589ded5b` |
| Scene 5 先行 アポロ女性 4K PBR | `tools/previs_onecut/assets/tripo_blender/char_astronaut_apollo_female_4k.glb` | 26,033,900 B | `3eb8394931d237cc3a76cbc98e25e17fdb378a0d8cfc79be966204f03de2eea3` |
| Scene 5 先行 アポロ男性 4K PBR | `tools/previs_onecut/assets/tripo_blender/char_astronaut_apollo_male_4k.glb` | 24,027,308 B | `8b2b643c1fc9bbcbee2a7c1ee52d5f6d37d0d6e5432dc252e6583e7e8a2baccc` |
