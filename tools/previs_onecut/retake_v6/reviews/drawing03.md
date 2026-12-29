CUT drawing03: PASS | 顎を支えた指が離れ、両手が時間差で鉛筆と定規を取る。肘の下に見える明部は徐々に隠れる。引いた線は定規が通過した後も右上の F-1 エンジンを指し、全図から骨組みへの移行まで追える。

## I29g・I25b　書斎の連番審査

[幅240pxでの流れ](../../assets/v6_retake_assets/reviews/drawing03/small.png)で月、横顔、手、図面へと視線が移る。以下、比較は各組の左が通し版C、右が今回の still86B。F は章内番号、G は F+1384。比較と切り抜きは倍率の記載がない限り1280×720の原寸。

- [顔と手](../../assets/v6_retake_assets/reviews/drawing03/face.png)と[顎を離す連番](../../assets/v6_retake_assets/reviews/drawing03/release.png)で、F120 の親指は下に曲がり、示指と顎の接点の下に海が透ける。手と顎の最短距離は F120 で0.192mm、F130 で0.254mm、F135 で18.15mm。親指が開くと手首の斜めの影が弱まる。眉の周囲に白い帯は見えず、顔を伏せる間も額の照りと目元の影が分かれる。
- [姿勢の変化](../../assets/v6_retake_assets/reviews/drawing03/act.png)と[手が胸の前を通る12枚](../../assets/v6_retake_assets/reviews/drawing03/peek.png)で、頭が前へ傾く間に左手が開き、袖の折り目が肘を追う。[右手](../../assets/v6_retake_assets/reviews/drawing03/shaft.png)は F175 に鉛筆に届き、F190 には左手が定規に届く。F195 から軸の後ろが上がり、[芯を運ぶ間](../../assets/v6_retake_assets/reviews/drawing03/transfer.png)も指が軸に残る。
- [肘の比較](../../assets/v6_retake_assets/reviews/drawing03/wrist.png)では、F175 の前腕 (1120,470) の明るさが77→99、F185 (1110,485) が90→111。左上原点、各7×7画素、OpenCV グレースケール8bitの平均。肌の色むらが残り、袖の折り返しの影も続く。[肘下](../../assets/v6_retake_assets/reviews/drawing03/elbow.png)でベストの下にのぞく灰褐色の部分は F175 付近から同じ形で移り、[F230〜234](../../assets/v6_retake_assets/reviews/drawing03/cuff.png)で165、143、116、79、43画素へ縮み、F235で隠れる。BGR各21〜35、30〜46、35〜55の範囲で抽出した近似値。明滅は見えない。[机と灯具](../../assets/v6_retake_assets/reviews/drawing03/desk.png)では、照りの中を木目が貫き、斜めの擦り傷も残る。
- [F267の芯周辺4倍](../../assets/v6_retake_assets/reviews/drawing03/touch.png)では芯が定規の上縁に重なる。通し55秒ちょうどで筆跡はまだ0mm。[筆運び](../../assets/v6_retake_assets/reviews/drawing03/tip.png)と撮影記録では F271 で0.487mm、F290 で85.18mm、F307 で158.08mm、F308 で158.20mm。F314 には芯が浮き、F320 で下線に届いた線が見える。[定規を押さえる指](../../assets/v6_retake_assets/reviews/drawing03/ruler.png)は F307 に示指の腹が広がり、中指の先とは明暗が異なる。手と定規の最短距離は F267 で0.136mm、F307 で0.083mm、F330 で0.385mm。荷重は形と陰影からの判断。
- [F354〜365](../../assets/v6_retake_assets/reviews/drawing03/cross.png)と[矢先3倍](../../assets/v6_retake_assets/reviews/drawing03/needle.png)で、定規が F360〜362 に矢先を覆い、F363でベルの縁から再び見え始める。[F-1 の下線からベルまで](../../assets/v6_retake_assets/reviews/drawing03/f1.png)と[矢先4倍](../../assets/v6_retake_assets/reviews/drawing03/point.png)で F423 と F424 の指示先は同じ。[機体下部](../../assets/v6_retake_assets/reviews/drawing03/wire.png)では全図が収まる F423 の直後から薄く線が重なり、F426〜428 に斜材が読める。起立角は F434 に正となり、F452 に引出線の不透明度が半分になる。

## 照合と限界

[撮影453枚](../../assets/v6_retake_assets/director/drawing03/light.json)の原画・比較左右・[付属記録](../../assets/v6_retake_assets/scene04/still86B/touch.json)のハッシュ、[比較板47枚](../../assets/v6_retake_assets/director/drawing03/compare.json)のハッシュと左右の画素一致を確認。32サンプル、撮影時間中央値11.00秒。旧版との差は未計測。[時間差分](../../assets/v6_retake_assets/reviews/drawing03/temporal.json)で16画素四方の平均輝度が前後の範囲を最も外れた F251 は[窓外の波の反射](../../assets/v6_retake_assets/reviews/drawing03/peak.png)が上端へ抜ける位置。画面全体の平均輝度の二階差は絶対値最大0.59階調。

[効果音付き試写](../../assets/v6_retake_assets/director/drawing03/after_480p30_sfx.mp4)は前後各30枚を含む854×480、30fps、17.10秒、BT.709、映像レンジは限定。[前後の境界](../../assets/v6_retake_assets/reviews/drawing03/joins.png)を確認。復号番号は0始まりで F+13。F267 は[復号番号280](../../assets/v6_retake_assets/reviews/drawing03/decode280.png)、F423 は[436](../../assets/v6_retake_assets/reviews/drawing03/decode436.png)。旧版無音、今回の効果音付き、左右比較の効果音付きの3本とも513枚全て固有、PTSは1/15360秒単位で0から512刻み。今回の効果音付きはCPUで等速に合わせて復号し、処理の遅れ0。目視は連番と復号静止画で行った。

[原型比較91件](../../assets/v6_retake_assets/scene04/still86B/anatomy.json)で変更30件にCPU一致記録。人物の記録400件で鉛筆・定規・顎・袖口の band との交差、反転、linen の交差と自己交差は0。hem の既存の交差件数は各コマで変更前後同数。別角度の評価メッシュ再計測、露光中の貫通、筆圧の実測、画面上の等速通覧・聴取は未実施。GPU・Blender・外部送信は使用していない。次は通し版で F267 の接地と実際の描き始めの間、骨組みが浮く瞬間の音の同期を確認する。

VERDICT: PASS 1 / 1
