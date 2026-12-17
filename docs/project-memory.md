# プロジェクトメモリ

## 2026-12-17 Scene 5 Step A（`r100`）Cut 03 地面刷新・Opus 5.5 PASS 達成（全 6 / 6 合格）

- ユーザー評価（`r91` の Cut 01/02/04/05/06 は合格で維持、Cut 03 のみ地面の殺風景さを解消するため Tripo Max 30万ポリゴン→8Kテクスチャ→PBR→8K FBX モデルと高精細地面テクスチャを新規生成して厳格レビュー PASS まで継続）に対応。
- **新規生成素材（4工程目視レビュー合格・SHA-256 台帳登録済）**:
  - Tripo Max 8K PBR FBX 3点: `s05_pad_rubble_gravel_8k.fbx`（瓦礫・砂利）、`s05_pad_barrier_cables_8k.fbx`（ケーブル付きコンクリート障壁）、`s05_pad_equipment_pipes_8k.fbx`（極低温配管・タンクスキッド）。
  - 4K シームレス地面テクスチャ 2点: `launchpad_concrete_apron_4k.jpg`、`launchpad_gravel_shoulder_4k.jpg`。
- **最終成果物（`r100`）**: [r100比較ボード](opening-previs/v4-qa/s05_step_a/r100/compare_board.png) ／ [Cut 03 最終静止画](opening-previs/v4-qa/s05_step_a/r100/cut03_f157.png)（Cut 01/02/04/05/06 は `r91` 承認版をそのまま維持、中間 `r91`〜`r99` と ZIP は整理済み）。**Claude Opus 5.5（`effort=high`・`Bash` 許可）で Cut 03 `VERDICT: PASS`** を取得（小修正メモ: 黒配管のわずかな接地影・たわみと LOX 球の微調整は任意）。
- **実施／未実施検証と次**: `py_compile`、`bash -n`、`shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` 全通過、Colab L4 セッション停止済み（`No active sessions found on server.`）。アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は非変更のため `bash tools/check.sh` と iOS 実機検証は未実施。次はユーザーの Cut 03 最終確認・Step A 承認後に Step B（720p × 12fps 試写動画）へ進む。

## 2026-12-17 Scene 5 Step A（`r91`）Opus 5.5 厳格レビュー全 6 / 6 PASS 達成

- ユーザー指示（`/goal` 全カット PASS まで継続、Claude Code レビューへ `Bash` 拡大クロップ許可＋7行厳格フォーマット強制、Codex CLI `gpt-6.3-astra` 併用可、Colab L4 5回連続503時は一時的に T4 フォールバック可）を反映し、Scene 5 Step A の改善ループを完遂。
- `tools/previs_onecut/v4/run_s05_step_a_colab.sh` に `COLAB_GPU_TYPE`（デフォルト `L4`）対応、`tools/previs_onecut/v4/s05_step_a.py` に `L4`/`T4` 両対応を追加し、L4 503 連続後の T4 切替描画を実検証済み。
- **最終成果物（`r91`）**: [r91比較ボード](opening-previs/v4-qa/s05_step_a/r91/compare_board.png)（1280×720 × 6カット＋6 JSON、中間 `r42`〜`r90` と ZIP は整理済み）。**Claude Opus 5.5（`effort=high`・`Bash` 許可）で `VERDICT: PASS 6 / 6`** を取得。
- **実施／未実施検証と次**: `py_compile`、`bash -n`、`shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` 全通過、Colab GPU セッション停止済み（`No active sessions found on server.`）。アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は非変更のため `bash tools/check.sh` と iOS 実機検証は未実施。次はユーザーの Step A 構図承認後に Step B（720p × 12fps 試写動画）へ進む。

## 2026-12-17 OP 制作の分担

[進行手順](../.agents/skills/previs-orchestration/SKILL.md) に軽量担当と厳格レビューの返答形式を集約。L4 の一時的な割当失敗5回で T4 に切り替える。Scene 5 は既存セッションの再利用に対応。実際の切替と稼働中の Antigravity への反映は未検証。次回の割当時に実GPUと履歴を確認する。

## 2026-12-16 Scene 5 新構成

旧試写は船内、炎と煙、質量感、地形にユーザー不満。既存素材を再利用して[6カット版](opening-previs/TASKS.md)へ移行。途中記録と検証出力は重複を省き約9割削減を目標にする。旧履歴は1c67431。OPの現在地はTASKSに集約し、手順はリポジトリの .agents/skills を正本として3ツールで共有する。

- **追加方針（2026-12-16）**: 新規3Dモデルは **Tripo Max 4工程（HD v3.5 20〜25万ポリゴン → 8Kテクスチャ → PBR → 8K embedded FBX、各工程目視レビュー必須）** を `.agents/skills/previs-tripo-hd-asset/SKILL.md` へ定義し、4工程合格した新規 Saturn V（`s05_saturn_v_full_8k.fbx`）を Cut 3〜6 へ統合。さらに Opus 5.5 厳格レビュー観点に **「オブジェクト同士の重なり・貫通・配置破綻」「人体・手首・指の解剖学的ねじれ」** を追加。`r39`〜`r42` の連続ループで **`r41` にて Opus 5.5 PASS 3/6（Cut 2・Cut 5・Cut 6 合格）**、`r42` で Cut 1 窓下パネル＆手首ねじれ解消・Cut 3 クリーン遠景 LOX 球＆投光器発光・Cut 4 噴煙影破綻解消まで到達（`r42` は PASS 2/6、Cut 4 霞キューブ壁化のみ要撤去）。コンピュートユニット保全のため Colab L4 停止・`develop` 反映完了。次は [r42比較ボード](opening-previs/v4-qa/s05_step_a/r42/compare_board.png) 確認と残りの微調整方針待ち（動画は未制作）。

## 2026-12-11 — Scene 4 ユーザー採用・Scene 5へ引継

ユーザーは `v40_11_master1` の全編を確認し「これでScene 4は完成でOK」と明示。今回の1080p版を採用版として develop と Drive に反映し、Scene 5 は別セッションで扱う。[採用全尺](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view?usp=drivesdk) ／ [Scene 5 再開ガイド](opening-previs/TASKS.md) ／ [引継ZIP](https://drive.google.com/file/d/117_TFBcOpDp2O10BWD8X2cZc-PgEKDBH/view?usp=drivesdk)。Scene 5 には未承認の仮版コードと4K準備素材があり、制作は始めていない。

## 2026-12-11 — 承認済み鉛筆動作の全尺マスター完成時の記録

ユーザーは158.20mmの鉛筆動作を承認し、反映した Scene 4 全尺を1080p・24fpsで通し確認したいと依頼。18秒・432コマの完成動画を Sol 6.2 Max が全編レビュー PASS、Drive SHA と L4停止を確認。ユーザー確認待ち。[全尺を見る](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view?usp=drivesdk) ／ [検証 §21](opening-previs/v4-qa/s04_workshop_to_pad/review.md#21-承認済み鉛筆動作を反映した全尺マスター)

## 2026-12-11 — Scene 4 の新しい全尺マスター

ユーザーは鉛筆を約4倍動かした短尺を「いい感じ！」と承認し、反映した Scene 4 全尺を 1080p・24fps で通し確認したいと依頼。承認済み `bd8d8c7` を起点に制作した。結果は上段を参照。 [制作記録](opening-previs/v4-qa/s04_workshop_to_pad/review.md#21-承認済み鉛筆動作を反映した全尺マスター)

## 2026-12-11 — 定規に沿う鉛筆を約4倍動かす

ユーザーは前回の動画に対し、鉛筆を定規に沿って上へ今の約4倍動かすよう指示した。カメラ移動中からの一方向動作と、紙に線を残さない方針は継続。芯は39.55mmから158.20mmへ延長し、胸と肩を自然に寄せて届かせた。Sol 6.2 Max の実動画レビュー PASS、ユーザー確認待ち。[短尺を見る](https://drive.google.com/file/d/10bV-G0AlITiGprrH1_HQoBJwxdNqepjX/view?usp=drivesdk) ／ [検証 §20](opening-previs/v4-qa/s04_workshop_to_pad/review.md#20-定規に沿う長い鉛筆ストローク)

## 2026-12-11 — カメラ移動中の鉛筆動作

前回の短尺を見たユーザーは、カメラが動いている間も鉛筆がすっと動くよう、もう少し手前から進めてほしいと指示した。カメラを固定せず、左手で定規を押さえ、鉛筆は紙に線を残さず一方向へ進む。f216〜246に定規縁39.55mmのストロークを置き、直後に芯を上げる。約2.17秒の短尺は Sol 6.2 Max が実MP4を PASS、ユーザー確認待ち。[短尺を見る](https://drive.google.com/file/d/1GGpPtrL9ZWKNN_NajHa1D-6prqiPdA4f/view?usp=drivesdk) ／ [検証 §19](opening-previs/v4-qa/s04_workshop_to_pad/review.md#19-カメラ移動中の鉛筆動作)

## 2026-12-11 — 定規に沿う鉛筆の一方向ストローク

前回の短尺を見たユーザーは、カメラの転換中に鉛筆が動かず、1pxずつでは分からないため、定規に沿って上下のどちらかへすっと動いてほしいと指示。紙に線を残さない方針は継続。この一動作だけを短尺で確認する。既存画角の f248〜262 へ芯の実移動39.55mmを集中し、直後に上げた。Sol 6.2 Max が実MP4の通常速度で PASS、ユーザー確認待ち。[短尺を見る](https://drive.google.com/file/d/1S0guxeLUAklccmmC53yp90XruX1HW5Sh/view?usp=drivesdk) ／ [検証 §18](opening-previs/v4-qa/s04_workshop_to_pad/review.md#18-鉛筆ストロークの視認性改善)

## 2026-12-11 — Scene 4 の描線動作の短尺

ユーザーは定規を当てた後の鉛筆の動きが分かるよう、この動作だけを修正して短い動画で確認したい。後続指示で紙に線を残す必要はないと明示した。芯が定規に沿って約39.55mm進み、離れるよう調整。線は追加しない。現行画角の4.75秒短尺は Sol 6.2 Max が実MP4を PASS、ユーザー確認待ち。[短尺試写](https://drive.google.com/file/d/1XI6IUJsVYMbeO3-32ulABaSPnkw09YkU/view?usp=drivesdk) ／ [検証 §17](opening-previs/v4-qa/s04_workshop_to_pad/review.md#17-定規に沿う鉛筆動作の短尺)

## 2026-12-11 — Scene 4 の腕と製図動作の追加修正

1080p マスターを見たユーザーは、書き始めの左手が体に埋まり、腕が回り続けて人間の可動域を超えて見えると指摘した。定規と鉛筆を構えた後も人間らしい小さな動きは許容する。描線中は定規を紙上で安定させ、腕と胴体を画角外も含めて検査する。短い修正区間の統括確認後に 720p・12fps の全尺試写を制作する。今回の新規 1080p マスターは対象外。 [調査と検証](opening-previs/v4-qa/s04_workshop_to_pad/review.md#16-左腕と製図動作の追加修正)

- **修正の進捗** — 旧版の左袖の穴・掌の急回転を再現し、左腕の離脱、描線前の着地と体の微動、道具を別々に退ける動作を修正。24fpsの短い前後比較と低角・全コマ検査は Sol 6.2 Max が PASS。袖とベストの布の接触、および頬杖の顎接触は残る。`v40_7_previs1` の720p・12fps全尺は216固有コマ・統括PASS、Drive照合済み。[試写を見る](https://drive.google.com/file/d/1YWPrMb5Ll2TRpj7FcDULTdeoORIO5uST/view?usp=drivesdk)。ユーザー確認前。新規1080pは制作しない。 [検証](opening-previs/v4-qa/s04_workshop_to_pad/review.md#16-2-修正と短区間の検証)

更新は 2026-12-11。制作で確認した好み・優先順位と、再開時に必要な現在地の要約。
企画書は [game-design.md](game-design.md)、判断の履歴は [decisions.md](decisions.md)、
起動と検証の手順は [development.md](development.md)。後のユーザー指示で変わった場合は、この要約も更新する。

## 2026-12-11 — Scene 4 の再試写承認とマスター制作

- ユーザーは `qa_v40_6` の再試写 `v40_6_previs3` を承認した。今までの修正と成果物を最新の `develop` と Google Drive に反映し、`1920×1080・24fps` の動画を作る。既存の研究者 v40 と絵コンテ v4 を使い、手・衣服・道具の突き抜けと両接続をマスターで確認する。 [再試写（Drive）](https://drive.google.com/file/d/1rMJXBI-mMSxJiNkmFaKoGDWIwX0tSwLP/view?usp=drivesdk) ／ [マスター検証記録](opening-previs/v4-qa/s04_workshop_to_pad/review.md#15-scene-4-マスターの制作)

- **制作結果** — `v40_6_master4` の 1080p・24fps・18 秒のマスターを完成。既存の演出を基に、冒頭の海面の反射を Scene 3 につながるよう `f032` まで調整した。独立レビューと Drive の SHA-256 一致、Colab 停止を確認した。 [完成動画（Drive）](https://drive.google.com/file/d/1eF4XwE_jQJi-xPr9r1bjD2KeKiUpxivl/view?usp=drivesdk) ／ [制作と検証](opening-previs/v4-qa/s04_workshop_to_pad/review.md#15-7-採用マスターの検品と保管)

## 2026-12-10〜11 — Scene 4 の試写を受けた追加修正

- 月から室内へ引く途中でカメラを右に振り、月を眺めて顎に手を当てた研究者の顔を見せる。左肘が天板に接する位置は画角から外す。書き始めに従来の構図へ移り、左肩越しから図面へ寄る。
- **先行静止画への追加指示** — 頬杖の場面で開いた右手が不自然に見えるため、机に置いた右手は握った形にする。 握りを入れた次の先行静止画では、親指の形が不自然との指摘を受けた。
- **検品の最優先事項** — 手、衣服、道具と机・紙の突き抜けに最も注意する。自然な拳を作るため、外部の資料写真も参照してよい。
- 定規は左手で動かしてから押さえ、右手で鉛筆を動かす。描線中は定規を固定し、双方の道具の移動を時間で分ける。人物の動きは自然な速さに上げる。
- 窓には人物がうっすら映るように反射を調整する。研究者の右手側に既存モデルで二冊を少しずらして積む。 [検証記録 §14](opening-previs/v4-qa/s04_workshop_to_pad/review.md#14-試写を受けたカメラと製図動作の修正qa_v40_6)

- **制作状況** — Sol 6.2 Max は改版 `qa_v40_6` の静止画 15 枚と補助ボード 13 点を確認して PASS。右拳の親指を曲げた指に沿わせ、腕・手が天板に入る箇所は対象の 225 コマでゼロ。窓枠が見え始めてから人物の反射を出す。Colab L4 で `1280×720・12fps` の再試写を完成。18 秒・216 固有コマをデコードし、Sol 6.2 Max が動作と両接続の通し検証を PASS と判定した。統括判定の後、ユーザーが再試写を承認した。 [公開静止画と検証](opening-previs/v4-qa/s04_workshop_to_pad/review.md#14-5-静止画と補助ボード)

## 2026-12-10 — Scene 4 `qa_v40_5` と 720p 試写の完成

- **ユーザー評価** — `qa_v40_4` の設計図の向きと木目を「いい感じ！」と評価。
- **追加修正** — 主図面の下に他の設計図を何枚かまばらに敷くとの指示を受け、同じトーンで通信アンテナ取付台・計器取付枠・点検カバーの図面を制作。Sol 6.2 Max の統括レビューでは `qa_v40_5` の静止画 15 枚と補助ボード 11 点が PASS。
- **進め方と現在地** — Terra 6.1 High が作業、Sol 6.2 Max がレビュー。ユーザー希望どおり、静止画確認後に `1280×720・12fps` の試写へ進み、`18.00 秒・216` 固有コマを確認した。試写のユーザー確認待ち。`1080p × 24fps` マスターは試写の承認後。 [試写の検証記録](opening-previs/v4-qa/s04_workshop_to_pad/review.md#13-7-完成した試写と実ファイルの検証)

## 2026-12-10 — Scene 4 `qa_v40_4` の統括レビュー完了

- **ユーザーの追加修正指示** — `qa_v40_3` の設計図を研究者に対して正面に向ける。机は、加工・仕上げた木に見える控えめな木目を付ける。Tripo で高精細に作るかテクスチャで仕上げてよい。
- **進め方** — 作業は Terra 6.1 High、統括レビューは Sol 6.2 Max。レビューが通った全 15 枚と補助ボードをユーザーが確認する。`720p × 12fps` 試写・`1080p × 24fps` マスターの描画は静止画の承認待ち。
- **仕上がりと現在地** — `origin/develop` の `b26c7ac` を起点とし、図面を `90°` 回して研究者側へ `13 cm` 寄せた。天板は Blender の手続き型テクスチャで、半艶の仕上げに長手方向の木目を加えた。Sol 6.2 Max が静止画 15 枚と補助ボード 10 点を目視し PASS。Scene 3 → 4 は SSIM `0.972236`、F17 → F18 は投影誤差各 `0.0 px`、SSIM `0.984789`。素材 63 件の照合と Colab 停止を確認し、ユーザー確認待ち。 [検証記録 §12](opening-previs/v4-qa/s04_workshop_to_pad/review.md#12-設計図の向きと天板の木目qa_v40_4) ／ [再開手順](opening-previs/scene4_handoff.md#現在地)

## 2026-12-10（前段の記録）: Scene 4 `qa_v40_3` — ユーザー修正指示 4 点（F14 右腕・F16 両腕・紙のくすみ・机の小物 8 点）を実装、統括の目視確認 → ユーザー確認待ち（前段は `qa_v40_2` の人物・カメラ残作業 1〜5）

- **ユーザー方針（2026-12-10）**: トークン節約のため、`qa_v40_2` の独立 Opus 5.5 レビューは行わず、統括の目視確認だけでユーザーへ直接返す。静止画承認まで動画は描画しない方針は継続。`qa_v40_3` 用に別の指示は受けていない（同じ扱いで統括が目視する想定）。

- **ユーザーの修正指示（2026-12-10、`qa_v40_2` を見て・原文の要旨。`qa_v40_3` で対応）**:
  1. F14 頬杖: 机に肘をついて顎に手を当てるシーンで、右手（机についている側）の配置が絵コンテより内側になっていて不自然。腕は肩幅くらいに広げているイメージ。
  2. F16 左肩越し: 左肩からの視点で右腕と左腕のバランスが悪い。腕を肩幅くらいに広げているイメージで配置し直す。
  3. 設計図の紙: 「設計書が白すぎる」。時代背景もあるので、もう少しくすんだ色の紙にする（F15 / F16 / F17 で揃える。F17 → F18 のマッチカットは `0.0 px`・`SSIM >= 0.98` を維持）。
  4. 机の上の小物: 「机の上の小物が寂しい」ので、コンパス・設計図を書く道具・メガネなどを置く。Tripo で作っても、高品質なフリー素材を使ってもよい。
  - 進め方の指示（統括経由）: 小物は別担当（小物班）が 8 点の GLB を用意する。それまで 1〜3 だけを実装して試し描きは該当カット（kf_14 / kf_16 / kf_17、CU3 / CU4 など）に限り、全 15 枚の再描画は小物の組み込み後に 1 回だけ行う（`qa_v40_2` の画像はそれまで上書きしない）。

- **実装側の判断（`qa_v40_3`・ユーザーが個別に承認したものではない）**: 詳細は [検証記録 §11](opening-previs/v4-qa/s04_workshop_to_pad/review.md#11-ユーザー修正指示-4-点への対応qa_v40_3全-15-枚補助ボード統括の目視確認待ち)。
  1. F14 の右腕は、固定の机座標をやめて人物の肩幅から決める（右肘を左肘から肩幅分だけ離し、前腕を体の中心へ `30°`）。この人物の腕は短く（到達 約 `0.47 m`）、絵コンテの右手の位置までは届かないので、**肘の間隔を肩幅に合わせる**解釈を採った。
  2. F16 は左右の肘と手首の目標を体に対して左右対称に置き直した（肘は約 `1.2` 肩幅、手は約 `0.9` 肩幅）。鉛筆の握り・定規押さえ・紙への接触は維持。
  3. 紙は彩度を上げずに全体をくすませ、経年のムラと縁の褐変を足した。F17 → F18 の重ね紙も 3D の紙と同じ定義にして、マッチカットを保つ。
  4. 小物 8 点（Tripo 5 点＋Poly Haven CC0 3 点）は、F17 の紙の枠・手・鉛筆・定規と干渉しない机の奥と左に置いた。暗い机で沈まないよう、机と小物にだけ当たる弱い暖色の補助光（`12 W`）と、ガラス・金属・アクリル用の小さなグリント光（`4.5 W`）を足し、F17 の 16 コマ前に消灯する。三角定規は薄い着色アクリルにし、Forma の製図コンパスは Tripo のコンパスに置き換えた。
- **結果（`qa_v40_3`・静止画の実測）**: 肘の左右間隔（肩幅比）は F14 `1.00`（以前 `0.43`）、F16 `1.30`。手首の左右間隔は F14 `+0.48`（以前 `-0.25`＝右手首が内側）、F16 `1.03`。紙の中央値は F17 `(236, 209, 178)` → `(227, 195, 153)`（絵コンテ `(253, 212, 162)`）。小物 8 点は全て接地し、F17 の紙の枠からの最短は `40.2 mm`（丸眼鏡）、手首から `0.51 m` 以上。F17 → F18 は `0.0 px`・SSIM `0.989970`（以前 `0.981367`）、Scene 3 → 4 は SSIM `0.97223`。
- **ユーザーの評価と指示（確定・2026-12-09、`qa_v40_1` へ）**: 「かなり良くなってる」。そのうえで残作業を 5 件、この順で指示された。
  1. F14 の頬杖は肘を机につくイメージ。寄りなら違和感がないので、肘が机についていなくても不自然に見えないカメラワーク・構図に直す（Scene 3 からの接続 `f=1..16` は崩さない）。
  2. もみあげ・髪と頭の境界（CU1 / CU2）の違和感をなくす。
  3. `v40` の波打つシルエットを保ったまま毛束感を出す（外へ突き出るトゲ状の毛束は禁止。過去の失敗例）。
  4. 動きに合わせて細かな表情変化とまばたきを入れる（F14 で思索 → 視線移動とまばたき → F15〜F16 で製図に集中）。
  5. 鉛筆と赤い発射塔を Tripo で作り直して差し替える（F17 → F18 のマッチカットは `0.0 px`・`SSIM >= 0.98` を維持）。
- **実装側の判断（ユーザーが個別に承認したものではない）**: 1 は「構図で肘を隠す」のではなく**ポーズで肘を机につける**案を主とし、カメラは `f=16` 以降だけ約 3° 振り直した。頬杖は肘が机にあれば頭が約 12 cm 低く決まるため、引きの構図でも不自然にならない。2〜4 の手法（分類補正とソフトな縁、焼き込んだ毛筋の凹凸・色・異方性スペキュラ、フレーム番号から決定的に生成するまばたき・視線移動）は [検証記録 §10](opening-previs/v4-qa/s04_workshop_to_pad/review.md#10-人物カメラ残作業-15-の実装qa_v40_2全-15-枚補助ボード統括の目視確認待ち)。5 は鉛筆を外形基準で直径 8.0 mm（全長 185.0 mm）に正規化、発射塔は全高 120.0 m・アームを絵コンテ比 `0.369 / 0.553 / 0.741` に合わせて配置（金属度は `0.22`）。
- **現在地**: 作業ブランチ `claude/opening-scene4-v40-2`（基点 `deca40a`）。`qa_v40_2`（残作業 1〜5。統括が `5c336e5` として `develop` へ push 済み）に続き、`qa_v40_3`（ユーザー修正指示 4 点）を実装し、全 15 枚と補助ボード（前後比較・腕・小物を追加）を `docs/opening-previs/v4-qa/s04_workshop_to_pad/qa_v40_3/` に出力した（`qa_v40_2/` は比較用に残し、上書きしていない。Colab L4、動画は描画していない）。統括の途中コミットは `b7344d6` / `47301f5`。光量の調整・QA 道具・ボード・`qa_v40_3/` は未コミット。Scene 3 → 4 のシームは SSIM `0.97223`（基点コードの劣化 `0.821454` を `qa_v40_2` で修復した値を維持）、F17 → F18 は `0.0 px` / `0.989970`。Colab セッションは停止済み（`No active sessions found on server.`）。
- **未解決・要判断**: **`qa_v40_3`** — F14 の右手は絵コンテの位置まで届かない（腕が短い。人物のスケールを変える案は、承認済みの人物の改変にあたるので相談する）。F14 の右肘・袖が `f=92〜100` に天板へ最大 `24.1 mm` 沈む（どのカメラにも映らない。直すなら右肘の目標を約 `2.5 cm` 上げる）。F16 は左手が「STA 2184.0」の一部を隠す。F16 の紙はランプ光で黄土色に寄る（`BP_PAPER_TINT` の 1 定数で戻せる）。机の補助光とグリントは動画での見え方が未確認。**`qa_v40_2` から続く**: 拡大時の髪の残差（もみあげ先端と耳後ろの細い縁、CU5 の彫り込み感）はメッシュ側の対処が必要になる可能性があり、実施する場合は相談する。耳の白いハイライトは `qa_v40_1` から続く既存の事象。**Scene 3 → 4 のハンドオーバーの月光の道（`f<=72` のグリント）の明るさが、プロセスごとに 2 状態（`6/7` 倍）で変わる**ことを発見した（原因は未特定。静止画は `S04_QA_REQUIRE_GLINT=0.47` で Scene 3 に合う「明るい」状態になるまで繰り返した。動画の描画スクリプトには同じ確認がない）。動画の描画前に、確認とリトライを動画側に入れるか、グリントを頭打ちに依存しない光量にするか、原因を特定するかを決める必要がある（[検証記録 §10-10](opening-previs/v4-qa/s04_workshop_to_pad/review.md#10-人物カメラ残作業-15-の実装qa_v40_2全-15-枚補助ボード統括の目視確認待ち)）。
- **未実施検証と次**: 独立 Opus 5.5（`effort=max`）レビュー（`qa_v40_2` のユーザー方針に沿って省略。`qa_v40_3` 用の別指示は受けていない）、`720p × 12fps` / `1080p × 24fps` の動画（静止画承認前）、腕・小物・光とまばたき・視線の動きとしての確認、ローカル Blender での確認（許可がないため起動していない）、`bash tools/check.sh`（Flutter 領域は非変更）は未実施。実施済みは `py_compile`・`bash -n`・`run_v4.py --mode dry_run`・`tripo_blender.sha256` の照合（63 件 OK）・Colab L4 での描画と測定・目視・Colab 停止の確認。次は統括の目視確認（まず `qa_v40_3/board_before_after.jpg`）→ ユーザーの静止画確認（F14 の右手と肘の広がり、F16 の腕のバランス、紙のくすみの度合い、小物の種類と配置、髪の残差の許容可否）→ 月光の道のラッチへの対処と、机の補助光の動きとしての見え方を決める → 承認後に `720p × 12fps` 試写。

## 2026-12-09（確定方針・`qa_v40_1` 時点）: Scene 4 ユーザー作成 `char_von_braun_v40`（FBX＋8K RGB＋4K PBR）統合＆窓外の夜海抜本刷新（`qa_v40_1`）完了

- **ユーザー評価＆確定方針（過去の MPFB2 案を撤回し最優先）**:
  - MPFB2（`qa_mpfb_v4`）は絵コンテの人物像から大きく乖離し大幅に悪化。「Tripo の時の方がよかった」「構成や人物のパーツ・顔立ち・服装は **絵コンテ v4 を絶対基準** とし、Civilization 6 OP の 3 枚はあくまで **肌・目・髪・手・陰影の質感と色感のリファレンス** として使うこと」。
  - ユーザー自身が Tripo Studio で Blender 向けに再作成・リグ付与した **`char_von_braun_v40`（Google Drive `1ZUwUcHhsfcce2ugRGmSERkrG45wSk8lp`、FBX 27K 頂点・65 ボーン＋8K RGB＋4K Normal/Roughness/Metallic）** を受領・統合（`tools/previs_onecut/v4/s04_von_braun_v40.py`、`S04_CHARACTER=v40` 既定）。
  - **水の質感**: 打ち上げ台（F18）の海は好評維持しつつ、**窓から見える夜の海（F14 / F15）** を Scene 4 専用夜海（`f=1..16` Scene 3 シーム維持）へ刷新し、絵コンテ準拠の深い濃紺＋水平さざ波＋砕ける銀白色の月光の道を実現。本棚上段の本干渉も解消。
  - **体制＆到達点（`qa_v40_1`）**: Sonnet 5.5（`effort=max`）が `v40` の実測統合・スポット 8 回以上のライト＆脇リム除去調整を完遂し、全 15 枚フル静止画 QA（`qa_v40_1`）を Colab T4 で描画・`docs/opening-previs/v4-qa/s04_workshop_to_pad/` へ反映済み。手首屈曲 **1.3〜15.4°**・接地 **1 mm**・鉛筆仰角 **51.5〜51.9°**・マッチカット **`0.0 px` / `SSIM=0.9809`**。Colab GPU セッションは停止し **`No active sessions found on server.`（アクティブ 0 件）** を確認済み。
  - **未実施検証と次の判断**: `qa_v40_1` に対する独立 `claude-opus-5-5`（`effort=max`）レビューは Claude Code 5 時間利用枠上限（17:00 リセット）のため未実施（17:00 以降に実施可能）。動画（`720p × 12fps` / `1080p × 24fps`）はユーザー静止画承認前のため未描画。Flutter アプリ非変更のため `bash tools/check.sh` 未実施。次はユーザー確認および 17:00 以降の Opus 5.5 max レビューへ進む。詳細は [Scene 4 検証記録](opening-previs/v4-qa/s04_workshop_to_pad/review.md) と [TASKS.md](opening-previs/TASKS.md) を参照。

## 2026-12-09（撤回済み履歴）: Scene 4 MPFB2 人物刷新（`qa_mpfb_v4`）— 絵コンテ乖離により不採用

- **ユーザー評価＆方針（最新・過去の Pass 16 `PASS` より優先）**: 11 点の質感指摘（手首・肌・目・髪・服・鉛筆・棚の本・マグ・F18 島と VAB・海・ガラス反射）と Civilization 6 OP リファレンス 3 枚を受け、書斎小物・VAB は **Tripo HD 4K PBR 4 点** で再生成しつつ、人物は Tripo 一体化メッシュの限界を越えるため **MPFB 2.0.18（GPL-3.0 ツール）＋MakeHuman CC0 アセット＋Geometry Nodes 3D ヘア 224,357 本** へ抜本刷新した（旧経路は `S04_CHARACTER=tripo` でロールバック可能に温存）。
- **オーケストレーションと到達点（`qa_mpfb_v4`）**:
  - Opus 5.5 による設計＆PoC（`civ6_char_plan.md`）→ Sonnet 5.5 による本実装＆v1〜v3 統合 → Opus 5.5 による 4 サイクルスポット仕上げ（`qa_v4a`〜`v4d`）→ 最終ベスト肩ストラップ連続化＆後頭部髪シルエット調整を経て、Colab T4（Blender 4.5.17 LTS Cycles OPTIX）で全 15 枚フル静止画 QA（`qa_mpfb_v4`）を完了・`docs/opening-previs/v4-qa/s04_workshop_to_pad/` へ反映済み。
  - 頭髪 97,024 本（50 年代ロマンスグレー・ウェーブ）・ベイビーヘア 1,680 本・3D 眉 3,045 本・前腕/手の甲うぶ毛 122,608 本・分離眼球/まつ毛/涙線/爪・テーラーメイド V ネックヘリンボーンベスト＆平たいネクタイ・腕まくり白シャツ・屋内限定フォグ＆物理 DoF を実装。接地 1〜2 mm・手首屈曲 3.1〜18.0°・鉛筆仰角 51.3〜51.8°・F17→F18 マッチカット `0.0 px` / `SSIM=0.9812` を確認。
- **検証・終了状態と次の判断**: Colab GPU セッション `dear-mars-s04-stills` は停止し **`No active sessions found on server.`（アクティブ 0 件）** を確認済み。Flutter アプリ（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は非変更のため `bash tools/check.sh` 未実施。動画（`720p × 12fps` / `1080p × 24fps`）はユーザー静止画承認前のため未描画。最終 `qa_mpfb_v4` の独立 `claude-opus-5-5` テキスト監査は Claude Code 5 時間利用枠上限（03:20 リセット）のため未実施（必要に応じリセット後に追補可能）。次はユーザーによる `qa_mpfb_v4` 静止画確認・承認後に `720p × 12fps` 試写動画へ進む。詳細は [Scene 4 検証記録](opening-previs/v4-qa/s04_workshop_to_pad/review.md) と [TASKS.md](opening-previs/TASKS.md) を参照。

## 2026-12-08: OP Scene 4 静止画全面改修 Pass 16 完了・Opus 5.5 `PASS`（静止画ユーザー承認待ち／動画未再描画）

- 旧 720p 試写に対するユーザー指摘 6 点（人物のチープさ・ペンを持つ手と机めり込み・頬杖時の月視線・表情差不足・設計図の向き・F17→F18 遷移の自然さ）および「まずは動画ではなく各静止画レベルで絵コンテ比較しながら Opus 合格まで改善ループする」方針を受け、`codex/opening-scene4` worktree で **静止画優先ループ Pass 1〜16**（Colab Tesla T4 / Blender 4.5.17 LTS Cycles OPTIX）を完遂した。詳細は [Scene 4 検証記録](opening-previs/v4-qa/s04_workshop_to_pad/review.md) と [TASKS.md](opening-previs/TASKS.md) を参照。
- **Pass 16 主な改修結果と Opus 5.5 判定**:
  - 22,000 本のネイティブ Blender 4.5 `CURVES` 銀髪混じりヘアー・細密ヘリンボーンツイード・Random Walk SSS（0.48）＆耳孔黒潰れ解消・双方向物理手接地（1〜2mm）・F14 握り拳＆`+14.6°`月見上げ・F14 対 F15 表情差・F16 29mm 対角俯瞰（図面占有率約 60%）・F17 ストレイゼロ（`SSIM=0.9841`）・`0.00px` マッチカット 1.30 倍 Saturn V（連続 S-IC 黒縦帯＋F-1 ベル 5 基＆フィン 4 枚露出）＋14.4m 重厚角断面赤 LUT＋連続緑砂丘を実装。
  - 独立 `claude-opus-5-5` 厳格レビュー（絵コンテ v4 全 5 枚＋Pass 16 比較ボード・極近接写 4 面・遷移 6 段階・個別キーフレーム 5 枚の計 13 枚照合）で **総合 `PASS`（FAIL 0 件：Item 3・7・10 `PASS`、他 7 項目 `MINOR`）** を取得。Colab GPU セッションは終了しアクティブ 0 件を確認済み。
  - コード ZIP（`previs_v4_code.zip`・62.36 MB・69 ファイル）を再ビルドし、改修 3 ファイルの SHA-256 完全一致と `run_v4.py --mode dry_run` を検証済み。
- **未実施検証と次の判断**: Pass 16 版での `720p × 12fps` 試写動画および `1080p × 24fps` マスター描画はユーザーによる静止画承認前のため未実施。アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）およびメインチェックアウトの未コミット変更は非変更のため `bash tools/check.sh` と実機検証は未実施。次はユーザーによる Pass 16 静止画・接写・遷移ボードの確認・承認（必要に応じて Opus 指摘の非ブロッキング細部の追加調整）を受け、承認後に `720p × 12fps` 試写動画へ進む。

## 2026-12-08（前段・差し戻し前）: OP Scene 4 初回 `720p × 12fps` 試写完了・Opus 5.5 R2 `CONDITIONAL PASS`

- `origin/develop`（`6b44ebf`）起点の専用 worktree（`codex/opening-scene4`、`.previs_colab_dist/worktrees/dear-mars-scene4`）で、Scene 4（`s04_workshop_to_pad`、Frame 14〜18、51.5〜69.5 秒、**18.0 秒 / 432 コマ**、全編現行尺 **101.5 秒 / 2,436 コマ**）のフル 3D 実装と **`720p × 12fps`（`previs_12fps`）確認用通し試写** を完了した。ユーザー方針どおり **`1080p × 24fps` マスターは承認前につき未描画**。詳細は [Scene 4 検証記録](opening-previs/v4-qa/s04_workshop_to_pad/review.md) と [TASKS.md](opening-previs/TASKS.md) を参照。
- **使用アセットと先行準備**:
  - 研究者は Scene 3 で Opus 5.5 合格済みの 4K PBR 版 `char_von_braun_4k.glb`（SHA-256 `4925f26b...`）をコピーして読込先を切り替え、2-bone IK で書斎 4 ポーズを構築。
  - 机上の寄り小物 6 点（マグカップ・計算尺・製図コンパス・方位磁針ケース・真鍮定規・製図鉛筆）を Forma v0.4.2（`--strict` 水密）で新規造形し、`tools/previs_onecut/assets/forma_s04/` に収録。
  - 次シーン Scene 5（Frame 19・20）向け極近素材 3 体（`prop_f1_engine_bell_4k.glb`・`char_astronaut_apollo_female_4k.glb`・`char_astronaut_apollo_male_4k.glb`）を Tripo Studio MCP で 4K PBR 化し、従来 GLB のジオメトリ/UV/法線/78 ボーン完全一致を検証済み。
- **検証結果と Opus 5.5 レビュー**:
  - 試写動画 `dear_mars_scene4_720p_12fps_previs.mp4`（1280×720・12fps・18.0 秒・固有 216/216 コマ・クリーン版・SHA-256 `3b2dd682...`）を Colab Tesla T4（Cycles OPTIX）で描画し、MP4 直接抽出 4 コマ照合・`previs_v4_code.zip` 全 69 ファイル SHA-256 一致・`dry_run` を検証済み。
  - `claude-opus-5-5` 独立レビュー R1（A・D 指摘）→ R2 で **`CONDITIONAL PASS`（720p ユーザー提示承認）**。F17→F18 マッチカット軸誤差 `0.01px`、`f=331→332` 設計図シーム SSIM `0.9798`（`-0.44%`、D `PASS`）、S03→S04 全体 SSIM `0.9585`（空 `0.9891`）。Colab GPU セッションは終了しアクティブ 0 件を確認済み。
- **未実施検証と次の判断**: アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）およびメインチェックアウトの未コミット変更は非変更のため `bash tools/check.sh` と実機検証は未実施。次はユーザーの 720p 試写確認・フィードバック（S03→S04 月光付け根の光だまり解消・F18 朝焼け強化・人物寄り質感等の反映範囲）を確定し、承認後に `1080p × 24fps` マスター描画へ進む。

## 2026-12-07: OP Scene 3 採用確定（緩速化 v2: 14.0 秒 / 336 コマ）& Scene 4 研究者 4K PBR 準備完了・`develop` 反映

- `origin/develop`（`d78ebdf7f9bca72b73e15821f71939d50a23f313`）起点の専用 worktree（`codex/opening-scene3`）で、Scene 4 先行準備と Scene 3（Frame 11〜13、37.5〜51.5 秒、全編現行尺 95.5 秒 / 2,292 コマ）を完了・採用し、`develop` へ反映した。詳細は [Scene 3 検証記録](opening-previs/v4-qa/s03_hunt_moon_sea/review.md) と [TASKS.md](opening-previs/TASKS.md) を参照。
- **ユーザー方針の反映（Scene 4 以降の試写ルール）**: 2026-12-07 ユーザー確定により、**Scene 4 以降はユーザーの確認・承認が出るまで `1080p × 24fps` マスターを作成しない**。確認用の通し試写は **`720p × 12fps`（`previs_12fps`）** で提出し、ユーザー承認後に `1080p × 24fps` 本描画を行う（[TASKS.md](opening-previs/TASKS.md)・[scene4_handoff.md](opening-previs/scene4_handoff.md)・[TASKS.md](opening-previs/TASKS.md) に明記済み）。
- **ユーザー方針の反映（緩速化 v2）**: 初版 8.0 秒（192 コマ）の見た目・構図は合格としつつ、ユーザー要望「全体のカメラ動作・夜になる速度・満月からの引き速度をもっとゆっくりに」を受けて **14.0 秒（336 コマ）** へ拡張（夜移行 約 2.4 倍・パン/ズーム 約 1.5〜1.7 倍・満月からの海面引き 約 1.7〜1.9 倍緩速化）。今後の Scene 4 以降もこの落ち着いた映画的ペースを基準とする。
- **Scene 4 研究者 4K PBR（`char_von_braun_4k.glb`）**: 既存 `char_von_braun.glb` を無改変保全しつつ Tripo Studio MCP で 4K BaseColor/ORM を生成・差し替え。glTF バイナリおよび JSON（`accessors/meshes/skins/nodes`）・78 ボーン・法線の完全一致と前腕素肌の縞解消を検証し、Frame 15/16・寄り比較で `claude-opus-5-5` の **`PASS`** を取得した。
- **Scene 3（`s03_hunt_moon_sea`）**: Scene 2 終端からアクション・草原・空を連続接続（1080p 実測で空 SSIM `0.9664`・中央積雲 SSIM `0.9667`・平均輝度差 `-0.0015`）。`claude-opus-5-5` の R1→R2→R3 および v2 緩速ゲート全 4 項目 `PASS` を経て、Colab T4 で 1080p クリーン版（`dear_mars_scene3_1080p_24fps_clean.mp4`、固有 336/336 コマ、SHA-256 `df7b3d83...`）を描画・検品した。Colab セッションは終了しアクティブ 0 件を確認済み。
- **未実施検証と次**: アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）およびメインチェックアウトの未コミット変更は非変更のため、`bash tools/check.sh` と iOS/Android 実機検証は未実施。`dear_mars_scene3_1080p_24fps_clean.mp4` は Scene 2 動画と同じ Google Drive フォルダへ保管済み（`char_von_braun_4k.glb` はローカル保管・Drive 保管提案中、[render-inputs.md](opening-previs/render-inputs.md) 参照）。次は別セッションで [Scene 4 制作・再開ガイド](opening-previs/scene4_handoff.md) から **Scene 4（Frame 14〜18）** へ進む。

## 2026-12-06: OP Scene 1・2 の採用資産を develop へ

- ユーザー確認で Scene 2 の完成版を確定。11.0〜37.5 秒、1080p・24fps・固有 636 コマ。火星・タイトルからの接続、草を約 5 秒見せる間、足の着地と揺れ、踏み込みで舞う草・砂煙・小石、マンモスを追う狩人 3 人を採用した。
- 制作の起点は `origin/develop`。絵コンテ正本、描画コード、再利用するテクスチャ、比較と接続資料を管理する。Scene 2 の通し動画は Drive に保管。大容量モデルの配置と復元は [制作資産の配置と復元](opening-previs/render-inputs.md) を参照。
- 次は Scene 2 終端から Scene 3（Frame 11〜13、37.5〜45.5 秒）へ接続する。現行の全編尺は 89.5 秒。 [OP の TASKS](opening-previs/TASKS.md) を起点に [再開ガイド](opening-previs/scene3_handoff.md) へ進む。進捗・次の作業と、Opus の判定・成果物の保管先をリポジトリの資料に記録する。
- ユーザー方針により、Scene 3 に着手する際に次の Scene 4 の研究者を Tripo で 4K PBR テクスチャに張り替える準備を先行する。ほかも寄りで質感や造形が不足する素材は Tripo で再生成を試す。制作方針と手順を記録済み。素材生成と寄りでの検品は着手後に行う。[先行準備と検品の手順](opening-previs/scene3_handoff.md#scene-4-の研究者素材を先行準備)

## 2026-12-03 OP の追加造形に Forma を採用

- ユーザー決定により、OP のローカル追加造形に Forma v0.4.2 を採用し、Codex と Antigravity のユーザーレベルに公式 `forma` Skill を登録した。Blender への受け渡しは [OP 制作フロー](opening-previs/TASKS.md) を参照。
- Mac のネイティブ版で取付金具の生成、4 面プレビュー、GLB 再読込を確認した。既存の Tripo 製 AURORA GLB は形状を読み込めたが非多様体のため厳密検査に失敗した。追加部品はショットに組み込む際に Blender で取り付け位置と材質を検品する。

## 2026-12-03: OP Scene 1 採用版確定（Pass 41＋AURORA Look-Dev＆ESO天の川合流）

- ユーザー決定により、Pass 41 のカメラ・飛行軌道・火星・`Dear Mars` タイトルを土台に、並行 Look-Dev 版（AURORA の機首・湾曲窓・外板＆留め具・金銀 MLI ホイル・エンジン仕上げ、およびカメラ専用レイの淡い天の川パノラマ）を合流した版を **Scene 1 の採用版** として確定した。
- `codex/opening-storyboard-v4` 作業ツリーにて既存の未コミット変更を保持したまま `s01_from_pass41.patch` を `git apply --check --binary` → `git apply --binary` で適用し、新規5モジュール（`aurora_forebody.py`, `aurora_skin.py`, `aurora_foil.py`, `aurora_finish.py`, `s01_camera_sky.py`）・新規5テクスチャ（`aurora_panels_*.png`, `mli_fold_*.png`）・既存3ファイル（`s01_space_aurora_mars.py`, `aurora_upgrade.py`, `spec.py`）を反映した。
- **今後の Scene 1 基準パス**:
  - 採用版 通し動画（1080p・24fps・11秒・全264コマ・左下クレジットなしクリーン版）: [dear_mars_scene1_1080p_24fps_clean.mp4](opening-previs/v4-qa/s01_space_aurora_mars/dear_mars_scene1_1080p_24fps_clean.mp4)
  - 採用版 Colab 用コード ZIP（作業ツリー全41ファイルと SHA-256 完全一致）: `.previs_colab_dist/previs_v4_code.zip`（再レンダリング時は既存の `tripo_s01_space_aurora_mars.zip` / `tripo_v4_assets.zip` と併用）
  - 実装コード: `tools/previs_onecut/v4/scenes/s01_space_aurora_mars.py` および上記 AURORA / 空背景モジュール一式
- **天の川素材のクレジット方針（確定）**:
  - Scene 1 は左下の表記を外したクリーン版を採用し、素材クレジットは **OP 全体の最後** または **プレイヤーが読めるゲーム内のクレジット画面** に記載する。
  - 記載情報: `The Milky Way panorama — ESO/S. Brunier（向き・色・明るさを調整）` / 原典 `https://www.eso.org/public/images/eso0932a/` / ライセンス `CC BY 4.0` (`https://creativecommons.org/licenses/by/4.0/`)。
- **実施／未実施検証と次**: パッチ適用・ZIP内41ファイル SHA-256 完全一致・`TEXTURE_ASSETS` 全15件解決・`py_compile`・採用版 MP4 のメタデータおよび全秒視覚確認を完了（Colab セッション 0 件維持）。アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は非変更のため `bash tools/check.sh` と iOS/Android 検証は未実施。次は Scene 1 のコミット／プッシュ要否を確認し、Scene 2（Frame 05〜10）へ進む。詳細は [TASKS.md](opening-previs/TASKS.md) を参照。

## 2026-12-03: OP Scene 1（Pass 41 / Round 19）Antigravity＋Codex CLI 独立二重レビュー合格

- ユーザーからの Scene 1 改善指示（カメラとロケットの落ち着いた動き・常に火星の手前・宇宙の正しいスケール感・太陽電池パネル直線枠＆濃紺格子・白外装の細目地＆金銀 MLI 折りじわ・白放熱板の溝と区画・3基ノズル開口を覆わない排気・火星質感＆タイトル影調整・絵コンテ基準での Antigravity＋Codex CLI 二重レビュー合格まで継続）を受け、Pass 9〜41（Codex CLI 独立検証 Round 1〜19）を完遂した。
- **最終成果物（Pass 41・Colab NVIDIA L4 / Blender 4.5.17 LTS OPTIX）**:
  - 上下比較ボード [compare_s01_space_aurora_mars.jpg](opening-previs/v4-qa/s01_space_aurora_mars/compare_s01_space_aurora_mars.jpg)、静止画4枚（`kf_01..04_s01_space_aurora_mars.png`）。当時の通し試写は11秒・24fps・固有264コマ。以後の映像確認には [Scene 1採用動画](opening-previs/v4-qa/s01_space_aurora_mars/dear_mars_scene1_1080p_24fps_clean.mp4) を使う。
- **二重レビュー結果**: Antigravity 目視確認・Codex CLI Round 19 独立レビューともに **全7項目合格（8/8/9/8/9/8/8）・`VERDICT: PASS`**。Colab GPU セッションは即時終了しアクティブ 0 件を確認済み。
- **未実施検証と制約**: アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は非変更のため `bash tools/check.sh` と iOS/Android 検証は未実施。次はユーザーの Scene 1 最終承認後にコミット／プッシュし、Scene 2（Frame 05〜10）へ進む。詳細は [TASKS.md](opening-previs/TASKS.md) を参照。

## 2026-12-03: OP Step 4 Pass 2 の描画と検品

- ユーザーの指示どおり、Pass 1 の Colab ノートと Drive アセットを使用した。間隔を空けた3回目の再試行で T4 に接続し、Blender 4.5.17 LTS で素材検品4画像と全32コマを出力した。
- [Drive の out_v4_p2](https://drive.google.com/drive/folders/1cEktGlZUsMRx2CXYCMX3gGSiC5B6pl3u) の比較ボード4枚を絵コンテと照合した。マンモスの眼球・接地、露出、操縦席の画角などを [TASKS.md](opening-previs/TASKS.md) に記録した。次は Pass 3 の調整とカメラ境界の検証。

## 2026-12-02: OP絵コンテv4（全32コマ）完全確定・不要データ整理＆Tripo Pro 4ステップ制作計画

- **採用方針（確定）**:
  1. Civilization VI OP 調のスタイライズド 3D CGI（手描き感ある PBR・強い明暗対比・NASA実写なし）で、元の Figma 絵コンテ（`DearMars / node-id=1-46`）に忠実な **全8シーン構成** を組む。
  2. ユーザー契約済みの **Tripo Pro（月額プラン）** で高品質な PBR 3D モデルを生成し、Colab GPU 実機検証済みの Blender 4.5 + Cycles OPTIX + GPU OIDN 基盤（`tools/previs_onecut/`）へ組み込む 4 ステップ方式で制作する（Step 1: カラー絵コンテ確定【完了】→ Step 2: モデル・背景・環境オブジェクト棚卸し → Step 3: Tripo Pro で 3D モデル生成 → Step 4: Blender/Colab 統合＆0.1秒刻み検品）。
  3. 絵コンテ画像生成にはローカルの Codex CLI（ChatGPT.app 同梱 `0.171.0` のネイティブ `ImageGen`＋`Figma` 連携）を採用し、個人スキルとして `/Users/yakuran/.agents/skills/codex-cli/SKILL.md` を登録済み（他エージェント向けの横断整理は後日 Codex で実施予定）。
- **Step 1：絵コンテ v4 全32コマ完成・確定（[マスターガイド](opening-previs/storyboard-v4/README.md)）**:
  - **ブロック A（Frame 01〜18：厳格な連続ワンカメラ）**:
    - [Part 1（01〜10）](opening-previs/storyboard-v4/part1_storyboard_10frames.jpg): 星空 → 現実的 36m モジュール式 AURORA（巨大遠心リングなし）→ 火星＆`Dear Mars` タイトル → 火星発火＋同時プルバック → ピカピカ太陽＆青空から地上降下 → マンモス股下通過→カメラ旋回で狩人3人並走。
    - [Part 2（11〜18）](opening-previs/storyboard-v4/part2_storyboard_11frames.jpg): 狩猟の昼→夜変容（太陽→満月）→ 満月アップ → 月明かりの海 → 窓プルバックで1950年代工房＆フォン・ブラウン着想の欧州系設計者 → NASA一般配置図準拠の完全モノクロ・サターンV単体設計図 → 上昇＋左回転45°の肩越し俯瞰 → 正面真俯瞰 → ロケット軸一致（誤差6px以内）で海岸岬発射場へ実体化。
  - **ブロック B（Frame 18 ∥ 19 ∥ 20 ∥ 21 ∥ 22：意図的マルチカット打ち上げ）**:
    - 船内コックピット（反射バイザー全閉・女性/男性体型ペア）→ F-1 エンジン5基極近アップ → 参考動画『ロケットの一生』9:24〜9:45 準拠の垂直ロケットロード → 地球軌道での3段目分離（CSM＋金箔 LM）。
  - **ブロック C（Frame 22 → 23〜32：連続ワンカメラへ回帰）**:
    - [Part 3（22〜32）](opening-previs/storyboard-v4/part3_storyboard_11frames.jpg): 同一の CSM＋金箔 LM で宇宙ズームイン（23）→ ズームアウトで月出現（24）→ 着陸＆旗立てワンカット（25–26）→ 金色バイザー＆宇宙服ドアップを時代転換ピボット（27）→ AURORA の台形3面操縦席窓のすぐ外へ引き（28）→ カメラ横を AURORA が追い越し後方へ回り込み（29–30）→ 火星接近（31）→ Part 1 Frame 04 と対になる火星バックの `Dear Mars` ロゴ＆暗転（32）。
- **Step 2：全8シーン・全32コマの3Dモデル・背景棚卸し＆Tripo用原画シート全27枚生成完了（[棚卸し＆Tripo原画仕様](opening-previs/storyboard-v4/asset_inventory_tripo.md)）**:
  - Codex CLI 5並列で `docs/opening-previs/tripo-refs/` 配下に全27枚（1664×936 PNG・`#E6E6E6` 単色背景・Aポーズ空手4面図・宇宙船/小物三面図・4Kモノクロ設計図2D・2K国際探査旗2D）＋5コンタクトシートを生成し、全バッチを目視検品済み。
- **Step 3：Tripo Pro（MCP）全28体3Dモデル生成・リグ・動作QA完了（[ローカル3Dビューア](../tools/previs_onecut/assets/tripo/viewer.html)）**:
  - **Wave 1（8体＋4リグ＋動画クリップ・ユーザー承認済）**: `ship_aurora_36m.glb`、`char_mammoth_rigged_fixed.glb`（37ボーン；Tripo自動リグの脚誤分類と牙ウェイト漏れを `tools/previs_onecut/scripts/fix_mammoth_weights.mjs` で130,228頂点完全固定＋`gen_mammoth_charge_anim.py` で0.68秒OP疾走ループ生成）、`char_hunter_a/b/c_rigged.glb`（各78ボーン；`make_biped_inplace.py` で水平移動除去＋`retarget_biped_clip.py` でボーンロール差80〜178°を厳密変換し、下半身重なりを解消して8面マルチアングルQA合格）、`prop_prehistoric_spear.glb`、`env_savanna_acacia_a/b.glb`。
  - **Wave 2（10体＋1リグ・ユーザー承認済「めちゃくちゃいいね！感動した」）**: `char_von_braun_rigged.glb`（78ボーン）、`prop_model_rocket_3_saturn_v.glb`、`prop_f1_engine_bell.glb`、`prop_bankers_lamp.glb`、`prop_model_rocket_1/2.glb`、`prop_workshop_chair.glb`、`prop_workshop_books.glb`、`prop_holddown_clamp.glb`、`prop_apollo_cockpit_chair.glb`。
  - **Wave 3（10体＋2リグ完了・全プレビュー目視QA済）**: `ship_apollo_csm.glb`、`ship_apollo_lm.glb`、`prop_sivb_spent_stage.glb`、`ship_aurora_cockpit_detail.glb`、`char_astronaut_apollo_female_rigged.glb`（78ボーン）、`char_astronaut_apollo_male_rigged.glb`（78ボーン）、`char_astronaut_mars_future.glb`（2.5M頂点のためTripo自動リグは16分タイムアウト×2回；アポロ男性とAポーズ寸法が2mm精度で一致しFrame 27–28のアップ/着座のみのため、Step 4 Blender側で0クレジットでアーマチュア転写予定）、`env_lunar_boulder_a/b/c.glb`。
  - **Step 4（Blender 4.5 / Colab T4・L4 統合・進行中）**:
    - ローカル軽量 Mac への負荷を避けるためローカル Blender MCP は導入せず、Google Colab GPU 上のヘッドレス Blender 4.5 LTS（Cycles OPTIX + GPU OIDN）で実行する方針を確定。
    - 全28体＋4クリップを `prepare_tripo_for_blender.mjs` で純粋 glTF 2.0（606MB → 240MB / ZIP 155MB）へ変換し、`tools/previs_onecut/v4/`（全8シーン・全32コマ・0クレジット仕上げ4点）と 1クリックノート `render_op_v4_colab.ipynb` を構築して `origin/codex/opening-storyboard-v4` へプッシュ済み。
    - **Pass 1 完了（Colab Tesla T4 実測）**: `asset_qa` 4面（19.3秒）＋全32コマ静止画（188.2秒）をエラーゼロで描画・目視検品完了（保存先 Drive: `MyDrive/21.App/Dear Mars/3Dモデル/out_v4`）。
    - **Pass 2 修正実装済み（Colab GPU 接続クールダウン解消待ち）**: 目視QAで見つかった14点（正方形 `moon.jpg` の角回り込み＆月面タイル破綻、マンモス接地＆眼球固定、宇宙飛行士正面向き＆バイザーマスク狭域化＆火星スーツワールド空間ウェイト転写、槍の単一木柄化、Frame 17 垂直設計図＆Frame 18 オープン鉄骨トラス、Frame 19/20 遮蔽解消、Frame 28/29 太陽光補正＆ブルーム）を修正・構文検証・`previs_v4_code.zip` 再ビルド済み。
    - **Pass 2 再開時の追加指示**: ユーザーは Pass 1 の Colab ノート・素材・既存セルを再利用するよう指示した。Drive のコード ZIP は Pass 2 版に更新済み。前回と同じ T4 は GPU バックエンド割り当て待ち。CLI / MCP の調査結果と実行時のパスは [TASKS.md](opening-previs/TASKS.md) に記録。
    - **2026-12-03 方針転換（ユーザー確定）：フル 3D 全面刷新・映像順 1 シーンずつ徹底制作へ切替＆Scene 1 Pass 8 到達**:
      - Pass 2 目視確認にて「プリミティブ背景で全8シーン一括実装した画は絵コンテと別物でチープ」と判断。動画生成 AI（I2V/V2V）は過去に意図した映像へ繋がらなかったため採用せず、**Colab GPU + Blender 4.5 LTS のフル 3D** でやり切る方針を確定。
      - 公式 `google-colab-cli 0.8.0`（OAuth2 認証済み）＋単一シーン高速反復ハーネス（`run_scene_colab_cli.sh`・`make_compare_board.py`）を導入。さらにユーザーからの「絵コンテと比較して遜色なし！むしろよくなってる！レベルまで質感・光沢・宇宙感・カメラフィルタを改善ループしてほしい（必要なら Tripo クレジット追加・単純作業への Codex CLI 活用も可）」との指示を受け、**Scene 1（Frame 01〜04）を Pass 8 まで徹底改善**。
      - **Scene 1 Pass 8 到達点**: OIDN 回避の `Env` パス多層着色星空、AURORA 36m の部位別シネマ PBR 刷新（暗色ガンメタルチタン3基ノズル・24K焼金＆鏡面アルミしわ MLI・光沢ネイビー太陽電池・繊細ボリューム排気）、リニア輝度補正＋実 NASA マリネリス峡谷対角配置のマット・テラコッタ火星、Anisotropic Kuwahara 22%＋デュアルブルーム＋3-Way Filmic コンポジタ、`EB Garamond`＋極細影の `Dear Mars` ロゴを完成。次は Scene 1 のユーザー承認後、Scene 2（火星発火→サバンナ草原・マンモス・狩人3人）へ進む。詳細は [TASKS.md](opening-previs/TASKS.md) で管理。
- **リポジトリ整理・検証状態と制約**:
  - 過去の不要な試作動画・下書き画像・中間版ディレクトリ（`first-half/`, `pilot/`, `frames/`, `keyframes/`, `source-clips/`, `aurora-redesign/`, `blender-onecut/`, `.previs_colab_dist/`, `docs/opening-previs-plan.md`, 旧 `part2/3_frames_v*`, `tools/previs_onecut/assets` の旧有機モデル）を削除し、`docs/opening-previs/storyboard-v4/`（67MB・32枚＋3ボード＋4仕様書・全127リンク検証済み）と `tools/previs_onecut/`（Tripo GLB 42ファイル計約842MB含む）へ整理した。
  - アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）および既存の未コミット変更は非変更のため、`bash tools/check.sh` と iOS/Android 実機検証は未実施。最終動画レンダリング・0.1秒QAは Step 4（Google Colab T4 + Blender 4.5 LTS）で実施する。

## 2026-10-26: 都市基盤・即時着手・保有上限・人員管理廃止を採用

- ユーザーは設計相談を経て、今回の内容の実装とAndroid / iOS内部テスト反映までを依頼した。
- 研究は共通RPと条件が揃えば即解放し、建設へ時間をかける。研究への追加待機は希望していない。
- 人口など一定の都市基盤の上で、研究内容に応じた施設・実績・能力条件を満たす。
  共通基盤は節目で整え、全研究へ同じ条件をすべて要求せず、都市ごとの得意分野を伸ばす。
- 建設・研究・設備導入の先行予約を廃止する。着手済みのオフライン進行と定常生産の反復は分ける。
- 共通RPと資金の保有上限を、基礎枠＋全都市の実人口×それぞれの係数で設定する。
  人口減少や既存セーブで超過しても削らず、超過中の追加蓄積を止める。
- 研究者・技術者の育成・人数管理・個別配属・人数不足停止・作業中の人員拘束を廃止する。
  施設の役割、土地、電力、維持費へ判断を集め、別名の労働枠や自動配属優先度は増やさない。
- 以下の過去の予約・人員配置維持という記述は当時の履歴。今回の採用事項を優先する。
- 実装・仮値・保存移行・実施/未実施検証・配信結果は[都市基盤と即時着手](city-progression-v11.md)へ記録する。
- content district-11として実装。上限はRP `240＋総人口×40`、資金 `10,000＋総人口×1,000` ドルの仮値。
  全711テスト・解析・時間分割/保存検証と、iPhone 17 Pro Max / iOS26.1の通し試験が成功した。
  初期予算と正規の初回補助だけの60分試走は51.52分で居住、最大判断間隔4.60分。
  実時間の長期バランス・実機性能は未検証。反映と内部配信は最終確認後に上記へ追記する。

## 2026-10-26: 遠景惑星は実際の比率を保ち一律拡大する

- 遅れて届いた任意質問の回答で、ユーザーは「実際の比率を保って一律に拡大する（模様や環が少し分かる大きさ）」を明示採用した。
  直前の角径1倍/光点のみの案を更新する。今回の回答が過去の未回答扱いと実装判断より優先する。
- 実半径と距離から求めた地球/木星/土星の角径へ同じ倍率を掛け、公転による大小変化と天体同士の比率を保つ。
  64倍の実画面では細部が弱かったため共通128倍を採用。主火星と太陽には適用せず、モデルの細部と近接ゲームは維持する。
- 球面や環を描ける大きさでは光点を重ねない。未分解の場合だけ弱い点像へ滑らかに移行する。
  最終の倍率と実表示・検証・反映は[タイトル画面](title-screen.md)へ記録する。
- 全684テスト・解析・Web release/独立Chrome・最終iOS実GPUの3ケースと後片付けが成功。
  4時点で3惑星128倍/太陽1倍と惑星間の角径比、環/本体比、PSF停止を実meshから照合した。
  開始/再開/保存、主火星/施設、全球/近接表示も通過。実機の性能・熱・電池・ピークメモリは未測定。

## 2026-10-26: 遠景の惑星のサイズ感を実際へ寄せる

- ユーザーは遠景の惑星の大きさへ疑問を示し、実際のサイズ感に近づけるよう希望した。
  模様/環を見せるための従来の大きな角径を完成承認とは扱わない。
- 今回は実半径と観測距離から角径1倍を求める実装とする。任意の拡大案の採用回答は得ていない。
  遠景は小さい光点へなり、公転による距離変化を反映する。主火星と既存モデルの細部は維持する。
- 未分解天体は弱い光学点で補い、球/環自体を最低pixel数へ拡大しない。
  光は実際の惑星→太陽方向を使い、圧縮表示による視差や位相の歪みを除く。
- 方針・一次資料・計算と検証は[見かけの大きさ](title-apparent-scale.md)、反映は[タイトル画面](title-screen.md)へ記録する。
- 全684テスト・解析・Web release/Chrome・最終iOS GPUが成功。
  実globeの角径を4時点で独立照合し、PSFの実投影幅と斜めの視線での自己深度clearanceを検証した。
  主火星/施設、全球/近接表示、開始/再開/保存も通過。実機負荷/熱/電池は未測定。
- PR #54を確定HEADの全4CI/CLEAN後にdevelop `05320d7e71303b31832f4998d6b73d70cdf68b88`へ反映しtree一致。
  PR #55も全6CI/CLEAN後にmain `b5a459318d8ba88e67ceb5aba4816ce67338481c`へ反映しtree一致。
  mainの全CI/Pages SHA、公開通常版・試遊版Chrome、内部配信run40272058073の全4jobが成功。
  Android1601のPlay internal/completed、iOS16.1のVALID/IN_BETA_TESTING/未失効/Internal所属をfresh実照合。
  両record・artifact digest・署名cleanupも確認。記録は両PR本文とローカルdocsへ残し、追加main pushしない。
  次はユーザーのAndroid実機評価。実機の熱/電池/ピークメモリは未測定。

## 2026-10-26: 火星の地表が見える自転と木星・土星

- ユーザーは前回の仕上がりを「めっちゃいい」と評価。採用モデルの品質は維持する。
- 火星と同じ速さのカメラでは地表が止まって見えるため、カメラに対しても火星が自転する見え方へ更新する。
  地形・施設・大気を同じ親の変換で回し、上部タイトルと下部火星の構図は維持する。
- 地球に加えてタイトルの遠景へ木星・土星を追加する。土星の環も3Dで描く。
  今回は宇宙の景観の追加であり、開発可能な天体・研究・解放条件は増やさない。
- 即時のタイトル/開始操作、背景フェード、近接都市のトゥーン表現は維持する。
  検証と反映は[タイトル画面](title-screen.md)へ追記する。
- 実装後、全674テスト・静的解析・Web release/独立Chrome・iOS GPUの全ケース成功。
  地表/施設のworld姿勢変化と相対位置の保持、巨惑星/環の実meshと自転、自然な画角/遮蔽を確認。
  NASA元画像からの再生成も固定SHAとbyte一致。作業ディスク不足を起こした画像byteのJSON二重保存は
  共通driverで除き、PNG12枚と小さい結果JSONの保存まで再試験exit0。実機性能は未確認。
- PR #52は確定HEADの全4CI/CLEAN後にdevelop `10152bb5507a1ac9e4ea4b7c57cc5bedf7c610e0`へ反映しtree一致。
  PR #53も全6CI/CLEAN後にmain `402ff2cc4461b0ed2650b9f276ad7ddd8525db79`へ反映しtree一致。
  mainの全CI/Pages SHA、公開両版Chrome試験、内部配信run40264062399の全4jobが成功。
  Android1501のPlay internal/completed、iOS15.1のVALID/IN_BETA_TESTING/未失効/Internal所属を実照合。
  両record・artifact digest・署名cleanupも一致。追加pushせず両PR本文とローカルdocsへ記録した。
  次はユーザーのAndroid実機評価。実機の熱/電池/ピークメモリは未測定。

## 2026-10-26: 採用したモデルの運動とゲーム全球表示

- ユーザーは写実寄りへ作り直したモデルを「すごくいい」と評価した。形状・観測画像・質感を維持する。
- タイトルとTap to startはモデルを待たずに表示し、読み込み中でも開始できる。
  背景だけを黒からフェードインする。初回保存・破損・競合のガードは維持する。
- 火星固定視点に対する自転・公転を感じる演出にする。地球と太陽を画面へ固定せず、
  共通の運動と視点の組合せで現れ、画面外や火星の背後へ移る。
- 宇宙機・小惑星は火星に比べて小さくし、直線の飛来から火星中心の傾斜楕円軌道へ変更する。
  ロケット・衛星の姿勢も進行方向へ合わせる。天文暦やゲームの進行時計は導入しない。
- ゲーム内の全球表示（惑星マップ）の地球・火星に採用モデルを共有し、同じHDR太陽を使う。
  近接した都市開発の箱庭は現在のトゥーン調を維持する。月は今回の置換対象にしない。
- 最新developを基点に既存worktreeを再利用し、前回の配信確認を記した未コミットdocsを保持する。
  実装・検証・新しい配信結果は[タイトル画面](title-screen.md)へ追記する。
- 実装後の全665テスト・整形/静的解析・Web release/実ブラウザ・iOS GPUの3ケースが成功。
  初期黒背景と即時CTA、遅延ready/error、実周回と時刻/姿勢、全球の都市ピン、近接CitySceneの実GPUを確認。
  機体のtemplate claimを返却し、画像/地形は弱参照で共有。実機の負荷・熱・メモリは未測定。
- PR #50→develop、#51→mainまで各HEADの全CI/CLEANとtree一致を確認して反映した。
  main `71e8bbeb9cbf44ab70c658f35b72a44cbf84bb83`。
  内部配信run40255780307でAndroid1401のPlay internal/completed、iOS14.1の
  TestFlight VALID/IN_BETA_TESTING/未失効/内部group所属を確認。両record/digest/cleanupも一致。
  mainの全CI・Pages SHAと、公開通常版/試遊版のChrome操作/全球表示も成功。実機評価は別。

## 2026-10-25: 火星と動き続ける宇宙のタイトル画面

**以下は作り直し前の初稿への評価。最新の採用評価は前節を優先する。** ユーザーは初稿を「モデルがしょぼすぎる」と評価した。
もっと写実的で、宇宙の壮大さに圧倒され、今後のゲームへわくわくする画面を求めている。
火星だけでなく、星空・地球・太陽の美しさ、ロケット・衛星の造形/質感も全面的に改善する。
タイトル専用の高精細モデルを使ってよい。以前の初稿の品質やトゥーン比率を完成承認と扱わない。
PR #48の初稿反映を保留し、実測天体マップ・NASAの詳細機体・球面大気shader・
映画的な光と構図へ作り直した。現在の構成で全652テスト・静的解析、Web実ブラウザ、
iOS GPUの最終撮影/起動/保存試験が成功。ユーザーによる見た目の最終評価とAndroid実機確認は別である。
PR #48→develop、PR #49→mainまで全CI・CLEAN確認後に反映済み。
main `fdbd04f247dfc5f8c4185aed7c511409c87daa59`。内部配信run40213851837で
Android1301のPlay internal/completed、iOS13.1のTestFlight/VALID/IN_BETA_TESTING/未失効/内部group所属を確認。
record全SHA・run・build・artifact digestと署名/認証cleanupが一致。
mainのCI/Pages公開と、公開通常版・試遊版のChromeタイトル試験も成功。Android実機の見た目・負荷はユーザー確認予定。

- ユーザーがFigmaの絵コンテを示し、起動のたびにOPより前にタイトルを表示するよう依頼した。
  タップ/クリックで開始し、上にDear Mars・下に大きな火星を置く。
- 全面をFlutterSceneで描き、火星に固定された俯瞰視点から宇宙の壮大さを感じる品質を重視。
  地球/太陽、時々通る小惑星、ロケット/衛星、セーブに応じた施設・色・雲の軽い変化を希望。
  制作時間より確実さと3Dモデルの細部を優先し、main反映まで明示承認された。
- [タイトルの実装記録](title-screen.md)へ仕様・形状・装飾の境界・検証を残す。
  現行セーブに全球気温/気圧がないため、緑/大気/薄雲は完成した火星の施設に基づく視覚表現。
  全球判定・報酬・保存形式の追加にはしない。
- 既存の未コミット変更を保持し、最新developを基点に専用worktreeで開発する。
  mainの更新で起動する内部配信も確認し、Android実機の最終確認はユーザーが行う予定。
- 実装後の全648テスト・依存方向・整形・解析・Web releaseが成功。
  Chromeでクリック/キーボード/再起動/オフライン、iOS GPUで新規/発展後の景観・固定視点・
  動く宇宙・OP前/既存継続・再起動と報酬保持を確認。通常のセーブは使っていない。
  初回シェーダーの停止警告と、実機の負荷/電池/長時間GPUメモリは引き続き確認対象。
  これは上記の品質評価前の初稿の機能検証であり、最終の見た目の承認/検証ではない。

## 2026-10-21: 優先12施設の地図建設を実装する依頼

- 施設拡張案に対し、ユーザーが優先12系統から実装し、地図で外観・役割の違いを分かるようにする方針を採用した。
  今回はコミット→main反映→Android/iOSの内部テスト配信までを明示依頼している。
- 実在する設備や近未来の構想も、ゲームの面白さへつながる範囲で実装してよいという指示。
  32候補の全件採用や全球ED・復元・周回・収益化の確定とは扱わない。
- [拡張案](city-building-expansion-proposal.md)の優先12系統を、建物・位置・仕事・外観へ接続する。
  実装範囲、仮値、保存互換性、実施/未実施検証と反映・配信結果は[実装記録](map-buildings.md)へ残す。
- 開発は最新developを基点とする専用worktreeで行い、元の未コミット変更を保持する。
- 12系統の施設と実際の生産/調査/配電/整備/輸送、通常2棟併設、大型の専有、都市別の同系統建設を実装。
  content district-10へ移行し、旧資産と支払済み工程は保持する。月/火星の新設は現地キット1基を着工時だけ消費する。
- 全619テスト・解析・Web release、新施設と既存進行のiOS GPU通し検証が成功。
  実機性能と通常時間の長期均衡は未検証。反映・両OS内部配信の確認結果は上記実装記録へ追記する。

## 今回確認できた見た目の方向

円形の地盤と川を追加した箱庭に、ユーザーから「いい感じ！」という評価を得た。
**円形に切り出した土地に街と自然が収まる構図を、次の改善の基準とする。**
見た目の細部・操作・全ゲーム仕様まで完成承認されたとは扱わない。

- 惑星を選ぶ画面は球体。都市開発は、瓶に収めた小世界のような円形の箱庭。
- 地盤の厚みと土の断面、川・岸・橋・丘が読み取れることを重視する。
- 都市の初期表示は箱庭の全景。「市街」で選択区画へ寄り、「全域」で戻る。
- 施設を選び、実際の地形上の六角タイルを選び、費用・工期・隣接効果を見て予約する。
  工事・完成・増強は同じ場所のモデルへ反映する。独立した六角の盤面へ戻さない。
- 信長の野望やCivilizationを参考に、地図が主役のゲーム画面と分かりやすい国力の数値を目指す。
  モバイルアプリのカード一覧が主体になる構成は避ける。
- 建物の用途・街路・素材・影・街の密度で成長を見せる。参考画像のアセットは使用しない。
- 透明な瓶の壁や屈折は未実装で、必須仕様として合意したものでもない。
  川や橋は現在は景観。水運や河川ボーナスは実装していない。

基準にする実画面: [Web全景](screenshots/terrarium-web-whole.png)、
[施設配置](screenshots/terrarium-web-placement.png)、[iOS全景](screenshots/terrarium-ios-whole.png)。
具体的な形状・色・密度・川幅・カメラ値は [円形の箱庭](circular-terrarium.md) の仮設定。

## ゲーム体験と時間の目標

- 国家を運営する国際宇宙開発機関として、地球の街と産業を研究・製造・輸送・火星開発につなげる。
- 外部受注の収入と自分の開発が同じ設備を取り合う判断を中心にする。
  既存都市の増強か新都市への展開かを、費用だけでなく期間・土地・隣接効果で悩めるようにする。
- 最初の建設は約5分。**最初の約1時間はチュートリアル込みで遊び続けられる状態を目指し、その後に徐々に放置へ移る**。
  研究・都市配置・設備の順序・人員・提携を並行して考える。待ち時間だけを延ばして長期化しない。
- 初回EDは現実4〜6週間、1ルートの実操作・計画は累計約20時間を目標とする。
  オフライン待機は20時間に含めない。以前の50時間案は更新済み。いずれも調整目標であり、達成確認は未完了。
- 通貨表示はドル。旧Crと数値は同じで換算しない。実際の宇宙開発費ではなくゲーム用の仮値。
  人口と専門職は分け、資金・税収・維持費・技術力・知名度・研究者・工業員・友好度・宇宙支援貢献を理解できる表示にする。
- 提携と支援は初期実装済み。友好度は協力先全体の単一指標で、国別外交や豊富な動的イベントは未実装。

序盤の投資・判断間隔の試走は [並行開発と機関運営](agency-development.md) を参照。
2経路の最大判断間隔は各5.50分、意味のある開発完了の最大間隔は5.50分／8.94分。
以前の約13分の空白への改善はあるが、1時間ずっと面白く遊べることや20時間の内容量の証明ではない。

2026-10-15に、ユーザーから導入チュートリアル、状況別Tips、建設・研究の予約と完了通知を
約5並列・5巡で改善し、親がサブエージェントを統合するよう依頼された。
同時実行上限に合わせて3サブエージェントと親で5観点・5巡を実施。
6工程の手引き、対応画面へ移れるTips、予約の先頭移動と取消確認、既読を保存する完了通知を追加した。
ゲームの費用・工期・解放条件は維持。3方針のシミュレーションでは35分で火星居住、60分で6/6工程達成。
実時間の1時間試遊は未実施。実装と検証の詳細は [導入ガイドの改善記録](first-hour-guidance.md) を参照。
続けて「本番まで適用していいよ」と承認され、作業ブランチ→develop→mainの順で反映する。

同日の追加依頼では、販売するゲームとして全体をレビューし、使いにくいUI・文字の多さ・
分かりにくい導線をサブエージェント並行で繰り返し改善する方針が示された。
細かい粒度のコミットと本番反映も承認済み。都市・研究・機関・予約・ガイドを横断して
主要操作と判断材料を優先し、詳しい説明は任意で開く。記録は [操作性レビュー](product-usability.md)。

## 2026-10-16の追加意向と改善

- 約5並列で長時間、ゲームデザイナー目線の粗探しと改善を続ける。環境上限により親＋3担当の4並列で5観点を巡回した。
- 文字の多さと複雑さを減らし、地球の青を基調にする。利点・注意・損失は色、符号、アイコンで区別する。
- 都市やロケットはプレイヤーが命名。地球の街→研究→製造→輸送→火星の生活という物語を導入する。
- OP背景・秘書・ドーム/地下居住編それぞれの画像を生成して同梱。現在のOPは画像＋字幕＋緩いズームで、生成動画・音声は未実装。
- 約1時間の導入は実際の6工程で自走へ導く。OP読書中の維持費消費を止め、再視聴では通常進行を続ける。
- 独立EDについてユーザーは「ドーム都市・地下都市なども、それぞれ独立したEDにしたい」と回答。以前の「閉鎖居住は実績のみ」を更新した。
- 宇宙技術の研究6本、土地/隣接の数値内訳と工業隣接の減収表示を追加。効率以外の固有生産や全球閾値は未決定。
- 実装・5巡レビュー・検証は [青い地球と物語の改善](blue-horizon-improvements.md)。
- 当初の公開pushは自動承認審査で拒否され、ローカルの実装・検証・コミットまでで保留した。その後、表情動画を確認したユーザーがこのチャットで「おｋ、本番反映しておいて」と今回分の公開を明示承認。PR #22→#23でdevelop→mainへ反映し、Pages run 38839512502の実配信と公開SHA一致を確認。導入/開発の実操作、両版の保存分離、全表情素材、旧セーブ・キャッシュ移行とオフライン再開も成功。詳細は [本番反映の記録](production-release-2026-10-16.md) を参照。
- キャラクターを見たユーザーから「リアルより、もっとデフォルメされたかわいらしいキャラクター」「メガネをかけてほしい」と評価・修正依頼。秘書ミナはメガネを掛けたデフォルメ絵へ変更する。写実的な初稿を今後のキャラクター基準にしない。
- 続く評価では、デフォルメ稿にも「AIで作った絵」と分かるツヤがあるため変更を希望。「ツヤ感を消してシンプル」「ウルフカット」「ちょっとつり目」「口元にほくろ」を新しい基準とする。かわいらしいデフォルメとメガネは維持し、ボブ・丸く大きな目・光沢のある塗りは過去案として扱う。
- その後、マットなウルフカット稿に「めっちゃいい感じ」と評価があり、通常絵として採用するよう指定された。通常絵を基準に喜怒哀楽の表情差分を作り、説明内容ごとに使い分ける。Face2dなどによる軽いアニメーションも希望。通常絵自体の再デザインは行わず、表情と控えめな動きを拡張する。
- 通常＋喜怒哀楽と目閉じフレームを実装。OP・ガイド・Tips・EDで表情を切り替え、Flutter標準の短いうなずき/揺れと通常の瞬きを追加。Live2D型リグではない。387テスト、Webの実画面/オフライン、iOS Simulatorの表情・動作検証が成功。素材・動作停止・未検証事項は [ミナの表情](mina-expressions.md) を参照。
- 表情差分にもユーザーから「いい感じ！」と評価があり、実際の表情切替と瞬きを動画で見たいと依頼された。ゲームと同じMinaAvatarを大きく表示し、Simulator上の表情切替と2回の瞬きを[約24秒の動画](videos/mina-expressions.mp4)に録画。収録用画面のiOS実行・整形・静的解析と、最終動画の向き・全表情・瞬きを確認した。

## 維持する基盤と保留事項

- Flutter + FlutterScene、日本語・横画面、iOS先行・Android後発。WebはPCから試遊する経路。
- 完全オフライン、端末内自動保存、端末時刻を使用。時計変更を罰しない。Google連携は任意で後段。
- 開始・予約済みの作業だけが進む。指定回数／無期限反復と、未選択の分岐での停止を維持する。
  順序変更は支払済みの現在の1回を中断せず、次の着手から適用する。
- 資金難から再建でき、強制ゲームオーバーは設けない。研究は実証・構想・SF上の仮定を区別する。
- 2026-10-16の回答で、ドーム・地下都市もそれぞれ独立したEDにする方針へ更新。現在は既存の居住実績に連動する短い「居住編ED」を追加し、同じ世界で続行できる。全球屋外居住の最終EDと研究継承周回は後段。
- 2026-10-16の依頼でOPの後回し方針を更新。新規世界の3幕OP、命名、秘書ミナの案内を導入する。既存世界は直接継続し、ガイドから再視聴・再命名できる。
- 火星復元の基本方針は、指定時点の環境・施設・住民へ戻し、資金・地球施設・研究成果・解除済み実績を保持。
  固定待機中は火星が停止し、次の計画だけ編集可能。地球・月は進行し、同じ報酬は再取得不可。
- 復元時の在庫・輸出済み資源・売却施設・移住者・輸送・二重取得防止の詳細と待機日数、
  全球居住の具体的条件、周回時の途中研究・実証データの継承範囲、収益化は着手前に相談する。
  これらの未決定を理由に序盤の改善を止めない。

## 実装・検証の現在地

- 地球2都市・火星3都市、各25区画、9種類の地区、Lv.3までの増強、19研究（従来13＋任意6）。
  数値の定義は `lib/domain/game_content.dart`。進行・保存・UI・描画の責務分離を維持する。
- 採用版は Flutter 3.47.7 / Dart 3.13.5 / FlutterScene 0.24.3。
  これは採用記録であり、今後の最新版を保証しない。SDKと依存はmise・pubspec・lockfileで再現する。
- 保存形式2 / content district-6。district-5の専門職・提携・支払済み工程を保持し、旧形式も移行。
  命名・OP状態を省略可能項目として追加。旧世界にOPを強制せず、過去の完了・報酬を再付与しない。
  既存研究の費用・工期・ID・隣接効果の進行値は維持し、任意研究6本を追加した。
- 2026-10-15の景観実装の検証: 221テスト、依存方向・整形・静的解析、Web release、
  Chrome実操作、iPhone 17 Pro / iOS 26.1 SimulatorのGPU描画と操作、公開main/developの操作が成功。
  Webの検証NodeとiOSドライバは手動終了せず完走した。
- 導入改善後は284テスト、依存方向・整形・静的解析、Web release、Chrome実操作、
  iPhone 17 Pro / iOS 26.1 Simulatorのガイド・通知・進行・保存再開が成功。
  公開環境への反映結果は該当PRと配信メタデータで確認する。
- 製品UIの改善後は326テスト、依存方向・整形・静的解析、Web release、Chrome実操作、
  iPhone 17 Pro / iOS 26.1 Simulator統合試験が成功。3サブエージェントと親で5巡レビューし、
  小画面の人員配分・未読通知に隠れる操作結果・ガイドの対象設備遷移も修正。詳細は [操作性レビュー](product-usability.md)。
- 青基調・物語・命名・研究拡張後は372テストと依存方向・整形・静的解析を通過。
  Web release、Chromeの導入/命名/オフラインと既存開発フロー、iOS SimulatorのOPから居住編ED・保存再開を確認。
  横568×320・文字1.5倍・キーボード相当の入力領域縮小も回帰対象。地下ED専用背景の追加後も両EDの3テストが成功。
- 未実施: iOS実機・Androidの性能／電池／長時間GPUメモリ、Safari/Firefox。
  Chrome専用プロファイルの旧キャッシュ→新Service Worker・旧世界の移行は2026-10-16の本番反映後に確認済み。更新取得後に全ゲームタブを閉じて開き直すことで新しい版へ切り替わる。
  iOS初回シェーダー生成には今回最大約1.64秒の停止警告が残る。
  数値試走・時間加速・今回の見た目の評価を、長期バランスの達成確認へ置き換えない。

## 開発の進め方と再開時の入口

- 実装→自動検証→実画面で比較→改善を繰り返す。節目では操作手順か実スクリーンショットを共有する。
  実施・未実施の検証、仮値、残る問題を区別し、細かな仮値のたびに相談して止めない。
- 未コミット変更を尊重し、意味のある粒度でコミット。作業ブランチ→develop→mainをPRで反映する。
  mainは通常版、developは時間送り付き版。保存・ロック・キャッシュを分ける。
- [通常版](https://yakitama5.github.io/mars-terraforming/) /
  [開発版](https://yakitama5.github.io/mars-terraforming/develop/)。両ブランチのpushで両方をまとめて自動配信する。
  景観版の実配信記録は [PR #17](https://github.com/yakitama5/mars-terraforming/pull/17)。
  配信の現在値は [deployment.json](https://yakitama5.github.io/mars-terraforming/deployment.json) で確認する。
- 実フォルダ名は `mars_terraforming`、GitHub名は `mars-terraforming`。
  検証は `mise exec -- bash tools/check.sh`。Web/iOSの詳しい再現方法は [開発手順](development.md) と [Web検証ガイド](web-preview.md)。
  Flutterのtest/build/driveは同じcheckoutで並列実行しない。検証は専用セーブを使う。
- 次の改善候補は、採用した箱庭での街の成長と用途の読みやすさ、序盤の判断密度、
  既存都市と新都市の投資比較、実機性能。優先順位は次のユーザー指示に合わせる。

## 2026-10-16: ノベル形式と3DのOPへ方針を更新

- ユーザーはミナを画面左下に大きく表示し、半透明の吹き出しで台詞を見せることを指定。
  採用済みのマットなウルフカット・眼鏡・口元のほくろの絵と表情差分を保持する。
- スマホは横向き固定。台詞の切替もゲームらしく動かす。
- OPは実3Dモデルをレンダリングし、都市開発→ロケット打ち上げ→月面基地→火星探査→火星移住を見せる。
  人類の知恵と技術が積み重なって未来へ届く流れを重視し、その後に現在の物語・命名を続ける。
- 実装・検証は [3Dの未来序章](cinematic-introduction.md) に記録。以前の静止キーアート主体のOPは過去の案として区別する。
- 5場面40秒の実3D演出と、大きな左下のミナ・半透明の吹き出し・文字送りを実装。
  導入、手引き、Tipsの詳説、居住編EDに適用。406テスト、Web全編/命名/手引き/オフライン、
  iOSの全編録画と従来の開発〜居住〜保存再開が成功。実動作は[約58秒の動画](videos/blue-horizon-intro.mp4)で確認できる。
  今回は無音。iOS実機/Android/Safari/Firefoxの性能は未検証。本番への今回分の配信はまだ行っていない。

## 2026-10-16: ルナの強制初回案内と音声の希望

- ユーザーが秘書の名前を「ルナ」と指定。ミナは旧仮名。採用済みの絵柄と表情は変更しない。
- OPに音楽と、かわいくて凛々しい女性の英語セリフを希望。Gemini TTS等での生成を想定する。
- 最初はルナが強制的に操作を案内し、最初の建築だけ即完成させる。
  以前の「最初の建設も約5分」はこの初回補助を除いた通常の工期として扱う。
- プレイ中のルナは通常のノベル会話より一回り小さく、UIを隠しすぎず顔を読める大きさにする。
- 短い導入は住宅→即完成補助→収支→研究予約→既存の1時間手引き。旧世界は強制導入しない。
- オリジナル40秒BGMと再生を実装。英語音声は生成用キー/接続待ちで、台本と生成・ミックス・
  再生経路まで準備。音声生成完了とは扱わない。詳細は [ルナの初回案内](luna-guided-introduction.md)。

- 公開前の最終検証は434テスト、iOSの実音源と強制導入、従来の火星居住までの通し操作、
  Chromeの音楽操作/途中再読込/オフライン再開が成功。英語音声の実生成は未実施。
- 同日に PR #24、#25 と GitHub Pages でルナの初回案内を公開した。公開後の新規導入、建設・研究、
  既存セーブの移行、通常版と開発版のオフライン再開の結果は [ゲームの公開後検証](luna-production-release.md) に記録。

## 2026-10-16: MITライセンスの採用

- ユーザーの指定により、本プロジェクトにMITライセンスを採用。
  ルートの `LICENSE` に全文と `Copyright (c) 2026 yakitama5` を記載し、READMEから案内する。
- 第三者のライブラリ・素材のライセンスは維持する。同梱のNoto Sans JPには既存のSIL OFL 1.1が適用される。
- 追加後、ユーザーから「終わったらマージまで進めていいよ」と承認された。
  今回のライセンス変更をPRでdevelop→mainの順に反映する。

## 2026-10-16: Android / iOSの内部配信CD

- ユーザーがGoogle Play / App Storeの新規アプリ登録と内部テストまでの自動デプロイを依頼。
  従来のAndroid後段という順序から、両OSの内部配信を並行して準備する方針へ更新する。
  一般公開や収益化を承認したものとしては扱わない。
- GitHub Actionsとfastlaneで、チェック済みmainをPlay内部テスト / TestFlightへ送る基盤を実装し、
  [draft PR #28](https://github.com/yakitama5/mars-terraforming/pull/28) に保存。develop/mainへの反映はまだ行っていない。
  `android-internal` / `ios-testflight` Environmentを作成し、mainだけに制限。
  配信フラグは両方falseで、ストア初期設定前に自動アップロードしない。
- 登録名「火星開発計画」とID `io.github.yakitama5.marsterraforming` はユーザー確認中。
  候補IDをコードで検証しているが、ストアへの登録・名称確保はまだ行っていない。
- Chromeで両ストアの認証が必要な状態を確認し、所有者アカウントでのログインを依頼中。
  Android upload鍵の生成とGitHub Secretsへの保存は完了。Apple Distribution / profile / ASC APIキー、
  Google Play API認可は未設定。詳細と作業終了時の検証は [モバイル内部配信](mobile-cd.md) に記録する。
- 434テスト・解析・Webビルドと、CIでのAndroid APK／署名必須チェック、iOS Simulatorビルド／
  manifest同梱が成功。CIはRuby 3.4.11・CocoaPods 1.17.0・Xcode 26.2で固定し、既存のCocoaPods方式を維持。
  ローカルXcode 26.1.1は更新していない。初回Play登録用にはGoogle認可なしで署名AABを生成する
  main限定の手動ワークフローを追加。ストア登録・署名済みIPA・実配信・実機インストールは未実施。

## 2026-10-17: アプリ名の検討

- ユーザーは「Hello, Mars」のような、かっこよい英語名を希望。他のゲームとの名称重複を避けたい。
  従来の「火星開発計画」は仮称として扱い、正式な登録名は引き続き未確定。
- Webで既存名を調査しながら候補を比較する。候補の提案を採用決定として記録せず、
  ストアへの新規登録・表示名変更は名称確定後に進める。検索で同名が見つからないことと名称の確保は区別する。
- 今回は命名の相談と検索のみ。アプリのコード・識別子は変更せず、ビルド・端末検証は行っていない。

## 2026-10-18: 正式アプリ名をDear Marsに決定

- ユーザーが「Dear Marsにしよう！」と指定し、正式アプリ名を **Dear Mars** に決定した。
  「火星開発計画」は旧仮称。2026-10-17の候補比較を採用済みの複数案として扱わない。
- Android / iOSのホーム画面、Flutterのタイトル・HUD、Web/PWA、READMEの製品名をDear Marsへ合わせる。
  内部アプリIDは実装済みの候補
  `io.github.yakitama5.marsterraforming` を維持し、名称決定をストアの名称確保・登録完了とは扱わない。
- PR #28の最終追加分も、Android / iOS・Flutter/Webの全CI成功を確認済み。
  ストアへの登録と内部配信は、所有者のGoogle Play Console / App Store Connectへの認証待ち。
  API認可、Apple配布署名とprofileの設定は認証後に進める。

## 2026-10-18: VivaldiのCodexワークスペースでストア登録を再開

- ユーザーが両ストアへログインし、ブラウザ操作はVivaldiの **Codexワークスペース内だけ** と指定。
  他のワークスペース・既存アプリを変更しない。
- ユーザーはPlayの **無料** を選択し、ポリシー・米国輸出法の申告を承認した。
  Dear Mars・日本語・ゲーム・ID `io.github.yakitama5.marsterraforming` で新規作成済み。
  PlayのアプリIDは `4973407121760758999`。広告・アプリ内課金等の収益化方針は今回決定していない。
- ユーザーがAppleの更新契約への同意操作を許可し、Developer portalの制限解除を確認。
  同じIDをAppleにもDear Marsとして登録済み。ASCアプリレコード・配布資格情報・実配信は未完了。
- Dear Marsへの名称変更後のSHA `5c31c51` もFlutter/Web・Android/iOSの全CI成功を確認。
  ストア登録・内部配信の完了とは区別する。詳細は [モバイル内部配信](mobile-cd.md)。
- CD基盤をPR #28→develop、PR #29→mainへ通常マージ。今回の最新CIも両OS・Webが成功。
  main `86b8d88` から初回署名AABの生成を開始し、配信フラグはまだ両方falseを維持する。
- Apple Developer契約は10月14日版へ10月18日同意済みと確認したが、ASC側は無料アプリ契約の
  更新案内が残る。配布証明書/APIキーの作成とGitHub保存、本人テスターの指定は追加の回答待ち。
  Google Cloudの専用プロジェクトは、請求先必須のためユーザーによる選択・作成待ち。
- 初回AABのCIでrelease用プラグイン登録の再生成漏れが見つかった。
  Flutterの `--no-pub` による省略が原因で、bootstrap/通常配信を修正し、PRへrelease AABの回帰検査を追加。
  actionlintとローカル434テストは成功。修正後の署名AABとストアへの配信はまだ確認中。

## 2026-10-18: 修正後の初回署名AAB生成が成功

以下は10月18日時点の履歴。内部配信・資格情報・WIFの最新状態は次の10月19日の節を参照する。

- 上記の生成失敗への修正を [PR #30](https://github.com/yakitama5/mars-terraforming/pull/30) でdevelopへ、
  [PR #31](https://github.com/yakitama5/mars-terraforming/pull/31) でmainへ通常マージした。
  両PRでFlutter/WebとAndroid/iOSのCIが成功。Androidでは破棄可能なCI専用鍵による実release AAB生成、
  `IntegrationTestPlugin` 除外、lock不変も確認した。最新mainは `f2ddfb2`。
- 同じmainの[bootstrap run `39133132502`](https://github.com/yakitama5/mars-terraforming/actions/runs/39133132502)が成功。
  初回用build 1の署名済みAABをArtifact `android-first-upload-39133132502-1`
  （ID `12139256098`、保存期限2026-10-21 22:54 JST）へ保存した。
  Playへのアップロードと内部配信はまだ行っていない。AAB生成をストア配信成功として扱わない。
- `ios-testflight` Environmentの非秘密Variablesに確定ID `io.github.yakitama5.marsterraforming`、
  `IOS_TEAM_ID=S935X7WSH2`、`ASC_ISSUER_ID=96cae473-4d91-42a7-8a9e-08105f4c6c2a` を設定済み。
  配布署名・APIキーの秘密情報とprovisioning profileは未設定。
  `MOBILE_ANDROID_ENABLED` / `MOBILE_IOS_ENABLED` は引き続き両方 `false`。
- 新たな承認はまだなく、Apple資格情報の発行・GitHub保存、Google Cloudの請求先選択、
  内部テスター指定は保留を維持する。ASCアプリレコード・署名済みIPA・ストア経由インストールも未検証。
  詳細とCIリンクは [モバイル内部配信](mobile-cd.md) を参照。
- 初回AABをローカルへ取得し、Dear Mars / `0.1.0 (1)` / 確定IDの一致、bundletool validate、
  jarsigner検証、保存済みupload鍵の証明書一致を確認済み。Playへのアップロードは未実施。
  Macがロックされ、UIは操作できないためユーザーへ解除を依頼。解除後もVivaldiのCodex内だけで続行する。

## 2026-10-19: Play自動内部配信の成功とiOS資格情報の準備完了

以下は10月19日時点の履歴。iOSの契約制限と登録・配信の最新状態は末尾の10月20日の節を参照する。

- ユーザーが内部テスターを本人だけに指定した。Androidは既存の「自分」リスト
  （本人1名）、iOSはASCにログイン中の本人とする。Macのロック解除も確認した。
  ブラウザ操作は引き続きVivaldiのCodexワークスペース内だけに限定する。
- 初回AABのアップロードと内部テスト公開をユーザーが承認。PlayがAABを受理し、
  06:20 JSTに本人リストだけを保存して公開した。build `1 (0.1.0)` の「有効」
  「内部テスターに公開」と[参加リンク](https://play.google.com/apps/internaltest/4701193900129105222)の有効化を確認。
  未審査の一時名・ID（unreviewed）が表示される。06:20 JST時点では自動CDも未検証だったが、
  後続のbuild `301` で成功を確認した。実機インストールは未実施。
- ユーザーが新規Apple Distribution証明書、App Store profile、P12の作成とGitHub Secrets保存を承認し、
  作成・保存・検証が完了。証明書 `YM5LN6CXF7` は2027-10-19期限。
  profile `Dear Mars CD App Store` のportal IDは `YK3C2NR242`、
  UUIDは `3220551a-9a94-411b-afe4-3e514224cb1f`。
  `IOS_DISTRIBUTION_P12_BASE64` / `IOS_DISTRIBUTION_P12_PASSWORD` /
  `IOS_PROVISION_PROFILE_BASE64` が設定済み。
- ASCチームAPIキー `Dear Mars CD` も、App Manager・全アプリ範囲・有効期限なしとGitHub保存を承認済み。
  P-256秘密鍵の形式を検証し、`ASC_PRIVATE_KEY_BASE64` Secretと
  `ASC_KEY_ID=J4ACAMS57J` Variableの保存を確認した。既存のID・Team ID・Issuer IDと合わせ、
  iOSの資格情報は揃った。秘密値や鍵ファイルは記録・Gitに含めない。
- 06:17 JSTの再読込でも、DPLAの10月14日版は10月18日受諾済みの一方、ASCの無料アプリ契約は
  「新規契約が利用可能」で、新規アプリ作成が契約更新案内で停止した。
  ASCアプリレコード・TestFlight内部グループは未作成。署名IPAとiOS実配信も未実施。
  Apple Developer Supportへ契約状態の確認を求める具体的本文を提示した後、ユーザーが
  「自分で問い合わせる」と指定した。本人の問い合わせと契約解消を待ち、こちらは未送信・代理送信しない。
  対象Bundle IDに限定したASC APIもHTTP 403 / `FORBIDDEN.REQUIRED_AGREEMENTS_MISSING_OR_EXPIRED`。
  契約による制限と確認できたが、当該アプリの有無と契約解消後のAPI権限は未確認。
  iOS確定資材は保護保管先 `/Users/yakuran/.config/mars-terraforming/mobile-cd/ios/` にも保存し、
  dir 0700 / file 0600と全ファイルのハッシュ一致を確認。秘密値は文書・Gitへ含めない。
- Google Cloudの請求先は **紐付けない** とユーザーが明示。請求先なしproject作成を実証する方針に更新し、
  過去の請求先選択待ちは取り下げる。既存の別アカウントのCLI設定は使わず、
  `/private/tmp/dear-mars-gcloud` に隔離した。Cloud SDKへのCloud全体の新規OAuth権限は一度
  自動承認審査で停止した後、ユーザーが具体的に明示許可し、UIで許可した。
  Play所有者本人のCLI認証が終了0で完了している。
  専用project `dear-mars-cd`（表示名 `Dear Mars CD`、number `36882274353`）を作成し、
  実queryで `billingAccountName` が空、`billingEnabled=false` を確認した。
  既存CLI設定・既存project・既存の請求先は変更していない。
- 専用projectのIAM / Cloud Resource Manager / IAM Credentials / STS / Android Publisherの5 APIを有効化。
  SA `dear-mars-play@dear-mars-cd.iam.gserviceaccount.com`、pool / provider `github` を作成した。
  `google.subject=assertion.sub` とし、repository ID `1381473822` / owner ID `14286444` /
  main / subject末尾 `:environment:android-internal` に制限する。
  SAのWorkload Identity Userだけを当該repository IDのprincipalSetへ付与し、
  Owner / Editor / Token Creatorは付けず、JSONキーも作成していない。
  GitHub `android-internal` にproviderとSAのVariablesを設定済み。
  ユーザーが当該SAへのDear Marsだけの閲覧・テストリリースの2権限を期限なしで付与することを
  明示許可し、付与済み。SAの期限なし・対象アプリ1件Dear Marsを確認した。
  UIは従属するアプリ品質情報の閲覧も選択済み・変更不可で計3件と表示するが、手動選択は2権限。
- `MOBILE_ANDROID_ENABLED=true` に設定し、`MOBILE_IOS_ENABLED=false` は維持する。
  2026-10-19 07:28 JSTに最新main `f2ddfb2` からAndroidだけの
  [初回CD検証run `39172360969`](https://github.com/yakitama5/mars-terraforming/actions/runs/39172360969)を手動起動し、成功した。
  実WIF認証、build `301 (0.1.0)` の生成とfastlane内部配信、internalトラックの
  versionCode `301` / status `completed` の再確認、配信記録Artifact保存と署名材料・WIFのcleanupまで成功。
  完了後にPlay Consoleを再読込し、「有効」「最新リリース 0.1.0」「内部テスターに公開」、
  リリース日時2026-10-19 07:36 JST、概要のversionCode `301` を確認した。
  Consoleで手動公開したbuild `1 (0.1.0)` に続き、請求先なしでAndroid自動CDの実配信まで実証した。
  実機インストール・起動は未実施。次は本人のAndroid実機で確認し、iOSは本人のApple問い合わせと
  契約gateの解消後にASCアプリレコード・内部グループ・TestFlight配信へ進む。
  今回の文書更新は差分検査だけで、ローカルビルドは再実行していない。
  詳細と残る検証は [モバイル内部配信](mobile-cd.md) を参照。
- 同日08時台、ユーザーが「テスト参加できるがインストール画面へ進めない」と報告。
  VivaldiのCodex内でも本人の参加済み状態からダウンロード先の `Not Found` を再現した。
  Consoleの内部公開と本人1名の保存済みリストは再確認済み。
  Google公式は初回公開・更新の反映に数時間かかる場合があると案内しており、反映待ちを候補にする。
  原因確定やインストール成功とは扱わず、同一アカウントのAndroid端末での再確認を残す。
  設定変更・再配信は行っていない。
- 同日、その後ユーザーからAndroidの「インストールできた」と報告を得た。
  08時台のダウンロード不可は過去時点の症状とし、インストール成功をユーザー報告として記録する。
  端末機種・実際のビルド番号・起動動作・性能は未報告で、検証済みとは扱わない。
- ユーザーの依頼でiOSの契約状態を同日09:55〜09:56 JSTに再確認。
  Developer portalの再読込では同じTeamのDPLAに10月18日同意済みと表示されるが、
  ASCの再読込後の新規アプリ作成は引き続き「契約の更新」で停止した。
  当該Bundle ID限定のAPI GETもHTTP 403 / `FORBIDDEN.REQUIRED_AGREEMENTS_MISSING_OR_EXPIRED`。
  制限解消には至っておらず、本人のApple問い合わせ方針とiOS配信無効を維持する。
  今回は画面・APIの読取と記録の差分検査だけで、新規契約受諾・アプリ作成・配信は行っていない。
- ユーザーの依頼でSNSを調べ、直近のRedditに同意済みDPLAとASCの表示が食い違う複数の本人報告を確認した。
  Apple Developer Forumsには翌日表示が変わった過去例もあるが、24時間後も続いた例もある。
  同期遅延・不整合を候補にし、公式の原因確定・反映期限とは区別する。出典は [モバイル内部配信](mobile-cd.md)。

## 2026-10-20: iOSの作成制限解消と初回内部配信

- 当該Bundle IDだけに限定したASC API GETがHTTP 200 / アプリ0件となり、
  UIから新規アプリを登録できた。ASC app ID `6824716143`、iOS / Dear Mars / 主言語 `ja`、
  Bundle ID `io.github.yakitama5.marsterraforming`、SKU `dear-mars-ios`。
  「アクセス制限あり」を選び、対象として本人1名を指定した。Admin等の既存権限は維持される。
  DPLA警告は消え、Paid Applications Schedule更新バナーは残るが、
  今回新たな契約同意は行っていない。本人のApple問い合わせ方針は維持し、こちらからは送信していない。
- TestFlight内部グループ `Internal`（ID `31a450e9-8d74-481f-b47f-ff3f8d40e51f`）を作成し、
  本人1名の保存をUIで確認した。全Xcodeビルドの自動配信はoffとし、CD laneで明示的に配信する。
  `IOS_TESTFLIGHT_GROUP=Internal` を設定し、`MOBILE_IOS_ENABLED=true` の保存・照合が完了。
  Androidもtrueを維持し、両OSの配信を有効にした。
- main `f2ddfb2` からiOSだけの
  [初回CD検証run `39346520536`](https://github.com/yakitama5/mars-terraforming/actions/runs/39346520536)を起動。
  署名済みIPAの生成・アップロード・Appleの処理・本人向け内部配信が成功した。
  独立API確認でも0.1.0 (4.1) は `VALID` / 非期限切れ / `IN_BETA_TESTING` で指定グループへの双方向所属あり。
  配信後の状態を独自確認が許可していなかったため、runは最終failure、配信記録Artifactは0件となった。
  keychainと署名材料の削除は成功。完了判定と配信記録保存は、以下の修正と新番号の自動CDで検証した。
- Androidは自動CD成功とユーザーからのインストール成功報告を維持する。
  10月19日08時台のNot Foundは過去の症状で、後の成功報告と区別する。
  機種・実際のビルド番号・起動動作・性能は未報告で、確認済みとはしない。
- iOS実機のインストール・起動・性能は未検証。Apple側の配信成功と端末での動作確認を区別する。
- 完了判定を修正し、固定gemのRuby回帰8件40 assertions、既存Flutter 434件、実Apple APIでの4.1読取検証が成功。
  [PR #32](https://github.com/yakitama5/mars-terraforming/pull/32) と
  [PR #33](https://github.com/yakitama5/mars-terraforming/pull/33) の全チェック成功後、develop→mainへ反映した。
  採用Ruby 3.4.11、Android release AAB、iOS Simulator/privacy/IDもCIで成功した。
  main `483ae05` へのpushで[自動CD run `39351107146`](https://github.com/yakitama5/mars-terraforming/actions/runs/39351107146)が起動し、
  Android501 / iOS5.1の配信確認・配信記録・後片付けまで全4jobが成功した。既存4.1は重複アップロードしていない。
- iOS5.1はApple APIの独立読取でも `0.1.0 (5.1)` / `VALID` / `IN_BETA_TESTING` /
  `expired=false` / 指定Internalグループ所属trueを確認。本人1名への内部配信まで完了した。
  両OSの配信記録JSONを取得し、確定ID・main全SHA `483ae057d63fd01bcb7f19361f8263bc35798142`・
  run `39351107146`・各build・配信先・UTC確認日時を照合。最新mainも同じSHAだった。
  ArtifactはAndroid `12232649374`、iOS `12233567212` で14日保存。
  署名材料・iOS keychain・Android WIFの後片付けも成功した。
  次は本人のiPhoneでTestFlightからのインストール・起動確認。iOS実機性能や長時間動作は未検証。
  最終記録は差分検査のみで、文書更新による配信の再実行は行っていない。
- 続いてユーザーが、紛失防止のため署名等のキー情報を指定Google Driveへ保存するよう依頼。
  Dear Marsフォルダと保存後の3ファイルが所有者のみであることを確認し、Android 2点・iOS 8点を含むZIP、
  復旧手順、外部チェックサムを保存した。パスワードでの読取・署名資材の対応、原本とのコピー一致、
  Drive読戻しZIPのSHA-256・CRC・内部全項目を検証。既存ローカル資材も保持する。
  私的なDrive URLとファイルIDはGitへ入れず、保護保管先の `drive-backup-2026-10-20.json` に控えた。
  GitHubログインやGoogle CLI全体のOAuth資格情報は対象に含めない。アプリやストア設定は変更せず、差分検査のみ実施した。

## 2026-10-20: 研究を都市開発からつなげる仕組みの相談

以下は最初の壁打ちの履歴。採用回答は次の「4分野と共通研究ポイントを採用」を優先する。

- ユーザーは現状の研究ツリーを複雑と評価。添付図のように、共通の入口から大分類ごとの幹が伸び、
  各分野で枝分かれする構成を希望した。「バイオテクノロジー／メカニクス／エネルギー」は候補名で、
  分類数・名称の確定ではない。現実の宇宙開発・火星移住の論文を踏まえて検討する。
- 施設へ研究者を配置して研究ポイントを生み、貯めたポイントをツリーへ配分して技術を解放する案を希望。
  解放に確率を入れる可能性にも関心があるが、採用するとは決めていない。
- **今回は実装より壁打ちを優先するという明示指示。** 既存の研究・人員・進行・保存の仕様は変更しない。
  過去の研究予約や実証段階の推奨案を、今回の相談を制約する完成仕様として扱わない。
- 調査を踏まえた提案は「生命・生態／機械・制御／資源・材料／エネルギー」の4分野、
  共通研究ポイント1種類、基本技術の解放保証と確率的な早期発見。いずれも提案で、ユーザー採用前。
  惑星環境は複数分野を組み合わせる開発目標として置く案も比較する。
- 一次資料、現実の実証と構想の区別、残る判断、実施・未実施の検証は
  [研究ツリーの相談記録](decisions.md#2026-10-20-研究ツリーと研究ポイントの壁打ち未採用案)を参照。
- 回答再開時も相談の段階を維持。通常研究の時間をポイント蓄積で表し、資金を施設と研究運営へ
  集約する案を補足した。ポイント消費後の一律の追加待機は避け、実証は大きな応用へ絞る提案。
  分類・共通ポイント・施設の専門性・確率の方式について、ユーザーの採用判断はまだ得ていない。

## 2026-10-20: 4分野と共通研究ポイントを採用し、研究候補を拡張

- 続くユーザー回答で「生命・生態／機械・制御／資源・材料／エネルギー」の4分野という
  意味の区分を採用。表示名は漢字だと仰々しいためカタカナを希望。具体的なカタカナ名は提案段階。
- 研究は共通1種類の研究ポイントを使う方針を採用。施設によってポイントの産出が異なり、
  資金を稼ぐ都市か研究を進める都市か、人材・外交値等も含めて配分を考える遊びを重視する。
  前回の「施設の専門性は必要ポイント軽減で表す」だけに固定しない。
- 必要ポイントで必ず技術を解放する方式を採用。早期発見の確率演出の有無・頻度は未確定で、
  研究失敗によるポイント消失や必須技術の抽選は採用しない。施策実行時の事故とは区別する。
- クリアまでに全研究を解放する必要はなく、多めの候補と複数経路を用意したい。
  火星研究・宇宙開発・月面探査の論文を幅広く調べ、大分類の中の枝と技術を精緻化する依頼。
  今回も実装より企画の検討を継続し、個別技術・前提・数値・カタカナ名を自動的に採用済みとはしない。
- [研究ツリー拡張案](research-tree-catalog.md)へ4分野・24枝・96候補と12の横断計画を整理。
  表示名の提案は「バイオ／メカニクス／マテリアル／エネルギー」。各枝は比較用に4候補ずつで、
  本数を固定せず、使い道の薄い分割は統合する。これらの個別案はユーザーの採用前。
- [出典台帳](research-literature.md)へ45件の一次論文・NASA技術資料等を記録。
  本文該当箇所と要旨確認を区別し、火星・月・ISS・地上類似環境の実証を混同しない。
  地球直送、バイオ循環、無人工業、月面補給の経路例は設計案で、全球EDの達成保証ではない。
- 今回は文書の候補数・ID・参照と空白のみを検査。実装・保存・数値試走・iOS検証・
  `bash tools/check.sh`・コミット・pushは行っていない。次は枝の粒度と一つの居住経路を絞る。

## 2026-10-20: 技術で解放する都市施設・ロケット等の精査

- ユーザーは研究ツリー案を「いいね」と評価。研究で都市施設やロケット等が解放される仕組みを確認し、
  各技術の解放内容とバランスを精査するよう依頼した。**実装はまだ進めないという指示を維持する。**
- [解放先とバランスの案](research-unlocks.md)に、元の96候補すべての施設・機体・設備・製法・運用と、
  研究前提案・選ぶ理由・負担・代替を整理した。研究で設計等を得て、建設・製造・稼働へ別途投資する。
  研究完了だけで設備・人員・収益は発生しない。
- 輸送の不足を補う候補としてM25地球打上げ機の再使用、M26大型貨物の輸送・着陸、
  M27有人惑星間輸送を提案し、現在の候補表は4分野・24枝・99件へ。出典は48件。
  追加3資料はNASA NTRSの著者要旨を確認した範囲。全添付本文・最新機体仕様の精査とは区別する。
- 基礎RPと収入の入口、輸入推進剤で始める月面シャトル、少量輸送向け小型機を残す。
  大型化・再使用・現地生産をどこでも有利にせず、資金・人員・土地・能力・稼働期間で比較する。
  施設を生産向けか実験向けに使う配分を設け、共通RPは全分野に使える方針を維持する。
- 発電所を構成部品ごとに必須研究へ分けすぎないよう、E05・E06の一式研究への統合を推奨。
  B17の独立性とM26の粒度も再評価する。99候補・統合・追加をすべて採用済みとは扱わない。
- 実施は解放先の机上レビュー、研究前提案の参照・件数・循環、資料ID・文書リンク・空白の検査。
  数値バランス・完全な設備依存・クリア可能性は未検証。アプリ実装・保存変更・ゲームテスト・
  iOS検証・bash tools/check.sh・コミット・pushは行っていない。
- 次は研究一件の粒度と、一つの居住経路のRP・資金・人員・用地・輸送の試算を比較する。
  全球判定・復元・周回継承・収益化の未決定ルールは今回確定しない。

## 2026-10-20: 研究ツリーの実装・main反映・内部配信を依頼

- ユーザーは続いて実装を明示許可した。前節の「まだ実装しない」を更新する。
  他の作業が動いているため、ローカル資産の最新化と未コミット変更の保全を求めた。
  時間をかけた検証、細かなコミット、mainまでの反映を依頼し、CD後に本人が内部テストで確認する。
- 見た目は4分類それぞれの背景・分類画像・技術カードを変更する。
  未発見の全容・分岐位置は先に見せず、解放と枝が育つ様子をリッチなアニメーションで示す。
- 元の作業場所の未コミット文書と別作業を保持し、独立した作業コピーを作成。
  GitHubのmain 483ae05と比較し、同じコード内容と最新配信修正を確認して取り込んだ。
- 共通RP、4分野98研究（99追跡候補のE06をE05へ統合）、都市別の技術設備・機体の導入と稼働、
  研究者と工業員の配分、段階発見、分類画像・有限アニメーションを実装。
  保存はschema2/content district-7、旧19IDと支払済み工程を維持する。
- 通常の旧世界へ遡及RPは付けず、旧版の初回案内で未着手の最初の研究だけ一度予算を引き継ぐ。
  月専用技術は地上実証として扱い、月面補給網・全球環境が完成した表示は行わない。
- 純Dartで98研究・導入・保存再読込と100seed時間分割の検証に成功。
  GitHub CIで全499テスト・静的解析・Web release・15枚の実画面生成が成功。
  Android APK/一時鍵release AAB、iOS Simulator/privacy/識別子の検証も成功。
  ローカルFlutter runnerはOSのlocalhost bind制約でロード前に停止し、正式な全体検証はCIで行った。
- 元の作業場所のコード・画像を同期し、別作業の未コミット文書と生成画像を保持する。
  Git管理領域は書込制限のため元ブランチを保全し、独立した作業コピーでコミット・GitHub反映を行う。
  詳細・仮値・実施/未実施検証は[実装記録](research-implementation.md)、
  developの目視・main反映・最終の実配信結果は[PR #34の完了記録](https://github.com/yakitama5/mars-terraforming/pull/34)を参照。

## 2026-10-20: 研究ツリー設計相談を別チャットから引き継ぎ

- ユーザーが「研究ツリー設計相談」の応答停止を報告し、内容を引き継いで進めるよう依頼した。
  同チャットの最後の実装・細かなコミット・main反映・内部テスト依頼を引き継ぐ。
- 履歴とGitHubを照合すると、実装はPR #34→develop、PR #35→mainへ反映済みだった。
  最新mainは `45060aec43b919233df40a4e16caf174c41adc71`。
- 最終CIで499テスト等が成功し、Pagesの公開SHAもmain/developの現在HEADと一致。
  [自動CD run 39371157614](https://github.com/yakitama5/mars-terraforming/actions/runs/39371157614)は全4job成功。
  Android **601**、iOS **6.1**の配信記録のアプリID・main全SHA・run・buildを照合した。
  両OSとも内部配信・記録保存・後片付けまで完了しており、再配信は不要。
- mainのソース475ファイルとローカルを比較し、コード・画像を含む474ファイルが一致。
  別作業の追記があるdocs/mobile-cd.mdだけ相違し、既存の変更とブランチを保持した。
- 4分類・共通RP・発見範囲だけの表示・有限アニメーション・都市への有料導入・旧セーブ保持を
  実装と対応テストから再確認。今回の静的監査では重大な実装漏れは見つからなかった。
- 公開developを独立Chrome contextで操作し、初回案内・4分類・RP解放・枝成長・設備導入表示・
  再読込保持が成功。1280×720と884×402の実画面を保存し、ブラウザも正常終了した。
  CI画像の一部フォントと初回背景には検証環境の制約があったが、公開製品画面では正常だった。
  設備の導入実行とオフライン再開は今回の追加検証に含めない。
- 実機での今回版の操作・性能と、通常時間の長期バランスは未検証。
  最終の検証・制約・次の評価は[実装記録](research-implementation.md)へ残す。
- 完了結果をPR #34と#35の本文へ反映し、ローカル文書・実画面も補完した。
  製品コードの追加変更・再ビルド・再配信・mainの再pushは行わず、記録の差分とリンクを検査した。

## 2026-10-20: 小さい横画面の研究UIを修正

- ユーザーが、研究詳細の「必要な研究ポイント」等のラベルが単語の途中で折り返すと指摘。
  Pixel 8a程度の端末まで、一行で読める見出しと幅配分にする。
- 科学メモ・出典はゲーム画面から外し、代わりに全研究の末尾へポエムを常時表示するよう指定。
  出典の権利判断を確定した扱いにはせず、開発用の調査記録とライセンス表記は保持する。
- 研究者・工業員は使用中／部門総数をN/Nで表示し、ヘッダーへ共通RPを追加する。
- 研究ツリーは初期に右ペインを出さず、技術を選んだときだけ開く。閉じる操作と分類切替で全幅へ戻る。
  ガイド・通知など技術を明示した導線では、その技術の詳細を直接開ける。
- 都市の施設選択・見積もりの色を研究4分類と揃える。住宅は中立色、警告・利点・損失の意味色は維持する。
- 実装と実施・未実施検証は[研究UIの小画面対応](research-mobile-ui.md)へ記録する。
- 全512テストと静的解析、Web releaseが成功。873×393の独立Chromeで実操作・表示を目視し、
  詳細の開閉、RP・人員の一行表示、ポエム全文、施設配色、ドラッグ、保存再開を確認した。
  自動全体表示で小さくなりすぎたカードは、入口へ0.85倍以上で寄る形へ修正した。
- iPhone 17 Pro / iOS26.1 Simulatorも、新研究UIから居住・人員・提携・保存再開まで全断言成功。
  画像回収を今回の2枚へ絞る指定でdriverも終了0。実機性能と長期バランスは引き続き未検証。
- [PR #36](https://github.com/yakitama5/mars-terraforming/pull/36)→develop、
  [PR #37](https://github.com/yakitama5/mars-terraforming/pull/37)→mainの全チェックと反映が完了。
  main `02393fc0f0b17cb47c0af1d20bde0dba6a20f924` の全体CIとPages公開も成功した。
- 自動内部配信run `39397506671` は全4job成功し、Android **701**・iOS **7.1**を配信済み。
  記録のID・全SHA・run・build・配信先を二重照合し、署名資材とWIFの後片付けまで確認した。
  完了記録は[研究UIの小画面対応](research-mobile-ui.md)と両PR本文へ残し、記録だけのmain再pushは行わない。

## 2026-10-20: 研究ツリーを横へ深まる木に変更

- ユーザーは現在のツリーを「見にくい」と評価し、同深さを縦に詰める表示を更新するよう依頼。
  基礎→初級1/初級2→それぞれの中級という例のように、左から右へ研究が深まる方向を採用する。
- 兄弟は子孫も含めた帯を持ち、隣の枝と詰めずに余白を確保する。親は子群の中央へ置き、幹から分岐させる。
  発見した範囲だけを配置・囲み、未発見の枝用の空枠は設けない。
- 実際の前提のうち最も深い親を主枝とし、追加前提は細い破線で残す。
  表示上の幹から接続する独立研究へ、新しい前提やRP費用を追加した扱いにはしない。
- 新しい枝の自動表示でも0.85倍以上を保ち、大きい範囲は新しい子研究へ寄る。
  全体表示ボタンは明示操作として全発見範囲まで縮小できる。
- 実装・検証・制約と次の本人評価は[横へ深まる研究ツリー](research-horizontal-tree.md)へ記録する。
- 全520テストと静的解析・Web releaseが成功。873×393/1280×800で3列の成長済み研究を実操作し、
  右へのドラッグ、分類の入口復帰、閉じた後の枝の位置保持、未知研究の秘匿と保存再開を確認した。
  iOS Simulatorも最終版の通し試験・画像回収・driverが終了0。実機性能は未検証。
- [PR #38](https://github.com/yakitama5/mars-terraforming/pull/38)→develop、
  [PR #39](https://github.com/yakitama5/mars-terraforming/pull/39)→mainの反映と全チェックが完了。
  main `03ae7ad7853b2e080a0d679ef14699c78d37d35b` の全体CI・Pagesも成功した。
- 内部配信run `39406116937` は全4job成功し、Android **801**・iOS **8.1**を配信済み。
  両記録のID・全SHA・run・build・配信先と、署名資材/WIFの後片付けを二重照合した。
  最終記録は[横へ深まる研究ツリー](research-horizontal-tree.md)と両PR本文へ残し、記録だけのmain再pushは行わない。

## 2026-10-20: 新しい研究は解放元より深い子へ

- 横へ育つ木は本人から「いい感じ！」と評価された。配置の基準として維持する。
  ただし、解放した研究と同じ階層へ新規研究が現れる点は見直す。
  新候補が常に子の階層へ現れ、どんどん深める感触を優先する。
- 研究件数で別の入口を増やす過去の仮案を撤去し、初期4入口以外の33入口を
  関連研究からの着想へ変更する。発見、深さ、接続線、成長カメラを同じ親接続にそろえる。
  実前提・RP費用・設備費・時間と報酬の数値は維持する。
- content district-8では既知候補を保存し、旧セーブの未購入候補も引き継ぐ。
  支払い済み予約、人員、提携、設備、RPを保持する。詳細と最終検証は
  [必ず子へ深まる研究](research-discovery-depth.md)へ記録する。
- 全539テスト・静的解析・Web releaseが成功。873×393/1280×800で未解放から
  B01→B05を実操作し、各候補が右の子へ現れることと保存再開を確認した。
  iOS Simulatorの通し試験・画像2枚・driverも終了0。初回Sceneの4.3秒の停止警告が残り、実機性能は未検証。
- [PR #40](https://github.com/yakitama5/mars-terraforming/pull/40)→develop、
  [PR #41](https://github.com/yakitama5/mars-terraforming/pull/41)→mainの反映と全チェックが完了。
  main `e3e412e157e48544f3e36bb5e9447a6434f0dc9b` の全体CI・Pagesも成功した。
- 内部配信run `39412763289`は全4job成功。Android **901**・iOS **9.1**を配信済みで、
  記録のID・全SHA・run・build・配信先と署名/WIF後片付けを二重照合した。
  元の作業場所の別作業とGit状態を保持。完了記録だけの追加main pushは行わない。

## 2026-10-21: 今回の研究ツリー改善を完了

- ユーザーが「OK、一旦これで完了としよう」と判断した。
  横へ深まる配置と、解放元の子階層へ新候補が現れる発見順を、今回の改善の区切りとする。
- 完了時点は上記のmain反映・Android901／iOS9.1配信済みの版。
  今回は判断の記録のみを追記し、検証の再実行・追加配信は行わない。

## 2026-10-21: 地球から月、火星へ段階的に開発

- ユーザーが、新規ゲームでは地球だけを表示し、ロケット打ち上げ後に月・火星を解放するよう依頼した。
  月面開発と月面打ち上げ基地、宇宙エレベーターなどへの投資で打ち上げ費用を削減する要素を追加する。
  従来の月面任意ルート案より今回の指示を優先する。
- 初打ち上げ→月面補給→月面基地・打ち上げ基地→火星探査→火星輸送・居住へ進める。
  月は灰色の球体と乾いた箱庭、4種類の地区を持つ。地球の宇宙エレベーターは任意の大型投資とする。
- schema 2 / content district-9へ移行。旧世界の火星進捗・予約・支払済み工程と既知研究を保持し、
  月設備や報酬を遡及で無償付与しない。既存月技術の地上実証は互換性のため維持する。
- 仮値・進め方・検証・制約・次の本人評価は[天体の段階開発](space-progression.md)を参照する。
  全球判定・復元・周回・収益化の未決定事項は今回も確定しない。
- 指定の全体チェック・静的解析・564テスト、月を経由する加速試走、iOS Simulatorの通し試験が成功。
  月/エレベーターの実画面、割引、予約、居住、人員・提携、保存再開を確認した。
  初回60分の通常経路は居住51.52分、最大判断間隔4.97分。実時間の試遊・実機性能は未検証。
  ローカル実装完了時点では、既存の未コミット変更を保持し、コミット・push・追加配信は未実施だった。
- 続いてユーザーが今回分のコミット→main反映→内部テスト配信までを明示依頼した。
  最新developの専用worktreeへ今回分だけを取り込み、元のブランチと別作業を保持する。
  PRの全チェックと両OSの実配信記録まで確認して完了とする。
- 機能 `c9ac0e6` と検証記録 `6b206b3` を、
  [PR #42](https://github.com/yakitama5/mars-terraforming/pull/42)→develop、
  [PR #43](https://github.com/yakitama5/mars-terraforming/pull/43)→mainへ反映した。
  main `ec34d1f5bfbd6b4bdcd5b72f5b4fcbbcad1f7f0b`。両PRの全チェック・mainの全体CIが成功。
  内部配信run `39560351261` は全4job成功。Android **1001**・iOS **10.1**を配信済み。
  両記録のID・main全SHA・run・build・配信先・日時とartifactのSHA-256が一致し、
  Google Playのcompleted、TestFlightのVALID/IN_BETA_TESTINGと内部グループ所属を二重照合した。
  署名資材・一時keychain/profile・WIFの後片付けまで成功した。
- Pages run `39560351272` も成功し、公開main/develop両SHA・runが一致。
  元の作業場所の別作業とGit状態は保持。完了記録は本書・[天体の段階開発](space-progression.md)・両PR本文へ残し、
  記録だけのmain再pushによる追加配信は行わない。実機性能と長期の通常時間試遊は引き続き未検証。

## 2026-10-21: 都市施設は研究解放後に見せる

- ユーザーは宇宙エレベーターなど未解放施設が全件見える現状を「味気ない」と評価した。
  技術ツリーで解放すると都市開発の候補へ現れる流れを採用する。
- 発見済み研究や研究予約では表示しない。新設に必要な研究をすべて解放してから表示し、
  資金・土地・居住方式などの建設条件とは分ける。研究不要の初期住宅・発電は残す。
  既設施設・建設予約の地図上の確認は保持し、研究・費用・保存のルールは変えない。
- 実装・検証・配信記録は[研究と施設の段階表示](facility-research-unlocks.md)へ残す。
- 全578テスト・整形・静的解析とiPhone 17 Pro Max / iOS26.1の通し試験が成功。
  研究前後の実画面、既設/予約の確認、月面開発・居住・保存再開を確認した。
  iOSハーネスは保存完了を待って次へ進むよう安定化。実機性能と長期試遊は引き続き未検証。
  前回の内部テスト版への修正として、専用worktreeからmain反映と両OS配信まで進める。
- 続いてユーザーが「そのまま進めて、AndroidとiOSの内部テスト配信が完了したら教えて」と明示指定した。
  [PR #44](https://github.com/yakitama5/mars-terraforming/pull/44)→develop、
  [PR #45](https://github.com/yakitama5/mars-terraforming/pull/45)→mainの全チェックと反映が完了。
  main `3e78475172eb41f73cca43b97cd8f432450f04ec`、内部配信run `39569503157`は全4job成功。
  Android **1101**・iOS **11.1**を配信済み。両記録のID・main全SHA・run・build・配信先・日時と
  artifactのSHA-256が一致し、Google Playのcompleted、TestFlightのVALID/IN_BETA_TESTINGと内部グループ所属を確認した。
  署名資材・一時keychain/profile・WIFの後片付けまで成功。
- main全体CIとPages run `39569503227`も成功し、公開main/develop両SHA・runが一致した。
  完了記録は本書・[研究と施設の段階表示](facility-research-unlocks.md)・両PR本文へ残す。
  元のブランチと別作業の未コミット変更を保持し、記録だけのmain再pushによる追加配信は行わない。

## 2026-10-21: 研究施設を地図に建てる拡張を企画

- 内部テスト後、地図に建てられる施設数をユーザーが確認した。
  現状は地球6・月4・火星4の14地区。98研究の応用先は別の導入一覧で、98種類の地図建物ではない。
- 続いてユーザーは、研究で解放した施設も地図へ建て、能力補正だけでなく見た目・役割を変えたいと依頼した。
  Civilizationのような多様な建物と効果を求め、都市開発→技術研究→次の惑星という軸を重視する。
  今後も新施設・新効果を追加しやすい仕組みを望んでいる。
- 今回は「まず拡張案」であり、実装依頼とは扱わない。
  [研究から街が変わる施設拡張案](city-building-expansion-proposal.md)に、建物・改修・機体・運用の接続、
  土地の使い方、32候補と優先12系統、供給・電源・整備・研究の役割、段階導入を整理した。
  区画内2棟併設や個別施設・供給モデルは提案で、ユーザー承認済みの仕様ではない。
- 現在の天体解放順、研究完了後だけの施設表示、共通RP、箱庭の見た目を引き継ぐ。
  全球ED・復元・周回・収益化は確定しない。
- 文書の件数・研究ID・リンク・差分とアプリ関連ファイルの非変更を確認。
  アプリ変更・数値試走・画面試作・ゲームテスト・両OS検証・コミット・push・追加配信は行っていない。
  次は区画方式・優先施設の採否から、最小構成の数値比較と旧設備の移行対応へ進める。

## Scene 4 人物の MPFB 化（実装済み・静止画確認待ち）

- 指示: Civ6 OP 水準を目指し、人物を MPFB + CC0 の GN ヘア、ベスト、ネクタイ、手指で作り直す。動画はまだ出さない。
- 実装済み: `s04_character.py`（人物・髪・ベスト・ネクタイ・IK ポーズ）、`mpfb_env.py`、`bootstrap_mpfb.sh`、`S04_CHARACTER=mpfb|tripo`。
- 最新確認画像: `.previs_colab_dist/qa_mpfb_v3/`（Colab セッション `dear-mars-s04-stills` は維持）。
- 未解決: 髪が短めでアンダーカット気味、こめかみ前の鬚様の束が荒い、ベストの袖ぐり縁が不揃い、顔が若い、白髪が弱い。

## Scene 4 Tripo v3.5 Pass 2（qa_tripo_v35_2 / _3）
- Opus `FAIL` の処方箋を実装: 肌（RANDOM_WALK_SKIN・毛穴/シワ bump 連鎖・ピーチ色抑制）、目（暗いヘーゼル〜スモーキーグレーブルー虹彩・
  #BFB3AA 強膜・3Dまつ毛・涙液メニスカス、F14 は穏やかに伏せた眼差し）、髪（5万本・クランプ・根元0.58→毛先0.18）、
  前腕/手の甲のうぶ毛（Curves）、マホガニー/真鍮、キアロスクーロ照明、夜海（月光 Sun 0.40°）。人物は Tripo v3.5 のまま（MPFB2 不使用）。
- 制約: Ocean Modifier の `wind_velocity` / `wave_alignment` / `wave_scale_min` は Blender 上でアニメ不可、`spatial_size` / `resolution` は
  Scene 3 と位相が飛ぶため、Scene 3 値（15.0 / 0.55 / 0.02 / 95 / 12）を維持。`wave_scale` `choppiness` はキー補間で移行。
- 実測: 右手首 R_bend 14.6° 以下、F17→F18 マッチカット 0.0px、BP seam SSIM 0.9810。動画は未レンダリング。
- 未解決: 夜海の細かな銀色横線はまだ弱い（月光の道1本が中心）、CU5 の目は白目がやや多い、頭頂の銀髪が白く斑に出る。

# 2026-12-11: Web自動デプロイ停止

ユーザーの依頼により、GitHub Pagesの自動デプロイを停止する。developのPages
ワークフローはpush起動を外して手動実行を残し、mainの旧設定による起動も防ぐため
GitHub上の同ワークフローを無効化する。既存の公開物は削除しない。
設定差分とYAMLの構造、GitHub上の無効状態・実行待ちがないことを確認した。
設定と文書のみのため `bash tools/check.sh`、実配信、iOS検証は実施しない。
再開する場合はmain/develop双方の設定とGitHub上の有効状態を確認する。

## 2026-12-15 Scene 5 再制作

ユーザーは pass10full の船内と点火部を安っぽいと評価。従来の試写 PASS より今回の指摘を優先。Tripo 21点を受領し、素材待ちは解消。F19・F20 を再制作し、F21・F22 と終端を保持する。Claude Code Opus 5.5 で三者比較と実動画を厳格に確認し、修正版のユーザー承認までマスターは保留。
