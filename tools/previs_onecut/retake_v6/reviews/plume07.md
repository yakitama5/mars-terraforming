CUT plume07: PASS | 旋回中に水の奥で火花が走り、暗い噴口から橙の筋が下りて白い芯に合流する。塔を抜けた後も機体と噴流が一緒に煙へ入る。

[V4〜V6 の保管先と閲覧手順](../../../../docs/opening-previs/render-inputs.md#v4v6-の試写版の復元)

I27f 独立動作審査。主題は点火から塔頂を越えるまでの連続した上昇。[音入り完成合成](../../assets/v6_retake_assets/director/plume07/after_480p30_sfx.mp4) の全583コマを幅240pxの連番で追い、要所を1280×720の原寸で比較した。G は通しの上映番号、F は物理コマ。F195〜740 は G1984〜2529、PNG ファイル番号は F＋1933。座標は左上原点。比較は各組左が同時刻の合成前、右が完成合成。

## 着火と離床

- [旋回](../../assets/v6_retake_assets/reviews/plume07/frames42.png) → [火花](../../assets/v6_retake_assets/reviews/plume07/frames84.png)。塔が機体の右から左に抜ける間に水煙が光る。[F265・309・381・419](../../assets/v6_retake_assets/reviews/plume07/surface.png) で、青い支持脚の手前に水の弧、横配管の後ろに放射状の火花がある。F381 の濡れた床 x416〜492、y557〜605 の平均 RGB は (151,107,71) → (161,114,76)。暖色の反射の間に脚の青が残る。
- [F321〜328・378〜385](../../assets/v6_retake_assets/reviews/plume07/water.png) では着水した粒が床へ広がり、右の腕の根元へ蒸気が流れ込む。火花が金具を透けて走る、飛沫が暗点としてちらつくといった破綻は見えない。[腕の開き](../../assets/v6_retake_assets/reviews/plume07/frames168.png) に続き、[離床後](../../assets/v6_retake_assets/reviews/plume07/frames210.png) も噴口と横配管の間隔が次第に広がる。

## 噴流と金属

- [噴口の原寸](../../assets/v6_retake_assets/reviews/plume07/heat.png)。F481 の手前の噴口下 x533〜574 で y330〜345、383〜399、554〜594 の平均 RGB は (108,63,33) → (226,150,84) → (240,221,181)。暗い層から不揃いな橙の筋が伸びる。ベルの縁や機体下面の継ぎ目に細い反射がある。[塔](../../assets/v6_retake_assets/reviews/plume07/tower.png) では噴流側の斜材が暖かく、奥側は暗い。[左の煙](../../assets/v6_retake_assets/reviews/plume07/left.png) は塔の前と後ろで別々に巻き、右の煙塊（V6原画 `plates/2270.png`） は厚い灰色の内部と逆光の白い縁が分かれる。
- [上昇中の明るさ](../../assets/v6_retake_assets/reviews/plume07/shift.png)。F602→614→626 で裾 x553〜697、y520〜680 の平均灰度は原板214→195→163、合成後244→237→215。最も白く見える F602 でも RGB 全成分が248以上の割合は1.68%。裾が橙に戻る間も筋が続く。[追跡](../../assets/v6_retake_assets/reviews/plume07/motion.py) は灰度から幅σ8pxのぼかしを引き、前コマの x541〜683、y483〜618 と最も相関が高い位置を次コマで探した。[F445→701 の256区間](../../assets/v6_retake_assets/reviews/plume07/shift.csv) 全てで模様が下に2〜8px動く。中央値5px、相関中央値0.861。画面上の模様の移動で、ガスの速度を示す値ではない。

## 遮蔽と確認範囲

[塔頂通過](../../assets/v6_retake_assets/reviews/plume07/frames504.png) は F688→689 で噴口下端121.645→122.416m、塔頂121.702m。[終盤](../../assets/v6_retake_assets/reviews/plume07/frames546.png) は右から煙が入り、左に塔が残る。[F721〜736 原寸](../../assets/v6_retake_assets/reviews/plume07/veil.png) では F728 に再び透ける機体に白い筋が続き、F733〜735 に消える。下から手前へ上がる粒の軌跡と分かれる。左の逆光と右の黒い煙、手前の火の粉にも距離の差がある。

[原画照合](../../assets/v6_retake_assets/reviews/plume07/proof.py) で撮影入力と前後各546枚のハッシュ、比較65組のハッシュと左右全画素が一致。[撮影設定](../../assets/v6_retake_assets/reviews/plume07/detail.py) の入力ハッシュも一致。[境界12点](../../assets/v6_retake_assets/director/plume07/joins.json) と [熱の6点](../../assets/v6_retake_assets/director/plume07/heat.json) を確認。[動画5本](../../assets/v6_retake_assets/reviews/plume07/movies.py) は各583枚固有、30fps、19.433秒、PTS は1/15360秒単位で512刻み。単独854×480、左右1708×480。BT.709行列、原色と伝達特性タグなし。音の有無で映像は一致。

試写範囲は G1954〜2536 で月面直前まで。実時間の等速視聴、聴感、別視点の3D検査、監督添付画像との直接対照は未実施。次は通し版で G2536→2537 の月面への明るさと音のつながりを確認する。監督の採否は別。

VERDICT: PASS 1 / 1
