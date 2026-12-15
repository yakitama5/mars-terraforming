# Dear Mars OP Scene 5 検証記録

## 2026-12-16 新6カット案

ユーザーは旧4カットから添付6枚に基づく17.5秒案へ変更。まず[変更計画とStep Aの設計](../../scene5_six_cuts.md)を提示する。旧r30は静止画までで保留。ローカルBlender 4.5.18でFBX21点と画像103点の同期検証、全21点の底面・高さ・リンク複製とPBR4入力、3尺の主点投影を確認。Drive実配置、6セット構築、L4描画、統括レビュー、Scene 6接続は未検証。

## ユーザー確認と再開条件

2026-12-11、`pass10full` の試写についてユーザーから F19 の船内と F20 のロケット点火部の見た目がチープすぎるとの指摘。ユーザーが Tripo でモデルを作成する。追加の制作と描画は素材受領まで保留する。 [配布した試写](https://drive.google.com/file/d/1aph_gCKrRm4RFaLsm2b3VkNQh7oYrKJa/view)

2026-12-12、別セッション用に修正用プロンプトと参照資料を保管した。Drive の Markdown と ZIP の SHA-256、ZIP 展開後の13点を照合済み。 [別セッションでの再開](../../scene5_handoff.md#別セッションでの再開)

## 2026-12-11 着手と入力の照合

`origin/develop` の `8873799` を起点に `codex/opening-scene5` を作成。制作は Terra 6.1 High、独立レビューは Sol 6.2 Max。対象は本編 69.5〜79.5秒の F19〜F22。 [絵コンテ F19〜F21](../../storyboard-v4/part2_moon_workshop_launch.md) ／ [絵コンテ F22〜F23](../../storyboard-v4/part3_orbit_moon_finale.md)

- [素材台帳](../../render-inputs.md) に沿って Drive のローカル写しを作業ツリーへ復元し、ルートで `shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` を実行。全66件 OK。飛行士2人と F-1 ベルの4K素材は [再開ガイドの Drive 個体](../../scene5_handoff.md#素材と未解決の範囲) からも直接取得し、台帳と SHA-256、作業ツリー内のファイルとバイト列が一致した。
- [Scene 4 採用 MP4](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view) の取得ファイルは 95,936,112 bytes、SHA-256 `29fa130459145785a592e84db9b068e90d58c2dca88343ede3c3b2b76e58a0b2`。AVFoundation で実ファイルの 1920×1080・24fps・18秒・432固有コマ、連続 PTS を再確認した。[引継 ZIP](https://drive.google.com/file/d/117_TFBcOpDp2O10BWD8X2cZc-PgEKDBH/view) は Drive 取得分とローカル写しが一致し、SHA-256 は `b02911606e260e8917087eec27fc3f0f9dd577866b842ec621eed04be86af6eb`。展開した原画・デコード画像・終端情報の3点を `manifest.json` のサイズと SHA-256 で照合した。
- Scene 4 f432 から F19 は意図的なハードカット。F21 の照合には、採用 f432 の海岸、砕波、VAB、赤塔、青から桃へ移る夜明けと右からの暖光を使う。
- 次は Colab L4 の実キーフレーム、各カットの境界と比較ボードを確認する。統括確認後に 720p・12fps の全尺を描画し、実 MP4 を検証する。Scene 6 との接続情報は F22 の描画終端から取得する。

## 初回描画と改修対象

Colab CLI 0.8.0 からコード・GLB の ZIP をアップロードし、別の `exec` で Blender 4.5.17 LTS を実行した。NVIDIA L4（23,034 MiB、driver 580.82.07）、Cycles OptiX。接続が途切れた際は同じ VM に接続し直し、4カットの原画を回収した。

| コマ | 初回描画で確認したこと |
| --- | --- |
| F19 | 男性が右端で見切れ、座席と脚が画面の大部分を占める。三角窓の点火光がない。 |
| F20 | 5基の位置は見える。排気と周囲が白飛びし、アームの輪郭と退避方向が読みにくい。 |
| F21 | Scene 4 の地形を読み込んだが、固定広角に海面メッシュの端が出る。夜明けの空と煙柱も調整が必要。 |
| F22 | 地球の弧は読める。CSM は後方からの見え方で、LM の結合、S-IVB の位置、右上への進行が弱い。 |

## 境界静止画と実読込（pass9）

- L4 で14枚を描画し、内部の切り替え `f60/61`・`f120/121`・`f179/180`、試写終端候補 `f239` とネイティブ終端 `f240`、採用 f432 と F21 の対照を回収した。原画とログの ZIP は SHA-256 `87b80436ef112330093d4a43f93213a721230ee0d8b9b342fb44643ff1b915fd`。セッション停止後に `No active sessions found on server.` を確認した。
- GLB 梱包内と Colab で実際に読み込んだファイルの SHA-256 を台帳と照合。飛行士2人と F-1 ベルの BaseColor・ORM は各4096×4096、Normal は各2048×2048、飛行士は各78ボーン。Scene 7・8 は従来の素材キーを使う。夜明けの World と発射場の3灯は F21 の `f121〜179` だけに適用され、別シーンの World を変更しないことを検査した。
- Sol 6.2 Max が比較ボードと原画を確認し要修正。F19 は閉鎖金バイザーと窓の発光が見える一方、左女性の手前感が弱く、操縦桿と手が離れている。F20 は5基と固定アームに加えて点火の立ち上がりが必要。F21 は塔・VAB・海岸と夜明けの光を引き継いだため、右上の露出と煙を調整する。F22 は中盤で離隔が読めるため、切り替え直後にも S-IVB と CSM・LM の隙間を確保する。

## 全尺描画前の統括判定（pass10）

Sol 6.2 Max は 17 原画、絵コンテ上下比較、点火、境界、採用 f432 との対照を目視し、**720p・12fps の全尺試写への進行を PASS** と判定した。静止画は Colab L4、Blender 4.5.17 LTS、Cycles OptiX。制作コード `95352e8` 相当の実行ファイルを SHA-256 で照合した。 [絵コンテ比較](pass10/compare_s05_launch_multicut.jpg) ／ [点火の推移](pass10/ignition_board.jpg) ／ [境界ボード](pass10/boundary_board.jpg) ／ [採用 f432 と F21 の対照](pass10/f432_vs_f153.jpg)

| 絵コンテ | ネイティブコマ | 静止画で確認した点と試写の残差 |
| --- | --- | --- |
| F19 | f001〜060 | 左手前の女性と右奥の男性、閉鎖した金反射バイザー、三角窓の増光。計器、手と操縦桿、窓外の塔は判読しづらい。 |
| F20 | f061〜120 | 下面から見上げる5基。f061/067/075 で暗い開口、短い橙色の光、全長の噴流。固定アームの退避を確認。排気の縁は硬く、火炎溝の蒸気の量感は控えめ。 |
| F21 | f121〜179 | 採用 f432 と共通の海岸・赤塔・VAB・夜明け。固定広角で上昇、煙柱の伸長と裾の拡散。絵コンテより砕波と海面反射が弱く、煙柱は細い。 |
| F22 | f180〜240 | 冒頭から銀色 CSM・金箔 LM と S-IVB に隙間があり、地球の弧と左下へ離れる段が読める。終端で S-IVB の一部は下縁へ抜ける。 |

- S04 f432→S05 f001 は意図したハードカット。内部境界 `f060→061`、`f120→121`、`f179→180` で画の混在や暗転は見られない。12fps の標本は `f001,003,…,239` のため、試写上の境界はデコード添字30・60・90（2.5・5.0・7.5秒）で確認する。
- [比較ボードの Drive 保存](https://drive.google.com/file/d/1SnPDjUoDgQ4TpCU_bZxkZGjmBUMNNtNc/view) は 728,892 bytes、SHA-256 `1487d3a214e58146aedb6cddaadba71b05686cfe4de162fb5946e99f16f08e40`。Drive のメタデータ、取得した実ファイル、ローカルの3者で一致した。
- 17原画・比較前の検証データ・ログの梱包 `stills.zip` の SHA-256 は `6e5a1646283543d350bfeb54a7d6066bb0c151e8d2f1a0c58d74a01a4819a8d8`。 [実読込](pass10/input_verify.json) ／ [照明・World 切替](pass10/environment_verify.json) ／ [f239・f240 の終端データ](pass10/endpoints_f239_f240.json)
- Forma で三角窓枠、窓内の発光面、SPS 噴流を制作した。編集元と書き出しは `tools/previs_onecut/assets/forma_s05/`。今回のシーンは既存の海岸、地球、機体素材を再利用した。

## 全尺試写の検品と保管（pass10full）

静止画承認後、同じ L4 の `dear-mars-s05b` で `preview pass10full` を別 run として開始した。アップロードと実行は別の CLI 呼び出し。試写と静止画の入力検証 JSON を照合し、実行コード・Forma GLB・4K モデルの SHA-256 が一致した。試写は `f001,003,…,239` の120原画を 12fps で H.264 High・yuv420p にエンコードした。

- FFmpeg・ffprobe と macOS AVFoundation で配布 MP4 を全デコード。1280×720、12/1fps、10.000秒、120デコード・120固有・隣接重複0、PTS は 0〜119/12秒で間隔は一律1/12秒。音声0トラック。 [FFmpeg 検証](pass10/preview_verify.json) ／ [AVFoundation 検証](pass10/avfoundation_preview.json)
- Sol 6.2 Max は同じ SHA-256 の実 MP4 を AVPlayer で1倍速再生し、120表示コマとデコード時系列、各カットの重点コマを確認して **試写 PASS**。2.5・5.0・7.5秒の直接切り替えは黒画や混在コマなし。S04 採用 f432 から試写の先頭も意図した外景から船内へのハードカット。 [実 MP4 のカット境界](pass10/decoded_cut_board.jpg)
- 試写で確認できる要素は、F19 の座席の前後・反射金バイザー・三角窓の点火、F20 の5基の点火と退避、F21 の固定海岸広角と上昇・煙、F22 の地球弧と分離済みの S-IVB・CSM＋LM。F19 の計器と把持は簡略で、F20 の噴流の輪郭と F21 の反射・煙の量感には絵コンテとの差が残る。
- F22 は切り替え直後から分離済みの両機体を識別でき、S-IVB は画面左下へ回転して下縁に掛かる。CSM・LM のスタック中心と S-IVB の距離は約20.8 m→16.6 m で、連続して離隔が広がる演出を採る場合は軌道の再調整が必要。F23 開始の座標・姿勢・レンズを合わせ、地球と S-IVB が画外へ抜ける実際の連続性を後続工程で確認する。 [終端データ](pass10/endpoints_f239_f240.json) ／ [配布 MP4 の f239](pass10/scene5_preview_f239_mp4_decoded.png) ／ [ネイティブ f240 原画](pass10/scene5_f240.png)
- [Drive の配布試写](https://drive.google.com/file/d/1aph_gCKrRm4RFaLsm2b3VkNQh7oYrKJa/view) は 2,421,520 bytes、SHA-256 `51db6a23a294308b4af77f6bdacd3e964baa950d94df19eb0e62be15633ea147`。Drive メタデータ、再取得した実ファイル、ローカルの配布 MP4 が一致。
- VM の回収 ZIP は SHA-256 `928be233bb4dafea997f89b9dc21da57d7b7dbc20ac4826346660760f6cc9bac` でローカルと照合。展開後 `dear-mars-s05b` を停止し、`colab --auth=oauth2 sessions` で `No active sessions found on server.` を確認。ユーザーの試写承認後に 1080p・24fps のマスターへ進む。

## 再現手順と検証範囲

作業ツリーのルートで [素材復元手順](../../render-inputs.md) とチェックサムを確認する。新しい L4 では既存シーンドライバーでコード・シーン素材の梱包と Blender のセットアップを行う。その後は `run_s05_review_colab.sh` が必要なファイルを個別にアップロードし、別の `exec` で VM 側の描画を開始する。空いている run 名を指定し、VM 側の `.status` と `.log` を確認する。

```bash
shasum -a 256 -c docs/opening-previs/tripo_blender.sha256
COLAB_SCENE_OUTPUT_DIR="$PWD/.previs_colab_dist/s05-bootstrap" \
  bash tools/previs_onecut/v4/run_scene_colab_cli.sh s05_launch_multicut L4 previs_12fps dear-mars-s05
bash tools/previs_onecut/v4/run_s05_review_colab.sh stills s05-stills dear-mars-s05
# 統括が比較ボードと原画を確認した後に実行
bash tools/previs_onecut/v4/run_s05_review_colab.sh preview s05-preview dear-mars-s05
```

S05 専用のコード ZIP と GLB ZIP の収録内容、Python 構文、シェル構文、v4 ドライバーの `dry_run`、差分の空白検査を確認済み。全シーン ZIP の preflight は作業ツリーに既存 S02 素材（マンモス GLB、アカシア2点、砂岩棚）がないため完了していない。検証対象は OP 制作コードと資料。Flutter のアプリ向けチェックと iOS 実機検証は未実施。

## 2026-12-15 F19・F20 再制作

前回のユーザー評価を優先。追加21点の正本移行後、L4 と Blender 4.5.18 で r1 を描画。腰と座面のずれ、バイザーの白い反射、噴流の白飛びを確認し不採用。r2 で Hip 基準の配置、手のボーンと操縦桿の連動、バイザーに対する面光源の直接反射除外、ガスの発光と密度調整を実施。静止画・動画の合否は未確定。

Scene 5 では新規の console_main、panel_breaker、seat、window_frame、ceiling_hatch、wall_pipes、control_stick と、rocket_engines_f1、hold_down_clamp、tail_service_mast、launch_tower_section、water_deluge_manifold を使用。追加男女は関節がないため既存の78ボーン4Kモデルを採用。storage_locker、oxygen_tanks、checklist、space_camera は窓・乗員の視界を優先して除外。searchlight_array、lox_tank、command_module_les は真下の画角から外れる。F21 の旧クランプは維持。実読込19件を ZIP・正本と照合し、未使用の旧ロケットをパックから除外した。

再開は S05_SETUP_ONLY=1 で run_scene_colab_cli.sh s05_launch_multicut L4 previs_12fps を実行後、run_s05_review_colab.sh stills で別 run 名を使う。Flutter と iOS は対象外。

r2 では手前の盤が腕を隠し、右のクランプが内向きに回転。r3 で前面盤を反射用に移動、肩・肘から子ボーンへのベクトルで腕を制御。退避角をローカル軸に合わせ、噴流の色と乱れを調整。f180 は海岸を維持し、f181 のカメラは旧 f180 と f240 の線形補間値を使用。検証中。

## r4〜r10 の修正と境界検証

Claude Code の claude-opus-5-5 は r3、r4、r6、r7、r8、r9 の三者比較を NG と判定。手の浮き、窓とバイザー、噴流の色・形、蒸気とアームの視認性を順に修正した。r5 はシェーダー生成エラーを r6 で修正。OptiX の f121 停滞を避け、同じ L4 上の CUDA に切り替えた。

r8 以降は f180 のみ海岸の固定カメラを使い、f181 からの補間は旧版を維持。r9 の 17 枚を確認。pass10full の原画と比較し f121・153・179・181・211・239 の RGB 平均絶対差は 0.29〜0.48 / 255。f239・240 のカメラ、CSM、LM、S-IVB のワールド行列は差ゼロ。

r10 は発射塔を三角窓の内側に収め、動く蒸気を追加。点火には Poly Haven の kloofendal_48d_partly_cloudy_puresky_4k.exr を使う。ブートストラップで配布するため /content/v4_env_cache/hdri/ が必要。新規12点および既存7点の検査はリポジトリ直下で python3 tools/previs_onecut/v4/s05_verify_inputs.py <input_verify.json> を実行する。r9 で19件一致。試写は比較承認後に限る。

## r11〜r16 の検証経過

r10 の白飛びを受け、r11 から左右の頭部と実測半径に合わせて反射面の法線を補正。r12 は船内の光量と噴流幅を変更。r13 は反射用の対面窓に Forma の既存三角窓を使用した。Opus は簡易造形・棒状の炎の解消を確認しつつ、噴流の色や蒸気などを NG と判定。r14 は高輝度部の黒抜けを確認して棄却した。r15 は色かぶりと蒸気の陰影が課題。r16 では HDR 領域だけを補正し、噴流の裾を広げて蒸気に密度差をつけた。F19 の三角窓とその反射も変更。試写の可否は Opus の別判定を待つ。

r16 は5基の排気が重なり3本に見えた。r17 で手前と奥の噴出方向を変えた。Opus は反射・照り返しと初期点火を評価し、炎の縁取り・均一な芯・蒸気・色・操縦桿の位置を指摘。r18 は補正の階調と噴流の広がり、爪の位置を変更。採用判定は保留。フレーム単位で入力と出力を検査し、旧版に戻さない。

## r22 比較審査と境界確認

r18 で造形と5基の分離は改善。r19 は蒸気の灰緑色、r20 は炎の白飛び、r21 は明度による合成の縁取りで NG。手袋は f059 の拡大で4本の指の巻き付きと接触を確認。出力時刻は Colab UTC とローカル JST の差であり、原画 SHA-256 で各版の違いを確認した。

r22 は点火カット中の補正量を画素ごとに切り替えず、時間で制御。2026-12-15、Claude Code Opus 5.5 が [絵コンテ・pass10full・r22 比較](https://drive.google.com/file/d/1CZZ99nzrRR-VDphkzgZVlOjImFxIiBu0/view)、絵コンテ原寸、指定8原画、手袋・ベルの拡大図を確認し、720p の試写移行 OK。白熱した芯、5基の排気、指の接触を確認。マスター候補にする前に F20 の炎の外周をより金〜橙にして背景のコントラストを上げる。任意改善は蒸気の細部、手袋の質感、バイザーの金色、着座の傾き。試写動画の合否は別判定。

[境界ボード](https://drive.google.com/file/d/1AmHn3KjNjzSNZ758vtVHOwJ2k9KUy8l9/view) は f060/061、120/121、180/181 と f240 を含む。中央列は旧12fps試写の最寄りの原画番号を表示。F21・F22 の f121/153/179/181/211/239 は旧版との平均絶対差 0.295〜0.472 / 255。f239 と f240 の camera、CSM、LM、S-IVB の変換行列は全要素差0。両ボードを Drive から読み戻して SHA-256 一致。

## r22 全尺の検証

L4 で upload と exec を分離し、比較 OK 後に b2d3e34 の奇数フレーム f001〜239 を120枚描画した。正本87件、Colab ZIP と実読込19件、静止画と試写の制作コード6件・Forma 3件が一致。終端 JSON も一致。停止後に No active sessions found on server を確認。

[MP4](https://drive.google.com/file/d/12tFX5QieU7282vmFViaE0IkNf1IXpMLj/view) の Drive 読み戻し SHA-256 はローカルと同じ a79b27f9f5181021447f3bbd1e79c538018597ebcd17ddd4d15c1077308af308。FFmpeg と PyAV の全コマデコードで1280×720、12/1 fps、10.000秒、120枚すべて固有。PTS は n/12 秒で連続。隣接平均差の上位3点はゼロ始まり30、60、90（2.5、5、7.5秒）。AVPlayerItemVideoOutput の1倍速再生で120枚、欠落0。OP 限定のため Flutter・iOS 検証は未実施。

**r22 は中間版。** Opus 5.5 は F21 の動きを縮小版で見落として一度 NG としたが、MP4 の発射場を原寸で全30枚確認して撤回。再生と原寸12枚の再審査は試写 OK。クランプの重なりを追加調査したところ、Blender の BVH で左22、右25フレームにベル一体モデルとの交差を検出したため、提出対象から外した。

## r23 クランプの交差修正

左右の支点を中心から −6.65 m、+6.95 m に移動。正本の hold_down_clamp と rocket_engines_f1 をローカルの Blender 5.0.1 Python API で読み込み、制作コードの配置と補間を再現した。f061〜120 で世界座標に変換した三角形の BVH 重複を左右各60回調べ、交差0件。爪側の z > 4 の頂点から機関側表面への最小測定値は約0.213 m（全表面の最短距離を保証する数値ではない）。F19 の点火光の振幅と F20 の金色も調整した。

Opus 5.5 が r23 の比較、原寸、拡大、交差記録を確認し10秒試写への移行 OK。マスター前には右の固定爪が当たる台座の表現と、金から橙への炎の外周色を改善する。旧版との F21・F22 の平均差は 0.295〜0.472 /255、f239・f240 の変換行列差は0。

## 2026-12-15 Scene 5 r23 確認用試写

[10秒試写](https://drive.google.com/file/d/1LTQEn2dMFlRsiBGkh8DUZl7ADLMmFAC3/view) ／ [比較](https://drive.google.com/file/d/1OyNMYMjSViPu2xJPuif90l_anm_dl1w5/view) ／ [境界](https://drive.google.com/file/d/14EMTKAN-5Iy2kh8HaPJJRll-9eDKVicJ/view) ／ [モデル](https://drive.google.com/file/d/1AISyujf-EN-LPLdNNcN_mnE3tn0E3yO5/view)

ユーザーが pass10full の船内と点火の品質を不十分と評価。追加21点は受領済み。正本化 2d6e911、改修 3a117b1、db39b7f、62d7267、中間版 b2d3e34、提出版 ef32a85。F19 は新規7点と関節付き4K男女、F20 は新規5点を使用。F21・F22 の固定広角と軌道終端を維持する。F20 はマスター候補にする前に右の固定爪の当て板を見せ、金〜橙の外周と背景の明暗差を強める。試写のユーザー承認まで1080p・24fpsを描画しない。

Claude Code Opus 5.5 の比較・試写判定は OK。MP4 は1280×720、12fps、120固有コマ、10秒。1倍速の AVPlayer 出力とデコード画像で検証。実時間の動画を画面上で視認する審査は未実施。ユーザー確認待ち。Drive 読み戻し SHA-256 は `4b617e8aa6d37ba140a120414540658ea936d428232f8e6910e9b64f10fb45f8`。

r23 は全120枚を PyAV と FFmpeg でデコード。PTS は n/12、固有120枚、切替は0始まり30/60/90。旧試写と比べて F21 の終盤の減速と開始位置が共通であることを確認し、統括は初回 NG を撤回した。初回の赤チャンネルしきい値による測定（motion.txt）は明滅でぶれる。最終確認として機体の18×98 pxをテンプレート照合（positions.txt）し、全30枚の位置差は最大1 px。上昇が終盤に鈍る演出は維持。F22 は位置・姿勢とカメラの行列差0。原寸12枚、全120枚のシート、発射場30枚、比較を審査。再生時120枚取得、欠落0。実際の画面での連続目視確認は未実施。F19 の座面・手袋は画像確認であり全身のメッシュ接触数は未測定。

静止画と全尺でコード6件と Forma 3件、実読込19件および終端 JSON を照合。正本87件 OK。比較・境界ボード、MP4 は Drive 読み戻し一致。L4 停止後 No active sessions found on server を確認。Flutter・iOS 検証とマスター描画は未実施。

## 2026-12-16 動きと光の再制作

ユーザーは r23 の乗員だけが揺れる表現、等速に見える上昇、分離後の往復、煙・炎の質感を指摘。前回の F21・22 維持方針のうち運動を改訂する。F21 は固定広角を保ち、F22 は f240 で Scene 6 に接続する。

- F19 は乗員ルートの個別振動を削除し、船内と乗員が一緒に揺れるよう撮影位置と光軸に振動を合成。12 Hz 試写のナイキスト周波数を下回る成分を使用。
- F21 は [NASA の Saturn V 概数](https://www.nasa.gov/history/50-years-ago-apollo-8-you-are-go-for-tli/) から推力750万 lbf、質量650万 lb、消費13米トン/秒を採用。[Apollo 11 上昇表](https://www.nasa.gov/wp-content/uploads/static/history/SP-4029/Apollo_11d_Ascent_Phase.htm) の離床速度1.5 ft/sから開始。推力を時刻ごとの質量で割り重力を引き、240 Hz で積分。空気抵抗と推力変動を省いた演出用近似。実時間の5倍で表示。実測軌道の再現ではない。
- [Apollo 11 の飛行計画資料 p.122](https://www.ibiblio.org/apollo/NARA-SW/TheApollo11Adventure.pdf#page=122) では結合機のばねによる射出後、短い RCS 並進を含めた計画値が1.2 ft/s。F22 はその後を描き、相対速度の目安に0.366 m/sを採用。演出上の重心追尾と4倍の時間圧縮、接続先からの逆算。主機の連続噴射を削除した。
- [NASA の冷却水と蒸気の解説](https://www.nasa.gov/wp-content/uploads/2021/09/a-1_test_stand_v1.pdf) を参考に噴流、地表の膨張する蒸気、照り返しを別に制御。流体計算の代わりに時間変化するノイズとボリュームを使用。

r24 は蒸気が左右対称な球状になり、r25 は噴煙の縁をノイズで侵食。r26 は点火時の空の暗転を抑え、r27 は地球の大気と離床時の煙量を調整。F20 は低い仰角から空が見える演出。F22 は回頭後として構成した。実際の抽出直後と異なる姿勢、LM の脚と取付角は接続を優先して維持している。

- Blender 座標を24fpsで検証。F21 は 59/24×5 秒間に133.96 m上昇。二階差分は1.52〜2.08 m/s²。F22 の結合機と段のルート間距離は12.96〜16.55 mで全区間単調増加。f240 の記録は r23 と同一。
- FFmpeg と PyAV の全コマ検査で1280×720、12fps、10.000秒、120固有コマ、連続PTS。0始まりの30/60/90でカット。OpenCV で MP4 を追跡し、F19 の0.5秒以降における計器盤とヘルメットの隣接変位の相関は水平0.932、垂直0.977。F21 の移動量は5コマごとの累積で0/5/19/41/72/112 px、最終151 px。F22 は CSM が右28・上31 px、S-IVB が左31・下36 px。反転なし。
- キーフレームと全尺のコード・Forma 9点、正本とZIPと実読込19点を照合。L4 停止後 No active sessions。Drive 読み戻しで比較と MP4 が一致。MP4 SHA-256 は 0633241a38bfd97aa7c3d6e28604122447adecfcac49044b507edb3c5275f28d。OP 限定のため Flutter・iOS は未検証。

## 2026-12-16 Scene 5 r27 動作改修版

[確認用 MP4](https://drive.google.com/file/d/1T92mOxRni8_xWs3s0CXqcX5kSKtmL7aT/view) ／ [v4・r23・r27 比較](https://drive.google.com/file/d/17yCjxCmNNgiM0wCdnj691d0nSeHrgdpy/view)。描画コードは 6cb4b29。船内はカメラ振動、F20 は発光・色補正と蒸気の重なり、F21 は質量変化を伴う離床と煙、F22 は回頭後の慣性飛行に更新。F21 は5倍、F22 は4倍に時間圧縮。f240 のカメラと機体は r23 と同一。f239 は新しい速度に合わせて変更。Scene 6 へは s05-r27-preview/endpoints_f239_f240.json を渡す。ユーザー承認までマスターを描かない。

Claude Code Opus 5.5 は比較・動画とも試写に条件付き OK。画面なしの AVPlayer で1倍速再生、120枚取得、欠落0。全120枚のシート、原寸12枚、上昇30枚、追跡データを審査。実時間の連続目視は未実施。船内振動の体感、F19 と F20 で点火の瞬間を重ねる編集、F21 の広角での視認性と炎の長さ、F22 の回頭後の姿勢・LM 脚の表現が確認事項。

## 2026-12-16 実写フィルムとの比較、F20・F21 の再設計

ユーザーは r27 の噴射炎と煙、軽く見える上昇、引きの地形を再度指摘。NASA の映像を取得して時間ごとに原画をデコードした。参考映像自体は作品に合成していない。

- [Apollo 11 E-8 500fps](https://commons.wikimedia.org/wiki/File:Apollo_11_launch,_video_of_engines_at_500_fps_%28camera_E-8%29.ogv) の再生45〜130秒。最初は暗い排気が渦を巻き、奥から白熱した光が発射台を照らす。スローモーションの再生秒を実時間に換算せず、色と明度の順序に使用した。F20 は暗い粒子を含む一過性のボリュームの後で光を増し、ベルと配管への反射を強めた。
- [Apollo 15 打ち上げ](https://commons.wikimedia.org/wiki/File:Apollo_15_launch.ogv) の28〜40秒。機体が塔に並んでいるうちに排気が横に広がる。離床後は白熱した芯が地上に向かって長く伸び、遅れて巻き上がる雲が塔を覆う。白飛び領域の実寸は測れないため、塔と機体との画面上の比率を参照。
- [Apollo 11 VJSC 1425D](https://commons.wikimedia.org/wiki/File:Flight_of_AS-506_%28Apollo_11%29_from_lift-off_to_1_min_after_S-IC_stage_separation,_VJSC_1425D-q1.ogv) の0〜18秒。炎に照らされる煙は左右非対称で、機体を一時的に隠す。映像では低く横走りする手前の層と奥で上昇する層を分離。機体の視認性も考慮した。
- F21 の物理モデルは r27 と同じ。実時間の圧縮を5倍から3.5倍に緩め、1フレームに240 Hzの積分35ステップを採用。離床から約8.6秒間の加速を固定望遠で描く。Scene 4 の地形を Scene 5 内だけで変形。水面の異なる波長の法線、岸線と低木群、発射炎の反射を追加した。既存機体の寸法・形状を保持し、Tripo の追加生成は行っていない。

r30 は17原画を L4 で検証。F21 は64.67 m上昇、1.52〜1.90 m/s²。Opus は試写移行を条件付き可としたが、圧縮率、煙色、機体の縮尺、地形と空のつながりを指摘。ユーザーが添付6枚の新構成へ方針変更したため、この4カット版は全尺化せず比較用に保存。L4 は停止し No active sessions を確認した。
