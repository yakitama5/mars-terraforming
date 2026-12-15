# Dear Mars OP Scene 5 再開ガイド

## 2026-12-16 新6カット案

ユーザーは旧4カットから添付6枚に基づく17.5秒案へ変更。まず[変更計画とStep Aの設計](scene5_six_cuts.md)を提示する。旧r30は静止画までで保留。ローカルBlender 4.5.18でFBX21点と画像103点の同期検証、全21点の底面・高さ・リンク複製とPBR4入力、3尺の主点投影を確認。Drive実配置、6セット構築、L4描画、統括レビュー、Scene 6接続は未検証。

## 2026-12-16 Scene 5 r27 動作改修版

[確認用 MP4](https://drive.google.com/file/d/1T92mOxRni8_xWs3s0CXqcX5kSKtmL7aT/view) ／ [v4・r23・r27 比較](https://drive.google.com/file/d/17yCjxCmNNgiM0wCdnj691d0nSeHrgdpy/view)。描画コードは 6cb4b29。船内はカメラ振動、F20 は発光・色補正と蒸気の重なり、F21 は質量変化を伴う離床と煙、F22 は回頭後の慣性飛行に更新。F21 は5倍、F22 は4倍に時間圧縮。f240 のカメラと機体は r23 と同一。f239 は新しい速度に合わせて変更。Scene 6 へは s05-r27-preview/endpoints_f239_f240.json を渡す。ユーザー承認までマスターを描かない。

Claude Code Opus 5.5 は比較・動画とも試写に条件付き OK。画面なしの AVPlayer で1倍速再生、120枚取得、欠落0。全120枚のシート、原寸12枚、上昇30枚、追跡データを審査。実時間の連続目視は未実施。船内振動の体感、F19 と F20 で点火の瞬間を重ねる編集、F21 の広角での視認性と炎の長さ、F22 の回頭後の姿勢・LM 脚の表現が確認事項。[r27 引き継ぎ ZIP](https://drive.google.com/file/d/1LdutKUvh2HJZZwt5j65pL_7wgWOlTmM2/view) は内部131点と Drive の SHA-256 一致を確認。以下の r23 は旧版。

## 2026-12-15 Scene 5 r23 確認用試写

[10秒試写](https://drive.google.com/file/d/1LTQEn2dMFlRsiBGkh8DUZl7ADLMmFAC3/view) ／ [比較](https://drive.google.com/file/d/1OyNMYMjSViPu2xJPuif90l_anm_dl1w5/view) ／ [境界](https://drive.google.com/file/d/14EMTKAN-5Iy2kh8HaPJJRll-9eDKVicJ/view) ／ [モデル](https://drive.google.com/file/d/1AISyujf-EN-LPLdNNcN_mnE3tn0E3yO5/view)

ユーザーが pass10full の船内と点火の品質を不十分と評価。追加21点は受領済み。正本化 2d6e911、改修 3a117b1、db39b7f、62d7267、中間版 b2d3e34、提出版 ef32a85。F19 は新規7点と関節付き4K男女、F20 は新規5点を使用。F21・F22 の固定広角と軌道終端を維持する。F20 はマスター候補にする前に右の固定爪の当て板を見せ、金〜橙の外周と背景の明暗差を強める。試写のユーザー承認まで1080p・24fpsを描画しない。

Claude Code Opus 5.5 の比較・試写判定は OK。MP4 は1280×720、12fps、120固有コマ、10秒。1倍速の AVPlayer 出力とデコード画像で検証。実時間の動画を画面上で視認する審査は未実施。ユーザー確認待ち。Drive 読み戻し SHA-256 は `4b617e8aa6d37ba140a120414540658ea936d428232f8e6910e9b64f10fb45f8`。

[r23 引き継ぎ ZIP](https://drive.google.com/file/d/1GjtFP560axyeQ5hvJS5GsvPSX8H23iws/view) は Drive 読み戻しと内部135件を確認済み。SHA-256 は `86577fa7bf36b5e001fbf5b49135aecaee5b3c319353df18870d305bbff23fdb`。

再開時は develop の ef32a85 以降を使用する。[正本台帳](render-inputs.md) に従いモデルを復元し、リポジトリ直下で `shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` を実行する。Tripo の GLB は ZIP 外。ZIP の qa/clamp23.py は r23 専用の配置を再現するため、配置変更時は併せて更新する。F22 の引継ぎは s05-r23-preview/endpoints_f239_f240.json を使用。旧 pass10full からの差分と審査履歴は [検証記録](v4-qa/s05_launch_multicut/review.md) を参照。

### 以下は旧試写 pass10full の履歴


`origin/develop` の `8873799` から専用 worktree とブランチ `codex/opening-scene5` を作成し、描画ソースを `95352e8` として `develop` に反映した。Terra 6.1 High が制作し、Sol 6.2 Max が比較ボードと実試写を独立レビューして PASS。1280×720・12fps・120固有コマ・10秒。Drive の実ファイルを読み戻して SHA-256 を照合し、L4 停止後のアクティブ0件を確認した。1080p・24fps マスターはユーザー承認後に描画する。 [試写を再生](https://drive.google.com/file/d/1aph_gCKrRm4RFaLsm2b3VkNQh7oYrKJa/view) ／ [絵コンテ比較](https://drive.google.com/file/d/1SnPDjUoDgQ4TpCU_bZxkZGjmBUMNNtNc/view)

新しいセッションでは最新 `origin/develop` と [現在地](TASKS.md#scene-5-の現在地)、[試写検証記録](v4-qa/s05_launch_multicut/review.md#全尺試写の検品と保管pass10full)、[OP 制作フロー](codex_scene_workflow.md)、[絵コンテ v4](storyboard-v4/README.md) を確認する。今回のユーザー指示は過去の文より優先する。

## 別セッションでの再開

モデルの受領後、修正用プロンプトを新しいチャットに貼って再開する。引き継ぎ ZIP には同じプロンプト、絵コンテ F19・F20 の原画、前回試写 `pass10full` と比較資料、Scene 6 への終端画像・姿勢データを収録した。展開した13点を `manifest.json` で照合し、Drive から再取得した Markdown と ZIP もローカルの SHA-256 に一致した。 [修正用プロンプト（リポジトリ）](scene5_revision_prompt.md)

| Drive の資料 | サイズ | SHA-256 |
| --- | ---: | --- |
| [修正用プロンプト](https://drive.google.com/file/d/1owxU9aHN0D7OlVpQbwVsbX5on9bZZC1B/view) | 5,386 bytes | `6e5b69b91d5376ab06c2fa43a8d6b16e607bd0c8e991566ca49b4b2aaa5da9c5` |
| [Scene 5 修正引き継ぎ ZIP](https://drive.google.com/file/d/1Sq3N3OpHcZcpudZCAk-G9ZJobd8Bi99i/view) | 15,039,458 bytes | `cc8a636ac9fa601acf33466ce5b62e879b7610ec722aec6a2af6ae5d43626ab8` |

## Scene 6 への引き継ぎ

- 本編の 24fps タイムラインでは F22 終端が `f240`。12fps 試写は奇数コマを使うため、試写の終端は `f239`（デコード添字119、PTS 119/12秒）。カメラの焦点距離・シフト、カメラと CSM・LM・S-IVB のワールド行列とクォータニオンを両コマで記録した。Blender ワールド座標はメートル、Z 上向き。 [終端データ](v4-qa/s05_launch_multicut/pass10/endpoints_f239_f240.json) ／ [配布 MP4 の f239](v4-qa/s05_launch_multicut/pass10/scene5_preview_f239_mp4_decoded.png) ／ [ネイティブ f240 原画](v4-qa/s05_launch_multicut/pass10/scene5_f240.png)
- `f240` のカメラは `[1165, 49, 16]`、34 mm、シフト `[0, 0]`。銀色 CSM と金箔 LM の結合姿勢を保ち、SPS の単一ベルと青白い噴流から LM までの並びを F23 の開始画へ引き継ぐ。現行 S06 の開始位置とカメラは別の座標系で定義されている。F22 のワールド行列を S06 の空間に合わせ、F23 の寄りで地球を下へ、S-IVB を左へ抜き、機体の見かけの位置・姿勢・速度・明るさを接続ボードと実動画で照合する。 [絵コンテ F22〜F23](storyboard-v4/part3_orbit_moon_finale.md)

## Scene 4 からの引き継ぎと絵コンテ

1. [Scene 4 採用全尺 MP4](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view?usp=drivesdk)（`dear_mars_scene4_v40_11_1080p_24fps_clean.mp4`、95,936,112 bytes、SHA-256 `29fa130459145785a592e84db9b068e90d58c2dca88343ede3c3b2b76e58a0b2`）。1920×1080・24fps・18秒・432固有コマ。制作コード基点 `bd8d8c718fc400de2476f8b4a88c241d8390e36e`、[完成と接続の検証](v4-qa/s04_workshop_to_pad/review.md#21-2-完成マスターと検証)。ユーザーが全編を見て完成・採用を明示した。
2. [Scene 5 引継 ZIP](https://drive.google.com/file/d/117_TFBcOpDp2O10BWD8X2cZc-PgEKDBH/view?usp=drivesdk)（4,725,998 bytes、SHA-256 `b02911606e260e8917087eec27fc3f0f9dd577866b842ec621eed04be86af6eb`）を取得して SHA を確認し、展開後 `manifest.json` の各 SHA を照合する。`scene4_f432_raw.png` は実描画の最終原画、`scene4_f432_mp4_decoded.png` は採用 MP4 からデコードした最終コマ、`endpoint.json` はその撮影情報。両者は圧縮の有無が違う。FFmpeg と macOS AVFoundation で MP4 の432固有・PTS連続を独立確認した。原画→MP4終端の SSIM は native 0.997109／720換算 0.997858。
3. Scene 4 f432 → Scene 5 f001 は **Block A→B の意図的ハードカット**。f432 は海岸・VAB・発射台・塔・夜明けの見え方の参考であり、終端カメラを B1 に流用したり SSIM 一致を要求したりしない。終端は位置 `[800.0, -262.5694, 39.0]`、レンズ36mm、shift `[-0.0615, 0.1216]`。古い `master_1080p/scene4_last.png` と旧 endpoint は履歴で、今回採用版の代わりにしない。
4. [Part 2 F19〜21](storyboard-v4/part2_moon_workshop_launch.md) と [Part 3 F22](storyboard-v4/part3_orbit_moon_finale.md)、既存の `tools/previs_onecut/v4/scenes/s05_launch_multicut.py`・`spec.py`・旧比較ボードを確認する。現 spec は 69.5〜79.5秒、240コマ・10秒、F19〜22 の4カット。実際のカメラキーは B1 f1〜60、B2 f61〜120、B3 f121〜179、B4 f180〜240（コード上の古いコメントは B4=181 と書いてある）。各境界の直前・直後、照明・世界・物体を実画で調べ、過去の仮版の表記を採用仕様にしない。Scene 5→6 は連続なので、後続作業では B4 終端のカメラ・CSM・LM の姿勢を記録し、F22→F23 で背景が画外へ抜ける連続性を確認する。現 S06 は別の座標と角度で初期化しており、連続性はまだ実装・検証済みではない。旧 Pass 2 の比較は [F11〜21](https://drive.google.com/file/d/1veHIrRR99CjDjSmB5NDueoTR4SR1oxVJ/view?usp=drivesdk) と [TASKS の過去の検証記録](TASKS.md#過去の検証記録--pass-2-の目視結果) にある F22〜32 を参照。

## 素材と未解決の範囲

`tools/previs_onecut/assets/tripo_blender/` は Git 管理外。[素材復元と台帳](render-inputs.md) の Drive フォルダから取得し、`shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` を実行する。Scene 5 の極近用に用意した 4K BaseColor/ORM は次の3点（ローカルと以下のDrive個体のSHA一致、identity JSON は [s05_4k_prep](v4-qa/s04_workshop_to_pad/s05_4k_prep/)）。旧バイナリの検索結果に個体が現れなかったため、照合済みの同一素材を正規フォルダへ追加保存した。既存個体との重複の可能性がある。

| 素材 | Drive 個体 | SHA-256 |
| --- | --- | --- |
| `char_astronaut_apollo_female_4k.glb` | [女性](https://drive.google.com/file/d/1yj1Eset9mMUPsd0h3Q68TPza6zhQkYMq/view?usp=drivesdk) | `3eb8394931d237cc3a76cbc98e25e17fdb378a0d8cfc79be966204f03de2eea3` |
| `char_astronaut_apollo_male_4k.glb` | [男性](https://drive.google.com/file/d/1nvTYexHwUhep-BbQLtEI1Jlsx_T0zwvk/view?usp=drivesdk) | `8b2b643c1fc9bbcbee2a7c1ee52d5f6d37d0d6e5432dc252e6583e7e8a2baccc` |
| `prop_f1_engine_bell_4k.glb` | [F-1 ベル](https://drive.google.com/file/d/1-57Y2StcYy-L-1zxIin2EWijQTALhDg4/view?usp=drivesdk) | `4959139d97cd134bc90a5493829c7f9cb802e0d038bfa74397cf80d9589ded5b` |

`pass10full` の Scene 5 は、`spec.py` の専用キー `s05_astro_female_4k`・`s05_astro_male_4k`・`s05_f1_engine_4k` と `run_scene_colab_cli.sh` の Scene 5 梱包でこの3点を使用した。実読込で BaseColor・ORM は4096×4096、Normal は2048×2048、飛行士は各78ボーンと確認した。新しい Tripo モデルの用途と差し替え範囲は、受領後に現物を見て判断する。 [前回の実読込記録](v4-qa/s05_launch_multicut/pass10/input_verify.json)

F19 は手前女性と右奥男性、閉じた金バイザーと窓の点火光、F20 はF-1 5基・固定腕・炎煙の白飛びや遮蔽、F21 は固定広角の海岸と共有地形、F22 は地球の弧と分離方向を重点に確認する。過去の Pass 2 には F19 の男性が画角外、F20〜21 の白飛び、F22 の地球が平板に見える指摘があり、現状の再評価が必要。既存の意図的なカット構成を確認し、演技・カメラや尺を勝手に確定させない。

## 描画と保存

[OP 制作フロー](codex_scene_workflow.md) に従い、Colab CLI の L4 でアップロードと実行を分ける。Scene 5 は `run_scene_colab_cli.sh` で環境を用意し、`run_s05_review_colab.sh` の `stills` で比較用原画、統括確認後に `preview` で全尺を描画する。試写は配布 MP4 の全コマをデコードし、実12fps・120固有コマ・10秒・PTS連続を照合する。区切りでは stop し、`colab --auth=oauth2 sessions` で `No active sessions` を確認する。1080p・24fps マスターはユーザー承認後。成果物の Drive 保存、SHA、採用結果・未検証は TASKS と検証記録へ、ユーザーの評価・方針は project-memory に残す。 [再現手順と検証範囲](v4-qa/s05_launch_multicut/review.md#再現手順と検証範囲)
