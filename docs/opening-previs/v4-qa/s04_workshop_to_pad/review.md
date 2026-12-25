# Dear Mars OP Scene 4（`s04_workshop_to_pad`）検証記録

- **初回記録日** — 2026-12-08
- **対象シーン**: `s04_workshop_to_pad`（絵コンテ Frame 14〜18、全編 51.5〜69.5 秒、**18.0 秒・24fps 基準 432 コマ**・Block A 連続ワンカメラ終端）
- **作業ブランチ / worktree**: `codex/opening-scene4`（`.previs_colab_dist/worktrees/dear-mars-scene4`）
- **着手基点コミット**: `6b44ebf`（`origin/develop`）
- **最新の節** — [§15 Scene 4 マスターの制作](#15-scene-4-マスターの制作)。改版の静止画・再試写は [§14](#14-試写を受けたカメラと製図動作の修正qa_v40_6)。
- **現在ステータス（2026-12-11）** — `qa_v40_6` の再試写をユーザーが承認。1080p・24fps マスターが完成し、独立検証 PASS。Colab 停止済み。 [完成動画（Drive）](https://drive.google.com/file/d/1eF4XwE_jQJi-xPr9r1bjD2KeKiUpxivl/view?usp=drivesdk)

---

## 1. 4K PBR 研究者モデル引き継ぎ・Forma 造形小物・Scene 5 先行 4K PBR 準備

### 1-1. 研究者 4K PBR 採用モデル（`char_von_braun_4k.glb`）
- Scene 3 作業ツリー（`/Users/yakuran/.codex/worktrees/dear-mars-scene3/mars_terraforming/tools/previs_onecut/assets/tripo_blender/char_von_braun_4k.glb`）から本 worktree の `tools/previs_onecut/assets/tripo_blender/char_von_braun_4k.glb` へコピーし、[spec.py](../../../../tools/previs_onecut/v4/spec.py) および [run_scene_colab_cli.sh](../../../../tools/previs_onecut/v4/run_scene_colab_cli.sh) の読込先を `char_von_braun_4k.glb` へ切り替えた。
- **SHA-256 照合（[char_von_braun_4k_sha256.json](char_von_braun_4k_sha256.json)）**: `4925f26b7bacda640a5f93bcc15ec5c00f5c78053a593a56c288fe484f6ce4c4`（20,853,888 bytes、Scene 3 Opus 5.5 合格版とビット単位で完全一致）。

### 1-2. 書斎クローズアップ小物（Forma v0.4.2 厳密水密造形）
Frame 14〜16 で机上に寄りで映る計器・筆記具 6 点を Forma v0.4.2（`--strict`、`WT=ok NM=0`）でローカル造形し、`tools/previs_onecut/assets/forma_s04/` に `.forma` / `.glb` / `_preview.png` を格納（`colab_bundle_v4.py` の `S04_FORMA_ASSETS` としてコード ZIP へ自動梱包）。
- `s04_ceramic_mug.glb`（マグカップ）
- `s04_slide_rule.glb`（計算尺）
- `s04_drafting_compass.glb`（製図コンパス）…… `qa_v40_3` で Tripo の `prop_drafting_compass_4k.glb` に置き換えたため、`S04_FORMA_ASSETS` から外して Scene 4 では読み込まない（ファイルは残してある。§11-2 (4)）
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
| R1（旧 720p 試写） | `claude-opus-5-5` | `REVISE`（ブロッカー 2 件：A・D） | A（S03→S04 露出 −21%・遠景発射台の地平線グリント・海面差）と D（`f=329→333` 設計図トーン跳び・`f=317..329` 確認要求・`f=351` 残留霞）を指摘。B/C/E は `CONDITIONAL PASS`、F/G は `PASS`。 |
| R2（旧 720p 試写） | `claude-opus-5-5` | `CONDITIONAL PASS` | ユーザー提示後、人物のチープさ・手と机のめり込み・月視線・表情差・設計図の向き・F17→F18 遷移の 6 点で差し戻しとなり、**動画ではなく静止画レベルで絵コンテ比較しながら改善ループする方針**へ転換。 |
| Stills Pass 9 | `claude-opus-5-5` | `FAIL` | F17 俯瞰設計図と F17→F18 遷移の基本構造・手の 0.8–1.6mm 物理接地・F14 対 F15 表情差は高評価。髪色・肌白飛び・F15 左手の鉛筆被り・F18 Saturn V 塗装ズレを指摘。 |
| Stills Pass 11 | `claude-opus-5-5` | `FAIL` | 16,000 本ネイティブヘアーカーブ化・F17/F18 1:1 塗装一致は評価。親指膨らみ＆グリップ・耳孔黒穴・ツイード粗さ・F16 構図・F18 LUT/地形/斜め板を指摘。 |
| Stills Pass 13 | `claude-opus-5-5` | `FAIL` | 22,000 本ヘアーカーブ・ファイアフライクランプ・14.4m 重厚 LUT・`f=344` 繊維溶解・`f=358` ラベル消去を達成。F16 ロケット軸の傾き方向・F17 左端白片（計算尺先端）・F18 左湾白スラブ＆浮いた道路・F14 握り拳と視線角を指摘。 |
| Stills Pass 15 | `claude-opus-5-5` | `CONDITIONAL PASS` | 10 項目中 9 項目が `PASS` / `MINOR` へ到達（F17 完全ストレイゼロ `SSIM=0.9841`、耳孔黒穴解消、1.30 倍 Saturn V＋F-1/フィン露出、CU4 グリップ成立）。残る FAIL は F18（左湾の水色縞面・S-IC 黒帯途切れ「i」字）のみ。 |
| **Stills Pass 16（現行・40 spp）** | **`claude-opus-5-5`** | **`PASS`（FAIL 0 件・ユーザー提示承認）** | **全 10 項目で FAIL ゼロ（Item 3・7・10 `PASS`、残り 7 項目 `MINOR`）**。F18 の左湾ボートランプ楔を連続緑砂丘で完全解消、S-IC 黒縦帯をフィン付け根まで連続化、`f=351/358` の引き出し線残渣・発射台下黒塊を完全消去、`f=331→332` `SSIM=0.9841`・マッチカット誤差 `0.00px`。 |

---

## 4-2. 静止画全面改修 Pass 1〜16 の主要改善点と成果物（ユーザー確認用）

ユーザーから指摘された 6 点すべてに対し、Colab Tesla T4（Blender 4.5.17 LTS / Cycles OPTIX）で **16 回の静止画改善ループ**を実施し、全フレーム（F14〜F18）・極近接写 4 面（CU1〜CU4）・遷移 6 段階（`f=331/332/344/351/358/404`）を絵コンテ v4 と照合した：

1. **人物のリアリズム＆質感**: 22,000 本のネイティブ Blender 4.5 `CURVES` 銀髪混じりヘアー（`Principled Hair BSDF` DIRECT COLOR＋ファイアフライクランプ）、4 倍細密化したヘリンボーン・ツイードベスト、Random Walk SSS（0.48）＋微細毛穴＋耳孔の黒潰れ解消、深いアンティークエメラルドガラスのバンカーズランプ、目盛り＆赤カーソル線入り計算尺・炻器マグへ刷新。
2. **手・三指ペングリップ・机接地（めり込み／浮きゼロ）**: 双方向物理接地ソルバー（`minZ = 0.7845–0.7862m`、設計図面 `0.7835m`・机 `0.780m` に対し 1〜2mm 接地）＋親指スリム化＋54° 傾斜鉛筆三指グリップ（CU4 良好、CU3 も人差し指アーチ改善）。
3. **F14 月見上げポーズと握り拳**: 喉から離した 3 関節の握り拳を顎先下へ配置し、視線仰角 `+14.6°` で満月方向を見上げるポーズへ修正。
4. **F14 対 F15/F16 の表情コントラスト（`PASS`）**: `Expr_Dreaming_F14`（穏やかな夢想）から `Expr_Focused_Drafting`（眉間縦じわ＋額の集中じわ＋下向き集中）への明確な表情変化を実現。
5. **設計図の向き・F16 構図・F17 真俯瞰（`PASS`）**: 技師正面に正対配置し、F16 は 29mm 俯瞰対角構図（図面占有率約 60%・窓上端白ノイズ解消）、F17 は左端ストレイゼロ・文字表題欄 100% 鮮明（`SSIM=0.9841`）。
6. **F17→F18 有機遷移＆F18 ヒーロー品質**: `0.00px` マッチカット（実測 F17 塗装プロファイルに 1:1 一致する 1.30 倍径パラメトリック 110.54m Saturn V＋連続 S-IC 黒縦帯＋露出 F-1 ベル 5 基＆フィン 4 枚＋14.4m 重厚角断面赤 LUT＋連続緑砂丘＋遠景 VAB）。`f=344` 繊維紙溶解→`f=351/358` ロケット本体インク 1:1 モーフ（引き出し線残渣・発射台下黒塊ゼロ）。

- **Pass 16 ユーザー検品用静止画（本ディレクトリ保存）**:
  - [絵コンテ上下比較（F14〜F18）](compare_s04_workshop_to_pad.jpg)
  - [顔・目線・拳・手グリップ極近接写 4 面（CU1〜CU4）](board_closeups.jpg)
  - [F17→F18 光学実体化 6 段階ストリップ](board_transition.jpg)
  - 個別高解像度キーフレーム: [F14](kf_14_s04_workshop_to_pad.png) / [F15](kf_15_s04_workshop_to_pad.png) / [F16](kf_16_s04_workshop_to_pad.png) / [F17](kf_17_s04_workshop_to_pad.png) / [F18](kf_18_s04_workshop_to_pad.png)

### Opus 5.5 Pass 16 で明示された残課題（ユーザーへ透明報告・非ブロッキング）
Pass 16 は総合 **`PASS`** だが、以下 3 点は「完全解消には未到達（部分達成）」として正直に報告し、720p 試写へ進む前にさらに詰めるかマスター仕上げへ回すかをユーザー判断とする：
- **F14（CU1）の目元**: 上瞼開き＋キャッチライトは追加したが、CU1 解像度ではまだ細い線に見え「閉眼気味」に読める余地がある。
- **F16 表題欄・`STA 0.0`**: 大半のラベルは判読できるが、表題欄左端（`PROJECT:` / `VEHICLE`）が定規・右手と、また `STA 0.0` の `TA` が左手先とわずかに重なる。
- **CU3 鉛筆芯先**: 人差し指アーチは上がったが、定規縁と指先の陰で黒鉛芯の先端 100% までは見えておらず、軸色も F16 の黄軸＋ピンク消しゴムとの統一余地あり。

---

## 5. マスター仕上げ向け非ブロッキング改善候補（Opus 5.5 Pass 16 整理）

静止画承認後、720p 試写前または 1080p 本番前に優先度を決めて反映する：
1. **F18 遠景砂州・海岸線・下層雲・ウェザリング**: 左右遠景の平らな円盤状砂州を起伏ある湾曲海岸・湿った砂・白波ラインへ改修し、VAB 側陸地を地平線まで地続き化。下層雲にオレンジ逆光の縁を追加、コンクリート発射台の排気すす・雨だれを強化。
2. **F16 手・定規の微シフト＆ランプホットスポット緩和**: 右手・定規を右下へ 3〜4% ずらして `PROJECT: DEAR MARS` を全露出、左手先を `STA 0.0` から外す。左端机面のランプ反射ホットスポットを軽減。
3. **CU3 鉛筆の芯先露出＆塗装統一**: 芯先が定規の縁より手前に見える角度へ微調整し、黄色軸＋ピンク消しゴムを統一。
4. **F14（CU1）の開眼と虹彩・キャッチライト強化**: 頭の後傾をさらにわずかに戻し、CU1 で虹彩と光点がはっきり視認できるまで開眼。
5. **`f=344` の微細白ダッシュ消去**: S-IC 底面図付近・右ラベル付近の極小白い点（3D 照明柱頭ハイライトの透け）をマスク除去。
6. **肌シェーディング微調整**: 粘土感をさらに抑える肌色ムラ・SSS バランス調整。
7. **S03→S04 シーム（動画レンダリング時再確認）**: `f=1..16` の地平線月光付け根の光だまりと空輝度差を 720p 試写／1080p マスター時に再照合。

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
| 机の小物 5 点（`prop_drafting_compass_4k.glb`, `prop_set_squares_4k.glb`, `prop_protractor_4k.glb`, `prop_technical_pen_4k.glb`, `prop_ink_bottle_4k.glb`）。2026-12-10・小物班。**`qa_v40_3` で組み込み済み**（[§11-2 (4)](#4-机の小物-8-点の組み込み)） | Tripo Pro / Tripo Studio MCP（HD v3.5 の text-to-model） | Tripo の task / model ID は [制作資産](../../render-inputs.md#scene-4-で現在使用準備中の主な素材) の表 | Tripo 利用規約準拠 | meshopt 圧縮の書き出しを展開し、実寸化・接地・中心合わせ・テクスチャ名の整理。三角定規と分度器は厚みを実物相当まで潰した。 |
| 丸眼鏡（`prop_round_spectacles_4k.glb`）。同・`qa_v40_3` で組み込み済み | Sean Buckley（Poly Haven `round_spectacles`） | <https://polyhaven.com/a/round_spectacles> | CC0 1.0（<https://polyhaven.com/license>） | 煙色で黒く潰れるレンズを、無色透明（`KHR_materials_transmission`）に置き換えた。接地・中心合わせ。 |
| 虫眼鏡（`prop_magnifying_glass_4k.glb`）。同・`qa_v40_3` で組み込み済み | Nazar Borodavka（Poly Haven `magnifying_glass_01`） | <https://polyhaven.com/a/magnifying_glass_01> | CC0 1.0 | 机に寝かせて接地・中心合わせ。 |
| ペン立てと消しゴム（`prop_pencil_cup_2k.glb`）。同・`qa_v40_3` で組み込み済み | Mateusz Sadek（Poly Haven `stationery_supplies`、2K） | <https://polyhaven.com/a/stationery_supplies> | CC0 1.0 | カップ・ペン / 鉛筆 4 本・消しゴムだけを取り出して、ペンを傾けて挿す形に再構成した。 |
| サターンV 設計図 2D（`tex_saturn_v_blueprint_clean.png`）・書斎建築・赤色 LUT・発射台・海岸岬 | 自作（Codex ImageGen / Blender プロシージャル） | 本リポジトリ `tools/previs_onecut/v4/s04_*.py` | リポジトリ内制作物 | — |

---

## 7. Colab 終了確認・実施／未実施の検証・成果物一覧

- **Colab GPU 終了確認**: `colab --auth=oauth2 stop -s dear-mars-s04-stills` 実行後、`colab --auth=oauth2 sessions` で **`No active sessions found on server.`（アクティブ 0 件）** を確認済み。
- **実施済みの検証（Pass 16 最新）**:
  - `python3 tools/previs_onecut/v4/colab_bundle_v4.py code --scene s04_workshop_to_pad`（33 Python ファイル構文 OK・6 Forma GLB・25 テクスチャ確認、`previs_v4_code.zip` 62.36 MB・全 69 ファイル生成）
  - `s04_workshop.py` / `s04_launchpad.py` / `s04_workshop_to_pad.py` のディスクと `previs_v4_code.zip` 間の SHA-256 ビット完全一致確認（不一致 0）
  - `python3 tools/previs_onecut/v4/run_v4.py --scene s04_workshop_to_pad --mode dry_run` 通過（8 シーン・32 キーフレーム）
  - Pass 16 静止画 14 枚（40 spp・Colab Tesla T4 / Blender 4.5.17 LTS Cycles OPTIX）の目視検品、`f=331→332` SSIM `0.9841`、マッチカット誤差 `0.00px` 実測
  - `claude-opus-5-5` 独立厳格レビュー Pass 9 / 11 / 13 / 15 → **Pass 16 `PASS`**（`modelUsage: ["claude-opus-5-5"]` 確認済み、FAIL 0 件）
  - Flutter アプリ領域（`lib/`, `test/`, `pubspec.yaml`, `assets/`）およびメインチェックアウトの未コミット変更が非変更であることを確認
- **未実施の検証・制約**:
  - **Pass 16 コードでの `720p × 12fps` 通し試写動画および `1080p × 24fps` マスター描画は、ユーザーによる静止画確認・承認前のため意図的に未実施**（静止画承認後に 720p 試写→確認→1080p マスターの順で描画する）。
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

## 8. ユーザー 11 点指摘＆Civilization 6 OP リファレンス反映：4K 小物刷新＋MPFB2 人物抜本刷新（Pass 17〜33 → MPFB v1〜v4）

### 8-1. 4K Tripo 新規小物（v3.5-20261108 HD・展開済み）

書斎小物と F18 遠景の質感強化のため、以下 4 点を Tripo HD 4K PBR として新規生成・meshopt 展開し、`s04_workshop.py` / `s04_launchpad.py` へ組み込んだ（`tools/previs_onecut/assets/tripo_blender/`）。

| アセット | Tripo `model_id` | SHA-256 |
| --- | --- | --- |
| `prop_drafting_pencil_4k.glb` | `01a2545d-0e1e-7b5e-a874-b0e796dab875` | `d0768a0eee2cd7957157ad58fc203015678125278f44af05d287b7e77dc3d2b4` |
| `prop_shelf_books_row_4k.glb` | `01a2545e-aedd-7915-ab41-531e2ce81c24` | `6506b89ccbdabaf55570c1de867d20fb1439c658dba957c1d5e0493a5f` |
| `prop_vintage_mug_4k.glb` | `01a2545e-b91d-71c8-8631-cbc456647046` | `a5e50089c47d326c7c8d0b36b1847edb91eaa0730726ec9905f6ddbaf167b04d` |
| `prop_vab_complex_4k.glb` | `01a25461-3d50-74ab-9fe1-3f8cb85f1518` | `2349ad2b483f1a3efd446d291a3ab2ed72241ee1ce6f25d032b06178e4b74579` |

### 8-2. MPFB2（MakeHuman）＋CC0＋Geometry Nodes Hair への人物抜本刷新（v1 → v4 最終静止画）

- **背景**: Pass 32 の独立 `claude-opus-5-5` レビューで小物・海・VAB・鏡/反射・手首・マッチカットの 8 項目が `OK` に達した一方、ユーザーより「ズームすると人物モデルが Civilization 6 OP と比べてチープ」との指摘および 3 枚のリファレンス提示を受けた。Tripo 一体化メッシュ（`char_von_braun_4k.glb`）のトポロジー限界を越えるため、**MPFB 2.0.18（GPL-3.0 ツール）＋MakeHuman 公式 CC0 アセット**へ抜本刷新した（旧経路は `S04_CHARACTER=tripo` でロールバック可能に温存）。
- **オーケストレーション履歴**:
  1. **Claude Opus 5.5（設計＆PoC1〜6）**: Colab T4（Blender 4.5.17 LTS）上で MPFB 2.0.18・CC0 アセット・Curves ホスト GN 毛髪・163 ボーン IK の一気通貫を実証し、`.previs_colab_dist/civ6_char_plan.md` を作成。
  2. **Claude Sonnet 5.5（本実装・`qa_mpfb_v1`〜`v3`）**: `colab/bootstrap_mpfb.sh`, `v4/mpfb_env.py`, `v4/s04_character.py`, `v4/s04_character_qa.py` を実装し `s04_workshop.py` / `run_scene_colab_cli.sh` へ統合。手元（爪・うぶ毛・4K 鉛筆三指グリップ）・目元（まつ毛・まぶた・涙線）・屋内霧・DoF を実装。
  3. **Claude Opus 5.5（スポット仕上げ `qa_v4a`〜`v4d`）＋最終修正（`qa_mpfb_v4`）**: 刈り上げ・孤立もみあげを解消し 50 年代ロマンスグレー・ウェーブヘア（頭髪 97,024 本・ベイビーヘア 1,680 本・3D 眉 3,045 本・前腕/手の甲うぶ毛 122,608 本、計 **224,357 本**）と 50 代の額ジワ・彫りの深い顔・平たいネクタイ結び目を仕上げた。さらに `f_top` 水平カットによるベスト肩ストラップ断絶と後頭部髪ボリュームを修正し、`qa_mpfb_v4` 全 15 枚を Colab T4（Cycles OPTIX・キーフレーム 48 spp / CU1–5 128 spp + ACCURATE OIDN）でレンダリング・全画像目視検品済み。
- **最新成果物（`docs/opening-previs/v4-qa/s04_workshop_to_pad/` に反映済み）**:
  - 絵コンテ上下比較: `compare_s04_workshop_to_pad.jpg`
  - 6 面極近接写ボード（F14 顔/顎拳・F15 顔/手・F15 鉛筆三指・F16 手/うぶ毛/定規・F15 88mm 目/耳/生え際/ベスト・F18 VAB/海）: `board_closeups.jpg`
  - F17→F18 遷移 6 段階ボード: `board_transition.jpg`
  - 個別キーフレーム: `kf_14_s04_workshop_to_pad.png` 〜 `kf_18_s04_workshop_to_pad.png`
- **実測メトリクス（`qa_mpfb_v4`）**:
  - 人物ビルド時間: `24.1s`（シーン全体 `54.1s`）
  - 接地 `minZ_L / minZ_R`（紙面 `0.7835`）: F14 `1.1115 / 0.7845`、F15 `0.7847 / 0.7856`（+1.2〜2.1 mm）、F16 `0.7844 / 0.7848`（+0.9〜1.3 mm）
  - 手首屈曲角: F14 `L15.0° / R18.0°`、F15 `L3.1° / R16.0°`、F16 `L15.0° / R16.0°`、F17 `L17.0° / R17.0°`
  - 鉛筆仰角: F15 `51.8°`、F16 `51.3°`（三指グリップ・貫通 0）
  - F17→F18 マッチカット: `axis_x_err_px = 0.0`、`tip_err_px = 0.0`、`bot_err_px = 0.0`、`f331→f332 SSIM = 0.9812`
- **Colab GPU 終了確認**: `colab --auth=oauth2 stop -s dear-mars-s04-stills` → `colab --auth=oauth2 sessions` にて **`No active sessions found on server.`（アクティブ 0 件）** を確認済み。
- **実施／未実施の検証・制約**:
  - 実施済み: `py_compile`（36 本通過）、`colab_bundle_v4.py --scene s04_workshop_to_pad code`（62.41 MB・73 ファイル・6 Forma GLB・25 テクスチャ確認）、`qa_mpfb_v4` 全 15 枚レンダリングおよびオーケストレーターによる全枚目視監修、Colab GPU 停止確認。
  - 未実施:
    1. `qa_mpfb_v4` 単体に対する独立 `claude-opus-5-5` テキスト最終監査（Claude Code の 5 時間利用枠上限に 00:57 到達・03:20 リセットのため未実施。必要に応じリセット後に追補可能）。
    2. **`720p × 12fps` 通し試写動画および `1080p × 24fps` マスター描画**（ユーザーによる静止画承認前のため意図的に未実施）。
    3. `bash tools/check.sh` および iOS/Android 実機検証（Flutter アプリ `lib/`, `test/`, `pubspec.yaml`, `assets/` は非変更のため未実施）。
- **次の判断**: ユーザーに `qa_mpfb_v4` 静止画をご確認いただいた結果、絵コンテ人物像からの乖離により **MPFB2 案は不採用・Tripo 基準へ完全復帰** となった（§9 へ続く）。

---

## 9. Tripo 基準復帰＆ユーザー作成 `char_von_braun_v40`（FBX＋8K RGB＋4K PBR）統合＆窓外の夜海抜本刷新（`qa_v40_1`）

### 9-1. 経緯と確定前提
- MPFB2（`qa_mpfb_v4`）不採用を受け、人物は Tripo 基準へ復帰。**絵コンテ v4（F14〜F16）を人物像・パーツ・構図・夜海の絶対基準とし、Civilization 6 OP 3 枚は質感・色感・キアロスクーロ陰影の参考のみ**とする原則を徹底。
- 中間案として絵コンテ 4 面図から Tripo HD v3.5 で `char_von_braun_v35_4k.glb`（44.9 万三角・78 ボーン）を生成・Sonnet 5.5 実装→Opus 5.5 厳格レビュー（`FAIL`：肌のプラスチック感・見開き目・夜海の平坦さ・室内オレンジ単調さを指摘）→Pass 2/3 で改善したうえで、ユーザー自身が Tripo Studio で Blender 向けに再作成・リグ付与した **`char_von_braun_v40`（Google Drive `1ZUwUcHhsfcce2ugRGmSERkrG45wSk8lp`）** を受領・最優先統合した。

### 9-2. 採用人物アセット（`char_von_braun_v40`）
- 配置先: `tools/previs_onecut/assets/tripo_blender/char_von_braun_v40/`
  - `tripo_convert_fda613f5-835b-4ab1-be1c-37c1e6397c1e.fbx`（1.8 MB、27,297 頂点 / 28,220 面、65 ボーン、SHA-256 `6abaa6385fec4377d93622713c288c3a957b3c79c94350a830a52313fd5c8075`）
  - `.fbm/` テクスチャ 4 枚: 8K RGB (`8192×8192`, `922e3d63...`)、4K Normal (`4096×4096`, `03182be6...`)、4K Roughness (`973efd4e...`)、4K Metallic (`76a1a319...`)
- 専用モジュール `tools/previs_onecut/v4/s04_von_braun_v40.py` を新設し、`S04_CHARACTER=v40` を既定（`tripo` / `mpfb` へ切替可能）とした。8K RGB・4K Normal/Roughness/Metallic を潰さず活かし、肌領域への Random Walk SSS・微細毛穴・角膜クリアフィルム（255 ポリゴン）・腕上げ時の微小ベスト縁フェード（22 ポリゴン）を実装。

### 9-3. 窓外の夜の海（F14 / F15）抜本刷新・本棚整理
- Scene 3 終端シーム（`f=1..16`）を壊さず `f=16..72` で切り替わる Scene 4 書斎窓専用の夜海へ刷新し、絵コンテ通りの **深い濃紺の海面＋水平方向の繊細な横波さざ波＋砕けてきらめく銀白色の月光の道** を実現（好評の F18 大西洋は一切変更せず維持）。
- 本棚上段（ロケット模型 3 基の背後）への本の干渉を解消し、下段の革装本列・マホガニー机・キアロスクーロ照明を整えた。

### 9-4. 実測メトリクス（`qa_v40_1`・Colab T4 / Blender 4.5.17 LTS OPTIX）
- ビルド時間: **18.8 秒**（全 15 枚レンダ合計約 10 分）
- 手首屈曲角（全フレーム ≤ 15.4°）: F14 `L14.6° / R14.1°`、F15 `L1.3° / R14.6°`、F16 `L14.6° / R13.0°`、F17 `L15.4° / R14.7°`
- 手の接地 `minZ_L / minZ_R`（机面 `0.780` / 紙面 `0.7835`）: F14 `1.1258 / 0.7843`、F15 `0.7842 / 0.7839`、F16 `0.7837 / 0.7837`
- 鉛筆仰角（三指グリップ・貫通 0）: F15 `51.5°`、F16 `51.9°`
- F17→F18 マッチカット: `axis_x_err_px = 0.0`、`tip_err_px = 0.0`、`bot_err_px = 0.0`、`f331→f332 SSIM = 0.9809`
- **Colab GPU 終了確認**: `colab --auth=oauth2 stop -s dear-mars-s04-stills` → `colab --auth=oauth2 sessions` で **`No active sessions found on server.`（アクティブ 0 件）** を確認済み。

### 9-5. 実施／未実施の検証・次の判断
- **実施済み**: `py_compile`（全 43 本通過）、`colab_bundle_v4.py --scene s04_workshop_to_pad code`（62.46 MB）、`run_v4.py --scene s04_workshop_to_pad --mode dry_run` 通過、`qa_v40_1` 全 15 枚レンダリング・オーケストレーター（Neon）による全枚目視監修、Colab GPU 停止確認、Flutter 領域および親リポジトリ未コミット変更の非変更確認。
- **未実施**:
  1. `qa_v40_1` に対する独立 **`claude-opus-5-5`（`effort=max`）レビュー**（Sonnet 5.5 max の仕上げ完了直後に Claude Code の 5 時間枠上限・17:00 リセットに達したため未実施。17:00 以降に実施可能）。
  2. **`720p × 12fps` 通し試写動画および `1080p × 24fps` マスター動画**（ユーザーによる静止画確認・承認前のため未描画）。
  3. `bash tools/check.sh` および実機検証（Flutter アプリ非変更のため未実施）。
- **次の判断**: ユーザーに `qa_v40_1` 静止画一式をご確認いただき、17:00 以降の `claude-opus-5-5`（`effort=max`）独立レビュー＆細部仕上げ（例：銀髪ウェーブのさらなる毛束感・もみあげ境界の微調整など希望点があれば）を経て `720p × 12fps` 試写動画へ進むか判断する。


---

## 10. 人物・カメラ残作業 1〜5 の実装（`qa_v40_2`・全 15 枚＋補助ボード・統括の目視確認待ち）

### 10-1. 位置づけ・前提
- **担当**: 実装は Claude Sonnet 5.5（人物・カメラ班）、監修は統括（Opus 5.5）。**独立 Opus 5.5 レビューは、ユーザー方針（2026-12-10）で省略**し、統括が静止画を目視してユーザーへ返す。
- **作業ブランチ / 基点**: `claude/opening-scene4-v40-2` / `deca40a`。統括が途中版を `76bfff1`、残作業 1〜4 の静止画を `d44c430` として push 済み。残作業 5（10-10）の差分と `qa_v40_2/` の再描画は未コミット。
- **対象**: [再開ガイド](../../scene4_handoff.md) の残作業 1〜5。1〜4（F14 の頬杖とカメラ、もみあげと髪の境界、毛束感、表情とまばたき）は 10-2〜10-4、**5（Tripo 鉛筆 v3・赤い発射塔 v2 open の組み込み）は 10-10**。F15 / F16 の鉛筆は v3、F18 の発射塔は v2 open に替わった。
- **出力先**: [`qa_v40_2/`](qa_v40_2/)。ルート直下の `qa_v40_1` の画像・JSON は上書きしていない。`qa_v40_2/` は残作業 5 の組み込み後に全 15 枚・ボード・JSON を描き直して上書きした（残作業 1〜4 だけの段階の画像は Git の `d44c430`）。
- **描画条件**: Colab L4、Blender 4.5.17 LTS、Cycles OPTIX + OIDN、AgX、`1280×720`・96 spp（CU6 のみ `1920×1080` から切り出し、まばたき連番のみ `960×540`・48 spp）、`S04_CHARACTER=v40`。1 枚あたりの描画は約 15〜23 秒。**動画は描画していない**。月光の道の光量が 2 状態でプロセスごとに変わるため、最初の `f=1` の静止画で確認して「暗い」プロセスを捨てる（`S04_QA_REQUIRE_GLINT=0.47`、10-10）。
- **再現手順**: `bash tools/previs_onecut/v4/run_s04_stills_colab.sh setup L4` → `render <run名>`（Blender 側は `s04_stills_qa.py`）→ ローカルで `python3 tools/previs_onecut/v4/s04_stills_boards.py --render-dir <run> --out-dir docs/opening-previs/v4-qa/s04_workshop_to_pad/qa_v40_2` → `stop`。
- **個別に外す環境変数（A/B 比較用）**: 新しい処理はすべて既定で有効。`S04_V40_PROMOTE_PALE=0`（淡色ポリゴンの昇格）、`S04_V40_PALE_FIX=0`（淡色補正）、`S04_V40_SOFT_EDGE=0`（ソフトな縁）、`S04_V40_HAIR_STRANDS=0`（毛束）、`S04_V40_HAIR_ANISO=0`（異方性スペキュラ）、`S04_V40_FACE_ANIM=0`（表情・まばたき）、`S04_V40_F14_DZ=0`（F14 の骨盤沈み）。Colab では `S04_ENV` に空白区切りで渡す。残作業 5 用に `S04_LUT=procedural`（旧手続き型の赤い塔）、`S04_PAD_LIGHT_LINK=1`（パッド太陽を非表示のパッドへリンク）がある。診断用は `S04_QA_DEBUG` / `S04_QA_STATE_DUMP` / `S04_QA_EXPERIMENT` / `S04_QA_REQUIRE_GLINT`（10-10）。

### 10-2. 修正ごとの処理と理由

#### (1) F14 の頬杖とカメラワーク（ポーズ主体＋最小限のカメラ補正）
- **原因**: `qa_v40_1` の F14 は拳が宙に浮き、肘が机から離れていた。F14 は窓・月・海と机の図面を同時に収める引きの構図で、前腕から机までが画面に入るため、寄りやクロップでは逃げられない。
- **選択と理由**: 構図だけで肘を隠す案（寄り・クロップ・アングル変更）は、絵コンテ Frame 14 の引きの構図と、Scene 3 からの後退（`f=1..16` のレール）の落ち着いたテンポを崩す。そこで**ポーズで肘を机につける**ことを主とし、カメラは必要最小限の補正にとどめた。顎を拳に載せる頬杖は、肘が机にあれば頭の位置が「肘が浮いたポーズ」より約 12 cm 低く決まる。つまり頭の高さまで含めてポーズ側で直さないと自然にならない。
  - 骨盤を `-0.085 m` 下げ（root の z キー）、脊柱を前傾 Spine00 / 01 / 02 = `10° / 14° / 12°`、肘の極ベクトルを Workshop ローカル `(0.39, 0.41, 0.68)` に置いて IK を解き直した（`s04_workshop.py` の `F14_POSE`。環境変数 `S04_F14_POSE` / `S04_V40_F14_DZ` で調整可）。F15 / F16 のポーズはこの値を読まない。
  - 頭が下がった分の窓・月・海の収まりは、`f=16` 以降だけ約 3° カメラを書棚側へ振り直して戻す（`scenes/s04_workshop_to_pad.py` の `F14_AIM_SHIFT=(-0.13, 0, 0)`、`f=16..92` を smoothstep で補間。**`f<=16` は正確に 0 なので Scene 3 からの接続レールは不変**）。
- **結果（`f=92`）**: 肘メッシュの最下点が机面から `+1.5 mm`（接地）。手首屈曲 L `14.6°` / R `13.3°`。顎が拳に載り、前腕が机へ降りる線が [kf_14](qa_v40_2/kf_14_s04_workshop_to_pad.png) で読める。補足の [EX1（f=40）](qa_v40_2/ex1_f040_f14_camera_retreat_after_f16.png) と [EX2（f=80）](qa_v40_2/ex2_f080_f14_camera_prearrival.png) で、f=16 以降の後退と到着直前を確認できる。
- **F14 → F15 の移動中**: 腕を机上で滑らせるため、肘メッシュが `f=120〜160` に机面を最大 `6.7 mm` 下回る（`f=120` は `-2.1 mm`、`f=140 / 160` は `-6.7 mm`、`f=172` は `+0.5 mm`）。袖の布で隠れる量で、`f=140` の静止画（`final1/f140.png`、Git 管理外）にも目に見える貫通はない。

#### (2) 髪と肌の硬い境界・もみあげ
- **原因**: ① 8K アルベドの髪の UV 島に、生え際の肌色（淡色）ピクセルが混ざっている。② 髪に隣接する頭部ポリゴンのうち淡色のもの（耳の前後の「葉」状の部分）が肌クラスに分類され、髪と肌の境が色の段差になっていた（`qa_v40_1` の `kf_15` で耳の後ろに見える明るい肌色のパッチ）。
- **処理**（`s04_von_braun_v40.py`）:
  1. 髪と肌の分類が変わる境界だけ、補正したソフトなアルベドに混ぜる（`S04_V40_SOFT_EDGE`・`S04_V40_SOFT_SIGMA`）。
  2. 頂点属性 `S04_HairDepth`（メッシュ上の生え際からの距離）で髪の縁を肌色へフェード（`S04_V40_EDGE_FADE=0.80`）。
  3. 淡色の外れ値を補正する画像 `S04_HairTone`（`S04_V40_PALE_FIX`）。
  4. 髪に隣接する淡色の頭部ポリゴン 79 面（`z > 0.86` かつ全コーナーが Head ウェイト）を髪クラスへ昇格（`S04_V40_PROMOTE_PALE`）。昇格の検証は `S04_V40_DEBUG_MASKS=1|2` のマスク描画で行った。
- **結果**: `kf_15` の耳後ろの肌色パッチが消え、[CU1](qa_v40_2/cu1_f092_f14_profile_hairline_sideburn_gaze.png) / [CU2](qa_v40_2/cu2_f172_f15_brow_eyes_hairline_sideburn.png) の生え際ともみあげが髪色でつながって見える。
- **残差（4 倍に拡大した場合）**: もみあげ先端と耳後ろに、ジオメトリの小さな段差と肌色の細い縁が残る。CU1 では耳の後ろの肌クラスの細い帯が窓の青い光を拾い、冷たい縦のハイライトになる。いずれもテクスチャだけでは消せない領域で、さらに詰めるならメッシュ側（境界帯の頂点スムージングまたはヘアカード）が必要。

#### (3) 毛束感（波打つシルエットは維持・トゲなし）
- **方針**: ジオメトリには触れず（頂点数 `27,297` のまま）、毛束はシェーダーだけで出す。外へ突き出る束は構造上出ない。
- **実装**: 8K アルベドから、毛筋（高域）・束（ロック）・方向のコヒーレンスのマップを事前に焼く（FFT ガウシアンと構造テンソル、髪の UV 島のみ `6056×7634 px`）。
  - 凹凸: 毛筋を `3.0`、束を `1.3` の重みで bump の高さに加える（`S04_V40_HAIR_STRANDS`・`S04_V40_HAIR_AMOUNT`）。
  - 色と粗さ: 束ごとに色と粗さを変調。
  - 異方性スペキュラ: UV の接線フレーム × 手描き方向属性 `S04_UVHand` で、毛筋に沿った細長いハイライト（`S04_V40_HAIR_ANISO`）。
- **結果**: `qa_v40_1` の粘土のようになめらかな塊から、波の中に束が読める質感へ。F14 の側面（CU1）、F15（CU2・[kf_15](qa_v40_2/kf_15_s04_workshop_to_pad.png)）、F16 の頭頂（[kf_16](qa_v40_2/kf_16_s04_workshop_to_pad.png)）で確認した。**残差**: 88 mm の [CU5](qa_v40_2/cu5_f172_f15_eye_iris_skin_hairline_88mm.png) では凹凸がやや彫り込んだように見える。

#### (4) 表情とまばたき（フレーム番号から決定的に生成）
- **制約**: FBX にはシェイプキーも顔ボーンもなく（65 ボーンは身体のみ）、目はアルベドに描かれている。
- **実装**: 同じフレーム別カーブ（`v40_face_curves`。`f14 / f15 / f16 / f17` はシーン定義から導出）で 2 層を駆動する。
  1. シェーダー層: 描き込みの目の視線移動（開口の縁でゼロに戻るワープ）と、上まぶたのカバー（まつ毛の線つき）。値ノード `lid` / `gaze_x` / `gaze_y` をフレームごとにキーし、角膜フィルムは `lid` に追従。
  2. ジオメトリ層: シェイプキー `Expr_Blink`（上まぶた `1.4 mm`）と `Expr_Focus`（眉 `1.1 mm`）を UV 上のガウス場で作成。
- **タイミング**（24 fps、時刻は `(f-1)/24`）:

| 区間 | フレーム（時刻） | 内容 |
| --- | --- | --- |
| まばたき 1 | `70〜79`（2.88 秒） | `f14 - 22`。カメラが顔を見分けられる距離まで引いたところ |
| F14 思索 | `92`（3.79 秒） | 描かれた伏し目のまま、わずかに窓側・上向きの視線 |
| まばたき 2 | `112〜121`（4.63 秒） | `f14 + 20`。視線を図面へ落とす直前 |
| 視線移動 | `118〜130`（4.88〜5.38 秒） | 窓から図面へ。頭と首は `f=100..172` のポーズキーで追従 |
| 製図への集中 | `100〜164`（4.13〜6.79 秒） | 下まぶたの落ち（最大 `0.18`）と眉の集中（`Expr_Focus`）が漸増 |
| まばたき 3〜5 | `198` / `262` / `304`（8.21 / 10.88 / 12.63 秒） | `f15 + 26` / `f16 + 6` / `f17 - 24`。キーフレーム `92 / 172 / 256 / 328 / 404` とは重ならない |

- **結果**: まばたきは 10 コマ（約 0.4 秒、閉じる 3 コマ・開く 5 コマ）で、まぶたの値は `0.00 → 0.30 → 0.72 → 1.00 → 1.00 → 0.78 → 0.50 → 0.25 → 0.07 → 0.00`。[連番ストリップ](qa_v40_2/board_blink_strip.jpg)（`f=111..120`）で閉じて開く流れを確認。[EX3](qa_v40_2/ex3_f114_blink_in_progress.png)・[EX4](qa_v40_2/ex4_f124_gaze_shift_f14_to_f15.png) では目を見開かず、元の伏し目の印象を保っている。
- **途中の不具合と対処**: 視線移動で黒目を剛体的に動かすと眼の周りに白い弧が出たため、ワープを開口の縁でゼロへ減衰させる形に変更し、顔寄りのカメラを `0.64 m` に引いた。

### 10-3. Scene 3 終端 → Scene 4 冒頭シームの再計測と修復
- **再計測**: 基点 `deca40a` のコードで `f=1` を描き直し、Scene 3 の最終フレーム（`f=336`）と比べると全体 SSIM は **`0.821454`** だった。§3-2 とルート直下 `s03_to_s04_seam_metrics.json` の記録値 `0.958505` は、その後のコード変更で再現しない古い値。
- **原因**: ① `f=1` から S04 側の太く明るい筋雲（F14 の窓外用）が出ており、Scene 3 の実際の最終フレームの淡い筋雲と食い違う。② 月光の道のグリント光量が `f<=16` で `1.56` と、Scene 3 終端の `1.82` より暗い。
- **処理**: 同じノイズ場に Scene 3 終端 look と S04 look の 2 種類の筋雲を作り、キー付きの `S04_Cirrus_Blend`（`f<=16 → 0`、`f>=72 → 1`）で補間した。筋雲の位置は動かず、強さだけが `f=16..72` で S04 本来の look へ移る。**`f>=72` の空は従来と同一**。グリント光量は `f<=16` を `1.82`（Scene 3 終端値）、`f=72` で `7.5` に遷移させた。
- **測定法**: `qa_v40_1` の記録値を 6 桁まで再現できるよう較正した方式（Rec.709 輝度・sRGB 符号化値・Scene 3 の 1080p 最終フレームを `1280×720` へ LANCZOS・SSIM は一様 11×11・対称境界・母分散・`C1=0.01²`、`C2=0.03²`。`s04_stills_boards.py` の冒頭に記載）。
- **結果**: [比較ボード](qa_v40_2/compare_s03_end_vs_s04_start.jpg)・[JSON](qa_v40_2/s03_to_s04_seam_metrics.json) のとおり。残る差は地平線の月光の道の付け根のグレアと、月面・波頭の微細な位相差。

| 領域（1280×720） | Luma SSIM（基点 → 今回） | PSNR | 平均輝度（S3 → S4 / 差） |
| --- | ---: | ---: | --- |
| 画面全体 | `0.821454` → **`0.972236`** | 34.38 dB | `0.1735 → 0.1697`（`-2.21%`） |
| 上半分（空＋満月） | — → **`0.989482`** | 39.07 dB | `0.1366 → 0.1309`（`-4.19%`） |
| 下半分（海面） | — → **`0.954991`** | 32.18 dB | `0.2104 → 0.2084`（`-0.92%`） |
| 満月枠（`x=40..60%, y=15..45%`） | — → **`0.98928`** | 34.20 dB | `0.3213 → 0.3250`（`+1.16%`） |

- `S04 f=016` と Scene 3 最終フレームの比較（`0.945`）は、カメラが同じでも波が進むため、シームの指標ではない。
- 上の値は月光の道が「明るい」状態（Scene 3 の見た目）のプロセスの `f=1`。「暗い」状態では同じコードで平均輝度差 `-6.71%`、SSIM `0.9749` になる（10-10）。

### 10-4. 実測値（[qa_metrics.json](qa_v40_2/qa_metrics.json)）
- **手首屈曲角 L / R**: F14 `14.6° / 13.3°`、F15 `1.3° / 14.6°`、F16 `14.6° / 13.0°`、F17 `15.4° / 14.7°`（全フレーム `<= 15.4°`）。
- **手の最下点の高さ L / R**（机面 `0.780`・紙面 `0.7835`）: F14 `1.0022 / 0.7858`（`qa_v40_1` は `1.1258 / 0.7843`。左手＝顎の下の拳が `12.4 cm` 下がった）、F15 `0.7842 / 0.7839`、F16 `0.7837 / 0.7837`（紙面から `+0.2〜0.7 mm`、`qa_v40_1` と同値）、F17 `0.8599 / 0.8538`（体を引いて手を浮かせる）。
- **鉛筆仰角**: F15 `51.5°`、F16 `51.9°`（原点の高さはいずれも `0.7837`）。鉛筆 v3 に替えても、ポーズ・手首屈曲・接地の数値は上のとおり不変（10-10）。
- **F14 の肘**: 肘メッシュ最下点が机面から `+1.5 mm`（接地）、頭位置は Workshop ローカル `(0.440, 0.498, 1.142)`。
- **F17 → F18 マッチカット**: `axis_x_err_px = 0.0`、`tip_err_px = 0.0`、`bot_err_px = 0.0`、`f=331 → f=332` の SSIM は **`0.981367`**（`>= 0.98`、[JSON](qa_v40_2/f331_to_f332_seam_metrics.json)。発射塔の差し替え後も不変）。
- **机との干渉（参考）**: 天板スラブ内に入る頂点が F14 `191`、F15 `138`、F16 `140`（F17 は `0`）あり、最大で机面の `5.4〜5.6 cm` 下（Workshop ローカル `(0.50, 0.49, 0.724)` 付近）。F15 は基点と同一ポーズでも `5.4 cm` で、F14（`5.6 cm`）と差がなく、腰・大腿部が天板の下に入っている位置と見られ、静止画では見えない。基点との定量比較は未実施。

### 10-5. 成果物（15 枚と補助ボード）
`qa_v40_2/` 直下。画像の元（35 枚の生描画）は `.previs_colab_dist/s04-stills/final4b/`（Git 管理外）。

| 画像 | フレーム（時刻） | 目的 |
| --- | --- | --- |
| [kf_14](qa_v40_2/kf_14_s04_workshop_to_pad.png) | `92`（3.79 秒） | F14 到着：窓の引きの構図、肘と拳のフレーミング |
| [kf_15](qa_v40_2/kf_15_s04_workshop_to_pad.png) | `172`（7.13 秒） | F15 製図：髪・顔・手の中寄り |
| [kf_16](qa_v40_2/kf_16_s04_workshop_to_pad.png) | `256`（10.63 秒） | F16 肩越しの旋回：頭頂の髪・手・設計図 |
| [kf_17](qa_v40_2/kf_17_s04_workshop_to_pad.png) | `328`（13.63 秒） | F17 真俯瞰の設計図 |
| [kf_18](qa_v40_2/kf_18_s04_workshop_to_pad.png) | `404`（16.79 秒） | F18 日の出の発射台（発射塔 v2 open） |
| [CU1](qa_v40_2/cu1_f092_f14_profile_hairline_sideburn_gaze.png) | `92` | F14 横顔：もみあげ・髪と肌の境・視線・頬杖 |
| [CU2](qa_v40_2/cu2_f172_f15_brow_eyes_hairline_sideburn.png) | `172` | F15 眉・目・生え際・もみあげ（前左から） |
| [CU3](qa_v40_2/cu3_f172_f15_pencil_grip_desk_contact.png) | `172` | F15 鉛筆（v3）の三指グリップと机面接地 |
| [CU4](qa_v40_2/cu4_f256_f16_hands_ruler_blueprint_ink.png) | `256` | F16 手・定規・設計図のインク・鉛筆（v3）の消しゴム側 |
| [CU5](qa_v40_2/cu5_f172_f15_eye_iris_skin_hairline_88mm.png) | `172` | F15 目・虹彩・肌・生え際（88 mm） |
| [CU6](qa_v40_2/cu6_f404_f18_coast_dunes_vab_ocean_crop.png) | `404` | F18 海岸の砂丘・VAB・海（1080p から切り出し） |
| [EX1](qa_v40_2/ex1_f040_f14_camera_retreat_after_f16.png) | `40`（1.63 秒） | F14 のカメラ：`f=16` 以降の後退 |
| [EX2](qa_v40_2/ex2_f080_f14_camera_prearrival.png) | `80`（3.29 秒） | F14 のカメラ：到着直前 |
| [EX3](qa_v40_2/ex3_f114_blink_in_progress.png) | `114`（4.71 秒） | まばたきの途中（まぶた `0.72`） |
| [EX4](qa_v40_2/ex4_f124_gaze_shift_f14_to_f15.png) | `124`（5.13 秒） | F14 → F15 の視線移動の途中 |

- **ボード**: [絵コンテ上下比較](qa_v40_2/compare_s04_workshop_to_pad.jpg)（`3200×772`）／ [近接写 6 面](qa_v40_2/board_closeups.jpg)（`1280×1080`）／ [EX1〜4](qa_v40_2/board_extras.jpg) ／ [まばたき連番 `f=111..120`](qa_v40_2/board_blink_strip.jpg) ／ [F17 → F18 遷移](qa_v40_2/board_transition.jpg)（`1920×720`、`f=332` に SSIM 表示）／ [Scene 3 終端 vs Scene 4 冒頭](qa_v40_2/compare_s03_end_vs_s04_start.jpg)（`1920×360`）。
- **JSON**: [qa_metrics.json](qa_v40_2/qa_metrics.json) ／ [qa_manifest.json](qa_v40_2/qa_manifest.json) ／ [s03_to_s04_seam_metrics.json](qa_v40_2/s03_to_s04_seam_metrics.json) ／ [f331_to_f332_seam_metrics.json](qa_v40_2/f331_to_f332_seam_metrics.json)。

### 10-6. 自己評価（絵コンテ v4 との照合・静止画のみ）

| 項目 | 判定 | 根拠・注意 |
| --- | --- | --- |
| (1) F14 の頬杖・カメラ | OK | 肘が机に接し、顎が拳に載る。窓・月・海の構図は絵コンテ Frame 14 と一致。Scene 3 接続レール（`f<=16`）不変 |
| (2) もみあげ・髪と肌の境 | OK（残差あり） | 耳後ろの肌色パッチが消え、生え際がつながる。拡大でもみあげ先端と耳後ろに段差・細い縁が残る |
| (3) 毛束感 | OK（レビュー要） | 束が読め、シルエット・トゲなし。CU5（88 mm）はやや彫り込み気味 |
| (4) 表情・まばたき | OK（静止画のみ） | 見開きなし、伏し目を維持。動きとしてのテンポは動画確認が必要 |
| Scene 3 → 4 シーム | OK（状態依存） | SSIM `0.972236`（基点 `0.821454`）。月光の道が「明るい」プロセスのとき。「暗い」と `0.9749` / 輝度差 `-6.71%`（10-10） |
| (5) 鉛筆 v3・発射塔 v2 open | OK | 鉛筆は軸径 8.0 mm・刻印と突起なし・把持と接地は不変。塔は全高 120.0 m、アーム 3 本が絵コンテ比（`0.369 / 0.553 / 0.741`）どおりロケット側へ張り出す |
| F17 → F18 | OK | `0.0 px`、SSIM `0.981367` |

### 10-7. 未解決・制約
1. **残作業 5（鉛筆 v3・発射塔 v2 open）は組み込み済み**（10-10）。ただし **Scene 3 → 4 のハンドオーバーの月光の道（`f<=72` のグリント）の明るさが、プロセスごとに 2 状態（`6/7` 倍）で変わる**。原因は未特定で、静止画は確認付きの繰り返しで Scene 3 に合う「明るい」状態を選んだ。動画の描画前に対処を決める必要がある（10-10）。
2. 髪の拡大時の残差（もみあげ先端・耳後ろの細い縁と冷たい縦のハイライト、CU5 の彫り込み感）。メッシュ側の対処を採る場合は事前に相談する。
3. 耳の白い点状ハイライト（`CU2`・`kf_15`）。`qa_v40_1` の `kf_15` にも同じものが出ており、今回の変更で生じたものではない。肌マテリアルの鏡面反射（耳の薄い部分）が原因とみられ、未対処。
4. 机との干渉（参考値）と、F14 → F15 の腕の移動中に肘が `6.7 mm` 沈む件は、静止画では見えない範囲。動画の確認時に見る。
5. ルート直下の `endpoint.json`（`camera_location` の z `22.0`、`camera_shift_y` `0.187038`）は Pass 16 時点の古い値で、現行の終端カメラ（z `39.0`、shift `[-0.0615, 0.1216]`）は [qa_metrics.json](qa_v40_2/qa_metrics.json) の `endpoint` にある。Scene 5 引き継ぎ時に更新が必要。
6. Colab の接続が不安定で、描画待ちの websocket が `Connection was lost.` で止まることがあった（ドライバーに監視と再試行を追加）。別のエージェントの `drivemount` プロセスが並走していたが、触れていない。

### 10-8. 実施／未実施の検証
- **実施**: `python3 -m py_compile`（`tools/previs_onecut/v4` の全ファイル）と `bash -n`（Colab 用シェル 2 本）、`python3 tools/previs_onecut/v4/run_v4.py --scene s04_workshop_to_pad --mode dry_run` 通過（最後のコード変更の後）、Colab L4 での全 35 枚の描画（15 枚＋まばたき連番 `f=111..120`＋シーム・遷移確認用 `f=1 / 16 / 331 / 332 / 344 / 351 / 358`＋移動中のポーズ実測用 `f=120 / 140 / 160`。残作業 1〜4 の段階で 1 回、残作業 5 の組み込み後に最終の `final4b`）、ボード生成とシーム測定（`--selftest` で `qa_v40_1` の記録値 `0.958505` を再現）、目視（原寸: `kf_15`・`kf_18`・CU3・CU4・CU6。ボード上: 遷移。残作業 1〜4 の段階では `kf_14〜18`・CU1・CU2・`f=140` も原寸で確認）、月光の道の光量の切り分け実験（Colab で約 20 プロセス、10-10）。Colab GPU セッション `dear-mars-s04-stills` の停止と `No active sessions found on server.`（アクティブ 0 件）の確認。
- **未実施**: 独立 Opus 5.5 レビュー（ユーザー方針で省略）、`720p × 12fps` 試写動画および `1080p × 24fps` マスター（静止画承認前）、まばたき・視線・カメラの動きとしての確認、`bash tools/check.sh` と実機検証（Flutter 領域は非変更）、月光の道のラッチの原因特定と決定的な固定、動画描画側への確認処理の追加、コミットと push（統括が行う）。
- **Flutter 領域の非変更**: `lib/`, `test/`, `pubspec.yaml`, `assets/` とメインチェックアウトには触れていない。

### 10-9. 次の判断
- 統括が `qa_v40_2` の静止画を目視し、ユーザーへ静止画で確認を依頼する（髪の残差［もみあげ先端・耳後ろ・CU5］の許容可否も合わせて。許容できなければメッシュ側［境界帯の頂点スムージング］の対処を相談する）。
- 動画（`720p × 12fps`）を描画する前に、月光の道のラッチ（10-10）への対処を決める。案は 10-10 の (a)〜(c)。

### 10-10. 残作業 5：鉛筆 v3・発射塔 v2 open の組み込み（全 15 枚を描き直して上書き）
実装は Sonnet 5.5（人物・カメラ班）。ユーザー方針で独立 Opus レビューは省略し、統括が静止画を目視する。素材の出所と SHA-256 は [制作資産](../../render-inputs.md#scene-4-で現在使用準備中の主な素材) を参照。

**鉛筆（`prop_drafting_pencil_v3_4k.glb`・F15 / F16）**
- キーは `spec.py` の `TRIPO_ASSETS["drafting_pencil_v3_4k"]`、読込と正規化は `s04_workshop.py`。長軸を鉛筆の軸に合わせ、細い側の端を芯先（`z=0`）に向け、軸の中央区間（25〜75%）の外接箱の中心を軸とする。
- **太さは外形で決める**（半径の 95 パーセンタイル × 2）。Tripo の GLB には軸の内側の殻の頂点が混ざり、平均半径では細く出るため。外形を `PENCIL_BARREL_DIAM_M = 8.0 mm`、全長を `PENCIL_LENGTH_M = 185.0 mm` に正規化した。
- **実測**（[qa_metrics.json](qa_v40_2/qa_metrics.json) の `pencil`）: 全長 `185.0 mm`、**外形径 `8.0 mm`**（最大半径の 2 倍は `8.66 mm`、最大 / p95 `1.091` ＝ 軸に突起・刻印の出っ張りなし）、芯先の半径 `0.82 mm`（先端 1 mm）、`112,828` 頂点・`195,352` 三角形。
- **不変を確認したもの**: 仰角 F15 `51.5°` / F16 `51.9°`、原点の高さ `0.0037 m`（紙面 `0.7837`）、手首屈曲 F14 `14.6° / 13.3°`・F15 `1.3° / 14.6°`・F16 `14.6° / 13.0°`・F17 `15.4° / 14.7°`（`<= 15.4°`）、手の最下点（紙面から `+0.2〜0.7 mm`）。`CU3`・`CU4`・`kf_15`・`kf_16` で軸に刻印・突起はなく、芯先は紙面に接し、`CU4` で消しゴムと金具が見える細い黄色の鉛筆になっている。

**発射塔（`prop_saturn_v_lut_v2_open_4k.glb`・F18）**
- 組み込みは `s04_launchpad.py` の `_build_tripo_lut_tower`。glTF の +Y を向くアームを Z 軸まわりに `-90°` 回してロケット側（+X）へ向け、**全高 `120.0 m`**（甲板 `z=20` から `z=140`）に正規化した。本体中心は `(766.0, 1.5)`（ロケット軸 `x=800` の手前 `34 m`）、本体幅 `15.65 m`、足元 `x 751.44..780.87`・`y -12.45..15.45`、`364,451` 三角形。Tripo のマテリアルは金属度がほぼ一定の `1.0` だったので `0.22` に下げた（粗さ・色のマップは維持）。頂部に航空障害灯の発光球（ビーコン）を置いた。旧手続き型の塔は `S04_LUT=procedural` で呼べる（A/B 用）。
- **アームの高さ実測**（全高に対する比。絵コンテ `0.369 / 0.553 / 0.741`）: 下 / 中 / 上 = **`0.3688 / 0.5549 / 0.7397`**。パッド甲板からの高さは `44.26 / 66.59 / 88.77 m`。アーム先端は `x=787.9`（ロケット軸から `12.1 m`、ロケット表面まで約 `7.1 m`）で、3 本ともロケットを向く。
- **F17 → F18 マッチカット**: `axis_x_err_px = 0.0`、`tip_err_px = 0.0`、`bot_err_px = 0.0`。`f=331 → f=332` の SSIM は **`0.981367`**（`>= 0.98`、発射塔の差し替え前の `0.981364` とほぼ同じ）。遷移ボードの `f=344 / 351 / 358` でも塔が自然に現れる。
- 目視（`kf_18`・`CU6`・遷移ボード）: 絵コンテ Frame 18 のとおり、赤い細長い格子の塔がロケットの左に立ち、アーム 3 本が右へ張り出す。内部コアは除いた版だが、格子の内側に細かな残りがあり得る。`kf_18` と `CU6` の解像度では目立たない。
- Colab 用のファイル一覧（`run_scene_colab_cli.sh` の s04 リストと `run_s04_stills_colab.sh`）は、`prop_drafting_pencil_4k.glb` を `prop_drafting_pencil_v3_4k.glb` に替え、`prop_saturn_v_lut_v2_open_4k.glb` を加えた。

**シーム再計測（最終描画 `final4b`）**: Scene 3 終端 → Scene 4 冒頭（`f=1`）は SSIM `0.972236`・平均輝度差 `-2.21%`（10-3 の表のとおり）。F17 → F18 は上記。

**発見：ハンドオーバーの月光の道（`f<=72` のグリント）の明るさが、プロセスごとに 2 状態で変わる**
- **症状**: 塔を Tripo 版に替えた直後の `f=1 / 16` と `ex1` で、月光の道の列（`x 520..800`・`y 440..720`）の平均輝度が `0.509` から `0.437` へ、ちょうど `6/7 = 0.857` 倍に下がった。Scene 3 とのシームは平均輝度差 `-2.21%` → `-6.71%`、SSIM `0.9722` → `0.9749`。画面のそれ以外の部分は 1/255 以内で不変。
- **性質**: このグリントは `sample_clamp_direct = 7.0` の頭打ちで決まっており、明るさが Cycles のライト選択確率に比例する。頭打ちを外す（`clamp_direct=0`）と両状態とも `0.94`、ライトツリーを切っても両状態とも `0.397` で差が消える。つまり放射量ではなく、ライト選択の状態の違い。「明るい」が Scene 3 の見た目（`qa_v40_1`・残作業 1〜4 段階と同じ）、「暗い」が `6/7` 倍。
- **状態はプロセス単位で固定される**: 同じプロセス内で何度描いても変わらない（`det3` で 4 回、`ptr1` で 8 回）。全ライトを作り直してアドレス順を入れ替えても、塔のメッシュ・マテリアル・画像を消しても変わらない。一方、旧手続き型塔＋パッド太陽リンクあり（明るい 4 / 4）、Tripo 塔＋リンクあり（暗い 4 / 4）のように構成で偏りはあるが、**最終構成（Tripo 塔＋リンクなし）では同一コード・同一コマンドで 8 プロセス中 3 が明るい**（明るい: `fix1` / `det2` / `final4b`、暗い: `final3` / `det1` / `det3` / `final4a` / `ptr1`）。再現性がなく、原因は特定できていない（Cycles 内部のスレッド・メモリ依存とみられる）。実行時にビーコンやパッド全体を消すと状態が動くこともあった（2 プロセスで同じ向き）が、最終構成で切り分けられなかった。
- **対処**: ① `S04_PAD_LIGHT_LINK` の既定をリンクなしにした（パッド太陽は `f=332` まで非表示で、受光コレクションが要らない）。② `s04_stills_qa.py` に **`S04_QA_REQUIRE_GLINT=0.47`** を追加した（最初の `f<=16` の静止画で月光の道の列の輝度が閾値未満なら、そのプロセスを異常終了させ、ドライバーが非 0 を返す）。③ 「明るい」プロセスが出るまで全 35 枚の描画を繰り返した（`final4a` 暗い → `final4b` 明るい。暗いプロセスは描画の約 2.5 分後に打ち切られる）。`qa_v40_2/` の画像・JSON・ボードはすべて `final4b`。
- **診断用スイッチ**（既定は無効、`s04_stills_qa.py` の冒頭に記載）: `S04_QA_DEBUG=1`（評価後のライト・非表示状態・Cycles 設定をログ）、`S04_QA_STATE_DUMP=1`（シーン状態の JSON）、`S04_QA_EXPERIMENT=...`（最初の静止画の前に、実行時の変更ごとに追加描画: `none`・`rm_mesh`・`rm_mat`・`rm_img`・`rm:<接頭辞>`・`rmcol:<コレクション>`・`ll_pad_off`・`pad_emis_none`・`cy:<prop>=<値>`・`recreate:<ライト接頭辞>`・`ptrlog`）。毎回 `[QA PROC]`（ハッシュ乱数・ライトのアドレス順）と `[QA GLINT]`（測定値）をログに出す。最終描画の後に追加した `recreate:` / `ptrlog` は既定で動かず、描画結果には影響しない。
- **要判断（動画の描画前）**: 動画の描画スクリプトにこの確認はない。窓外の海が見えるフレーム（F14・F15 の窓）は、プロセスごとに月光の道が `14%` 変わり得る（Scene 3 との接続と、チャンクの境界）。案: (a) 動画側にも同じ確認とリトライを入れる（確実・描画時間が増える）、(b) グリントを頭打ちに依存しない光量にする（見た目が変わるので再較正が要る）、(c) ラッチの原因を Cycles 側で特定する（Blender のバージョン固定の調査）。

---

## 11. ユーザー修正指示 4 点への対応（`qa_v40_3`・全 15 枚＋補助ボード・統括の目視確認待ち）

### 11-1. 位置づけ・前提
- **担当**: 実装は Claude Sonnet 5.5（人物・カメラ班）、監修は統括（Opus 5.5）。独立 Opus 5.5 レビューは、`qa_v40_2` と同じユーザー方針（2026-12-10、トークン節約）に沿って行わず、統括が静止画を目視してユーザーへ返す想定（`qa_v40_3` について別の指示は受けていない）。机の小物 8 点の素材は別の Sonnet（小物班）が用意し、本節で組み込んだ（素材の出所は [制作資産](../../render-inputs.md#scene-4-で現在使用準備中の主な素材) と §6）。
- **作業ブランチ / 基点**: `claude/opening-scene4-v40-2` / `deca40a`。`qa_v40_2` は統括が `5c336e5` として `develop` へ push 済み。統括の途中コミットは `b7344d6`（腕幅・紙色・小物の途中版と小物班の記録）と `47301f5`（小物 8 点の Drive 保存）。**光量の調整、QA 道具・ボードの追加、`qa_v40_3/` の画像と JSON は未コミット**（コミット・push は統括）。
- **対象**: ユーザーが `qa_v40_2` を見て出した 4 点の修正指示（原文の要旨は [project-memory.md](../../../project-memory.md) の「ユーザーの修正指示（2026-12-10）」）。
  1. F14 頬杖: 右手（机についている側）の配置が絵コンテより内側で不自然。腕は肩幅くらいに広げるイメージ。
  2. F16 左肩越し: 右腕と左腕のバランスが悪い。肩幅くらいに広げて配置する。
  3. 設計図の紙が白すぎる。時代背景もあるので、もう少しくすんだ色にする（F15 / F16 / F17 で揃え、F17 → F18 のマッチカットは `0.0 px`・SSIM `>= 0.98` を維持）。
  4. 机の上の小物が寂しい。コンパス・設計図を書く道具・メガネなどを置く（Tripo でも高品質なフリー素材でもよい）。
- **出力先**: [`qa_v40_3/`](qa_v40_3/)。`qa_v40_2/` は前後比較のためそのまま残した（上書きしていない）。
- **描画条件**: `qa_v40_2` と同じ（Colab L4、Blender 4.5.17 LTS、Cycles OPTIX + OIDN、AgX、`1280×720`・96 spp。CU6 のみ 1080p から切り出し、まばたき連番のみ `960×540`・48 spp、`S04_CHARACTER=v40`）。**動画は描画していない**。月光の道の確認は `S04_QA_REQUIRE_GLINT=0.47` のリトライ込み（10-10。最終描画は 1 回目 `final5a` が「暗い」状態（`0.4368`）で打ち切られ、2 回目 `final5b`（`0.5093`）を採用）。
- **進め方**: 修正 1〜3 は該当カットだけの試し描き（`trial1`・`trial2`、Git 管理外）で較正し、小物の組み込み後に光量の走査（`trial3`）を 1 回、全 40 カットの描画（`final5b`）を 1 回行った。`qa_v40_2` の画像は小物の組み込みまで上書きしていない。
- **再現手順**: `bash tools/previs_onecut/v4/run_s04_stills_colab.sh setup L4` → `render <run名>` → ローカルで `python3 tools/previs_onecut/v4/s04_stills_boards.py --render-dir <run> --out-dir docs/opening-previs/v4-qa/s04_workshop_to_pad/qa_v40_3 --before-dir docs/opening-previs/v4-qa/s04_workshop_to_pad/qa_v40_2`（`--before-dir` を付けると前後比較ボードも出る）→ `stop`。
- **A/B 比較の手段（QA 専用・既定はすべて新しい処理が有効）**: `F14_RIGHT_ARM["legacy"]=1.0`（`qa_v40_2` の右腕配置。`S04_QA_VARIANTS` の候補で渡す）、`S04_QA_VARIANTS`（腕の候補ごとの再ポーズ描画）、`S04_QA_LOOK`（紙の乗数と小物の光量の候補ごとの描画。`fill_gain` / `glint_gain` が小物の光。`0` で消える）。いずれも `s04_stills_qa.py` の冒頭に使い方を記載。Colab では `S04_ENV` に空白区切りで渡し、JSON に空白を入れない。

### 11-2. 修正ごとの処理と理由

#### (1) F14 の頬杖：右腕を肩の位置から組み立て直す
- **原因**: `qa_v40_2` の右（奥）腕は、机の固定座標（手首 `(0.23, 0.48)`、肘の極 `(0.52, 0.68)`）に置いていた。人体の肩の位置を見ずに決めた数値で、頬杖の左肘に対して右の手首が体の中心線の内側に入っていた（肘の左右間隔は肩幅の `0.43` 倍、右手首は左手首より `0.25` 肩幅**内側**）。絵コンテ Frame 14 では、奥の腕が机の奥の縁に沿って伸び、手が紙の奥に寝ている。
- **処理**: 頬杖（`contemplating`）の右腕を、**実測した肩の座標系**から組み立てる `F14_RIGHT_ARM`（[s04_workshop.py](../../../../tools/previs_onecut/v4/s04_workshop.py)）に置き換えた。右肘は左肘から横へ `肩幅 × 1.00`（肩幅は `L_Upperarm` → `R_Upperarm` の骨の根元の距離で `0.3268 m`）、同じ高さに置き（上腕が届かない場合は可動域内に戻す）、前腕は体の中心線へ `30°` 向け、手は `14°` で（手首のクランプ `15°` 以内）紙の奥へ寝かせる。手首は紙面 `+30 mm` から始め、既存の接触ソルバが手を紙面へ着ける。F15 / F16 のポーズはこの値を読まない。
- **結果（`f=92`）**: 肘の左右間隔 `1.000` 肩幅（`0.3267 m`）、手首の左右間隔 `0.484` 肩幅（`0.158 m`。**右手首が左より外**）。手首屈曲 L `14.6°` / R `13.0°`（`qa_v40_2` は `14.6° / 13.3°`）。右手の最下点は机面 `+3.7 mm`（紙面 `+0.2 mm` ＝紙に接地）。顎を支える左拳は `+222.2 mm` で `qa_v40_2` と同じ。[board_arms](qa_v40_3/board_arms.jpg) の上段（真上からの `ov14`）で、両肘の間隔と右手の位置が読める。
- **残差**: ① 絵コンテの右手は画面のさらに奥へ伸びるが、この人物の腕は短く（上腕 `0.2665 m`・前腕 `0.205 m`、到達距離 `約 0.47 m`）、肘を肩幅にした状態では届かない。右手の位置は絵コンテに近づいたが一致はしない。② 右肘と袖が `f=92〜100` に天板へ最大 `24.1 mm` 沈む（`114` 頂点、`f>=120` は `0`）。左前腕と胸の陰で、どのカメラにも映らない。直す場合は右肘の目標を約 `2.5 cm` 上げる（未実施）。

#### (2) F16 の左肩越し：左右の腕を肩幅ぐらいに揃える
- **原因**: `qa_v40_2` の F16 は、左腕が伸び切り（手首の目標に届かず、肘の関節が机面から約 `18 cm` 浮き、体の中心線から `0.30 m` 外）、鉛筆を持つ右腕は畳まれていた（肘が肩の線より `0.09 m` 内側、手首が中心線を越える）。左右の肘と手の位置が非対称だった。
- **処理**: `F16_ARMS` の手首目標と肘の極を、体に対して左右対称になるよう置き直した（左手首 `(0.28, 0.22)`・極 `(0.435, 0.224)`、右（鉛筆）手首 `(0.35, 0.55)`・極 `(0.486, 0.660)`、いずれも Workshop ローカル XY。高さは接触ソルバが決める）。両腕とも約 `0.40 m` の無理のない曲がりで、肘は約 `1.2` 肩幅、手は約 `0.9` 肩幅離れる。鉛筆の三指グリップ、定規を押さえる左手、紙面への接触、手首屈曲 `<= 15°` は変えていない。
- **結果（`f=256`）**: 肘の左右間隔 `1.298` 肩幅（`0.4235 m`）、手首 `1.030` 肩幅（`0.3359 m`）。手首屈曲 L `14.6°` / R `13.1°`、手の最下点は紙面から L `+1.3 mm` / R `0.0 mm`、鉛筆の仰角 `51.2°`（`qa_v40_2` は `51.9°`）で原点の高さ `3.7 mm`。左肘メッシュの最下点は机面から `+13.8 mm`（`qa_v40_2` は `+105.1 mm` で肘が浮いていた）。[board_arms](qa_v40_3/board_arms.jpg) の `ov16` と [前後比較](qa_v40_3/board_before_after.jpg)（F16 段）で確認できる。
- **残差**: 左手が「STA 2184.0」の表記の一部と画面下端の手首を隠す（腕を外へ広げたため）。
- **F14 → F15 の移動中**: 腕を机上で滑らせる間（`f=120 / 140 / 160`）、左肘メッシュの最下点は `-3.8 / -8.4 / -4.2 mm`（`qa_v40_2` の最大は `-6.7 mm`）。袖の布で隠れる量で、中間フレームの静止画に目に見える貫通はない（`f=140` の最大が `1.7 mm` 深くなった）。

#### (3) 設計図の紙：くすんだ経年の紙に（F15 / F16 / F17 と F17 → F18 の重ね紙を共通定義に）
- **原因**: 紙のテクスチャ自身の紙色は `(250, 241, 226)`（sRGB）。`qa_v40_2` は紙のアルベドへ `(0.62, 0.48, 0.30)` を掛けていたが、F17 真俯瞰（紙が画面いっぱいで最も明るく写る）では紙の中央値が `(236, 209, 178)` と、ユーザーの言う「白すぎる」象牙色になっていた。
- **処理**（[s04_workshop.py](../../../../tools/previs_onecut/v4/s04_workshop.py) の `BP_*`、[s04_workshop_to_pad.py](../../../../tools/previs_onecut/v4/scenes/s04_workshop_to_pad.py) の `S04_OVERLAY_*`）:
  1. 紙の乗数 `BP_PAPER_TINT = (0.72, 0.76, 0.64)`（線形 RGB。従来の `(0.62, 0.48, 0.30)` の上に掛ける。彩度を上げずにくすませる）。
  2. 経年の色ムラ: 広い黄ばみ（UV ノイズ `2.6`）と細かなシミ（`9.0`）、縁の褐変（端の 6% で縁に向かって `0.50`）を、最も黄ばむ所で `(0.90, 0.83, 0.68)` の乗数として重ねる（`BP_PAPER_AGE_*`）。
  3. 副の軌道スケッチ紙は `BP_ORBIT_PAPER_TINT = (0.86, 0.82, 0.74)`（やや明るめ）に同じ経年を付け、設計図の隣で白く浮かないようにした。
  4. `f=332` の重ね紙（カメラ固定オーバーレイ）は、3D の紙と**同じ定義**（`paper_tint_rgb(S04_OVERLAY_PAPER_BASE) × paper_aging_color`、`S04_OVERLAY_PAPER_TRIM = (1.10, 1.065, 1.045)`）にして、従来の加算の持ち上げ（lift）をやめた。これで F17 → F18 のマッチカットの紙色が揃う。
- **較正の経緯**: 乗数 `(0.74, 0.68, 0.52)` はオレンジに寄りすぎ（F17 `(230, 190, 146)`、F16 の B/R 比 `0.41`）、`(0.74, 0.84, 0.76)` は従来に近すぎ（F17 `(227, 199, 160)`）で、いずれも不採用。
- **結果**（紙の画素の中央値、sRGB）:

| 場面 | `qa_v40_2` | `qa_v40_3` | 絵コンテ v4 |
| --- | --- | --- | --- |
| F17（`f=328`） | `(236, 209, 178)` | **`(227, 195, 153)`** | `(253, 212, 162)` |
| `f=331`（3D 側の最終） | `(236, 209, 178)` | `(227, 195, 153)` | — |
| `f=332`（重ね紙） | `(235, 206, 177)` | `(228, 194, 154)` | — |
| F15（`f=172`） | `(202, 167, 133)` | `(192, 151, 106)` | — |
| F16（`f=256`） | `(203, 158, 118)` | `(193, 144, 87)` | — |
| F14（`f=92`） | `(187, 146, 107)` | `(177, 131, 84)` | — |

  F15 / F16 / F17 は同じ紙で、ランプや上からの光で明るさだけが変わる。絵コンテの F17 は `(253, 212, 162)`（明るいクリーム）。今回は R・G・B のいずれも絵コンテより低く（赤は `26` 低い）、「白すぎる」を解消するくすみ寄りに振った。暗すぎると感じる場合は `BP_PAPER_TINT` を戻す。[前後比較ボード](qa_v40_3/board_before_after.jpg)で確認できる。

#### (4) 机の小物 8 点の組み込み
- **素材**（小物班。`spec.py` の `TRIPO_ASSETS` に 8 キーを登録、Colab 用ファイル一覧の `run_s04_stills_colab.sh` / `run_scene_colab_cli.sh` に 8 ファイルを追加）。配置は Workshop ローカル XY（外接箱の中心）、基部を天板（`z=0.78`）に接地、`yaw` は +Z まわりの反時計回り。`DESK_PROPS`（`s04_workshop.py`）の数値だけで入れ替えや移動ができる。

| 小物（`TRIPO_ASSETS` のキー） | 出所 | 位置 XY [m] | `yaw` | 備考 |
| --- | --- | --- | ---: | --- |
| 製図コンパス（`desk_compass_4k`） | Tripo | `(-0.635, 0.235)` | `18°` | 計算尺（`(-0.68, 0.40)`）の手前側。Forma の製図コンパスは外した |
| 分度器（`desk_protractor_4k`） | Tripo | `(-0.90, 0.30)` | `20°` | 机の左手前 |
| 製図ペン（`desk_technical_pen_4k`） | Tripo | `(-0.64, 0.835)` | `75°` | 机の奥・左 |
| インク瓶（`desk_ink_bottle_4k`） | Tripo | `(-0.585, 0.925)` | `0°` | 製図ペンの奥 |
| ペン立て・消しゴム（`desk_pencil_cup_2k`） | Poly Haven（CC0、2K） | `(-0.55, 1.07)` | `0°` | 机の奥の縁 |
| 丸眼鏡（`desk_round_spectacles_4k`） | Poly Haven（CC0） | `(-0.38, 0.95)` | `20°` | 奥の帯、設計図の奥側 |
| 虫眼鏡（`desk_magnifying_glass_4k`） | Poly Haven（CC0） | `(-0.17, 1.12)` | `186°` | 机の奥の縁、右寄り |
| 三角定規 2 枚（`desk_set_squares_4k`） | Tripo | `(-0.30, 0.0695)` | `0°` | 全長 `0.22 m`（`0.88` 倍。`0.25 m` では机の手前の帯に収まらない） |

- **Forma の製図コンパスは外した**: `S04_FORMA_ASSETS` から `s04_drafting_compass.glb` を除いた（ファイルは残してある）。Tripo のコンパスが同じ役目を持つため。
- **三角定規は薄い着色アクリル**: Tripo の素材は合板のように見えたため、`_make_set_square_acrylic_material()` でプリンシプル BSDF（粗さ `0.04`・IOR `1.49`・透過 `1.0`）に差し替えた。大きい方はわずかに緑 `(0.80, 0.93, 0.84)`、小さい方はわずかに琥珀 `(0.97, 0.80, 0.50)`（ジェネレーテッド Z で 2 枚を分ける）。縁にハイライトが出るのは下の光のおかげ。
- **机の照明（弱い暖色の補助光、ライトリンクで机と小物だけに限定）**: 机の左半分・奥・手前左は、ランプの光だまりが設計図側にあるためほぼ真っ暗で、小物が沈む。そこで 2 つの光を足した。部屋の他のライトは光沢（glossy）レイに非表示なので、レンズや金属の映り込みは 2 つ目の光がないと出ない。

| 光 | 形・向き | 色・光量 | 受ける物（`light_linking`） | その他 |
| --- | --- | --- | --- | --- |
| `WS_Light_DeskFill` | 面光源 `1.30 × 1.00 m`、広がり `84°`、机の上 `0.85 m` から机を向く | `(1.0, 0.72, 0.42)`・**`12 W`** | 天板・計算尺・マグ・小物 8 点（コレクション `S04_DeskFill_Receivers`） | カメラ・光沢レイに非表示。設計図の紙・人物・窓・Scene 3 は受けない |
| `WS_Light_DeskGlint` | 面光源 `0.10 m`、机の斜め上 `0.55 m` から奥を向く | `(1.0, 0.86, 0.64)`・**`4.5 W`** | 三角定規・丸眼鏡・虫眼鏡・インク瓶・コンパス・分度器（`S04_DeskGlint_Receivers`） | 光沢レイに可視（レンズの縁・定規の縁のハイライト用） |

  - **光量の走査**（`trial3`、`pr_back` / `pr_front` / `kf_16` の 3 カット）: 補助光 `0 / 1 / 2.5` 倍（基準 `6 W`）、グリント `0 / 1 / 3` 倍（基準 `1.5 W`）。補助光は `1` 倍だと控えめ、`2.5` 倍だと机が平らになってランプの明暗が弱まった。**`2` 倍（`12 W`）を採用**（奥の帯・分度器・三角定規が見える明るさで、ランプの光だまりは残る）。グリントは `3` 倍（`4.5 W`）でようやくレンズの縁と三角定規の縁にハイライトが出た（効果は小さい）。
  - **光量のキー**: どちらも `f=1〜264` は一定、`f=312` で `0`（F17 の真俯瞰の 16 コマ前）、以降 `0`。F17 の紙の色を変えないため。`f<=72` の月光の道・窓・Scene 3 のシームには影響しない（11-3 で確認）。
- **干渉の確認**（[qa_metrics.json](qa_v40_3/qa_metrics.json) の `props`）: 全 8 点が机面に接地（基部 `0.0 mm`）。F17 の紙の枠（`x -0.52..0.48`・`y 0.2588..0.8213`）からの最短距離はコンパス `49.8 mm`、分度器 `311.4 mm`、製図ペン `116.0 mm`、インク瓶 `96.9 mm`、ペン立て `207.9 mm`、丸眼鏡 `40.2 mm`、虫眼鏡 `225.4 mm`、三角定規 `131.9 mm` で、枠に入るものはない。手首との XY 距離は全フレームで `0.51 m` 以上（最小は虫眼鏡 ― 右手首 `f=92` の `0.515 m`、三角定規 ― 左手首 `f=256` の `0.513 m`）。鉛筆の頂点までの最短距離は `0.231 / 0.506 / 0.581 / 0.722 m`（`f=92 / 172 / 256 / 328`）、真鍮定規までは `0.289 / 0.332 / 0.441 / 0.544 m`。コンパスと計算尺の最短距離は `19.5 mm` で接触しない（ずらしていない）。
- **見え方（目視）**: 三角定規は煙った緑の板で、小さい方に琥珀の色が付く。丸眼鏡のレンズは透明に見える。虫眼鏡のレンズは、レンズ越しに暗い机が見えて暗い円盤に見える。ペン立てにはペンと鉛筆が挿してあり、横に消しゴムが置かれる。F14 / F15 では、机の奥の帯（ペン立て・インク瓶・製図ペン・丸眼鏡・虫眼鏡）と、手前左（分度器・コンパス・計算尺・マグ）が見える。F16 では左手前に三角定規（緑）と分度器（琥珀）、コンパス、計算尺が加わる（三角定規は F14 / F15 のカメラの外）。[board_props](qa_v40_3/board_props.jpg) の上段（QA 用のカメラ `pr_back` / `pr_front` / `pr_top`）で配置を、下段（`kf_14 / 15 / 16`）で本番のカメラの見え方を確認できる。
- **残差**: ① 虫眼鏡の柄の端が F16 の髪のシルエットに接する（髪の陰で隠れる。−X 方向へずらすと丸眼鏡の外接箱とぶつかるので、そのまま）。② Tripo の分度器・製図ペン・インク瓶の表面は近くで見ると波打つ（寄りのカメラでは映らない）。③ 机の奥の小物は暗く、F14 の引きでは小さい。

### 11-3. シームの再計測（Scene 3 → 4 と F17 → F18）
新しい光（机の補助光とグリント）と紙色の変更が、2 つのつなぎ目を壊していないことを確認した。測定法は 10-3 と同じ（`s04_stills_boards.py`）。

| つなぎ目 | `qa_v40_2` | `qa_v40_3` | 備考 |
| --- | ---: | ---: | --- |
| Scene 3 終端 → Scene 4 冒頭（`f=1`）の全体 SSIM | `0.972236` | **`0.97223`** | 平均輝度 `0.1735 → 0.1697`（`-2.21%`）で同値。上半分 `0.98948`・下半分（海面）`0.954982`・満月枠 `0.989288` もほぼ同じ |
| F17 → F18（`f=331 → f=332`）の軸・先端・根元の誤差 | `0.0 / 0.0 / 0.0 px` | **`0.0 / 0.0 / 0.0 px`** | 目標 `6 px` 以内 |
| `f=331 → f=332` の SSIM | `0.981367` | **`0.989970`**（`>= 0.98`） | PSNR `31.15 dB`、平均輝度 `0.7272 → 0.7308`（`+0.49%`） |

- 新しい光は机と小物にだけリンクされ、`f=1` のカメラは窓の外にあるので、Scene 3 とのシームは変わらない。月光の道の確認は `S04_QA_REQUIRE_GLINT` で行った（`final5a` は列の輝度 `0.4368` で打ち切り、`final5b` は `0.5093`）。
- `f=331 → f=332` の SSIM が上がったのは、重ね紙を 3D の紙と同じ定義にしたため（以前は重ね紙だけ加算の持ち上げ（lift）で明るさを合わせていた）。平均 RGB は `f=331` `(0.8344, 0.7132, 0.5505)`、`f=332` `(0.8413, 0.7147, 0.5645)`。遷移ボード [board_transition](qa_v40_3/board_transition.jpg) で `f=331` と `f=332` の紙色は見分けがつかず、`f=344 / 351 / 358` も滑らかにつながる。
- JSON: [s03_to_s04_seam_metrics.json](qa_v40_3/s03_to_s04_seam_metrics.json)、[f331_to_f332_seam_metrics.json](qa_v40_3/f331_to_f332_seam_metrics.json)、比較ボード [compare_s03_end_vs_s04_start](qa_v40_3/compare_s03_end_vs_s04_start.jpg)。

### 11-4. 実測値（[qa_metrics.json](qa_v40_3/qa_metrics.json)）
**腕・ポーズ**（Workshop ローカル、肩幅 `0.3268 m`、紙面は机面 `+3.5 mm`）:

| 項目 | F14 `f=92` | F15 `f=172` | F16 `f=256` | F17 `f=328` |
| --- | ---: | ---: | ---: | ---: |
| 手首屈曲 L / R | `14.6° / 13.0°` | `1.3° / 14.6°` | `14.6° / 13.1°` | `15.4° / 14.7°` |
| 手の最下点（机面から）L / R | `+222.2 mm`（顎の下の拳）/ `+3.7 mm` | `+4.2 / +3.9 mm` | `+4.8 / +3.5 mm` | `+79.9 / +73.8 mm` |
| 肘の左右間隔 ÷ 肩幅 | **`1.000`**（`qa_v40_2` は `0.427`） | `1.107` | **`1.298`**（`0.4235 m`） | `1.724` |
| 手首の左右間隔 ÷ 肩幅 | **`0.484`**（`qa_v40_2` は `-0.253`） | `0.592` | **`1.030`**（`0.3359 m`） | `1.740` |
| 左肘メッシュの最下点（机面から） | `+1.5 mm` | `+0.5 mm` | `+13.8 mm`（`qa_v40_2` は `+105.1 mm`） | `+158.3 mm` |

- 手首屈曲は全フレームで `<= 15.4°`。F15 と F17 のポーズは変えていない（腕の間隔の値は参考）。
- **鉛筆**（v3）の仰角は F15 `51.5°`、F16 `51.2°`、原点の高さ `3.7 mm`。鉛筆の寸法は 10-10 のとおりで不変（全長 `185.0 mm`・外形 `8.0 mm`）。
- **F14 の右肘・袖の沈み**（描画なしの測定のみの実行 `m1` / `m2`、Git 管理外。最終の `qa_metrics.json` は腕全体のメッシュ測定を追加する前の描画なので含まない）: `f=92〜100` に最大 `24.1 mm`（`114` 頂点、最下点は Workshop ローカル `(0.444, 0.762, 0.756)`）、`f>=120` は `0`。左肘は `f=92` に `+1.5 mm`、右腕全体の最下点は F15 `+81.2 mm`、F16 `+9.0 mm`、F17 `+112.8 mm`。
- **机との干渉（参考）**: 天板スラブ内の頂点数は F14 `299`（`qa_v40_2` は `191`。増えた分は右肘から袖）、F15 `138`、F16 `140`、F17 `0`。最深は `5.6 cm`（大腿部。Workshop ローカル `(0.50, 0.49, 0.724)` 付近）で `qa_v40_2` と同じ。静止画では見えない。
- **机の小物**: 全 8 点の接地・F17 の紙の枠からの距離・手首と鉛筆と定規までの距離・コンパスと計算尺の距離は 11-2 (4) のとおり。
- **マッチカット**: [qa_metrics.json](qa_v40_3/qa_metrics.json) の `match_cut` は `axis_x_err_px = 0.0`・`tip_err_px = 0.0`・`bot_err_px = 0.0`（11-3）。
- **終端カメラ**（`endpoint`）: 位置 `(800.0, -262.5694, 39.0)`、レンズ `36 mm`、シフト `(-0.0615, 0.1216)`（`qa_v40_2` と同じ）。

### 11-5. 成果物（15 枚と補助ボード）
`qa_v40_3/` 直下。画像 15 枚は `qa_v40_2` と同じフレーム・同じ名前（目的は 10-5 の表のとおり）: [kf_14](qa_v40_3/kf_14_s04_workshop_to_pad.png)（`f=92`）・[kf_15](qa_v40_3/kf_15_s04_workshop_to_pad.png)（`172`）・[kf_16](qa_v40_3/kf_16_s04_workshop_to_pad.png)（`256`）・[kf_17](qa_v40_3/kf_17_s04_workshop_to_pad.png)（`328`）・[kf_18](qa_v40_3/kf_18_s04_workshop_to_pad.png)（`404`）、[CU1](qa_v40_3/cu1_f092_f14_profile_hairline_sideburn_gaze.png)〜[CU6](qa_v40_3/cu6_f404_f18_coast_dunes_vab_ocean_crop.png)、[EX1](qa_v40_3/ex1_f040_f14_camera_retreat_after_f16.png)〜[EX4](qa_v40_3/ex4_f124_gaze_shift_f14_to_f15.png)。元の生描画 40 枚は `.previs_colab_dist/s04-stills/final5b/`（Git 管理外）。

- **新規のボード**:
  - [board_before_after](qa_v40_3/board_before_after.jpg)（`1920×1440`）: F14 / F15 / F16 / F17 を行に、絵コンテ v4 ｜ `qa_v40_2` ｜ `qa_v40_3` を列に並べた前後比較。腕・紙色・小物の変化がここで一度に読める。
  - [board_arms](qa_v40_3/board_arms.jpg)（`1280×720`）: 上段が真上から見た F14 / F16 の腕の配置（QA 用カメラ `ov14` / `ov16`）、下段が `kf_14` / `kf_16` に、肘・手首の間隔（肩幅比）と手首屈曲を表示。
  - [board_props](qa_v40_3/board_props.jpg)（`1920×720`）: 上段が小物の QA 用カメラ（`pr_back`＝机の奥の帯を左手前から、`pr_front`＝机の手前左、`pr_top`＝真上から配置を確認）、下段が `kf_14 / 15 / 16`。
- **従来のボード**（`qa_v40_3` で再生成）: [絵コンテ上下比較](qa_v40_3/compare_s04_workshop_to_pad.jpg)（`3200×772`）／ [近接写 6 面](qa_v40_3/board_closeups.jpg) ／ [EX1〜4](qa_v40_3/board_extras.jpg) ／ [まばたき連番](qa_v40_3/board_blink_strip.jpg) ／ [F17 → F18 遷移](qa_v40_3/board_transition.jpg) ／ [Scene 3 終端 vs Scene 4 冒頭](qa_v40_3/compare_s03_end_vs_s04_start.jpg)。
- **JSON**: [qa_metrics.json](qa_v40_3/qa_metrics.json)（`props` に小物の測定を追加）／ [qa_manifest.json](qa_v40_3/qa_manifest.json) ／ [s03_to_s04_seam_metrics.json](qa_v40_3/s03_to_s04_seam_metrics.json) ／ [f331_to_f332_seam_metrics.json](qa_v40_3/f331_to_f332_seam_metrics.json)。
- **試し描きの比較画像**（Git 管理外、`.previs_colab_dist/s04-stills/`）: `trial2/cmp_f14_arms.png`・`cmp_f14_overhead.png`・`cmp_f16_arms.png`・`cmp_f16_candidates.png`・`cmp_f16_overhead.png`（腕）、`cmp_paper_f15_f16.png`・`cmp_paper_f17.png`・`cmp_paper_looks.png`・`cmp_seam.png`（紙色と `f=331 → 332`）、`trial3/cmp_props_f14.png`・`cmp_props_f15.png`・`cmp_props_f16.png`・`cmp_props_scan_*.png`（小物の光量の走査）。

### 11-6. 自己評価（絵コンテ v4 との照合・静止画のみ）

| 項目 | 判定 | 根拠・注意 |
| --- | --- | --- |
| (1) F14 の右腕 | OK（残差あり） | 肘の間隔 `1.00` 肩幅（`qa_v40_2` は `0.43`）、右手首は左より外（`+0.48` 肩幅、`qa_v40_2` は `-0.25`）、右手は紙に接地、手首屈曲 `13.0°`。絵コンテの右手はさらに奥へ伸びるが、腕が短く届かない |
| (2) F16 の両腕 | OK（残差あり） | 肘 `1.30` 肩幅・手首 `1.03` 肩幅で左右対称。把持・定規押さえ・紙接触・屈曲 `<= 15.4°` は維持。左手が「STA 2184.0」の一部を隠す |
| (3) 紙のくすみ | OK（ユーザー確認要） | F17 `(236, 209, 178)` → `(227, 195, 153)`（絵コンテ `(253, 212, 162)`）。F15 / F16 / F17 と重ね紙で共通。F16 はランプ光で黄土色に寄り（B/R 比 `0.46`）、絵コンテのクリームよりくすむ |
| (4) 机の小物 | OK（ユーザー確認要） | 8 点が机の奥と手前左に収まり、F17 の紙の枠・手・鉛筆・定規と干渉しない。虫眼鏡のレンズは暗く見える。F14 の引きでは小さい |
| Scene 3 → 4 | OK（状態依存） | SSIM `0.97223`、輝度差 `-2.21%`。月光の道が「明るい」状態のとき（10-10） |
| F17 → F18 | OK | `0.0 px`、SSIM `0.989970`（`>= 0.98`） |

### 11-7. 未解決・制約
1. **F14 の右手は絵コンテの位置まで届かない**。人物の腕が短い（到達距離 `約 0.47 m`）ため。人物のスケールや腕の長さを変える案は、ユーザーが承認した人物（`char_von_braun_v40`）の改変にあたるので、実施する場合は相談する。
2. **F14 の右肘・袖が `f=92〜100` に天板へ最大 `24.1 mm` 沈む**。左前腕と胸の陰で、どのカメラにも映らない。直す場合は右肘の目標を約 `2.5 cm` 上げる（未実施）。
3. **F16 は左手が「STA 2184.0」の一部と画面下端の手首を隠す**。腕を外へ広げた結果。
4. **F16 の紙は黄土色に寄る**（ランプの暖色光の下で B/R 比 `0.46`）。絵コンテのクリーム色より暗くくすむので、ユーザーが「くすみすぎ」と感じた場合は `BP_PAPER_TINT`（1 定数）を戻す。F17 → F18 の重ね紙は同じ定義で追従する。
5. **虫眼鏡の柄の端が F16 の髪のシルエットに接する**（髪の陰で隠れる）。**Tripo の分度器・製図ペン・インク瓶の表面は近くで見ると波打つ**（寄りのカメラでは映らない）。
6. **月光の道（`f<=72` のグリント）の 2 状態のラッチは未解決**（10-10）。静止画は `S04_QA_REQUIRE_GLINT` のリトライで対応した。動画の描画スクリプトには同じ確認がない。
7. 10-7 の未解決（髪の残差・耳の白い点・古い `endpoint.json`）は変わらない。机との干渉と F14 → F15 の移動中の肘の沈み（最大 `8.4 mm`）は静止画では見えない範囲。
8. **机の補助光とグリントは動画での見え方を未確認**。光量は静止画で較正し、`f=312` で消えるキーを付けたが、`f=264〜312` の減衰と、カメラが机へ寄る `f=100〜256` の見え方は動画で見ていない。

### 11-8. 実施／未実施の検証
- **実施**: `python3 -m py_compile`（`tools/previs_onecut/v4` の全 `*.py` と `scenes/*.py`）と `bash -n`（`run_s04_stills_colab.sh`・`run_scene_colab_cli.sh`）、`python3 tools/previs_onecut/v4/run_v4.py --scene s04_workshop_to_pad --mode dry_run`（`[DRY-RUN] OK`。最後のコード変更の後に再実行）、`shasum -a 256 -c docs/opening-previs/tripo_blender.sha256`（63 件 OK。小物 8 点を含む）、Colab L4 での描画（試し描き `trial1` / `trial2` / `trial3`、描画なしの測定のみ `m1` / `m2`、最終 `final5a`［暗い状態で打ち切り］→ `final5b`［全 40 カット］）、ボード生成とシーム測定、目視（原寸: `kf_14` / `kf_15` / `kf_16`［試し描きと最終］、`pr_back` / `pr_front`、三角定規・虫眼鏡・丸眼鏡・F14 右肘の切り出し、`ov14`、前後比較・腕・小物・近接写・遷移のボード、`f=120 / 140 / 160` の中間フレーム）。Colab GPU セッション `dear-mars-s04-stills` の停止と、`colab --auth=oauth2 sessions` で `No active sessions found on server.`（アクティブ 0 件）の確認。
- **未実施**: 独立 Opus 5.5 レビュー（`qa_v40_2` のユーザー方針に沿って省略。`qa_v40_3` 用の別指示は受けていない）、`720p × 12fps` 試写動画と `1080p × 24fps` マスター（静止画承認前）、腕・小物・光の動きとしての確認、`bash tools/check.sh` と実機検証（Flutter 領域は非変更）、月光の道のラッチの原因特定と動画側への確認処理の追加、ローカル Blender での確認（ユーザーの許可がないため一切起動していない）、コミットと push（統括が行う）。
- **Flutter 領域の非変更**: `lib/`, `test/`, `pubspec.yaml`, `assets/` とメインチェックアウトには触れていない。`docs/opening-previs/tripo_blender.sha256` の追記（小物 8 点）は小物班の変更で、本節では触れていない。

### 11-9. 次の判断
- 統括が `qa_v40_3` の静止画（まず [board_before_after](qa_v40_3/board_before_after.jpg)）を目視し、ユーザーへ確認を依頼する。見てほしい点は、F14 の右手の位置と肘の広がり、F16 の左右の腕のバランス、紙のくすみの度合い（`BP_PAPER_TINT` 1 定数で調整でき、重ね紙も追従する）、小物の種類と配置（`DESK_PROPS` の数値で入れ替え・移動・点数の増減ができる）。
- F14 の右手を絵コンテの位置へ寄せたい場合は、腕の長さ（人物のスケール）に関わるため事前に相談する。
- 動画（`720p × 12fps`）を描画する前に、月光の道のラッチ（10-10 の (a)〜(c)）と、机の補助光・グリントの動きとしての見え方（`f=100〜312`）を決める。

---

## 12. 設計図の向きと天板の木目（`qa_v40_4`）

### 12-1. 着手から先行確認まで

最新の `origin/develop` の `b26c7ac` を起点に、ユーザー指示の設計図の向きと加工木材の天板を修正する。作業は Terra 6.1 High、統括レビューは Sol 6.2 Max。Drive の台帳と Git の台帳 63 件が一致し、作業ツリーへ復元した全 63 ファイルを SHA-256 で照合した。描画は Colab L4、Blender 4.5.17 LTS、`S04_CHARACTER=v40`、`S04_QA_REQUIRE_GLINT=0.47`。試写・マスターは静止画の承認待ち。

| 実行 | 実測と判断 |
| --- | --- |
| `v40_4_spot1` | `f=1` の月光の道の輝度は `0.436765`。暗い状態をしきい値 `0.47` で検出して終了した。 |
| `v40_4_spot2` | 室内とマッチカットの先行静止画 9 枚で、紙の正立と木目を統括が目視した。方位磁針箱と革本が回転後の紙の画角に入り、`f331 → f332` の SSIM は `0.947696`。軸・先端・根元の投影誤差は `0.00 / 0.01 / 0.01 px`。 |
| `v40_4_spot3` | 方位磁針箱と革本の移設、木目の濃淡の調整、俯瞰カメラの実距離を用いた較正後。F17 → F18 の投影誤差は軸・先端・根元すべて `0.0 px`。`f331 → f332` の SSIM は `0.984790`。F15・F16 の鉛筆はどちらも先端が紙の範囲内で、定規表面まで `0.49 mm`。 |

月光の道のしきい値を通過した最終描画の結果は §12-3。

### 12-2. 実装と再現条件

- **設計図** — 机の人物側（ローカル `+X`）に紙の下端が来るよう水平に `+90°` 回転し、中心を人物側へ `0.13 m` 寄せた。F15・F16 の定規は図中のロケットの軸に沿うよう回転し、鉛筆の芯先のそばへ置いた。革本は天板の左手前、方位磁針箱は紙の奥側へ移した。
- **木目** — `Mat_WS_MahoganyDesk` の Blender 手続き型テクスチャを選び、既存の天板に長手方向の細い濃淡と浅い凹凸を付けた。光が柔らかく乗る半艶のマホガニー調を目安にした。制作入力は照合済みの 63 ファイル。
- **つなぎ目** — F17 のカメラを回転後の紙にそろえ、実際の紙面からの距離でレンズを較正した。F17 のロケットの軸、先端、根元は紙メッシュの実座標を投影して照合する。
- **実行条件** — 修正コードは `09022ee`。Colab L4、Blender 4.5.17 LTS、Cycles OPTIX と OIDN、AgX、`1280×720`・96 spp。CU6 は `1920×1080` から切り出し、まばたきの連続静止画は `960×540`・48 spp。描画時の Python 差分 ZIP はローカル作業ツリーの 39 ファイルとバイト一致（SHA-256 `65dc0bf51bbbfdadcf64be244b39187ada8777511b4fdcc08cb100ffd76f3400`）。
- **再現手順** — `S04_CHARACTER=v40` で `bash tools/previs_onecut/v4/run_s04_stills_colab.sh setup L4` を実行し、追送が必要なら `sync`。`S04_ENV="S04_QA_REQUIRE_GLINT=0.47"` を付けて `render <run名> --shots <f001を先頭に指定> --probe`。合格した PNG をダウンロード後、`stop` で停止し、セッション一覧を確認する。`s04_stills_boards.py` に `--label qa_v40_4` と `--before-dir .../qa_v40_3` を指定してボードを生成する。

### 12-3. 最終描画と実測

`v40_4_final1` は `f=1` の月光の道の輝度 `0.436766` で終了した。再実行 `v40_4_final2` は `0.509335` でしきい値 `0.47` を通過し、確認用 15 枚を含む静止画 43 枚と測定データを回収した。回収後に Colab セッションを停止し、`colab --auth=oauth2 sessions` の `No active sessions found on server.` を確認した。

| 検証項目 | `qa_v40_3` | `qa_v40_4` | 根拠 |
| --- | --- | --- | --- |
| Scene 3 終端 → Scene 4 `f=1` の SSIM | `0.972230` | **`0.972236`** | 平均輝度差 `-2.21%`。 [接続データ](qa_v40_4/s03_to_s04_seam_metrics.json) |
| F17 → F18 の軸・先端・根元の誤差 | `0.00 / 0.00 / 0.00 px` | **`0.00 / 0.00 / 0.00 px`** | 1920 px 幅に換算。 [QA 実測](qa_v40_4/qa_metrics.json) |
| `f331 → f332` の SSIM | `0.989970` | **`0.984789`** | 基準 `0.98` 以上。平均輝度差 `+0.16%`。 [マッチカットデータ](qa_v40_4/f331_to_f332_seam_metrics.json) |

F15・F16 の鉛筆の芯先は両方とも紙の範囲内。紙メッシュ面から `1.21 mm`、定規表面の最寄り点まで `0.49 mm`。回転後の紙の外形は Workshop ローカルで X `-0.1712〜0.3913 m`、Y `0.0400〜1.0400 m`。紙の真俯瞰で方位磁針箱や革本の映り込みがなくなった。 [QA 実測](qa_v40_4/qa_metrics.json)

### 12-4. 静止画 15 枚と補助ボード

- **本編 5 枚** — [F14](qa_v40_4/kf_14_s04_workshop_to_pad.png) ／ [F15](qa_v40_4/kf_15_s04_workshop_to_pad.png) ／ [F16](qa_v40_4/kf_16_s04_workshop_to_pad.png) ／ [F17](qa_v40_4/kf_17_s04_workshop_to_pad.png) ／ [F18](qa_v40_4/kf_18_s04_workshop_to_pad.png)
- **近接 6 枚** — [CU1](qa_v40_4/cu1_f092_f14_profile_hairline_sideburn_gaze.png) ／ [CU2](qa_v40_4/cu2_f172_f15_brow_eyes_hairline_sideburn.png) ／ [CU3](qa_v40_4/cu3_f172_f15_pencil_grip_desk_contact.png) ／ [CU4](qa_v40_4/cu4_f256_f16_hands_ruler_blueprint_ink.png) ／ [CU5](qa_v40_4/cu5_f172_f15_eye_iris_skin_hairline_88mm.png) ／ [CU6](qa_v40_4/cu6_f404_f18_coast_dunes_vab_ocean_crop.png)
- **補足 4 枚** — [EX1](qa_v40_4/ex1_f040_f14_camera_retreat_after_f16.png) ／ [EX2](qa_v40_4/ex2_f080_f14_camera_prearrival.png) ／ [EX3](qa_v40_4/ex3_f114_blink_in_progress.png) ／ [EX4](qa_v40_4/ex4_f124_gaze_shift_f14_to_f15.png)
- **ボード 10 点** — [前後比較](qa_v40_4/board_before_after.jpg) ／ [絵コンテとの比較](qa_v40_4/compare_s04_workshop_to_pad.jpg) ／ [近接](qa_v40_4/board_closeups.jpg) ／ [補足](qa_v40_4/board_extras.jpg) ／ [腕](qa_v40_4/board_arms.jpg) ／ [小物](qa_v40_4/board_props.jpg) ／ [まばたき](qa_v40_4/board_blink_strip.jpg) ／ [F16 → F17 の中間](qa_v40_4/board_f16_to_f17.jpg) ／ [F17 → F18 の遷移](qa_v40_4/board_transition.jpg) ／ [Scene 3 → 4 の接続](qa_v40_4/compare_s03_end_vs_s04_start.jpg)
- **記録** — [静止画のフレーム情報](qa_v40_4/qa_manifest.json) ／ [描画・ポーズ・接続の実測](qa_v40_4/qa_metrics.json)

生画像は Git 管理外の `.previs_colab_dist/s04-stills/v40_4_final2/`。元 ZIP の SHA-256 は `6295320eceebba4dc9d5e8c0e526367a94e32d152dce0e7d6d46059fcede281d`。アーカイブの整合性、掲載画像とボードのデコードを確認した。

### 12-5. 統括レビューと次の判断

- **Sol 6.2 Max の判定は PASS**。公開版 15 枚を個別サイズで、補助ボード 10 点も目視した。人物に対する設計図の正立、天板の半艶と控えめな長手方向の木目、F17 全面の紙と F18 の軸の一致を確認した。通常の 14 枚は Colab 生画像と SHA-256 が一致し、CU6 は 1080p からの既定の切り出しを確認した。
- **静止画で確認した残りの見え方** — F14 左端に移した革本の一部が入る。CU3／CU4 は定規の縁で鉛筆の芯先が少し隠れる。`f272` で移動中の定規が機体線の一部に重なり、`f304` で外れる。いずれも統括判定は提示可。 [近接ボード](qa_v40_4/board_closeups.jpg) ／ [F16 → F17 の中間](qa_v40_4/board_f16_to_f17.jpg)
- **実施した検証** — Python の構文、Colab 用シェル 2 本の構文、Scene 4 の `dry_run`、素材 63 件の SHA-256 と転送 ZIP の対象 25 件の照合、Colab L4 の静止画描画、接続の再計測、全ファイルの検品、Colab 停止。差分は Scene 4 の制作コード、記録、検証成果物に限定した。
- **承認後の判断** — `720p × 12fps` 試写と `1080p × 24fps` マスターは静止画承認待ち。試写前に月光の道の 2 状態の扱いを決め、カメラと小物の動きは試写で検品する。Flutter 一式（`bash tools/check.sh`）および iOS 実機の検証は今回の制作範囲外。

---

## 13. 付属品図面と確認用試写（`qa_v40_5`）

### 13-1. ユーザー指示と起点

`qa_v40_4` の設計図の向きと木目は、ユーザーから「いい感じ！」との評価。追加指示は、ロケットの付属品を同じニュアンスで描いた設計図を何枚か主図面の下にまばらに敷くこと。その後「終わったらそのまま720px12fpsの動画に進めて」との指示を受け、静止画の統括レビュー通過後に `1280×720・12fps` の試写を描画する。`1080p × 24fps` マスターは試写のユーザー確認後。

起点は `origin/develop` の `a27f1c8`、作業は Terra 6.1 High、統括は Sol 6.2 Max。通信アンテナの取付台、計器の取付枠、点検カバーを題材に原画 3 点を制作し、既存素材を含む 66 点を照合した。Drive 台帳も同じ 66 点に更新し、原画 3 点は Drive の SHA-256 がローカルと一致することを確認済み。 [原画と制作資産台帳](../../render-inputs.md#scene-4-の付属品図面qa_v40_5)

### 13-2. 先行描画と紙の配置

紙を下から、通信アンテナ取付台、計器取付枠、点検カバー、既存の軌道スケッチ、主図面の順に重ねた。付属品図面は主図面の左手前・左奥・窓側に振り分け、角度と紙の出幅をずらした。主図面と同じ経年表現のマテリアルで、付属品の線画を細く描いた。

Colab L4 の `v40_5_spot1` で F14〜F17、手元、真上、小物と切り替えの静止画計 10 枚を検証し、Sol 6.2 Max の先行レビューを通過。F14〜F16 は副図面の一部と天板の木目が見える。F17 は主図面が全面を覆い、前版 F17 との SSIM は `0.999408`。`f331 → f332` は `0.984961`、投影の軸・先端・根元は各 `0.0 px`。主図面の位置と手元の測定を確認した。

### 13-3. 最終静止画と接続の実測

Colab L4、Blender 4.5.17 LTS、Cycles OPTIX・OIDN、`S04_CHARACTER=v40`。`1280×720`・96 spp を基本に、CU6 は 1080p から切り出した。`S04_QA_REQUIRE_GLINT=0.47` を指定した `v40_5_final1` の最初の `f=1` は輝度 `0.50933439`。同じ実行から全 43 枚を回収し、Colab を停止して `No active sessions found on server.` を確認した。

| 項目 | `qa_v40_4` | `qa_v40_5` |
| --- | --- | --- |
| Scene 3 終端 → Scene 4 `f=1` の SSIM | `0.972236` | **`0.972231`** |
| F17 → F18 の軸・先端・根元の誤差 | 各 `0.0 px` | 各 **`0.0 px`** |
| `f331 → f332` の SSIM | `0.984789` | **`0.984962`** |

F15・F16 の鉛筆は両方とも紙の範囲内で、芯先から定規表面までは `0.49 mm`。比較元の `qa_v40_4` と同じ測定位置を用いた。 [静止画実測](qa_v40_5/qa_metrics.json) ／ [Scene 3 → 4 JSON](qa_v40_5/s03_to_s04_seam_metrics.json) ／ [F17 → F18 JSON](qa_v40_5/f331_to_f332_seam_metrics.json)

生画像は `.previs_colab_dist/s04-stills/v40_5_final1/`。元 ZIP の SHA-256 は `043adf4ebdfc29c9b27a5555243e2f336e1997d5a997c2b7880c842669af4d76`。同期した Python 差分 ZIP の SHA-256 は `787de40604afb8fabaecd55409d14884035bf396a850ca41ffb60c9500a00e31`。素材と台帳 66 点、Colab へ転送した 28 点、Python とシェルの構文、Scene 4 の `dry_run`、静止画とボードのデコードを確認した。

### 13-4. 静止画 15 枚と補助ボード

- **本編 5 枚** — [F14](qa_v40_5/kf_14_s04_workshop_to_pad.png) ／ [F15](qa_v40_5/kf_15_s04_workshop_to_pad.png) ／ [F16](qa_v40_5/kf_16_s04_workshop_to_pad.png) ／ [F17](qa_v40_5/kf_17_s04_workshop_to_pad.png) ／ [F18](qa_v40_5/kf_18_s04_workshop_to_pad.png)
- **近接 6 枚** — [CU1](qa_v40_5/cu1_f092_f14_profile_hairline_sideburn_gaze.png) ／ [CU2](qa_v40_5/cu2_f172_f15_brow_eyes_hairline_sideburn.png) ／ [CU3](qa_v40_5/cu3_f172_f15_pencil_grip_desk_contact.png) ／ [CU4](qa_v40_5/cu4_f256_f16_hands_ruler_blueprint_ink.png) ／ [CU5](qa_v40_5/cu5_f172_f15_eye_iris_skin_hairline_88mm.png) ／ [CU6](qa_v40_5/cu6_f404_f18_coast_dunes_vab_ocean_crop.png)
- **補足 4 枚** — [EX1](qa_v40_5/ex1_f040_f14_camera_retreat_after_f16.png) ／ [EX2](qa_v40_5/ex2_f080_f14_camera_prearrival.png) ／ [EX3](qa_v40_5/ex3_f114_blink_in_progress.png) ／ [EX4](qa_v40_5/ex4_f124_gaze_shift_f14_to_f15.png)
- **副図面と比較** — [副図面の重なり](qa_v40_5/board_accessory_sheets.jpg) ／ [前後比較](qa_v40_5/board_before_after.jpg) ／ [絵コンテ比較](qa_v40_5/compare_s04_workshop_to_pad.jpg)
- **近接と補助** — [近接](qa_v40_5/board_closeups.jpg) ／ [補足](qa_v40_5/board_extras.jpg) ／ [腕](qa_v40_5/board_arms.jpg) ／ [小物](qa_v40_5/board_props.jpg) ／ [まばたき](qa_v40_5/board_blink_strip.jpg)
- **接続** — [F16 → F17 の中間](qa_v40_5/board_f16_to_f17.jpg) ／ [F17 → F18](qa_v40_5/board_transition.jpg) ／ [Scene 3 → 4](qa_v40_5/compare_s03_end_vs_s04_start.jpg)
- **フレーム情報** — [静止画の一覧](qa_v40_5/qa_manifest.json)

### 13-5. 静止画の統括レビュー

Sol 6.2 Max が全 15 枚を個別に確認し、補助ボード 11 点を目視して PASS。F14〜F16 は副図面が不揃いにのぞき、F17 は主図面のみで `qa_v40_4` の F17 との SSIM は `0.999463`。点検カバーの図面は奥で一部が見える。公開用 14 枚は生画像と SHA-256 が一致し、CU6 は既定のクロップと画素が一致した。

`f272` では退く定規が機体線に一時重なり、`f304` で外れる。CU3・CU4 では芯先の一部が定規の縁に隠れる。いずれも提示可と判断した。静止画の回収と Colab 停止後、ユーザーの追加指示に従って `720p × 12fps` 試写へ進んだ。 [副図面ボード](qa_v40_5/board_accessory_sheets.jpg) ／ [中間フレーム](qa_v40_5/board_f16_to_f17.jpg)

### 13-6. 12fps 試写の描画条件

Scene 4 専用の `s04_preview_12fps.py` を `run_s04_stills_colab.sh preview` から起動する。動画を作る Blender プロセス自身が最初に `f=1` を描き、月光の道が `S04_QA_REQUIRE_GLINT=0.47` を満たした場合に同じプロセスで後続を描画する。24fps タイムラインの奇数フレーム `f1〜431` を12fps・18秒としてエンコードする。動画内で切り替えに隣接するフレームは `f331 → f333`。

初回 `v40_5_previs1` は `f=1` の月光輝度 `0.431900` で判定終了。`v40_5_previs2` は輝度 `0.505485` で通過したが、16 spp の `f=1` を早期回収して測ると Scene 3 との SSIM は `0.962170`（平均輝度差 `-2.82%`）。この実行を中断し、Colab L4 を停止してアクティブ 0 件を確認した。

冒頭 `f1〜31` と切り替え周辺 `f303〜351` は静止画相当の `96 spp`・適応しきい値 `0.01`・`ACCURATE` で描く。通常区間は試写プロファイルの `16 spp`・しきい値 `0.04`・`FAST`。各境界に32フレームの区間を設け、サンプル数と適応しきい値を段階的に変える。次の実行でも実際の `f=1` を先に回収し、Scene 3 との接続を再計測する。

高品質区間を入れた `v40_5_previs3` は、同一プロセスの `f=1` で月光の輝度 `0.50933268`。Scene 3 終端との SSIM `0.972232`・平均輝度差 `-2.21%`、`qa_v40_5` の静止画 `f=1` との SSIM `0.999893` を確認し、本描画へ進んだ。

### 13-7. 完成した試写と実ファイルの検証

`v40_5_previs3` の本編を `1280×720・12fps・18.00 秒` の MP4 に出力。H.264、`yuv420p`、`+faststart`、音声トラックなし。全 `216` コマを 作業 Mac と Colab の FFmpeg でデコードし、PTS が `0/12〜215/12 秒` で連続、216 枚ともハッシュが異なることを確認した。MP4 を回収後に専用 Colab L4 を停止し、セッション一覧で `No active sessions found on server.` を確認した。

- **MP4** — `.previs_colab_dist/s04-stills/v40_5_previs3/dear_mars_scene4_720p_12fps_previs.mp4`、`8,478,326 bytes`、SHA-256 `a844a4549060859e6db178b570504708bf79f988e5ed00e39a95c2c5e1c4e659`。
- **回収 ZIP** — `.previs_colab_dist/s04-stills/v40_5_previs3.zip`、SHA-256 `936dee86ab87853d4ec4efab199efc4614ce8d766d1df7f44dee8b0c9f3f8715`。
- **測定データ** — 試写と同じフォルダに `ffprobe.json`、`framemd5.txt`、`preview_verify.json`、`glint.json`、`stop.log`。作業 Mac でデコードしたコマと再計測は `.previs_colab_dist/v40_5_video_verify/` の `mp4_frames.jpg` と `decoded_metrics.json`。

| 試写の接続 | デコード前の描画画像 | MP4 をデコードした実画像 |
| --- | --- | --- |
| Scene 3 終端 → Scene 4 冒頭 `f=1` | SSIM `0.972232`、輝度差 `-2.21%` | SSIM `0.970155`、輝度差 `-3.03%` |
| 図面 → 発射台の切り替え、12fps 上で隣り合う `f331 → f333` | SSIM `0.992707`、輝度差 `+0.07%` | SSIM `0.982890`、輝度差 `+0.15%` |

静止画の `f331 → f332` は SSIM `0.984962`、投影の軸・先端・根元は各 `0.0 px`。

### 13-8. 試写の統括判定とユーザー確認

Sol 6.2 Max は配布予定と同じ SHA-256 の MP4 を独立に全 216 コマデコードし、連番、両接続、デノイズ設定の切り替え、手元と副図面を目視して **PASS**。意図したディゾルブ以外の大きな跳びや暗転は見当たらない。副図面は机に留まり、F17 の真上では主図面だけが画面を覆う。

約 `11.25〜12.6 秒` の定規の退避では、定規が機体線に一時かかり、手が画外に出たあともわずかに動いてから画角を外れる。試写の確認に支障がないと判定した。ユーザーが 720p 試写を確認する。`1080p × 24fps` マスターは試写の承認後。Flutter 領域は差分ゼロで、Flutter 一式と iOS 実機の検証は今回の対象外。

## 14. 試写を受けたカメラと製図動作の修正（`qa_v40_6`）

### 14-1. 着手と確認項目

`v40_5_previs3` のユーザー確認を受け、`origin/develop` の `4cd23ad` から着手。Terra 6.1 High が制作し、Sol 6.2 Max がレビューする。Colab L4 の静止画は `S04_CHARACTER=v40` と `S04_QA_REQUIRE_GLINT=0.47` を使用する。Drive と同じ素材 66 点を SHA-256 で照合済み。

- 月からの引きは顔と顎に当てた手が見える位置で右に回り、左肘が天板に接する箇所を画角から外す。書き始めの従来の位置を通り、左肩越しから図面のアップへつなぐ。
- 左手で定規を置いて押さえ、右手で鉛筆を使う。道具の移動は時間で分け、描線中の定規は固定する。視線と体の動きを自然な速さに調整する。
- 窓に人物がうっすら映るようにする。右手側に既存モデルの二冊を少しずらして重ねる。
- 静止画の `f=1` で Scene 3 → 4 の SSIM 約 `0.972`、`f331→f332` で SSIM `0.98` 以上と軸・先端・根元の投影誤差各 `0.0 px` を再確認する。統括確認後に `1280×720・12fps` の試写を制作する。

### 14-2. 先行描画での確認

Colab L4 の `v40_6_spot1` の F14 で、月と顎を支える左手、寄った横顔を確認した。左肘のメッシュ最下点は天板から `+1.5 mm` で、天板に接する位置は本編の画角外。研究者の右奥に既存 GLB の二冊が見える。頂点の投影では、天板に収めた状態で本は F17 の画角から約 `22 mm` 離れる。窓の人物反射は `10%` の試し描きで輪郭が目立ったため、`6.5%` の候補で見え方を確認する。

先行版は、左手と定規が配置時におおむね `0.4〜1.5 mm` まで近づき、定規を `f140〜280` で固定した。一方、`f150` で右指と鉛筆が約 `85 mm` 離れていた。道具と手の独立した補間を見直し、拾う場面、描線、片付けを再検証する。

ユーザーは先行静止画を確認し、顎に手を当てているときの右手が不自然に見えるため、握った形にするよう追加で指定した。F14 の右手と、鉛筆を取るときに手を開く動きを確認する。

`v40_6_spot4` の右拳は、親指先が下に突き出して紙を突くように見えた。ユーザーの指摘を受け、親指を畳んだ指の外側に沿わせる。F14 の本編と右手の寄りで再確認する。窓の `6.5%` の反射は月と海面を読み取れる強さだった。定規を片付ける際の左指の計測点から道具表面までの距離は `f290 / f300` でともに約 `0.56 mm`。描線中の芯先から定規の縁までは約 `0.70 mm`。

ユーザーは先行静止画の突き抜けを指摘し、これを最優先の検品項目とした。頬杖、鉛筆を拾う場面、描線、片付けの中間コマで、紙と天板に対する手・袖・道具の関係を確認する。拳の外側に添う親指と開き始めの向きを、実写と作画資料に照らす。 [エモリアの手の実写資料](https://note.com/emoria_inc/n/nba684145b969) ／ [PoseMaker の握り拳](https://posemaker.org/hand-pose/fist) ／ [Sherwood Forest Hospitals の手の写真](https://www.sfh-tr.nhs.uk/media/stkjvbfk/pil202607-05-ule-upper-limb-exercises.pdf#page=4)

`v40_6_spot5` で F14 の右袖の天板への入り込みを `22.9 mm` から `0 mm` に解消した。右拳の親指を外側へさらに寄せる。拾うときと置くときには手と天板の干渉が残り、定規を戻すときは左手首が過度に曲がった。道具に追従させる手首の向きと指の接点を見直す。

### 14-3. 手元と衣服の中間コマ検証

`v40_6_spot8` 以降は、鉛筆を取るときの摘みと製図時の三指の握りを分けた。`f140` で右指が軸を摘み、`f150` では芯先を紙から上げたまま、左手が定規を押さえている。書き終えた右手は鉛筆を持ち上げて脇に止め、左手が定規を片付けてから鉛筆を画外へ引く。統括は主要中間コマと `f331→f332` の SSIM `0.984967` を確認した。

`v40_6_spot9` では `f92〜316` の 225 コマを走査し、左右の手と腕を構成する頂点の天板への貫通はゼロ。顎から左手を離す途中の `f110` の左手首を `59.7° → 20.0°` に調整し、摘み始めの右手首は `12.0°`。右拳の親指は、先端がカメラに向いた候補を採用せず、関節ごとに角度を付けて小指側を机に置く形を確認する。

### 14-4. 採用候補の描画

`v40_6_final1` の F14 は、月からの引きを従来より `29 cm` 手前で止め、右へ向いた `28 mm` のレンズで横顔・月・顎を支える左手を見せる。右手は小指側を紙に置き、曲げた指の外側に親指を沿わせた。既存の革本二冊は右奥に積み、窓には研究者がうっすら映る。視線は `f100〜110` で図面へ移し、従来の書き始めの構図から左肩越しと紙のアップへ進む。

同じ描画プロセスの `f001` は月光の測定値 `0.509335` で閾値 `0.47` を通過し、Scene 3 終端との SSIM は `0.972235`。F14 の右拳と反射、左肘の接地点が画角外にあることを統括が先行確認した。手と腕は `f92〜316` の 225 コマで天板内に入る頂点がゼロ。残りの静止画と両接続を検証する。

### 14-5. 静止画と補助ボード

Colab L4／OptiX の `v40_6_final1` で生画像 62 枚、反射を調整した `v40_6_reflection1` で追加確認の 9 枚を回収した。公開用 15 枚は `final1` の 14 枚と `reflection1` の EX1 を採用した。公開用のうち通常の 14 枚は出典の生画像とハッシュが一致し、CU6 は元の 1080p の静止画から既定の範囲を切り出した。補助ボード 13 点を生成した。描画の回収後に使用した Colab L4 を停止し、`No active sessions found on server.` を確認した。

| 確認項目 | 実測 |
| --- | --- |
| Scene 3 終端 → Scene 4 `f=1` | SSIM `0.972240`、月光の道の輝度 `0.509335`、全体の平均輝度差 `−2.21%` |
| F17 → F18 `f331→332` | SSIM `0.984966`、軸・先端・根元は各 `0.0 px` |
| 頬杖から退避まで `f92〜316` | 225 コマで左右の腕・手の頂点と天板の貫通 `0 mm` |
| 道具と指の接触 | 摘み始め `f140` で右の指骨の計測点から鉛筆表面まで `1.71 mm`。定規退避の `f290 / f300` は左の指骨から定規表面まで各 `0.52 mm` |
| 描線と道具の順序 | `f140〜280` で定規の位置・回転は固定。芯先は `f172 / f256` で紙メッシュ面から各 `1.21 mm`、定規の縁から各 `0.70 mm`。`f280〜300` は鉛筆の位置を保ち、左手で定規を退けた。 |

- **主要 5 枚** — [F14](qa_v40_6/kf_14_s04_workshop_to_pad.png) ／ [F15](qa_v40_6/kf_15_s04_workshop_to_pad.png) ／ [F16](qa_v40_6/kf_16_s04_workshop_to_pad.png) ／ [F17](qa_v40_6/kf_17_s04_workshop_to_pad.png) ／ [F18](qa_v40_6/kf_18_s04_workshop_to_pad.png)
- **近接 6 枚** — [CU1](qa_v40_6/cu1_f092_f14_profile_hairline_sideburn_gaze.png) ／ [CU2](qa_v40_6/cu2_f172_f15_brow_eyes_hairline_sideburn.png) ／ [CU3](qa_v40_6/cu3_f172_f15_pencil_grip_desk_contact.png) ／ [CU4](qa_v40_6/cu4_f256_f16_hands_ruler_blueprint_ink.png) ／ [CU5](qa_v40_6/cu5_f172_f15_eye_iris_skin_hairline_88mm.png) ／ [CU6](qa_v40_6/cu6_f404_f18_coast_dunes_vab_ocean_crop.png)
- **補足 4 枚** — [EX1](qa_v40_6/ex1_f040_f14_camera_retreat_after_f16.png) ／ [EX2](qa_v40_6/ex2_f080_f14_camera_prearrival.png) ／ [EX3](qa_v40_6/ex3_f114_blink_in_progress.png) ／ [EX4](qa_v40_6/ex4_f106_gaze_shift_f14_to_f15.png)
- **演出と前後比較** — [月から頬杖と右拳](qa_v40_6/board_window_and_fist.jpg) ／ [左手の定規と右手の鉛筆](qa_v40_6/board_drafting_steps.jpg) ／ [絵コンテとの比較](qa_v40_6/compare_s04_workshop_to_pad.jpg) ／ [前回の静止画との比較](qa_v40_6/board_before_after.jpg)
- **近接と机上** — [近接](qa_v40_6/board_closeups.jpg) ／ [補足](qa_v40_6/board_extras.jpg) ／ [両腕](qa_v40_6/board_arms.jpg) ／ [まばたき](qa_v40_6/board_blink_strip.jpg) ／ [机上の小物](qa_v40_6/board_props.jpg) ／ [副図面](qa_v40_6/board_accessory_sheets.jpg)
- **接続** — [左肩越しから図面の真上へ](qa_v40_6/board_f16_to_f17.jpg) ／ [図面から発射台](qa_v40_6/board_transition.jpg) ／ [Scene 3 終端から Scene 4 冒頭](qa_v40_6/compare_s03_end_vs_s04_start.jpg)
- **フレーム情報と実測** — [静止画一覧](qa_v40_6/qa_manifest.json) ／ [手と腕・カメラ・道具の実測](qa_v40_6/qa_metrics.json)
- **生画像と停止ログ** — `.previs_colab_dist/s04-stills/v40_6_final1/`。回収 ZIP の SHA-256 は `c64c3fd4b9848b8748f410d32083b56be6396619cd65288ac1d2a82753458a90`。描画前の同期用 Python ZIP は `514cddcfe3188e621a3fb0b50cdd82112f208f5d852962e4cd67ae7832920329`。

### 14-6. 窓が見えてから反射が現れるように補正

統括レビューで、木枠が入る前の `f040` に映った人物像を指摘された。窓ガラスの反射を `f46` まで抑え、木枠が見えてから `f72` にかけて立ち上げた。`v40_6_reflection1` の `f040 / f046 / f060 / f072` で、月と海から窓の内側の映り込みへ移る様子を確認した。窓が十分見える EX2 と F14 は `final1` と比較して SSIM がそれぞれ `0.999948 / 0.999949`。反射の補正がかかる公開静止画 EX1 を差し替え、他の静止画は `final1` の対応画像を使った。接続ボードと反射の中間コマは `reflection1` の実画像を使用した。 [反射の連続](qa_v40_6/board_window_and_fist.jpg) ／ [各静止画の出典](qa_v40_6/qa_manifest.json)

`reflection1` は `.previs_colab_dist/s04-stills/v40_6_reflection1/`。回収 ZIP の SHA-256 は `7180eb7e2171168fc14f7e64b8609bafafe63f3863bf7d9c1797105446bd89e8`。検証後に L4 を停止し、アクティブ 0 件を再確認した。

天板への `0 mm` は左右の手・腕の 225 コマ走査の結果。既存の胴体等と天板裏の重なりは全身計測の `f92` で残る（局所位置 `x=.501 / y=.491 / z=.724 m`）。統括は頬杖、視線を落とす `f120`、製図、カメラ上昇時の机右縁を目視し、天板が胴や衣服を遮ることを確認した。

Sol 6.2 Max は最終公開用の 15 枚と補助ボード 13 点、両接続、元画像との対応を目視および計測で確認し、静止画を **PASS** と判定した。

### 14-7. 720p・12fps 再試写

統括レビュー後に、ユーザーの指示に従って 18 秒の再試写を Colab L4 で制作する。確定した静止画と同じ Scene 4 ソースを使用する。`S04_CHARACTER=v40`・`S04_QA_REQUIRE_GLINT=0.47`。24fps のタイムラインから奇数コマを描画し、`1280×720・12fps` の H.264 MP4 に出力する。

`v40_6_previs1 / previs2` は先頭コマの月光が `0.436765` 前後で、設定どおりそこで終了した。`v40_6_previs3` は同一プロセスの先頭コマで月光 `0.509336` を測定し、Scene 3 終端に対する SSIM `0.972234`、全体の平均輝度差 `−2.21%` を確認した。このプロセスで本編の描画を継続する。Colab に同期した Python ZIP の SHA-256 は `e77cc498a100e117591f94b68b40f25c02614c8e2e9c0a56c553e907acaaff4b`。

先行回収した実試写フレーム `f039 / f047 / f061 / f073` の反射の立ち上がり、`f139 / f145 / f155` の鉛筆の拾いと向きの移行、`f255` の左肩越しの製図を統括が目視した。12fps で隣り合う描画画像 `f331→f333` は SSIM `0.992714`。残りを描画し、エンコード後の MP4 でも照合する。

### 14-8. 完成した再試写と実ファイルの検証

`v40_6_previs3` は `1280×720・12fps・18.00 秒`。H.264、`yuv420p`、`+faststart`。Colab と作業 Mac の FFmpeg で実 MP4 をデコードし、216 コマすべてのハッシュが異なり、PTS が `0/12〜215/12 秒` で連続することを確認した。

| 試写の接続 | デコード前の描画画像 | MP4 をデコードした画像 |
| --- | --- | --- |
| Scene 3 終端 → Scene 4 冒頭 `f=1` | SSIM `0.972234`、輝度差 `−2.21%` | SSIM `0.970156`、輝度差 `−3.04%` |
| 図面 → 発射台、12fps 上の隣接コマ `f331→f333` | SSIM `0.992714`、輝度差 `+0.06%` | SSIM `0.983604`、輝度差 `+0.09%` |

- **MP4** — `.previs_colab_dist/s04-stills/v40_6_previs3/dear_mars_scene4_720p_12fps_previs.mp4`、`8,175,384 bytes`、SHA-256 `2bbc42dd07d75f7fdb86ef8e65d86e34c95da653b71f5a59a06e87bce42d1243`。
- **回収 ZIP** — `.previs_colab_dist/s04-stills/v40_6_previs3.zip`、SHA-256 `d0c9f2c289442685f01258da9f77c8493cb4a433bb3a3378b77f68c62d47b33a`。MP4 を回収した後、使用した L4 を停止し、`No active sessions found on server.` を確認した。
- **測定データ** — 試写と同じフォルダに `ffprobe.json`、`framemd5.txt`、`preview_verify.json`、`glint.json`、`stop.log`。作業 Mac でデコードしたコマ、比較ボード、再計測は `.previs_colab_dist/v40_6_video_verify/` の `mp4_frames.jpg` と `decoded_metrics.json`。
- **その他の検証** — 素材 66 件の SHA-256、同期した Python 5 本との一致、Python・シェル構文、Scene 4 の `dry_run`、公開静止画とボードのデコードを確認した。作業の対象は OP の制作コードと検証成果物で、Flutter 一式および iOS 実機の検証は対象外。

### 14-9. 試写の統括判定

Sol 6.2 Max は同じ SHA-256 の配布予定 MP4 を独立にデコードし、通しと手元の連番を **PASS** と判定した。窓枠の後に映り込みが現れ、月を見る横顔と机に置いた右拳が続く。左手で定規を置いて固定し、右手で鉛筆を摘んで上げ、左肩越しの描線から図面のアップへ移る。鉛筆を止めてから定規を退ける順序を確認した。

約 `12.0〜12.2 秒` では、左手が画角外へ出た間に、退く定規の先が図面の機体線下部を一瞬よぎる。実測では左手が定規に追従している。ユーザーがこの再試写を確認し、`1080p × 24fps` マスターは再試写の承認後に進める。

## 15. Scene 4 マスターの制作

### 15-1. 試写の承認と制作資料の同期

2026-12-11 にユーザーが `v40_6_previs3` を承認し、最新の `develop` と Google Drive へ反映してから 1080p・24fps のマスターを描画するよう依頼した。作業起点の `origin/develop` は `deabd451a0176790c10f02083e7483f253a5cec5`。Terra 6.1 High が描画を担当し、Sol 6.2 Max が実ファイルを独立検証する。

- **承認済み試写** — `dear_mars_scene4_v40_6_720p_12fps_previs.mp4`、`8,175,384 bytes`。ローカルと Drive の SHA-256 は `2bbc42dd07d75f7fdb86ef8e65d86e34c95da653b71f5a59a06e87bce42d1243` で一致。 [Drive で再生](https://drive.google.com/file/d/1rMJXBI-mMSxJiNkmFaKoGDWIwX0tSwLP/view?usp=drivesdk)
- **静止画と検証ボード** — `dear_mars_scene4_qa_v40_6.zip`、`22,419,760 bytes`。静止画 15 枚、補助ボード 13 点、計測 JSON 4 点。ZIP の展開検査を行い、ローカルと Drive の SHA-256 は `1a6d2652318fca0336be9aa7a053acbb58a5a2c873c76fe9b79d12479359ce2e` で一致。 [Drive の ZIP](https://drive.google.com/file/d/1-wencDA-DulRyvZvjGqHi5CYwtVQ_mvj/view?usp=drivesdk)
- **素材** — ローカル 66 件を `tripo_blender.sha256` で照合。Drive の `tripo_blender_SHA256SUMS.txt` とローカル台帳の相対パスをそろえて比較し、同じ 66 件を指すことを確認した。 [素材と復元手順](../../render-inputs.md)

### 15-2. マスターの描画条件

Colab L4 で `1920×1080・24fps` の `f001〜f432` を描画した。初版は H.264・CRF 14・`yuv420p`・`+faststart`。採用書き出しは §15-7 に記載する。通常は 48 spp、冒頭 `f001〜f031` とマッチカットの前後 `f303〜f351` は 96 spp。前後の 32 コマでサンプル数と適応閾値をなだらかにつないだ。先頭の実画像で月光の道の輝度を確認し、同じ Blender プロセスで全編を描画した。 `S04_CHARACTER=v40`、`S04_QA_REQUIRE_GLINT=0.47`。

初回起動は `S04_CHARACTER=v40 S04_ENV="S04_QA_REQUIRE_GLINT=0.47" bash tools/previs_onecut/v4/run_s04_stills_colab.sh master v40_6_master1`。MP4 を全コマデコードし、フレーム時刻・解像度・尺・固有コマ数、両接続、右拳と製図の動きを確認する。

### 15-3. 1080p の冒頭と Scene 3 の接続

初回の `v40_6_master1` は、実 1080p の `f001` で月光の道の輝度 `0.515982` を測定した。Scene 3 終端との SSIM はネイティブ 1080p で `0.962863`、従来どおり 720p にそろえて `0.964402`。試写と比べて、空の SSIM は `0.989482 → 0.992061`、海は `0.954987 → 0.936744`。海の平均輝度差は `−0.92% → −0.03%` で、差分は主に高解像度の月光帯に出た細かな波の反射だった。本編の描画を中断し、先頭コマを保存した。

1920×1080 の同一フレーム内で海面をわずかに整える。画面上部 648 行は元の画素を使い、`y=648〜700` で下部に向けて強さをなだらかに上げる。海の最大補正は Gaussian `σ=1.3 px`。`f001〜f016` の後に滑らかに弱め、`f032` でゼロにする。初回の実画像で補正後の SSIM はネイティブ `0.972327`、標準の 720p 比較で `0.972306`。輝度は `0.515982 → 0.515823`、上部 648 行の画素は一致した。Sol 6.2 Max が処理と再開条件を確認した。次の描画では同一プロセスで描いた実フレームの補正前後を照合する。

環境構築時、従来の SVS ホストへの月面テクスチャ取得がタイムアウトした。NASA Science 公式配布から代替取得し、ローカルと Colab で色 `lroc_color_poles_4k.tif`（`918649a7f8ed2f1329b2cd95bb0d25483befdcb60ae1a66db681a637cc21344f`）、標高 `ldem_4.tif`（`330afa2556a86fd05ac6ba2f912f246600fdade35de2a0d90593d50d07b01b65`）の SHA-256 一致を確認した。試写・マスターとも Blender 4.5.17 LTS（`2f5ec98689b8`）と NVIDIA L4／OPTIX。 [NASA CGI Moon Kit](https://science.nasa.gov/svs/cgi-moon-kit/)

### 15-4. 本描画の先頭確認

描画ソースは `94ebd61f6142202bd7ac891fa4d8bbff7231ea64`。描画時の制作コード ZIP の 77 件をこのコミットの内容と照合した。描画時の ZIP は `62,485,832 bytes`、SHA-256 `b78317f9b2c05f9d1fa9c4816e852a108d9df28018b5e55245fc82630bdd9148`。現行の保管物は採用の書き出し条件に合わせた §15-7 の ZIP。

`v40_6_master2 / master3` は先頭の月光 `0.440419` で、しきい値どおり自動終了した。`v40_6_master4` は同じ Blender プロセスの `f001` で補正前 `0.515981`、補正後 `0.515821`。上部 648 行の画素一致、Scene 3 終端との SSIM `0.972330`（ネイティブ）・`0.972309`（標準 720p）、平均輝度差 `−1.73%` を確認した。Sol 6.2 Max は実画像と計測を独立確認して冒頭を PASS と判定した。このプロセスでマスターの描画を継続する。

### 15-5. 本描画中の先行検品

- 海面処理の終わりを `f016 / f031〜033` の実 1080p で確認。終端前後の月光の道の平均輝度は `0.527543 → 0.528422 → 0.526114`。Sol 6.2 Max は等倍で段差が目立たず、窓枠が入る前に処理が終わることを確認した。
- `f047 / f073 / f092` では木枠が見えてから人物の反射が出る。月を見る横顔、左手の頬杖と画角外に収まる左肘、机に添えた右拳と親指、奥の二冊を確認した。`f092` は公開静止画との 720p 換算 SSIM `0.991583`。
- `f145 / f154` では、左手で定規を押さえたまま、右手で横置きの鉛筆をつまんで作図の向きへ起こす。紙・手・袖・鉛筆の接触を等倍で目視した。720p 静止画 `v40_6_final1/f145.png` と `f154.png` との SSIM は `0.989359 / 0.988926`。最終 MP4 では描線と退避を連番で確認する。

### 15-6. 左肩越しと図面から実機への接続

`f256` の実 1080p を等倍で検品し、左肩越しの構図、木目、付属図面、左手で押さえた定規、右手の鉛筆を確認した。芯先の一部は指の影に入るため、紙との距離は既存の計測と連番で判断する。`f300` では手と長定規・鉛筆が画外に移り、主図面と付属図面を読める。720p 静止画 `v40_6_final1/f300.png` との SSIM は `0.991819`。

同じマスタープロセスの生画像 `f331→f332` は SSIM `0.982238`（ネイティブ 1080p）・`0.983577`（標準 720p）。平均輝度差は `+0.16%`、投影軸・先端・根元は各 `0.0 px`。Sol 6.2 Max は実画像で図面上のロケット線と注記の切替を確認し、原画の接続を PASS とした。

### 15-7. 採用マスターの検品と保管

`v40_6_master4` の同じ 432 枚から、採用 MP4 を Colab L4 で書き出した。H.264 High、8 bit 4:2:0、CRF 8、BT.709 の色変換と sRGB の伝達特性、フルレンジ、`+faststart`、音声 0 ストリーム。Sol 6.2 Max は FFmpeg と macOS AVFoundation の両方で全 432 コマが固有で連続することを確認し、**PASS** とした。実 MP4 は `1920×1080・24fps・18.00 秒`、PTS は `0〜431/24 秒`。Drive からメタデータを読み戻し、サイズ `95,627,526 bytes` と SHA-256 `c2c5d7f29135c62a36324ec0011867117f3d7abf542a8d2f25a6c2613a1aff90` がローカルと一致した。 [完成動画（Drive）](https://drive.google.com/file/d/1eF4XwE_jQJi-xPr9r1bjD2KeKiUpxivl/view?usp=drivesdk)

| 比較 | ネイティブ 1080p SSIM | 標準 720p 換算 SSIM |
| --- | --- | --- |
| Scene 3 終端の原画 → Scene 4 先頭の原画 | 0.972330 | 0.972309 |
| Scene 3 終端の原画 → Scene 4 採用 MP4 の先頭 | 0.970733 | 0.970947 |
| Scene 3 採用 MP4 の終端 → Scene 4 採用 MP4 の先頭 | 0.967188 | 0.968911 |
| `f331→f332` 原画 | 0.982238 | 0.983577 |
| `f331→f332` 初版 MP4 | 0.974299 | 0.978959 |
| `f331→f332` 採用 MP4 | 0.978871 | 0.981336 |

図面のロケットと実機の軸・先端・根元の投影誤差は各 `0.0 px`。採用版と初版の各コマの平均輝度差は最大 `0.001949`（0〜1）。AVFoundation と FFmpeg の代表 18 コマ間 SSIM は `0.998756` 以上。Scene 3 の実 MP4 との接続で全画面の平均輝度差は `−1.37%`。旧 Scene 3 の月光の道は終端の 1 コマで前コマより暗くなる。両マスターをデコードした実画像で月と水平線の位置を照合した。 [計測 JSON](master_1080p/master_decoded_verify.json) ／ [冒頭の比較](master_1080p/compare_s03_end_vs_s04_start.jpg)

全編と等倍の実コマで、窓の反射、月を見る横顔、右拳と親指、定規の配置と固定、鉛筆の持ち上げ・描線、左肩越し、図面と発射台、日の出の終端を確認した。約 `12.0〜12.2 秒` では、左手が画角外になったあとに退く定規の先が一瞬だけ機体線に重なる。天板裏と胴・衣服の既存の重なりは画面から隠れる。画面に見える手・袖・道具の接触部も連続コマで目視した。 [完成 MP4 のコンタクトシート](master_1080p/master_contact_sheet.jpg) ／ [絵コンテ比較](master_1080p/compare_s04_workshop_to_pad.jpg)

- **検証 ZIP** — `25,146,939 bytes`、SHA-256 `bc8a1965543239d0bb09b3bbb5ef71016ba0814e3b8fd3e2523da7ce00e40115`。キーフレーム `kf_14.png〜kf_18.png`、冒頭、切替の両原画、`scene4_last.png`、終端メタデータ、MP4 のフレーム検証、停止ログを収録。`s04_from_base.patch` を `deabd45` に適用できることを検証した。パッチの SHA-256 は `476985ec524e7e9bd4ba9a143f023674395685c2ecbfa88a4b6c5c6350d299f6`。 [検証 ZIP（Drive）](https://drive.google.com/file/d/113AqeP5YJTJEOmFqpxqkukU-V4uU-XVE/view?usp=drivesdk) ／ [終端の引き継ぎ](master_1080p/endpoint.json)
- **制作コード ZIP** — 採用書き出しを再現する `35385c383424b91790827cdbed33997b90e09c9a`。収録 77 件は Git の内容と照合。`62,486,092 bytes`、SHA-256 `b391b460542cc517e38e11c8ce510f1e9701f0b13a1d376a7a68770f0572a05d`。 [制作コード ZIP（Drive）](https://drive.google.com/file/d/1gPkkJ1T4PjFGXeJ5Ib0j9bdofkgIG1mw/view?usp=drivesdk)
- **停止と実施範囲** — 専用 Colab L4 を停止し、`No active sessions found on server.` を確認した。素材 66 件の SHA-256、Python 41 本とシェルの構文、ZIP の展開、ネイティブ PNG と MP4 のデコード、両接続、配布ファイルの Drive 上の SHA-256 を照合した。Flutter・iOS の検証は今回の制作範囲外。

## 16. 左腕と製図動作の追加修正

2026-12-11、完成した 1080p マスターを見たユーザーから、書き始めに左手が体に埋まり、腕が回る不自然な動きの修正を依頼された。定規と鉛筆を構えた後も体は自然に少し動いてよい。描線中は定規を固定し、鉛筆を浮かせた休止中の定規の置き直しは可能。起点は `origin/develop` の `35f4647`。従来マスターと試写は履歴として保持する。

### 16-1. 修正前の再現と資料

実マスターの偶数コマを含む連番で、`f103` に袖の裂けが現れ、`f104〜110` の左上腕がベストに消え、`f104〜113` に掌が体幹付近で大きく返る。旧計測では `f110→119` に左肘が約 32.6 cm 動き、`f160/172` は肩・肘・手首・頭の座標が丸め精度で同値だった。天板に腕が入らないことだけでは胴体との干渉や不自然な回転は検出できない。Colab で変形後メッシュの腕・手と胴の表面交差、手首の姿勢変化、前腕回転、肘角、天板との関係を全対象コマおよび問題区間の中間時刻で診断する。表面交差検査には閉じ込めを完全に検出できない限界があり、複数方向の画像と併用する。

[Manchester Metropolitan University の実演](https://watchmedoit.mmu.ac.uk/2024/04/18/using-a-ruler-dyspraxia-movement-skills/)を実視聴した。右利きの例では `0:10〜11` に左手の親指・人差し指が離れた位置で定規を押さえ、`0:14〜17` は左手で固定して右手の鉛筆を縁に沿わせ、`0:20` 以降に鉛筆を浮かせて定規を動かす。俯瞰のため肩・胴の可動域はこの映像から断定しない。[NASA の可動域資料](https://www.nasa.gov/wp-content/uploads/2023/04/ochmo-std-100.1a.pdf#page=82)の肘屈曲 135〜150°、前腕回内・回外 80〜90° は限界の参考であり、作業中の目標角ではない。[OSHA の座位作業姿勢](https://www.osha.gov/etools/computer-workstations/positions)を参照し、肩を緩め、肘を体側近くに置き、手首を前腕に近い向きとする。

次に、旧版の全コマ診断で問題を検出し、左腕の軌道と肘の曲がる側を連続させる。定規と描線の接触、腕・胴体の干渉、両接続を検証し、短区間の統括 PASS 後に 720p・12fps の全尺試写を作る。今回の新規 1080p マスターは制作しない。


### 16-2. 修正と短区間の検証

左手を顎から体の前方へ離して机へ降ろし、肘の曲がる側を保つ。定規は左手で押さえ、右手で鉛筆を持ち、描線中は定規を静止。芯の着地と体幹・肩の小さな荷重移動を加えた。描線後は芯を持ち上げてから鉛筆を側方へ移し、左手で定規を退ける。前後の図面とカメラの接続位置は保つ。

修正前の同一検査では f103 左の腕と胴に404ペア、f104.5→105の肘の曲げ面は約927°/秒、f110→119に肘が32.6cm横移動。修正候補の `v40_7_spot7` は f92〜331 の24fps全コマと f100〜141 の半コマ計282サンプルで、f103以降の手指・前腕と胴の表面交差、左右腕同士の表面交差が0。左離脱の掌最大約276°/秒、肘の曲げ面約144°/秒。腕・手の天板への入り込みは f92〜316 の全225コマで検出なし。f136 右手首の前腕軸との差は6.25°。変形後の粗メッシュを使う表面交差は密閉体の内外を保証せず、肩の付け根は接続面を除外する。上腕中心軸と開放胴面の符号付き距離も参考値で、異なる方向の実画像を併用する。

f92 の頬杖の手指と顎・首の意図した接触、および上腕の袖とベストの布同士の表面交差は残る。布を消す局所補正は採用していない。Sol 6.2 Max は低い左右別角と本編画角を確認し、見える袖の消失や穴はなく腕本体の食い込みも見当たらないと判定した。

`v40_7_spot8` は同一プロセスの月光 0.509337 で描画。Scene 3→4 冒頭 SSIM 0.972237、低解像度の f331→332 SSIM 0.986746、投影軸・先端・根元は各0.0px。旧1080との全偶数フレームを含む f100〜120 の24fps短尺と、f154〜178 の24fps短尺を Sol 6.2 Max が独立に再生し PASS。後者は鉛筆の着地、肩と肘の小さな動き、左手の定規保持を確認した。短尺回収後に Colab L4 を stop し `No active sessions found on server.` を確認。短尺の実行入力、静止画、計測JSONおよび停止ログは `.previs_colab_dist/s04-stills/v40_7_spot7/`、`v40_7_spot8/` と `.previs_colab_dist/s04-motion-v7/` に保管。

同じ演技コードで別L4セッションの `v40_7_previs1` を制作した。結果は次節。旧試写と1080マスターは履歴として保存し、新規1080pは制作しない。


### 16-3. 720p・12fps 全尺試写の検品と保管

`v40_7_previs1` は 1280×720・12fps・18.00秒、H.264/yuv420p。Colab で元フレーム216枚を描画し、同じ Blender プロセスの f001 月光は 0.509338（閾値0.47）。FFmpegで独立に全216コマをデコードし、216固有・PTS連続を確認。Sol 6.2 Max は顎からの離脱、定規の保持、描線、鉛筆の持ち上げ、定規退避、切替を全編目視して **PASS**。この修正版のユーザー確認は未了。

| 比較 | SSIM |
| --- | ---: |
| Scene 3 終端原画 → 全尺 f001 原画 | 0.972237 |
| Scene 3 終端原画 → 全尺 MP4 の先頭 | 0.970143 |
| 短尺原画 f331 → f332（640×360・12spp） | 0.986746 |
| 全尺原画 f331 → f333（720p） | 0.992712 |
| 全尺 MP4 デコード f331 → f333 | 0.982649 |

f331→332 の投影軸・先端・根元は各0.0px。試写の f255/257/259/261/265 では、右手が芯を先に上げて側方に運ぶ間、左指が定規を固定し、手指同士の交差は見えなかった。描線 f172〜256 の芯先→定規面は約0.70mm、左指骨点→定規は約0.55mm。骨点値は皮膚表面の距離ではない。f280〜300 は鉛筆を保持し左手で定規を退ける。

残差は f92 の頬杖による手指と顎・首の意図した接触、上腕の白袖とベストの布同士の重なり。動作検査は評価済み粗メッシュの表面交差で、原メッシュ 53,450 三角形中 3,067 は最大ウェイト骨が混在し、その一部は部位分割から外れる。開放面の法線による上腕軸距離も符号を単独で内外判定に使えない。肩隣接面の除外と合わせ、数値だけで完全な貫通ゼロとは主張せず、左右低角・本編・24fps短尺・全尺を併用した。Flutter / iOS と新規1080pは今回の範囲外。

- **試写** — `dear_mars_scene4_v40_7_720p_12fps_previs.mp4`、8,235,783 bytes、SHA-256 `835fee5b67b554b586b1c47d11d804f86ebb28c740c837296f018ee6482b9e97`。[Driveで見る](https://drive.google.com/file/d/1YWPrMb5Ll2TRpj7FcDULTdeoORIO5uST/view?usp=drivesdk)。指定 `Dear Mars/OP制作/Scene 04` へ保存後、Drive メタデータからサイズと SHA-256 の一致を確認。
- **作業出力** — `.previs_colab_dist/s04-stills/v40_7_previs1/` に生の代表コマ、`preview_verify.json`、`ffprobe.json`、月光・接続計測と停止ログを保持。回収ZIPは 25,217,210 bytes、SHA-256 `145d2d2a91d399f090f4057b6c9b8d498bd2ced5d326a681f2a84e3cabf9e3c5`。実行時は演技コード `b5f5020` と同一で、QA入口だけ不採用の実験用分岐を後に削除した。
- **停止・素材** — 専用Colab L4を回収直後に停止し `No active sessions found on server.` を確認。素材66件は既存の Drive 台帳と照合済みで、新規素材は作成していない。


## 17. 定規に沿う鉛筆動作の短尺

ユーザーは `v40_7_previs1` の定規を当てた後に鉛筆が動いていないように見えると指摘し、その動作だけの短尺を希望。後続指示で紙に線を残す必要はなく、動いていることが分かればよいと明示した。印・メッシュ・切替オーバーレイの追加は採用していない。旧全尺と1080pは履歴として保存し、新たな全尺や1080pは制作していない。

前版の芯は f172〜256 の84コマに27.55mmを分散していた。定規の縁を保ちつつ始点を12mm離し、旧終点は維持して39.55mmとし、中盤の進行を少し速めた。右手の quaternion キーの符号を連続に揃え、整数姿勢を保って中間時刻での反転を解消。短尺の同一プロセス検査では f140〜263 の整数・半コマと要所の¼コマで左右腕と手/前腕→胴の表面交差0、f92〜316の机への入り込み0。最大右手姿勢速度は173.89°/秒。既存の布同士の重なりと、粗メッシュ・混合ウェイト三角形の検査限界は §16-3 のとおり。

芯→定規面0.70mm、芯は紙面上1.21mm、左指の骨点→定規面0.55mm。定規は描線中固定し、f257/259 では芯が紙上11.03/55.08mmへ持ち上がる。F17→18の軸・先端・根元は各0.0px。別々の全尺接続原画は今回再描画していない。検査用f001は同一プロセスで月光0.509333、Scene3終端との原画SSIM 0.972235で、納品動画には含めない。

`v40_8_pickup1` は f151〜263、1280×720・12fps・4.75秒、57固有コマ・連続PTS、H.264/yuv420p。Sol 6.2 Max は実MP4全57コマと紙面固定の旧版対照を確認し、定規を固定して鉛筆が進み、約4.4秒で芯が上がる動作を **PASS** とした。ユーザー確認は未了。

- [短尺動画（Drive）](https://drive.google.com/file/d/1XI6IUJsVYMbeO3-32ulABaSPnkw09YkU/view?usp=drivesdk) — 2,752,997 bytes、SHA-256 `abf3dc85dc0a5e591b8d8c668b0dcf1b8e0b121849c13e9896d14aa76c9989f2`。指定フォルダに保存し、DriveメタデータのサイズとSHAを照合。
- ローカル出力 `.previs_colab_dist/s04-stills/v40_8_pickup1/` に MP4、`motion_scan.json`、`drafting_metrics.json`、`preview_verify.json`、`ffprobe.json`、月光・独立デコード・停止ログを保存。Colab L4 は回収後に停止し `No active sessions found on server.` を確認。素材66件は台帳照合済み。Flutter / iOS は対象外。


## 18. 鉛筆ストロークの視認性改善

`v40_8_pickup1` を見たユーザーは、カメラ転換中に鉛筆が動かないように見え、1pxずつでは分からないので、定規に沿って上から下か下から上へすっと動く短尺を希望した。紙に線は残さない。前回の実MP4 f231→255 では定規穴が画面上 (−18, −54) px、鉛筆の消しゴム端が (−73, −9) px 動き、カメラ移動で鉛筆の縦方向が相殺された。

既存カメラを変えず、定規が画面で縦寄りに見える f248〜262（14フレーム、約0.58秒）に芯の39.55mmの一方向ストロークを集中し、直後 f266までに芯を上げる。その前は紙上数mmで連続して位置を合わせる。左手は定規を固定し、線や印は追加していない。

同一ソース・同じ素材の `v40_9_pickup2` で f140〜280 の整数・半コマと要所¼コマ計305時刻を走査し、左右腕同士および手/前腕と胴の表面交差0、f92〜316の机への入り込み0。f248〜262 の芯→定規面0.70mm・紙上1.21mm、左指骨点→定規0.55mm。f263/265で芯は紙上10.89/54.69mm。短尺内の右手姿勢の最大変化速度は49.38°/秒。粗メッシュ・混合ウェイト三角形・肩接合部の検査限界と布同士の接触は §16-3 のとおり。

`pickup2` の同プロセス月光 f001 は0.436765で暗く自動停止。幾何検査と同じコード・素材の `v40_9_pickup3` を再試行し、実 f001 は0.509337（閾値0.47）、Scene 3 終端原画との SSIM 0.972236。f001は納品区間外。F17→18 の投影軸・先端・根元は各0.0px。今回の短尺には f331/332 を含まず、接続原画は再描画していない。

`pickup3` は f231〜275、1280×720・12fps・1.916667秒、H.264/yuv420p。独立 FFmpeg で23コマすべて固有・PTS連続を確認。Sol 6.2 Max は同じ実MP4を通常速度と320×180で確認し PASS。0.75→1.25秒に鉛筆の赤い端が画面上32.1px下へ進み、定規穴を差し引いた軸方向の隣接コマは3.3/6.5/7.1/8.7/8.1/7.5pxの同方向。1.42秒で芯が上がり、左の定規保持と紙への無記入を確認した。ユーザー確認待ち。

- [短尺動画（Drive）](https://drive.google.com/file/d/1S0guxeLUAklccmmC53yp90XruX1HW5Sh/view?usp=drivesdk) — 991,094 bytes、SHA-256 `47005f466835e131a849149f3569d8b1053aebff2a10125c58548907a4ec4b7e`。DriveメタデータからサイズとSHAを照合。旧短尺・旧全尺・1080pは別に保持。
- ローカル `.previs_colab_dist/s04-stills/v40_9_pickup3/` にMP4・f001・`preview_verify.json`・独立デコード・停止ログ、`v40_9_pickup2/` に同一入力SHA・幾何/接触計測を保存。素材66件を台帳と照合。回収後Colab L4を停止し `No active sessions found on server.` を確認。今回の新規全尺・1080p・Flutter/iOS検証は対象外。


## 19. カメラ移動中の鉛筆動作

ユーザーは `v40_9_pickup3` を見て、カメラが動く間も鉛筆をすっと進めるよう、ストロークをもう少し手前から始めてほしいと指示した。定規と芯の一方向動作、紙に線を残さない方針、左手の保持、既存カメラとシームを維持し、短尺のみ制作する。

前版の実画像ではカメラと鉛筆の画面移動が逆向きになって動きが相殺されていた。今回は安全確認済みの端点を逆に使い、カメラが移動中の f216〜246（1.25秒）に芯を左手から離れる方向へ39.55mm進める。始終4フレームで加減速し中盤を等速にし、f247から芯を上げる。前段は紙面近くで連続して位置を合わせ、カメラを止めない。

`v40_10_pickup1` では同一ソース・素材の f140〜280 整数/半コマと要所¼コマ305時刻で、手/前腕→胴および左右腕の表面交差0、f92〜316の机への入り込み0。芯→定規面0.70mm・紙上1.21mm、左指骨点→定規0.55mm。f247/250の芯は紙上11.14/66.19mm。短尺内の右手姿勢速度最大57.23°/秒。粗メッシュ・混合ウェイト・肩接合部の検査限界および衣服同士の接触は §16-3 を参照。F17→18 投影軸・先端・根元は各0.0px。今回 f331/332 の原画は再描画していない。

`pickup1` は f001 月光0.436766で自動停止し、同一ソースの `v40_10_pickup2` を新プロセスで再試行。f001月光0.509339（閾値0.47）、Scene 3 終端原画との SSIM 0.972236。f001は納品区間外。実MP4は f207〜257、1280×720・12fps・2.166667秒、H.264/yuv420p。独立FFmpegで26コマすべて固有・PTS連続を確認。

Sol 6.2 Max は実MP4を通常速度と320×180で全コマ確認し PASS。カメラも動く f217→231 の定規相対の鉛筆移動は上向き21.0px。同時刻 f231→245 の定規相対は旧版2.6px、新版21.8px。一筆全体で42.8px、約1.67秒で芯が上がり、左手の保持・紙への無記入も確認した。ユーザー確認待ち。

- [短尺動画（Drive）](https://drive.google.com/file/d/1GGpPtrL9ZWKNN_NajHa1D-6prqiPdA4f/view?usp=drivesdk) — 1,351,818 bytes、SHA-256 `8c9e771bf0fac80c75e854b55d8ebc15c9f8db1d968e56c56c0a8813faa0f9f7`。DriveメタデータでサイズとSHAを照合。旧短尺・旧全尺・1080pは別途保持。
- ローカル `.previs_colab_dist/s04-stills/v40_10_pickup2/` にMP4・f001・`preview_verify.json`・独立デコード・停止ログ、`v40_10_pickup1/` に同一入力SHA・幾何/接触計測を保存。素材66件を台帳照合。回収後に専用Colab L4を停止し `No active sessions found on server.` を確認。新規全尺・1080p・Flutter/iOS検証は対象外。


## 20. 定規に沿う長い鉛筆ストローク

ユーザーは前回の短尺に対し「今の4倍ぐらい定規に沿って上に動かして欲しい」と指示。既存カメラと f216〜246 の開始時刻、左手の定規固定、芯の上昇、紙に線を残さない条件を保ち、芯の移動を39.55mmから158.20mm（4.00倍）に延長した。455.6mmの定規の終端まで約69mmあり、紙面内。長い線では肩と肘を使う [Waterloo の製図教材](https://www.eng.uwaterloo.ca/~ge125/one/lines3.html)を参考に、骨盤を保ったまま胸・肩を机側へ緩やかに寄せてから両腕を道具へ解き直した。追加前傾は f280 でゼロに戻る。

`v40_11_pickup1` の f140〜280 の整数・半コマと要所¼コマ計305時刻で左右腕の表面交差0、手・前腕と胴の交差0。f92〜316の腕・机の入り込み0。描線中の右肘最小55.36°、芯〜定規0.70mm、芯の紙上1.21mm、左指骨点〜定規0.55mm、右指骨点〜鉛筆9.50mm。描線短尺内の右手姿勢速度最大24.32°/秒。天板裏の胴・衣服と机の既存重なりは残る（f216/231/246/251の天板スラブ内144/140/139/138頂点、最深約55mm、机右縁付近）；全身の交差ゼロを意味しない。袖とベストの布同士の接触も残り、変形メッシュ区分・肩接合部の検査限界は §16-3 に記録。Sol は本編の f239/241/245 拡大で露出した袖の割れや抜けなしと判定。

最初の2試行は暗い月光で終了。`v40_11_pickup3` の同一プロセス f001 月光0.509335（閾値0.47）、Scene 3 終端原画→f001 SSIM 0.972233。動画外の f331→332 は640×360・12sppの原画 SSIM 0.986753、軸・先端・根元の投影誤差各0.0px。短尺は f207〜257、1280×720・12fps・2.166667秒、H.264/yuv420p。独立FFmpegで26コマすべて固有・PTS連続。Sol 6.2 Max は実MP4を320×180と拡大で全コマ確認し PASS。カメラと定規の動きを補正した実画上の前半 f217→231 は21.11→82.76px（3.92倍）、一筆 f217→245 は42.90→153.94px（3.59倍）。終点の定規穴は手で隠れるため旧実画の共通位置を登録して補正した。ユーザー確認待ち。

- [短尺動画（Drive）](https://drive.google.com/file/d/10bV-G0AlITiGprrH1_HQoBJwxdNqepjX/view?usp=drivesdk) — 1,355,615 bytes、SHA-256 `2eaec9c63c4110fc66a0af9abe2cb095d8868981d73cf8edeabe016f04475268`。Driveメタデータからサイズ・SHA・保存先を照合。旧短尺・旧全尺・1080pは別に保持。
- ローカル `.previs_colab_dist/s04-stills/v40_11_pickup3/` にMP4・f001・接続画像・`preview_verify.json`・停止ログ、`v40_11_pickup1/` に幾何/接触計測、`.previs_colab_dist/s04-stills/v40_11_input_sha256.txt` に同一入力SHAを保存。素材66件を台帳照合。専用Colab L4を停止し `No active sessions found on server.` を確認。新規全尺・1080p・Flutter/iOS検証は対象外。


## 21. 承認済み鉛筆動作を反映した全尺マスター

ユーザーは §20 の短尺を「いい感じ！」と承認し、同じ動きを反映した Scene 4 全尺を1080p・24fpsで通し確認したいと依頼した。承認済み `bd8d8c718fc400de2476f8b4a88c241d8390e36e` を起点に、既存v40・カメラ・素材と §15 のマスター入口を使い、Colab L4で native 1920×1080・f001〜432・24fpsを制作する。素材66件のSHA-256照合済み。成果のレビュー・Drive保存・L4停止は完成後に追記する。

### 21-1. 先行確認と描画進捗

**制作途中の検証** — `v40_11_master1` は同一プロセスの f001 月光 raw 0.515980・補正後0.515822で通過。Scene 3終端→f001原画SSIM 0.972308（720換算）、投影3点各0.0px。f031〜033の海面補正終了、f105/110の左腕、f145/154の鉛筆拾い、f217/231/245/250の長い一筆と芯上げは Sol 6.2 Max の実1080先行確認 PASS。最終動画・f331/332・L4停止はまだ未確認。

f031〜033 は旧マスター同時刻比SSIM .999899/.999899/.999902。左腕は主画角で袖欠け・胴への露出侵入なし。f145/154 の把持と左定規保持を確認。f217/231/245/250 の長い一筆は読みやすく、f250で芯が紙から離れ、短尺との赤端差は720格子で片軸1.6px以下。描画入力は承認版 `bd8d8c7` のまま、完走後に全コマと接続を独立検証する。

### 21-2. 完成マスターと検証

`v40_11_master1` は `bd8d8c7` の制作コードと素材66件を使用。Colab L4・Blender 4.5.17、native 1920×1080・24fps・f001〜432、通常48spp、両接続付近96spp・ACCURATE、冒頭の海面補正は§15と同一。NASA月面色・標高TIFFのSHAとリモート制作コードのSHAも照合した。先頭は同一プロセスで月光 raw 0.515980／補正後0.515822、閾値0.47を通過。

完成 MP4 は H.264 High・8bit 4:2:0・BT.709/sRGB full range・CRF8・faststart。18秒、432原画とデコード全432コマが固有、PTS連続・各1/24秒。Sol 6.2 Max が配布ファイルと同一SHAを独立デコードし全編目視 PASS。左腕と鉛筆の拾い、158.20mmの一筆、左手固定、芯の離脱、道具の退避、終端を確認した。実動画で定規基準に補正した移動は前半82.86px・全体155.05px（720格子、承認短尺82.76/153.94px）。衣服同士・天板裏の既存重なりと変形メッシュ検査の限界は§20に記録し、全身交差ゼロとは扱わない。

| 接続 | 原画 | 完成MP4 |
| --- | --- | --- |
| Scene 3 終端原画 → Scene 4 f001 | SSIM 0.972328 native / 0.972308 720 | SSIM 0.970722 native / 0.970938 720 |
| Scene 3 採用MP4終端 → Scene 4 MP4先頭 | — | SSIM 0.967181 native / 0.968909 720 |
| f331→332 | SSIM 0.982236 native / 0.983571 720、投影3点各0.0px | SSIM 0.978889 native / 0.981357 720 |

- [完成全尺（Drive）](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view?usp=drivesdk) — 95,936,112 bytes、SHA-256 `29fa130459145785a592e84db9b068e90d58c2dca88343ede3c3b2b76e58a0b2`。Drive メタデータで保存先・サイズ・SHAを読み戻し照合。ユーザー確認待ち。
- ローカル `.previs_colab_dist/s04-stills/v40_11_master1/` にMP4、主要原画、`master_verify.json`、`endpoint.json`、ログを保存。描画回収後に同じL4を停止し `No active sessions found on server.` を確認。
- 再現時は素材を `shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` で確認し、`S04_CHARACTER=v40 bash tools/previs_onecut/v4/run_s04_stills_colab.sh setup`、`sync` 後に `S04_CHARACTER=v40 S04_ENV='S04_QA_REQUIRE_GLINT=0.47' bash tools/previs_onecut/v4/run_s04_stills_colab.sh master <新規run名>`。暗いラッチは新規runで再試行し、回収後 `stop` とアクティブ0件を確認する。
- Flutter・iOS検証は対象外。旧マスターと短尺は履歴として別に保持。

### 21-3. ユーザー採用と Scene 5 引継ぎ

ユーザーが完成全編を確認し「これでScene 4は完成でOK」と明示、今回の1080p版を採用して develop と Google Drive に反映し、Scene 5は別セッションに引き継ぐよう依頼した。採用MP4のDrive ID・サイズ・SHAは §21-2 と一致。macOS AVFoundation でも432固有コマ・PTS連続・24fps・18秒・音声なしを独立確認。代表18コマのFFmpeg対AVFoundation SSIMは .998757〜.999541。

[Scene 5 引継ZIP](https://drive.google.com/file/d/117_TFBcOpDp2O10BWD8X2cZc-PgEKDBH/view?usp=drivesdk) は4,725,998 bytes、SHA-256 `b02911606e260e8917087eec27fc3f0f9dd577866b842ec621eed04be86af6eb`。同じ採用版の f432 原画 `bc5aaac0200dc275185b029a761b55515a7c606e53f67834295317f11ab80da2`、MP4からデコードした f432 `fdd2e038d8e150dda7e643fd52951c15bdd8de04bca4b75a99c5daf91a8eb90d`、endpoint `7a61a7060b22556b94d8294b68b995eb4606da6a2ab0b032a7b90973cfc80c21`、出典とSHAを示す manifest を収録。ZIP展開・CRC・各SHAとDriveのサイズ・SHAを独立照合した。原画とデコード終端の SSIM は native .997109／720 .997858。旧 endpoint とカメラ値は同値だが、採用版由来のZIPを優先する。

Scene 5の仮版と4K素材の実状、復元先、意図的ハードカット、検品箇所とColab手順は [Scene 5 制作ガイド](../../scenes/scene5.md)。今回Scene 5の制作・描画、Colab起動はしていない。
