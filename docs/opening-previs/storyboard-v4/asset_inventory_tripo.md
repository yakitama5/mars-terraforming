# Dear Mars OP 全8シーン・全32コマ 3Dアセット棚卸し＆Tripo Pro 生成マスター仕様（Step 2）

確定した [絵コンテ v4（全32コマ）](README.md) に基づき、やり直し（リワーク）を発生させないために **全シーンに必要な 3Dモデル・キャラクター・宇宙船・小物・背景・地形・VFX** を漏れなく棚卸しし、**Tripo Pro（MCP経由）で生成するもの／既存実測データを再利用するもの／Blender 4.5（Colab GPU）で直接構築するもの** を厳密に切り分けた制作設計書です。

---

## 1. 作り直しを防ぐ Tripo Pro 品質ルール（最重要）

Tripo Pro（Image-to-3D / Multiview-to-3D + Auto-Rigging）で一発高品質を出すため、Codex CLI で作成する全リファレンス原画シートに以下を厳守します。

1. **背景・ライティングの厳格指定（アルベド焼き込み防止）**
   - 背景は **単色の無地ライトグレー（`#E6E6E6`）または純白**。影・星空・炎・煙・地面を一切描かない（炎や煙は Tripo で謎の塊メッシュ化するため厳禁）。
   - 照明は **均一でフラットなスタジオ拡散光**（強い逆光や黒潰れ陰影をテクスチャに焼き込まない。ドラマチックな明暗は Step 4 の Blender Cycles で付与する）。
2. **キャラクター＆生物のポーズ・パーツ分離**
   - 人型キャラ（狩人3名・設計者・宇宙飛行士3名）は **左右対称の自然な Aポーズ（腕を約30〜40°下向きに開き、指同士・脇・股が密着しない姿勢）** の **4面三面図（正面／右側面／背面／左側面）** で生成し、Tripo Auto-Rigging の破綻を防ぐ。
   - マンモスは **4脚が地面に自然に着いたニュートラル立ち姿（脚同士が重ならない角度）** の **4面図＋斜め前**。
   - **手持ち道具（槍・鉛筆・定規・旗竿）はキャラに持たせず必ず単体パーツとして別生成**する（手が融合してメッシュ破綻するのを防ぎ、Blender で自由にアニメーションさせるため）。
3. **ハードサーフェス＆構造物の切り分けルール**
   - **細い鉄骨トラス（赤い発射塔 LUT）** や **極薄の太陽電池パネル／放熱板**、**文字入りの製図紙** は AI 3D 生成だと溶けたり歪んだりするため、**Blender の精密ジオメトリ＋高解像度 2D テクスチャ** で構築する。
   - **宇宙船の主胴体・操縦席外殻・宇宙服・F-1エンジンベル・工房の工芸小物** など造形密度が命のヒーローアセットを **Tripo Pro** に集中投入する。
4. **画風統一（Civ6 スタイライズド PBR）**
   - 全原画シートで「Civilization VI OP 調の彫刻的・手描き感のあるスタイライズド 3D PBR（程よいウェザリング、完全写実でもカートゥーンでもない質感）」を共通指定する。

---

## 2. 全8シーン × アセット配置マトリクス

| シーン | 対応コマ | 主役 3D（Tripo Pro） | 既存実測アセット再利用 | Blender 4.5 環境・地形・VFX |
| :--- | :--- | :--- | :--- | :--- |
| **Scene 01: 宇宙＆AURORA登場** | `01–04` | `ship_aurora_36m` | `mars_viking_albedo_4k.jpg`, `mars_mola_normal_2k.png`, `eso0932a_milky_way.jpg` | 星空・火星大気リム・`Dear Mars` タイトル |
| **Scene 02: 太陽プルバック＆原始狩猟** | `05–12` | `char_mammoth`, `char_hunter_a/b/c`, `prop_prehistoric_spear`, `env_savanna_acacia` | `moon.jpg` | 火星発火→ピカピカ太陽→昼→夜空遷移、サバンナ地形＆山並み、草（Geometry Nodes）、土煙 VFX |
| **Scene 03: 月明かりの海＆窓後退** | `13–14` | （Scene 04 と同一空間） | `moon.jpg` | 夜の海（Ocean Modifier＋銀色反射道）、薄雲カード、木枠3面窓の壁 |
| **Scene 04: 1950年代工房＆モノクロ設計図** | `14–17` | `char_von_braun`, `prop_bankers_lamp`, `prop_rocket_models_3x`, `prop_workshop_desk_tools`, `prop_workshop_chair` | — | 工房内装（木製机・本棚・窓枠）、**4K モノクロサターンV設計図テクスチャ**（`tex_saturn_v_blueprint_4k.png`） |
| **Scene 05: 海岸岬発射場＆打ち上げ** | `18–21` | `char_astronaut_apollo_female`, `char_astronaut_apollo_male`, `prop_f1_engine_cluster`, `prop_apollo_cockpit_chair` | `nasa_saturn_v.glb`（塗装・質感強化） | 赤い鉄骨発射塔 LUT（3本スイングアーム）、海岸岬コンクリート発射台＆火炎溝、遠景 VAB＆紅白鉄塔、砂浜＆白波の海、司令船キャビン殻＆発光計器、F-1 轟炎・ショックダイヤモンド・垂直ロケットロード煙柱 VFX |
| **Scene 06: 軌道段分離＆月接近** | `22–24` | `ship_apollo_csm`, `ship_apollo_lm`, `prop_sivb_spent_stage` | `earth_blue_marble_*.jpg/png`, `moon.jpg`, `eso0932a_milky_way.jpg` | 地球の青い大気弧＆雲海、真空エンジン噴射プルーム、クレーター高精細月面球 |
| **Scene 07: 月面着陸＆旗立て→バイザー極近** | `25–27` | `ship_apollo_lm`（再利用）, `char_astronaut_apollo_female/male`（再利用）, `env_lunar_boulders` | `earth_blue_marble_*.jpg/png`, `moon.jpg` | 月面クレーター地形＆足跡、下降エンジン月塵 VFX、国際探査旗（**2K 旗テクスチャ**＋竿）、Frame 27 超極近用の滑らかな解析曲面金色バイザー＋襟 |
| **Scene 08: AURORA窓越し→追い越し→火星終幕** | `28–32` | `char_astronaut_mars_future`, `ship_aurora_36m`（再利用） | `mars_viking_albedo_4k.jpg`, `mars_mola_normal_2k.png`, `eso0932a_milky_way.jpg` | AURORA 前方操縦席内装（台形3面窓の内側＋シアン/琥珀発光パネル）、薄型太陽電池4翼＆白放熱板4枚、プラズマ推力、火星＆`Dear Mars` 終幕ロゴ＋暗転 |

---

## 3. Tripo Pro 生成アセット完全リスト（全21体・リワーク防止仕様）

### Batch A1：原始時代＆1950年代キャラクター・生物（5体・要リギング）

| ID | 名称 | 登場コマ | 原画シート形式 | 細部・リワーク防止指定 | Tripo設定 |
|---|---|---|---|---|---|
| `char_mammoth` | ケナガマンモス（大型） | `08–11` | **4面図（正面/左側面/背面/斜め前）** 無地グレー背景 | 絵コンテ Frame 08–10 の赤茶色の長毛・大きく湾曲した白い牙・太い4脚と砂埃の付いた足裏。**歩容アニメしやすいよう4脚を平行かつ接地したニュートラル姿勢**。 | Multiview-to-3D, High detail, Quadruped Rig |
| `char_hunter_a` | 原始の狩人 A（先頭・毛皮肩掛け） | `09–11` | **Aポーズ 4面図（正/側/背/斜）** | Frame 09–10 準拠。長髪・毛皮付き獣皮チュニック・革の脚絆。**両手は空（槍は別モデル）**、指を開きすぎず軽く構え、脇と股に隙間を確保。 | Multiview-to-3D, Humanoid Auto-Rig |
| `char_hunter_b` | 原始の狩人 B（中央・赤褐色の獣皮マント） | `09–11` | **Aポーズ 4面図（正/側/背/斜）** | Frame 10–11 の中央走者。肩に赤褐色の獣皮マント（厚めの彫刻的造形、極薄ペラペラにしない）、革腰布。**両手は空**。 | Multiview-to-3D, Humanoid Auto-Rig |
| `char_hunter_c` | 原始の狩人 C（最後尾・屈強な革装） | `09–11` | **Aポーズ 4面図（正/側/背/斜）** | Frame 10–11 の右端走者。精悍で筋肉質なシルエット、濃い茶色の獣皮ベスト＆脚巻き。**両手は空**。 | Multiview-to-3D, Humanoid Auto-Rig |
| `char_von_braun` | 1950年代ロケット設計者（フォン・ブラウン着想） | `14–17` | **Aポーズ 4面図＋顔アップ参照** | Frame 14–16 準拠の欧州系白人男性（50代前半、銀交じりの後ろ撫でウェーブ髪、肘上まで捲った白いドレスシャツ、グレーのツイードベスト、濃い茶色のネクタイ、スラックス）。顎に手を当てる姿勢（14）と製図前傾姿勢（15–16）の両方をリグで組めるよう **標準Aポーズ＆綺麗な指5本** で生成。 | Multiview-to-3D, Ultra Face/Cloth Detail, Humanoid Auto-Rig |

### Batch A2：宇宙飛行士キャラクター（3体・要リギング）

| ID | 名称 | 登場コマ | 原画シート形式 | 細部・リワーク防止指定 | Tripo設定 |
|---|---|---|---|---|---|
| `char_astronaut_apollo_female` | アポロ宇宙飛行士（女性体型） | `19, 26, 27` | **Aポーズ 4面図（正/側/背/斜）** | Frame 19・26 準拠の白いヴィンテージ宇宙服＋PLSS生命維持バックパック（月面用は着脱可能にするか2種：船内はバックパックなし・月面は装着）。**細身の肩幅・ややスリムな胴体と手袋シルエット**、**金色ミラーバイザー全閉（素顔なし）**。胸のハーネス・リブ織りシワを彫刻的に表現。 | Multiview-to-3D, PBR Metallic Visor, Humanoid Auto-Rig |
| `char_astronaut_apollo_male` | アポロ宇宙飛行士（男性体型） | `19, 26` | **Aポーズ 4面図（正/側/背/斜）** | Frame 19・26 準拠の同型アポロ宇宙服。**明確に広い肩幅・厚みのある胸板と体格**、**金色ミラーバイザー全閉（素顔なし）**。女性体型と並べた際にシルエット差が一目で分かること。 | Multiview-to-3D, PBR Metallic Visor, Humanoid Auto-Rig |
| `char_astronaut_mars_future` | 次世代火星船宇宙飛行士（AURORA搭乗） | `28, 29` | **Aポーズ 4面図（正/側/背/斜）** | Frame 28–29 準拠。アポロ服より洗練された近未来の白い硬質パーツ＋リブ生地ハイブリッド宇宙服、**金色ミラーバイザー全閉（素顔なし）**、スリムなハーネス＆金属ネックリング。Frame 28 の窓越しアップに耐える上半身ディテール。 | Multiview-to-3D, PBR Metallic Visor, Humanoid Auto-Rig |

### Batch B：主役宇宙船＆エンジン極近モジュール（5体・ハードサーフェス）

| ID | 名称 | 登場コマ | 原画シート形式 | 細部・リワーク防止指定 | Tripo設定 |
|---|---|---|---|---|---|
| `ship_aurora_36m` | 現実的 36m モジュール式火星船 **AURORA**（主胴体＋エンジン群） | `02, 03, 28–32` | **4面図（側面/上面/斜め前方/斜め後方）＋船首キャノピー拡大図** | Part 1 `02–03`＆Part 3 `28–30` に完全準拠。**巨大遠心リングなし**。円筒の白セラミック居住棟＋**台形3面キャノピー窓の窪み**＋船首ドッキングカラー＋中央の金銀 MLI 断熱材トラス＋後部3基の開放ベルエンジン。**※極薄の太陽電池4翼と白放熱板4枚は原画には構造参考として描きつつ、Tripo出力後に歪みがあれば Blender の精密板モデルへ差し替え可能な構造とする。** | Multiview-to-3D, Hard-Surface High Poly, PBR |
| `ship_apollo_csm` | アポロ司令・機械船（CSM） | `22–24` | **4面図（側面/斜め前/斜め後/上面）** | Frame 22–24 準拠。リブ入りブラシ銀の円筒機械船（SM）、金箔パネル、RCSスラスター、通信パラボラ、円錐形司令船（CM）、後部大型 SPS エンジンベル。**炎・星空なし**。 | Multiview-to-3D, Hard-Surface PBR |
| `ship_apollo_lm` | アポロ月着陸船（LM） | `22–26` | **4面図（正面/側面/斜め前/上面）** | Frame 24–26 準拠。多面体の銀灰上昇段（窓・ドッキングポート・Sバンドアンテナ）＋シワの効いた**黄金色 MLI 断熱材の下降段**＋4本着陸脚と円盤パッド＋前面梯子。既存 `apollo_lunar_module.glb`（700KB）より圧倒的に高密度な Civ6 調 PBR へ刷新。 | Multiview-to-3D, Hard-Surface PBR |
| `prop_sivb_spent_stage` | 分離後のサターンV 3段目（S-IVB） | `22` | **3面図（側面/斜め後/斜め前）** | Frame 22 左下で離脱する白黒塗装の円筒ブースター＋後部エンジンノズル＋段間リング。**星空・炎なし**。 | Image/Multiview-to-3D, Hard-Surface |
| `prop_f1_engine_cluster` | サターンV F-1 エンジンベル単体＋ホールドダウンアーム単体 | `20` | **単体高精細シート ×2（F-1ベル1基、ホールドダウンアーム1基）** | Frame 20 極近アップ用。重厚な暗鉄色リブ入り巨大ノズルベル＋ターボポンプ配管の1基を最高精細で生成し **Blender で5基配置（完全対称＆解像度5倍）**。油圧クランプ型のホールドダウンアームも1基生成し **Blender で対称配置＆弾け飛びアニメーション**。 | High-Detail Hard-Surface PBR ×2 |

### Batch C：1950年代工房＆原始小道具（5セット・単体小物）

| ID | 名称 | 登場コマ | 原画シート形式 | 細部・リワーク防止指定 | Tripo設定 |
|---|---|---|---|---|---|
| `prop_bankers_lamp` | 緑シェードの真鍮バンカーズランプ | `14–16` | **3面図（正面/側面/斜め前）** | Frame 14–16 左端の主役小物。深緑ガラスシェード＋アンティーク真鍮ベース＋引き紐スイッチ。光彩や影なし。 | Multiview-to-3D, PBR Glass/Brass |
| `prop_rocket_models_3x` | 本棚のロケット模型 3基（V-2/レッドストーン、中型ロケット、サターンV） | `14–15` | **各1基ずつの単体正面＋斜め前シート（3枚）** | Frame 14–15 左上本棚の象徴的3基。木製丸台座付き。1枚の画像に3つ並べず**1基ずつ独立生成**して歪みを防ぐ。 | Single-Object Image-to-3D ×3 |
| `prop_workshop_desk_tools` | 製図小物4点（計算尺、真鍮コンパス、真鍮方位磁針箱、陶製マグカップ）＋革表紙の本 | `14–16` | **単体クリーン白背景シート（各1点）** | Frame 14–16 机上に一貫配置するヴィンテージ文具。鉛筆と真鍮定規は単純形状のため Blender 精密生成でも可（統一感のため原画指定）。 | Single-Object Image-to-3D ×5 |
| `prop_workshop_chair` | 1950年代ヴィンテージ革張り書斎チェア | `14–16` | **3面図（正面/側面/斜め後）** | Frame 14 右下に背もたれが見える濃茶の鋲打ち革張り木製チェア。 | Multiview-to-3D |
| `prop_prehistoric_spear` | 原始時代の石鏃付き木槍 | `09–11` | **2面図（全体側面＋穂先拡大）** | Frame 09–11 で狩人3名が持つ粗削りの木柄＋打製石器の穂先＋革紐巻き。真っ直ぐ水平配置で生成し Blender で各狩人の手ボーンへペアレント。 | Image-to-3D |

### Batch D：環境ヒーロー小物＆高解像度 2D テクスチャ（3体＋2D素材2枚）

| ID | 名称 | 登場コマ | 方式＆原画仕様 | 細部・リワーク防止指定 |
|---|---|---|---|---|
| `env_savanna_acacia` | サバンナの傘型アカシアの木（2種） | `07–11` | **Tripo Pro（単体白背景・2種）** | Frame 09–11 の特徴的な平たい樹冠と捻れた幹。Civ6油絵調の塊感ある葉群にして遠景〜中景へ Geometry Nodes 配置。 |
| `env_lunar_boulders` | 月面の角張ったレゴリス岩塊（3種） | `25–26` | **Tripo Pro（単体白背景・3種）** | Frame 25–26 手前の鋭角なクレーター岩。月面地形に馴染むグレー系 PBR。 |
| `prop_apollo_cockpit_chair` | アポロ司令船の耐G座席＆操縦桿 | `19` | **Tripo Pro（3面図）** | Frame 19 の重厚なキャンバス＆金属フレーム座席＋手前の操縦桿モジュール（周囲の計器壁・三角窓は Blender で精密生成）。 |
| `tex_saturn_v_blueprint_4k` | **4K モノクロ・サターンV一般配置図 2D テクスチャ** | `15–17` | **Codex ImageGen（2D テクスチャ専用・Tripo不要）** | Frame 17 準拠の**手・影・ビネット一切なしの純粋フラットな 4K 白紙黒線図面**（`S-II SECTION`, `S-IC BOTTOM VIEW`, `363 FT 0 IN`, `PROJECT: DEAR MARS`）。Blender の紙メッシュに直貼りすることで真俯瞰でも文字・線が1ピクセルもボケない。 |
| `tex_international_flag_2k` | **2K 国際宇宙探査旗 2D テクスチャ** | `26` | **Codex ImageGen / SVG（2D テクスチャ専用・Tripo不要）** | Frame 26 準拠の濃紺地に黄金色の軌道リング＋4芒星エンブレム。Blender の布メッシュへ貼り付け。 |

---

## 4. 既存実測アセット再利用＆Blender 4.5（Colab GPU）直接構築リスト

### A. 既存再利用アセット（`tools/previs_onecut/assets/` に配置済み・計 20 MB）
- **宇宙・惑星テクスチャ（7枚）**:
  - `cosmos/eso0932a_milky_way.jpg`（天の川背景）
  - `planets/mars_viking_albedo_4k.jpg` / `mars_mola_normal_2k.png`（4K火星表面＆凹凸）
  - `planets/earth_blue_marble_day_2k.jpg` / `earth_blue_marble_clouds_2k.png` / `earth_black_marble_night_2k.jpg`（地球）
  - `planets/moon.jpg`（月面テクスチャ）
- **史実ロケット基準モデル（1体）**:
  - `models/nasa_saturn_v.glb`（Frame 18・21 用。Civ6 調ウェザリング PBR シェーダーへリマテリアルし、Frame 20 極近時のみ `prop_f1_engine_cluster` と差し替え）

### B. Blender 4.5 + Colab GPU 直接構築（地形・建築・VFX・ライティング）
1. **サバンナ地形・遠景山並み・草原（`07–11`）**: ハイトマップ変位メッシュ＋Geometry Nodes の草穂＋昼→夕暮れ→夜の Nishita/HDRI 空シェーダー＋駆け抜け土煙ボリューム。
2. **月明かりの海＆木枠3面窓の1950年代工房内装（`13–17`）**: Ocean Modifier 海面＋銀色反射＋直交精度の高い木製3面窓・重厚な木机・本棚（窓抜けプルバックの貫通精度確保）。
3. **赤い鉄骨発射塔 LUT＆海岸岬発射場複合施設（`18–21`）**: 細密な赤い鉄骨トラス発射塔（3本スイングアーム＋避雷針）＋コンクリート発射台＆火炎溝＋草地砂丘の岬＋左奥の白い整備棟 VAB＆紅白鉄塔＋白波の寄せる青い海。
4. **アポロ司令船コックピット殻＆発光計器壁（`19`）**: 湾曲した計器パネル・トグルスイッチ群・シアン色のオシロスコープ＆琥珀色警告灯・三角窓（外に赤い発射塔＆点火炎）。
5. **AURORA 操縦席内装＆極薄太陽電池4翼・白放熱板4枚（`28–32`）**: `ship_aurora_36m` の台形3面窓の内側へシームレスに収まる座席・天井オレンジ照明・シアン縦スリット計器＋エッジの立った薄型太陽電池＆放熱板。
6. **月面クレーター地形＆足跡（`25–26`）**: 高解像度変位クレーター＋着陸脚・ブーツの足跡ノーマルマップ＋下降エンジンの放射状黄金月塵パーティクル。
7. **Frame 27 超極近用・解析曲面金色バイザー**: 球面ポリゴン段差ゼロの純粋 NURBS/Subdiv 金色ミラーバイザー＋精密ネックリング。
8. **全編の光学・ボリューム VFX**: 火星発火＋ブルーム太陽（`05–07`）、F-1 轟炎＋ショックダイヤモンド＋火花＋垂直ロケットロード煙柱（`20–21`）、真空青白エンジン噴射（`22–23, 29–32`）、`Dear Mars` タイトル＆暗転（`04, 32`）。

---

## 5. Codex CLI 並列バッチ生成結果（全27枚・全5バッチ完了＆目視検品済み）

5並列の Codex CLI（内蔵 `ImageGen`）で、全27枚（1664×936 PNG）＋各バッチのコンタクトシートを作成・目視検品済みです（Tripo用25枚はすべて `#E6E6E6` 単色背景・無影・炎/星なし・人型Aポーズ空手を確認済み）。

| バッチ | フォルダ（`docs/opening-previs/tripo-refs/` 配下） | 枚数 | コンタクトシート | 内容 |
| :--- | :--- | :---: | :--- | :--- |
| **Job 1** | `batch_a1_characters/` | 5 枚 | [一覧](../tripo-refs/batch_a1_characters/_contact_sheet.jpg) | マンモス、狩人 A・B・C、1950年代設計者（各4面図） |
| **Job 2** | `batch_a2_astronauts/` | 3 枚 | [一覧](../tripo-refs/batch_a2_astronauts/_contact_sheet.jpg) | アポロ女性飛行士、アポロ男性飛行士、次世代火星飛行士（各4面図） |
| **Job 3** | `batch_b_spacecraft/` | 7 枚 | [一覧](../tripo-refs/batch_b_spacecraft/_contact_sheet.jpg) | AURORA 36m（4面図＋操縦席拡大図）、アポロ CSM、アポロ LM、S-IVB、F-1 エンジンベル、ホールドダウンアーム |
| **Job 4** | `batch_c_props/` | 7 枚 | [一覧](../tripo-refs/batch_c_props/_contact_sheet.jpg) | バンカーズランプ、ロケット模型3基（独立3枚）、製図小物5点セット、革チェア、石槍 |
| **Job 5** | `batch_d_env_textures/` | 5 枚 | [一覧](../tripo-refs/batch_d_env_textures/_contact_sheet.jpg) | アカシアの木（2種）、月面岩塊（3種）、アポロ耐G座席、4K モノクロ設計図 2D、2K 国際探査旗 2D |

---

## 6. Step 3（Tripo Pro MCP）段階的 3D 化オーダー（月額クレジット節約順）

Tripo Pro の月額クレジット枠に合わせ、**前半シーン（Part 1）から順番に優先生成**します。各キャラ4面図は Tripo Multi-view 仕様（`Front / Left / Right / Back` 各 1200×1200 正方形）へ自動切り出しして投入します。

1. **Wave 1（Part 1 冒頭〜原始時代：最優先 7体）**:
   - `ship_aurora_36m`（冒頭＆終幕兼用） → `char_mammoth` → `char_hunter_a` → `char_hunter_b` → `char_hunter_c` → `prop_prehistoric_spear` → `env_savanna_acacia`（2種）
2. **Wave 2（Part 2 1950年代工房＆打ち上げ：8〜10体）**:
   - `char_von_braun` → `prop_bankers_lamp` → `prop_model_rocket_1/2/3` → `prop_workshop_desk_tools`（主要小物） → `prop_workshop_chair` → `prop_f1_engine_bell` → `prop_holddown_clamp` → `prop_apollo_cockpit_chair`
3. **Wave 3（Part 2 後半〜Part 3 月着陸＆未来：6体）**:
   - `char_astronaut_apollo_female` → `char_astronaut_apollo_male` → `ship_apollo_csm` → `ship_apollo_lm` → `prop_sivb_spent_stage` → `char_astronaut_mars_future` → `env_lunar_boulders`

※現在この Antigravity セッションには **Tripo MCP ツールが未接続** です。原画シートの目視承認をいただいた後、Tripo MCP を接続してから **Wave 1（前半7体）** より順次 3D モデル化を開始します。
