CUT bench03: FAIL | F110・120で顎を支える示指と母指が画面上で輪を作り、手の甲が平らな一塊に見える。F290・307では定規を押す指と紙に沿う指の荷重差が弱い。

## I29c 書斎の独立審査

月を見上げた設計者が顎から手を離し、図面に向かう。[各幅240pxの全21組](../../assets/v6_retake_assets/reviews/bench03/all.png)では月、顔、手、機体の順に追える。上から各段左組、右組の順。比較は左が bench02、右が slate58A。以下の本画角の切り抜きは等倍。

1. **最優先は顎を支える左手。** [横顔 F80・110・120・138・156](../../assets/v6_retake_assets/reviews/bench03/chin.png)の F110・120 は、示指の先と母指の上縁が接線になり、奥の指が隠れる。[顎 F110](../../assets/v6_retake_assets/scene04/slate58A/jaw/0110.png)・[F120](../../assets/v6_retake_assets/scene04/slate58A/jaw/0120.png)では中指はあるが、示指と山が重なる。手首から示指の根元まで光が一様に回り、顔よりも手の肌が滑らか。別角度の[顔 F120](../../assets/v6_retake_assets/scene04/slate58A/regard/0120.png)では二指の間が開くので、指同士の貫通とは断定しない。顎までの最短距離は F110・120 で0.193・0.192mm、離した F138 で16.168mm。[今回](../palm56/README.md)は骨の回転を維持した。次は顎の支持点を保ち、示指の末節を母指の輪郭から外し、中指を少し深く曲げて本画角でも関節をずらす。まずこの姿勢だけで比較し、甲に残る平滑な面は中手骨頭と母指側の窪みから調整する。
2. **作図と袖。** [両腕 F175・190・230](../../assets/v6_retake_assets/reviews/bench03/arm.png)と[手元 F267・270・290・307・325・330](../../assets/v6_retake_assets/reviews/bench03/fingers.png)では左手の腱に陰影が増えた。[F307全景](../../assets/v6_retake_assets/director/bench03/after/1691.png)で示指・中指の先と薬指・小指の先が同じ丸みに見える。定規まで0.323mm、鉛筆まで0.218mm。最短距離だけでは各指の荷重は分からない。[trace F307](../../assets/v6_retake_assets/scene04/slate58A/trace/0307.png)は目盛り2〜8付近で、左手が画面外。目盛り12〜15付近の左示指・中指を狙い、紙面すれすれから指腹・接触影・薬指まで写す。指ごとに接触面を測り、押す二指の腹にだけ平らな面と側方の広がりを出す。[右手 F307](../../assets/v6_retake_assets/scene04/slate58A/lift/0307.png)・[F325](../../assets/v6_retake_assets/scene04/slate58A/side/0325.png)の平行な二重線は解消。爪の縁と色は読めるが、曲げた節のしわまで薄くなり、示指の背が滑らかすぎる。曲げた節だけに短い不均一なしわを残す。[袖 F325](../../assets/v6_retake_assets/scene04/slate58A/cuff/0325.png)は折り返しと織りが読み取れ、前腕の強い縞の再発も見えない。
3. **目と顔。** [F138・156の接写を2倍表示](../../assets/v6_retake_assets/reviews/bench03/eye.png)。画面右の虹彩の最大 Y′ は127→147、108→148。原寸で左上 (659,156)・(613,108) から24×14px、8bit RGB の係数は0.2126・0.7152・0.0722。黄褐色の縁が弱まり、白い芯と窓の青が戻った。[F156](../../assets/v6_retake_assets/scene04/slate58A/regard/0156.png)では白い芯が瞳孔中央を覆うので、これ以上強めない。F120の接写は眉の上縁が直線的で、頬の微細な凹凸に対し上唇の輪郭が淡い。支給原画の毛束と唇の色差を保ち、眉上の境界を部分的に崩す。
4. **灯具と机。** [笠 F80・110・120・138・156・175・190](../../assets/v6_retake_assets/reviews/bench03/glass.png)は下縁に沿った白い三角の裾が消え、窓の反射を維持。中央下の黄白色の斑はまだ目立つ。残る反射源を単独で切り分け、輝度を下げる比較を勧める。[F120](../../assets/v6_retake_assets/scene04/slate58A/lamp/0120.png)・[F156](../../assets/v6_retake_assets/scene04/slate58A/lamp/0156.png)の巻き縁、乳白の内層、電球、鎖は区別できる。[全景](../../assets/v6_retake_assets/director/bench03/after/1504.png)の本、模型、カップ、製図具、[俯瞰](../../assets/v6_retake_assets/director/bench03/after/1709.png)の方位磁針、天板の傷と木目、[紙 F350・360・370・400・423・424・452](../../assets/v6_retake_assets/reviews/bench03/page.png)の紙肌と細線は保てている。机全体の増感は不要。

## 照合と限界

[台帳](../../assets/v6_retake_assets/director/bench03/light.json)・[比較記録](../../assets/v6_retake_assets/director/bench03/compare.json)の21組で左右、比較板、原画の SHA-256 が一致。[audit.py](../knuckle40/audit.py) に原画21枚と接写11枚の記録を通し32件適合。両回32サンプル、原画21枚の描画時間中央値は11.68秒から12.06秒。章内 F を使用。F120 は台帳の G1504 に対し原画記録の global_frame は1536。

抜き取り静止画と既存の計測記録を審査した。評価後メッシュの再測定、左指腹の側面、露光中の交差、未撮影コマ、反射のちらつきと等速動画は未確認。引出線の採否は別審査。GPU・Blender・外部送信は使用していない。

VERDICT: PASS 0 / 1
