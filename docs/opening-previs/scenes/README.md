# Dear Mars OP シーン一覧

[OP 資料トップ](../README.md) ／ [v5 のシーン定義（時刻は暫定）](../../../tools/previs_onecut/v4/spec_v5.py)

2026-12-18 に [絵コンテ v5](../storyboard-v5/README.md) を制作の基準にし、7シーンに区切った（[決定事項](../decisions.md#採用済み)）。26〜31 も Blender で制作し、モデルは基本 Tripo で作る。

| シーン | v5 のコマ | 前からのつなぎ | 状態 |
| --- | --- | --- | --- |
| 1 星空から火星・タイトル | 01〜04 | フェードイン | 採用済み（v4 と同じ） |
| 2 火星から太陽・マンモス狩り | 05〜10 | 連続 | 採用済み（v4 と同じ） |
| 3 狩猟から満月・夜の海 | 11〜13 | 連続 | 採用済み（v4 と同じ） |
| 4 工房から設計図の実体化 | 14〜18 | 連続 | 14〜17 は採用版を使い、18 だけ作り直す |
| 5 組み立て・5カウント・点火 | 19〜22 | 連続（18 から1カメラ） | 新規制作。ホワイトアウトで終わる |
| 6 月面 | 23〜25 | ホワイトアウト | 新規制作 |
| 7 バイザー・AURORA・火星 | 26〜31 | 連続 | 制作予定。26→27 は同じバイザーのズームで転換 |

## v4 のシーン区切り（記録）

v4 の32コマに基づく8シーン。定義は [spec.py](../../../tools/previs_onecut/v4/spec.py)。各シーンの制作・検証記録はここからたどる。

| シーン | 絵コンテ | 状態・資料 |
| --- | --- | --- |
| 1 星空から火星・タイトル | [Frame 01〜04](../storyboard-v4/part1_opening_to_origins.md) | 採用済み。[比較画像](../v4-qa/s01_space_aurora_mars/compare_s01_space_aurora_mars.jpg) |
| 2 火星から太陽・マンモス狩り | [Frame 05〜10](../storyboard-v4/part1_opening_to_origins.md) | 採用済み。[比較画像](../v4-qa/s02_mars_sun_savanna/compare_s02_mars_sun_savanna.jpg) |
| 3 狩猟から満月・夜の海 | [Frame 11〜13](../storyboard-v4/part2_moon_workshop_launch.md) | 採用済み。[制作・引き継ぎ](../scene3_handoff.md) ／ [検証](../v4-qa/s03_hunt_moon_sea/review.md) |
| 4 工房から発射台 | [Frame 14〜18](../storyboard-v4/part2_moon_workshop_launch.md) | 採用済み。[制作・引き継ぎ](../scene4_handoff.md) ／ [検証](../v4-qa/s04_workshop_to_pad/review.md) |
| 5 打ち上げ | [Frame 19〜22](../storyboard-v4/part2_moon_workshop_launch.md) | v5 で作り直す。v4 基準の完成版 m01 は記録として残す。[6カット制作ガイド](scene5.md) ／ [検証](../v4-qa/s05_step_b/review.md#完成版-m011080p24fps) |
| 6 宇宙船から月へ | [Frame 23〜24](../storyboard-v4/part3_orbit_moon_finale.md) | v5 では描かない区間。v4 基準の完成版 m01 は記録として残す。新機体で [Step A r04](../v4-qa/s06_step_a/review.md#r04-の静止画と検品) を承認済み。[Step B 試写 b06](../v4-qa/s06_step_b/review.md) をユーザーが承認。[1080p 完成版 m01](../v4-qa/s06_step_b/review.md#完成版-m011080p24fps) が独立検品に合格。Scene 5 から時間を省略してハードカットで入る |
| 7 月面着陸・旗・バイザー | [Frame 25〜27](../storyboard-v4/part3_orbit_moon_finale.md) | v4 の方針は[置き換え済み](../decisions.md#v5-採用で置き換えた判断)。v5 の 23〜26 として作り直す。[進捗](../TASKS.md#scene-7v4-基準v5-採用で方針を置き換え) |
| 8 AURORA と火星・終幕 | [Frame 28〜32](../storyboard-v4/part3_orbit_moon_finale.md) | 映像化は未確定 |
