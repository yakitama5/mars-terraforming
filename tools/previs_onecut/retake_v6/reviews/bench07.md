CUT bench07: PASS | F80〜175 の比較で眉下から眉尻を囲っていた白帯が消えた。顎を支える示指と曲げた親指を見分けられ、F290・307 では定規を押す示指と浮いた中指の違いが本編でも読める。

## I29g　月を見上げた設計者が作図に戻る

[各幅240pxの全21組](../../assets/v6_retake_assets/reviews/bench07/small.png)は1段3組、各組左が bench06、右が bench07。章内の F に1384を足すと通しの G になる。月と横顔から両手、図面に視線が移る。以下は本編1280×720の等倍抜粋と別角度で確認した。

### 眉と表情

[F110・120・138・156](../../assets/v6_retake_assets/reviews/bench07/portrait.png)と[F80・175・190・230](../../assets/v6_retake_assets/reviews/bench07/turn.png)では眉尻がこめかみの肌へ細く収まり、目元の影が続く。[本編4倍](../../assets/v6_retake_assets/reviews/bench07/brow.png)でも顎を下げるにつれて額の明部が移り、白い線が眉について回らない。[正面寄り F120・138・156](../../assets/v6_retake_assets/reviews/bench07/detail.png)ではF120の眉頭の上に額から続く青い照りが残る。眉の中央には斜めの毛束、目には小さな光が見える。頬の細かな色むら、こめかみの生え際と髪の縁光も保たれた。

[前回](bench06.md)と同じ矩形で緑成分の平均を再測定した。左上原点、8bit、両端を含む。F120の本編 x953〜955・y265〜267 は166.4→120.8。正面寄り x638〜651 は、眉上 y100〜104 が169.4→144.2、眉下 y140〜144 が165.5→87.1、その下 y155〜159 が114.5→114.5。眉下の明暗の逆転が解消した。

### 手と机

- [顎と手の本編3倍 F80・120・138・156](../../assets/v6_retake_assets/reviews/bench07/hand.png)と[横 F110・120](../../assets/v6_retake_assets/reviews/bench07/jaw.png)では示指の関節が顎の下に入り、親指の末節は下を向く。親指の付け根から手首への斜めの陰影が甲の明部を分け、手を開くと弱まる。[接触記録](../../assets/v6_retake_assets/rest81/contact84.json)では F110・120 の顎までの距離は示指が約0.19mm、親指が約21.6mm、両指の画面上の隙間は3.97・3.80px。F138で示指は顎から24.09mm離れた。検査対象の交差は102時点で0。
- [本編 F267・270・290・307・325・330](../../assets/v6_retake_assets/reviews/bench07/ruler.png)で示指の白い爪床と中指の赤みを区別できる。F307 の (890,416) と (870,443) を中心に各7×7pxの緑成分平均は173.2と127.6。[上](../../assets/v6_retake_assets/scene04/still86A/press67/0307.png)と[横](../../assets/v6_retake_assets/scene04/still86A/rail67/0307.png)では示指の腹は縁で平らに広がり、中指の腹の下には隙間がある。撮影記録の手と定規の最短距離は0.083mm。荷重差は見た目の評価で、力は未測定。[鉛筆の支え](../../assets/v6_retake_assets/scene04/still86A/lift/0307.png)と[離した芯](../../assets/v6_retake_assets/scene04/still86A/side/0325.png)も確認。筆跡は[drawing02](drawing02.md)を参照。
- [机と月光](../../assets/v6_retake_assets/reviews/bench07/desk.png)では波が反射を細かく分け、机の照りにも木目と擦り傷が残る。[灯具 F120・156](../../assets/v6_retake_assets/reviews/bench07/lamp.png)では緑の巻き縁と内面、電球を区別できる。[袖口](../../assets/v6_retake_assets/scene04/still86A/cuff/0325.png)には折り返しの厚みと影がある。

### 照合と次の確認

[撮影](../../assets/v6_retake_assets/director/bench07/light.json)と[比較](../../assets/v6_retake_assets/director/bench07/compare.json)の21組で前回版、原画、左右と比較板のハッシュ、左右と比較板の画素一致を確認。本編32サンプルで描画時間中央値は12.352→11.357秒。[36枚](../../assets/v6_retake_assets/scene04/still86A/touch.json)の記録と画像を照合し、knuckle40.audit.check を通過。jaw・lamp・side は24サンプル、ほかは32。[原型照合](../../assets/v6_retake_assets/scene04/still86A/anatomy.json)29件中、変更11件に CPU 一致の記録がある。接触記録と重なる整数14時点で人体・鉛筆・定規の署名は一致。band・linen は異なるため、衣服は今回の撮影記録と画像で評価した。

次は連番で F120〜175 の眉と顎の離れ際、F290〜330 の押さえと定規の移動を追う。[F175・190・230 の肘下](../../assets/v6_retake_assets/reviews/bench07/sleeve.png)でベストの下にのぞく小さな明部は等倍では目を引かないが、袖と机で隠れる際のちらつきは未確認。評価メッシュの再測定、同じ指の自己交差、露光中の接触、等速再生は未実施。GPU・Blender・外部送信は使用していない。

VERDICT: PASS 1 / 1
