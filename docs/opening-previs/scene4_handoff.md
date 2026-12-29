# Dear Mars OP Scene 4 の制作・再開ガイド

> **旧絵コンテ v4 の Scene 4。** 以下の「現在地」「残作業」と再開用の依頼文は当時の記録。設計図から発射場への転換は[絵コンテ v5 への移行](decisions.md#採用済み)で変更した。V7 の第4章は[左手と製図](../../tools/previs_onecut/retake_v7/workshop/README.md)、[発射場へのつなぎ](../../tools/previs_onecut/retake_v7/README.md#図面から海辺の発射場へ)、[OP の進捗](TASKS.md)を参照。

## 現在地と再開手順

> 2026-12-11 の単独版の採用時点。研究者はユーザー作成の `char_von_braun_v40`（`S04_CHARACTER=v40`）を使用した。

### 現在地

- **2026-12-11 Scene 4 ユーザー採用確定・次は Scene 5** — ユーザーが全編を確認し完成・採用を明示。採用版は [v40_11 1080p・24fps 全尺](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view?usp=drivesdk)、18秒・432固有コマ、SHA-256 `29fa130459145785a592e84db9b068e90d58c2dca88343ede3c3b2b76e58a0b2`。Scene 5 は未完了で、[Scene 5 制作ガイド](scenes/scene5.md) と [採用終端・引継ZIP](https://drive.google.com/file/d/117_TFBcOpDp2O10BWD8X2cZc-PgEKDBH/view?usp=drivesdk) を参照する。ZIP SHA-256 `b02911606e260e8917087eec27fc3f0f9dd577866b842ec621eed04be86af6eb`。今回の Scene 5 制作・描画は未実施。

以下は各制作時点の履歴で、確認待ち等の記述は当時の状態。最新の採用状態は上段を参照。

- **2026-12-11 1080p・24fps 全尺マスター完成時の記録** — 承認済みの158.20mmの鉛筆動作を反映した Scene 4 全尺を制作。`v40_11_master1` は1920×1080・24fps・18秒・432固有コマ、Sol 6.2 Max が実動画の全編を PASS。Drive SHA と L4 停止を確認。[全尺を見る](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view?usp=drivesdk) ／ [検証 §21-2](v4-qa/s04_workshop_to_pad/review.md#21-2-完成マスターと検証)。過去のマスターは別に保持。

- **制作途中の検証** — `v40_11_master1` は同一プロセスの f001 月光 raw 0.515980・補正後0.515822で通過。Scene 3終端→f001原画SSIM 0.972308（720換算）、投影3点各0.0px。f031〜033の海面補正終了、f105/110の左腕、f145/154の鉛筆拾い、f217/231/245/250の長い一筆と芯上げは Sol 6.2 Max の実1080先行確認 PASS。最終動画・f331/332・L4停止はまだ未確認。

- **2026-12-11 1080p・24fps 全尺の着手時記録** — ユーザーが約4倍の鉛筆動作を承認し、Scene 4 全尺を通しで確認したいと依頼。承認済み `bd8d8c7`、v40・素材66件・既存マスター設定で f001〜432 のネイティブ1080pを制作する。結果の検証・Drive保存・L4停止は上段に記録。 [制作記録 §21](v4-qa/s04_workshop_to_pad/review.md#21-承認済み鉛筆動作を反映した全尺マスター)

- **2026-12-11 鉛筆の長いストローク・ユーザー確認待ち** — ユーザーの「今の4倍ぐらい定規に沿って上に」に対応。既存カメラが動く f216〜246 で左手の定規を固定し、右の芯を158.20mm（前回39.55mmの4倍）進めて上げる。紙に線は残さない。720p・12fps、2.17秒の短尺は Sol 6.2 Max が実動画で PASS。Drive SHA と L4 停止を確認。[短尺を見る](https://drive.google.com/file/d/10bV-G0AlITiGprrH1_HQoBJwxdNqepjX/view?usp=drivesdk) ／ [検証 §20](v4-qa/s04_workshop_to_pad/review.md#20-定規に沿う長い鉛筆ストローク)。新規全尺・1080p は未描画。

- **2026-12-11 カメラ移動中の鉛筆動作・ユーザー確認待ち** — 既存カメラを維持し、f216〜246 の移動中に鉛筆を定規に沿って左手から離れる方向へ39.55mm進め、直後に芯を上げる。左手の定規固定を維持し、紙に線は残さない。f207〜257 の720p・12fps短尺を Sol 6.2 Max が実動画で PASS、Drive SHA と L4 停止を確認。[短尺を見る](https://drive.google.com/file/d/1GGpPtrL9ZWKNN_NajHa1D-6prqiPdA4f/view?usp=drivesdk) ／ [検証 §19](v4-qa/s04_workshop_to_pad/review.md#19-カメラ移動中の鉛筆動作)。旧全尺・1080pは別に保持し、今回新規描画していない。

- **2026-12-11 鉛筆ストローク短尺完成・ユーザー確認待ち** — 既存カメラの f248〜262 で右手の鉛筆を定規に沿って一方向へ39.55mm動かし、その後すぐ芯を上げる。左手は定規を固定、紙に線は残さない。f231〜275 の720p・12fps短尺は Sol 6.2 Max の実動画レビューPASS、Drive SHA と L4 停止を確認。[短尺を見る](https://drive.google.com/file/d/1S0guxeLUAklccmmC53yp90XruX1HW5Sh/view?usp=drivesdk) ／ [検証 §18](v4-qa/s04_workshop_to_pad/review.md#18-鉛筆ストロークの視認性改善)。旧全尺・1080pは別途保持、今回新規描画していない。

- **2026-12-11 描線動作の短尺完成・ユーザー確認待ち** — 定規を左手で固定し、右手の芯が定規に沿って39.55mm動き、紙から離れる現行画角の4.75秒短尺。紙に線は追加しない。Sol 6.2 Max が実MP4を PASS、57固有コマ・接触・Drive SHA・L4停止を確認。[短尺試写](https://drive.google.com/file/d/1XI6IUJsVYMbeO3-32ulABaSPnkw09YkU/view?usp=drivesdk) ／ [検証 §17](v4-qa/s04_workshop_to_pad/review.md#17-定規に沿う鉛筆動作の短尺)。前の全尺や1080pは再描画せず履歴として保持。

- **2026-12-11 腕の修正・全尺試写 PASS、ユーザー確認待ち** — `qa_v40_7` の左腕離脱・製図姿勢を修正し、旧版 f100〜120 と新版の実24fps連番、f154〜178、低い左右別角を Sol 6.2 Max が確認して PASS。変形メッシュの f92〜331 と f100〜141 の半コマで手・前腕と胴の干渉、左右腕、机との接触を検査。布同士の接触と頬杖の顎接触は残るため [§16-2](v4-qa/s04_workshop_to_pad/review.md#16-2-修正と短区間の検証) を参照。L4 は短尺回収後に停止し、別セッションの `v40_7_previs1` で 720p・12fps 全尺を完成。全216固有コマと両接続を確認し統括 PASS、Drive の SHA-256 と L4 停止も確認した。[試写を見る](https://drive.google.com/file/d/1YWPrMb5Ll2TRpj7FcDULTdeoORIO5uST/view?usp=drivesdk)。ユーザー確認待ちであり、新規1080pは作らない。

- **2026-12-11 追加指示・作業中** — 完成マスターの書き始めで左手が体に埋まり、腕が回転して不自然というユーザー指摘を受け、人体の可動域と実演を参照して修正中。描線中は定規を固定しつつ、肩・肘・体幹・手指は自然に動かす。旧マスターの `f103〜113` で袖の裂けと掌の急回転を確認。`35f4647` 起点、Terra 6.1 High が実装、Sol 6.2 Max が統括。短い問題区間を確認後に 720p・12fps 全尺を制作し、今回 1080p は再制作しない。天板だけでなく胴体と腕・手の交差を全対象コマで検査する。 [調査と検証 §16](v4-qa/s04_workshop_to_pad/review.md#16-左腕と製図動作の追加修正)
- **2026-12-11 時点の現在地（1080p・24fps マスター完成）** — ユーザーが `qa_v40_6` の再試写を承認し、Terra 6.1 High が Colab L4 で `v40_6_master4` を制作した。`1920×1080・24fps・18 秒` の採用 MP4 は全 432 固有コマ。Sol 6.2 Max の独立検証は PASS。使用した Colab は停止済み。 [完成動画（Drive）](https://drive.google.com/file/d/1eF4XwE_jQJi-xPr9r1bjD2KeKiUpxivl/view?usp=drivesdk) ／ [マスター検証記録](v4-qa/s04_workshop_to_pad/review.md#15-7-採用マスターの検品と保管)
- **承認された改版** — 月を眺める横顔、机に置いた右拳、画角外の左肘、右奥の本二冊、窓枠が見えてから立ち上がる人物の反射を収録。定規と鉛筆の順序を分け、製図中は左手で定規を止める。Sol 6.2 Max が静止画と実試写を確認し PASS。腕と手は `f92〜316` の全 225 コマで天板への貫通ゼロ。既存の天板裏と胴・衣服の重なりは天板が遮る。 [改版の検証 §14](v4-qa/s04_workshop_to_pad/review.md#14-試写を受けたカメラと製図動作の修正qa_v40_6)
- **旧 `v40_6` 完成資料（履歴）** — Scene 3 → 4 の原画 SSIM `0.972330`。図面から実機への切替は原画 SSIM `0.982238`、投影誤差各 `0.0 px`。採用 MP4 は 720p 換算 `0.981336`、1080p デコード `0.978871`。Scene 5 はブロック B へのハードカットでつなぐ。 [キーフレームと比較ボード](v4-qa/s04_workshop_to_pad/master_1080p/) ／ [接続用 f432](v4-qa/s04_workshop_to_pad/master_1080p/scene4_last.png) ／ [終端 JSON](v4-qa/s04_workshop_to_pad/master_1080p/endpoint.json) ／ [検証 ZIP（Drive）](https://drive.google.com/file/d/113AqeP5YJTJEOmFqpxqkukU-V4uU-XVE/view?usp=drivesdk)
- **再制作手順** — 素材 66 件を SHA-256 で照合し、`run_s04_stills_colab.sh setup L4` で Blender と FFmpeg を準備。採用の書き出しを再現する入口は `35385c3`。`S04_CHARACTER=v40 S04_ENV="S04_QA_REQUIRE_GLINT=0.47" bash tools/previs_onecut/v4/run_s04_stills_colab.sh master <run名>` から描画し、先頭 1080p コマの補正前後で月光 `0.47` 以上を確認する。FFmpeg は `zscale` が必要。描画と回収が終わったら `stop` し、アクティブ 0 件を確認する。 [制作コード ZIP（Drive）](https://drive.google.com/file/d/1gPkkJ1T4PjFGXeJ5Ib0j9bdofkgIG1mw/view?usp=drivesdk)
- **2026-12-10 時点の現在地（`qa_v40_5` と 720p 試写・ユーザー確認待ち）** — `origin/develop` の `a27f1c8` を起点に、Terra 6.1 High が主図面の下に通信アンテナ取付台・計器取付枠・点検カバーの図面を追加した。素材 66 件は Drive と SHA-256 照合。静止画全 15 枚と補助ボード 11 点は Sol 6.2 Max が目視し PASS。追加の指示に従って `v40_5_previs3` の `1280×720・12fps` 試写を完成させた。 [試写の検証記録](v4-qa/s04_workshop_to_pad/review.md#13-7-完成した試写と実ファイルの検証)
- **試写の保管先** — `.previs_colab_dist/s04-stills/v40_5_previs3/dear_mars_scene4_720p_12fps_previs.mp4`。`18.00 秒`、`216` 固有コマ、H.264。静止画の F17→F18 は各 `0.0 px`・SSIM `0.984962`、MP4 は Scene 3→4 `0.970155`・`f331→333` `0.982890`。回収後に GPU を停止し、アクティブ 0 件を確認した。
- **描画条件** — 先頭の実 `f=1` で月光が `0.47` を通過したプロセスを採用。冒頭 `f1〜31` と切り替え前後 `f303〜351` は静止画相当 `96 spp`、通常 `16 spp` へ段階的に切り替えた。試写の冒頭の生画像は Scene 3 に対して SSIM `0.972232`。
- **2026-12-10 の引き継ぎ時点（`qa_v40_3`）**: 最新の静止画は **`qa_v40_3`**（全 15 枚と補助ボード、develop `c48f375` に push 済み）。ユーザーの修正指示 4 点（F14 の右腕を肩幅に・F16 の両腕バランス・紙のくすみ・机の小物 8 点）を反映済みで、ユーザーに提示した。ユーザーの追加指示を上段の `qa_v40_4` 着手欄へ記録した。理由と実測は [検証記録 §11](v4-qa/s04_workshop_to_pad/review.md#11-ユーザー修正指示-4-点への対応qa_v40_3全-15-枚補助ボード統括の目視確認待ち)、前後比較は [board_before_after](v4-qa/s04_workshop_to_pad/qa_v40_3/board_before_after.jpg)。独立 Opus 5.5 レビューはトークン節約のためユーザー方針で省略し、統括の目視確認だけでユーザーへ返している。**統括が把握している残差**: (a) F14 の右手は人物の腕が短く絵コンテの位置まで届かない（腕を伸ばすのは人物の改変なので要相談）、(b) F14 の右肘・袖が f=92〜100 に天板へ最大 24 mm 沈む（どのカメラにも映らない。直すなら右肘目標を約 2.5 cm 上げる）、(c) F16 の左手が「STA 2184.0」の一部を隠す、(d) F16 の紙がランプ光で黄土色に寄る（`BP_PAPER_TINT` 1 定数で調整可）、(e) 寄り（CU1・CU5）で髪がまだ彫刻的に硬い（直すならメッシュ側）、(f) 虫眼鏡の柄が F16 で髪に接する（髪の陰で見えない）、(g) 机の補助光 `WS_Light_DeskFill` / `WS_Light_DeskGlint` は動画での見え方が未確認。**動画の描画前に、Scene 3 → 4 の月光の道の光量がプロセスごとに 2 状態で変わる件（検証記録 §10-10）への対処を決める**（静止画は `S04_QA_REQUIRE_GLINT=0.47` で明るい状態が出るまでリトライ。動画スクリプトには未実装）。素材（鉛筆 v3・発射塔 v2 / v2 open・机の小物 8 点を含む 63 ファイル）は Drive の tripo_blender に保存・照合済み。`qa_v40_3` の静止画そのものは Drive 未保存（develop にはある）。動画（`720p × 12fps` / `1080p × 24fps`）は**静止画承認まで描画しない**。
- 研究者モデル: `S04_CHARACTER=v40`（既定）。読込・シェーダーは `tools/previs_onecut/v4/s04_von_braun_v40.py`。
  - 素材の入手元は [Google Drive char_von_braun_v40](https://drive.google.com/drive/folders/1ZUwUcHhsfcce2ugRGmSERkrG45wSk8lp)（FBX＋65 ボーンのリグ＋`.fbm/` 内の 8K RGB と 4K Normal / Roughness / Metallic）。Git 管理外なので `tools/previs_onecut/assets/tripo_blender/char_von_braun_v40/` に配置する。
  - FBX SHA-256: `6abaa6385fec4377d93622713c288c3a957b3c79c94350a830a52313fd5c8075`
- **MPFB2 版の研究者は破棄済み**（`S04_CHARACTER=mpfb` に戻さない）。人物の造形・顔・髪・服・構図は絵コンテ v4（`frame_14..18.png`）が正。Civilization VI OP の参考画像は肌・材質・色調・明暗の参考に限る。
- **素材の取得**: `tools/previs_onecut/assets/tripo_blender/` は Git 管理外。全ファイルを [Drive の tripo_blender フォルダ](https://drive.google.com/drive/folders/12Mm3NQE0_ubIbOD3INj_l_15t8KwwpC7)（`Dear Mars/Assets/3Dモデル/tripo_blender/`）に同じ構成で置いてある。取得・照合・更新の手順は [制作資産と復元手順](render-inputs.md#tripo--blender-用モデル一式google-drive-の写し最優先の取得元) を参照し、作業前に `shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` で照合する。
- Tripo 新規素材:
  - 鉛筆 v2: task `01a2593f-7ac3-76b9-a6c5-a4442ef1916d` / model `01a25940-aaa7-7e44-a280-27740c9ded2b` → `prop_drafting_pencil_v2_4k.glb`（SHA-256 `9baeae622667defc84b445a0aab2d6495c19b8322b521de70113905ff2cbfe47`）。**軸の下側に金色の小さな突起が 4 つ出る不具合あり**（プロンプトの「金箔の刻印」が原因）。刻印の指定を外して再生成した **v3（`prop_drafting_pencil_v3_4k.glb`）に置き換え済み**（`qa_v40_2` の F15 / F16 で使用）。
  - 赤い発射塔（LUT）: task `01a2593f-7df4-71e3-b307-56cb8e572a0d` / model `01a25942-4f2c-7a33-b128-ddee8ff0962e` → `prop_saturn_v_lut_4k.glb`（展開済み、SHA-256 `4bed317f9e339c31034399b03075d6b04843a128dd5f54df7a7073af0d595757`）。赤い鉄骨・3 本のスイングアームの質感は良いが、実物より**ずんぐりした縦横比**。再生成した **v2 の内部コア除去版（`prop_saturn_v_lut_v2_open_4k.glb`）に置き換え済み**（`qa_v40_2` の F18 で使用）。
  - meshopt 圧縮の GLB は `npx -y @gltf-transform/cli dequantize in.glb out.glb` で展開する（出力名は必ず `.glb`）。
- Claude Code の 5 時間上限は 17:00 JST に解除済みの見込み。

### 残作業（ユーザー指摘 2026-12-09、この順で実施）

1. **F14 の頬杖とカメラワーク**: 頬杖は肘を机につくイメージ。寄りなら違和感がないので、肘が机についていなくても不自然に見えないカメラワーク・構図に直す（Scene 3 からの接続 `f=1..16` は崩さない）。
   - **実装済み（`qa_v40_2`）**: ポーズ主体で肘を机につけ（骨盤 `-0.085 m`、脊柱前傾 `10° / 14° / 12°`、肘の極ベクトル）、カメラは `f=16` 以降だけ約 3° 振り直した（`F14_AIM_SHIFT`、`f<=16` は不変）。あわせて Scene 3 終端 → Scene 4 冒頭のシームを SSIM `0.821454`（基点コード）→ `0.972236` に修復した。理由と実測は検証記録 §10-2・§10-3。
2. **もみあげ・髪と頭の境界**（`CU1` / `CU2`）の違和感をなくす。
   - **実装済み（`qa_v40_2`）**: 髪と肌の分類境界のソフト化、`S04_HairDepth` による縁のフェード、淡色外れ値の補正、淡色の頭部ポリゴン 79 面の髪クラスへの昇格。拡大時にもみあげ先端と耳後ろの細い縁が残る（メッシュ側の対処が必要なら相談）。
3. **毛束感**: `v40` の波打つシルエットを保ったまま毛束感を出す（外へ突き出るトゲ状の毛束は禁止。過去の失敗例）。
   - **実装済み（`qa_v40_2`）**: ジオメトリは変えず、アルベドから焼いた毛筋・束・方向のマップで凹凸・色・粗さ・異方性スペキュラを加えた。88 mm の `CU5` ではやや彫り込み気味。
4. **表情とまばたき**: 動きに合わせて細かな表情変化とまばたきを入れる（F14 で思索 → 視線移動とまばたき → F15〜F16 で製図に集中）。
   - **実装済み（`qa_v40_2`）**: フレーム番号から決定的に生成（まばたき `70 / 112 / 198 / 262 / 304`、視線移動 `118〜130`、集中の下まぶた・眉は `100〜164`）。シェーダー層（描かれた目の視線ワープとまぶた）とシェイプキー `Expr_Blink` / `Expr_Focus`（`1.4 mm` / `1.1 mm`）の 2 層。動きとしての確認は動画で行う。
5. **鉛筆と赤い発射塔を Tripo で作り直して差し替える**: 鉛筆は F15 / F16、発射塔は F18 に配置。F17→F18 のマッチカットは `0.0 px`・`SSIM >= 0.98` を維持する。
   - **実装済み（`qa_v40_2`）**: 鉛筆は `prop_drafting_pencil_v3_4k.glb`（外形径 8.0 mm・全長 185.0 mm、把持・仰角・接地は不変）、発射塔は `prop_saturn_v_lut_v2_open_4k.glb`（全高 120.0 m、アームの全高比 `0.3688 / 0.5549 / 0.7397`、ロケット側へ張り出す）。全 15 枚を描き直し、F17 → F18 は `0.0 px` / `0.981367`、Scene 3 → 4 のシームは `0.972236`。詳細は検証記録 §10-10。
   - **注意（動画の描画前に要判断）**: ハンドオーバーの月光の道（`f<=72`）の明るさが、プロセスごとに 2 状態（`6/7` 倍）で変わる。静止画は `S04_ENV="S04_QA_REQUIRE_GLINT=0.47"` を付けて「明るい」状態のプロセスが出るまで繰り返した。動画の描画スクリプトには同じ確認がない。

### ユーザー修正指示 4 点（2026-12-10、`qa_v40_2` を見て）— 実装済み（`qa_v40_3`）

原文の要旨は [project-memory.md](../project-memory.md)。理由・実測・残差は [検証記録 §11](v4-qa/s04_workshop_to_pad/review.md#11-ユーザー修正指示-4-点への対応qa_v40_3全-15-枚補助ボード統括の目視確認待ち)。

1. **F14 頬杖の右手**: 絵コンテより内側で不自然（腕は肩幅くらいに広げるイメージ）。
   - **実装済み（`qa_v40_3`）**: 右腕を、固定の机座標ではなく人物の肩幅から組み立てる（`s04_workshop.py` の `F14_RIGHT_ARM`。右肘を左肘から肩幅 × `1.00` 離し、前腕を体の中心へ `30°`）。肘の左右間隔は肩幅比 `1.00`（以前 `0.43`）、右手首は左より外 `+0.48`（以前 `-0.25`）、右手は紙に接地、手首屈曲 `13.0°`。**残差**: この人物の腕は短い（到達 約 `0.47 m`）ため、絵コンテの右手の位置までは届かない。右肘・袖が `f=92〜100` に天板へ最大 `24.1 mm` 沈む（映らない。直すなら右肘の目標を約 `2.5 cm` 上げる、未実施）。
2. **F16 左肩越しの両腕のバランス**: 肩幅くらいに広げて配置し直す。
   - **実装済み（`qa_v40_3`）**: `F16_ARMS` の手首・肘の目標を体に対して左右対称に置き直した（肘 `1.30`・手首 `1.03` 肩幅）。鉛筆の握り・定規押さえ・紙接触・手首屈曲 `<= 15.4°` は維持。左肘の浮きは `+105.1 mm` → `+13.8 mm`。**残差**: 左手が「STA 2184.0」の一部と画面下端の手首を隠す。
3. **設計図の紙が白すぎる**: 時代背景もあるので、もう少しくすんだ色にする。
   - **実装済み（`qa_v40_3`）**: `BP_PAPER_TINT = (0.72, 0.76, 0.64)` と経年のムラ・縁の褐変を、3D の紙（F15 / F16 / F17）と `f=332` の重ね紙で共通の定義にした。F17 の紙の中央値 `(236, 209, 178)` → `(227, 195, 153)`（絵コンテ `(253, 212, 162)`）。F17 → F18 は `0.0 px` / SSIM `0.989970`。**残差**: F16 の紙はランプ光で黄土色に寄る（B/R 比 `0.46`）。濃さは `BP_PAPER_TINT` の 1 定数で調整できる。
4. **机の上の小物が寂しい**: コンパス・設計図を書く道具・メガネなどを置く（Tripo でも高品質なフリー素材でもよい）。
   - **実装済み（`qa_v40_3`）**: 下の小物 8 点を組み込んだ（配置は小物班の案どおり）。補助光とグリント光を足した。詳細は下の節と [検証記録 §11-2 (4)](v4-qa/s04_workshop_to_pad/review.md#4-机の小物-8-点の組み込み)。

その後、全 15 枚の静止画を Colab で描画し、統括が目視 → ユーザーに静止画で確認を依頼する（残作業 1〜5 を入れた `qa_v40_2` と、ユーザー修正 4 点を入れた `qa_v40_3` は Colab L4 で描画済み。独立 Opus レビューは `qa_v40_2` のユーザー方針で省略）。静止画の再描画は `bash tools/previs_onecut/v4/run_s04_stills_colab.sh setup L4` → `render <run名>` → `s04_stills_boards.py`（`--before-dir` に前回の出力先を渡すと前後比較ボードも出る。手順は検証記録 §10-1・§11-1）。承認後に `720p × 12fps` 試写、さらに承認後に `1080p × 24fps` マスターを描画する。

### 机の小物 8 点の素材と配置案（2026-12-10・小物班）— `qa_v40_3` で組み込み済み

ユーザー依頼（机の上の小物が寂しいので、コンパス・設計書を書く道具・メガネなどを置く。Tripo で作っても、高品質なフリー素材を使ってもよい）に対し、素材 8 点を用意した。**シーンへの組み込みと全 15 枚の描き直しは `qa_v40_3` で実施済み**（組み込み後に 1 回だけ描き直す方針どおり。`qa_v40_2` の静止画は上書きしていない。結果は [検証記録 §11-2 (4)](v4-qa/s04_workshop_to_pad/review.md#4-机の小物-8-点の組み込み)）。以下は小物班が用意した時点の記録で、各項目の末尾に組み込み後の状況を足した。出典・ライセンス・SHA-256・実寸は [制作資産](render-inputs.md#scene-4-で現在使用準備中の主な素材) の表と共通事項に記録した。プレビュー画像は `.previs_colab_dist/s04-asset-previews/` の `props_<名前>_4views.png`（8 点の 4 面図）、`props_overview_realscale.png`（実寸比較）、`props_placement_mock_F14.png` / `F15` / `F16`（`qa_v40_2` のキーフレームへ載せた配置合成）、`props_placement_plan.png`（机の上面図）。

**配置案**（Workshop-local の机上の XY [m]。原点は外形の中心、`z = DESK_TOP_Z = 0.78` に接地。yaw は +Z まわりの反時計回りで、ファイルの長辺（+X）が回る。「F17 の紙枠から」は回転した外形から設計図の紙枠までの最短距離）:

| 小物（ファイル名の `prop_` と `.glb` を略） | X | Y | yaw | 映るカット（外形のピクセル幅 × 高さ、1280 px 基準） | F17 の紙枠から |
| --- | --- | --- | --- | --- | --- |
| コンパス（`drafting_compass_4k`）。Forma 製の簡易コンパスは撤去済み | -0.635 | 0.235 | 18 | F14 132×55、F16 119×75（F15 は左下の隅にほぼ映らない） | 42 mm |
| 分度器（`protractor_4k`） | -0.90 | 0.30 | 20 | F14 148×47（左下）、F16 123×60 | 288 mm |
| 製図ペン（`technical_pen_4k`） | -0.64 | 0.835 | 75 | F14 45×25、F15 73×37、F16 77×26 | 112 mm |
| インク瓶（`ink_bottle_4k`） | -0.585 | 0.925 | 0 | F14 24×35、F15 37×48、F16 35×48 | 94 mm |
| ペン立てと消しゴム（`pencil_cup_2k`） | -0.55 | 1.07 | 0 | F14 76×98、F15 113×132、F16 109×152 | 201 mm |
| 丸眼鏡（`round_spectacles_4k`） | -0.38 | 0.95 | 20 | F14 89×43、F15 121×62、F16 130×90 | 32 mm |
| 虫眼鏡（`magnifying_glass_4k`）。レンズが −X、柄が +X になる | -0.17 | 1.12 | 186 | F14 123×26、F15 164×38、F16 197×110 | 219 mm |
| 三角定規 2 枚（`set_squares_4k`）。0.88 倍（長辺 220 mm）で使う | -0.30 | 0.0695 | 0 | F16 のみ（170×156）。F14 / F15 には映らない | 132 mm |

- **考え方**: 机の奥の帯（X −0.6〜−0.2、Y 0.85 以上）に、F14 / F15 / F16 の全部に映る小物（ペン立て・インク瓶・製図ペン・丸眼鏡・虫眼鏡）をまとめた。光だまり（マグ・計算尺の周り）の縁、計算尺の手前にコンパスを、その左の暗がりに分度器を置く。手前（Y 0.15 未満）は F16 にしか映らないので三角定規だけ置いた。見映えの優先度は、ペン立て・丸眼鏡・コンパス → 三角定規・虫眼鏡 → 製図ペンとインク瓶 → 分度器の順。
- **F17 の守り方**: F17 は紙そのものが画面全体で、F17 → F18 の入れ替えはカメラ固定のクリーン画像を使う。そのため紙の上・縁・周囲に小物を置かない（紙枠は X −0.52〜0.48、Y 0.26〜0.82。全小物をその外に置き、最も近い丸眼鏡でも 32 mm 離れている）。鉛筆・真鍮定規・両手の動線（右奥〜右前）にも掛からない。
- **三角定規を 0.88 倍にする理由**: 等倍だと外形の奥行き 0.130 m が、机の前縁の面取り（8 mm）から F14 の画面下端（Y 約 0.13）までの 0.12 m ほどの帯に収まらない。`Y = 0.066` の等倍では F14 の最下行に 3 px、`Y = 0.078` では 24 px × 5 行の細片が映った。0.88 倍で `Y = 0.0695` なら F14 / F15 に 0 px。`load_tripo_asset(..., target_length=0.22)` で縮められる。
- **組み込み方（実施済み）**: `spec.py` の `TRIPO_ASSETS` に 8 キー（`desk_compass_4k`・`desk_set_squares_4k`・`desk_protractor_4k`・`desk_technical_pen_4k`・`desk_ink_bottle_4k`・`desk_round_spectacles_4k`・`desk_magnifying_glass_4k`・`desk_pencil_cup_2k`）を登録し、Colab 用のファイル一覧（`run_s04_stills_colab.sh`・`run_scene_colab_cli.sh`）に 8 ファイルを追加した。Blender 側は `s04_workshop.py` の `DESK_PROPS`（キー・オブジェクト名・XY・yaw・長さの上限）と `_build_desk_props()`。配置は上の表の数値のまま（三角定規は `target_length=0.22`）。8 点で約 86 MiB。Colab の `setup` は初回に `Service Unavailable` で失敗し、再試行で通った。
- **暗さ（`qa_v40_3` で対処済み）**: `qa_v40_2` の机は左手前がほぼ黒だったので、弱い暖色の補助光 `WS_Light_DeskFill`（面光源 `1.30 × 1.00 m`・`12 W`。ライトリンクで天板・計算尺・マグ・小物 8 点だけに当てる）と、光沢レイに可視で 6 点（三角定規・丸眼鏡・虫眼鏡・インク瓶・コンパス・分度器）だけに当てる `WS_Light_DeskGlint`（`0.10 m`・`4.5 W`）を足し、`f=312` で消灯する（F17 の紙の色を変えないため）。光量は Colab の走査（`trial3`。補助光 `6 W` の `0 / 1 / 2.5` 倍、グリント `1.5 W` の `0 / 1 / 3` 倍）で、補助光 `2` 倍・グリント `3` 倍に決めた。小物を光だまりへ寄せる案は採らなかった。設計図の紙・人物・窓・Scene 3 のシームには影響しない（SSIM `0.97223` で同値）。
- **要確認（結果）**: コンパスと計算尺の最短距離は `19.5 mm` で接触しない（ずらしていない）。虫眼鏡の柄の先は F16 で髪のシルエットに接する（髪の陰で隠れる。`-X` へずらすと丸眼鏡の外接箱とぶつかるのでそのまま）。丸眼鏡のレンズは透明に抜けた。虫眼鏡のレンズは、レンズ越しに暗い机が見えて暗い円盤に見える。
- **品質の懸念（対処と残り）**: 三角定規は合板・OSB 風だったため、薄い着色アクリル（大＝わずかに緑、小＝わずかに琥珀。粗さ `0.04`・IOR `1.49`・透過 `1.0`）の専用マテリアルに差し替えた（煙った緑の板に見える）。分度器・製図ペン・インク瓶の表面の波打ちは、近くで見ると粗い（本番のカメラでは映らない）。ペン立ては 2K テクスチャのまま。
- **実施した検証**: gltf-validator（8 点ともエラー 0）、`shasum -a 256 -c docs/opening-previs/tripo_blender.sha256`（63 件 OK）、連結成分と突起の確認、three.js での 4 面図と F14 / F15 / F16 への配置合成、全小物の F17 紙枠との距離計算。
- **未実施の検証（小物班の時点）→ 実施済み**: Blender（Cycles）での読み込みと描画、実際のライティングでの見え方、`spec.py` へのキー登録と Colab 梱包は `qa_v40_3` で実施（Colab L4）。Google Drive への保存は `47301f5`。**動画での見え方（光の動き・視差）は未実施。**
- **次の判断**: (1) 配置案の採否と点数（ユーザーの静止画確認で。`DESK_PROPS` の数値だけで入れ替え・移動・増減できる）、(2) 補助光とグリントの動画での見え方（`f=100〜312`）、(3) Forma 製コンパスの撤去は済み、(4) Poly Haven の `seadogs_compass`（CC0）で Forma 製の真鍮コンパス箱を置き換えるかは未決定（現状は Forma 製のまま）。

### 体制と注意

- `qa_v40_4` の修正と静止画は Terra 6.1 High が担当し、Sol 6.2 Max が統括レビューする。
- Colab は `colab upload` と `colab exec -f script.py` を分けて実行する。作業を区切るときは GPU セッションを必ず停止し、`No active sessions found on server.` を確認する。
- Flutter 領域（`lib/`, `test/`, `pubspec.yaml`, `assets/`）とルートの作業ツリーにある未コミット変更には触れない。

### `qa_v40_3` から修正を始めた際の開始文（2026-12-10 の記録）

```text
Dear Mars の OP Scene 4 を引き継いでください。会話と記録は日本語でお願いします。
最新の origin/develop を起点に、AGENTS.md、docs/opening-previs/scene4_handoff.md の「現在地と再開手順」（先頭の「2026-12-10 時点の現在地」）、docs/opening-previs/TASKS.md の Scene 4、docs/opening-previs/v4-qa/s04_workshop_to_pad/review.md の §10・§11 を読んでから作業してください。
最新の静止画は qa_v40_3（docs/opening-previs/v4-qa/s04_workshop_to_pad/qa_v40_3/、全 15 枚と補助ボード）です。これに対する私の修正指示を次に書きます。

【修正指示】
（ここにユーザーの指摘を書く）

前提と制約:
- 研究者はユーザー作成の char_von_braun_v40（S04_CHARACTER=v40）。MPFB2 版には戻さない。人物の造形・構図は絵コンテ v4 が正で、Civilization VI OP は肌・材質・色調・明暗の参考に限る。
- 素材は Git 管理外。Google Drive の tripo_blender フォルダ（render-inputs.md 参照）から tools/previs_onecut/assets/tripo_blender/ に置き、shasum -a 256 -c docs/opening-previs/tripo_blender.sha256（63 件）で照合してから使う。新しい素材を作ったら Drive にも保存し、sha256 と render-inputs.md を更新する。
- 描画は Colab（colab CLI、L4）。upload と exec は分け、作業を区切るときは必ず stop して No active sessions を確認する。
- F17→F18 マッチカット（axis/tip/bot 0.0 px、f331→f332 SSIM ≥ 0.98）と Scene 3→4 シーム（f=1、SSIM 約 0.972）を崩さない。月光の道の 2 状態ラッチがあるので、静止画は S04_QA_REQUIRE_GLINT=0.47 付きで描く。
- 作業は Terra 6.1 High に任せ、Sol 6.2 Max の統括レビュー通過後、修正した静止画 15 枚（新規 qa_v40_4）とボードを見せて確認を依頼すること。承認が出るまで 720p × 12fps の試写と 1080p × 24fps のマスターは保留。
- 途中経過はこまめに develop に push し、現在地は TASKS.md、採用判断は decisions.md、成果物と実測は review.md に残す。私の方針変更や評価は docs/project-memory.md にも反映する。
- Flutter 領域（lib/, test/, pubspec.yaml, assets/）には触れない。
```

## コピペ用の開始文（初回着手時・旧）

```text
Dear Mars の OP Scene 4 を再開してください。
最新の origin/develop の docs/opening-previs/TASKS.md を読み、Scene 4 の制作・再開ガイド（docs/opening-previs/scene4_handoff.md）に沿って作業してください。
研究者は Scene 3 で先行準備・Opus 5.5 合格済みの 4K PBR 版（char_von_braun_4k.glb）を使い、書斎小物や次の Scene 5（Frame 19・20）で極近に映る宇宙飛行士・F-1 エンジンベル等も寄りで質感や造形が不足する場合は Tripo で 4K PBR 化または再生成してください。
なお、こちらの確認・承認が出るまでは 1080p × 24fps のマスターは作成せず、確認用の通し試写は 720p × 12fps（previs_12fps）までで止めて確認を依頼してください（Opus 5.5 レビューとユーザー承認後に 1080p × 24fps マスターを描画する）。
現在地と次の作業は TASKS.md に、Opus 5.5 のレビュー結果と成果物の保存先はガイド指定の検証記録に残してください。
```

## 起点と接続に使う資料

- 最新の `origin/develop` から専用 worktree と作業ブランチ（例: `codex/opening-scene4`）を作り、着手時のコミットを記録する。既存の未コミット変更は保全する。
- 対象は `s04_workshop_to_pad`、絵コンテ Frame 14〜18、Block A 連続ワンカメラの最終区間（現行仕様の尺・コマ指定は [spec.py](../../tools/previs_onecut/v4/spec.py) で確認する。緩やかなカメラワークに尺延長が必要な場合は Scene 2・3 と同様に `spec.py` の時間定義を更新して調整してよい）。
- 絵コンテの構図・色・動きは [Part 2 の Frame 14〜18](storyboard-v4/part2_moon_workshop_launch.md) を確認する。Frame 18 の直後は Block B（Scene 5・Frame 19）への意図的ハードカットとなる。
- Scene 3 の採用動画の終盤 1〜2 秒、最終フレーム、終端カメラメタデータを照合し、実際の入りは採用済み映像に合わせる。[Scene 3 採用動画](https://drive.google.com/file/d/1mSGffK7YmDaDrYrTg6KGWJx4MOvWy1H9/view?usp=drivesdk) · [Scene 3 検証記録](v4-qa/s03_hunt_moon_sea/review.md) · [最終フレーム（scene3_last.png）](v4-qa/s03_hunt_moon_sea/scene3_last.png) · [終端カメラメタデータ（endpoint.json）](v4-qa/s03_hunt_moon_sea/endpoint.json) · [S03 終端 vs Frame 14 比較](v4-qa/s03_hunt_moon_sea/compare_s03_end_vs_s04_f14.jpg)
- 実装の起点は [Scene 4 の現行コード](../../tools/previs_onecut/v4/scenes/s04_workshop_to_pad.py)。作業範囲は Scene 4 の制作、必要な共通処理、次の Scene 5 向け極近素材の先行準備。制作基準、保護するアプリ領域と素材クレジットは [OP 制作ルール](decisions.md#制作ルール) に従う。

## 演出と前後の接続

構図、光、距離感、質感は絵コンテと採用済み映像を品質の基準にする。特にカメラの速度と切り替わりのテンポは、Scene 1〜3 と揃えた落ち着いた映画的ペースを意識する。

1. **Scene 3 終端から Frame 14（三連窓の後退）へ**

   `scene3_last.png` と `endpoint.json`（満月中央 `X=50%`, `Y≈30%`・水平線 `Y≈58%`・海面の銀色反射道・斜め巻雲）からシームレスに後退し、彫りのある木製三連窓の内側へ抜ける。窓外の満月・薄雲・海面反射と木枠の視差を自然に保ち、後退中にわずかにチルト調整するか窓台高さを馴染ませて Frame 14 の構図へ導く。左の本棚にロケット模型 3 基、緑シェードの真鍮バンカーズランプ、マグ、計算尺、コンパス、机上のクリーム白の図面、右に左向き横顔で左手に顎を支える設計者を配置する。[Frame 14](storyboard-v4/part2_frames/frame_14_window_pullback_workshop.png)

2. **Frame 15（設計者の製図）**

   同じ書斎・三連窓・小物・照明を維持したまま、設計者が身を乗り出し、右手の鉛筆と左手で押さえた真鍮定規でサターン V 設計図を作図する。Scene 3 で準備済みの 4K PBR 版 `char_von_braun_4k.glb` を使い、顔・目・銀交じりの髪・ツイードベスト・シャツの袖・手元の質感と、肩・肘・手首の自然な変形を確認する。[Frame 15](storyboard-v4/part2_frames/frame_15_engineer_drafting_blueprint.png)

3. **Frame 16（机上への上昇と反時計回り 45° 肩越し俯瞰）**

   机上から見て窓を 12 時、ランプを 9 時、設計者を 3 時とし、Frame 15 の 6 時から上昇しつつ反時計回りに 4 時半（俯角 50〜55°）へ回り込む。机と紙を同一平面に保ち、縁が画面水平に対して約 35〜45° に走る構図で、右上に窓台と海の反射・革本・真鍮コンパス箱、左側に緑のランプ・マグ・計算尺・コンパス、右下から設計者の左肩越しに両手と単色サターン V 図面（機首が左上・ノズルが右下）を収める。[Frame 16](storyboard-v4/part2_frames/frame_16_camera_rising_over_desk.png)

4. **Frame 17（製図紙の 90° 真俯瞰）**

   そのまま 3 時方向へ回り込んで 90° 真俯瞰に到達し、右手が鉛筆を置いて両手が紙の左右下隅から離れる。クリーム白の紙全面に 4K 単色サターン V 一般配置図（`tex_saturn_v_blueprint_clean.png`）を広げ、右上に淡い金色の朝の光を差す。機体軸 `x=56.5%`、先端 `y=9%`、ノズル出口 `y=84%`、最大幅 `8.5%` を目標とし、Frame 18 の実機輪郭と一致させる。[Frame 17](storyboard-v4/part2_frames/frame_17_white_blueprint_overhead.png)

5. **Frame 18（夜明けの海岸岬・サターン V 発射台への実体化）**

   Frame 17 の図面立面から同一投影・同一機体軸（脱出塔先端・段間・ロールパターン・尾翼・ノズル出口の誤差を最小化、目標 6px 以内）のまま、点火前の実機サターン V へ実体化させる。左に赤いオープン鉄骨トラス発射塔 LUT（3 本のスイングアームを機体へ正確に接続）、下部に段差のあるコンクリート発射台・火炎溝・防爆壁・配管・ホールドダウンアーム、周囲に草地と砂丘の海岸岬・弧を描く砂浜・白い砕波・深い青の海、朝焼けの巻雲と右上からの暖かい朝日を配置する。なお Frame 18 の終端は Block B（Frame 19）へのハードカットだが、Frame 21（ロケットロード）と同じ海岸岬・発射台・VAB 位置関係を意識して設計する。[Frame 18](storyboard-v4/part2_frames/frame_18_saturn_v_on_pad.png)

## 既存 4K 資産の活用と Scene 5 向け先行準備

1. **研究者 4K PBR の適用（準備済み）**

   Scene 3 で先行準備し Opus 5.5 `PASS` を取得済みの `char_von_braun_4k.glb`（BaseColor/ORM 4096×4096、78 ボーン・UV・法線ビット一致）を使用する。取得元・SHA-256・比較資料は [Scene 3 検証記録](v4-qa/s03_hunt_moon_sea/review.md#1-先行準備scene-4-研究者-4k-pbr-化char_von_braun_4kglb) および [render-inputs.md](render-inputs.md) を参照。
2. **Scene 4 書斎小物・実機サターン V の品質補強**

   `prop_bankers_lamp.glb`、`prop_model_rocket_1/2/3`、`prop_workshop_chair.glb`、`prop_workshop_books.glb`、`prop_holddown_clamp.glb` を実画角（Frame 14〜16・18）で確認し、寄りで質感や造形が不足する小物は Tripo 4K PBR 化・再生成、または Forma / Blender での精密造形（木枠三連窓・計算尺・真鍮定規・鉛筆・コンパス箱・赤い LUT 鉄骨トラス・発射台）で補う。実機サターン V は台座切り離しまたは `nasa_saturn_v.glb` ベースの Civ6 調ウェザリング PBR を検討し、絵コンテ Frame 18 のロールパターンと段間ディテールを再現する。
3. **Scene 5（Frame 19・20）極近素材の先行準備**

   次の Scene 5 で極近に映る `char_astronaut_apollo_female.glb` / `char_astronaut_apollo_male.glb`（Frame 19 司令船内）と `prop_f1_engine_bell.glb`（Frame 20 F-1 エンジン 5 基接写）について、寄りの画角で質感が不足する場合は Tripo で 4K PBR 化（従来版の UV・リグを保全）を先行して検証・記録する。

## 素材の復元と Colab

- [制作資産の配置と復元](render-inputs.md) に従い、共通モデル ZIP、`char_von_braun_4k.glb`、4K 設計図（`tex_saturn_v_blueprint_clean.png`）を揃えて SHA-256 を照合する。
- [Colab 梱包スクリプト](../../tools/previs_onecut/v4/colab_bundle_v4.py) と [シーン別レンダーハーネス](../../tools/previs_onecut/v4/run_scene_colab_cli.sh) の `s04_workshop_to_pad` に、実際に参照する `char_von_braun_4k.glb` 等の全 GLB・テクスチャが含まれることを確認する。大容量 ZIP の Colab アップロードが 400 エラーになる場合は 35 MB 程度の分割アップロード＋結合で回避する。
- L4 を優先し、割り当て待ちが長い場合は T4 で作業する。Mac で Blender を使う場合は同時に 1 プロセスとし、精密パーツの追加造形には Forma も活用する。

リポジトリのルートからキーフレームと上下比較ボードを生成する例：

```bash
COLAB_SCENE_OUTPUT_DIR="$PWD/.previs_colab_dist/s04-review/keyframes" \
  bash tools/previs_onecut/v4/run_scene_colab_cli.sh s04_workshop_to_pad L4 keyframe_qa dear-mars-s04
```

## Opus との二重レビュー

1. Frame 14〜18 の上下比較、Scene 3 終端対 Scene 4 冒頭（窓後退）、および Frame 17→18 マッチカットの機体軸誤差（目標 6px 以内）を担当者が目視・数値確認する。静止画が揃ったら **`720p × 12fps`（`previs_12fps`）** で確認用の通し試写を作り、全体の動きとカメラ速度を確認する。
2. Claude Code で **`claude-opus-5-5`** を指定する。依頼文には、作業版を照合できる差分またはコミット、絵コンテ PNG（Frame 14〜18）、上下比較ボード、Scene 3 終端→Scene 4 冒頭比較、Frame 16 回り込み＆Frame 17→18 軸合わせの連続コマ、全尺コンタクトシートの絶対パスを入れる。画像を実際に開いて項目別に `PASS` / `REVISE` で判定してもらい、指摘にはコマ番号・時刻・修正案を添える。
3. `modelUsage` で `claude-opus-5-5` 実行を照合し、判定と確認画像を検証記録に残す。指摘対応後は採用候補を作り直して再レビューし、**担当者＋Opus 5.5 双方の合格後、まずは `720p × 12fps` 試写版をユーザーへ提示して確認・承認を得る**。**ユーザー承認前には `1080p × 24fps` マスターを描画しない**（承認待ちの間は Colab GPU を停止しておく）。

```bash
claude -p --model claude-opus-5-5 \
  --restricted --strict-mcp-config --tools Read --permission-mode plan \
  --no-session-persistence --output-format json \
  < .previs_colab_dist/s04-review/opus-request.md \
  > .previs_colab_dist/s04-review/opus-result.json
```

## マスターの確認と成果物

- **重要（マスター着手の条件）**: **ユーザーの確認・承認を得るまでは `1080p × 24fps` を描画しない**。ユーザー確認は **`720p × 12fps`（`previs_12fps`）** の試写版で行い、OK が出てから初めて `1920×1080`・`24fps`・全フレーム固有の 1080p クリーン版マスター（クレジット焼き込みなし）を Colab 上で描画する。全尺・境界・窓抜け・肩越し回り込み・図面→実機マッチカットを連続コマで確認する。
- 成果物は `dear_mars_scene4_1080p_24fps_clean.mp4`、`compare_s04_workshop_to_pad.jpg` とキーフレーム PNG（`kf_14.png`〜`kf_18.png`）、`s04_f001.png`、`scene4_last.png`、`endpoint.json`、`previs_v4_code.zip`、`s04_from_base.patch`。新規 4K モデルは [素材一覧](../assets/README.md)、完成動画は [Scene 04](https://drive.google.com/drive/folders/18o0A6VU5s1GOrWOV6Qgglv3-kG1etCkJ) を起点にたどれるようにする（ローカル環境から未アップロードの場合はローカルパスと SHA-256 を明記し保管提案として記録）。
- `colab_bundle_v4.py code --scene s04_workshop_to_pad` で再梱包して作業ツリーと SHA-256 照合・構文検査を通し、基点コミットからのバイナリ差分 `s04_from_base.patch` がクリーンな基点で `git apply --check --binary` を通ることを確認する。
- 使用した Colab セッションを終了し、`colab --auth=oauth2 sessions` でアクティブ 0 件になったことを確認する。

## 進捗と検証の記録先

- 当時は [TASKS.md](TASKS.md) に状態、着手基点コミット、直近の結果、詰まっている点、次の作業を記録する運用だった。採用された432コマは [Scene 4 の検証記録](v4-qa/s04_workshop_to_pad/review.md#21-承認済み鉛筆動作を反映した全尺マスター)からたどる。
- **`docs/opening-previs/v4-qa/s04_workshop_to_pad/review.md`** に採用コミット、自己レビューと Opus 5.5 の結果（`modelUsage` 含む）、前後接続と Frame 17→18 軸誤差計測、実施・未実施の検証、外部素材の出典と改変、Colab 終了確認、および全成果物の保存先・サイズ・SHA-256 一覧を残す。
- ユーザー方針や確定事項は [project-memory.md](../project-memory.md) と [render-inputs.md](render-inputs.md) にも反映する。
