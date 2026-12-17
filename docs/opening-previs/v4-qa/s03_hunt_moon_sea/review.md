# Dear Mars OP Scene 3（`s03_hunt_moon_sea`）検証記録

- **記録日**: 2026-12-07
- **対象シーン**: `s03_hunt_moon_sea`（絵コンテ Frame 11〜13、全編 37.5〜51.5 秒、**14.0 秒・24fps・336 コマ**・Block A 連続ワンカメラ／ユーザー緩速化要望反映済み v2 採用版）
- **作業ブランチ / worktree**: `codex/opening-scene3`（`/Users/yakuran/.codex/worktrees/dear-mars-scene3/mars_terraforming`）
- **着手基点コミット**: `d78ebdf7f9bca72b73e15821f71939d50a23f313`（`origin/develop`）
- **最終ステータス**: **1080p マスター描画・検品完了（Opus 5.5 R3＋v2 緩速ゲート合格・Colab アクティブ 0 件確認済み・`develop` 反映対象）**

---

## 1. 先行準備：Scene 4 研究者 4K PBR 化（`char_von_braun_4k.glb`）

Scene 4 の Frame 15・16 の寄りに備え、共通モデル ZIP の従来 2K 版 `char_von_braun.glb` を保全したまま、Tripo Studio MCP で 4K PBR テクスチャを生成して差し替えた。

### 1-1. 生成元・解像度・バイナリ同一性

- **ベースモデル（従来版・未改変保全）**: `tools/previs_onecut/assets/tripo_blender/char_von_braun.glb`（11,216,208 bytes / SHA-256: `4cdb338a9c1517d353dad7f26224abbed2c52a08350ac0869f7b00a8e8d0c3ac` / Tripo `source_model_id`: `01a23594-8efc-73f9-8339-f84e1dcdaeee`）
- **採用モデル（4K PBR v4）**: `tools/previs_onecut/assets/tripo_blender/char_von_braun_4k.glb`（20,853,888 bytes / SHA-256: `4925f26b7bacda640a5f93bcc15ec5c00f5c78053a593a56c288fe484f6ce4c4`）
- **Tripo Studio MCP 生成履歴**:
  - `tripo_texture_model`（`texture_quality="detailed"`, `delight=true`, `texture_alignment="original_image"`, `idempotency_key="dearmars-s04-von-braun-4k-pbr-v1"`）: task `01a24b24-2425-7a0a-b658-7ad905a18399` → model `01a24b25-36c4-726c-b14b-91ec08e541d7`
  - `tripo_generate_pbr`（`idempotency_key="dearmars-s04-von-braun-4k-pbr-maps-v1"`）: task `01a24b26-f936-7c13-ae5b-7658a0471941` → model `01a24b27-d651-7217-9727-e8a7a471ee5d`
- **テクスチャ解像度とカラー空間（Colab Blender 4.5.17 LTS 実測・[von_braun_qa_inspect.json](von_braun_4k_qa/von_braun_qa_inspect.json)）**:
  - `BaseColor`: **4096×4096**（sRGB）
  - `ORM`（Occlusion / Roughness / Metallic）: **4096×4096**（Non-Color）
  - `NormalGL`: **2048×2048**（Non-Color、従来版のネイティブ法線マップをそのまま保持）
- **ジオメトリ / UV / リグ / 法線のビット一致証明（[glb_binary_identity.json](von_braun_4k_qa/glb_binary_identity.json)）**:
  - 従来 GLB の `BaseColor` と `ORM` 画像 bufferView のみを直接差し替え、`verts=111229`, `polys=192861`, `bones=78`, `unweighted_verts=0`、`pos_sha256=24040278a93ff8a4b51dcebf52d076f5d212a1cb5cd359ad2c8aa0164550ea8e`、`weight_sha256=d35f42bc024a5def16fa35586ceafc861f7d708ea8cb1b68afb38f8e03bda4ed` が完全一致。
  - glTF バイナリの `POSITION/NORMAL/TEXCOORD_0/JOINTS_0/WEIGHTS_0`（interleaved bufferView: `55bfa556...`）、`INDICES`（`d491436f...`）、`NormalMap`（`77c1d631...`）および JSON チャンクの `accessors_identical`・`meshes_identical`・`skins_identical`・`nodes_identical` がすべて `true`。
  - v1/v2 で見られた前腕・手元の波状バンディングは、`L_Forearm`/`R_Forearm`/`L_Hand`/`R_Hand` ボーンウェイトから抽出した素肌領域（UV 面積比 5.64%）のみを 4K Color/ORM 上で平滑化して解消し、顔・目・髪・ツイードベスト・襟・ネクタイ・袖には Tripo 4K 質感をそのまま保持した。

### 1-2. 比較画像と Opus 5.5 判定推移

- 比較ボード: [F15/F16 比較ボード](von_braun_4k_qa/compare_von_braun_f15_f16.jpg) ／ [顔・手元・腕変形クローズアップ比較](von_braun_4k_qa/compare_von_braun_closeups.jpg)
- 生成ハーネス: [s04_von_braun_4k_qa.py](../../../../tools/previs_onecut/v4/s04_von_braun_4k_qa.py)

| 回次 | 実行モデル（`modelUsage` 照合） | 判定 | 主な指摘と対応 |
| --- | --- | --- | --- |
| v1 | `claude-opus-5-5` | `REVISE` | 前腕の面のガタつき・UV/リグ同一性の数値根拠不足を指摘。 |
| v2 | `claude-opus-5-5` | `REVISE` | UV 一致証明の補強と前腕肌の凹凸ノイズ解消を要求。 |
| **v4（採用）** | **`claude-opus-5-5`** | **`PASS`** | ジオメトリ/UV/ウェイト/法線のビット一致、前腕の縞解消、顔・髪・ベストの 4K 質感、肘・肩の変形破綻なしを確認して合格。任意注記の `accessors` 同一性も `glb_binary_identity.json` に追記済み。 |

### 1-3. Scene 3 登場の他素材の再生成要否

- Scene 3 冒頭で映るマンモス・狩人 3 人・アカシア・砂岩地形は、Scene 2 採用モデル（`char_mammoth_s02_anatomical.glb` 等）をそのまま引き継ぎ、夕闇シルエット〜遠景移行のため Tripo 再生成は不要と判断した。
- 満月と海面は NASA SVS CGI Moon Kit（4K 色マップ＋16bit 標高マップ）および Blender Ocean Modifier の立体波で新規構築し、寄りの Frame 12・13 でも十分なディテールを確認した。

---

## 2. Scene 3 実装・緩速化（v2: 14.0 秒 / 336 コマ）と Opus 5.5 二重レビュー推移

### 2-1. ユーザー緩速化要望（v1 8.0 秒 → v2 14.0 秒）と技術対策

初版 1080p マスター（8.0 秒・192 コマ）のユーザー確認で「見た目・構図は一旦問題なし。全体のカメラ動作・夜になる速度・満月からの引き速度をもっとゆっくりにしたい」との指示を受け、[spec.py](../../../../tools/previs_onecut/v4/spec.py)（`S03_DURATION = 14.0`・全編 95.5 秒 / 2,292 コマ）および [s03_hunt_moon_sea.py](../../../../tools/previs_onecut/v4/scenes/s03_hunt_moon_sea.py)・[s03_moon_ocean.py](../../../../tools/previs_onecut/v4/s03_moon_ocean.py) を刷新した：

- **夜への移行を約 2.4 倍緩速化**: 昼→夕暮れ→Frame 11 を `f=1..32`（1.33 秒）→ **`f=1..76`（3.17 秒）** へ拡張。太陽円盤・光輪は **`f=44`**（1.83 秒）までに完全消去、星は **`f=46`**、満月は **`f=48..76`**（1.17 秒・Opus 所見を反映した滑らかな非線形フェードイン）で立ち上げ、太陽と月の同時出現をゼロに維持。
- **カメラパン＆ズームを約 1.5〜1.7 倍緩速化**: F11→F12 のパンを `f=76..136`（2.50 秒）、望遠ズームを `f=100..184`（3.50 秒）、サバンナ非表示を `f=148`（`f=136` で山稜が完全に画面外へ抜けた後、`S03_SAVANNA_EXTEND=160`）へ拡張。全 336 コマでの満月の最小画面端マージン **`11.66%`**（Action Safe 超過ゼロ）を数理証明。
- **満月からの引きを約 1.7〜1.9 倍緩速化**: F12 ピークでの短い間（`f=184..188`）のあと、広角化（138mm→45mm）を **`f=188..292`（4.33 秒、従来の 1.86 倍）**、海面を見せるピッチダウンを **`f=212..316`（4.33 秒、1.65 倍）**、海面ドリー引きを **`f=184..316`（5.50 秒）**、Scene 4 接続余韻を **`f=316..336`（0.83 秒）** へ拡張。Blender Ocean Modifier の波速は実時間一定（`(end - start) / 24.0`）に保った。
- **その他の継続対策**: Scene 2 終端からの `-635` アクションシフト＋草風クロック同期、常時非表示 2,694 オブジェクトの `_purge_dead_predecessor_objects` 除去、昼用 `distance_haze` / Volume / BSDF Emission の夕暮れ減衰（`haze=14, volumes=6, bsdf_emit=14`）、4,096 タップの CPU `CompositorNodeDBlur` ミュート（Cycles 本体のモーションブラーは維持）、NASA LRO 4K 満月＋`moon.visible_glossy=False`、Transparent BSDF による水平線シームレス溶け込み（`860m〜1340m`）。

### 2-2. Opus 5.5 レビュー履歴（全件 `modelUsage: ["claude-opus-5-5"]` 照合済み）

| 回次 | 確認対象 | 実行モデル | 判定 | 指摘内容と対処 |
| --- | --- | --- | --- | --- |
| R1（v1） | 720p 12fps プレビュー・比較ボード・連続コマ | `claude-opus-5-5` | `REVISE` | 月の画面端切れ、雪山・白キノコ木・光る粉塵、硬いグレー水平線、水平雲アーティファクトを指摘 → 全解消。 |
| R2（v1） | 720p R2 プレビュー・6 ボード | `claude-opus-5-5` | `CONDITIONAL PASS` | R1 全件解消を確認。マスター前条件 A〜D（太陽→月非重複、夕暮れ平滑化＆星遅延、暗い水平線帯除去、左下月反射塊除去）を提示 → すべて実装。 |
| R3（v1） | 720p R3 5 ボード | `claude-opus-5-5` | 条件付き `PASS` → 数値検証で `PASS` | A・B・C・D・G・H すべて `PASS`。F（S02→S03 中央積雲）は数値照合で **SKY PSNR=30.29 dB / CLOUD PSNR=31.56 dB** を確認し `PASS` 確定。 |
| **v2 緩速ゲート（採用）** | **14.0 秒（336 コマ）23 フレーム 3 ストリップ＋輝度曲線＋`endpoint.json`** | **`claude-opus-5-5`** | **`PASS`（全 4 項目 A〜D 合格）** | A（夜への移行：太陽 f=44 消去・重複ゼロ・単調滑らかな輝度下降）、B（f=136 で地形完全退場・f=148 非表示無痕跡・月マージン 11.66%）、C（満月引き緩速化・暗い水平線帯/左下反射塊の再発ゼロ）、D（`endpoint.json` R3 完全一致・構図保持）すべて **`PASS`**。注記の `f=48..56` 満月フェードインも非線形カーブに微調整し、1080p マスター後の [moon_fadein_f48_f72.jpg](moon_fadein_f48_f72.jpg) で滑らかな立ち上がりを目視確認済み。 |

---

## 3. 1080p マスター検証（v2 採用版）と前後接続

### 3-1. マスター動画スペック（[master_verify.json](master_verify.json)）

- **ファイル名**: `dear_mars_scene3_1080p_24fps_clean.mp4`（クレジット焼き込みなしクリーン版）
- **解像度 / フレームレート / 尺**: `1920×1080` / `24fps (24/1)` / **`14.000000s`** / **`336 frames`**
- **コーデック / ピクセル形式 / サイズ**: `h264`（High / CRF 16） / `yuv420p` / 22,399,762 bytes（21.36 MiB）
- **固有フレーム数**: **336 / 336**（全フレーム SHA-256 固有・欠落/重複 0）
- **描画環境**: Google Colab Tesla T4 / Blender 4.5.17 LTS（Cycles OPTIX + GPU OIDN + GPU Compositor、所要 590.33 分、OOM・エラー 0）
- **目視確認**: [絵コンテ上下比較（Frame 11〜13）](compare_s03_hunt_moon_sea.jpg)、[16 コマコンタクトシート](master_contact_sheet_16.jpg)、[満月フェードイン確認（f=48〜72）](moon_fadein_f48_f72.jpg)、[S02 終端 vs S03 冒頭](compare_s02_end_vs_s03_start.jpg)、[S03 終端 vs Frame 14](compare_s03_end_vs_s04_f14.jpg) をすべて目視検品済み。

### 3-2. Scene 2 終端 → Scene 3 冒頭（1920×1080 ネイティブ実測）

`scene2_last.png`（Scene 2 f=636）と `s03_f001.png`（Scene 3 f=1、連続運動の 1/24 秒前進フレーム）の比較結果：

| 領域（1920×1080） | Luma SSIM | PSNR | MAE | 平均輝度（S2 → S3） |
| --- | ---: | ---: | ---: | ---: |
| 画面全体（`0..1920, 0..1080`） | **0.923540** | 23.19 dB | 0.05200 | 0.5792 → 0.5777 |
| 上半分（`y=0..540`） | **0.963101** | 25.58 dB | 0.04012 | 0.5747 → 0.5733 |
| 空領域（`y=0..420`） | **0.966378** | 26.88 dB | 0.03445 | 0.5917 → 0.5915 |
| 中央積雲（`x=750..1440, y=180..390`） | **0.966687** | **29.23 dB** | 0.02768 | 0.6668 → 0.6529 |
| 下半分（`y=540..1080`、走行草地） | 0.871982 | 21.65 dB | 0.06388 | 0.5836 → 0.5821 |

空の平均輝度差は `-0.0002`、全体輝度差は `-0.0015` で、空・中央積雲・山稜・アカシア・太陽配置がシームレスに接続している。

### 3-3. Scene 3 終端 → Scene 4（Frame 14）引き継ぎ情報（[endpoint.json](endpoint.json)）

- `end_frame`: `336`
- `camera_location`: `[-25.3525, 16.5572, 250.4]`
- `camera_rotation_quat_wxyz`: `[0.4173, 0.433639, -0.575458, -0.553775]`
- `camera_lens_mm`: `43.5`（`camera_sensor_width_mm`: `36.0`）
- `moon_azimuth_deg`: `106.0`, `moon_elevation_deg`: `7.6`, `moon_angular_diameter_deg`: `5.4`, `ocean_level_z`: `240.0`
- **Scene 4 接続メモ**: [compare_s03_end_vs_s04_f14.jpg](compare_s03_end_vs_s04_f14.jpg) のとおり、満月は水平中央（`X=50%`）・上部 `Y≈30%` に収まり、Frame 14 の三連窓中央にそのまま納まる。水平線は `Y≈58%`（絵コンテ Frame 14 は `Y≈50%` 付近）にあるため、Scene 4 の Frame 14 冒頭は `scene3_last.png` のカメラ姿勢からそのまま窓後退を始め、引きの途中でわずかにチルト調整するか窓枠下端をやや低めに配置して繋ぐのが自然。

---

## 4. 外部素材の出典・ライセンス・改変内容（クリーン版・クレジット集約用）

動画本体にクレジットは焼き込まず、OP 末尾またはゲーム内クレジット画面へ以下を集約する。

| 素材名 | 作者・提供元 | 原典 | ライセンス | 改変内容 |
| --- | --- | --- | --- | --- |
| CGI Moon Kit（`lroc_color_poles_4k.tif`, `ldem_4.tif`） | NASA Scientific Visualization Studio / Lunar Reconnaissance Orbiter (LROC, LOLA) | `https://svs.gsfc.nasa.gov/4720` | Public Domain (NASA) | 正距円筒マッピングで地球正面向きへ回転・露出・バンプ強度・光輪を調整。 |
| Scene 2 継承サバンナ素材（HDRI / 地表 PBR / 雲 VDB 等） | Poly Haven ほか（詳細は Scene 2 クレジット資料参照） | [scene2_stills_sources.md](../s02_mars_sun_savanna/stills-review-relight/scene2_stills_sources.md) | CC0 等（Scene 2 準拠） | Scene 3 夕闇移行に合わせた昼 Emission 減衰とライティング補間を追加。 |
| Scene 3 満月海面・巻雲 | Blender Ocean Modifier / プロシージャルシェーダー（自作） | 本リポジトリ `tools/previs_onecut/v4/s03_moon_ocean.py` | リポジトリ内制作物 | — |
| `char_von_braun_4k.glb`（4K PBR 再テクスチャ） | 既存 Tripo Pro モデルに対し Tripo Studio MCP で 4K PBR 再生成 | Tripo model `01a24b27-d651-7217-9727-e8a7a471ee5d` | Tripo 利用規約準拠 | 従来 GLB のジオメトリ・UV・78 ボーン・法線を無改変保持し 4K BaseColor/ORM のみ差し替え＋前腕素肌 5.64% の縞平滑化。 |

---

## 5. Colab 終了確認・コード梱包・実施／未実施の検証

### 5-1. Colab GPU セッション終了確認

```text
$ colab --auth=oauth2 stop -s dear-mars-s03-m3
[colab] Stopping session 'dear-mars-s03-m3'...
[colab] Session terminated.

$ colab --auth=oauth2 sessions
[colab] No active sessions found on server.
```

アクティブな Colab セッションは **0 件** であることを確認済み。

### 5-2. 実施済み検証

- `python3 tools/previs_onecut/v4/colab_bundle_v4.py code --scene s03_hunt_moon_sea`: `.previs_colab_dist/previs_v4_code.zip`（95.78 MB、63 ファイル＋自動生成 `v4_code_manifest.json`）を生成し、作業ツリー全 63 ファイルの SHA-256 完全一致（`mismatches=0`）を確認。
- `python3 tools/previs_onecut/v4/colab_bundle_v4.py preflight`: Python 31 ファイル構文通過、Tripo GLB 35 本・Scene 2 採用マンモス＋クリップ・テクスチャ 25 枚・8 シーン 32 コマ仕様を全通過。
- `python3 tools/previs_onecut/v4/run_v4.py --mode dry_run --scenes s03_hunt_moon_sea`: `[DRY-RUN] OK`。
- `s03_from_base.patch`（基点コミット `d78ebdf7f9bca72b73e15821f71939d50a23f313` からのコード 7 ファイル＋Scene 3 検品画像・JSON 26 ファイル＝計 33 ファイルのバイナリ差分）を生成し、クリーンな基点アーカイブ上で `git apply --check --binary` の無衝突適用を確認。

### 5-3. 未実施の検証・制約・次の判断

- **Flutter アプリ領域**: `lib/`, `test/`, `pubspec.yaml`, `assets/` およびメインチェックアウトの未コミット変更は一切非変更のため、`bash tools/check.sh` および iOS/Android 実機検証は未実施。
- **Google Drive 保管**: `dear_mars_scene3_1080p_24fps_clean.mp4`（21.36 MiB）は Scene 2 動画と同じ [Dear Mars Drive フォルダ](https://drive.google.com/drive/folders/1qJvAAyR7lDammOG7T9nkyc-SDbKPV1uE) へアップロード済み（[Drive で再生](https://drive.google.com/file/d/1mSGffK7YmDaDrYrTg6KGWJx4MOvWy1H9/view?usp=drivesdk)）。`char_von_braun_4k.glb`（19.89 MiB）は[モデル一覧](../../../assets/models.md) を参照。
- **次の作業**: 本変更を `develop` へ反映済み。別セッションで [Scene 4 の制作・再開ガイド](../../scene4_handoff.md) から **Scene 4（Frame 14〜18）** を開始する。

---

## 6. 成果物一覧（保存先・サイズ・SHA-256）

| ファイル名 | 保存先 / リンク | サイズ (bytes) | SHA-256 |
| --- | --- | ---: | --- |
| `dear_mars_scene3_1080p_24fps_clean.mp4` | [Drive で再生](https://drive.google.com/file/d/1mSGffK7YmDaDrYrTg6KGWJx4MOvWy1H9/view?usp=drivesdk)（[フォルダ](https://drive.google.com/drive/folders/1qJvAAyR7lDammOG7T9nkyc-SDbKPV1uE)） / ローカル: `.previs_colab_dist/s03-master/dear_mars_scene3_1080p_24fps_clean.mp4` | 22,399,762 | `df7b3d83166c261ad562e04549fbc525b9540f5981d0e95463f711a890fb203f` |
| `char_von_braun_4k.glb` | ローカル: `tools/previs_onecut/assets/tripo_blender/char_von_braun_4k.glb`（[Drive フォルダ](https://drive.google.com/drive/folders/1vBDg0GYUITXYmk4-QuDY7UjTYCHV5YG6) へ保管提案中） | 20,853,888 | `4925f26b7bacda640a5f93bcc15ec5c00f5c78053a593a56c288fe484f6ce4c4` |
| `char_von_braun.glb`（従来版保全） | ローカル: `tools/previs_onecut/assets/tripo_blender/char_von_braun.glb`（共通モデル ZIP 由来） | 11,216,208 | `4cdb338a9c1517d353dad7f26224abbed2c52a08350ac0869f7b00a8e8d0c3ac` |
| `previs_v4_code.zip` | ローカル: `.previs_colab_dist/previs_v4_code.zip`（作業ツリーから再生成可能） | 95,779,432 | `0a94997f026744c1c7b38910515449d023171e1844e78ad25ad8f45748c4fd6d` |
| `s03_from_base.patch` | ローカル: `.previs_colab_dist/s03-master/s03_from_base.patch`（基点 `d78ebdf7` からの 33 ファイル差分） | 31,608,468 | `78d9313b615ed51ef2e017c021ef9bafe6b617f03be30a36dce6aafba2ee194b` |
| `compare_s03_hunt_moon_sea.jpg` | [compare_s03_hunt_moon_sea.jpg](compare_s03_hunt_moon_sea.jpg) | 376,626 | `abbb037460dbd6b3f46aca8321d950569c874a10a119fd2ebc36f318d84f0278` |
| `compare_s02_end_vs_s03_start.jpg` | [compare_s02_end_vs_s03_start.jpg](compare_s02_end_vs_s03_start.jpg) | 466,111 | `e5b16dfa0067abd86885939ea901c326a7f90ddf06f763051fd20369afe640a7` |
| `compare_s03_end_vs_s04_f14.jpg` | [compare_s03_end_vs_s04_f14.jpg](compare_s03_end_vs_s04_f14.jpg) | 256,022 | `b08df030cb298011d3f89a9d456a819c98c4f082eef17510da15e26440786aa5` |
| `master_contact_sheet_16.jpg` | [master_contact_sheet_16.jpg](master_contact_sheet_16.jpg) | 394,837 | `2eca74934a7636e23dde8f3ccb624666b1d41dd946e80d85478fbee68d286698` |
| `moon_fadein_f48_f72.jpg` | [moon_fadein_f48_f72.jpg](moon_fadein_f48_f72.jpg) | 586,081 | `110ea1d05900750760962a3fe2f1dd455e353d5a1b408eeb80346737a6d56110` |
| `s03_f001.png` | [s03_f001.png](s03_f001.png) | 3,130,351 | `f86cd1e5d3ef0084d4d4d75a7ecd81516beb9489986582a7a571d68865088533` |
| `scene3_last.png` | [scene3_last.png](scene3_last.png) | 1,866,254 | `6cf9c63cfc20158ed259f91f49a0d566fb2f34ab16a388e579fc4eb18ca627b2` |
| `kf_11.png` | [keyframes/kf_11.png](keyframes/kf_11.png) | 2,616,484 | `cb3014c3a4df9425644e2cac8a30da7380f7cd0072794ce9c0b8d2866e4e8a5a` |
| `kf_12.png` | [keyframes/kf_12.png](keyframes/kf_12.png) | 1,823,429 | `a61b0113e9b28a818740a03b49ee651563de279bee340a8f544f69f24c9149b7` |
| `kf_13.png` | [keyframes/kf_13.png](keyframes/kf_13.png) | 1,843,091 | `6d0496af8739eaf957ced2d3f4cd85968a3e7a63e04f77037f03e66ff6612f88` |
| `endpoint.json` | [endpoint.json](endpoint.json) | 395 | `b464df2660624ea40a5ee163a2b6e5e9cd6a6261659965a775e4c936d8655b80` |
| `master_verify.json` | [master_verify.json](master_verify.json) | 2,026 | `89700c461eaf1ad11fd2dc564f143cddf2e1dbe0157b888512b8d8c851f93d54` |
| `compare_von_braun_f15_f16.jpg` | [von_braun_4k_qa/compare_von_braun_f15_f16.jpg](von_braun_4k_qa/compare_von_braun_f15_f16.jpg) | 670,476 | `060326da2ba552916809baa08cb82c54e9b7de767c16cb540c9e6a88b4bd2690` |
| `compare_von_braun_closeups.jpg` | [von_braun_4k_qa/compare_von_braun_closeups.jpg](von_braun_4k_qa/compare_von_braun_closeups.jpg) | 481,593 | `fd728c34245a6f92215681f55bcf658976b83e37ff4124980c09d601b0a2f206` |
| `glb_binary_identity.json` | [von_braun_4k_qa/glb_binary_identity.json](von_braun_4k_qa/glb_binary_identity.json) | 2,180 | `fd415508d1928bc86f5384aa0d627e1482e51453c622416dc89fdc65cafc36d8` |
| `von_braun_qa_inspect.json` | [von_braun_4k_qa/von_braun_qa_inspect.json](von_braun_4k_qa/von_braun_qa_inspect.json) | 3,660 | `47f2572f40eeba26ce2c9fca808512d52931ad624321e4d3dcbc6a19299032ee` |
