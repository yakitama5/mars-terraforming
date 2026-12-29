# Dear Mars OP v4 — Part 1「星空から人類の起源へ」

[旧絵コンテ v4](README.md) の01〜10。[絵コンテ v5](../storyboard-v5/README.md) に引き継いだ構図と、[V7 の第1〜2章](../scenes/README.md) の上映時刻を区別する。

星空から始まり、AURORAを追って火星の全景へ引く。タイトルが消えたあと、カメラが引き続けるなかで火星が発火し、縮みながら太陽へ変わる。地球の青空から谷へ降下し、マンモスの脚の下をくぐる。背後へ回り込み、狩人3人が駆け抜ける勢いを低いワイドの追跡へつなぐ。全10コマは1台のカメラで進む連続ショットのキーポーズ。原本はFigmaのオープニング節 `1:46`。 [DearMars 原本](https://www.figma.com/design/0vWrMkGgHBny1U76P0b2J2/DearMars?node-id=1-46)

[Part 1 全10コマの一覧（5×2、3200×804）](part1_storyboard_10frames.jpg)

## 1. 現実的宇宙船「AURORA（現実設計版）」の固定デザイン仕様

全長 **36 m**、展開翼幅 **22.8 m**、居住筒の直径 **約4.24 m**。船首を `+Y` とする。中央の荷重軸に円筒モジュールを連結した、近未来の有人火星航行船。与圧区画・推進剤区画・推進部を個別に運び、軌道上で連結して付属面を展開する設計として描く。薄い外装と展開部の造形は Scene 1 の採用版を基準とする。ArtemisのOrionからドッキング部や機器の収め方、核熱推進（NTR）構想から円筒タンクと船尾推進段の外観を参照する。 [Scene 1のAURORA造形コード](../../../tools/previs_onecut/v4/aurora_upgrade.py) · [NASA Orion European Service Module](https://www.nasa.gov/reference/european-service-module/) · [NASA Space Nuclear Propulsion](https://www.nasa.gov/space-technology-mission-directorate/tdm/space-nuclear-propulsion/)

| 部位 | 固定する形状・ディテール | 色・質感 |
| --- | --- | --- |
| 船首・居住筒 | 短く丸みを帯びた圧力ドームから小型の円形ドッキング口へ絞る。後ろに太い円筒居住区をつなぐ。小型の暗い窓、曲面に沿う薄い主ハッチ2枚、細い外板継ぎ目、控えめな点検蓋。 | 暖色寄りの白いセラミック塗装。窓は青みを含む黒。継ぎ手と留め具は艶を抑えたチタン色。 |
| 中央・後部モジュール | 居住筒から短い移行部を経て、細い円筒タンクと機器ベイを同軸に直列配置。小さな皿型アンテナと姿勢制御ノズルを添える。推進段の根元に短い荷重支持トラスを見せる。 | 中央の被覆は銀色の多層断熱材（MLI）。金色のMLIは後方タンクの一部に限定し、パネル縁の留めと細かい皺で布状の厚みを出す。配管・トラスは鈍い金属色。 |
| 放熱器 | 胴側面に沿う薄い白色の板を左右2基ずつ。各基6面、計24面。細い端面と背面支持を見せ、配管は背面に沿わせる。 | 艶の少ない白色面材。縁と支持材は薄い銀灰色。 |
| 太陽電池翼 | 前後2対、左右計4翼。各翼はヒンジ付きの細い長方形3節。前側は短く、後側は長い。Frame 02〜04で展開角と翼の向きを固定する。 | 濃紺の太陽電池セルと細い銀色の枠。右上からの光で縁だけ冷たく反射させる。 |
| 船尾 | 排気方向を船軸に合わせた開口ベル型真空ノズル3基。後方からは三角配置で、上1基・下2基。ベルの厚み、口縁と奥の暗い喉部を描く。 | 控えめな熱変色のある暗い耐熱合金。航行は惰性飛行とし、淡い白い点に見える箇所は外装の反射でつなぐ。 |

Frame 02の楔形は、船尾寄りの斜め後方から見た短縮遠近と画面端での見切れで作る。Frame 03は同じ船を遠ざけ、白い筒・暗い翼・船尾のまとまりを残す。Frame 04は反射点まで縮める。巨大な遠心リング、リング支持スポーク、広いデルタ翼、外付けブースター、ネオン発光や判読できる機体文字は入れない。ドッキング口とモジュール接合部の細い円形部品は機能部品として残す。

Tripo Pro用の形状参照はFrame 02で輪郭と素材の位置を合わせ、側面・上面・後面の直交ビューで部品数と開口を確認する。居住部、タンク、放熱板、太陽電池翼、ベルは分割して読み取れる形状にし、折り畳み用の翼ヒンジを明示する。採用済みの36 m船は Scene 1 の航行シーンで確認できる。 [Scene 1採用動画](../v4-qa/s01_space_aurora_mars/dear_mars_scene1_1080p_24fps_clean.mp4)

## 2. 全10コマ連続絵コンテ表

- **画角と時間**　16:9、制作基準1920×1080・24 fps。尺はPart 1内の仮値で計21.0秒。各行はキーポーズを含む連続区間を示す。
- **画面座標**　左上原点。座標は画面幅・高さに対する割合。円盤直径 `D` は火炎やブルームの外縁を除いた画面高 `H` に対する割合。04から06にかけて発火と後退を同時に進め、円盤の設計目安を中央・約90%から右上寄り・約62%、さらに右上・約34%へ送る。07で小さな白金色の光へ収束させる。表の寸法・座標はレイアウト目標。
- **光の連続性**　右上の斜光で船と火星の縁を拾い、発火した円盤が白金色の光源に変わると、同じ方向の光を雲・稜線・体毛・砂埃へ渡す。07〜10の太陽は白く飽和した芯と柔らかな大気のブルームで表現する。

| コマ・内容 | 対応Figmaノード | 想定秒数 | カメラワーク | 前コマとの連続性アンカー | VFX・ライティング | Tripo Pro モデル＆既存素材メモ |
| --- | --- | --- | --- | --- | --- | --- |
| **[01 — Opening Starfield](part1_frames/frame_01_starfield.png)**／小さい星ばかりの宇宙 | [`1:47`](https://www.figma.com/design/0vWrMkGgHBny1U76P0b2J2/DearMars?node-id=1-47) | `0.0–3.0`（3.0秒） | 遠方の星に向けて静止。左下から中央にかけて空間を空ける。 | 起点。星の配置と方向を02へ持ち越す。 | 漆黒に疎らな極小の星だけ。1080pで1〜2 px程度を目安に、淡い白と冷白に絞る。天の川の帯、星雲、大きい星、レンズフレアは入れない。 | Tripo Pro対象なし。既存の天の川背景は星の密度の比較資料。画面は小点の星空を用意する。 |
| **[02 — AURORA Flyby](part1_frames/frame_02_rocket_entrance.png)**／船が左下から飛び込む | [`1:56`](https://www.figma.com/design/0vWrMkGgHBny1U76P0b2J2/DearMars?node-id=1-56) | `3.0–4.5`（1.5秒） | 01の視点に船が左下から急接近して見切れ、右上へ抜ける。船尾寄りの極端な近接で奥行きを誇張し、終端で追従を始める。 | 01の小星が船体に隠れる。太い船尾が左下の画面外、絞られた船首が右上。飛行ベクトルを03へ渡す。 | 右上からの硬い白い縁光で白い外板・銀金のMLI・薄板の端を拾う。船尾近傍だけ円滑なモーションブラー。暗いベル開口を読ませる。 | `AURORA`をヒーローモデルとして新規制作する候補。既存の36 m船を形状・部材の比較用に使い、旧v4 `cut01_seg01_aurora_mars.jpg` は奥行きの比較に使う。 |
| **[03 — Mars Approach](part1_frames/frame_03_rocket_to_mars.png)**／遠ざかる船の先に火星 | [`1:63`](https://www.figma.com/design/0vWrMkGgHBny1U76P0b2J2/DearMars?node-id=1-63) | `4.5–6.5`（2.0秒） | 右上へ穏やかにパン・チルトし、船の進行方向に向きを合わせる。巨大な火星が右上から入り、上・右端で見切れる。 | 同じAURORAは中央左上 `(43%, 41%)` 付近に小さく、全長は画面幅の約3〜5%。機首は右上。火星中心は目安 `(82%, 30%)`、`D ≈ 116% H`。同じ星野がカメラの向きに応じて流れる。 | 錆赤・酸化鉄色の面、暗い地形帯と柔らかいクレーター。右上縁は細いアンバー。船の白と紺は小さなシルエットの中で維持する。 | 02と同一の `AURORA`。火星は既存のVikingカラーとMOLA法線を球に使い、絵画調の色と光に整える。 |
| **[04 — Dear Mars Title](part1_frames/frame_04_mars_title.png)**／火星全景とタイトル | [`1:72`](https://www.figma.com/design/0vWrMkGgHBny1U76P0b2J2/DearMars?node-id=1-72) | `6.5–9.5`（3.0秒） | なめらかに画角を広げながら火星へ構図を寄せ、全円盤が入ったところで止まる。構図が定まってから `Dear Mars` を表示する。 | 03と同じ火星の地形・右上の縁光。円盤を `(50%, 50%)`／`D = 88% H` に固定。進行中の船はリフレーミングに伴い `(40%, 62%)` 付近の反射点（1080pで約2〜3 px）に縮む。 | 文字は水平中央、火星に重なる上寄り `(50%, 39%)` に1行。明るいアイボリー、細身で読みやすく、ブルームを抑える。 | 同じ火星球とAURORA。実映像のタイトルは独立レイヤーで字形と透過を管理する。 |
| **[05 — Mars Igniting Pullback](part1_frames/frame_05_mars_igniting_pullback.png)**／引きながら火星が発火 | [`11:24`](https://www.figma.com/design/0vWrMkGgHBny1U76P0b2J2/DearMars?node-id=11-24) 前半 | `9.5–11.0`（1.5秒） | 04の構図から後退を再開し、発火と同時に円盤を縮めながら少し右上へ送る。 | 目安は中心 `(56%, 46%)`、`D ≈ 62% H`。同じ斜めの峡谷とクレーターが読める。代表画ではタイトルのフェードが完了。 | 峡谷と右上縁が金白に発火し、星空へ柔らかな光がにじむ。左下に火星の錆色が残る。 | 04の火星球を共有し、峡谷と円盤外縁の発光を合成する。 |
| **[06 — Sun Pullback / Dawn](part1_frames/frame_06_sun_pullback_dawn.png)**／白金色の太陽へ | [`11:24`](https://www.figma.com/design/0vWrMkGgHBny1U76P0b2J2/DearMars?node-id=11-24) 後半 | `11.0–12.0`（1.0秒） | 05から同じ後退を続け、円盤が右上へ移動する間に太陽への変容が完了する。 | 設計目安は中心 `(68%, 34%)`、`D ≈ 34% H`。右上への軌跡と金白色を07へ渡す。 | 火星の地形が消え、白く飽和した光の芯と柔らかな金白のブルームが残る。深い宇宙が青い高空と薄い巻雲へ溶け込む。 | 発光、露出、大気散乱を合成で調整する。 |
| **[07 — Bright Sun / Sky Descent](part1_frames/frame_07_bright_sun_sky_descent.png)**／青空から谷へ降下 | [`11:33`](https://www.figma.com/design/0vWrMkGgHBny1U76P0b2J2/DearMars?node-id=11-33) 前半 | `12.0–15.5`（3.5秒） | 引きを続けながら地球の大気を降下し、下端から谷を入れる。 | 太陽は右上 `(82%, 18%)` が目安。上約80%は青空と雲、下約20%に霞んだ稜線、黄金色の草原、遠くのアカシアが現れる。 | 太陽は白金色の滑らかな光源。光のにじみとレンズグレアを広げ、遠景には軽い奥行き・移動ブラーを加える。 | 08〜10と空、稜線、草原、アカシアを共有する。 |
| **[08 — Under the Mammoth](part1_frames/frame_08_mammoth_under_legs.png)**／マンモスの脚の間を通過 | [`11:33`](https://www.figma.com/design/0vWrMkGgHBny1U76P0b2J2/DearMars?node-id=11-33) 後半① | `15.5–17.3`（1.8秒） | 地面すれすれの広角へ降り、奥へ踏み抜けるマンモスの腹と脚の真下を通過する。 | 茶毛の腹と太い脚が上・左右の前景を覆う。脚の間から07の谷と右上からの光が見え、砂埃の向こうに狩人3人が現れ始める。 | 逆光で砂埃と飛んだ草を照らす。振れる毛と足元に動きのブラーを入れる。 | `WoollyMammoth` の腹・脚・牙と、地表の草・砂埃が近接で読める形にする。 |
| **[09 — Camera Orbit / Hunters Chase](part1_frames/frame_09_camera_orbit_hunters_chase.png)**／背後へ回り、狩人が駆け抜ける | [`11:33`](https://www.figma.com/design/0vWrMkGgHBny1U76P0b2J2/DearMars?node-id=11-33) 後半② | `17.3–19.0`（1.7秒） | 後脚の下を抜けた勢いで巨体の背後へ回り込む。右手前を横切る狩人3人を追う。 | 茶毛と牙、土煙を08から受け継ぐ。マンモスは左中景から斜め左奥へ進む。狩人は革・毛皮の服と燧石の槍で識別する。 | 青空、右上の白金色の太陽、金色の土煙を維持する。手前の人物と背景に視差を付ける。 | マンモス1頭、`HunterA`〜`HunterC` 3体と槍を10でも共有する。 |
| **[10 — Wide Pursuit](part1_frames/frame_10_hunt_wide_pursuit.png)**／低いワイドで追跡 | [`11:33`](https://www.figma.com/design/0vWrMkGgHBny1U76P0b2J2/DearMars?node-id=11-33) 後半③ | `19.0–21.0`（2.0秒） | 回り込みをほどき、谷を横切る追跡を低いワイドでとらえる。 | 左中景にマンモス、右下から中央右に同じ狩人3人を奥行きをずらして置く。接触前の追跡で止め、右上の太陽をPart 2で見上げるための目印にする。 | 山稜、流れる雲、太陽のブルーム、足元の金色の砂埃で地上の3コマをつなぐ。 | 同じリグと地形を使い、全員の輪郭がワイドでも判別できるよう配置する。 |

### 素材の参照先

- 火星カラー・法線は [mars_viking_albedo_4k.jpg](../../../tools/previs_onecut/assets/planets/mars_viking_albedo_4k.jpg) と [mars_mola_normal_2k.png](../../../tools/previs_onecut/assets/planets/mars_mola_normal_2k.png)。天の川の比較用素材は [eso0932a_milky_way.jpg](../../../tools/previs_onecut/assets/cosmos/eso0932a_milky_way.jpg)。
- 晴空の環境光は既存の `kloofendal_48d_partly_cloudy_puresky` を候補にする。風景の奥行きと狩猟パートの構図は Scene 2 の上下比較で確認する。 [環境素材の取得スクリプト](../../../tools/previs_onecut/colab/bootstrap_assets.sh) · [Scene 2の絵コンテ比較](../v4-qa/s02_mars_sun_savanna/compare_s02_mars_sun_savanna.jpg)
- 既存の動物・人物素材は、象の歩様、人体のポーズ、革の質感の参考にする。 `象モデル` · `象モデルのライセンス` · `人体ベース` · `革テクスチャ`

## 3. ChatGPT 画像生成用プロンプト集（Frame 01〜10）

Frame 01〜04の生成プロンプトは既存画像の制作記録。改訂した05〜10は、ChatGPT内蔵ImageGenで直前に採用したPNGを画像参照に渡し、1枚ずつ順番に生成した。タイトルは04に表示し、05の代表画ではフェードが完了している。

### Frame 01 — Opening Starfield

```text
Generate the first keyframe of one seamless cinematic shot, a single full-bleed 16:9 widescreen image. Establish the painterly stylized 3D CGI look of the Civilization VI Opening Cinematic for the sequence, with controlled filmic contrast and natural tonal depth. Show deep, near-black outer space with only sparse, tiny, distant pinprick stars. Use subdued off-white and faint cool-white starlight, with each star no more than about 1–2 pixels tall at 1080p. Keep broad black negative space, especially from the lower left toward the middle, for the incoming ship in the next frame. This image is the star-position and exposure reference for Frame 02. No foreground stars, large bright stars, nebula, Milky Way band, lens flare, spacecraft, planets, moons, or visible text. No uncanny photorealism, cartoon styling, borders, black bars, logos, or watermarks.
```

### Frame 02 — AURORA Flyby

```text
Use the attached Frame 01 as the exact starfield and black-level reference. Create the next keyframe of the same uninterrupted shot, a single full-bleed 16:9 widescreen image in the Civilization VI Opening Cinematic painterly stylized 3D CGI look, with tactile materials and controlled cinematic contrast. The camera catches a 36-meter near-future modular Mars transit spacecraft at extreme close range from its aft quarter. The huge, foreshortened silhouette enters from the bottom-left, with its broader aft end cropped at lower left and its rounded, narrowing nose aimed diagonally up-right. Use perspective and cropping to create the wedge silhouette. The ship is slender overall and visibly made of orbit-assembled cylindrical modules, with an Artemis/Orion-inspired forward docking collar, compact dark inset windows, matte warm-white pressure hull, flush curved hatches, a silver MLI midsection, a restrained patch of gold MLI aft, and a short exposed propulsion truss. Give it four thin white radiator assemblies, four slim hinged dark-navy solar wings in two left-right pairs with shorter forward wings and three sections per wing, and three visibly hollow dark metal vacuum bells in a triangular cluster, one above two. The NTR-inspired propulsion stage is coasting with its bells unlit. Pick out panel edges with white light from the upper right and keep motion blur localized near the passing aft edge. Keep the ship design as the reference for Frames 03 and 04. No giant centrifuge ring, radial spokes, delta wings, boosters, neon, legible hull markings, planet, or visible text. No uncanny photorealism, cartoon styling, borders, black bars, logos, or watermarks.
```

### Frame 03 — Mars Approach

```text
Continue directly from the attached Frame 02 in one uninterrupted shot. Generate a single full-bleed 16:9 widescreen image in the Civilization VI Opening Cinematic painterly stylized 3D CGI look. The camera has turned smoothly to follow the very same 36-meter modular ship flying away diagonally up-right. Preserve its warm-white cylindrical hull, silver midbody MLI and small gold aft patch, four thin white radiator assemblies, four deployed dark-navy hinged solar wings, and three open dark vacuum bells. The ship is now small at about 43% of the image width and 41% of its height, only 3–5% of the frame width long. Ahead of the nose, reveal a giant rusty-red Mars filling the upper-right quadrant and cropped by the top and right edges. Aim its projected center near (82%, 30%) and its disk diameter near 116% of frame height. Give Mars muted ochre cratered terrain, dark surface markings and a fine amber rim on its upper-right lit side. Retain the Frame 02 upper-right key and tiny distant starfield, with the shift in projected star positions expected from a smooth camera turn. Keep the ship's forward direction readable. No ring, engine trail, captions or title. No uncanny photorealism, cartoon styling, borders, black bars, logos, or watermarks.
```

### Frame 04 — Dear Mars Title

```text
Use the attached Frame 03 for the same Mars surface, starfield, and upper-right lighting, and Frame 02 for the ship's identity. Continue the same shot as the camera eases wider and centers the planet. Generate one full-bleed 16:9 widescreen image in the Civilization VI Opening Cinematic painterly stylized 3D CGI look. Fully reveal the entire circular rusty-red Mars disk in dark space, with its center at exactly (50%, 50%) and its solid disk diameter exactly 88% of image height. Keep the same ochre terrain, dark geographical markings and delicate amber upper-right rim. The same spacecraft is now a tiny pale reflection dot at about (40%, 62%), lower-left of center. Add exactly one clean, crisp cinematic title, spelled “Dear Mars”, with capital D and M. Set it on one horizontal line across Mars with the center of the lettering at (50%, 39%). Use refined light ivory lettering and restrained glow for legibility. The whole Mars disk, including its limb, is the exact position and scale reference for the next two frames. No additional text, credits, or hull lettering. No uncanny photorealism, cartoon styling, borders, black bars, logos, or watermarks.
```

### Frame 05 — Mars Igniting Pullback

```text
Generate Frame 05, a single full-bleed 16:9 cinematic storyboard keyframe, immediately after the attached Frame 04. Same painterly stylized 3D CGI finish as the Civilization VI opening cinematic and the reference. Preserve that recognizable Mars with its diagonal canyon and craters, but the camera has already dollied substantially backwards WHILE the planet ignites. The solid disk diameter is exactly about 62% of the whole frame height, with center at 56% across and 46% down. Leave spacious black starry space on all sides; this sphere is visibly smaller than the reference, and a little up and right. Title has completely vanished. Simultaneous transformation: gold-white and amber flames are spreading into the canyon and along the upper right limb, feeding soft radial bloom into the surrounding dark starfield. Keep the lower left still plainly rusty cratered Mars, and keep the terrain recognizable across most of the disk. One globe, no other objects beyond the subtle stars. No writing, title, borders, letterboxing, watermark, spacecraft or full-frame flash.
```

### Frame 06 — Sun Pullback / Dawn

```text
Generate Frame 06, one full-bleed 16:9 cinematic storyboard still, continuing the exact same backward dolly and simultaneous transformation from the attached Frame 05. Civilization VI opening cinematic painterly stylized 3D CGI. The single sphere has shrunk from 62% to approximately 34% of frame height and moved farther upper right, its center at (68% across, 34% down). It is now a fully transformed brilliant white-gold Sun. Render a smooth overexposed featureless white circular light core, softly feathered into a powerful warm golden-white optical halo and very soft bloom. No surface detail, Mars terrain, craters, fire texture, flames, granulation, or plasma arcs anywhere in the Sun. Deep dark blue near-space dissolves gradually into high-altitude cerulean and azure sky, with sparse fading stars mostly on the left and the first very faint wisps of cirrus catching light, no horizon or land yet. Maintain visual continuity with previous dark starfield on the left, and match the coming daylight on the right. One sun only. No text, borders, letterboxing, watermarks. Precise layout: the smooth solid white circular core alone spans from 17% to 51% down the picture (about 320 pixels tall at 941 pixels high), measured before any diffuse glow. It spans from 58.4% to 77.6% across. Do not mistake the diameter of the halo for the diameter of the white core. Let the bloom be luminous pale straw-white and diffuse with a gentle falloff; subtle sky haze should darken toward the left.
```

### Frame 07 — Bright Sun / Sky Descent

```text
Generate Frame 07, one full-bleed 16:9 storyboard frame from the same unbroken backward-and-downward camera move. Use attached Frame 06 as exact preceding reference for the white-gold light color and blue sky. Painterly stylized 3D CGI in the spirit of the Civilization VI opening cinematic. The camera has pulled farther back and descended into the Earth's daytime atmosphere. The single Sun recedes to a compact ordinary dazzling daylight light source at 82% across and 18% down: tiny overexposed pure white-gold center, soft out-of-focus edges, generous naturally diffused atmospheric bloom and subtle lens glare. The Sun should read as smooth blown-out optical light, no sphere surface, crisp boundary, granulation, orange fireball, plasma or prominence. Softly drifting sunlit clouds in vivid cerulean-blue sky across roughly the top 80%. Along only the bottom 20%, reveal misty layered prehistoric mountain ridges, a warm golden savanna in the lower few percent, and tiny scattered acacia silhouettes. The ridge and sky will be the anchors for the next ground-level frames. Subtle depth and movement blur, natural luminous daytime contrast. No people or animals yet. No text, starfield, borders, letterboxing or watermark.
```

### Frame 08 — Under the Mammoth

```text
Generate Frame 08, a single full-bleed 16:9 storyboard shot continuing the descent from attached Frame 07 into its very same golden prehistoric valley. Preserve its vivid blue sky, particular misty rock ridge and acacias, cloud shapes, and warm backlight. Ultra-low grass-height camera with dramatic wide-angle perspective is physically RIGHT UNDER ONE colossal woolly mammoth as it stomps heavily away from the lens into depth. The huge shaggy chestnut underbelly runs along and clips the top; near thick legs fill and clip both left and right edges as an asymmetrical foreground frame, with farther legs and curved ivory tusks glimpsed beyond through perspective. Show a heavy foot planting close to the lens and a second foot lifting into depth. Golden dust erupts and grass blades fly, with directional motion blur on the dust and long fur. Keep an open triangular gap between the legs toward center-right so the same distant mountains, acacias, vivid sky and featureless dazzling soft-bloom white-gold daylight Sun are visible at upper right within the opening; place the near legs to preserve that glimpse. Exactly three tiny human hunter silhouettes are just discernible in the dust off to the right in the distance. Painterly stylized 3D CGI akin to the Civilization VI opening cinematic, cinematic physical scale and natural anatomy. One mammoth, one sun. No solar surface or fire, no harm or contact, no text, borders, letterboxing or watermarks.
```

### Frame 09 — Camera Orbit / Hunters Chase

```text
Generate Frame 09, one full-bleed 16:9 cinematic keyframe immediately after attached Frame 08 in the same continuous shot, matching its painterly stylized 3D CGI (Civilization VI opening cinematic feel). Same chestnut mammoth, long chestnut fur, creamy ivory curved tusks, golden backlit dust, hazy flat-topped ochre ridge, acacias, golden grass, blue sky and streaks of cloud. Camera has just cleared the hind legs and swept around behind and a little to the right of the mammoth in a low wide-angle orbit. In center-left midground show the mammoth's back and left-facing profile in a rear three-quarter angle, moving diagonally left AWAY INTO DEPTH through a wake of glowing dust. Exactly three prehistoric adult hunters (same three silhouettes from Frame 08) charge in the SAME leftward-away direction after it, sweeping very close across the right foreground. See their rear three-quarter view with torsos leaning into the run. Stagger them clearly at three depths, with the closest at the lower-right edge, next at center-right and third slightly farther left, all three heads, silhouettes and wooden flint-tipped spears readable. Distinct garments for next frame: nearest has a dark brown sleeveless fur tunic, tied-back dark hair; middle wears a russet hide shoulder mantle; farthest wears a pale tawny fur collar. Preserve the small ordinary featureless dazzling white-gold Sun near upper right, same position and soft natural bloom as the reference, with clear blue visible around it. Compelling perspective and light motion blur in the grass; the scene is the chase before contact. Single mammoth, three humans only. No visible injury, no solar surface or flames, no text, borders, letterboxing, logos or watermark.
```

### Frame 10 — Wide Pursuit

```text
Generate Frame 10, one full-bleed 16:9 keyframe continuing the chase in attached Frame 09. It must read as the same camera orbit settling farther back into a sweeping, heroic low-angle WIDE tracking view trailing the chase. Preserve the exact same mammoth, the exact same three hunters matched by clothes and hairstyles, the same blue sky and bright ordinary featureless soft-bloom white-gold Sun high at upper right, the same flat-topped mountain profile and acacias. Painterly stylized 3D CGI, Civilization VI opening cinematic feel, matching the reference. Camera farther back, much more of the valley visible, with all four subjects visibly smaller and uncropped. The single shaggy chestnut mammoth at middle-left strides leftward and slightly into depth through bright glowing dust, in readable side/rear three-quarter profile with curving ivory tusks. On the lower-right to center-right, show exactly three hunters at individually readable staggered distances all running hard left after it, leaning forward, flint spearheads raised above their grips on upward diagonals. The lead hunter is the same pale tawny fur collar figure, middle the same russet shoulder mantle, nearest right the same dark brown sleeveless fur tunic and tied-back dark hair. Separate their silhouettes via spacing and depth, keep visible blue between the top of their heads and the luminous Sun, and preserve the lightly wind-swept cirrus. Same sunlight and pale gold dust banks through thick sunlit grass. Finish before contact, with no injury. Single mammoth, three humans, one white light source, no solar surface or flame texture, no text, borders, black bars or watermarks.
```

### 確認範囲

- 01〜04は作業前後のSHA-256が一致。05〜10は直前の採用画像を参照して順に生成し、外周をわずかに切りそろえて全10枚を1664×936（16:9）に統一した。旧05〜08のPNGを整理し、一覧は640×360の画像と42 pxのキャプションを5列×2段に配置した。
- 04〜07を並べ、峡谷が発火する時点で円盤が小さくなり、発光が右上へ移動して青空と谷に続くことを目視確認した。06の生成画では飽和した白い芯が画面高の約29%、中心が約 `(67%, 38%)`。07の光の中心は約 `(81%, 21%)`。表の座標と寸法は映像制作時の目安として扱う。
- 07〜10に白金色の柔らかな日光、08に脚越しの谷と遠方の狩人3人、09と10に衣装で追える同じ3人とマンモス1頭を確認した。05〜10に文字や枠は見当たらない。
- 21.0秒の仮尺に収めるため、旧08の5.5秒を08〜10の3区間に配分した。動画の補間・連続再生、Tripo Proでのモデル制作、`bash tools/check.sh` とiOS検証は未実施。動画化の際は08〜09の脚越しから背後への回り込みと、10からPart 2へ太陽を見上げる軌道を確認する。
