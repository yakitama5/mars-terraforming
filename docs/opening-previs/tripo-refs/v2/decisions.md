# Tripo v2 の仕分けと差し替え履歴

[画像とモデルの対応](../README.md) ／ [参照画像ギャラリー](review_gallery.html) ／ [制作表](../../../../tools/previs_onecut/assets/manifests/dearmars_assets_master.csv)

## 現在の内訳

2026-12-29 に制作表、[生成記録](../../../../tools/previs_onecut/assets/manifests/tripo_state.json)と [流用先](reuse.tsv) を照合した。対象は **80件**。70件を FBX として生成し、10件は既存の GLB を使う。制作表の生成待ち・再制作待ちはいずれも0件。旧 `p4_06` の分割で対象が1件増え、石槍は生成済みに変わった。採用カットは[シーン別の記録](../../scenes/README.md)で確認する。

## 分割直後の判断（履歴）

以下は初回79件の目視仕分けに画像のリテイクを反映した時点。後続の制作と FBX 7件の差し替えにより、下表の保留と流用の内訳は変わった。

| 区分 | status | 件数 | 方針 |
|---|---|---|---|
| 生成済み | `done` | 11 | Drive `tripo_v2` に FBX 生成済み（p1_01〜p1_11） |
| 既存流用 | `reuse` | 11 | 既存アセットを使い、3D化をスキップ |
| 要リテイク | `retake` | 0（完了。下記） | リテイク済みで `todo` へ移行 |
| 新規3D化 | `todo` | 58 | 参照画像のまま Tripo 3D 化へ投入（旧53＋リテイク完了5モデル） |
| 計 | | 80 | p4_06 を 2 モデルに分割したため 79 → 80 |

### 初回の生成済み（done 11件）
- `p1_01_s1_fin_fairing`
- `p1_02_interstage_s1_s2`
- `p1_03_interstage_s2_s4b`
- `p1_04_service_module`
- `p1_05_cable_tunnel`
- `p1_06_rcs_pod`
- `p1_07_hammerhead_crane`
- `p1_08_swing_arm_crew`
- `p1_09_swing_arm_fuel`
- `p1_10_mlp_side_deck`
- `p1_11_crawler_track`

### 初回の既存流用（reuse 11件）
- `p1_24_bankers_lamp`
- `p1_26_set_square`
- `p1_27_brass_compass`
- `p1_30_vintage_bookshelf`
- `p1_31_stacked_books`
- `p2_16_chest_camera_tools`
- `p4_01_woolly_mammoth`
- `p4_02_hunter_a`
- `p4_03_hunter_b`
- `p4_04_hunter_c`
- `p4_05_stone_spear`

### 当初のリテイク完了（retake 4件・5モデル → すべて todo）
| ID | リテイク内容 |
|---|---|
| `p2_06_lunar_astronaut` | 4面図リテイク済（`p2_06_lunar_astronaut_views/01_front〜04_left.jpg` でマルチビュー生成＋Auto-Rig） |
| `p2_08_lunar_flag` | 縦ポール延長リテイク済 |
| `p3_04_aurora_pilot` | 4面図リテイク済（`p3_04_aurora_pilot_views/01_front〜04_left.jpg` でマルチビュー生成＋Auto-Rig） |
| `p4_06a_stone_axe` / `p4_06b_leather_pouch` | 旧 `p4_06_stone_axe_pouch` を石製手斧・革製腰袋の単体 2 件に分割 |

旧画像は `_retake_backup/`（手元のみ・コミット対象外）に退避。

### 当初の新規3D化（todo 53件＋リテイク完了5モデル）
`p4_12_tall_grass_cluster`: 大量散布は既存Scene2の草を流用し、アップで映す草だけTripoで高精細に1モデル新規作成。

- `p1_12_pad_rail_tray`
- `p1_13_pipe_rack_valves`
- `p1_14_transformer_a`
- `p1_15_control_box_b`
- `p1_16_lightning_mast`
- `p1_17_water_tower`
- `p1_18_lox_tanker_truck`
- `p1_19_mobile_crane`
- `p1_20_nasa_van`
- `p1_21_nasa_pickup`
- `p1_22_guardrail_fence`
- `p1_23_drafting_table`
- `p1_25_t_square`
- `p1_28_desk_model_v2`
- `p1_29_desk_model_saturn`
- `p1_32_blueprint_rolls`
- `p2_01_lm_ascent_stage`
- `p2_02_lm_descent_stage`
- `p2_03_lm_landing_leg`
- `p2_04_lm_ladder_porch`
- `p2_05_lm_antennas`
- `p2_07_hero_helmet_shell`
- `p2_09_lunar_boulder_l1`
- `p2_10_lunar_boulder_l2`
- `p2_11_lunar_boulder_m1`
- `p2_12_lunar_boulder_m2`
- `p2_13_lunar_rocks_small`
- `p2_14_alsep_station`
- `p2_15_laser_reflector`
- `p3_01_aurora_cockpit_hull`
- `p3_02_aurora_seat`
- `p3_03_aurora_console`
- `p3_05_aurora_hab_a`
- `p3_06_aurora_hab_b`
- `p3_07_docking_ring`
- `p3_08_truss_backbone`
- `p3_09_solar_wing`
- `p3_10_radiator_panel`
- `p3_11_propellant_tank_a`
- `p3_12_propellant_tank_b`
- `p3_13_aft_gold_foil_ring`
- `p3_14_main_engine_nozzle`
- `p3_15_aurora_rcs_block`
- `p3_16_high_gain_dish`
- `p3_17_sensor_mast`
- `p3_18_robotic_arm`
- `p3_19_pipe_module`
- `p4_07_acacia_tree_a`
- `p4_08_acacia_tree_b`
- `p4_09_savanna_rock_a`
- `p4_10_savanna_rock_b`
- `p4_11_dead_log`
- `p4_12_tall_grass_cluster`

## FBX 7件リテイク完了（2026-12-19・`done` 70 / `reuse` 10 / 計 80 件）

一次検品と目視を受け、HD v3.5 `detailed`・単体参照画像から再生成。`face_limit` はすべて指定値で受理された。

| ID | face_limit | 解像度 | FBX bytes | 新 Drive File ID |
|---|---:|---|---:|---|
| `p1_07_hammerhead_crane` | 100,000 | 8K | 17,290,028 | `1Ix3QFkU10g1NsEoJa-w_SO76CzGB71_t` |
| `p1_08_swing_arm_crew` | 100,000 | 4K | 12,353,004 | `1u1UeXcRRziIEUrya2XYlvnyTcC8XZb9L` |
| `p1_10_mlp_side_deck` | 100,000 | 4K | 10,671,612 | `1B5QCjOuEUgiafsqynFO9QNcSAIgldO-E` |
| `p1_11_crawler_track` | 100,000 | 8K | 17,384,796 | `1OEkZzedZKvJVtJnZVqJZj6hoYP0H51BK` |
| `p4_05_stone_spear` | 50,000 | 4K | 7,725,596 | `1lE_S2g4TybsUBZo18c0nO3Ny4NWyM5fX` |
| `p1_14_transformer_a` | 80,000 | 4K | 9,669,804 | `1sX7Njd2cwB8oUxGgC7A9DXsPQFXfjAEd` |
| `p3_10_radiator_panel` | 80,000 | 4K | 14,521,132 | `1rMYuQ_I-iOyl6_LpkDDNqKT-wwKe55vn` |

`p4_05_stone_spear` は `reuse`→`done`（旧流用 GLB は 3 本癒着のため廃止。ギャラリーの REUSE 対応表からも除外）。

### 差し替え前の Drive ID（比較記録）

復元先は[OP 用台帳](../../../assets/op/models.yaml)の ID を使う。ここに記載した ID は旧版の識別用。

- `p1_07_hammerhead_crane`: `1oCihCX_zpQlxObUjQTursjOigrnkF004`
- `p1_08_swing_arm_crew`: `1-NNW_5-oOChI1oatOXTHcfmPrM34a5xv`
- `p1_10_mlp_side_deck`: `1w3KdteCui9cEDoIMdxiQs8eryCVz3tUR`
- `p1_11_crawler_track`: `1T61kank3YZn1IqDV1IeO0r91NOjmxx4I`
- `p1_14_transformer_a`: `1-wT2JxDJLUW-SGfcy3_YPqIiSh2gCr_H`
- `p3_10_radiator_panel`: `1_0OwfYDQd9AHLpT-U4-psLbsx1N6apvu`
- `p1_08_swing_arm_crew` 前回残りの重複コピー: `13zYk1Gv9a4DfLzqxOfISUGklOMVIsH3M`

旧ローカル FBX は `tools/previs_onecut/assets/tripo_v2/_retake_backup/`（Git 対象外）。比較シートは `v2_gallery_models/_f3d_check/retake_v2/retake_compare.jpg`（Git 対象外）。
