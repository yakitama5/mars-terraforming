# Dear Mars OP の決定事項

[OP 資料トップ](README.md) ／ [制作の進捗](TASKS.md)

## 採用済み

- Scene 1〜4 を採用。Scene 4 は `v40_11_master1` の全尺版を使用する。[Scene 4 の採用記録](scene4_handoff.md#現在地)
- 2026-12-18、ユーザーが Scene 5 の1080p・24fps完成版 `m01` を採用した（17.5秒・420コマ、SHA-256 `8f081f92da05d42a0605fce645e2e2ac9ace2761b631a2052d49c22c481ce4f8`）。統合試写 b05 と同じ動作。[完成版（Drive）](https://drive.google.com/file/d/1Uw-_wwNAxL8F7jpcJgmzVhvjRELAiFBy/view) ／ [検証記録](v4-qa/s05_step_b/review.md#完成版-m011080p24fps)
- 2026-12-17、Scene 5 Step A の全6カットの構図をユーザーが承認した。Cut 01/02/04/05/06 は r91 の構図、Cut 03 は r100 の改修版を採用する。[検証記録](v4-qa/s05_step_a/review.md)
- 2026-12-18、ユーザーの判断で Scene 5 から Scene 6 へは時間を省略してハードカットでつなぐ。Scene 5 は第1段分離で終わり、Scene 6 はドッキング済みの CSM＋LM（Frame 23）から始める。トランスポジション・ドッキングの経過は描かない。[spec.py](../../tools/previs_onecut/v4/spec.py) の Scene 5 の出口と Scene 6 の入口を連続からハードカットへ変更した。
- 2026-12-18、ユーザーと相談して Scene 7 の進め方を決めた。Scene 6 から Scene 7 へは時間を省略してハードカットでつなぎ、LM の分離と軌道からの降下は描かない。[spec.py](../../tools/previs_onecut/v4/spec.py) の Scene 6 の出口と Scene 7 の入口を連続からハードカットへ変更した。Scene 7 は2カットとする。カット1は F25 の降下・着地。時間を省略してカット2に切り替え、F26 の旗立てから F27 の女性飛行士のバイザーへの寄りまでを1ショットでつなぐ（絵コンテの「25〜26 を同じ月面ワンカット」は採用しない）。F25・F26 の LM は着陸形態を Tripo Max 8K で新規制作する（Scene 6 の v01 は流用しない）。飛行士の全身は Scene 5 の男女モデル（リグ付き）を流用し、F27 の極端な寄りのヘルメットだけを新規制作する。尺は試写で決める。
- Scene 4 から Scene 5 へはハードカット。Scene 5 は独立6セットで17.5秒。
- 尺は各シーンの演出に合わせて決め、全編や各シーンの尺を事前に固定しない。[spec.py](../../tools/previs_onecut/v4/spec.py) の時刻は暫定値で、制約として扱わない。（2026-12-18 確認。以前の「全編の尺を維持する」方針は廃止）

## Scene 6 の機体

2026-12-18、[Step A r03 の機体確認](v4-qa/s06_step_a/review.md#r03-の機体) を経て、ユーザーが CSM と LM の両方を Tripo Max 8K で再制作すると決定した。r03 の造形は比較用に残す。同日、ユーザーが [F23 を基にした参照画像 v01](v4-qa/s06_step_a/review.md#再制作用の参照画像) を両機とも承認。

2026-12-18、ユーザーが [Step A r04](v4-qa/s06_step_a/review.md#r04-の静止画と検品) を承認し、Tripo Max v01 の CSM・LM 調整版を Scene 6 の機体として採用した。採用範囲は F23・F24 の構図、機体の縮尺（LM のリング外径は CSM の 0.92 倍）、結合位置と色の調整。独立検品は両コマ PASS。r03 の Forma 造形は比較用の記録とし、採用しない。

2026-12-18、ユーザーが [Step B 試写 b06](v4-qa/s06_step_b/review.md) を承認した。8秒・1ショット（24fps・192コマ）で、F23 への寄り、SPS 停止、F24 への引きと月の入りの動きと尺を採用。独立検品は PASS。同じコード・動作で 1080p・24fps の完成版を制作する。

2026-12-18、ユーザーが [完成版 m01](v4-qa/s06_step_b/review.md#完成版-m011080p24fps)（1080p・24fps・8秒、SHA-256 `f907caf0…bd7a8e73f`）を Scene 6 の採用版とした。独立検品は PASS。

## 制作ルール

- [描画](../../.agents/skills/previs-colab-render/SKILL.md)・[動作検品](../../.agents/skills/previs-motion-qa/SKILL.md)・[納品](../../.agents/skills/previs-scene-handoff/SKILL.md) は作業に応じて参照。[素材台帳](render-inputs.md) は復元・更新時に使用。
- [絵コンテ](storyboard-v4/README.md) と最新指示を基準に3D CGIで制作。実写は参考用。追加造形はForma、仕上げはBlender。素の基本図形や単色板を避け、映像にクレジットを焼き込まない。外部素材は作品名・作者・変更・原典URL・ライセンスを台帳に記録。

## 未決定

- 絵コンテを一部見直すため、ロケット打ち上げのシーンから撮り直しが発生する予定（2026-12-18、ユーザー）。
- 2026-12-18、見直し案として [絵コンテ v5](storyboard-v5/README.md)（全31コマ）を作成した。v4 の 18〜26 を新規 Beat 1〜8 に置き換え、設計図→組み立て→5カウント→点火→ホワイトアウト→月面→バイザーとつなぐ。v5 を制作の基準にするか、採用済みの Scene 5・6 と方針決定済みの Scene 7 をどう組み替えるか、旗（国際探査旗か星条旗か）と飛行士の人数は未決定。
- Scene 7 の着陸形態の LM の参照画像は、絵コンテの見直し後に作る。Scene 7 から Scene 8 への接続（F27 のバイザーから F28 の窓への引き）と Scene 8 の映像化は検討中。絵コンテ上の構成は [Part 3](storyboard-v4/part3_orbit_moon_finale.md) にある。
