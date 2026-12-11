# Dear Mars OP Scene 5 検証記録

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
- [比較ボードの Drive 保存](https://drive.google.com/file/d/1SnPDjUoDgQ4TpCU_bZxkZGjmBUMNNtNc/view) は 728,892 bytes、SHA-256 `1487d3a214e58146aedb6cddaadba71b05686cfe4de162fb5946e99f16f08e40`。Drive メタデータを読み戻してローカルと一致した。
- 17原画・比較前の検証データ・ログの梱包 `stills.zip` の SHA-256 は `6e5a1646283543d350bfeb54a7d6066bb0c151e8d2f1a0c58d74a01a4819a8d8`。 [実読込](pass10/input_verify.json) ／ [照明・World 切替](pass10/environment_verify.json) ／ [f239・f240 の終端データ](pass10/endpoints_f239_f240.json)
- Forma で三角窓枠、窓内の発光面、SPS 噴流を制作した。編集元と書き出しは `tools/previs_onecut/assets/forma_s05/`。今回のシーンは既存の海岸、地球、機体素材を再利用した。
