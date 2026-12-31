# Dear Mars OP 絵コンテ v5

2026-12-18 作成。[v4](../storyboard-v4/README.md) の打ち上げ以降を見直した構成で、全31コマを1枚ずつ [frames/](frames/) に置く。
v4 の 18〜26（発射台・船内・F-1・ロケットロード・段分離・CSM と LM・月の出現・着陸・旗立て）を新規 Beat 1〜8 の 8 コマ（18〜25）に置き換え、v4 の 27〜32 を 26〜31 に繰り上げた。

> **絵コンテ v5 は構成の基準。** 2026-12-18 に Scene 4 の18と Scene 5・6 の作り直し、国際探査旗、月面の飛行士を女性1人とする方針を[決定](../decisions.md#採用済み)した。以下の画像、尺、音と演出は当時の案を残している。
>
> [通し映像 V8](../scenes/README.md#v8-の上映時刻と担当資料) では、設計図からカウントを開始し、22 の真下からの炎に代わって斜め下から煙だけで画面を覆う。23〜25 は影のない砂の接写から旗を刺して引く。[演出の変更](../decisions.md#通し映像-v8-の制作指示) ／ [管制と効果音](../../../tools/previs_onecut/retake_v8/sound/README.md)

## 第3章の追加絵コンテ

2026-12-30、12 の満月と13 の海の間に [航海と天体観測のA案](voyage/README.md) を挟む構成を[採用](../decisions.md#第3章に航海と天体観測を追加)。[HTML の絵コンテ](voyage/index.html) に追加8カットと比較用のB案を収録。下記の31コマと一覧シートは従来の番号を保つ。[V9 の上映時計](../scenes/README.md#v9-の上映時刻と担当資料)は追加8カットを含む。

2026-12-31、[Issue #94 の改稿案](https://github.com/yakitama5/mars-terraforming/issues/94)を受領。帆船から月面を経て書斎に至るつなぎを見直す際は、[パターン13の12カットと現行の対応表](../storyboard-pattern13/README.md)を開く。A案の追加44秒のうち36秒が比較範囲。現行試写はA案のまま。

## 一覧シート

- 全31コマ: [contact_sheet_31frames.jpg](contact_sheet_31frames.jpg)
- パート別: [01〜10](part1_frames_01-10.jpg) ／ [11〜17](part2_frames_11-17.jpg) ／ [18〜25（新規 Beat）](part3_frames_18-25_new_beats.jpg) ／ [26〜31](part4_frames_26-31.jpg)

## 作成方法と検証

- 01〜17 と26〜31の **23枚** は、v4 の個別原本 `storyboard-v4/part*_frames/frame_NN_*.png`（1664×936）から JPEG（品質95）に書き出した。作成時にシートのセル（640×360・800×450）と縮小した原本の平均差が 0.3〜1.4 階調であることを確認した。個別原本には枠線とキャプション帯が入らず、幅はセルの約2.1〜2.6倍になる。
- 18〜25 の **8枚** は作成時の `~/Pictures/DearMars/リテイク/beat01〜08.jpeg`（2688×1512）を変換せずにコピーした。
- 全31枚が 16:9 であることを確認した。四辺の帯が単色に近い11枚（01〜05・12・25・27・29〜31）は拡大して目視し、いずれも宇宙・夜空の背景で、枠の残りではないことを確認した。一覧シートでも全コマを目視した。
- 2026-12-29 に全31枚の寸法を再確認した。v5 の01〜17と26〜31をそれぞれ v4 の01〜17と27〜32の PNG と原寸で照合し、各画像の全画素・3色の平均絶対差は 0.57〜1.66 階調だった。旧記載の「24コマ」を実数の23枚に訂正した。

## シーン区切り

2026-12-18 決定。定義は [spec_v5.py](../../../tools/previs_onecut/v4/spec_v5.py)。Scene 1〜3 は 01〜13、Scene 4 は 14〜18、Scene 5 は 19〜22、Scene 6 は 23〜25、Scene 7 は 26〜31。当初は Scene 5→6 をホワイトアウトで切り替え、それ以外を連続とした。

## 全体の流れ

| 区間 | コマ | カメラ | 音 |
| --- | --- | --- | --- |
| 宇宙→火星→太陽→狩猟 | 01〜10 | 連続ワンカメラ（v4 と同じ） | v4 と同じ |
| 満月→海→工房→設計図 | 11〜17 | 連続ワンカメラ（v4 と同じ） | 夜の静けさから工房の環境音 |
| 設計図→組み立て→5カウント | 18〜20 | 設計図の真俯瞰から 3D 実体化して発射場へ。引きの全景から弧を描いて機体の裏側・下方へ回り込む | 無線交信と5カウントが始まり、カメラの回り込みをカウントに合わせる |
| 点火→ホワイトアウト | 21〜22 | カウント0でカメラ位置を固定し、離陸を追ってチルトのみ。続けて真下から噴射口を見上げる | 点火の轟音が最大になり、炎と砂埃のホワイトアウトで無音へ落とす |
| 月面 | 23〜25 | 白煙が晴れると月面のレゴリス。星条旗の影から、ズームアウトで飛行士・LM・地球の全貌へ | 無音のまま月面へ。必要なら最小限の環境音 |
| バイザー→AURORA→火星 | 26〜31 | 25 の飛行士のバイザーへ寄って 26 につなぎ、以降は v4 の 27〜32 と同じ | v4 と同じ。31 で `Dear Mars` と暗転 |

## 全31コマ

尺は [spec.py](../../../tools/previs_onecut/v4/spec.py) の暫定時刻と新規 Beat の内容から見積もった**目安**。[決定事項](../decisions.md#採用済み)に従って試写時に調整した。現行版は [V8 の上映時計](../../../tools/previs_onecut/retake_v8/clock8.py)に合わせる。

| # | 画像 | カット | 尺目安 | カメラワーク・演出 | 音 |
| ---: | --- | --- | ---: | --- | --- |
| 01 | <img src="frames/01_starfield.jpg" width="200"> | Starfield | 約2.5秒 | 静かな深宇宙へゆっくり前進 | 静寂から立ち上がる |
| 02 | <img src="frames/02_aurora_enters.jpg" width="200"> | AURORA Enters | 約3秒 | 左下手前から AURORA が右上へ横切り、緩く追従 | v4 と同じ |
| 03 | <img src="frames/03_approach_to_mars.jpg" width="200"> | Approach to Mars | 約2.5秒 | 進行方向へパンし火星が現れる | v4 と同じ |
| 04 | <img src="frames/04_dear_mars_title.jpg" width="200"> | Dear Mars | 約3秒 | 火星中央にタイトル表示 | v4 と同じ |
| 05 | <img src="frames/05_mars_ignites_pullback.jpg" width="200"> | Mars Ignites During Pullback | 約4秒 | 火星が発火し、同時にプルバック開始 | v4 と同じ |
| 06 | <img src="frames/06_sun_emerges_blue_sky.jpg" width="200"> | Sun Emerges into Blue Sky | 約4秒 | 引きながら火星が太陽へ、宇宙が青空へ変わる | v4 と同じ |
| 07 | <img src="frames/07_descent_into_valley.jpg" width="200"> | Descent into the Valley | 約4.5秒 | 下方へ降下・チルトダウンしサバンナへ | v4 と同じ |
| 08 | <img src="frames/08_under_the_mammoth.jpg" width="200"> | Under the Mammoth | 約4.5秒 | 超ローアングルでマンモスの股下をくぐる | v4 と同じ |
| 09 | <img src="frames/09_orbit_into_chase.jpg" width="200"> | Orbit into the Chase | 約4.5秒 | 後ろへ回り込み、狩人3人がフレームイン | v4 と同じ |
| 10 | <img src="frames/10_wide_pursuit.jpg" width="200"> | Wide Pursuit | 約4.5秒 | 引いて高さを上げ、並走のワイド | v4 と同じ |
| 11 | <img src="frames/11_hunt_at_dusk.jpg" width="200"> | Hunt at Dusk | 約4.5秒 | 並走のまま昼→夜、太陽が満月へ変わる | v4 と同じ |
| 12 | <img src="frames/12_full_moon.jpg" width="200"> | Full Moon | 約4.5秒 | 満月へチルトアップ＆ズームイン | v4 と同じ |
| 13 | <img src="frames/13_moonlit_ocean.jpg" width="200"> | Moonlit Ocean | 約5秒 | 満月を中央に保って後退、夜の海 | v4 と同じ |
| 14 | <img src="frames/14_workshop_reveal.jpg" width="200"> | Workshop Reveal | 約3.5秒 | 窓の内側へ後退し工房と設計者が現れる | 工房の環境音 |
| 15 | <img src="frames/15_drafting_saturn_v.jpg" width="200"> | Drafting the Saturn V | 約3.5秒 | 机手前からわずかに寄る。作図 | 鉛筆の音 |
| 16 | <img src="frames/16_camera_rises_orbits_left.jpg" width="200"> | Camera Rises and Orbits Left | 約3.5秒 | 上昇しながら反時計回りに約45°回り込む | v4 と同じ |
| 17 | <img src="frames/17_blueprint_overhead.jpg" width="200"> | Blueprint Overhead | 約3.5秒 | 設計者視点の正面真俯瞰。手が紙から離れる | 静かに間を置く |
| 18 | <img src="frames/18_blueprint_materialization.jpg" width="200"> | **Beat 1** 設計図からの実体化 | 約3秒 | 17 の設計図の線画がワイヤーフレームから 3D の機体へ実体化し、紙が発射場へ溶けていく | 環境音が工房から屋外へ移る |
| 19 | <img src="frames/19_rocket_assembly_wide.jpg" width="200"> | **Beat 2** 組み立て全景 | 約3秒 | 引きの全景。部品が組み上がって機体が完成する | 無線交信が入り、5カウントが始まる |
| 20 | <img src="frames/20_countdown_orbit_approach.jpg" width="200"> | **Beat 3** カウント中の回り込み | 約5秒 | 5カウントに合わせて弧を描き、機体の裏側・下方へ接近する | 5→1 のカウント |
| 21 | <img src="frames/21_ignition_liftoff.jpg" width="200"> | **Beat 4** 点火・離陸 | 約2秒 | カウント0。カメラ位置を固定したまま F-1 点火と離陸開始を見上げる（固定チルト） | 点火の轟音 |
| 22 | <img src="frames/22_nozzles_overhead_whiteout.jpg" width="200"> | **Beat 5** 噴射口とホワイトアウト | 約2秒 | 真下から噴射口を見上げ、炎と砂埃で画面が白く飛ぶ | 轟音の頂点から無音へ |
| 23 | <img src="frames/23_lunar_regolith.jpg" width="200"> | **Beat 6** 月面レゴリス | 約2.5秒 | 白煙が晴れると、地上の発射場ではなく無音の月面 | 無音 |
| 24 | <img src="frames/24_lunar_flag_shadow.jpg" width="200"> | **Beat 7** 旗の影 | 約2.5秒 | 旗竿が刺さり、星条旗の影が月面に落ちる | 無音（必要なら刺さる音だけ） |
| 25 | <img src="frames/25_lunar_pullout_reveal.jpg" width="200"> | **Beat 8** 月面の全貌 | 約3秒 | ズームアウトで宇宙飛行士・着陸船・地球を見せる | 無音のまま |
| 26 | <img src="frames/26_visor_closeup.jpg" width="200"> | Visor Close-up | 約2秒 | 25 の飛行士のバイザーへズームアップ。アポロ時代から未来への転換点 | 無音から音楽が戻り始める |
| 27 | <img src="frames/27_window_pullout.jpg" width="200"> | Window Pull-out | 約1.5秒 | 26 と同じバイザーからそのままズームアウトすると、AURORA の台形3面窓の外へ場面が変わっている | v4 と同じ |
| 28 | <img src="frames/28_aurora_flypast.jpg" width="200"> | AURORA Fly-past | 約1.5秒 | カメラ横を AURORA が追い越し、後方へ回り込む | v4 と同じ |
| 29 | <img src="frames/29_aurora_reveal.jpg" width="200"> | AURORA Reveal | 約1.5秒 | 後方から全景を見せる | v4 と同じ |
| 30 | <img src="frames/30_toward_mars.jpg" width="200"> | Toward Mars | 約1.5秒 | ズームアウトで火星へ向かう AURORA | v4 と同じ |
| 31 | <img src="frames/31_finale_dear_mars.jpg" width="200"> | Finale: Dear Mars | 約3秒 | 04 と対になる火星と `Dear Mars` | 最終和音から暗転 |

合計の目安は約99秒（v4 の暫定 101.5 秒より短い）。

## v4 との違いと未確認事項

以下は絵コンテ作成時点の比較。映像化後の確認結果は [V7 の審査](../../../tools/previs_onecut/retake_v7/review/README.md)と [V8 の検品](../../../tools/previs_onecut/retake_v8/review/README.md)に記録した。

- 打ち上げ（v4 の 19〜22）は船内・F-1極近・遠景のマルチカットだった。v5 は 18〜22 を設計図から点火まで途切れないカメラにし、ホワイトアウトで月面へつなぐ。段分離・CSM と LM の航行・月の出現・LM の降下（v4 の 22〜25）は描かない。
- v4 の不変ルールとの差:
  - 旗: 画像（24・25）は星条旗だが、映像では国際探査旗を使う（2026-12-18 決定）。
  - 飛行士: 女性1人にする（2026-12-18 決定）。25 の画像は体型を描き分けていない。Beat 8 のバイザーは金色だが、v4 の「下ろしきって素顔を映さない」の確認はしていない。
  - 発射場: Beat 1〜2 は v4 の海岸岬と同じ方向性だが、VAB・砂浜の位置などの一致は確認していない。Beat 3 は夕景で、v4 の朝の空と異なる（2026-12-18、暫定で夕景のまま進めると決定）。
- 新規 Beat は画像生成の静止画で、3D 化と動きの確認はしていない。
