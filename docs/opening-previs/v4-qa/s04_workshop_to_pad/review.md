# Dear Mars OP Scene 4（`s04_workshop_to_pad`）検証記録（静止画全面改修 Pass 16・Opus 5.5 `PASS`）

- **記録日**: 2026-12-08
- **対象シーン**: `s04_workshop_to_pad`（絵コンテ Frame 14〜18、全編 51.5〜69.5 秒、**18.0 秒・24fps 基準 432 コマ**・Block A 連続ワンカメラ終端）
- **作業ブランチ / worktree**: `codex/opening-scene4`（`.previs_colab_dist/worktrees/dear-mars-scene4`）
- **着手基点コミット**: `6b44ebf`（`origin/develop`）
- **現在ステータス**: **静止画優先・全面改修 Pass 16 完了・独立 `claude-opus-5-5` 厳格レビュー `PASS`（FAIL 0 件／ユーザー静止画確認・承認待ち・720p 試写動画／1080p マスターはいずれも静止画承認前のため未再描画）・Colab アクティブ 0 件確認済み**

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
