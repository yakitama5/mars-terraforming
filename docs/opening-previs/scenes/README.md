# Dear Mars OP シーン一覧

[OP 資料トップ](../README.md) ／ [制作進捗](../TASKS.md) ／ [A案の採用範囲](../decisions.md#第3章に航海と天体観測を追加) ／ [V8 の時計](#v8-の上映時刻と担当資料) ／ [旧版の履歴](../history/README.md)

## V9 の上映時刻と担当資料

[改訂1の試写室](../../../tools/previs_onecut/assets/v9_retake_assets/masterR1/index.html) ／ [時刻から編集・再撮影へ](../../../tools/previs_onecut/current/README.md) ／ [追加の8カット](../storyboard-v5/voyage/README.md#a案の撮影順と接続) ／ [撮影・音・検品](../../../tools/previs_onecut/retake_v9/README.md) ／ [上映時計](../../../tools/previs_onecut/retake_v9/clock9.py)

現行の V9 改訂1 は監督確認前。次の演出案は[パターン13の仮割り](../storyboard-pattern13/README.md)。下の上映時刻はA案のもの。本人用 Drive「現行版 / 05 検品と手順」の `timeline.html` に下の時刻か G を入れると、収録書庫と修正先を表示できる。時刻は分・秒・コマ、30 fps。G は上映開始を1とする。時刻と音の先頭はそれぞれ (G − 1) ÷ 30 秒と (G − 1) × 1,600 標本。V8 の G1〜1230 は同じ時刻を使い、G1231〜3184 は画と音を44秒後ろに送る。**新G1231〜2550 が追加分、新G2551 で旧G1231 に戻る。** 旧版の41〜42秒は新G2551〜2580 で見られる。

| 章 | 開始 | G の範囲 | 絵コンテ v5 | 見比べる位置 |
| --- | --- | --- | --- | --- |
| 1 星空と火星 | 00:00:00 | 1〜360 | 01〜04 | 探査船の太陽電池と居住区 |
| 2 低空から草原へ | 00:12:00 | 361〜1084 | 05〜10 | 穂と足元、投げた槍 |
| 3 月の出、航海と天体観測 | 00:36:04 | 1085〜2704 | 11〜12、A案01〜08、13 | 00:41:00 に帆へ続く引き。G1566 で照準が合い、G1713 で針先が海図に触れる。G2138 前後で孤立した光と山腹がつながり、01:25:00 から元の雲と海へ |
| 4 窓辺と設計図 | 01:30:04 | 2705〜3253 | 14〜18 | 機体が起き始めた後、G3177（01:45:26）で five。以降30コマごとに数字を読む |
| 5 射場と発射 | 01:48:13 | 3254〜3584 | 19〜22 | G3327（01:50:26）で ignition の強勢と点火。G3453（01:55:02）で固定解除 |
| 6 月面 | 01:59:14 | 3585〜3944 | 23〜25 | G3582〜3589 は煙だけ。旗竿が G3678（02:02:17）で接地し、G3709 で押し込まれる |
| 7 バイザーから新たな航路へ | 02:11:14 | 3945〜4504 | 26〜31 | G4060（02:15:09）でスイッチが入る。G4504 の終わりが 02:30:04 |

第3章以外の撮影セットは[下のV8の各章](#v8-の上映時刻と担当資料)を参照。V9 の試写室は追加区間中にカット内番号 F、それ以外は比較元の G を表示する。07と08の撮影セットだけは共通で、撮影票の F271 が08の上映 F1 にあたる。

## V8 の上映時刻と担当資料

[試写室](../../../tools/previs_onecut/assets/v8_retake_assets/master/index.html) の時刻は分・秒・コマで、毎秒30コマ。G は本編の冒頭、F は各章の先頭を1とする。上映は G3184 の終わりまで、計01:46:04。[上映時計](../../../tools/previs_onecut/retake_v8/clock8.py)で時刻と音の位置を管理する。

| 章 | 開始 | G の範囲 | 絵コンテ v5 | 主な変更と制作資料 |
| --- | --- | --- | --- | --- |
| 1 星空と火星 | 00:00:00 | 1〜360 | 01〜04 | [太陽電池が居住区を横切る視差と火星の陰影](../../../tools/previs_onecut/retake_v8/README.md#探査船と火星) |
| 2 低空から草原へ | 00:12:00 | 361〜1084 | 05〜10 | [稜線の手前の雲、草の透過光、歩幅に合う砂と槍の露光](../../../tools/previs_onecut/retake_v8/landscape/README.md) |
| 3 月の出と海 | 00:36:04 | 1085〜1384 | 11〜13 | [谷の残照と雲の層、水面の反射](../../../tools/previs_onecut/retake_v8/landscape/README.md#奥行きと時刻) |
| 4 窓辺と設計図 | 00:46:04 | 1385〜1933 | 14〜18 | [横顔から鉛筆へ送るピント、機体の起立](../../../tools/previs_onecut/retake_v8/workshop/README.md)と [five からの管制](../../../tools/previs_onecut/retake_v8/sound/README.md) |
| 5 射場と発射 | 01:04:13 | 1934〜2264 | 19〜22 | [周回の短縮、点火、上昇の延長と床を走る煙](../../../tools/previs_onecut/retake_v8/pad/README.md) |
| 6 月面 | 01:15:14 | 2265〜2624 | 23〜25 | [接写の横移動、接地、手袋と視線](../../../tools/previs_onecut/retake_v8/README.md#旗と飛行士) |
| 7 バイザーから新たな航路へ | 01:27:14 | 2625〜3184 | 26〜31 | [操縦席の反射、窓から船外への移動](../../../tools/previs_onecut/retake_v8/README.md#探査船と火星) |

[V7 と同じ動作を探す](../../../tools/previs_onecut/retake_v8/review/README.md#見比べる位置)ときは第5章の周回・点火・上昇で対応が変わる。G2262〜2269 は煙だけの8コマ。月面で竿が接地する F94 は G2358、01:18:17（78.567秒）。

## V7 の上映時刻と担当資料

全7章を制作し、[監督試写版](../TASKS.md#2026-12-29-通し映像-v7)を出力した。開始時刻は **分・秒・コマ**（30 fps）。G は本編の通し番号、F は章内の番号で、どちらも1から数える。例として第6章の F94 は G2374、上映時刻は 01:19:03（79.100 秒）。

| 章 | 開始 | G の範囲 | 絵コンテ v5 | V7 の制作・検査 |
| --- | --- | --- | --- | --- |
| 1 星空から火星・タイトル | 00:00:00 | 1〜360 | 01〜04 | [AURORA の銀箔と太陽電池](../../../tools/previs_onecut/retake_v7/hull/README.md) ／ [遠ざかる翼と星](../../../tools/previs_onecut/retake_v7/hull/optics/README.md) |
| 2 火星から太陽・マンモス狩り | 00:12:00 | 361〜1084 | 05〜10 | [山肌と霧](../../../tools/previs_onecut/retake_v7/basin/README.md) ／ [草の揺れと足音](../../../tools/previs_onecut/retake_v7/basin/reeds.py) |
| 3 狩猟から満月・夜の海 | 00:36:04 | 1085〜1384 | 11〜13 | [夕景と雲](../../../tools/previs_onecut/retake_v7/skies/README.md) ／ [海に映る月光](../../../tools/previs_onecut/retake_v7/ocean/README.md) |
| 4 工房と設計図の実体化 | 00:46:04 | 1385〜1933 | 14〜18 | [左手と製図](../../../tools/previs_onecut/retake_v7/workshop/README.md) ／ [肌と衣装](../../../tools/previs_onecut/retake_v7/workshop/cloth/README.md) ／ [発射場へのつなぎ](../../../tools/previs_onecut/retake_v7/README.md#図面から海辺の発射場へ) |
| 5 組み立て・カウント・発射 | 01:04:13 | 1934〜2280 | 19〜22 | [管制と点火の同期](../../../tools/previs_onecut/retake_v7/sound/README.md) ／ [離床、氷片と煙](../../../tools/previs_onecut/retake_v7/pad/README.md) |
| 6 月面 | 01:16:00 | 2281〜2640 | 23〜25 | [砂と影、旗の接地、引きと通信](../../../tools/previs_onecut/retake_v7/lunar/README.md#採用カット) ／ [紋章の検査](../../../tools/previs_onecut/retake_v7/review/README.md#金の刺繍の見え方) |
| 7 バイザー・AURORA・火星 | 01:28:00 | 2641〜3200 | 26〜31 | [バイザーから操縦席へ](../../../tools/previs_onecut/retake_v7/README.md#バイザーから操縦席へ) ／ [船体と噴流](../../../tools/previs_onecut/retake_v7/hull/README.md#本撮影の受け入れ結果) |

[上映時計](../../../tools/previs_onecut/retake_v7/clock7.py)に従い、時刻は (G − 1) ÷ 30 秒、48 kHz の音声開始位置は (G − 1) × 1,600 標本で求める。[対応表](../../../tools/previs_onecut/retake_v7/review/README.md#見比べる位置)には V6 と同じ演技になるコマを示した。第5章から第6章への境界では G2278〜2285 が煙だけの画で、G2281 は章の開始を指す。

2026-12-18 に [絵コンテ v5](../storyboard-v5/README.md) と [7シーンの構成](../decisions.md#採用済み)を採用した。[絵コンテのシーン定義](../../../tools/previs_onecut/v4/spec_v5.py)の時刻は当初の目安。V7 は真下まで回り込まず、煙から影のない月面の接写に移る。

## v4 のシーン区切り（記録）

旧絵コンテ v4 の32コマに基づく8シーン。定義は [spec.py](../../../tools/previs_onecut/v4/spec.py)。以下の「採用」は当時の判断を示す。[通し映像 V4](../history/v4.md) は絵コンテ v5 を使った7章構成。

| シーン | 絵コンテ | 状態・資料 |
| --- | --- | --- |
| 1 星空から火星・タイトル | [Frame 01〜04](../storyboard-v4/part1_opening_to_origins.md) | 採用済み。[比較画像](../v4-qa/s01_space_aurora_mars/compare_s01_space_aurora_mars.jpg) |
| 2 火星から太陽・マンモス狩り | [Frame 05〜10](../storyboard-v4/part1_opening_to_origins.md) | 採用済み。[比較画像](../v4-qa/s02_mars_sun_savanna/compare_s02_mars_sun_savanna.jpg) |
| 3 狩猟から満月・夜の海 | [Frame 11〜13](../storyboard-v4/part2_moon_workshop_launch.md) | 採用済み。[制作・引き継ぎ](../scene3_handoff.md) ／ [検証](../v4-qa/s03_hunt_moon_sea/review.md) |
| 4 工房から発射台 | [Frame 14〜18](../storyboard-v4/part2_moon_workshop_launch.md) | 採用済み。[制作・引き継ぎ](../scene4_handoff.md) ／ [検証](../v4-qa/s04_workshop_to_pad/review.md) |
| 5 打ち上げ | [Frame 19〜22](../storyboard-v4/part2_moon_workshop_launch.md) | 絵コンテ v5 への移行で6カット構成を終了。旧完成版 m01 の[制作ガイド](scene5.md) ／ [検証](../v4-qa/s05_step_b/review.md#完成版-m011080p24fps) |
| 6 宇宙船から月へ | [Frame 23〜24](../storyboard-v4/part3_orbit_moon_finale.md) | v5 では描かない区間。v4 基準の完成版 m01 は記録として残す。新機体で [Step A r04](../v4-qa/s06_step_a/review.md#r04-の静止画と検品) を承認済み。[Step B 試写 b06](../v4-qa/s06_step_b/review.md) をユーザーが承認。[1080p 完成版 m01](../v4-qa/s06_step_b/review.md#完成版-m011080p24fps) が独立検品に合格。Scene 5 から時間を省略してハードカットで入る |
| 7 月面着陸・旗・バイザー | [Frame 25〜27](../storyboard-v4/part3_orbit_moon_finale.md) | [旧方針からの変更](../decisions.md#v5-採用で置き換えた判断)と[当時の参照画](../TASKS.md#scene-7v4-基準v5-採用で方針を置き換え)。V7 の月面は第6章、バイザーへの寄りは第7章につながる |
| 8 AURORA と火星・終幕 | [Frame 28〜32](../storyboard-v4/part3_orbit_moon_finale.md) | 旧第8シーンの内容は絵コンテ v5 の27〜31に対応し、V7 の第7章に収録 |
