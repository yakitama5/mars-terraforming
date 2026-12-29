# Dear Mars オープニング絵コンテ Part 3 v4

[旧絵コンテ v4](README.md) の22〜32。段分離や軌道上の CSM・LM は[絵コンテ v5 の移行時](../decisions.md#v5-採用で置き換えた判断)に外れた。[V7 の月面と終幕](../scenes/README.md)は第6・7章。

地球近傍での段分離から月面着陸と旗立て、AURORA での火星接近、タイトルの暗転までを描く。確定候補は Frame 22〜32 の全11コマ。承認済みの v3 の10枚を元ファイルと同じバイト列で複製し、バイザーと機体のすれ違いの間に Frame 28 を追加した。 [4列×3行の一覧ボード](part3_storyboard_11frames.jpg)

## 画調と機体の基準

- 全コマは 1664×936、16:9 のフルブリード。『Civilization VI』オープニングを画調の指針とし、絵画的な3D CGI、セラミックと金属の摩耗、漆黒の宇宙と暖色の斜光で統一する。
- Frame 22〜24 の Apollo は単一の SPS ベル、円筒形サービスモジュール（SM）、円錐形コマンドモジュール（CM）、結合部、金箔の月着陸船（LM）の順。22 は LM 引き出し後の離隔を一画面に圧縮し、23 は同じ機体を追い、24 は噴流を消して月への接近を見せる。25 で月軌道から分離した LM の降下へつなぐ。 [NASA Apollo 11 Press Kit](https://www.nasa.gov/wp-content/uploads/static/history/alsj/a11/Apollo11_Press-Kit_restored.pdf#page=36) ・ [NASA Apollo 11 Mission Overview](https://www.nasa.gov/history/apollo-11-mission-overview/)
- AURORA は全長36 m設定の軌道上組立式。白い円筒形の乗員区画、埋め込みの3面窓、機首の円筒形ドッキングカラー、金銀の多層断熱材とトラス、白い放熱板4枚、濃紺の太陽電池翼4枚、後部のベル3基を機体軸に沿って配置する。 [Part 1 Frame 02](part1_frames/frame_02_rocket_entrance.png) ・ [Part 1 Frame 03](part1_frames/frame_03_rocket_to_mars.png)
- Frame 28 の画面は文字、透かし、外枠なし。Frame 32 の画中テキストは `Dear Mars`。32 では火星を中央に戻し、右上の暖かな光輪とタイトルの位置を冒頭の構図に合わせる。 [Part 1 Frame 04](part1_frames/frame_04_mars_title.png)

## 全11コマの演出と目視QA

| コマ | カメラ・演出 | 納品画の目視結果 |
| --- | --- | --- |
| [22 Stage Separation](part3_frames/frame_22_stage_separation_space.png) | 地球の青い縁を見下ろし、左下へ離れる使用済み段と、右上へ向かうドッキング済みの機体を一画面に収める。 | 地球縁、金色の雲頂、右上の小さな月、左下の円筒段は v2 の配置を踏襲。右側に銀色の円筒・円錐、機首結合部、金箔の LM とアンテナ、単一ベルから左へ伸びる青白い噴流が読める。背景は参照編集による再描画。 |
| [23 Deep Space Push-in](part3_frames/frame_23_space_rocket_pushin.png) | 22 の機体を右上へ追い、光軸を合わせてズームイン。地球を下、使用済み段を左、月を右上へ画外に送る。 | 黒い星空に同じ順で並ぶ SPS ベル、銀色の円筒と円錐、結合部、金箔の LM、脚トラスと皿型アンテナが見える。地球・月・分離段や文字は見られない。機体が画面の約6割を占め、噴流は左端まで伸びる。 |
| [24 Moon Reveal](part3_frames/frame_24_zoomout_rocket_moon.png) | 進行方向を保って引き、経過時間を圧縮しながら右から月を見せる。機体は同じドッキング状態で惰性飛行する。 | 22・23 の造形基準。左寄りの銀色の CSM、機首でつながる金箔の LM と、右側を占める月のクレーターを確認。 |
| [25 Lunar Descent](part3_frames/frame_25_lunar_landing_descent.png) | 月軌道から銀灰色の平原へ視点を降ろし、左中景の LM を地表すれすれまで追う。真下の噴流が細い月塵を水平に広げる。 | LM のフットパッド下に隙間があり、着地直前と読める。地表に沿って広がる金色の粉塵、長い影、上空の小さな青い地球を確認。 |
| [26 Flag Planting](part3_frames/frame_26_lunar_flag_planting.png) | 接地から旗を立てるまでを同じ月面ワンカット内でつなぐ。右へ緩く滑り、着地した LM を左奥に残して、手前の乗員2人へ視線を移す。 | 左奥の LM、はしご、足跡、右手前の体格の異なる2人を確認。女性側は膝を曲げて両手で支柱を接地させ、男性側は自然に腕を下ろす。両者ともバイザーを閉じ、顔の露出や T ポーズは見られない。紺地に金の軌道と星、横桟と接地点まで通った支柱を確認。スーツには Part 2 由来の星条旗パッチが残る。 |
| [27 Visor Close-up](part3_frames/frame_27_visor_extreme_closeup.png) | 旗を固定する女性飛行士の正面へ滑らかに寄る。金色の凸面、白いヘルメット縁、金属製の首リングと襟で画面を埋め、反射の星とシアンの微光を時代転換の接点にする。 | バイザー、白い外縁、金属製の首リング、襟が全画面を満たす。月面、LM、旗、他の人物は画外。金色の曲面に点状の反射と淡いシアン光を確認。 |
| [28 Window Pull-out](part3_frames/frame_28_window_pullout_closeup.png) | バイザーから引いて台形の主窓を抜け、窓のすぐ外の斜め位置に出る。主窓越しに飛行士の頭、肩、上半身を斜め前方から捉える。 | 右を向く飛行士、閉じた金色のバイザー、白いリブ付きの宇宙服、座席、シアンと琥珀の機内光を確認。台形の主窓と左右の斜め窓、円筒外板の継ぎ目とリベット、右上のドッキングカラーの縁、上端の星空が読める。 |
| [29 AURORA Fly-past](part3_frames/frame_29_aurora_flypast.png) | 28 の窓外からさらに引き、放熱板と太陽電池翼を見せる。船が右上に追い越す間に、カメラは左舷へ外れて船体沿いに相対的に後退し、30 の左斜め後方へ回り込む。 | 右上寄りの非対称な多面窓とドッキングカラー、左下の手前へ抜ける白い円筒、放熱板、濃紺の太陽電池翼を確認。シアンと琥珀の室内光の下、前を向く白い宇宙服の飛行士は金色のバイザーを下ろしている。顔や文字の露出なし。 |
| [30 AURORA Reveal](part3_frames/frame_30_aurora_reveal.png) | 29 の左舷回り込みと引きを続け、後部の3基のエンジンを手前に、右上を向く前方モジュールまで全景を見せる。 | 29 と窓、前部カラー、白い円筒、薄い放熱板、濃紺の太陽電池翼が対応する。後部に金銀の断熱材とトラス、三角配置の3基のベルと青白い噴流が見える。遠心リングなし。 |
| [31 Toward Mars](part3_frames/frame_31_toward_mars.png) | 同じ船を斜め後方からさらに広く捉える。左下に縮んだ AURORA が右半分へ現れた火星を目指す。 | 同じ直列構造と進行方向を維持。赤錆色の高原、マリネリス峡谷、クレーター、細い琥珀色の光輪を確認。上縁の白っぽい部分は極霜とハイライトの判別が難しい。画面内の文字なし。 |
| [32 Finale: Dear Mars](part3_frames/frame_32_finale_dearmars_logo.png) | 31 から引いて火星の円盤全体を画面中央に戻し、冒頭と同じタイトル構図を保持してから暗転する。 | 中央の赤錆色の全円盤、斜めのマリネリス峡谷、クレーター、右上の金橙の光輪、火星面を横切る暖色のセリフ体 `Dear Mars` を確認。左下には小さな AURORA と淡い青の航跡。副題や他の文字は見られない。 |

## Frame 27 → 28 → 29 → 30 の連続性

- **27 → 28。** 金色の凸面から同じカメラを引き、ガラスの外へ出た位置でヘルメット、肩、座席を見せる。右寄りの暖色ハイライト、シアンの微光、白いリブ付きの襟を視覚上の接点にする。28 で進行方向の右を向いた姿が読める。
- **28 → 29。** 中央に幅広の台形窓、その左上に後方側の斜め窓、右に幅の狭い前方側の斜め窓を置く。二本の骨材と面取りされた暗い窓の内縁を基準に、中央窓の見かけの幅を画面の約6割から約2割に縮める。前方窓のさらに右上へ続く円筒形ドッキングカラーも同じ順序で現れる。カメラは左舷後方へ相対移動し、船体は右上へ進む。
- **29 → 30。** 29 の窓とカラーを右上に保ったまま、放熱板と濃紺の太陽電池翼を経て左斜め後方へ引く。30 で同じ機体の全長と三角配置のエンジン3基を見せる。

27・28・29 を横並びにして目視照合した。28 と 29 で、台形の主窓と両側の斜め窓の3面構成、窓の埋め込み、白い円筒外板、右を向く飛行士と完全に下ろした金色のバイザーが対応する。28 では星空が屋根の上に見え、カメラが船外に出たと読める。細かな擦れやリベットの個別位置は生成による差があり、同一3D形状としての寸法照合は未実施。

## Frame 28 の生成プロンプト

組み込み ImageGen で Frame 28 を1枚生成した。添付順は [Frame 27（バイザーと宇宙服）](part3_frames/frame_27_visor_extreme_closeup.png)、[Frame 29（窓と船体の基準）](part3_frames/frame_29_aurora_flypast.png)。

```text
Generate a single Dear Mars Part 3 storyboard PNG, Frame 28, full-bleed 16:9 at 1664×936. Attached image 1 is Frame 27 (the immediately preceding tight gold visor, warm upper-right highlight, cyan glints, white ribbed suit). Attached image 2 is Frame 29 (the immediately following camera position and the exact geometry and materials to reproduce). Use image 2 as the master plate for a camera move on the very same 3D ship. Move the camera much closer to the occupied window and a little toward the ship's nose so that the astronaut is seen in slightly less profile, retaining the up-right heading. Frame 28 is just outside the glazing, in the middle of one camera pulling back from the gold visor to this window and then sliding aft along the port side. The astronaut remains seated and faces screen right, toward the docking collar.

Preserve the individual pane outlines and their asymmetric layout exactly as visible in image 2. One broad, inset trapezoidal main side pane occupies roughly 55–65% of frame width, centered. Its shallow angled upper and lower edges converge toward the nose in perspective, its aft edge slopes diagonally down-right from its top-left to its lower-left corner, and its noseward edge abuts the next pane at a distinct angled mullion. Preserve the aft pane above and to the left across the diagonal shared edge, and the narrow forward beveled pane on the right directly behind the collar. Exactly three contiguous panes with two strong dividing mullions, with the same order, relative proportions, and facets as the reference. All three are cut into the curved upper side of the solid ceramic cylinder. Keep the broad white ceramic roof strip over the main pane and the white ceramic curved hull spanning the entire bottom, with the same panel seams, sparse fasteners and subtle chips. The natural foreshortening should be a tighter view of the same assembly, not a redesign. Do not add windows, dome glazing, a conical nose, a symmetrical front windshield, or an exterior opening. Give the roof silhouette and a cropped edge of the cylindrical docking collar a clean sliver of black space with subtle stars at the top / upper-right.

Through the main pane alone clearly show one astronaut's head, upper torso, and white ribbed shoulder in the dark contoured seat, consistent with both references. The curved metallic gold visor is fully lowered and opaque, no face or skin visible. Keep the warm golden upper-right highlight and faint cyan reflections. The astronaut remains oriented to the right / slightly upper-right. The quiet cabin has cyan strips and amber illumination with no legible display text. Keep the glass transparent but visible, with controlled reflections and a recessed dark titanium window bevel. Painterly stylized cinematic 3D CGI with etched weathered ceramic, golden sunlight grazing the ship and deep black outside, matching both images. No text, watermarks, labels, letterbox, or outer border. Output this one frame only.
```

## ファイル検証

Frame 22〜32 の11枚をデコードし、PNG・RGB・1664×936 と連番を確認した。Frame 28 の生成原寸は 1672×941。Pillow の Lanczos で縦横比を保って 1664×936 に整えた。Frame 28 の SHA-256 は `cfdb88fcc954230ce35c04a80d5bad49932615025f92a07da02ec379a4107a4d`。

残り10枚は v3 と v4 を直接バイト比較し、両方で計算した SHA-256 も一致した。

| v3 のファイル | v4 のファイル | 共通の SHA-256 |
| --- | --- | --- |
| `frame_22_stage_separation_space.png` | [`frame_22_stage_separation_space.png`](part3_frames/frame_22_stage_separation_space.png) | `387ee414e1852e0939e24aac1a74eb02ee3ae1bb25cbdeb76e2a0e4ad96f5e35` |
| `frame_23_space_rocket_pushin.png` | [`frame_23_space_rocket_pushin.png`](part3_frames/frame_23_space_rocket_pushin.png) | `008618e3a23aaee10aa93059efbd3d2d274c081e79e4967649ace73adf378223` |
| `frame_24_zoomout_rocket_moon.png` | [`frame_24_zoomout_rocket_moon.png`](part3_frames/frame_24_zoomout_rocket_moon.png) | `52444c2cf4f252c32a890f4bfc54a965d9e6e262c5f308e2bb592a51f91e7450` |
| `frame_25_lunar_landing_descent.png` | [`frame_25_lunar_landing_descent.png`](part3_frames/frame_25_lunar_landing_descent.png) | `16d9304e789762d9f8fc078479e1a9628de75b94e4f7a08cbffcda8769c6c7d5` |
| `frame_26_lunar_flag_planting.png` | [`frame_26_lunar_flag_planting.png`](part3_frames/frame_26_lunar_flag_planting.png) | `b878b797d77b10817218ce9fe1dc3b7f0a7dd185ec5f440f3f55fda3a8280121` |
| `frame_27_visor_extreme_closeup.png` | [`frame_27_visor_extreme_closeup.png`](part3_frames/frame_27_visor_extreme_closeup.png) | `052b8a4319429c5b7b674f4be39ad6498d7ec4be12b8ad6504fa38f06987ccf3` |
| `frame_28_zoomout_evolved_window.png` | [`frame_29_aurora_flypast.png`](part3_frames/frame_29_aurora_flypast.png) | `64811f05df536b799ebba64c5aa6adefe72c3a8fcc539c39c71f8907e2fbac58` |
| `frame_29_zoomout_aurora_evolved.png` | [`frame_30_aurora_reveal.png`](part3_frames/frame_30_aurora_reveal.png) | `e256941eca3c2b1a9fe11e21eaac909d9074e980cc5d801482a6c3ab3f771ebb` |
| `frame_30_zoomout_toward_mars.png` | [`frame_31_toward_mars.png`](part3_frames/frame_31_toward_mars.png) | `75e126cd767d176f218a8c24e907afa8b0e1b56d1ab76610a921c0d0de3f205b` |
| `frame_31_finale_dearmars_logo.png` | [`frame_32_finale_dearmars_logo.png`](part3_frames/frame_32_finale_dearmars_logo.png) | `326080fe64669e5eb73c862acdfc26ebeefefcba66909ec4b41a908350e05154` |

Pillow で 3316×1614 の JPEG を作成した。4列×3行に左上から Frame 22〜32 を順に置き、各コマの下に英語ラベルを添えた。右下の暗色タイトルカードは `DEAR MARS`、`PART 3`、`Revision 4`、`Frames 22-32` の4行。一覧ボードを開き、並び、ラベルの可読性、タイトルカードを目視確認した。

## 映像化での確認

- 27→28 ではバイザーの反射からガラスを抜ける位置を合わせ、28→29→30 では窓の角と機首の方向を追いながら、左舷から後方に回り込む速度と視差を確認する。
- 25→26 の背景の地球位置、31→32 の火星の再センタリング、ロゴの保持時間と暗転の尺は動画工程で確認する。冒頭と終幕の火星・ロゴを画素単位で揃える場合は、映像化時に同じ素材を配置する。
- 今回の検証範囲は静止画と一覧ボード。動画補間、実再生、3Dモデルの寸法照合、アプリのチェックと iOS 検証は未実施。
