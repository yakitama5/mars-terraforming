CUT bench05: FAIL | F80・110・120で親指の先は顎から離れたが、付け根から手首へ続く明部がまだ一枚に見える。定規を押す指の差は読めるようになった。

## I29e　月を見上げ、作図に戻る設計者

[幅240pxの全21組](../../assets/v6_retake_assets/reviews/bench05/all.png)は各段左から3組ずつ。比較は左が bench04、右が bench05。F は章内の出力コマ。月から横顔、手元、図面へと視線が移る。

### 差し戻しは顎を支える左手

[等倍 F80・110・120・138・156](../../assets/v6_retake_assets/reviews/bench05/jaw.png)と[2倍の上3段](../../assets/v6_retake_assets/reviews/bench05/tips.png)。[F80](../../assets/v6_retake_assets/director/bench05/after/1464.png)では親指の先に海の青が回り、[F120](../../assets/v6_retake_assets/director/bench05/after/1504.png)でも指先が下を向く。ところが甲に増えた濃淡は斑点に見え、手首から人差し指の根元までの広い明部を分ける稜線は弱い。そこから暗い親指がほぼ同じ太さで突き出して見える。[横 F110](../../assets/v6_retake_assets/scene04/still79A/jaw/0110.png)・[F120](../../assets/v6_retake_assets/scene04/still79A/jaw/0120.png)でようやく親指の関節の山が分かる。ここでも付け根の明暗境界は急で、その下の手首は丸い。

[接触記録](../../assets/v6_retake_assets/opposition77/probes.json)で顎との最短距離は F110・120 で0.193・0.192mm、F138で24.087mm。示指と母指の投影上の隙間は F110・120で2.58・2.48px。記録の102時点で検査対象の交差は0。示指の支点と親指の先は維持する。次は[手首の造形](../thenar75/tissue.py)のうち、親指の付け根から手首に走る腱とくぼみの位置を、平滑化後の本画角で確認する。明部中央を斜めに横切るようにくぼみを寄せ、手首の骨の出っ張りで止める。肌の色むらと照明は固定し、F80・120の等倍で親指の根元と手首の面が分かれ、F138・156で筋が深く残らないかを比べる。

### 維持する箇所

- **定規と手。** [等倍 F267・270・290・307・325・330](../../assets/v6_retake_assets/reviews/bench05/hold.png)と[2倍の下3段](../../assets/v6_retake_assets/reviews/bench05/tips.png)。F290・307で示指の爪床は白く、中指は赤みを残して伸びる。[横 F307](../../assets/v6_retake_assets/scene04/still79A/rail67/0307.png)では押し広がった示指の腹に短い影が付き、中指は浮く。[上 F290](../../assets/v6_retake_assets/scene04/still79A/press67/0290.png)・[F307](../../assets/v6_retake_assets/scene04/still79A/press67/0307.png)・[F325](../../assets/v6_retake_assets/scene04/still79A/press67/0325.png)でも爪床の差を確認。本画角 F307 の明部の縦幅は示指15→17px、中指15→15px。緑成分の平均は示指139→157、中指142→137。左上原点で (890,416)・(870,443) を含み、8bit R>186 かつ G>110 が続く縦列を比較した。[事前計測](../fingers76/README.md)では中指と定規の距離は15.84mm。荷重そのものは未測定。
- **表情と姿勢。** [横顔の2倍](../../assets/v6_retake_assets/reviews/bench05/profile.png)で額の生え際と青い縁光が分かれる。[正面寄り F120](../../assets/v6_retake_assets/scene04/still79A/regard/0120.png)ではこめかみに短い毛束があり、眉の上縁は眉尻にかけてまだ直線的。[F138](../../assets/v6_retake_assets/scene04/still79A/regard/0138.png)・[F156](../../assets/v6_retake_assets/scene04/still79A/regard/0156.png)で瞳の光が残る。[F175・190・230](../../assets/v6_retake_assets/reviews/bench05/staging.png)で肩と頭が紙に寄る。[右手](../../assets/v6_retake_assets/scene04/still79A/side/0325.png)の節は滑らかだが、[両側](../../assets/v6_retake_assets/scene04/still79A/lift/0307.png)から[鉛筆の支え](../../assets/v6_retake_assets/scene04/still79A/trace/0307.png)を確認。[袖口](../../assets/v6_retake_assets/scene04/still79A/cuff/0325.png)の折り返しとベストの織りは区別できる。
- **机と灯具。** [等倍 F120・175・230・290・307・350](../../assets/v6_retake_assets/reviews/bench05/wood.png)で、海面の月光、窓枠の青い反射、木目に広がる暖色の照りが残る。緑の笠は窓側だけ光り、[F120](../../assets/v6_retake_assets/scene04/still79A/lamp/0120.png)・[F156](../../assets/v6_retake_assets/scene04/still79A/lamp/0156.png)で巻き縁、電球、鎖を判別できる。

## 照合と限界

[撮影台帳](../../assets/v6_retake_assets/director/bench05/light.json)と[比較記録](../../assets/v6_retake_assets/director/bench05/compare.json)の21組で左右と原画、比較板のハッシュおよび左右の画素配列が一致。いずれも32サンプル、本画角の描画時間中央値は13.49→12.10秒。[36枚の原画と記録](../../assets/v6_retake_assets/scene04/still79A/touch.json)のハッシュと knuckle40.audit.check を確認。[原型照合](../../assets/v6_retake_assets/scene04/still79A/anatomy.json)29件中、運指変更11件は CPU 一致の記録あり。F110・120・138・156・290・307・325で probes と原画の人体・鉛筆・定規の署名は一致。band・linen の署名は異なるため、衣服は撮影側の記録と原画で判定した。

GPU・Blender・外部送信は使用していない。評価メッシュの再計測、露光中の交差、連番での運指と反射、等速再生は未確認。筆跡は[drawing02](drawing02.md)の審査範囲。

VERDICT: PASS 0 / 1
