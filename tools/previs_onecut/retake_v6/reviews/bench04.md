CUT bench04: FAIL | F110・120で左手の甲から手首までが平らで、母指が棒のように見える。F290・307で定規を押す二指の力の差が本画角に十分出ていない。

## I29d 書斎の静止画審査

月を見上げる設計者が図面に向き直る。[幅240pxの21組](../../assets/v6_retake_assets/reviews/bench04/all.png)では月から顔、両手、機体へ視線が移る。左が bench03、右が still67A3、各段左から3組ずつ。以下は章内の出力コマ F で記す。

1. **最優先は左手の甲と手首。** [等倍 F80・110・120・138・156](../../assets/v6_retake_assets/reviews/bench04/chin.png)と[3倍の上2段](../../assets/v6_retake_assets/reviews/bench04/tips.png)。前回の示指と母指の接線は解消した。F110・120 は示指の下に中指が細くのぞき、母指の上に青い隙間も見える。一方で手首から示指の付け根が明るい三角形にまとまり、そこから暗い母指が横にまっすぐ突き出す。[横 F120](../../assets/v6_retake_assets/scene04/still67A3/jaw/0120.png)と[正面寄り](../../assets/v6_retake_assets/scene04/still67A3/regard/0120.png)では掌の奥に指はある。顎の最短距離は F110・120 で0.193・0.192mm、F138で22.868mm。重なりを再調整する前に、支点と指先を固定し、母指の付け根から手首へ続くくぼみと示指の中手骨頭に面の向きの差をつける。F80でも甲の明部が一枚に続かないか比較する。
2. **定規の押さえ。** [等倍 F267・270・290・307・325・330](../../assets/v6_retake_assets/reviews/bench04/hold.png)。[横 F307](../../assets/v6_retake_assets/scene04/still67A3/rail67/0307.png)で示指の腹は扁平になり、薬指・小指は丸い。[上 F290](../../assets/v6_retake_assets/scene04/still67A3/press67/0290.png)・[F307](../../assets/v6_retake_assets/scene04/still67A3/press67/0307.png)・[F325](../../assets/v6_retake_assets/scene04/still67A3/press67/0325.png)も確認。[事前計測](../pressure65/README.md)では F307 の定規から0.5mm未満の近接面積は示指176.53、中指52.54mm²。実際の荷重は未測定。[本画角 F307](../../assets/v6_retake_assets/director/bench04/after/1691.png)では示指・中指とも明るい丸い先端で、下縁の影が弱い。縦幅は前回から示指13→15px、中指14→15px（左上原点、x=890・870、y=416・443を含む8bit R>186かつG>110の連続区間）。示指の押し込みを保ち、中指を緩めるときに中節の高さと向きを変えて爪の反射をずらす。次に定規上の示指直下だけ短い濃い影が残るか、F290・307・315・325で確認する。
3. **体重移動、筆記、衣服。** [等倍 F175・190・230](../../assets/v6_retake_assets/reviews/bench04/arm.png)で頭と肩が紙へ寄り、左手が定規に下りる姿勢は読める。[F307](../../assets/v6_retake_assets/scene04/still67A3/lift/0307.png)は定規に芯が隠れ、[反対側](../../assets/v6_retake_assets/scene04/still67A3/trace/0307.png)は画面上端に芯が見える。F290・307の記録上の筆跡は85.18→158.08mm、先端誤差は各0.004mm未満。[F325](../../assets/v6_retake_assets/scene04/still67A3/side/0325.png)で鉛筆は離れ、曲げた右示指の背はまだ滑らか。節の側面に短いしわを残す。[袖口](../../assets/v6_retake_assets/scene04/still67A3/cuff/0325.png)の折り返し、袖とベストの織りの違いは保たれた。
4. **照明と顔。** [灯具の等倍7組](../../assets/v6_retake_assets/reviews/bench04/light.png)で笠の黄白斑が消え、窓の反射は残った。[F120](../../assets/v6_retake_assets/scene04/still67A3/lamp/0120.png)・[F156](../../assets/v6_retake_assets/scene04/still67A3/lamp/0156.png)は巻き縁、乳白の内側、電球と鎖を区別できる。[全景](../../assets/v6_retake_assets/director/bench04/after/1504.png)の模型、書籍、カップ、製図具と[俯瞰](../../assets/v6_retake_assets/scene04/still67A3/frames/0350.png)の方位磁針、天板、図面の質感は維持。[顔 F120 の2倍](../../assets/v6_retake_assets/reviews/bench04/face.png)で上唇に赤みが戻った。眉上は以前より一続きの直線に見える。上縁の数か所に下縁と同じ毛束の切れ目を残す。[F138](../../assets/v6_retake_assets/scene04/still67A3/regard/0138.png)・[F156](../../assets/v6_retake_assets/scene04/still67A3/regard/0156.png)の瞳には小さな反射が残り、本画角の視線は読める。

## 照合と限界

[撮影台帳](../../assets/v6_retake_assets/director/bench04/light.json)と[比較記録](../../assets/v6_retake_assets/director/bench04/compare.json)の21組で原画・左右・比較板のハッシュと左右の画素配列が一致。両回32サンプル、原画の描画時間中央値12.06→13.49秒。[36枚の画像と記録](../../assets/v6_retake_assets/scene04/still67A3/touch.json)のハッシュ一致、人物の監査33件は knuckle40.audit.verify 適合。[原型照合](../../assets/v6_retake_assets/scene04/still67A3/anatomy.json)は29件、うち運指変更11件は CPU 記録と一致。台帳の F120 は G1504、原画の global_frame は1536。出力 F424・452 は原画記録の frame では511・539。

GPU・Blender・外部送信は使用していない。評価後メッシュの再計測、露光中の交差、体重移動の時間差、反射や筆跡の連続性、等速動画は未確認。引出線の採否は別審査。

VERDICT: PASS 0 / 1
