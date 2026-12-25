# OP の過去のセッション記録

[履歴一覧](README.md) ／ 当時の判断・進捗の記録。現行の判断は各分野の決定事項を参照。

## 2026-12-17 Scene 5 Step A（`r100`）全 6 / 6 合格・ユーザー構図承認完了

- ユーザー評価（`r91` の Cut 01/02/04/05/06 は合格で維持、Cut 03 のみ地面の殺風景さを解消するため Tripo Max 30万ポリゴン→8Kテクスチャ→PBR→8K FBX モデルと高精細地面テクスチャを新規生成して厳格レビュー PASS まで継続）に対応し、`r100` を確認したユーザーより **「OK、いい感じだね」と Step A 全6カットの構図承認** を取得。
- **新規生成素材（4工程目視レビュー合格・SHA-256 台帳登録済）**:
  - Tripo Max 8K PBR FBX 3点: `s05_pad_rubble_gravel_8k.fbx`（瓦礫・砂利）、`s05_pad_barrier_cables_8k.fbx`（ケーブル付きコンクリート障壁）、`s05_pad_equipment_pipes_8k.fbx`（極低温配管・タンクスキッド）。
  - 4K シームレス地面テクスチャ 2点: `launchpad_concrete_apron_4k.jpg`、`launchpad_gravel_shoulder_4k.jpg`。
- **最終成果物（`r100`）**: [r100比較ボード](../opening-previs/v4-qa/s05_step_a/r100/compare_board.png) ／ [Cut 03 最終静止画](../opening-previs/v4-qa/s05_step_a/r100/cut03_f157.png)（Cut 01/02/04/05/06 は `r91` 承認版をそのまま維持、中間 `r91`〜`r99` と ZIP は整理済み）。**Claude Opus 5.5（`effort=high`・`Bash` 許可）で Cut 03 `VERDICT: PASS`** を取得。
- **実施／未実施検証と次**: `py_compile`、`bash -n`、`shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` 全通過、Colab L4 セッション停止済み（`No active sessions found on server.`）。アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は非変更のため `bash tools/check.sh` と iOS 実機検証は未実施。Step A は承認完了し、次は **Step B（720p × 12fps 試写動画の制作・動作検品）** へ進む。

## 2026-12-17 Scene 5 Step A（`r91`）Opus 5.5 厳格レビュー全 6 / 6 PASS 達成

- ユーザー指示（`/goal` 全カット PASS まで継続、Claude Code レビューへ `Bash` 拡大クロップ許可＋7行厳格フォーマット強制、Codex CLI `gpt-6.3-astra` 併用可、Colab L4 5回連続503時は一時的に T4 フォールバック可）を反映し、Scene 5 Step A の改善ループを完遂。
- `tools/previs_onecut/v4/run_s05_step_a_colab.sh` に `COLAB_GPU_TYPE`（デフォルト `L4`）対応、`tools/previs_onecut/v4/s05_step_a.py` に `L4`/`T4` 両対応を追加し、L4 503 連続後の T4 切替描画を実検証済み。
- **最終成果物（`r91`）**: [r91比較ボード（当時の中間成果物・整理済み）（1280×720 × 6カット＋6 JSON、中間 `r42`〜`r90` と ZIP は整理済み）。**Claude Opus 5.5（`effort=high`・`Bash` 許可）で `VERDICT: PASS 6 / 6`** を取得。
- **実施／未実施検証と次**: `py_compile`、`bash -n`、`shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` 全通過、Colab GPU セッション停止済み（`No active sessions found on server.`）。アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は非変更のため `bash tools/check.sh` と iOS 実機検証は未実施。次はユーザーの Step A 構図承認後に Step B（720p × 12fps 試写動画）へ進む。

## 2026-12-17 OP 制作の分担

[進行手順](../../.agents/skills/previs-orchestration/SKILL.md) に軽量担当と厳格レビューの返答形式を集約。L4 の一時的な割当失敗5回で T4 に切り替える。Scene 5 は既存セッションの再利用に対応。実際の切替と稼働中の Antigravity への反映は未検証。次回の割当時に実GPUと履歴を確認する。

## 2026-12-16 Scene 5 新構成

旧試写は船内、炎と煙、質量感、地形にユーザー不満。既存素材を再利用して[6カット版](../opening-previs/TASKS.md)へ移行。途中記録と検証出力は重複を省き約9割削減を目標にする。旧履歴は1c67431。OPの現在地はTASKSに集約し、手順はリポジトリの .agents/skills を正本として3ツールで共有する。

- **追加方針（2026-12-16）**: 新規3Dモデルは **Tripo Max 4工程（HD v3.5 20〜25万ポリゴン → 8Kテクスチャ → PBR → 8K embedded FBX、各工程目視レビュー必須）** を `.agents/skills/previs-tripo-hd-asset/SKILL.md` へ定義し、4工程合格した新規 Saturn V（`s05_saturn_v_full_8k.fbx`）を Cut 3〜6 へ統合。さらに Opus 5.5 厳格レビュー観点に **「オブジェクト同士の重なり・貫通・配置破綻」「人体・手首・指の解剖学的ねじれ」** を追加。`r39`〜`r42` の連続ループで **`r41` にて Opus 5.5 PASS 3/6（Cut 2・Cut 5・Cut 6 合格）**、`r42` で Cut 1 窓下パネル＆手首ねじれ解消・Cut 3 クリーン遠景 LOX 球＆投光器発光・Cut 4 噴煙影破綻解消まで到達（`r42` は PASS 2/6、Cut 4 霞キューブ壁化のみ要撤去）。コンピュートユニット保全のため Colab L4 停止・`develop` 反映完了。次は [r42比較ボード（当時の中間成果物・整理済み） 確認と残りの微調整方針待ち（動画は未制作）。

## 2026-12-11 — Scene 4 ユーザー採用・Scene 5へ引継

ユーザーは `v40_11_master1` の全編を確認し「これでScene 4は完成でOK」と明示。今回の1080p版を採用版として develop と Drive に反映し、Scene 5 は別セッションで扱う。[採用全尺](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view?usp=drivesdk) ／ [Scene 5 再開ガイド](../opening-previs/TASKS.md) ／ [引継ZIP](https://drive.google.com/file/d/117_TFBcOpDp2O10BWD8X2cZc-PgEKDBH/view?usp=drivesdk)。Scene 5 には未承認の仮版コードと4K準備素材があり、制作は始めていない。

## 2026-12-11 — 承認済み鉛筆動作の全尺マスター完成時の記録

ユーザーは158.20mmの鉛筆動作を承認し、反映した Scene 4 全尺を1080p・24fpsで通し確認したいと依頼。18秒・432コマの完成動画を Sol 6.2 Max が全編レビュー PASS、Drive SHA と L4停止を確認。ユーザー確認待ち。[全尺を見る](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view?usp=drivesdk) ／ [検証 §21](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#21-承認済み鉛筆動作を反映した全尺マスター)

## 2026-12-11 — Scene 4 の新しい全尺マスター

ユーザーは鉛筆を約4倍動かした短尺を「いい感じ！」と承認し、反映した Scene 4 全尺を 1080p・24fps で通し確認したいと依頼。承認済み `bd8d8c7` を起点に制作した。結果は上段を参照。 [制作記録](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#21-承認済み鉛筆動作を反映した全尺マスター)

## 2026-12-11 — 定規に沿う鉛筆を約4倍動かす

ユーザーは前回の動画に対し、鉛筆を定規に沿って上へ今の約4倍動かすよう指示した。カメラ移動中からの一方向動作と、紙に線を残さない方針は継続。芯は39.55mmから158.20mmへ延長し、胸と肩を自然に寄せて届かせた。Sol 6.2 Max の実動画レビュー PASS、ユーザー確認待ち。[短尺を見る](https://drive.google.com/file/d/10bV-G0AlITiGprrH1_HQoBJwxdNqepjX/view?usp=drivesdk) ／ [検証 §20](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#20-定規に沿う長い鉛筆ストローク)

## 2026-12-11 — カメラ移動中の鉛筆動作

前回の短尺を見たユーザーは、カメラが動いている間も鉛筆がすっと動くよう、もう少し手前から進めてほしいと指示した。カメラを固定せず、左手で定規を押さえ、鉛筆は紙に線を残さず一方向へ進む。f216〜246に定規縁39.55mmのストロークを置き、直後に芯を上げる。約2.17秒の短尺は Sol 6.2 Max が実MP4を PASS、ユーザー確認待ち。[短尺を見る](https://drive.google.com/file/d/1GGpPtrL9ZWKNN_NajHa1D-6prqiPdA4f/view?usp=drivesdk) ／ [検証 §19](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#19-カメラ移動中の鉛筆動作)

## 2026-12-11 — 定規に沿う鉛筆の一方向ストローク

前回の短尺を見たユーザーは、カメラの転換中に鉛筆が動かず、1pxずつでは分からないため、定規に沿って上下のどちらかへすっと動いてほしいと指示。紙に線を残さない方針は継続。この一動作だけを短尺で確認する。既存画角の f248〜262 へ芯の実移動39.55mmを集中し、直後に上げた。Sol 6.2 Max が実MP4の通常速度で PASS、ユーザー確認待ち。[短尺を見る](https://drive.google.com/file/d/1S0guxeLUAklccmmC53yp90XruX1HW5Sh/view?usp=drivesdk) ／ [検証 §18](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#18-鉛筆ストロークの視認性改善)

## 2026-12-11 — Scene 4 の描線動作の短尺

ユーザーは定規を当てた後の鉛筆の動きが分かるよう、この動作だけを修正して短い動画で確認したい。後続指示で紙に線を残す必要はないと明示した。芯が定規に沿って約39.55mm進み、離れるよう調整。線は追加しない。現行画角の4.75秒短尺は Sol 6.2 Max が実MP4を PASS、ユーザー確認待ち。[短尺試写](https://drive.google.com/file/d/1XI6IUJsVYMbeO3-32ulABaSPnkw09YkU/view?usp=drivesdk) ／ [検証 §17](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#17-定規に沿う鉛筆動作の短尺)

## 2026-12-11 — Scene 4 の腕と製図動作の追加修正

1080p マスターを見たユーザーは、書き始めの左手が体に埋まり、腕が回り続けて人間の可動域を超えて見えると指摘した。定規と鉛筆を構えた後も人間らしい小さな動きは許容する。描線中は定規を紙上で安定させ、腕と胴体を画角外も含めて検査する。短い修正区間の統括確認後に 720p・12fps の全尺試写を制作する。今回の新規 1080p マスターは対象外。 [調査と検証](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#16-左腕と製図動作の追加修正)

- **修正の進捗** — 旧版の左袖の穴・掌の急回転を再現し、左腕の離脱、描線前の着地と体の微動、道具を別々に退ける動作を修正。24fpsの短い前後比較と低角・全コマ検査は Sol 6.2 Max が PASS。袖とベストの布の接触、および頬杖の顎接触は残る。`v40_7_previs1` の720p・12fps全尺は216固有コマ・統括PASS、Drive照合済み。[試写を見る](https://drive.google.com/file/d/1YWPrMb5Ll2TRpj7FcDULTdeoORIO5uST/view?usp=drivesdk)。ユーザー確認前。新規1080pは制作しない。 [検証](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#16-2-修正と短区間の検証)

更新は 2026-12-11。制作で確認した好み・優先順位と、再開時に必要な現在地の要約。
企画書は [game-design.md](../game/game-design.md)、判断の履歴は [decisions.md](../game/decisions.md)、
起動と検証の手順は [development.md](../game/development.md)。後のユーザー指示で変わった場合は、この要約も更新する。

## 2026-12-11 — Scene 4 の再試写承認とマスター制作

- ユーザーは `qa_v40_6` の再試写 `v40_6_previs3` を承認した。今までの修正と成果物を最新の `develop` と Google Drive に反映し、`1920×1080・24fps` の動画を作る。既存の研究者 v40 と絵コンテ v4 を使い、手・衣服・道具の突き抜けと両接続をマスターで確認する。 [再試写（Drive）](https://drive.google.com/file/d/1rMJXBI-mMSxJiNkmFaKoGDWIwX0tSwLP/view?usp=drivesdk) ／ [マスター検証記録](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#15-scene-4-マスターの制作)

- **制作結果** — `v40_6_master4` の 1080p・24fps・18 秒のマスターを完成。既存の演出を基に、冒頭の海面の反射を Scene 3 につながるよう `f032` まで調整した。独立レビューと Drive の SHA-256 一致、Colab 停止を確認した。 [完成動画（Drive）](https://drive.google.com/file/d/1eF4XwE_jQJi-xPr9r1bjD2KeKiUpxivl/view?usp=drivesdk) ／ [制作と検証](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#15-7-採用マスターの検品と保管)

## 2026-12-10〜11 — Scene 4 の試写を受けた追加修正

- 月から室内へ引く途中でカメラを右に振り、月を眺めて顎に手を当てた研究者の顔を見せる。左肘が天板に接する位置は画角から外す。書き始めに従来の構図へ移り、左肩越しから図面へ寄る。
- **先行静止画への追加指示** — 頬杖の場面で開いた右手が不自然に見えるため、机に置いた右手は握った形にする。 握りを入れた次の先行静止画では、親指の形が不自然との指摘を受けた。
- **検品の最優先事項** — 手、衣服、道具と机・紙の突き抜けに最も注意する。自然な拳を作るため、外部の資料写真も参照してよい。
- 定規は左手で動かしてから押さえ、右手で鉛筆を動かす。描線中は定規を固定し、双方の道具の移動を時間で分ける。人物の動きは自然な速さに上げる。
- 窓には人物がうっすら映るように反射を調整する。研究者の右手側に既存モデルで二冊を少しずらして積む。 [検証記録 §14](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#14-試写を受けたカメラと製図動作の修正qa_v40_6)

- **制作状況** — Sol 6.2 Max は改版 `qa_v40_6` の静止画 15 枚と補助ボード 13 点を確認して PASS。右拳の親指を曲げた指に沿わせ、腕・手が天板に入る箇所は対象の 225 コマでゼロ。窓枠が見え始めてから人物の反射を出す。Colab L4 で `1280×720・12fps` の再試写を完成。18 秒・216 固有コマをデコードし、Sol 6.2 Max が動作と両接続の通し検証を PASS と判定した。統括判定の後、ユーザーが再試写を承認した。 [公開静止画と検証](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#14-5-静止画と補助ボード)

## 2026-12-10 — Scene 4 `qa_v40_5` と 720p 試写の完成

- **ユーザー評価** — `qa_v40_4` の設計図の向きと木目を「いい感じ！」と評価。
- **追加修正** — 主図面の下に他の設計図を何枚かまばらに敷くとの指示を受け、同じトーンで通信アンテナ取付台・計器取付枠・点検カバーの図面を制作。Sol 6.2 Max の統括レビューでは `qa_v40_5` の静止画 15 枚と補助ボード 11 点が PASS。
- **進め方と現在地** — Terra 6.1 High が作業、Sol 6.2 Max がレビュー。ユーザー希望どおり、静止画確認後に `1280×720・12fps` の試写へ進み、`18.00 秒・216` 固有コマを確認した。試写のユーザー確認待ち。`1080p × 24fps` マスターは試写の承認後。 [試写の検証記録](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#13-7-完成した試写と実ファイルの検証)

## 2026-12-10 — Scene 4 `qa_v40_4` の統括レビュー完了

- **ユーザーの追加修正指示** — `qa_v40_3` の設計図を研究者に対して正面に向ける。机は、加工・仕上げた木に見える控えめな木目を付ける。Tripo で高精細に作るかテクスチャで仕上げてよい。
- **進め方** — 作業は Terra 6.1 High、統括レビューは Sol 6.2 Max。レビューが通った全 15 枚と補助ボードをユーザーが確認する。`720p × 12fps` 試写・`1080p × 24fps` マスターの描画は静止画の承認待ち。
- **仕上がりと現在地** — `origin/develop` の `b26c7ac` を起点とし、図面を `90°` 回して研究者側へ `13 cm` 寄せた。天板は Blender の手続き型テクスチャで、半艶の仕上げに長手方向の木目を加えた。Sol 6.2 Max が静止画 15 枚と補助ボード 10 点を目視し PASS。Scene 3 → 4 は SSIM `0.972236`、F17 → F18 は投影誤差各 `0.0 px`、SSIM `0.984789`。素材 63 件の照合と Colab 停止を確認し、ユーザー確認待ち。 [検証記録 §12](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#12-設計図の向きと天板の木目qa_v40_4) ／ [再開手順](../opening-previs/scene4_handoff.md#現在地)

## 2026-12-10（前段の記録）: Scene 4 `qa_v40_3` — ユーザー修正指示 4 点（F14 右腕・F16 両腕・紙のくすみ・机の小物 8 点）を実装、統括の目視確認 → ユーザー確認待ち（前段は `qa_v40_2` の人物・カメラ残作業 1〜5）

- **ユーザー方針（2026-12-10）**: トークン節約のため、`qa_v40_2` の独立 Opus 5.5 レビューは行わず、統括の目視確認だけでユーザーへ直接返す。静止画承認まで動画は描画しない方針は継続。`qa_v40_3` 用に別の指示は受けていない（同じ扱いで統括が目視する想定）。

- **ユーザーの修正指示（2026-12-10、`qa_v40_2` を見て・原文の要旨。`qa_v40_3` で対応）**:
  1. F14 頬杖: 机に肘をついて顎に手を当てるシーンで、右手（机についている側）の配置が絵コンテより内側になっていて不自然。腕は肩幅くらいに広げているイメージ。
  2. F16 左肩越し: 左肩からの視点で右腕と左腕のバランスが悪い。腕を肩幅くらいに広げているイメージで配置し直す。
  3. 設計図の紙: 「設計書が白すぎる」。時代背景もあるので、もう少しくすんだ色の紙にする（F15 / F16 / F17 で揃える。F17 → F18 のマッチカットは `0.0 px`・`SSIM >= 0.98` を維持）。
  4. 机の上の小物: 「机の上の小物が寂しい」ので、コンパス・設計図を書く道具・メガネなどを置く。Tripo で作っても、高品質なフリー素材を使ってもよい。
  - 進め方の指示（統括経由）: 小物は別担当（小物班）が 8 点の GLB を用意する。それまで 1〜3 だけを実装して試し描きは該当カット（kf_14 / kf_16 / kf_17、CU3 / CU4 など）に限り、全 15 枚の再描画は小物の組み込み後に 1 回だけ行う（`qa_v40_2` の画像はそれまで上書きしない）。

- **実装側の判断（`qa_v40_3`・ユーザーが個別に承認したものではない）**: 詳細は [検証記録 §11](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#11-ユーザー修正指示-4-点への対応qa_v40_3全-15-枚補助ボード統括の目視確認待ち)。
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
- **実装側の判断（ユーザーが個別に承認したものではない）**: 1 は「構図で肘を隠す」のではなく**ポーズで肘を机につける**案を主とし、カメラは `f=16` 以降だけ約 3° 振り直した。頬杖は肘が机にあれば頭が約 12 cm 低く決まるため、引きの構図でも不自然にならない。2〜4 の手法（分類補正とソフトな縁、焼き込んだ毛筋の凹凸・色・異方性スペキュラ、フレーム番号から決定的に生成するまばたき・視線移動）は [検証記録 §10](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#10-人物カメラ残作業-15-の実装qa_v40_2全-15-枚補助ボード統括の目視確認待ち)。5 は鉛筆を外形基準で直径 8.0 mm（全長 185.0 mm）に正規化、発射塔は全高 120.0 m・アームを絵コンテ比 `0.369 / 0.553 / 0.741` に合わせて配置（金属度は `0.22`）。
- **現在地**: 作業ブランチ `claude/opening-scene4-v40-2`（基点 `deca40a`）。`qa_v40_2`（残作業 1〜5。統括が `5c336e5` として `develop` へ push 済み）に続き、`qa_v40_3`（ユーザー修正指示 4 点）を実装し、全 15 枚と補助ボード（前後比較・腕・小物を追加）を `docs/opening-previs/v4-qa/s04_workshop_to_pad/qa_v40_3/` に出力した（`qa_v40_2/` は比較用に残し、上書きしていない。Colab L4、動画は描画していない）。統括の途中コミットは `b7344d6` / `47301f5`。光量の調整・QA 道具・ボード・`qa_v40_3/` は未コミット。Scene 3 → 4 のシームは SSIM `0.97223`（基点コードの劣化 `0.821454` を `qa_v40_2` で修復した値を維持）、F17 → F18 は `0.0 px` / `0.989970`。Colab セッションは停止済み（`No active sessions found on server.`）。
- **未解決・要判断**: **`qa_v40_3`** — F14 の右手は絵コンテの位置まで届かない（腕が短い。人物のスケールを変える案は、承認済みの人物の改変にあたるので相談する）。F14 の右肘・袖が `f=92〜100` に天板へ最大 `24.1 mm` 沈む（どのカメラにも映らない。直すなら右肘の目標を約 `2.5 cm` 上げる）。F16 は左手が「STA 2184.0」の一部を隠す。F16 の紙はランプ光で黄土色に寄る（`BP_PAPER_TINT` の 1 定数で戻せる）。机の補助光とグリントは動画での見え方が未確認。**`qa_v40_2` から続く**: 拡大時の髪の残差（もみあげ先端と耳後ろの細い縁、CU5 の彫り込み感）はメッシュ側の対処が必要になる可能性があり、実施する場合は相談する。耳の白いハイライトは `qa_v40_1` から続く既存の事象。**Scene 3 → 4 のハンドオーバーの月光の道（`f<=72` のグリント）の明るさが、プロセスごとに 2 状態（`6/7` 倍）で変わる**ことを発見した（原因は未特定。静止画は `S04_QA_REQUIRE_GLINT=0.47` で Scene 3 に合う「明るい」状態になるまで繰り返した。動画の描画スクリプトには同じ確認がない）。動画の描画前に、確認とリトライを動画側に入れるか、グリントを頭打ちに依存しない光量にするか、原因を特定するかを決める必要がある（[検証記録 §10-10](../opening-previs/v4-qa/s04_workshop_to_pad/review.md#10-人物カメラ残作業-15-の実装qa_v40_2全-15-枚補助ボード統括の目視確認待ち)）。
- **未実施検証と次**: 独立 Opus 5.5（`effort=max`）レビュー（`qa_v40_2` のユーザー方針に沿って省略。`qa_v40_3` 用の別指示は受けていない）、`720p × 12fps` / `1080p × 24fps` の動画（静止画承認前）、腕・小物・光とまばたき・視線の動きとしての確認、ローカル Blender での確認（許可がないため起動していない）、`bash tools/check.sh`（Flutter 領域は非変更）は未実施。実施済みは `py_compile`・`bash -n`・`run_v4.py --mode dry_run`・`tripo_blender.sha256` の照合（63 件 OK）・Colab L4 での描画と測定・目視・Colab 停止の確認。次は統括の目視確認（まず `qa_v40_3/board_before_after.jpg`）→ ユーザーの静止画確認（F14 の右手と肘の広がり、F16 の腕のバランス、紙のくすみの度合い、小物の種類と配置、髪の残差の許容可否）→ 月光の道のラッチへの対処と、机の補助光の動きとしての見え方を決める → 承認後に `720p × 12fps` 試写。

## 2026-12-09（確定方針・`qa_v40_1` 時点）: Scene 4 ユーザー作成 `char_von_braun_v40`（FBX＋8K RGB＋4K PBR）統合＆窓外の夜海抜本刷新（`qa_v40_1`）完了

- **ユーザー評価＆確定方針（過去の MPFB2 案を撤回し最優先）**:
  - MPFB2（`qa_mpfb_v4`）は絵コンテの人物像から大きく乖離し大幅に悪化。「Tripo の時の方がよかった」「構成や人物のパーツ・顔立ち・服装は **絵コンテ v4 を絶対基準** とし、Civilization 6 OP の 3 枚はあくまで **肌・目・髪・手・陰影の質感と色感のリファレンス** として使うこと」。
  - ユーザー自身が Tripo Studio で Blender 向けに再作成・リグ付与した **`char_von_braun_v40`（Google Drive `1ZUwUcHhsfcce2ugRGmSERkrG45wSk8lp`、FBX 27K 頂点・65 ボーン＋8K RGB＋4K Normal/Roughness/Metallic）** を受領・統合（`tools/previs_onecut/v4/s04_von_braun_v40.py`、`S04_CHARACTER=v40` 既定）。
  - **水の質感**: 打ち上げ台（F18）の海は好評維持しつつ、**窓から見える夜の海（F14 / F15）** を Scene 4 専用夜海（`f=1..16` Scene 3 シーム維持）へ刷新し、絵コンテ準拠の深い濃紺＋水平さざ波＋砕ける銀白色の月光の道を実現。本棚上段の本干渉も解消。
  - **体制＆到達点（`qa_v40_1`）**: Sonnet 5.5（`effort=max`）が `v40` の実測統合・スポット 8 回以上のライト＆脇リム除去調整を完遂し、全 15 枚フル静止画 QA（`qa_v40_1`）を Colab T4 で描画・`docs/opening-previs/v4-qa/s04_workshop_to_pad/` へ反映済み。手首屈曲 **1.3〜15.4°**・接地 **1 mm**・鉛筆仰角 **51.5〜51.9°**・マッチカット **`0.0 px` / `SSIM=0.9809`**。Colab GPU セッションは停止し **`No active sessions found on server.`（アクティブ 0 件）** を確認済み。
  - **未実施検証と次の判断**: `qa_v40_1` に対する独立 `claude-opus-5-5`（`effort=max`）レビューは Claude Code 5 時間利用枠上限（17:00 リセット）のため未実施（17:00 以降に実施可能）。動画（`720p × 12fps` / `1080p × 24fps`）はユーザー静止画承認前のため未描画。Flutter アプリ非変更のため `bash tools/check.sh` 未実施。次はユーザー確認および 17:00 以降の Opus 5.5 max レビューへ進む。詳細は [Scene 4 検証記録](../opening-previs/v4-qa/s04_workshop_to_pad/review.md) と [TASKS.md](../opening-previs/TASKS.md) を参照。

## 2026-12-09（撤回済み履歴）: Scene 4 MPFB2 人物刷新（`qa_mpfb_v4`）— 絵コンテ乖離により不採用

- **ユーザー評価＆方針（最新・過去の Pass 16 `PASS` より優先）**: 11 点の質感指摘（手首・肌・目・髪・服・鉛筆・棚の本・マグ・F18 島と VAB・海・ガラス反射）と Civilization 6 OP リファレンス 3 枚を受け、書斎小物・VAB は **Tripo HD 4K PBR 4 点** で再生成しつつ、人物は Tripo 一体化メッシュの限界を越えるため **MPFB 2.0.18（GPL-3.0 ツール）＋MakeHuman CC0 アセット＋Geometry Nodes 3D ヘア 224,357 本** へ抜本刷新した（旧経路は `S04_CHARACTER=tripo` でロールバック可能に温存）。
- **オーケストレーションと到達点（`qa_mpfb_v4`）**:
  - Opus 5.5 による設計＆PoC（`civ6_char_plan.md`）→ Sonnet 5.5 による本実装＆v1〜v3 統合 → Opus 5.5 による 4 サイクルスポット仕上げ（`qa_v4a`〜`v4d`）→ 最終ベスト肩ストラップ連続化＆後頭部髪シルエット調整を経て、Colab T4（Blender 4.5.17 LTS Cycles OPTIX）で全 15 枚フル静止画 QA（`qa_mpfb_v4`）を完了・`docs/opening-previs/v4-qa/s04_workshop_to_pad/` へ反映済み。
  - 頭髪 97,024 本（50 年代ロマンスグレー・ウェーブ）・ベイビーヘア 1,680 本・3D 眉 3,045 本・前腕/手の甲うぶ毛 122,608 本・分離眼球/まつ毛/涙線/爪・テーラーメイド V ネックヘリンボーンベスト＆平たいネクタイ・腕まくり白シャツ・屋内限定フォグ＆物理 DoF を実装。接地 1〜2 mm・手首屈曲 3.1〜18.0°・鉛筆仰角 51.3〜51.8°・F17→F18 マッチカット `0.0 px` / `SSIM=0.9812` を確認。
- **検証・終了状態と次の判断**: Colab GPU セッション `dear-mars-s04-stills` は停止し **`No active sessions found on server.`（アクティブ 0 件）** を確認済み。Flutter アプリ（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は非変更のため `bash tools/check.sh` 未実施。動画（`720p × 12fps` / `1080p × 24fps`）はユーザー静止画承認前のため未描画。最終 `qa_mpfb_v4` の独立 `claude-opus-5-5` テキスト監査は Claude Code 5 時間利用枠上限（03:20 リセット）のため未実施（必要に応じリセット後に追補可能）。次はユーザーによる `qa_mpfb_v4` 静止画確認・承認後に `720p × 12fps` 試写動画へ進む。詳細は [Scene 4 検証記録](../opening-previs/v4-qa/s04_workshop_to_pad/review.md) と [TASKS.md](../opening-previs/TASKS.md) を参照。

## 2026-12-08: OP Scene 4 静止画全面改修 Pass 16 完了・Opus 5.5 `PASS`（静止画ユーザー承認待ち／動画未再描画）

- 旧 720p 試写に対するユーザー指摘 6 点（人物のチープさ・ペンを持つ手と机めり込み・頬杖時の月視線・表情差不足・設計図の向き・F17→F18 遷移の自然さ）および「まずは動画ではなく各静止画レベルで絵コンテ比較しながら Opus 合格まで改善ループする」方針を受け、`codex/opening-scene4` worktree で **静止画優先ループ Pass 1〜16**（Colab Tesla T4 / Blender 4.5.17 LTS Cycles OPTIX）を完遂した。詳細は [Scene 4 検証記録](../opening-previs/v4-qa/s04_workshop_to_pad/review.md) と [TASKS.md](../opening-previs/TASKS.md) を参照。
- **Pass 16 主な改修結果と Opus 5.5 判定**:
  - 22,000 本のネイティブ Blender 4.5 `CURVES` 銀髪混じりヘアー・細密ヘリンボーンツイード・Random Walk SSS（0.48）＆耳孔黒潰れ解消・双方向物理手接地（1〜2mm）・F14 握り拳＆`+14.6°`月見上げ・F14 対 F15 表情差・F16 29mm 対角俯瞰（図面占有率約 60%）・F17 ストレイゼロ（`SSIM=0.9841`）・`0.00px` マッチカット 1.30 倍 Saturn V（連続 S-IC 黒縦帯＋F-1 ベル 5 基＆フィン 4 枚露出）＋14.4m 重厚角断面赤 LUT＋連続緑砂丘を実装。
  - 独立 `claude-opus-5-5` 厳格レビュー（絵コンテ v4 全 5 枚＋Pass 16 比較ボード・極近接写 4 面・遷移 6 段階・個別キーフレーム 5 枚の計 13 枚照合）で **総合 `PASS`（FAIL 0 件：Item 3・7・10 `PASS`、他 7 項目 `MINOR`）** を取得。Colab GPU セッションは終了しアクティブ 0 件を確認済み。
  - コード ZIP（`previs_v4_code.zip`・62.36 MB・69 ファイル）を再ビルドし、改修 3 ファイルの SHA-256 完全一致と `run_v4.py --mode dry_run` を検証済み。
- **未実施検証と次の判断**: Pass 16 版での `720p × 12fps` 試写動画および `1080p × 24fps` マスター描画はユーザーによる静止画承認前のため未実施。アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）およびメインチェックアウトの未コミット変更は非変更のため `bash tools/check.sh` と実機検証は未実施。次はユーザーによる Pass 16 静止画・接写・遷移ボードの確認・承認（必要に応じて Opus 指摘の非ブロッキング細部の追加調整）を受け、承認後に `720p × 12fps` 試写動画へ進む。

## 2026-12-08（前段・差し戻し前）: OP Scene 4 初回 `720p × 12fps` 試写完了・Opus 5.5 R2 `CONDITIONAL PASS`

- `origin/develop`（`6b44ebf`）起点の専用 worktree（`codex/opening-scene4`、`.previs_colab_dist/worktrees/dear-mars-scene4`）で、Scene 4（`s04_workshop_to_pad`、Frame 14〜18、51.5〜69.5 秒、**18.0 秒 / 432 コマ**、全編現行尺 **101.5 秒 / 2,436 コマ**）のフル 3D 実装と **`720p × 12fps`（`previs_12fps`）確認用通し試写** を完了した。ユーザー方針どおり **`1080p × 24fps` マスターは承認前につき未描画**。詳細は [Scene 4 検証記録](../opening-previs/v4-qa/s04_workshop_to_pad/review.md) と [TASKS.md](../opening-previs/TASKS.md) を参照。
- **使用アセットと先行準備**:
  - 研究者は Scene 3 で Opus 5.5 合格済みの 4K PBR 版 `char_von_braun_4k.glb`（SHA-256 `4925f26b...`）をコピーして読込先を切り替え、2-bone IK で書斎 4 ポーズを構築。
  - 机上の寄り小物 6 点（マグカップ・計算尺・製図コンパス・方位磁針ケース・真鍮定規・製図鉛筆）を Forma v0.4.2（`--strict` 水密）で新規造形し、`tools/previs_onecut/assets/forma_s04/` に収録。
  - 次シーン Scene 5（Frame 19・20）向け極近素材 3 体（`prop_f1_engine_bell_4k.glb`・`char_astronaut_apollo_female_4k.glb`・`char_astronaut_apollo_male_4k.glb`）を Tripo Studio MCP で 4K PBR 化し、従来 GLB のジオメトリ/UV/法線/78 ボーン完全一致を検証済み。
- **検証結果と Opus 5.5 レビュー**:
  - 試写動画 `dear_mars_scene4_720p_12fps_previs.mp4`（1280×720・12fps・18.0 秒・固有 216/216 コマ・クリーン版・SHA-256 `3b2dd682...`）を Colab Tesla T4（Cycles OPTIX）で描画し、MP4 直接抽出 4 コマ照合・`previs_v4_code.zip` 全 69 ファイル SHA-256 一致・`dry_run` を検証済み。
  - `claude-opus-5-5` 独立レビュー R1（A・D 指摘）→ R2 で **`CONDITIONAL PASS`（720p ユーザー提示承認）**。F17→F18 マッチカット軸誤差 `0.01px`、`f=331→332` 設計図シーム SSIM `0.9798`（`-0.44%`、D `PASS`）、S03→S04 全体 SSIM `0.9585`（空 `0.9891`）。Colab GPU セッションは終了しアクティブ 0 件を確認済み。
- **未実施検証と次の判断**: アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）およびメインチェックアウトの未コミット変更は非変更のため `bash tools/check.sh` と実機検証は未実施。次はユーザーの 720p 試写確認・フィードバック（S03→S04 月光付け根の光だまり解消・F18 朝焼け強化・人物寄り質感等の反映範囲）を確定し、承認後に `1080p × 24fps` マスター描画へ進む。

## 2026-12-07: OP Scene 3 採用確定（緩速化 v2: 14.0 秒 / 336 コマ）& Scene 4 研究者 4K PBR 準備完了・`develop` 反映

- `origin/develop`（`d78ebdf7f9bca72b73e15821f71939d50a23f313`）起点の専用 worktree（`codex/opening-scene3`）で、Scene 4 先行準備と Scene 3（Frame 11〜13、37.5〜51.5 秒、全編現行尺 95.5 秒 / 2,292 コマ）を完了・採用し、`develop` へ反映した。詳細は [Scene 3 検証記録](../opening-previs/v4-qa/s03_hunt_moon_sea/review.md) と [TASKS.md](../opening-previs/TASKS.md) を参照。
- **ユーザー方針の反映（Scene 4 以降の試写ルール）**: 2026-12-07 ユーザー確定により、**Scene 4 以降はユーザーの確認・承認が出るまで `1080p × 24fps` マスターを作成しない**。確認用の通し試写は **`720p × 12fps`（`previs_12fps`）** で提出し、ユーザー承認後に `1080p × 24fps` 本描画を行う（[TASKS.md](../opening-previs/TASKS.md)・[scene4_handoff.md](../opening-previs/scene4_handoff.md)・[TASKS.md](../opening-previs/TASKS.md) に明記済み）。
- **ユーザー方針の反映（緩速化 v2）**: 初版 8.0 秒（192 コマ）の見た目・構図は合格としつつ、ユーザー要望「全体のカメラ動作・夜になる速度・満月からの引き速度をもっとゆっくりに」を受けて **14.0 秒（336 コマ）** へ拡張（夜移行 約 2.4 倍・パン/ズーム 約 1.5〜1.7 倍・満月からの海面引き 約 1.7〜1.9 倍緩速化）。今後の Scene 4 以降もこの落ち着いた映画的ペースを基準とする。
- **Scene 4 研究者 4K PBR（`char_von_braun_4k.glb`）**: 既存 `char_von_braun.glb` を無改変保全しつつ Tripo Studio MCP で 4K BaseColor/ORM を生成・差し替え。glTF バイナリおよび JSON（`accessors/meshes/skins/nodes`）・78 ボーン・法線の完全一致と前腕素肌の縞解消を検証し、Frame 15/16・寄り比較で `claude-opus-5-5` の **`PASS`** を取得した。
- **Scene 3（`s03_hunt_moon_sea`）**: Scene 2 終端からアクション・草原・空を連続接続（1080p 実測で空 SSIM `0.9664`・中央積雲 SSIM `0.9667`・平均輝度差 `-0.0015`）。`claude-opus-5-5` の R1→R2→R3 および v2 緩速ゲート全 4 項目 `PASS` を経て、Colab T4 で 1080p クリーン版（`dear_mars_scene3_1080p_24fps_clean.mp4`、固有 336/336 コマ、SHA-256 `df7b3d83...`）を描画・検品した。Colab セッションは終了しアクティブ 0 件を確認済み。
- **未実施検証と次**: アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）およびメインチェックアウトの未コミット変更は非変更のため、`bash tools/check.sh` と iOS/Android 実機検証は未実施。`dear_mars_scene3_1080p_24fps_clean.mp4` は Scene 2 動画と同じ Google Drive フォルダへ保管済み（`char_von_braun_4k.glb` はローカル保管・Drive 保管提案中、[render-inputs.md](../opening-previs/render-inputs.md) 参照）。次は別セッションで [Scene 4 制作・再開ガイド](../opening-previs/scene4_handoff.md) から **Scene 4（Frame 14〜18）** へ進む。

## 2026-12-06: OP Scene 1・2 の採用資産を develop へ

- ユーザー確認で Scene 2 の完成版を確定。11.0〜37.5 秒、1080p・24fps・固有 636 コマ。火星・タイトルからの接続、草を約 5 秒見せる間、足の着地と揺れ、踏み込みで舞う草・砂煙・小石、マンモスを追う狩人 3 人を採用した。
- 制作の起点は `origin/develop`。絵コンテ正本、描画コード、再利用するテクスチャ、比較と接続資料を管理する。Scene 2 の通し動画は Drive に保管。大容量モデルの配置と復元は [制作資産の配置と復元](../opening-previs/render-inputs.md) を参照。
- 次は Scene 2 終端から Scene 3（Frame 11〜13、37.5〜45.5 秒）へ接続する。現行の全編尺は 89.5 秒。 [OP の TASKS](../opening-previs/TASKS.md) を起点に [再開ガイド](../opening-previs/scene3_handoff.md) へ進む。進捗・次の作業と、Opus の判定・成果物の保管先をリポジトリの資料に記録する。
- ユーザー方針により、Scene 3 に着手する際に次の Scene 4 の研究者を Tripo で 4K PBR テクスチャに張り替える準備を先行する。ほかも寄りで質感や造形が不足する素材は Tripo で再生成を試す。制作方針と手順を記録済み。素材生成と寄りでの検品は着手後に行う。[先行準備と検品の手順](../opening-previs/scene3_handoff.md#scene-4-の研究者素材を先行準備)

## 2026-12-03 OP の追加造形に Forma を採用

- ユーザー決定により、OP のローカル追加造形に Forma v0.4.2 を採用し、Codex と Antigravity のユーザーレベルに公式 `forma` Skill を登録した。Blender への受け渡しは [OP 制作フロー](../opening-previs/TASKS.md) を参照。
- Mac のネイティブ版で取付金具の生成、4 面プレビュー、GLB 再読込を確認した。既存の Tripo 製 AURORA GLB は形状を読み込めたが非多様体のため厳密検査に失敗した。追加部品はショットに組み込む際に Blender で取り付け位置と材質を検品する。

## 2026-12-03: OP Scene 1 採用版確定（Pass 41＋AURORA Look-Dev＆ESO天の川合流）

- ユーザー決定により、Pass 41 のカメラ・飛行軌道・火星・`Dear Mars` タイトルを土台に、並行 Look-Dev 版（AURORA の機首・湾曲窓・外板＆留め具・金銀 MLI ホイル・エンジン仕上げ、およびカメラ専用レイの淡い天の川パノラマ）を合流した版を **Scene 1 の採用版** として確定した。
- `codex/opening-storyboard-v4` 作業ツリーにて既存の未コミット変更を保持したまま `s01_from_pass41.patch` を `git apply --check --binary` → `git apply --binary` で適用し、新規5モジュール（`aurora_forebody.py`, `aurora_skin.py`, `aurora_foil.py`, `aurora_finish.py`, `s01_camera_sky.py`）・新規5テクスチャ（`aurora_panels_*.png`, `mli_fold_*.png`）・既存3ファイル（`s01_space_aurora_mars.py`, `aurora_upgrade.py`, `spec.py`）を反映した。
- **今後の Scene 1 基準パス**:
  - 採用版 通し動画（1080p・24fps・11秒・全264コマ・左下クレジットなしクリーン版）: [dear_mars_scene1_1080p_24fps_clean.mp4](../opening-previs/v4-qa/s01_space_aurora_mars/dear_mars_scene1_1080p_24fps_clean.mp4)
  - 採用版 Colab 用コード ZIP（作業ツリー全41ファイルと SHA-256 完全一致）: `.previs_colab_dist/previs_v4_code.zip`（再レンダリング時は既存の `tripo_s01_space_aurora_mars.zip` / `tripo_v4_assets.zip` と併用）
  - 実装コード: `tools/previs_onecut/v4/scenes/s01_space_aurora_mars.py` および上記 AURORA / 空背景モジュール一式
- **天の川素材のクレジット方針（確定）**:
  - Scene 1 は左下の表記を外したクリーン版を採用し、素材クレジットは **OP 全体の最後** または **プレイヤーが読めるゲーム内のクレジット画面** に記載する。
  - 記載情報: `The Milky Way panorama — ESO/S. Brunier（向き・色・明るさを調整）` / 原典 `https://www.eso.org/public/images/eso0932a/` / ライセンス `CC BY 4.0` (`https://creativecommons.org/licenses/by/4.0/`)。
- **実施／未実施検証と次**: パッチ適用・ZIP内41ファイル SHA-256 完全一致・`TEXTURE_ASSETS` 全15件解決・`py_compile`・採用版 MP4 のメタデータおよび全秒視覚確認を完了（Colab セッション 0 件維持）。アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は非変更のため `bash tools/check.sh` と iOS/Android 検証は未実施。次は Scene 1 のコミット／プッシュ要否を確認し、Scene 2（Frame 05〜10）へ進む。詳細は [TASKS.md](../opening-previs/TASKS.md) を参照。

## 2026-12-03: OP Scene 1（Pass 41 / Round 19）Antigravity＋Codex CLI 独立二重レビュー合格

- ユーザーからの Scene 1 改善指示（カメラとロケットの落ち着いた動き・常に火星の手前・宇宙の正しいスケール感・太陽電池パネル直線枠＆濃紺格子・白外装の細目地＆金銀 MLI 折りじわ・白放熱板の溝と区画・3基ノズル開口を覆わない排気・火星質感＆タイトル影調整・絵コンテ基準での Antigravity＋Codex CLI 二重レビュー合格まで継続）を受け、Pass 9〜41（Codex CLI 独立検証 Round 1〜19）を完遂した。
- **最終成果物（Pass 41・Colab NVIDIA L4 / Blender 4.5.17 LTS OPTIX）**:
  - 上下比較ボード [compare_s01_space_aurora_mars.jpg](../opening-previs/v4-qa/s01_space_aurora_mars/compare_s01_space_aurora_mars.jpg)、静止画4枚（`kf_01..04_s01_space_aurora_mars.png`）。当時の通し試写は11秒・24fps・固有264コマ。以後の映像確認には [Scene 1採用動画](../opening-previs/v4-qa/s01_space_aurora_mars/dear_mars_scene1_1080p_24fps_clean.mp4) を使う。
- **二重レビュー結果**: Antigravity 目視確認・Codex CLI Round 19 独立レビューともに **全7項目合格（8/8/9/8/9/8/8）・`VERDICT: PASS`**。Colab GPU セッションは即時終了しアクティブ 0 件を確認済み。
- **未実施検証と制約**: アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は非変更のため `bash tools/check.sh` と iOS/Android 検証は未実施。次はユーザーの Scene 1 最終承認後にコミット／プッシュし、Scene 2（Frame 05〜10）へ進む。詳細は [TASKS.md](../opening-previs/TASKS.md) を参照。

## 2026-12-03: OP Step 4 Pass 2 の描画と検品

- ユーザーの指示どおり、Pass 1 の Colab ノートと Drive アセットを使用した。間隔を空けた3回目の再試行で T4 に接続し、Blender 4.5.17 LTS で素材検品4画像と全32コマを出力した。
- [Drive の out_v4_p2](https://drive.google.com/drive/folders/1cEktGlZUsMRx2CXYCMX3gGSiC5B6pl3u) の比較ボード4枚を絵コンテと照合した。マンモスの眼球・接地、露出、操縦席の画角などを [TASKS.md](../opening-previs/TASKS.md) に記録した。次は Pass 3 の調整とカメラ境界の検証。

## 2026-12-02: OP絵コンテv4（全32コマ）完全確定・不要データ整理＆Tripo Pro 4ステップ制作計画

- **採用方針（確定）**:
  1. Civilization VI OP 調のスタイライズド 3D CGI（手描き感ある PBR・強い明暗対比・NASA実写なし）で、元の Figma 絵コンテ（`DearMars / node-id=1-46`）に忠実な **全8シーン構成** を組む。
  2. ユーザー契約済みの **Tripo Pro（月額プラン）** で高品質な PBR 3D モデルを生成し、Colab GPU 実機検証済みの Blender 4.5 + Cycles OPTIX + GPU OIDN 基盤（`tools/previs_onecut/`）へ組み込む 4 ステップ方式で制作する（Step 1: カラー絵コンテ確定【完了】→ Step 2: モデル・背景・環境オブジェクト棚卸し → Step 3: Tripo Pro で 3D モデル生成 → Step 4: Blender/Colab 統合＆0.1秒刻み検品）。
  3. 絵コンテ画像生成にはローカルの Codex CLI（ChatGPT.app 同梱 `0.171.0` のネイティブ `ImageGen`＋`Figma` 連携）を採用し、個人スキルとして `/Users/yakuran/.agents/skills/codex-cli/SKILL.md` を登録済み（他エージェント向けの横断整理は後日 Codex で実施予定）。
- **Step 1：絵コンテ v4 全32コマ完成・確定（[マスターガイド](../opening-previs/storyboard-v4/README.md)）**:
  - **ブロック A（Frame 01〜18：厳格な連続ワンカメラ）**:
    - [Part 1（01〜10）](../opening-previs/storyboard-v4/part1_storyboard_10frames.jpg): 星空 → 現実的 36m モジュール式 AURORA（巨大遠心リングなし）→ 火星＆`Dear Mars` タイトル → 火星発火＋同時プルバック → ピカピカ太陽＆青空から地上降下 → マンモス股下通過→カメラ旋回で狩人3人並走。
    - [Part 2（11〜18）](../opening-previs/storyboard-v4/part2_storyboard_11frames.jpg): 狩猟の昼→夜変容（太陽→満月）→ 満月アップ → 月明かりの海 → 窓プルバックで1950年代工房＆フォン・ブラウン着想の欧州系設計者 → NASA一般配置図準拠の完全モノクロ・サターンV単体設計図 → 上昇＋左回転45°の肩越し俯瞰 → 正面真俯瞰 → ロケット軸一致（誤差6px以内）で海岸岬発射場へ実体化。
  - **ブロック B（Frame 18 ∥ 19 ∥ 20 ∥ 21 ∥ 22：意図的マルチカット打ち上げ）**:
    - 船内コックピット（反射バイザー全閉・女性/男性体型ペア）→ F-1 エンジン5基極近アップ → 参考動画『ロケットの一生』9:24〜9:45 準拠の垂直ロケットロード → 地球軌道での3段目分離（CSM＋金箔 LM）。
  - **ブロック C（Frame 22 → 23〜32：連続ワンカメラへ回帰）**:
    - [Part 3（22〜32）](../opening-previs/storyboard-v4/part3_storyboard_11frames.jpg): 同一の CSM＋金箔 LM で宇宙ズームイン（23）→ ズームアウトで月出現（24）→ 着陸＆旗立てワンカット（25–26）→ 金色バイザー＆宇宙服ドアップを時代転換ピボット（27）→ AURORA の台形3面操縦席窓のすぐ外へ引き（28）→ カメラ横を AURORA が追い越し後方へ回り込み（29–30）→ 火星接近（31）→ Part 1 Frame 04 と対になる火星バックの `Dear Mars` ロゴ＆暗転（32）。
- **Step 2：全8シーン・全32コマの3Dモデル・背景棚卸し＆Tripo用原画シート全27枚生成完了（[棚卸し＆Tripo原画仕様](../opening-previs/storyboard-v4/asset_inventory_tripo.md)）**:
  - Codex CLI 5並列で `docs/opening-previs/tripo-refs/` 配下に全27枚（1664×936 PNG・`#E6E6E6` 単色背景・Aポーズ空手4面図・宇宙船/小物三面図・4Kモノクロ設計図2D・2K国際探査旗2D）＋5コンタクトシートを生成し、全バッチを目視検品済み。
- **Step 3：Tripo Pro（MCP）全28体3Dモデル生成・リグ・動作QA完了（[ローカル3Dビューア](../../tools/previs_onecut/assets/tripo/viewer.html)）**:
  - **Wave 1（8体＋4リグ＋動画クリップ・ユーザー承認済）**: `ship_aurora_36m.glb`、`char_mammoth_rigged_fixed.glb`（37ボーン；Tripo自動リグの脚誤分類と牙ウェイト漏れを `tools/previs_onecut/scripts/fix_mammoth_weights.mjs` で130,228頂点完全固定＋`gen_mammoth_charge_anim.py` で0.68秒OP疾走ループ生成）、`char_hunter_a/b/c_rigged.glb`（各78ボーン；`make_biped_inplace.py` で水平移動除去＋`retarget_biped_clip.py` でボーンロール差80〜178°を厳密変換し、下半身重なりを解消して8面マルチアングルQA合格）、`prop_prehistoric_spear.glb`、`env_savanna_acacia_a/b.glb`。
  - **Wave 2（10体＋1リグ・ユーザー承認済「めちゃくちゃいいね！感動した」）**: `char_von_braun_rigged.glb`（78ボーン）、`prop_model_rocket_3_saturn_v.glb`、`prop_f1_engine_bell.glb`、`prop_bankers_lamp.glb`、`prop_model_rocket_1/2.glb`、`prop_workshop_chair.glb`、`prop_workshop_books.glb`、`prop_holddown_clamp.glb`、`prop_apollo_cockpit_chair.glb`。
  - **Wave 3（10体＋2リグ完了・全プレビュー目視QA済）**: `ship_apollo_csm.glb`、`ship_apollo_lm.glb`、`prop_sivb_spent_stage.glb`、`ship_aurora_cockpit_detail.glb`、`char_astronaut_apollo_female_rigged.glb`（78ボーン）、`char_astronaut_apollo_male_rigged.glb`（78ボーン）、`char_astronaut_mars_future.glb`（2.5M頂点のためTripo自動リグは16分タイムアウト×2回；アポロ男性とAポーズ寸法が2mm精度で一致しFrame 27–28のアップ/着座のみのため、Step 4 Blender側で0クレジットでアーマチュア転写予定）、`env_lunar_boulder_a/b/c.glb`。
  - **Step 4（Blender 4.5 / Colab T4・L4 統合・進行中）**:
    - ローカル軽量 Mac への負荷を避けるためローカル Blender MCP は導入せず、Google Colab GPU 上のヘッドレス Blender 4.5 LTS（Cycles OPTIX + GPU OIDN）で実行する方針を確定。
    - 全28体＋4クリップを `prepare_tripo_for_blender.mjs` で純粋 glTF 2.0（606MB → 240MB / ZIP 155MB）へ変換し、`tools/previs_onecut/v4/`（全8シーン・全32コマ・0クレジット仕上げ4点）と 1クリックノート `render_op_v4_colab.ipynb` を構築して `origin/codex/opening-storyboard-v4` へプッシュ済み。
    - **Pass 1 完了（Colab Tesla T4 実測）**: `asset_qa` 4面（19.3秒）＋全32コマ静止画（188.2秒）をエラーゼロで描画・目視検品完了（実行時は Dear Mars 配下の `3Dモデル/out_v4` に保存。整理後は `OP制作/out_v4`）。
    - **Pass 2 修正実装済み（Colab GPU 接続クールダウン解消待ち）**: 目視QAで見つかった14点（正方形 `moon.jpg` の角回り込み＆月面タイル破綻、マンモス接地＆眼球固定、宇宙飛行士正面向き＆バイザーマスク狭域化＆火星スーツワールド空間ウェイト転写、槍の単一木柄化、Frame 17 垂直設計図＆Frame 18 オープン鉄骨トラス、Frame 19/20 遮蔽解消、Frame 28/29 太陽光補正＆ブルーム）を修正・構文検証・`previs_v4_code.zip` 再ビルド済み。
    - **Pass 2 再開時の追加指示**: ユーザーは Pass 1 の Colab ノート・素材・既存セルを再利用するよう指示した。Drive のコード ZIP は Pass 2 版に更新済み。前回と同じ T4 は GPU バックエンド割り当て待ち。CLI / MCP の調査結果と実行時のパスは [TASKS.md](../opening-previs/TASKS.md) に記録。
    - **2026-12-03 方針転換（ユーザー確定）：フル 3D 全面刷新・映像順 1 シーンずつ徹底制作へ切替＆Scene 1 Pass 8 到達**:
      - Pass 2 目視確認にて「プリミティブ背景で全8シーン一括実装した画は絵コンテと別物でチープ」と判断。動画生成 AI（I2V/V2V）は過去に意図した映像へ繋がらなかったため採用せず、**Colab GPU + Blender 4.5 LTS のフル 3D** でやり切る方針を確定。
      - 公式 `google-colab-cli 0.8.0`（OAuth2 認証済み）＋単一シーン高速反復ハーネス（`run_scene_colab_cli.sh`・`make_compare_board.py`）を導入。さらにユーザーからの「絵コンテと比較して遜色なし！むしろよくなってる！レベルまで質感・光沢・宇宙感・カメラフィルタを改善ループしてほしい（必要なら Tripo クレジット追加・単純作業への Codex CLI 活用も可）」との指示を受け、**Scene 1（Frame 01〜04）を Pass 8 まで徹底改善**。
      - **Scene 1 Pass 8 到達点**: OIDN 回避の `Env` パス多層着色星空、AURORA 36m の部位別シネマ PBR 刷新（暗色ガンメタルチタン3基ノズル・24K焼金＆鏡面アルミしわ MLI・光沢ネイビー太陽電池・繊細ボリューム排気）、リニア輝度補正＋実 NASA マリネリス峡谷対角配置のマット・テラコッタ火星、Anisotropic Kuwahara 22%＋デュアルブルーム＋3-Way Filmic コンポジタ、`EB Garamond`＋極細影の `Dear Mars` ロゴを完成。次は Scene 1 のユーザー承認後、Scene 2（火星発火→サバンナ草原・マンモス・狩人3人）へ進む。詳細は [TASKS.md](../opening-previs/TASKS.md) で管理。
- **リポジトリ整理・検証状態と制約**:
  - 過去の不要な試作動画・下書き画像・中間版ディレクトリ（`first-half/`, `pilot/`, `frames/`, `keyframes/`, `source-clips/`, `aurora-redesign/`, `blender-onecut/`, `.previs_colab_dist/`, `docs/opening-previs-plan.md`, 旧 `part2/3_frames_v*`, `tools/previs_onecut/assets` の旧有機モデル）を削除し、`docs/opening-previs/storyboard-v4/`（67MB・32枚＋3ボード＋4仕様書・全127リンク検証済み）と `tools/previs_onecut/`（Tripo GLB 42ファイル計約842MB含む）へ整理した。
  - アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）および既存の未コミット変更は非変更のため、`bash tools/check.sh` と iOS/Android 実機検証は未実施。最終動画レンダリング・0.1秒QAは Step 4（Google Colab T4 + Blender 4.5 LTS）で実施する。
