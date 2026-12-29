CUT bench06: FAIL | F80・110・120・138・156・175で眉の上下から眉尻を回る明るい帯が見える。顎を支える手の甲と親指は改善した。

## I29f　月を見上げ、作図に戻る設計者

[幅240pxの全21組](../../assets/v6_retake_assets/reviews/bench06/small.png)は1段3組、左が bench05、右が bench06。F は章内、G は F+1384。縮小では月と横顔、次に紙上の両手が目に入る。

### 差し戻しは眉の地肌

[等倍 F80・110・120](../../assets/v6_retake_assets/reviews/bench06/face.png)で眉だけが明るく縁取られ、目より先にそこに視線が行く。[等倍 F138・156・175](../../assets/v6_retake_assets/reviews/bench06/turn.png)では顎が下がり額の光が移っても帯が眉に沿う。[本編4倍](../../assets/v6_retake_assets/reviews/bench06/face3.png)は上から F80・120・156・175。[正面寄りの等倍 F120・138・156](../../assets/v6_retake_assets/reviews/bench06/brow.png)では毛束が分かれ、眉尻も細くなったが、その下の肌に明るい弧が残り、貼り付けたように見える。

画面左上原点、8bit 緑成分の平均を同じ矩形で比較した。[本編 F120](../../assets/v6_retake_assets/director/bench06/after/1504.png)の眉下 x953〜955、y265〜267 は126.2→166.4。[正面寄り F120](../../assets/v6_retake_assets/scene04/still83A/regard/0120.png)の x638〜651 で眉上 y100〜104 は144.7→169.4、眉下 y140〜144 は97.2→165.5、少し下の y155〜159 は114.5→114.5。局所的に明暗が逆転している。

次は[眉の材質](../brow82/arch.py)で毛束と光を固定し、まず眉の周りの地色を額と眼窩それぞれの陰影に合わせる。現在は広い範囲で地色と法線を同時に差し替えている。地色だけの変更で帯が残れば法線を元に戻した場合と比較する。F120・156の本編と正面寄りで、眉尻の先まで明るい輪郭が回り込まず、毛先が残ることを確認する。

### 維持する箇所

- [顎と手の3倍 F80・120・138・156](../../assets/v6_retake_assets/reviews/bench06/hand3.png)で親指の末節が下を向き、付け根から手首へ斜めに走るくぼみが甲の明部を分ける。[横 F110](../../assets/v6_retake_assets/scene04/still83A/jaw/0110.png)と[F120](../../assets/v6_retake_assets/scene04/still83A/jaw/0120.png)でも示指が支点になり、母指の関節に丸みがある。F156では甲に深い筋は残らない。[接触記録](../../assets/v6_retake_assets/rest81/contact84.json)の F110・120 で示指と顎は約0.19mm、母指と顎は約21.6mm、両指の投影間隔は3.97・3.80px。F138では示指が顎から24.09mm離れる。検査対象の交差は102時点で0。
- [定規と両手の等倍 F267・270・290・307・325・330](../../assets/v6_retake_assets/reviews/bench06/ruler.png)で、示指の白い爪床と伸びた中指の赤みを判別できる。[上 F307](../../assets/v6_retake_assets/scene04/still83A/press67/0307.png)と[横 F307](../../assets/v6_retake_assets/scene04/still83A/rail67/0307.png)で示指の腹が定規の縁に広がり、中指は浮く。本編 F307 の (890,416) と (870,443) を中心とする各7×7pxの緑成分は173.2と127.5。荷重そのものは未測定。
- [海面と机の等倍](../../assets/v6_retake_assets/reviews/bench06/wood.png)で、月の白い反射が水平の波で途切れ、暖色の照りの下にも木目と擦り傷が残る。[別角度](../../assets/v6_retake_assets/reviews/bench06/props.png)で灯具の巻き縁と電球、袖の折り返しとベストの織り、右手の鉛筆の支えを確認。髪の青い縁光、こめかみの毛束と瞳の反射は残す。

## 照合と限界

[撮影記録](../../assets/v6_retake_assets/director/bench06/light.json)と[比較記録](../../assets/v6_retake_assets/director/bench06/compare.json)の21組で原画・左右・比較板のハッシュ、左右と比較板の画素一致を確認。本編は32サンプル、描画時間中央値は12.095→12.352秒。[撮影36枚](../../assets/v6_retake_assets/scene04/still83A/touch.json)の記録と画像のハッシュ、knuckle40.audit.check を確認。jaw・lamp・side は24サンプル、ほかは32。[原型照合](../../assets/v6_retake_assets/scene04/still83A/anatomy.json)29件のうち変更11件で CPU 一致の記録あり。接触記録と本編で重なる整数14時点の人体・鉛筆・定規の署名は一致し、band・linen は異なる。衣服は撮影記録と画像で評価した。

GPU・Blender・外部送信は使用していない。評価メッシュの再計測、同じ指の自己交差、露光中の接触、連番の動きと等速再生は未確認。筆跡は[drawing02](drawing02.md)で別審査。

VERDICT: PASS 0 / 1
