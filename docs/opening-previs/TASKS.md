# Dear Mars OP の制作進捗

[OP 資料トップ](README.md) ／ [決定事項](decisions.md)

## 2026-12-21 全7シーンのリテイク v3

旧24fps版は比較用に保持。現在の制作条件はローカルのBlender 5.3.1、M5 Pro Metal、CyclesとOpenImageDenoise、AgX、30fps、シャッター0.5。既存のパック済み原本を読み取り、出力は `tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/v3/` に分離する。元のDriveフォルダとTripo v2は変更しない。

### Scene 1

- [設計](../../tools/previs_onecut/v3/scene01/design_plan_v3.json) と [独立審査](../../tools/previs_onecut/v3/scene01/review.json)。天の川は ESO/S. Brunier の [The Milky Way panorama](https://www.eso.org/public/images/eso0932a/) を回転し色と輝度を調整。船と火星の照明から分離した。船は等速で進み、追従カメラが減速する。翼根を補い、既存3基のベルを開口して内壁と口縁を修正。
- 静止画は3回目に4カット合格。原画 `k04/` 16枚、別角度 `i05/` 9枚。半コマごとの投影検査で船体25,502点の最接近は5.06m。元の画角外から通過後に機体全体が消える箇所はない。f42と360の再実行で再描画0枚。
- 試写は2回目で4カット合格。初回の前後端の補間誤差を前後10枚の追加キーで修正。719標本で船速285.988〜286.011m/s。試写は `s01p02.mp4`。本番は `scene01_720p30_mb_v3.mp4`、12秒、360枚、平均0.795秒/枚。全枚で光線追跡とデノイズのMetalログを照合し、MP4は全枚固有・PTS連続。試写と本番の対応180枚で平均絶対輝度差1.42/255。各シーンのhandoff.jsonは出力ディレクトリに保存し、レビューJSONにも値を収録する。
- リポジトリ直下から `python3 tools/previs_onecut/v3/run.py scene01 final scene01_720p30_mb_v3 all` で同一条件のPNGを再開。結合はBlender同梱Pythonで `tools/previs_onecut/v3/encode.py scene01_720p30_mb_v3 360`。スクリプトと入力のSHAが変わった場合はこのシーンの制作コミットを使用する。
- `bash tools/check.sh`（Flutter 711件）、ゲート6件、Python構文検査合格。人間による等速鑑賞、実行中の強制終了、iOS、1440p実測は未実施。Scene 2以降と接続は未検証。独立審査とユーザー採用を区別する。

## v2 以前の制作記録

> 2026-12-18、[絵コンテ v5](storyboard-v5/README.md) を作成し、全31コマを個別ファイルにした。Drive の `絵コンテ/v5`（フレームは `v5/frames`）にフレーム31枚・一覧シート5枚・README を納品し、Drive のメタデータで全37件のファイル名とバイト数の一致を確認した。[v5（Drive）](https://drive.google.com/drive/folders/1Vvahokdx8uqGQ3mT8N7-axaQYGqzJHlP)
>
> 2026-12-18、ユーザーが v5 を制作の基準とし、Scene 5・6 の採用動画を作り直すと決めた。旗は国際探査旗、月面の飛行士は女性1人。Scene 4 は一部を作り直す（[決定事項](decisions.md#採用済み)）。

## v5 への移行

- [x] 2026-12-18、Scene 4 は最後の切り替わり（18）だけを作り直すとユーザーが決めた。
- [x] 2026-12-18、v5 のシーン区切り（7シーン）をユーザーが決めた。[spec_v5.py](../../tools/previs_onecut/v4/spec_v5.py) に定義し、[整合性テスト](../../tools/previs_onecut/verify/test_spec_v5.py)（8件）を `tools/check.sh` に追加して合格。v4 の spec.py は変更していない。
- [ ] v5 の 18（Scene 4 の最後）と Scene 5・6（19〜25）を制作する（設計図の実体化・組み立て・5カウント・点火・ホワイトアウト・月面）。20 は夕景で進める。
- [ ] Scene 7（26〜31）を Blender で制作する。モデルは基本 Tripo。26→27 は同じバイザーへのズームアップからズームアウトで場面を転換する。

## Tripo v2 参照画像 79 件の重複棚卸し（2026-12-19）

画像生成・Tripo 呼び出し・Drive 書き込み・`status` 変更は行っていない。Drive は読み取り専用（`gdrive files list/info` のみ）。

- [x] Drive 棚卸しを [gdrive_dearmars_inventory.json](../../tools/previs_onecut/assets/manifests/gdrive_dearmars_inventory.json) に保存（`python3 tools/gdrive_inventory.py` で再取得）。
  - **`DearMarsPrevis` 直下は空フォルダ `out_v4` と `cache` だけ**（ファイル 0）。3D 素材の実体は `21.App/Dear Mars/Assets/3Dモデル`（380 エントリ・315 ファイル・約 2.9 GB）にあり、`models.yaml` の `drive_folder_id` もここを指す。そのため両方を棚卸しの対象にした。
  - `tripo_v2` には p1_01〜p1_11 の FBX が 12 ファイルある。`p1_08_swing_arm_crew.fbx` は同名が 2 件重複。
- [x] 突合は [existing_assets.py](../../tools/existing_assets.py)（`models.yaml`・Drive 棚卸し・`tripo-refs/` から 112 グループを構築し、新規 79 件へ強/弱の候補を付ける）。候補ありは 72 件、候補なしは 7 件（p1_19〜p1_21、p2_14・p2_15、p4_11・p4_12）。強/弱は手書きヒントとファイル名の語の重なりによる**緩い判定**で、流用可否の結論ではない。
- [x] [review_gallery.html](tripo-refs/v2/review_gallery.html) に、既存候補の比較表示、フィルタ（重複候補あり・Drive実体あり・未仕分けのみ）、ビュー切替タブ、5 状態の仕分け＋メモ（`localStorage`）、Markdown コピーを追加。`python3 tools/build_ref_gallery.py` で再生成する（Drive へ接続せず、スナップショットだけで動く）。
- [x] 79件の重複棚卸し＆仕分け完了（新規3D化53件＋要リテイク4件[5モデル]＋生成済11件＋既存流用11件）。結果は [decisions.md](tripo-refs/v2/decisions.md)。`dearmars_assets_master.csv` の `status` に反映済み（`reuse`・`retake` を追加）。次は todo 53件の Tripo 3D 化と、retake 4件の参照画像修正。
- [x] retake 4件（5モデル）の参照画像修正・4面図が完了（2026-12-19）。p4_06 は 2 件に分割し、CSV は全 80 件（`done` 11 / `todo` 58 / `retake` 0 / `reuse` 11）。次は todo 58件の Tripo 3D 化。`_retake_backup/` は `.gitignore` で除外。
- [x] **Batch 1（2026-12-19）**: Phase 1 の残り 16 件（p1_12〜p1_23・p1_25・p1_28・p1_29・p1_32）を Tripo（HD v3.5 → Texture 3.5 → PBR → FBX、解像度は CSV 準拠: 1K は 1024 / 2K は 2048 / 4K は 4096 で書き出し）で 3D 化し、Drive の `tripo_v2` へ `<id>.fbx` でアップロード、CSV を `done` へ更新、`tripo_state.json` と `models.yaml` に Drive ID・SHA-256・Tripo ID を記録した。**Phase 1 の 3D 化は全 32 件で完了**（done 27 / reuse 5）。残りは Phase 2〜4 の todo 42 件。FBX 自体は Git に含めない（`tripo_v2/` は ignore）。
  - 1K（p1_22）は Tripo のテクスチャ生成が最小 2K のため、2K で作って 1024 で書き出した。4K（p1_23・p1_25）のテクスチャ生成は `detailed`（p1_09 の `extreme` より低コスト）。
  - 併せて `references.tsv` の未生成モデル欄（52 行）を空にし、p4_06 を p4_06a/b の 2 行へ分割して `tools/model_catalog.py` が通る状態に直した。
  - 未実施: 生成物のプレビューの目視レビュー（形状・テクスチャ）は行っていない。FBX の PBR 4 マップ名の有無のみ確認。Blender への読込は未検証。
- [x] **Batch 2（2026-12-19）**: Phase 2 の未生成 15 件（p2_01〜p2_15。p2_16 は既存流用）を Tripo（HD v3.5 → Texture 3.5 → PBR → FBX、解像度は CSV 準拠: 2K は 2048 / 4K は 4096 / 8K は 8192）で 3D 化し、Drive の `tripo_v2` に `<id>.fbx` で保管した（失敗 0 件）。`dearmars_assets_master.csv` は `done` 42 / `todo` 27（Phase 3〜4）/ `reuse` 11。ローカルは `tools/previs_onecut/assets/tripo_v2/lunar/`（Git 対象外）。
  - `p2_06_lunar_astronaut` は 4面図（front/right/back/left）のマルチビュー生成（HD v3.5・detailed・80000 面・三角形）→ テクスチャ 8K（4面図参照）→ PBR → Auto-Rig（biped・mixamo 規約）→ FBX（blender プリセット・8K・アニメーションなし）。FBX にスケルトン（ボーン 65 本）と PBR 4 マップ名を確認。CSV は quad 指定だが HD v3.5 は三角形のみのため三角形で生成した。
  - 未実施: 生成物のプレビューの目視レビュー（形状・テクスチャ）と Blender への読込・リグ動作確認。FBX の PBR 4 マップ名の有無のみ確認。
  - 解決済み: Drive の `p1_08_swing_arm_crew.fbx` 重複コピー（`13zYk1Gv9a4DfLzqxOfISUGklOMVIsH3M`）を、ユーザーの承認のうえ `gdrive files delete` で完全削除した（コネクタではゴミ箱移動が権限なしで拒否されたため）。台帳参照中の `1-NNW_5-oOChI1oatOXTHcfmPrM34a5xv` は残存を確認。`gdrive_dearmars_inventory.json` は次回の棚卸し再取得で重複が消える。
  - 残り: Phase 3〜4 の計 27 件。（→ Batch 3・4 で完了）
- [x] **Batch 3（2026-12-19）**: Phase 3 の未生成 19 件（p3_01〜p3_19）を Tripo（HD v3.5 detailed・三角形 → Texture 3.5 → PBR → FBX（blender プリセット・埋め込みテクスチャ）、解像度は CSV 準拠: 2K は 2048 / 4K は 4096 / 8K は 8192）で 3D 化し、Drive の `tripo_v2` に `<id>.fbx` で保管した（失敗 0 件・再試行 0 件）。ローカルは `tools/previs_onecut/assets/tripo_v2/aurora/`（Git 対象外）。`dearmars_assets_master.csv` は `done` 61 / `todo` 8（Phase 4）/ `reuse` 11。**残りは Phase 4 の計 8 件**（p4_06a・p4_06b・p4_07〜p4_12）。
  - `p3_04_aurora_pilot` は `p3_04_aurora_pilot_views/` の 4 面図（front/right/back/left）からマルチビュー生成（60000 面・三角形）→ テクスチャ 4K（4 面図参照）→ PBR → Auto-Rig（biped・mixamo 規約。p2_06 と同じ）→ FBX（blender プリセット・4K・アニメーションなし）。FBX にスケルトン（LimbNode 130 出現 = ボーン 65 本。p2_06 と同数）とスキンと PBR 4 マップ名を確認、アニメーションスタックは 0。CSV は quad 指定だが HD v3.5 は三角形のみのため三角形で生成した。
  - CSV と `references.tsv` の解像度の食い違いは CSV を優先した（`p3_17_sensor_mast` は CSV が 4K、`references.tsv` の注記が 2K だったため注記を 4K に直した）。`references.tsv` の p3 行は models 欄を埋めた。
  - 未実施: 生成物のプレビューの目視レビュー（形状・テクスチャ）、Blender への読込、窓ガラス・発光面の別作成が前提のもの（p3_01・p3_03）の確認、リグ動作確認。FBX の PBR 4 マップ名（basecolor / normal / metallic / roughness）の有無のみ確認。
- [x] **Batch 4（最終・2026-12-19）**: Phase 4 の未生成 8 件（p4_06a・p4_06b・p4_07〜p4_12）を Tripo（HD v3.5 detailed・三角形・単体画像 → Texture 3.5 standard + delight → PBR → FBX（blender プリセット・埋め込みテクスチャ））で 3D 化し、Drive の `tripo_v2` に `<id>.fbx` で保管した（失敗 0 件・再試行 0 件）。ローカルは `tools/previs_onecut/assets/tripo_v2/prehistoric/`（Git 対象外）。`dearmars_assets_master.csv` は **`done` 69 / `reuse` 11 / `todo` 0（計 80 件）**。
  - **全 Phase 完了**: v2 新規 69 件の 3D 化＋既存流用 11 件＝全 80 件。台帳は `models.yaml` 199 件で `model_catalog.py --check` 合格、`gdrive_dearmars_inventory.json` 439 件、`review_gallery.html` は 80 アセット・ローカル画像リンク 156 件で切れ 0。
  - 解像度は CSV 準拠（2K は 2048・1K は 1024 で書き出し。Tripo のテクスチャ生成は最小 2K のため p4_12 も 2K で作って 1024 で書き出した）。面数は CSV の `face_limit`（p4_06a/b 20000・p4_07 80000・p4_08 60000・p4_09 35000・p4_10/p4_11 30000）。
  - `p4_12_tall_grass_cluster` は CSV が quad 5000 面の超軽量だが、依頼が「アップ用高精細 1 モデル」であり、HD v3.5 は三角形のみのため **三角形 50000 面**で生成した（大量散布用ではなく、アップで映す 1 モデル）。散布に使うなら Blender 側で間引く。
  - 未実施: 生成物のプレビューの目視レビュー（形状・テクスチャ）、Blender への読込、スケール（CSV の `target_size_m`）の確認。FBX の PBR 4 マップ名（basecolor / normal / metallic / roughness）の有無のみ確認。次は `f3d` での一括目視確認。
- [ ] `models.yaml` の整合の確認: Drive に同名の重複がある `char_astronaut_apollo_female_4k.glb`・`char_astronaut_apollo_male_4k.glb`・`char_von_braun_v35_4k.glb`・FBX 1 件・`prop_f1_engine_bell_4k.glb`・`p1_08_swing_arm_crew.fbx`。台帳外のコピーなので、整理するかはユーザーが決める（今回は触っていない）。

検証: `build_ref_gallery.py` がローカル画像リンク 155 件の存在を確認（切れ 0）。ブラウザで 79 カード・既存 112 件の表示、フィルタ件数、仕分けの保存、画像の読み込みを確認した。`bash tools/check.sh` は実行していない（ゲーム本体に変更なし）。「Markdown でコピー」は、クリップボードを差し替えて出力内容（区分ごとの ID とメモ）を確認した。実際のクリップボードへの書き込みは未確認。

## Scene 7（v4 基準・v5 採用で方針を置き換え）

v4 の方針は[置き換えた判断](decisions.md#v5-採用で置き換えた判断)に移した。下のヘルメット参照画像は、v5 の 26 のバイザーで使える見込み。

- [x] 2026-12-18、F27 のバイザーアップ用ヘルメットの[参照画像 v01](v4-qa/s07_step_a/review.md)を Antigravity CLI の画像生成で作成した。Opus 5.5 High の独立検品で PASS。Tripo の入力として保存。
- [ ] ユーザーが参照画像 v01 から Tripo でヘルメットを制作する。
- [ ] 着陸形態の LM の参照画像を作る（v5 の 25 で使う）。

## Scene 6（v4 基準・作り直し対象）

- [x] 2026-12-18、ユーザーが承認した[参照画像](decisions.md#scene-6-の機体)から CSM・LM を Tripo Max 8K で再制作。[FBX 原本と部品の接触を調整した Blender 版](render-inputs.md#scene-6-の機体-v01)を Drive に保管し、テクスチャと SHA-256 を照合した。
- [x] 2026-12-18、調整版を Step A に組み込み、結合部のリング端面を接触させて [r04](v4-qa/s06_step_a/review.md#r04-の静止画と検品) の F23・F24 を同じ機体で描画した。Opus 5.5 High の独立検品で両コマ PASS（2 / 2）。
- [x] 2026-12-18、ユーザーが [r04 比較ボード](v4-qa/s06_step_a/r04/compare_board.png) の構図と新モデルを[承認](decisions.md#scene-6-の機体)した。
- [x] 2026-12-18、Step B の[試写 b06](v4-qa/s06_step_b/review.md)（720p・12fps・8秒）を制作。Opus 5.5 High の独立検品で b01〜b05 の指摘を修正し、b06 が PASS（1 / 1）。
- [x] 2026-12-18、ユーザーが b06 の動きと尺を[承認](decisions.md#scene-6-の機体)した。
- [x] 2026-12-18、b06 と同じ動作で 1080p・24fps の[完成版 m01](v4-qa/s06_step_b/review.md#完成版-m011080p24fps) を制作した。全192コマの機械検品と独立検品に合格。ローカル `.previs_colab_dist/s06_step_b/m01/out/scene6_step_b_m01.mp4`、SHA-256 `f907caf0…bd7a8e73f`。
- [x] 2026-12-18、ユーザーが m01 を Scene 6 の[採用版](decisions.md#scene-6-の機体)とした。
- [x] 2026-12-18、ユーザーが m01 を Drive の `OP制作/Scene06` に納品した。Drive のメタデータで保存先と 13,086,934 bytes の一致を確認。[完成版（Drive）](https://drive.google.com/file/d/1EsTpODXteJLFJ6KjQsesVF3ykvWrtepF/view)

[Step A r03 の比較ボード](v4-qa/s06_step_a/r03/compare_board.png)は旧機体の比較用の記録。

## Scene 5（v4 基準・作り直し対象）

- **完了** — Step A の全6カットは独立レビューに合格し、2026-12-17 にユーザーが構図を承認した。[r100 比較ボード](v4-qa/s05_step_a/r100/compare_board.png) ／ [検証記録](v4-qa/s05_step_a/review.md)
- **完了** — Step B の [統合試写 b05](v4-qa/s05_step_b/review.md#統合試写-b05)（720p・12fps）は、2026-12-17 にユーザーが内容を承認した。
- **完了** — 1080p・24fps の [完成版 m01](v4-qa/s05_step_b/review.md#完成版-m011080p24fps) を、b05 と同じ動作で制作した（2026-12-18）。全420コマの機械検品と、全6カットの独立検品に合格。ローカル `.previs_colab_dist/s05_step_b/m01/out/scene5_step_b_m01.mp4`、SHA-256 `8f081f92…c481ce4f8`。Colab は停止済み。2026-12-18 にユーザーが Scene 5 の採用版とした。[完成版（Drive）](https://drive.google.com/file/d/1Uw-_wwNAxL8F7jpcJgmzVhvjRELAiFBy/view)

## その他のシーン

- Scene 1〜4 は採用済み（Scene 4 は 18 だけを作り直す）。Scene 5・6 は v5 に合わせて作り直す。Scene 8 にあたる 26〜31 の映像化は未確定。[シーン一覧](scenes/README.md)
- [過去の進捗](https://github.com/yakitama5/mars-terraforming/blob/02672d3/docs/opening-previs/TASKS.md)
- [x] **FBX 7件リテイク（2026-12-19）**: 一次検品（[f3d_qa_report.md](tripo-refs/v2/f3d_qa_report.md)）と目視の結果を受け、`p1_07`（8K/10万面）・`p1_08`（4K/10万面）・`p1_10`（4K/10万面）・`p1_11`（8K/10万面）・`p4_05`（4K/5万面・`reuse`→`done`）・`p1_14`（4K/8万面）・`p3_10`（4K/8万面）を HD v3.5 `detailed`・単体参照画像で作り直した。いずれも `face_limit` 上限エラーなし（指定値のまま）。FBX は PBR 4 マップ埋め込みを確認し、Drive `tripo_v2` へ新規アップロード、`tripo_state.json`・CSV・`models.yaml`・`references.tsv`・ギャラリーを更新。**`done` 70 / `reuse` 10 / 計 80 件**。旧ローカル FBX は `tripo_v2/_retake_backup/`（Git 対象外）に退避。旧 Drive ファイルは自動削除せず、旧 File ID 一覧を [decisions.md](tripo-refs/v2/decisions.md) に残した（手動整理待ち）。未実施: Blender への実読込確認、各メッシュ工程のプレビュー目視（最終 f3d 比較のみ実施）。
- [x] **v2 全80件の Blender 5.3.1 実読込検証（2026-12-19）**: 読込 80/80 成功、PBR 4マップ接続・色空間（Base=sRGB、他=Non-Color）の異常 0。リグは p2_06・p3_04 が65ボーンで屈曲テストも破綻なし。金箔・バイザーはそのままで金属質、補正不要。p4_05 は約46°傾斜、p1_04 は約5°。glTF 読込のボーン球（Icosphere）除外と、reuse の原点・スケール差に注意。詳細は [blender_qa_report.md](tripo-refs/v2/blender_qa_report.md)。復元は `tools/sync_v2_assets_from_gdrive.py`、検証は `tools/validate_v2_blender_assets.py`、撮影は `tools/render_v2_blender_check.py`。肘・指までの詳細ポーズと本番ライティングでの質感確認は未実施。

## 共通 v2 アセットローダー（2026-12-19）

- [x] [v2_asset_loader.py](../../tools/previs_onecut/v2_asset_loader.py) を追加。`load_v2_asset(id, target_size_m=, scale_mult=, tilt_fix_deg=, ground=, center_xy=)` が root Empty を返す。階層は `root(スケール) > fix(傾き補正＋接地オフセット) > 取り込み物` で、Apply Scale を使わず「傾き補正 → 寸法スケーリング → 接地」の順を構造で固定する。ボーン球は `pose_bone.custom_shape` から厳密に特定して除外し、PBR は Base Color=sRGB・他3マップ=Non-Color を検査・修正する。傾き補正は `p1_04` Y+5°・`p4_05` X+46° を内蔵。
- [x] Blender 5.3.1 の実読込で確認（`p1_04`・`p4_05`・`p2_06`・`p3_04`・`p4_02`・`p1_08`）: 補正後の主軸の Z からのずれは p1_04 0.5°・p4_05 0.2°、接地後の底面 Z は 0、65ボーンの p2_06/p3_04 とボーン球を持つ reuse GLB（p4_02）も寸法が崩れず Icosphere は 0、PBR 異常 0。
- **既存 Scene 1 にロケットは登場しない**: Scene 1 は星空→AURORA→火星→タイトル（Frame 01〜04）。ロケット発射は **Scene 5（Frame 19〜22、組み立て→5カウント→点火→ホワイトアウト）**。Scene 1 v2 の組み直しは下記「Scene 1 v2」で着手済み（ローカル検証まで）。

## Scene 1 v2（Frame 01〜04）組み直し — ローカル検証版

- 実装: `tools/previs_onecut/aurora_assembly_v2.py`（AURORA 19 部品の組立モジュール・親 Empty 1 つ）/ `scene1_v2.py`（World・火星・ライト・カメラ・タイトル・出力）/ `scene1_v2_plan.py`（numpy のみの軌道計画と audit）。旧 `v4/scenes/s01_*` は無変更で比較用に残す。
- 実行: `blender -b --python tools/previs_onecut/scene1_v2.py -- all`（audit / turnaround / keyframes / playblast / encode 単独も可。約 11 分）。
- 出力（gitignore 済み・非コミット）: `tools/previs_onecut/assets/v2_gallery_models/_scene1_v2_check/` の `aurora_v2_turnaround.png` / `scene1_v2_keyframes.png` / `scene1_v2_motion_preview.mp4`。
- 設計: 船は 36m に正規化、機首 +Y・上 +Z。カメラは原点固定で回転・焦点距離・DoF・ロールのみ動かし、船が相対移動する（log 距離）。ライトは `light_linking` で Sun_Mars（火星のみ）/ Sun_Ship（船のみ）に分離。
- Gate 1（Opus）反映: 絵コンテ座標からの軌道逆算、ライト分離、方向 slerp 照準、タイトルの透明ミックスフェード、星 ~1px、ラジエーター/翼の配置、テクスチャ 2048 制限。
- Gate 2（Opus）反映: 大気リムの符号（位置ベクトルで昼側マスク化）、火星暗部のパレット補正と法線弱化、火星テクスチャ回転、タイトル幅 34%・字間・疑似グロー・フォント候補、ベル/翼の照り返し強化と背面リム Sun、船の姿勢を火星へ向ける、F3 までのパン緩和（ピーク約 31°/s）、F4 の遅いプッシュ、代表コマ差し替え。
- 未反映・先送り: ラジエーターを放熱フィンとして立てる造形（M5）、窓の暖色/シアンの透け、Sun_Ship 方向の定数化、後退速度の指数増加（慣性飛行との矛盾）、火星位相 58°→40〜45° の再検討。
- 未検証: EEVEE（試写は Cycles 10spp）、ffmpeg 不在のため Blender FFMPEG で mp4 化、コンソール/座席の内装配置の目視、Scene 2 開始状態との接続、`tools/check.sh`。MLI↔居住区A の隙間 0.49 units（浮いて見える可能性）。火星リムは f92 頃から右端に先出しされる（意図した予告）。
- 次の判断: ラジエーター造形の修正有無、火星位相、Colab 本描画へ移す時期。

### Scene 1 v2 本番出力済み（上記ローカル検証版を更新）

- v5 01〜04。旧組立・共通ローダーを使用。カメラの曲線移動、追尾遅延、MLI継手、尾灯の接地、噴口の陰影、遠景の機首方向を修正。非人型キーフレーム制御で Tripo モーション生成なし。
- 独立検品は Cycles 960×540 40 spp が3回目、EEVEE 854×480 12fps が初回で全4カット合格。ユーザー採用は別。L4切断後、Drive経由で Tesla T4 OptiX、Blender 5.3.1 Cycles 64 spp。全264枚と進捗ログを [Drive](https://drive.google.com/drive/folders/1bCWneYtMgknBOSeDaREf6thOlWX8Lo5w) に保存。MP4のSHA一致、全コマ復号・代表画確認、VM停止済み。
- 出力基点は `tools/previs_onecut/assets/v2_gallery_models/_pipeline_runs/`（Git対象外）。`scene01/` に `keyframes_iter_3.png`、`scene01_480p12_iter_1.mp4`、`motion_metrics_iter_1.json`、`review_log.json`、`scene01_720p24_final.mp4`、`handoff.json`。終端は36.5mm、AgX Medium High Contrast。次はScene 2の発光開始と照合。
- `bash tools/check.sh` 合格（Flutter 711件）。旧版SHAリストの91件はローカルに無く照合不可。今回のパックは再読込で未格納画像なし。遮蔽部全接触、VM消失後の途中再開、iOS実機は未検証。

### Scene 2 v2（05〜10）本番出力済み

- v2マンモス・狩人3人・槍・木・岩と旧版の走路を使用。Tripo生成の走りは20f以降に両足が止まるため、胸の前傾を既存走行に重ねた。`assets/motion_cache/scene02_p4_02_run.fbx`、同03・04を保存。以降はキャッシュを使う。
- 静止画5回目5/5、動画2回目6/6。岩・脚の裂け・鼻・槍と草の重なり、二重の太陽、急回転を修正。全318枚の復号とPTS・636原画の数値検査済み。等速目視と別角度の全接地実測は未実施。前作とのカメラ行列・レンズ差0。ゲーム変更なし、`bash tools/check.sh` 合格、iOS未実施。
- `_pipeline_runs/scene02/` の `keyframes_iter_5.png`、`scene02_480p12_iter_2.mp4`、`motion_metrics_iter_2.json`、`review_log.json`、`handoff.json` を参照。画像52・VDB5・外部参照0。[本番一式](https://drive.google.com/drive/folders/1pywY3InCmyBrZFxqn8GrX104PdV0Nbic) はgdriveで読み戻しSHA一致。共通の公式配布はRenderWork/_cacheに保存。
- Mac本番完了。636コマ、26.5秒。制作コミット `acec67c`。

### Scene 3 v2

- 11〜13。Scene 2 のマンモス・狩人3人・槍・走行FBXを継承。月面、走者の接地、波頭、終端減速を修正。静止画4回目5/5、試写2回目3/3。EEVEEの赤い閃光は再撮影で解消。168コマ復号、336原画検査。右母趾球の支持標本不足、等速目視は未実施。
- [Drive本番一式](https://drive.google.com/drive/folders/10NtjzmWTYPHnpJIJ83AwpkgEYgGKhLEc) をSHA照合。画像51、VDB4。前作との平均差1.36/255、旧Scene 4開始位置・レンズ差0。
- 検査記録は `_pipeline_runs/scene03/` の `review_log.json`、`motion_metrics_iter_2.json`、`handoff.json`。`bash tools/check.sh` 合格。iOS実機は対象外。次の接続条件は「Scene 4 は月・海・巻雲・World、43.5mmと波時刻7.66667を継承」。
- Mac本番完了。336コマ、14秒。制作コミット `a5ec537`。

### Scene 4 v2

- 14〜18。旧版の人物・完成動画は使わず、p4_04と既存工房・道具・図面で架空の設計者を構成。Tripo作図動作を胸などに反映。静止画4回目5/5、動画4回目5/5。前腕が一時的に主図を隠す。手首・鉛筆と衣装・塔腕の交差を修正し、試写の一過性発光は再描画比較で除外。全216枚復号、432原画検査。ユーザー採用は未確認。
- [Drive本番一式](https://drive.google.com/drive/folders/1wZQH52NuDp4K2IEU4KJsbwwQYQqN6rKK) はSHA一致、パック画像82、外部依存0。
- 検査記録は `_pipeline_runs/scene04/` の `review_log.json`、`motion_metrics_iter_4.json`、`handoff.json`。`bash tools/check.sh` 合格。iOS実機は対象外。次の接続条件は「Scene 5 は最終カメラ速度と各4mの段間、右の支持腕と機体の親子関係を継承」。
- Mac本番完了。432コマ、18秒。制作コミット `5db7ff9`。

### Scene 5 v2

- 19〜22。前作の段と右塔、v2機器、5基のノズルをキーフレーム制御。Tripo追加なし。噴流、放水、支持腕、灯具と終端の白を調整。静止画4回目4/4、動画4回目4/4。EEVEEで影バッファ警告と黄変があり、再描画照合で黄変を解消。全144枚と原画288コマの干渉を検査。試写の飛沫はやや粗い。
- [Drive本番一式](https://drive.google.com/drive/folders/1amoUSHFxEP8G604AJdD3uHhbln0ViHqD) はSHA一致、パック画像69、外部依存0。
- 検査記録は `_pipeline_runs/scene05/` の `review_log.json`、`motion_metrics_iter_4.json`、`handoff.json`。`bash tools/check.sh` 合格。iOS実機は対象外。次の接続条件は「Scene 6は試写f288の白から月面に移行。カメラは継承しない」。
- Mac本番完了。288コマ、12秒。制作コミット `eff0042`。

### Scene 6 v2

- 23〜25。v2着陸船、女性飛行士1人、青金の国際探査旗、月面と地球。Tripoの旗立てを胴・首・右腕に使用。静止画4回目5/5、動画2回目3/3。旗竿の継ぎ手、影、地球の出現を修正。96枚全固有、192原画で足滑り・握りの交差0、前作白と試写冒頭は画素一致。粉塵は控えめ。
- [Drive本番一式](https://drive.google.com/drive/folders/1_j0PVeqOVELi5TX0HYRGDTPVMLirrH7I) はSHA一致、画像52、外部依存0。再構築はscene6_v2、原画計測はscene6_metrics、2回目のカメラ補正はscene6_arc.py -- --saveの順。
- 検査記録は `_pipeline_runs/scene06/` の `review_log.json`、`motion_metrics_iter_2.json`、`handoff.json`。`bash tools/check.sh` 合格。iOS実機は対象外。次の接続条件は「Scene 7はScene 6 f191/192の65骨と金面・開口・殻・光源を継承し、同じバイザーへ接近」。
- Mac本番完了。192コマ、8秒。制作コミット `6d0cb79`。

### Scene 7 v2

- 26〜31。月面の最終姿勢からバイザーを抜け、操縦士、AURORA、火星と題字、暗転へ。Tripoの操縦動作を `assets/motion_cache/scene07_p3_04_pilot.fbx` に保存。握りと座席、バイザーの縁を修正。共通組立で見つけた前翼の約36mmの隙間に対し、Scene 7で4翼の取付金具を追加。Scene 1は既存版を保持。
- 静止画3回目と試写2回目で合格。全132コマ復号、264原画計測。バイザー通過付近の角加速度と遠景の加速は警告あり。比較画では動きの飛びなし。接触検査は全方向を網羅していない。
- [Drive本番一式](https://drive.google.com/drive/folders/12mm5c4N45eBVC5tsZvJHUBsxsV3_ovpL) はパック画像126、外部依存0。`_pipeline_runs/scene07/` の `keyframes_iter_3.png`、`motion_sheet_iter_2.png`、`motion_metrics_iter_2.json`、`review_log.json` に記録。最終カメラと累積FBX一覧は `handoff.json` に保存。
- Mac本番完了。264コマ、11秒。制作コミット `ae0ce3a`。

### 2026-12-21 全7シーンの本番と再開手順

- Drive接続待ちを解消し、Scene 2冒頭でユーザーの指示によりローカルに切り替えた。Colab L4を停止し、サーバー側の稼働セッション0を確認。Driveの書き込みはRenderWork内に限定。旧連番は残し、Scene 2から7までMacで1コマ目から順に描画。Scene 1のみT4版。再実行にColabは不要。
- MacのMetalを利用できる権限で、リポジトリ直下から `python3 tools/previs_onecut/previs_local.py` を実行。Blender 5.3.1、パック済み入力・監査JSON、Scene 1完成版、ffmpeg（環境変数 `FFMPEG` または `scene01/ffmpeg.path`）を使う。Scene 2初回は6.547秒。Cyclesの光線追跡とOpenImageDenoiseの両方がApple M5 Pro Metalで、CPUデバイスは無効。煙が重いScene 5は合計約9時間45分。
- 出力基点の `sceneNN/metal_frames/` にPNG、設定、進捗とSHA-256を保存。再実行時に全2,148枚を照合し再描画なしで結合。本番MP4は `sceneNN/sceneNN_720p24_final.mp4`。Scene 5の281〜288枚目とScene 6の冒頭にある白転中の同一復号画は、別々に描画したPNGに由来。全PNGのハッシュはシーン内で固有。
- `Dear_Mars_720p24_final.mp4` は無音、H.264、1280×720、24fps、2,412枚、100.5秒。全編復号、連続PTS、個別版との全フレーム一致を確認。`master_check.json` にSHA-256を保存。試写通し版は `Dear_Mars_480p12.mp4`（1,206枚）。
- `joins_720p.png` に全境界の前後を保存。Scene 4の最初の12枚は海面中央だけ前作終端から徐々に反射を強め、平均絶対輝度差を10.21から0.88へ軽減。全境界は順に0.49、4.35、0.88、1.99、0.01、1.42（255段階）。補正前の `Dear_Mars_720p24_direct.mp4` も保存した。
- 本番代表画と境界を目視し、Python構文検査と `bash tools/check.sh` 合格（Flutter 711件）。本番全編の等速目視、実行中の強制終了試験、iOS実機は未実施。ユーザーによる映像採用判断は別途。
