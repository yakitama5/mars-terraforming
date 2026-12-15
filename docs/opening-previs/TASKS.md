# Dear Mars オープニングムービー制作タスク（TASKS）

最終更新は 2026-12-16。制作の起点は `origin/develop`。Scene 1〜4 は採用済み。Scene 4（`s04_workshop_to_pad`）の 1080p・24fps マスターはユーザー確認済み、次は Scene 5。全編の現行尺は 101.5 秒 / 2,436 コマ。 [Scene 4 の現在地](#scene-4-の現在地)

## Scene 5 の現在地

### 2026-12-16 新6カット案

ユーザーは旧4カットから添付6枚に基づく17.5秒案へ変更。まず[変更計画とStep Aの設計](scene5_six_cuts.md)を提示する。旧r30は静止画までで保留。ローカルBlender 4.5.18でFBX21点と画像103点の同期検証、全21点の底面・高さ・リンク複製とPBR4入力、3尺の主点投影を確認。Drive実配置、6セット構築、L4描画、統括レビュー、Scene 6接続は未検証。

### 2026-12-16 Scene 5 r27 動作改修版

[確認用 MP4](https://drive.google.com/file/d/1T92mOxRni8_xWs3s0CXqcX5kSKtmL7aT/view) ／ [v4・r23・r27 比較](https://drive.google.com/file/d/17yCjxCmNNgiM0wCdnj691d0nSeHrgdpy/view)。描画コードは 6cb4b29。船内はカメラ振動、F20 は発光・色補正と蒸気の重なり、F21 は質量変化を伴う離床と煙、F22 は回頭後の慣性飛行に更新。F21 は5倍、F22 は4倍に時間圧縮。f240 のカメラと機体は r23 と同一。f239 は新しい速度に合わせて変更。Scene 6 へは s05-r27-preview/endpoints_f239_f240.json を渡す。ユーザー承認までマスターを描かない。

Claude Code Opus 5.5 は比較・動画とも試写に条件付き OK。画面なしの AVPlayer で1倍速再生、120枚取得、欠落0。全120枚のシート、原寸12枚、上昇30枚、追跡データを審査。実時間の連続目視は未実施。船内振動の体感、F19 と F20 で点火の瞬間を重ねる編集、F21 の広角での視認性と炎の長さ、F22 の回頭後の姿勢・LM 脚の表現が確認事項。以下の r23 は旧版。

### 2026-12-15 Scene 5 r23 確認用試写

[10秒試写](https://drive.google.com/file/d/1LTQEn2dMFlRsiBGkh8DUZl7ADLMmFAC3/view) ／ [比較](https://drive.google.com/file/d/1OyNMYMjSViPu2xJPuif90l_anm_dl1w5/view) ／ [境界](https://drive.google.com/file/d/14EMTKAN-5Iy2kh8HaPJJRll-9eDKVicJ/view) ／ [モデル](https://drive.google.com/file/d/1AISyujf-EN-LPLdNNcN_mnE3tn0E3yO5/view)

ユーザーが pass10full の船内と点火の品質を不十分と評価。追加21点は受領済み。正本化 2d6e911、改修 3a117b1、db39b7f、62d7267、中間版 b2d3e34、提出版 ef32a85。F19 は新規7点と関節付き4K男女、F20 は新規5点を使用。F21・F22 の固定広角と軌道終端を維持する。F20 はマスター候補にする前に右の固定爪の当て板を見せ、金〜橙の外周と背景の明暗差を強める。試写のユーザー承認まで1080p・24fpsを描画しない。

Claude Code Opus 5.5 の比較・試写判定は OK。MP4 は1280×720、12fps、120固有コマ、10秒。1倍速の AVPlayer 出力とデコード画像で検証。実時間の動画を画面上で視認する審査は未実施。ユーザー確認待ち。Drive 読み戻し SHA-256 は `4b617e8aa6d37ba140a120414540658ea936d428232f8e6910e9b64f10fb45f8`。

### 以下は旧試写 pass10full の履歴


**全尺試写の制作記録** — `pass10full` は 1280×720・12fps・10.00秒、デコード全120コマ固有・PTS 連続。Sol 6.2 Max が同一 SHA-256 の試写を1倍速で再生し、全コマと切り替えを目視して PASS。比較ボードと試写の Drive SHA-256 を照合し、L4 は停止済み（アクティブ0件）。1080p・24fps マスターはユーザー承認後。 [試写を再生](https://drive.google.com/file/d/1aph_gCKrRm4RFaLsm2b3VkNQh7oYrKJa/view) ／ [比較ボード](https://drive.google.com/file/d/1SnPDjUoDgQ4TpCU_bZxkZGjmBUMNNtNc/view) ／ [検証記録](v4-qa/s05_launch_multicut/review.md#全尺試写の検品と保管pass10full)

**2026-12-11 着手** — `codex/opening-scene5`、起点 `origin/develop` の `8873799`。Terra 6.1 High が制作、Sol 6.2 Max が比較ボードと実 MP4 を独立レビューする。Drive の素材3点と Scene 4 引継 ZIP を取得して SHA-256 を照合。リポジトリルートで Tripo 台帳の全66件を照合した。絵コンテ v4 の F19〜F22 に沿って Colab L4 のキーフレームを準備中。統括レビュー後に 720p・12fps の全10秒を制作する。 [再開ガイド](scene5_handoff.md) ／ [Scene 5 検証記録](v4-qa/s05_launch_multicut/review.md)

**初回比較** — L4 と Blender 4.5.17 LTS で F19〜F22 を描画。F19 の見切れと三角窓、F20 の露出、F21 の海岸構図と夜明け、F22 の分離と連結の見え方を改修中。 [初回描画と改修対象](v4-qa/s05_launch_multicut/review.md#初回描画と改修対象)

**境界静止画を確認** — `pass9` の境界を含む14枚を回収。Scene 5 専用の4K素材と読み込みを照合し、静止画用 L4 を停止した。統括確認を受け、F19 の座席の前後関係、F20 の点火の立ち上がり、F21 の露出と煙、F22 開始時の離隔を再調整中。 [静止画の検証記録](v4-qa/s05_launch_multicut/review.md#境界静止画と実読込pass9)

**全尺描画前の判定** — `95352e8` の `pass10` で絵コンテ比較、各境界、点火の過程、終端を統括 PASS。同じ L4 で別の試写 run `pass10full` を起動した。 [静止画の検証記録](v4-qa/s05_launch_multicut/review.md#全尺描画前の統括判定pass10)

## Scene 4 の現在地

**2026-12-11 Scene 4 ユーザー採用確定・次は Scene 5** — ユーザーが全編を確認し完成・採用を明示。採用版は [v40_11 1080p・24fps 全尺](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view?usp=drivesdk)、18秒・432固有コマ、SHA-256 `29fa130459145785a592e84db9b068e90d58c2dca88343ede3c3b2b76e58a0b2`。Scene 5 は未完了で、[再開ガイド](scene5_handoff.md) と [採用終端・引継ZIP](https://drive.google.com/file/d/117_TFBcOpDp2O10BWD8X2cZc-PgEKDBH/view?usp=drivesdk) を参照する。ZIP SHA-256 `b02911606e260e8917087eec27fc3f0f9dd577866b842ec621eed04be86af6eb`。今回の Scene 5 制作・描画は未実施。

以下は各制作時点の履歴で、確認待ち等の記述は当時の状態。最新の採用状態は上段を参照。

**2026-12-11 1080p・24fps 全尺マスター完成時の記録** — 承認済みの158.20mmの鉛筆動作を反映した Scene 4 全尺を制作。`v40_11_master1` は1920×1080・24fps・18秒・432固有コマ、Sol 6.2 Max が実動画の全編を PASS。Drive SHA と L4 停止を確認。[全尺を見る](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view?usp=drivesdk) ／ [検証 §21-2](v4-qa/s04_workshop_to_pad/review.md#21-2-完成マスターと検証)。過去のマスターは別に保持。

**制作途中の検証** — `v40_11_master1` は同一プロセスの f001 月光 raw 0.515980・補正後0.515822で通過。Scene 3終端→f001原画SSIM 0.972308（720換算）、投影3点各0.0px。f031〜033の海面補正終了、f105/110の左腕、f145/154の鉛筆拾い、f217/231/245/250の長い一筆と芯上げは Sol 6.2 Max の実1080先行確認 PASS。最終動画・f331/332・L4停止はまだ未確認。

**2026-12-11 1080p・24fps 全尺の着手時記録** — ユーザーが約4倍の鉛筆動作を承認し、Scene 4 全尺を通しで確認したいと依頼。承認済み `bd8d8c7`、v40・素材66件・既存マスター設定で f001〜432 のネイティブ1080pを制作する。結果の検証・Drive保存・L4停止は上段に記録。 [制作記録 §21](v4-qa/s04_workshop_to_pad/review.md#21-承認済み鉛筆動作を反映した全尺マスター)

**2026-12-11 鉛筆の長いストローク・ユーザー確認待ち** — ユーザーの「今の4倍ぐらい定規に沿って上に」に対応。既存カメラが動く f216〜246 で左手の定規を固定し、右の芯を158.20mm（前回39.55mmの4倍）進めて上げる。紙に線は残さない。720p・12fps、2.17秒の短尺は Sol 6.2 Max が実動画で PASS。Drive SHA と L4 停止を確認。[短尺を見る](https://drive.google.com/file/d/10bV-G0AlITiGprrH1_HQoBJwxdNqepjX/view?usp=drivesdk) ／ [検証 §20](v4-qa/s04_workshop_to_pad/review.md#20-定規に沿う長い鉛筆ストローク)。新規全尺・1080p は未描画。

**2026-12-11 カメラ移動中の鉛筆動作・ユーザー確認待ち** — 前版ではカメラ転換中に鉛筆が止まって見えるとの指摘を受け、既存カメラのまま f216〜246 に定規縁を一方向に39.55mm進める。紙に線は残さず、芯を直後に上げる。約2.17秒・12fps短尺を Sol 6.2 Max が実動画で PASS。Drive SHA と L4 停止を確認。[短尺を見る](https://drive.google.com/file/d/1GGpPtrL9ZWKNN_NajHa1D-6prqiPdA4f/view?usp=drivesdk) ／ [検証 §19](v4-qa/s04_workshop_to_pad/review.md#19-カメラ移動中の鉛筆動作)

**2026-12-11 鉛筆ストローク短尺・ユーザー確認待ち** — 前版ではカメラ回転と鉛筆の緩い動きが相殺され、ユーザーは上下へすっと一方向に進む動作を希望。既存画角の f248〜262 で芯を定規に沿って39.55mm進め、直後に持ち上げる。紙に線は残さない。f231〜275 の720p・12fps短尺を Sol 6.2 Max が実動画で PASS。Drive SHA と L4 停止を確認。[短尺を見る](https://drive.google.com/file/d/1S0guxeLUAklccmmC53yp90XruX1HW5Sh/view?usp=drivesdk) ／ [検証 §18](v4-qa/s04_workshop_to_pad/review.md#18-鉛筆ストロークの視認性改善)

**2026-12-11 描線動作の短尺・ユーザー確認待ち** — 定規を当てた後の鉛筆の動きが読めないとの指摘に対応し、芯の移動を約27.55mmから39.55mmに延ばして進行を調整。紙に線を残す必要はないという追加指示に従い、描線の追加は行わない。現行画角の4.75秒・12fps短尺を Sol 6.2 Max が実動画で PASS、Drive SHA と Colab 停止を確認。[短尺試写](https://drive.google.com/file/d/1XI6IUJsVYMbeO3-32ulABaSPnkw09YkU/view?usp=drivesdk) ／ [検証 §17](v4-qa/s04_workshop_to_pad/review.md#17-定規に沿う鉛筆動作の短尺)

**`qa_v40_7` 試写完成・ユーザー確認待ち** — Sol 6.2 Max は問題区間 f100〜120 と描き始め f154〜178 の24fps連番、左右低角と全コマ走査を確認し PASS。袖とベストの布同士の接触および頬杖の顎接触は残す。f331→332 の確認用原画 SSIM 0.986746、投影各0.0px。短尺回収後は L4 を停止し、別セッションで `v40_7_previs1` を制作。全18秒・216固有コマを独立検証し、Sol 6.2 Max が全編 PASS。Drive に保存し SHA-256 一致と L4 停止を確認した。[試写を見る](https://drive.google.com/file/d/1YWPrMb5Ll2TRpj7FcDULTdeoORIO5uST/view?usp=drivesdk)。ユーザー確認待ち。 [検証 §16-2](v4-qa/s04_workshop_to_pad/review.md#16-2-修正と短区間の検証)

**2026-12-11 追加修正に着手** — 完成マスターを見たユーザーは、書き始めの左手が身体に埋まり回転する動きを修正し、構えた後も人間らしい小さな動きを入れるよう指示した。`35f4647` を起点に、Terra 6.1 High が実装、Sol 6.2 Max が統括する。旧版の偶数コマを含む映像と変形メッシュで原因を検査し、短い動作区間の統括確認後に 720p・12fps 全尺を再試写する。新規 1080p マスターは制作しない。定規は描線中に固定し、道具と手の接触、身体の可動域・貫通、両接続を検証する。 [調査と検証 §16](v4-qa/s04_workshop_to_pad/review.md#16-左腕と製図動作の追加修正)

`qa_v40_6` の再試写 `v40_6_previs3` をユーザーが 2026-12-11 に承認した。`origin/develop` の `deabd45` を起点に、Colab L4 で `1920×1080・24fps` の全 432 コマ（18 秒）を制作した。Sol 6.2 Max が採用 MP4 と両接続を独立確認して PASS。素材 66 件の SHA-256、Drive 上の完成動画の SHA-256、Colab 停止を照合済み。 [完成動画（Drive）](https://drive.google.com/file/d/1eF4XwE_jQJi-xPr9r1bjD2KeKiUpxivl/view?usp=drivesdk) ／ [検証記録](v4-qa/s04_workshop_to_pad/review.md#15-scene-4-マスターの制作)

`qa_v40_6` は月を眺める横顔と右拳、左肘を外した構図、既存の本二冊、窓枠が見えた後の人物の反射を収録。左手で定規を固定し、右手で描線してから定規を退ける。Terra 6.1 High が制作し、Sol 6.2 Max が静止画 15 枚、補助ボード 13 点、通し試写を確認して PASS。左右の手・腕は `f92〜316` の 225 コマで天板への貫通ゼロ。静止画の Scene 3 → 4 の SSIM は `0.972240`、`f331→f332` は `0.984966`・投影誤差各 `0.0 px`。 [改版の検証 §14](v4-qa/s04_workshop_to_pad/review.md#14-試写を受けたカメラと製図動作の修正qa_v40_6)

主図面の下に付属品の図面 3 枚を敷いた `qa_v40_5` は、静止画 15 枚と補助ボード 11 点が統括レビュー PASS。追加指示に従い `720p × 12fps` の試写を制作し、実ファイルを検証した。 [試写の検証記録](v4-qa/s04_workshop_to_pad/review.md#13-7-完成した試写と実ファイルの検証)

> **2026-12-10 時点（`qa_v40_3` ユーザー修正指示 4 点を実装、全 15 枚と補助ボードを描画済み・統括の目視確認待ち）**: `qa_v40_2`（`5c336e5`）を見たユーザーの修正 4 点に対応した。(1) F14 頬杖の右腕を、固定の机座標から**人物の肩幅基準**の配置へ変更（肘の左右間隔が肩幅の `1.00` 倍、以前 `0.43` 倍。右手首は左より外 `+0.48`、以前 `-0.25`）。(2) F16 の両腕を体に対して左右対称へ（肘 `1.30`・手首 `1.03` 肩幅、左肘の浮き `+105.1 mm` → `+13.8 mm`、鉛筆の握り・定規押さえ・紙接触・手首屈曲 `<= 15.4°` は維持）。(3) 設計図の紙をくすませ、F17 の中央値を `(236, 209, 178)` → `(227, 195, 153)`（F15 / F16 / F17 と `f=332` の重ね紙で共通定義）。(4) 小物班の 8 点（Tripo 5・Poly Haven CC0 3）を机の奥と左に組み込み、机と小物にだけ当たる弱い暖色の補助光（`12 W`）とグリント光（`4.5 W`）を足した（三角定規は薄い着色アクリル、Forma の製図コンパスは Tripo のコンパスへ置き換え。全 8 点が F17 の紙の枠・手・鉛筆・定規と干渉しない）。F17 → F18 は `0.0 px` / SSIM `0.989970`（以前 `0.981367`）、Scene 3 → 4 のシームは `0.97223`。F14 の右手は人物の腕が短く絵コンテの位置までは届かない、F14 の右肘・袖が `f=92〜100` に最大 `24.1 mm` 天板へ沈む（映らない）、F16 の左手が「STA 2184.0」の一部を隠す、F16 の紙が黄土色に寄る、月光の道のラッチ（10-10）は未解決。詳細は [検証記録 §11](v4-qa/s04_workshop_to_pad/review.md#11-ユーザー修正指示-4-点への対応qa_v40_3全-15-枚補助ボード統括の目視確認待ち)（前後比較は [board_before_after](v4-qa/s04_workshop_to_pad/qa_v40_3/board_before_after.jpg)）。独立 Opus レビューは `qa_v40_2` のユーザー方針に沿って行わない。動画は静止画承認まで描画しない。Colab セッションは停止済み（アクティブ 0 件）。`qa_v40_3/` は `c48f375` で `develop` へ反映済み。
>
> **2026-12-10 時点（`qa_v40_2` 人物・カメラ残作業 1〜5 を実装、全 15 枚と補助ボードを描画済み・統括の目視確認待ち）**: F14 の頬杖はポーズ主体（肘を机につけ、骨盤 `-0.085 m`・脊柱前傾 `10° / 14° / 12°`）に直し、カメラは `f=16` 以降だけ約 3° 振り直した（`f<=16` は不変）。髪と肌の境・もみあげは分類補正とソフトな縁で、毛束感は焼き込んだ凹凸・色・異方性スペキュラで、表情とまばたきは `f` から決定的なカーブ（まばたき `70 / 112 / 198 / 262 / 304`、視線移動 `118〜130`）で入れた。あわせて、Scene 3 終端 → Scene 4 冒頭のシームが基点コードで SSIM `0.821454` に劣化していた（記録値 `0.958505` は古い値）のを、筋雲の 2 look 補間とグリント光量で **`0.97223`** に修復した。残作業 5 として **鉛筆 v3（軸径 8.0 mm・刻印と突起なし・把持と接地は不変）と発射塔 v2 open（全高 120.0 m・アーム 3 本が絵コンテ比 `0.369 / 0.553 / 0.741` どおり）を組み込み**、全 15 枚を描き直した。F17 → F18 は `0.0 px` / SSIM `0.981367`。**Scene 3 → 4 のハンドオーバーの月光の道（`f<=72` のグリント）の明るさが、プロセスごとに 2 状態（`6/7` 倍）で変わる**ことを見つけた（原因は未特定。静止画は確認付きの繰り返しで Scene 3 に合う状態を選んだ。動画の描画前に要判断）。拡大時の髪の残差（もみあげ先端・耳後ろ・CU5）とあわせて [検証記録 §10-7 / §10-10](v4-qa/s04_workshop_to_pad/review.md#10-人物カメラ残作業-15-の実装qa_v40_2全-15-枚補助ボード統括の目視確認待ち) を参照。独立 Opus レビューはユーザー方針で省略。動画は静止画承認まで描画しない。Colab セッションは停止済み（アクティブ 0 件）。
>
> **2026-12-10 の引き継ぎ時点（`qa_v40_3` 提示済み）**: ユーザー修正 4 点（F14 右腕・F16 両腕・紙のくすみ・机の小物 8 点）を反映した `qa_v40_3` 全 15 枚を `c48f375` で push し、ユーザーに提示した。提示後に設計図の向きと机の木目の修正指示を受領した。引き継ぎ手順・残差・コピペ用の開始文は [Scene 4 再開ガイド](scene4_handoff.md) の先頭節。動画は静止画承認まで描画しない。

**2026-12-10 時点の途中経過（`qa_v40_2` 修正中・途中版を push。`qa_v40_3` で完了）**: 鉛筆 v3・発射塔 v2 open を組み込んだ全 15 枚（`5c336e5`）をユーザーに提示し、修正 4 点の指示を受けた。(1) F14 頬杖で机上の腕が内側すぎる → 両肘を肩幅程度に、(2) F16 左肩越しの両腕バランス → 肩幅程度に、(3) 設計図の紙が白すぎる → 1960 年代らしいくすんだ生成り色に、(4) 机の小物を追加（コンパス・製図道具・眼鏡など。Tripo か高品質フリー素材）。小物 8 点（Tripo 5・Poly Haven CC0 3）は用意済み（`render-inputs.md`・`scene4_handoff.md`・sha256 63 件）で、Drive にも保存済み（`47301f5`）。この途中経過の後、人物班（Sonnet 5.5）が 1〜3 の実装と小物の組み込み、全 15 枚の描き直しを完了した（直上の `qa_v40_3` の注記）。Opus レビューはユーザー方針で省略。動画は静止画承認まで描画しない。

**2026-12-09 23:30 時点の途中経過（`qa_v40_2` 作業中）**: 作業ブランチ `claude/opening-scene4-v40-2`（基点 `deca40a`）。前回の worktree 削除で失われた素材 19 ファイルを Drive から復元し、SHA-256 照合済み。Tripo で鉛筆 v3（刻印なし・突起 0）と赤い発射塔 v2（細長い比率・3 本アーム）を再生成し、発射塔は内部コアを除いた open 版を採用予定（[制作資産](render-inputs.md#scene-4-で現在使用準備中の主な素材)）。人物・カメラの残作業 1〜4（F14 カメラワーク、もみあげ境界、毛束感、表情とまばたき）は Sonnet 5.5 が実装と Colab L4 での試し描きを進めている途中（`s04_von_braun_v40.py` ほかは途中版）。この後、鉛筆と発射塔の組み込み → `qa_v40_2` 全 15 枚 → Opus 5.5 レビュー → ユーザー確認の順。動画は静止画承認まで描画しない。
>
> **2026-12-09 17:30 時点の再開地点**: `qa_v40_1` へのユーザー評価は「かなり良くなってる」。残作業 5 件（F14 のカメラワーク、もみあげの境界、毛束感、表情とまばたき、Tripo で鉛筆と赤い発射塔を作り直して差し替え）と再開手順は [Scene 4 再開ガイドの最新節](scene4_handoff.md#2026-12-09-現在地と再開手順別エージェント即再開ガイド) を参照。

---

## 0. 制作方針・確定仕様（ここまでの経緯）

- **ルック＆トーン**: Civilization VI オープニング調のスタイライズド 3D CGI（手描き感のある PBR・強い明暗対比・NASA 実写映像は不使用）。
- **フル 3D 全面刷新方針（2026-12-03 ユーザー確定）**:
  - AI 動画生成（I2V/V2V）は意図した映像に繋がりにくいため採用せず、**Blender 4.5 LTS（Google Colab GPU）によるフル 3D 制作**でやり切る。
  - Pass 1〜2 の「全8シーンをプリミティブ背景で一括スクリプト化」は絵コンテと別物のチープな画になることが判明したため破棄し、以下 **4 原則で映像順（Scene 1 → Scene 8）に 1 シーンずつ作り直す**：
    1. **1 シーン集中・映像順（Scene 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8）**: 1 シーンごとに徹底的に作り込み、ユーザー確認＆合格を得てから次へ進む。
    2. **本物の外部 CC0 / NASA 資産＋ボリューム VFX**: NASA LRO 正距円筒月面＆標高マップ、Poly Haven CC0 4K〜8K HDRI・PBR、Blender Ocean Modifier、Geometry Nodes 草原、Principled Volume＋Blackbody 炎煙を採用し、むき出しの箱・球・円錐・単色板を禁止。
    3. **上段＝絵コンテ v4／下段＝Blender 描画の並置比較 QA**: 毎シーン必ず絵コンテ静止画と上下比較して構図・光・スケール・空気感を照合。
    4. **既存資産の最大活用**: 確定済み絵コンテ v4（全32コマ）、Tripo Pro 28体＋リグ7体、Colab GPU 基盤はすべてそのまま活かす。
- **原作準拠**: Figma 絵コンテ（`DearMars / node-id=1-46`）に忠実な **全8シーン・全32コマ** 構成。
  - **ブロック A（Frame 01〜18）**: 厳格な連続ワンカメラ
  - **ブロック B（Frame 18 ∥ 19 ∥ 20 ∥ 21 ∥ 22）**: 打ち上げシークエンスの意図的マルチカット
  - **ブロック C（Frame 22 → 23〜32）**: 連続ワンカメラへ回帰し、Frame 04 と対になる火星＋`Dear Mars` でエンド
- **キャラクター・メカの確定条件**:
  - 宇宙船 **AURORA**: 現実的な 36m モジュール式（巨大遠心リングなし）。
  - 1950〜60年代の設計者: フォン・ブラウン着想の欧州系白人技術者。
  - 宇宙飛行士: 女性・男性の明確な体型差をつけ、顔は反射ゴールドバイザー全閉で隠す。
- **インフラ方針**:
  - 重い試写とマスター描画は Google Colab の L4 または T4 と Blender 4.5 LTS で実行する。Mac で Blender を起動する場合は同時に 1 プロセスとし、追加造形には Forma も使う。
  - Git に絵コンテ、制作コード、描画用テクスチャ、軽量モーションクリップと検品資料を残す。大容量 GLB の保存先と復元方法は [制作資産の配置と復元](render-inputs.md) を参照。

---

## 1. マイルストーン進捗

### Step 1: OP絵コンテ v4（全32コマ）確定 — ✅ 完了
- [x] Figma 絵コンテ準拠の 3 パート全 32 コマを Codex CLI（ImageGen）で生成・目視検品
  - [マスターガイド（カメラ・連続性仕様）](storyboard-v4/README.md)
  - [Part 1（Frame 01〜10：宇宙〜サバンナ狩猟）](storyboard-v4/part1_opening_to_origins.md) / [ボード](storyboard-v4/part1_storyboard_10frames.jpg)
  - [Part 2（Frame 11〜21：満月〜書斎〜サターンV打上げ）](storyboard-v4/part2_moon_workshop_launch.md) / [ボード](storyboard-v4/part2_storyboard_11frames.jpg)
  - [Part 3（Frame 22〜32：軌道分離〜月面〜AURORA〜火星）](storyboard-v4/part3_orbit_moon_finale.md) / [ボード](storyboard-v4/part3_storyboard_11frames.jpg)
- [x] 旧試作ファイル整理＆`origin/codex/opening-storyboard-v4` へ初回プッシュ（`c624fa5`）

### Step 2: 全8シーン3D棚卸し＆Tripo原画シート生成 — ✅ 完了
- [x] 全 8 シーン・全 32 コマのモデル／背景／2D テクスチャ棚卸し（[asset_inventory_tripo.md](storyboard-v4/asset_inventory_tripo.md)）
- [x] Tripo Pro 用リファレンス原画＆2D テクスチャ全 27 枚＋コンタクトシート 5 枚を生成・目視検品（[tripo-refs/](tripo-refs/)）

### Step 3: Tripo Pro（MCP）全28体 3Dモデル化＆リグ＆動作QA — ✅ 完了
- [x] **Wave 1（8体＋4リグ＋モーション修正・ユーザー承認済）**
  - `ship_aurora_36m`、`char_mammoth`（37ボーン）、`char_hunter_a/b/c`（各78ボーン）、`prop_prehistoric_spear`、`env_savanna_acacia_a/b`
  - **修復・ツール化**:
    - マンモス: Tripo 自動リグの脚誤分類と牙ウェイト漏れを特定し、[fix_mammoth_weights.mjs](../../tools/previs_onecut/scripts/fix_mammoth_weights.mjs) で牙 130,228 頂点を `tripo::Head_2` へ 100% 固定＆不要ウェイト 71,048 頂点を除去。[gen_mammoth_charge_anim.py](../../tools/previs_onecut/scripts/gen_mammoth_charge_anim.py) で 0.68 秒 OP 疾走ループを生成し 8 面 QA 合格。
    - 狩人 A/B/C: [make_biped_inplace.py](../../tools/previs_onecut/scripts/make_biped_inplace.py) で水平ルート移動を除去し、[retarget_biped_clip.py](../../tools/previs_onecut/scripts/retarget_biped_clip.py) でボーンロール差（78〜178°）を厳密変換して下半身重なりを解消、正面・側面 8 面 QA 合格。
- [x] **Wave 2（10体＋1リグ・ユーザー承認済）**
  - `char_von_braun`（78ボーン）、`prop_model_rocket_3_saturn_v`、`prop_f1_engine_bell`、`prop_bankers_lamp`、`prop_model_rocket_1/2`、`prop_workshop_chair`、`prop_workshop_books`、`prop_holddown_clamp`、`prop_apollo_cockpit_chair`
- [x] **Wave 3（10体＋2リグ・ユーザー承認済）**
  - `ship_apollo_csm`、`ship_apollo_lm`、`prop_sivb_spent_stage`、`ship_aurora_cockpit_detail`、`char_astronaut_apollo_female`（78ボーン）、`char_astronaut_apollo_male`（78ボーン）、`char_astronaut_mars_future`（2.51M 頂点；Tripo 自動リグは 16 分タイムアウト×2 回のため Step 4 Blender 側でアポロ男性の 78 ボーンを 0 クレジット転写）、`env_lunar_boulder_a/b/c`
- [x] ローカル 3D ビューア＆8面自動 QA ハーネス構築（[viewer.html](../../tools/previs_onecut/assets/tripo/viewer.html)）
- [x] 全アセットの SHA-256・Tripo `model_id`・頂点数・ボーン数を記録したマニフェスト生成（[manifest.json](../../tools/previs_onecut/assets/tripo/manifest.json)）

---

## 2. Step 4: Blender 4.5 / Google Colab T4 統合＆0.1秒検品 — 🚧 進行中

### 4-1. 基盤点検＆Colab T4 取り込み設計
- [x] 既存 `tools/previs_onecut/` を点検し、v4 絵コンテ（3ブロック・32コマ）＋Tripo 28体向けの専用モジュール `tools/previs_onecut/v4/` と 1クリック Colab T4 ノート（[render_op_v4_colab.ipynb](../../tools/previs_onecut/colab/render_op_v4_colab.ipynb)）を実装
- [x] Colab Tesla T4（VRAM 15GB / RAM 12.7GB）向けに全28体＋4クリップを [prepare_tripo_for_blender.mjs](../../tools/previs_onecut/scripts/prepare_tripo_for_blender.mjs) で純粋 glTF 2.0（`EXT_meshopt_compression` 展開済み・2K PBR＆ボーン保持・606MB → 240MB / ZIP 163MB）へ変換完了
- [x] デュアル ZIP パッケージ化（[colab_bundle_v4.py](../../tools/previs_onecut/v4/colab_bundle_v4.py)：`tripo_v4_assets.zip` 163MB＋`previs_v4_code.zip` 23MB）を完了

### 4-2. 0クレジット細部仕上げ（Blender 自動前処理スクリプト）
- [x] `v4/blender_common.py` に自動0クレジット仕上げ4点＋2Dテクスチャ統合を実装（Colab T4 の `--mode asset_qa` で目視検証予定）：
  - **マンモス眼球**: 光沢ある暗色虹彩＋黒目スフィアを `tripo::Head_2` にボーンペアレント追加
  - **宇宙飛行士ゴールドバイザー**: 頭部空間マスク×金色彩度マスクのピクセル単位シェーダーで Cycles 鏡面ゴールド化（`Metallic=1.0, Roughness=0.025`）
  - **先史時代の槍**: Tripo 石鏃＆革紐を活かしつつ二重柄をトリムし単一木柄へ整形
  - **未来の火星スーツ**: アポロ男性の 78 ボーン骨格＋ウェイトを `DATA_TRANSFER` で0クレジット転写
  - **2D テクスチャ統合**: 4K モノクロ・サターンV 設計図（Frame 15〜17）と 2K 国際探査旗（Frame 26）を UV マッピング

### 4-3. 全8シーン・3ブロック カメラ＆演出統合
- [x] 全8シーン（`s01`〜`s08`・全32コマ・76秒24fps）の Blender 4.5 LTS ビルダーを実装＆構文・ドライラン検証完了（これから Colab T4 で全32コマ静止画比較ボード＆本番動画を描画・調整）

### 4-4. Colab T4/L4 レンダリング＆0.1秒刻み QA
- [x] **Pass 1 完了（Colab Tesla T4・全28体エラーゼロ）**: `asset_qa` 4面（19.3秒）＋全32コマ静止画（188.2秒）を描画・目視検品完了（Drive: `MyDrive/21.App/Dear Mars/3Dモデル/out_v4`）
- [x] **Pass 2 修正実装＆再ビルド完了**: Pass 1 目視QAで見つかった14点（`moon.jpg` の正方形黒角＆月面タイル破綻→100%球面プロシージャル月＆レゴリス、マンモス接地＆眼球 `CHILD_OF` 固定、宇宙飛行士正面向き＆バイザーマスク狭域化＆火星スーツワールド空間ウェイト転写、槍の単一木柄＋石鏃化、Frame 17 垂直設計図＆Frame 18 赤色オープン鉄骨トラス、Frame 19/20 カメラ遮蔽解消、Frame 28/29 太陽光補正＆Compositorブルーム）を全修正し、`previs_v4_code.zip`（23.3 MB）を再ビルド済み
- [x] **Pass 2 再開準備**。2026-12-02 に作業ブランチと ZIP 内の Python 14本を照合。両 ZIP の整合性検査と、8シーン・32コマのドライランが成功。Drive のコード ZIP を Pass 2 版へ差し替え、ファイルサイズが 23,283,122 バイトで一致することを確認した。
- [x] **Pass 2 描画＆全32コマ目視QA完了（Colab Tesla T4・Blender 4.5.17 LTS）**
  - 前回のノート・アセット・セルを再利用した。2026-12-02 23:55（JST）の再試行で T4 に接続し、Drive を再マウントした。23:17 の試行と今回の最初の2回は GPU 割り当て不可だった。
  - 2026-12-03、素材検品4 PNG（ノート表示で19秒）と全32 PNG（フレーム別の描画時間合計155.90秒）を [Drive の out_v4_p2](https://drive.google.com/drive/folders/1cEktGlZUsMRx2CXYCMX3gGSiC5B6pl3u) へ保存した。ノートで実際に参照したコード ZIP の SHA-256 はローカル ZIP と一致した。
  - 既存ノートのレンダーセルは Blender 同梱 Python の Pillow 未導入により、生成後の JPEG 表示でエラーを出した。Colab のシステム Python で PNG 36枚を検証して比較ボード4枚を生成し、Drive のファイル一覧とダウンロードした検品 ZIP で確認した。T4 を解放し、アクティブセッションが0件になったことを確認した。
### 4-5. フル 3D 全面刷新：映像順 1 シーンずつ本気制作（2026-12-03〜）
- [x] **Colab CLI＋単一シーン高速反復基盤＆環境アセット基盤整備**:
  - 公式 `google-colab-cli 0.8.0`（OAuth2 認証済み・`colab --auth=oauth2`）と単一シーン高速反復ハーネス `tools/previs_onecut/v4/run_scene_colab_cli.sh`＋上下比較ボード生成器 `tools/previs_onecut/v4/make_compare_board.py`（macOS Swift CoreGraphics）を構築。温存 GPU セッション上で **1 反復 約 25〜30 秒** の超高速 Look-Dev ループを実現。
  - `tools/previs_onecut/colab/bootstrap_v4_env_assets.sh`（`fonts-ebgaramond`・NASA SVS CGI Moon Kit 4K/16bit・Poly Haven CC0 4K HDRI×4）を整備。
- [x] **Scene 1（Frame 01〜04：星空 → AURORA 36m → 火星＆`Dear Mars`）— 採用版確定（Pass 41 土台＋AURORA質感・ESO天の川 Look-Dev 合流完了）**
  - Pass 41 のカメラ・飛行軌道・火星・`Dear Mars` タイトルを土台に、並行 Look-Dev 版（AURORA の機首・湾曲窓・外板パネル＆留め具・金銀 MLI 折りじわ＆専用反射・エンジンベル加工質感、およびカメラ専用レイの淡い天の川パノラマ）を `s01_from_pass41.patch`（`git apply --check --binary` → `git apply --binary`）で既存未コミット変更を保持したまま `codex/opening-storyboard-v4` へ合流完了。
  - **採用版 参照パス（今後の基準）**:
    - 採用版 通し動画（1080p・24fps・11.0秒・全264コマ・左下クレジットなしクリーン版）: `docs/opening-previs/v4-qa/s01_space_aurora_mars/dear_mars_scene1_1080p_24fps_clean.mp4`
    - Colab 用コード ZIP は [制作資産の配置と復元](render-inputs.md) の手順で Scene 1 を指定して生成する。採用時もコード ZIP 41 ファイルを作業ツリーと照合済み。
    - 主要コード・テクスチャ: `tools/previs_onecut/v4/scenes/s01_space_aurora_mars.py`、`aurora_upgrade.py`、`aurora_forebody.py`、`aurora_skin.py`、`aurora_foil.py`、`aurora_finish.py`、`s01_camera_sky.py`、`spec.py`、`tools/previs_onecut/assets/textures_v4/{aurora_panels_color,aurora_panels_finish,aurora_panels_normal,mli_fold_normal,mli_fold_roughness}.png`、`tools/previs_onecut/assets/cosmos/eso0932a_milky_way.jpg`
    - （参考・Pass 41 土台時の比較資料）`compare_s01_space_aurora_mars.jpg`、`kf_01..04_s01_space_aurora_mars.png`
  - **天の川素材のクレジット方針（確定）**:
    - Scene 1 映像本体は左下クレジット表記を外したクリーン版（`dear_mars_scene1_1080p_24fps_clean.mp4`）を採用。
    - 素材クレジットは **OP 全体の最後** または **プレイヤーが読めるゲーム内のクレジット画面** に記載する方針。
    - 記載内容:
      - `The Milky Way panorama — ESO/S. Brunier（向き・色・明るさを調整）`
      - 原典: `https://www.eso.org/public/images/eso0932a/`
      - ライセンス: `CC BY 4.0` (`https://creativecommons.org/licenses/by/4.0/`)
  - **土台 Pass 41 / Round 19 の検証経緯**: Pass 8 以降のユーザー改善要望全7項目に対し Pass 9〜41・独立二重レビュー Round 1〜19 を実施し、Antigravity＋Codex CLI（`gpt-6.2-sol / high`）双方で全7項目合格（`8/8/9/8/9/8/8`・`VERDICT: PASS`）を達成済み。
  - **今回の合流で実施済みの検証**: `git apply --check --binary` / `git apply --binary` での無衝突適用、`previs_v4_code.zip` 内全41ファイルと作業ツリーの SHA-256 完全一致確認（missing=0 / mismatches=0）、`TEXTURE_ASSETS` 全15件の解決確認、`python3 -m py_compile` 全モジュール通過、AVFoundation メタデータ確認（`1920×1080`, `24.000fps`, `11.000s`, `264 frames`）、採用版クリーン MP4 の全秒視覚確認（星空＋淡い天の川 → AURORA 近接通過 → 火星＆Valles Marineris → 遠景 AURORA 光点＆`Dear Mars` タイトル、左下表記なし）。Colab セッションは起動せずアクティブ 0 件維持。
  - **未実施検証・制約**: Flutter アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）は非変更のため `bash tools/check.sh` および iOS/Android 実機検証は未実施。合流後の Colab 再レンダリングは共有 1080p マスター MP4 をそのまま採用する方針のため未実施（作業ツリーと `previs_v4_code.zip` の全41ファイル完全一致で再現性を確認済み）。
- [x] **Scene 2（Frame 05〜10）— 2026-12-06 採用確定**
  - 全体の 11.0〜37.5 秒。1080p・24fps・26.5 秒・固有 636 コマ。[完成動画](https://drive.google.com/file/d/13xR13_L9vwor8ep1e_d2rKfKjqlPPGL5/view?usp=drivesdk) ／ [絵コンテ上下比較](v4-qa/s02_mars_sun_savanna/compare_s02_mars_sun_savanna.jpg) ／ [キーフレーム 6 枚](v4-qa/s02_mars_sun_savanna/keyframes/) ／ [接続用の最終フレーム](v4-qa/s02_mars_sun_savanna/scene2_last.png)
  - Scene 1 の火星とタイトルから、発火・緩やかな降下、約 5 秒間の草の画、マンモスの踏み込みと股下通過、狩人 3 人の追走へつなぐ。踏み込み時の揺れと草・砂煙・小石を調整した。
  - 完成時に Claude Code の `claude-opus-5-5` で小石と通し映像を二重確認し、両方 PASS。Scene 1 終端と Scene 2 冒頭の輝度 SSIM は 0.992561。1 秒ごとの画と踏み込み・追走時の連続コマを目視し、全 636 コマの固有性と 1/24 秒間隔を確認。完成時の Colab はアクティブ 0 件。
  - 動画はクレジットを焼き込まないクリーン版。素材の表記は OP の最後かゲーム内に集約する。[外部素材の出典と改変](v4-qa/s02_mars_sun_savanna/stills-review-relight/scene2_stills_sources.md)
- [x] **Scene 3（Frame 11〜13、37.5〜51.5 秒）— 2026-12-07 採用確定（緩速化 v2・14.0 秒 / 336 コマ、`develop` 反映済み）**
  - **作業ブランチ / 基点コミット**: `codex/opening-scene3` / `d78ebdf7f9bca72b73e15821f71939d50a23f313`（`origin/develop`）
  - **成果物・検証記録**: [完成動画（Drive）](https://drive.google.com/file/d/1mSGffK7YmDaDrYrTg6KGWJx4MOvWy1H9/view?usp=drivesdk) ／ [Scene 3 検証記録（Opus 結果・SHA-256・外部出典）](v4-qa/s03_hunt_moon_sea/review.md) ／ [絵コンテ上下比較](v4-qa/s03_hunt_moon_sea/compare_s03_hunt_moon_sea.jpg) ／ [16 コマコンタクトシート](v4-qa/s03_hunt_moon_sea/master_contact_sheet_16.jpg) ／ [満月フェードイン確認](v4-qa/s03_hunt_moon_sea/moon_fadein_f48_f72.jpg) ／ [S02 終端→S03 冒頭比較](v4-qa/s03_hunt_moon_sea/compare_s02_end_vs_s03_start.jpg) ／ [S03 終端→Frame 14 比較](v4-qa/s03_hunt_moon_sea/compare_s03_end_vs_s04_f14.jpg) ／ [接続用最終フレーム](v4-qa/s03_hunt_moon_sea/scene3_last.png) ／ [終端カメラメタデータ](v4-qa/s03_hunt_moon_sea/endpoint.json)
  - **マスター仕様**: 1920×1080・24fps・**14.0 秒・固有 336/336 コマ**・クレジット焼き込みなしクリーン版（`.previs_colab_dist/s03-master/dear_mars_scene3_1080p_24fps_clean.mp4`、21.36 MiB、SHA-256 `df7b3d83...`）。ユーザー要望を反映し、夜への移行を約 2.4 倍（`f=1..76`、太陽 `f=44` 消去→満月 `f=48..76`）、カメラパン＆ズームを約 1.5〜1.7 倍、満月からの海面引きを約 1.7〜1.9 倍（`f=188..316`＋余韻 `f=316..336`）に緩速化。Opus 5.5（`claude-opus-5-5`）で R1→R2→R3 および v2 緩速ゲート全 4 項目 `PASS` を確認済み。Scene 2 終端→Scene 3 冒頭は 1080p 実測で空 SSIM `0.9664`・中央積雲 SSIM `0.9667`（平均輝度差 `-0.0015`）。Colab セッションは終了済み（アクティブ 0 件確認済み）。
  - [x] **Scene 4 先行準備（研究者 4K PBR 化・Opus 5.5 `PASS`）**: `char_von_braun.glb` のジオメトリ・UV・78 ボーン・法線をビット単位で無改変保持しつつ Tripo Studio MCP で 4K BaseColor/ORM へ張り替えた `char_von_braun_4k.glb`（20.85 MB、SHA-256 `4925f26b...`）を作成。Frame 15/16 比較（[F15/F16](v4-qa/s03_hunt_moon_sea/von_braun_4k_qa/compare_von_braun_f15_f16.jpg) / [寄り・変形](v4-qa/s03_hunt_moon_sea/von_braun_4k_qa/compare_von_braun_closeups.jpg)）とバイナリ同一性証明（[glb_binary_identity.json](v4-qa/s03_hunt_moon_sea/von_braun_4k_qa/glb_binary_identity.json)）で Opus 5.5 `PASS`。
- [x] **Scene 4（Frame 14〜18、51.5〜69.5 秒）— 1080p・24fps マスター完成、統括検証 PASS**
  - **採用マスター** — `v40_11_master1`、制作コード基点 `bd8d8c7`。[採用動画](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view?usp=drivesdk) ／ [Scene 5 引継ぎ](scene5_handoff.md)。
  - **旧 v40_6 マスターの起点（履歴）** — `origin/develop` の `deabd45`。`qa_v40_6` の改版は `4cd23ad` から制作。作業ブランチ `codex/opening-scene4-v40-6`。Terra 6.1 High が制作し、Sol 6.2 Max がレビューする。
  - **前回（`qa_v40_5`）の起点** — `origin/develop` の `a27f1c8`、作業ブランチ `codex/opening-scene4-v40-5`。Terra 6.1 High が作業し、Sol 6.2 Max がレビューする。作業ツリーの既存素材 63 件の SHA-256 照合を再実施。
  - **最終静止画** — `v40_5_final1` の 15 枚・11 ボードは Sol 6.2 Max のレビュー PASS。Scene 3→4 の SSIM `0.972231`、F17→F18 は軸・先端・根元 `0.0 px`・`f331→f332` SSIM `0.984962`。描画後に Colab を停止し、アクティブ 0 件を確認した。 [検証記録 §13](v4-qa/s04_workshop_to_pad/review.md#13-付属品図面と確認用試写qa_v40_5)
  - **完成した試写** — `v40_5_previs3` の `1280×720・12fps・18.00 秒`。216 固有コマをデコードし、MP4 の接続は Scene 3→4 SSIM `0.970155`、`f331→333` `0.982890`。Colab L4 停止後にアクティブ 0 件を確認。 [試写の検証記録](v4-qa/s04_workshop_to_pad/review.md#13-7-完成した試写と実ファイルの検証)
  - **前回（`qa_v40_4`）の起点** — `codex/opening-scene4-v40-4`、`origin/develop` の `b26c7ac`。設計図の向きと天板の木目を修正。
  - **`qa_v40_4` の最終確認** — 全 15 枚とボード 10 点は統括 PASS。F17 → F18 は軸・先端・根元 `0.0 px`、`f331 → f332` の SSIM `0.984789`、Scene 3 → 4 は `0.972236`。 [検証記録 §12](v4-qa/s04_workshop_to_pad/review.md#12-設計図の向きと天板の木目qa_v40_4)
  - **初回の作業ブランチと基点**: `codex/opening-scene4` / `6b44ebf`（`origin/develop`）
  - **人物 v40 統合時の静止画検品資料（`qa_v40_1`）**: [Scene 4 検証記録（`v40`・全履歴・実測値）](v4-qa/s04_workshop_to_pad/review.md) ／ [絵コンテ上下比較（F14〜F18）](v4-qa/s04_workshop_to_pad/compare_s04_workshop_to_pad.jpg) ／ [顔・手・目・髪・VAB 極近接写 6 面](v4-qa/s04_workshop_to_pad/board_closeups.jpg) ／ [F17→F18 遷移 6 段階](v4-qa/s04_workshop_to_pad/board_transition.jpg) ／ 個別キーフレーム（[F14](v4-qa/s04_workshop_to_pad/kf_14_s04_workshop_to_pad.png) / [F15](v4-qa/s04_workshop_to_pad/kf_15_s04_workshop_to_pad.png) / [F16](v4-qa/s04_workshop_to_pad/kf_16_s04_workshop_to_pad.png) / [F17](v4-qa/s04_workshop_to_pad/kf_17_s04_workshop_to_pad.png) / [F18](v4-qa/s04_workshop_to_pad/kf_18_s04_workshop_to_pad.png)）
  - **到達点**: MPFB2 を撤回し Tripo 基準へ完全復帰。ユーザー作成の `char_von_braun_v40`（FBX 27K 頂点・65 ボーン＋8K RGB＋4K Normal/Roughness/Metallic）を専用モジュール `s04_von_braun_v40.py`（`S04_CHARACTER=v40` 既定）で統合し、見開きアニメ目ゼロの自然な伏し目・全手首屈曲 **1.3〜15.4°**・紙面 **1 mm 接地**・4K 鉛筆三指グリップ（仰角 51.5〜51.9°）を達成。あわせて **窓外の夜の海（F14 / F15）** を絵コンテ準拠の深い濃紺＋水平さざ波＋砕ける銀色の月光の道へ抜本刷新し、本棚上段の干渉も解消（F18 大西洋・VAB・マッチカット `0.0 px` / `SSIM=0.9809` 維持）。Colab GPU セッションは終了しアクティブ 0 件を確認済み。
  - **`qa_v40_2`（人物・カメラ班、基点 `deca40a`、統括の目視確認待ち）**: 残作業 1〜5（5 は鉛筆 v3・発射塔 v2 open）を実装し、全 15 枚（kf_14〜18・CU1〜6・EX1〜4）と補助ボードを `v4-qa/s04_workshop_to_pad/qa_v40_2/` に出力した。成果物: [近接写 6 面](v4-qa/s04_workshop_to_pad/qa_v40_2/board_closeups.jpg) ／ [EX1〜4（F14 カメラ・まばたき・視線移動）](v4-qa/s04_workshop_to_pad/qa_v40_2/board_extras.jpg) ／ [まばたき連番 `f=111..120`](v4-qa/s04_workshop_to_pad/qa_v40_2/board_blink_strip.jpg) ／ [絵コンテ上下比較](v4-qa/s04_workshop_to_pad/qa_v40_2/compare_s04_workshop_to_pad.jpg) ／ [F17→F18 遷移](v4-qa/s04_workshop_to_pad/qa_v40_2/board_transition.jpg) ／ [S03 終端 vs S04 冒頭](v4-qa/s04_workshop_to_pad/qa_v40_2/compare_s03_end_vs_s04_start.jpg) ／ [個別キーフレーム F14](v4-qa/s04_workshop_to_pad/qa_v40_2/kf_14_s04_workshop_to_pad.png) / [F15](v4-qa/s04_workshop_to_pad/qa_v40_2/kf_15_s04_workshop_to_pad.png) / [F16](v4-qa/s04_workshop_to_pad/qa_v40_2/kf_16_s04_workshop_to_pad.png) / [F17](v4-qa/s04_workshop_to_pad/qa_v40_2/kf_17_s04_workshop_to_pad.png) / [F18](v4-qa/s04_workshop_to_pad/qa_v40_2/kf_18_s04_workshop_to_pad.png)。詳細・実測値・自己評価・未解決点は [検証記録 §10](v4-qa/s04_workshop_to_pad/review.md#10-人物カメラ残作業-15-の実装qa_v40_2全-15-枚補助ボード統括の目視確認待ち)。残作業 5 の実測: 鉛筆の外形径 8.0 mm（長さ 185.0 mm）、F18 の発射塔は全高 120.0 m・アーム高さ比 `0.3688 / 0.5549 / 0.7397`、マッチカット `0.0 px` / `0.981367`、Scene 3 → 4 シーム `0.972236`（輝度差 `-2.21%`）。月光の道の光量が 2 状態で変わる件（`S04_QA_REQUIRE_GLINT=0.47` で「明るい」状態を選択）は §10-10。
  - **`qa_v40_3`（人物・カメラ班、基点 `deca40a`、統括の目視確認待ち）**: ユーザーの修正 4 点（F14 の右腕・F16 の両腕・紙のくすみ・机の小物 8 点）を実装し、全 15 枚（kf_14〜18・CU1〜6・EX1〜4）と補助ボードを `v4-qa/s04_workshop_to_pad/qa_v40_3/` に出力した（`qa_v40_2/` は比較用に残し、上書きしていない）。成果物: [前後比較（絵コンテ ｜ `qa_v40_2` ｜ `qa_v40_3`、F14〜F17）](v4-qa/s04_workshop_to_pad/qa_v40_3/board_before_after.jpg) ／ [腕の配置（真上から＋肩幅比）](v4-qa/s04_workshop_to_pad/qa_v40_3/board_arms.jpg) ／ [小物の配置（QA カメラ＋本番カメラ）](v4-qa/s04_workshop_to_pad/qa_v40_3/board_props.jpg) ／ [近接写 6 面](v4-qa/s04_workshop_to_pad/qa_v40_3/board_closeups.jpg) ／ [EX1〜4](v4-qa/s04_workshop_to_pad/qa_v40_3/board_extras.jpg) ／ [絵コンテ上下比較](v4-qa/s04_workshop_to_pad/qa_v40_3/compare_s04_workshop_to_pad.jpg) ／ [F17→F18 遷移](v4-qa/s04_workshop_to_pad/qa_v40_3/board_transition.jpg) ／ [S03 終端 vs S04 冒頭](v4-qa/s04_workshop_to_pad/qa_v40_3/compare_s03_end_vs_s04_start.jpg) ／ 個別キーフレーム [F14](v4-qa/s04_workshop_to_pad/qa_v40_3/kf_14_s04_workshop_to_pad.png) / [F15](v4-qa/s04_workshop_to_pad/qa_v40_3/kf_15_s04_workshop_to_pad.png) / [F16](v4-qa/s04_workshop_to_pad/qa_v40_3/kf_16_s04_workshop_to_pad.png) / [F17](v4-qa/s04_workshop_to_pad/qa_v40_3/kf_17_s04_workshop_to_pad.png) / [F18](v4-qa/s04_workshop_to_pad/qa_v40_3/kf_18_s04_workshop_to_pad.png)。詳細・実測値・自己評価・未解決点は [検証記録 §11](v4-qa/s04_workshop_to_pad/review.md#11-ユーザー修正指示-4-点への対応qa_v40_3全-15-枚補助ボード統括の目視確認待ち)。実測: 肘の左右間隔 F14 `1.00`・F16 `1.30` 肩幅、手首屈曲 `<= 15.4°`、紙の中央値 F17 `(227, 195, 153)`、小物 8 点は全て接地で F17 の紙の枠から最短 `40.2 mm`（丸眼鏡）・手首から `0.51 m` 以上、マッチカット `0.0 px` / SSIM `0.989970`、Scene 3 → 4 シーム `0.97223`（輝度差 `-2.21%`）。月光の道の光量が 2 状態で変わる件（`S04_QA_REQUIRE_GLINT=0.47` で「明るい」状態を選択）は §10-10 のまま未解決。
  - [x] **Scene 5 先行準備（極近素材 3 体の 4K PBR 化）**: `prop_f1_engine_bell_4k.glb`・`char_astronaut_apollo_female_4k.glb`・`char_astronaut_apollo_male_4k.glb`（各 4096×4096 BaseColor/ORM・従来 GLB のジオメトリ/UV/法線/78 ボーン完全一致、証明 JSON は [s05_4k_prep/](v4-qa/s04_workshop_to_pad/s05_4k_prep/)）。
  - **旧 `v40_6` マスター成果物（履歴）** — 実 MP4 は 18 秒・全 432 固有コマ。Scene 3 → 4 の原画 SSIM `0.972330`、`f331→f332` の原画 SSIM `0.982238`・投影誤差各 `0.0 px`。採用 MP4 の図面切替は 720p 換算 `0.981336`。 [完成動画（Drive）](https://drive.google.com/file/d/1eF4XwE_jQJi-xPr9r1bjD2KeKiUpxivl/view?usp=drivesdk) ／ [絵コンテ比較](v4-qa/s04_workshop_to_pad/master_1080p/compare_s04_workshop_to_pad.jpg) ／ [終端コマ](v4-qa/s04_workshop_to_pad/master_1080p/scene4_last.png) ／ [終端カメラ](v4-qa/s04_workshop_to_pad/master_1080p/endpoint.json) ／ [制作・検証記録](v4-qa/s04_workshop_to_pad/review.md#15-7-採用マスターの検品と保管)
- [ ] **Scene 5（Frame 19〜22：打ち上げマルチカット）** — [現在地](#scene-5-の現在地) ／ [再開ガイド](scene5_handoff.md) ／ [検証記録](v4-qa/s05_launch_multicut/review.md)。
  - 密閉アポロ船内・Principled Volume 炎＆煙の F-1 5基＆垂直ロケットロード・NASA 地球弧＆S-IVB 分離
- [ ] **Scene 6（Frame 23〜24：CSM＋金箔LM ズームイン→ズームアウト月出現）**
- [ ] **Scene 7（Frame 25〜27：LM 着陸＆月塵→旗立てペア→鏡面ゴールドバイザー反射ピボット）**
  - NASA LRO クレーター地形＆鏡面バイザー正面反射
- [ ] **Scene 8（Frame 28〜32：透過窓 AURORA 操縦席→追い越し回り込み→火星接近→Frame 04 完全対称ブックエンド）**
  - AURORA 窓の透過ガラス分離＆火星スーツ78ボーン変形実証
- [ ] **全編統合レンダリング＆0.1秒刻み最終 QA（`previs_12fps` → `master_1080p`）**

#### 過去の検証記録 — Pass 2 の目視結果

[素材検品](https://drive.google.com/file/d/1_5dEd76z5sHUefH4lh5JgS6tG6pGVUoF/view?usp=drivesdk)、
[Frame 01〜10](https://drive.google.com/file/d/1ceYKQgoEBaEOZ266fJP3Ao-xpCA3VRd-/view?usp=drivesdk)、
[Frame 11〜21](https://drive.google.com/file/d/1veHIrRR99CjDjSmB5NDueoTR4SR1oxVJ/view?usp=drivesdk)、
[Frame 22〜32](https://drive.google.com/file/d/18VR_IVd20B1onacNl7xIFB9pnx5pCSXK/view?usp=drivesdk) を絵コンテと照合した。

| 対象 | 確認結果と Pass 3 での修正点 |
| --- | --- |
| 素材検品4点 | 槍は木柄1本になり、バイザーは素顔を隠している。マンモスの追加眼球2個が頭部から離れて浮く。火星スーツの着座姿勢とバイザーの地球反射は画像から確認できなかった。 |
| Frame 01〜10 | Frame 01 に船と火星が映る。Frame 04 の火星は画面の上下で切れ、Frame 05 は発光が強く赤い地表が消える。Frame 08 はマンモスの脚が高く、Frame 09 で狩人が1人しか画角に入らない。 |
| Frame 11〜17 | 月の黒い四角は解消した。月面の大きなクレーター、海の波と反射、設計者の手元が絵コンテに届いていない。Frame 17 で設計図のロケットは縦向きになったが、先端と下端が画面端に寄る。 |
| Frame 18〜24 | Frame 18 の発射塔は赤い骨組みが見える。設計図との軸・高さ合わせと海岸の構図が残る。Frame 19 は2人目が大きく画角外に出ている。Frame 20〜21 は炎・煙の白飛びが強い。Frame 22 の地球は直線的な青い面に見え、Frame 24 の月は小さな円盤で機体の影が目立つ。 |
| Frame 25〜32 | 月面の丸いタイル模様は解消した。Frame 26 は旗が2人目を隠し、Frame 27 はバイザー上部が画角外。Frame 28 は暗く、操縦席窓とパイロットを読み取れない。Frame 29 では船体の照明を確認できた。Frame 32 は Frame 04 と火星の陰影・画面内の機体の位置が異なる。 |

機体や人物の画角、眼球と接地、火星発光と打ち上げの露出、Frame 28 の窓を優先して調整する。
カメラ境界の連続性、Frame 17→18 の軸誤差の計測、0.1秒刻みの動きの検証は次段階。

---

## 3. 制作の再開ガイド

`origin/develop` のこのファイルから対象シーンを選び、制作ガイドと検証記録へ進む。 [プロジェクトメモリ](../project-memory.md) に採用済みの方針を記録する。

### 3-1. 制作を再開する

1. `origin/develop` から対象シーンの worktree を作る。[制作フロー](codex_scene_workflow.md) と直前シーンの完成動画を確認する。
2. [制作資産の配置と復元](render-inputs.md) に従って対象シーンに必要なモデルを揃える。レンダー用 ZIP は作業ツリーから生成する。
3. Colab L4（または T4）で絵コンテと静止画を比較し、Opus 5.5 のレビューを通したうえで **`720p × 12fps`（`previs_12fps`）の確認用通し試写** を作成してユーザーへ提示する。**ユーザーの確認・承認が出るまでは `1080p × 24fps` マスターを描画しない**（確認待ちの間は Colab GPU を停止する）。承認後に `1080p × 24fps` マスターを描画する。
4. 前後の接続と成果物を検品し、Colab セッションを終了する。このファイルの進捗と検証記録のリンクを更新する。全編の現行尺は 101.5 秒、24fps で 2,436 コマ。

### 3-2. 過去の Pass 2 の再現環境

当時の結果は [Drive の out_v4_p2](https://drive.google.com/drive/folders/1cEktGlZUsMRx2CXYCMX3gGSiC5B6pl3u) と [Colab ノートブック](https://colab.research.google.com/drive/1nLNd9QSXwjhHgEiCJdjvkI4P2ejhk1rA) に保管。現在の採用データは上の手順を使う。

### 3-3. 既知の技術知見（再調査不要のメモ）
- **Tripo モデルの向き**: 全 6 体の二足キャラおよびマンモスは Blender 読込時に **`+X` が正面**（`+Y`=左、`+Z`=上）。ポーズ設定は必ず `v4/blender_common.py` の `pose_tripo_biped()`（キャラ空間クォータニオン射影・ボーンロール差吸収済み）を使う。
- **大容量 GLB と meshopt 対策**: 生 Tripo GLB（1〜2.5M 頂点・`EXT_meshopt_compression`）は直接使わず、`prepare_tripo_for_blender.mjs` で変換済みの純粋 glTF 2.0（`tripo_blender/` / `tripo_v4_assets.zip`・約 190k 三角形/体・2K PBR ＆ボーン完全保持）を使う。
- **月のテクスチャ** 旧 `assets/planets/moon.jpg` は黒背景付きの正方形写真で、UV 球や月面タイルへ貼ると黒枠・白丸模様が出る。Scene 3 の満月は [再開ガイド](scene3_handoff.md) に沿って NASA LRO の正距円筒色・標高マップを使う。Scene 7 の既存の月面レゴリスはプロシージャルシェーダーを維持する。
- **旧マンモスの接地＆眼球**: 共通の `anim_mammoth_run.glb` を旧シーンで適用する場合は必ず `strip_location=True`（glTF ルート高さの 5.2 倍浮き防止）、眼球は `CHILD_OF` コンストレイントで `tripo::Head_2` に追従させる。
- **火星スーツ 78 ボーン転写**: `char_astronaut_mars_future.glb` は `transfer_mars_astronaut_rig()` でアポロ男性の骨格・ウェイトをワールド空間 `DATA_TRANSFER`（`use_object_transform=True`）により 0 クレジット転写する。

### 3-4. エージェントからの実行方式

- OP の反復レンダーには Google 公式の **Colab CLI** が第一候補。初回に Google 認証を済ませ、`colab new` で GPU を確保し、`colab exec -f` で Blender を起動する。Drive の ZIP とキャッシュは `colab drivemount` で再利用できる。マウント時に別途同意を求められる場合がある。出力の回収には `colab download`、終了ログの保存には `colab log`、起動した GPU の解放には `colab stop` を使う。Scene 1・2 の制作で OAuth2 認証とシーン別ハーネスを使用済み。 [公式 CLI](https://github.com/googlecolab/google-colab-cli)
- **Colab MCP** はローカルの対応クライアントを、開いているブラウザの Colab ノートに接続する。ノートでセルを追加・実行しながら対話的に調整する用途に向く。利用中の環境では Colab 専用コネクタは見つからなかった。 [公式 MCP](https://github.com/googlecolab/colab-mcp)
- **Colab Enterprise** は Google Cloud プロジェクトのランタイムで `gcloud colab executions` や API からジョブを実行し、Cloud Storage に結果を保存できる。既存の Drive と個人 Colab を使う今回の制作では、CLI の短い GPU 試走を先に検討する。 [Enterprise の公式手順](https://docs.cloud.google.com/colab/docs/schedule-notebook-run)

---

## 4. 制約・未実施チェックの記録

- アプリ本体（`lib/`, `test/`, `pubspec.yaml`, `assets/`）および元ブランチの未コミット変更は非変更。
- 取り込み時に Python 29 ファイルの構文、8 シーン・32 コマのドライラン、映像検品ツールのテスト 10 件を確認した。
- 共通モデル ZIP は Drive の実データと 32 ファイルを照合した。追加 ZIP の 4 ファイルを合わせ、復元後の SHA-256 照合と作業ツリーからの Scene 2・3 の梱包を確認した。
- Scene 2 コード ZIP は採用版と同じ 61 ファイル構成で、差分は梱包手順と旧マンモスのカタログ項目の整理。Colab での採用版再レンダーと iOS/Android 実機検証は今回の取り込みでは未実施。
- 2026-12-07 Scene 3 採用版（v2 緩速化 14.0 秒 / 336 コマ）完走時：Python 31 ファイル構文・`preflight`・`dry_run`・`previs_v4_code.zip` 全 63 ファイル SHA-256 完全一致・`s03_from_base.patch`（33 ファイル）のクリーン基点 `git apply --check --binary`・1080p 固有 336 コマ・Google Drive 保管・Colab アクティブ 0 件を確認済み。アプリ本体非変更のため `bash tools/check.sh` と iOS/Android 実機検証は未実施（詳細は [Scene 3 検証記録](v4-qa/s03_hunt_moon_sea/review.md)）。
