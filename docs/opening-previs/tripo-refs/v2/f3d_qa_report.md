# Dear Mars v2 ギャラリーモデル 一次視覚検品レポート（f3d）

- **検品日**: 2026-12-19
- **対象**: `tools/previs_onecut/assets/v2_gallery_models/` 全 80 アセット（`done` 69 件＋`reuse` 11 件）
- **比較対象**: `docs/opening-previs/tripo-refs/v2/<id>_ref.jpg`
- **レンダリング条件**: `f3d` 4.0.1（`cocoa` バックエンド）、640×640、斜め前（azimuth 35° / elevation 20°）・斜め後ろ（azimuth 215° / elevation 20°）の 2 アングル
- **検証範囲**: 比較シート 10 枚（全 80 件）＋重点・疑義対象 16 アングルの原寸 PNG（640×640）拡大確認

---

## 1. 総合判定集計

| 判定 | 件数 | 割合 | 備考 |
|---|---:|---:|---|
| **OK** | **75** | 93.8% | 形状・テクスチャ・背面整合性ともにそのまま使用可 |
| **要微調整（Blender 側対応可）** | **3** | 3.8% | 色調補正や簡易パーツ／枠組みの追加で対応可 |
| **要リテイク（再生成推奨）** | **2** | 2.5% | 重大な形状癒着・破綻あり |
| **描画エラー** | **0** | 0.0% | 全 80 件 × 2 アングル（160 枚）正常書き出し |
| **合計** | **80** | 100.0% | Phase 1: 32 / Phase 2: 16 / Phase 3: 19 / Phase 4: 13 |

### Phase 別内訳

| Phase | 合計 | OK | 要微調整 | 要リテイク | 描画エラー |
|---|---:|---:|---:|---:|---:|
| Phase 1（Apollo Launch / Workshop） | 32 | 29 | 2 | 1 | 0 |
| Phase 2（Lunar） | 16 | 15 | 1 | 0 | 0 |
| Phase 3（AURORA） | 19 | 19 | 0 | 0 | 0 |
| Phase 4（Prehistoric） | 13 | 12 | 0 | 1 | 0 |

---

## 2. 要リテイク・要微調整 一覧

### 要リテイク（再生成推奨）：2 件

| ID | status | 問題点（視覚検品所見） | 推奨アクション |
|---|---|---|---|
| `p1_08_swing_arm_crew` | `done` | トラス全体が真っ赤な樹脂状の塊に肉厚化・癒着しており、格子構造が破綻。右端の白いクルーアクセスルームもぐにゃぐにゃに溶け、左端も白い謎の穴あきプレート状になっている。テクスチャ色味も参照画像（錆茶トラス）から大きく乖離。 | Tripo にて新規再生成（`p1_09_swing_arm_fuel` は綺麗に抜けているため、同系統のプロンプト・設定を参考に再生成を推奨）。 |
| `p4_05_stone_spear` | `reuse` | 1 本の石槍ではなく、**3 本の棒（左右に石鏃付き 2 本＋中央に先端のない棒 1 本）が平行に密着・癒着した板状の束**になっている。狩人に 1 本の槍として持たせる用途にそのまま使えず、切り出しでも側面が欠ける。 | 単体の石槍として Tripo で新規生成するか、Blender で木柄＋石鏃をシンプルに作り直すことを推奨。 |

### 要微調整（Blender 側対応可）：3 件

| ID | status | 問題点（視覚検品所見） | 推奨アクション |
|---|---|---|---|
| `p1_07_hammerhead_crane` | `done` | トラス・フック・旋回リングの造形自体は良好だが、テクスチャが参照画像（くすんだ錆赤・鉄骨）と乖離し、玩具のような原色の赤＆黄色になっている。また下部ペデスタル柱は参照より短く旋回リングのみ。 | Blender のシェーダーで Base Color に Hue/Saturation/Value 調整（彩度・明度ダウン＋錆赤寄せ）を適用。必要に応じて下部に簡易円筒ペデスタルを追加。 |
| `p1_30_vintage_bookshelf` | `reuse` | 4K 版の「本の列（10 冊、1 冊斜め立て掛け）」自体は高精細で高品質だが、**本棚本体（木製シェルフ枠・棚板）が無い**。本棚単体としてのポン置き流用は不可。 | Blender 側でシンプルな木製本棚の箱組み（外枠＋棚板）を作成し、この本の列を各段に複製・反転配置して使用する（用途上これで十分代用可能）。 |
| `p2_16_chest_camera_tools` | `reuse` | ハッセルブラッド型月面カメラ（照準リング・巻き上げレバー・レンズ鏡筒）の造形・質感は極めて高品質。ただし参照画像手前の採取ツール（スコップ）は含まれない。 | 宇宙飛行士の胸部マウントカメラ用途であれば**そのまま流用で全く問題なし**。採取スコップが映るカットがある場合のみ Blender 側で簡易スコップを追加。 |

---

## 3. 重点チェック項目 所見

### 1. 細い構造物の形状破綻・欠け・癒着
- **`p1_16_lightning_mast`（避雷塔）**: **OK** — 上端の細い避雷針からトラス格子・脚部まで千切れや癒着なし。
- **`p1_22_guardrail_fence`（フェンス）**: **OK** — 縦格子・ガードレール・ボルト台座すべて綺麗に分離。
- **`p2_04_lm_ladder_porch`（はしご）**: **OK** — ポーチ手すり・踏み板・はしご段すべて途切れず正常。
- **`p2_08_lunar_flag`（旗ポール）**: **OK** — 縦ポール・横バー・星マーク入り旗面すべて千切れなし。
- **`p3_08_truss_backbone`（トラス）**: **OK** — 斜材・枠組みが綺麗に貫通し破綻なし。
- **`p4_12_tall_grass_cluster`（草）**: **OK** — 穂先まで 1 本ずつ立ち上がり、塊化・癒着なし。
- **その他（補足）**: `p2_03_lm_landing_leg`・`p1_11_crawler_track` も原寸確認の結果、全支柱・履帯とも欠けや断片化なく正常。一方、上記以外の `p1_08_swing_arm_crew` と `p4_05_stone_spear` に重大な癒着を検出。

### 2. 4 面図キャラの整合性
- **`p2_06_lunar_astronaut`（月面飛行士）**: **OK** — ゴールドバイザー、胸部コントロールユニット、NASA/国旗パッチ、背面 PLSS（アンテナ含む）、グローブの指、ブーツまで正面・背面とも破綻なし。
- **`p3_04_aurora_pilot`（AURORA パイロット）**: **OK** — ゴールドバイザー、全身ハーネス、背面小型パック、関節プロテクター、手足のプロポーションすべて整合性良好。

### 3. 参照画像との乖離・背面潰れ
- 要リテイク 2 件（`p1_08`, `p4_05`）および色味乖離の `p1_07` を除き、全アセットで参照画像との構造的一致度が高い。
- 背面側が極端に潰れたりテクスチャが引き伸びたりしている破綻アセットは見られなかった（`p4_02`〜`p4_04` の流用ハンター 3 名は参照画像と細部の衣装差があるが、3D モデル単体として前後とも高品質で破綻なし）。

### 4. テクスチャ異常（特に 1K 書き出し）
- 真っ白・真っ黒・UV 崩壊は 0 件。
- 1K 書き出しの **`p1_22_guardrail_fence`** は原寸確認でも `"CAUTION / RESTRICTED AREA / LAUNCH PAD ACCESS"` の文字がはっきり判読でき、ボケ異常なし。
- 1K 書き出しの **`p4_12_tall_grass_cluster`** も色味・輪郭ともに自然でボケ異常なし。

### 5. Blender 後加工前提の形状
- **`p2_07_hero_helmet_shell`（ヘルメット外殻）**: **OK** — 原寸確認済み。前面の顔開口部および底面の首リングが綺麗に中空貫通しており、顔モデル・バイザーの差し込みに適したシェル形状。
- **`p3_01_aurora_cockpit_hull`（船首外殻）**: **OK** — 原寸確認済み。前面コックピットの全 5 枚窓および後部ドッキング側が中空に貫通（内部リブ構造も確認可）。ガラス板（Glass BSDF）の差し込みにそのまま使える。
- **`p3_03_aurora_console`（コンソール）**: **OK** — 原寸確認済み。中央大型ディスプレイ・左右サブディスプレイ・下段モニターの枠が明確に凹み区画されており、Blender 側で Emission 発光プレーンを配置しやすい。

### 6. 既存流用の近似 2 件の所見
- **`p1_30_vintage_bookshelf`（本の列のみ代用）**: 本自体の品質は非常に高いが棚本体が一切ないため、本棚としての単体流用は不可。Blender 側でシンプルな木製シェルフ枠を組んで本の列を載せれば十分に実用的（→ **要微調整**）。
- **`p2_16_chest_camera_tools`（カメラのみ代用）**: カメラ単体の再現度・金属質感が非常に高く、胸部マウントカメラ用途ならそのまま流用で問題なし。採取スコップが必須となるショットがある場合のみ Blender で簡易追加（→ **要微調整**）。

---

## 4. 全 80 アセット判定一覧

| ID | status | 判定 | メモ |
|---|---|---|---|
| `p1_01_s1_fin_fairing` | done | OK | 形状・白黒パターン良好 |
| `p1_02_interstage_s1_s2` | done | OK | 内壁リブ・塗装良好 |
| `p1_03_interstage_s2_s4b` | done | OK | 形状・塗装良好 |
| `p1_04_service_module` | done | OK | ノズル・RCS 良好 |
| `p1_05_cable_tunnel` | done | OK | 細長形状・ディテール良好 |
| `p1_06_rcs_pod` | done | OK | 4 方向ノズル良好 |
| `p1_07_hammerhead_crane` | done | **要微調整** | 造形良好だが原色赤黄に乖離・下部柱短め（Blender で色調補正可） |
| `p1_08_swing_arm_crew` | done | **要リテイク** | 赤い塊に癒着・破綻、先端ルームも溶解 |
| `p1_09_swing_arm_fuel` | done | OK | トラス抜け・形状良好 |
| `p1_10_mlp_side_deck` | done | OK | 手すり・はしご・配管良好 |
| `p1_11_crawler_track` | done | OK | 原寸確認済。2 連履帯・旋回マウント良好 |
| `p1_12_pad_rail_tray` | done | OK | 形状・質感良好 |
| `p1_13_pipe_rack_valves` | done | OK | 配管・バルブ分離良好 |
| `p1_14_transformer_a` | done | OK | 碍子・警告帯まで良好 |
| `p1_15_control_box_b` | done | OK | 扉・配管・背面良好 |
| `p1_16_lightning_mast` | done | OK | 避雷針先端まで千切れなし |
| `p1_17_water_tower` | done | OK | タンク・トラス脚良好 |
| `p1_18_lox_tanker_truck` | done | OK | 車体・タンク良好 |
| `p1_19_mobile_crane` | done | OK | 車体・ブームトラス良好 |
| `p1_20_nasa_van` | done | OK | 前後とも形状・塗装良好 |
| `p1_21_nasa_pickup` | done | OK | 車体・荷台機材良好 |
| `p1_22_guardrail_fence` | done | OK | 原寸確認済。格子破綻なし、1K でも CAUTION 文字鮮明 |
| `p1_23_drafting_table` | done | OK | 天板・脚・引き出し良好 |
| `p1_24_bankers_lamp` | reuse | OK | 緑シェード・真鍮質感良好 |
| `p1_25_t_square` | done | OK | 形状・木目良好 |
| `p1_26_set_square` | reuse | OK | 形状・質感良好 |
| `p1_27_brass_compass` | reuse | OK | 4K ディテール良好 |
| `p1_28_desk_model_v2` | done | OK | チェッカー塗装・台座良好 |
| `p1_29_desk_model_saturn` | done | OK | 脱出塔先端まで良好 |
| `p1_30_vintage_bookshelf` | reuse | **要微調整** | 本の列のみ（高品質）。Blender で本棚枠を自作して配置 |
| `p1_31_stacked_books` | reuse | OK | 革装丁の積書良好 |
| `p1_32_blueprint_rolls` | done | OK | 図面束・紐結び良好 |
| `p2_01_lm_ascent_stage` | done | OK | 多面体・スラスター良好 |
| `p2_02_lm_descent_stage` | done | OK | 金箔シワ・八角構造良好 |
| `p2_03_lm_landing_leg` | done | OK | 原寸確認済。全ストラット・パッド・プローブ正常接続 |
| `p2_04_lm_ladder_porch` | done | OK | はしご段・手すり千切れなし |
| `p2_05_lm_antennas` | done | OK | パラボラ・支柱良好 |
| `p2_06_lunar_astronaut` | done | OK | 原寸確認済。4 面図整合性・PLSS・バイザー・手足良好 |
| `p2_07_hero_helmet_shell` | done | OK | 原寸確認済。前面開口・底面とも中空貫通で後加工可 |
| `p2_08_lunar_flag` | done | OK | ポール・横バー・星柄旗面良好 |
| `p2_09_lunar_boulder_l1` | done | OK | 形状・岩質感良好 |
| `p2_10_lunar_boulder_l2` | done | OK | 形状・岩質感良好 |
| `p2_11_lunar_boulder_m1` | done | OK | 形状・岩質感良好 |
| `p2_12_lunar_boulder_m2` | done | OK | 形状・岩質感良好 |
| `p2_13_lunar_rocks_small` | done | OK | 小岩群良好 |
| `p2_14_alsep_station` | done | OK | パネル・アンテナ・脚部良好 |
| `p2_15_laser_reflector` | done | OK | 格子アレイ・脚部良好 |
| `p2_16_chest_camera_tools` | reuse | **要微調整** | カメラ単体は極めて高品質で流用可。スコップ必要時のみ追加 |
| `p3_01_aurora_cockpit_hull` | done | OK | 原寸確認済。前面 5 枚窓・後端とも貫通、ガラス差込可 |
| `p3_02_aurora_seat` | done | OK | ハーネス・背面まで良好 |
| `p3_03_aurora_console` | done | OK | 原寸確認済。画面枠明確、発光面差込容易 |
| `p3_04_aurora_pilot` | done | OK | 原寸確認済。4 面図整合性・背面パック・手足良好 |
| `p3_05_aurora_hab_a` | done | OK | "MODULE A" 印字含め高精度 |
| `p3_06_aurora_hab_b` | done | OK | 外装・窓枠良好 |
| `p3_07_docking_ring` | done | OK | 中央貫通・ディテール良好 |
| `p3_08_truss_backbone` | done | OK | トラス抜け・斜材良好 |
| `p3_09_solar_wing` | done | OK | パネル・基部良好 |
| `p3_10_radiator_panel` | done | OK | パネル・支柱良好 |
| `p3_11_propellant_tank_a` | done | OK | 球形タンク・フレーム良好 |
| `p3_12_propellant_tank_b` | done | OK | 円筒タンク・フレーム良好 |
| `p3_13_aft_gold_foil_ring` | done | OK | 中央貫通・金箔ディテール良好 |
| `p3_14_main_engine_nozzle` | done | OK | ノズル・配管良好 |
| `p3_15_aurora_rcs_block` | done | OK | ノズル群良好 |
| `p3_16_high_gain_dish` | done | OK | ディッシュ・支柱・基部良好 |
| `p3_17_sensor_mast` | done | OK | 細トラス・上部センサー良好 |
| `p3_18_robotic_arm` | done | OK | 関節・アーム構造良好 |
| `p3_19_pipe_module` | done | OK | 配管・モジュール良好 |
| `p4_01_woolly_mammoth` | reuse | OK | 73MB 高解像度版。体毛・牙・背面良好 |
| `p4_02_hunter_a` | reuse | OK | 造形・手足・背面良好 |
| `p4_03_hunter_b` | reuse | OK | 造形・手足・背面良好 |
| `p4_04_hunter_c` | reuse | OK | 造形・手足・背面良好 |
| `p4_05_stone_spear` | reuse | **要リテイク** | 原寸確認済。3 本（石鏃 2＋棒 1）が平行癒着した束状 |
| `p4_06a_stone_axe` | done | OK | 石刃・木柄・紐良好 |
| `p4_06b_leather_pouch` | done | OK | 造形・革質感良好 |
| `p4_07_acacia_tree_a` | done | OK | 幹・枝・葉冠良好 |
| `p4_08_acacia_tree_b` | done | OK | 幹・枝・葉冠良好 |
| `p4_09_savanna_rock_a` | done | OK | 形状・岩質感良好 |
| `p4_10_savanna_rock_b` | done | OK | 形状・岩質感良好 |
| `p4_11_dead_log` | done | OK | 木肌・断面良好 |
| `p4_12_tall_grass_cluster` | done | OK | 原寸確認済。穂先まで分離、1K テクスチャ異常なし |

---

## 5. 比較シート画像一覧（`.gitignore` 対象内）

- `tools/previs_onecut/assets/v2_gallery_models/_f3d_check/sheets/sheet_p1_01.jpg`（p1_01〜p1_08）
- `tools/previs_onecut/assets/v2_gallery_models/_f3d_check/sheets/sheet_p1_02.jpg`（p1_09〜p1_16）
- `tools/previs_onecut/assets/v2_gallery_models/_f3d_check/sheets/sheet_p1_03.jpg`（p1_17〜p1_24）
- `tools/previs_onecut/assets/v2_gallery_models/_f3d_check/sheets/sheet_p1_04.jpg`（p1_25〜p1_32）
- `tools/previs_onecut/assets/v2_gallery_models/_f3d_check/sheets/sheet_p2_01.jpg`（p2_01〜p2_08）
- `tools/previs_onecut/assets/v2_gallery_models/_f3d_check/sheets/sheet_p2_02.jpg`（p2_09〜p2_16）
- `tools/previs_onecut/assets/v2_gallery_models/_f3d_check/sheets/sheet_p3_01.jpg`（p3_01〜p3_10）
- `tools/previs_onecut/assets/v2_gallery_models/_f3d_check/sheets/sheet_p3_02.jpg`（p3_11〜p3_19）
- `tools/previs_onecut/assets/v2_gallery_models/_f3d_check/sheets/sheet_p4_01.jpg`（p4_01〜p4_07）
- `tools/previs_onecut/assets/v2_gallery_models/_f3d_check/sheets/sheet_p4_02.jpg`（p4_08〜p4_12）
