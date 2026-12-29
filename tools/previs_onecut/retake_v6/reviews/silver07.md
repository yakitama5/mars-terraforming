CUT silver07: PASS | I32f 第1章 AURORA。F90 の照りの切れ目から F99〜115 の短い折れへ光が移り、機体が遠ざかるまで金帯と銀箔を区別できる。両境界に跳びは見えない。

主題は星を背に横切り、火星へ向かう機体。[幅240px](../../assets/v6_retake_assets/reviews/silver07/wide.png) は各組左 C、右 cladding32F2。F80〜254 の前後175組を [light.json](../../assets/v6_retake_assets/director/silver07/light.json) のハッシュと照合。[比較23組](../../assets/v6_retake_assets/director/silver07/compare.json) はハッシュと左右の原寸画素が一致。silver06 の合格静止画6枚と今回の同コマの最大差は各色2/255以内。

- [F88〜127 等倍](../../assets/v6_retake_assets/reviews/silver07/track88.png) ／ [音入り比較版の同区間・各組右が今回](../../assets/v6_retake_assets/reviews/silver07/near.png)。F90 の y=682、x=416・428・442 のグレー値は221・196・230。照りの間に影が入り、F91〜98 で下の斜めの折れが画面内に現れる。F99〜115 で上側の照りが短く細くなり、下側は金帯へ引かれる斜めのしわとつながる。前の硬い環の一様な反射と区別できる。金帯の細かな光点は側面に残り、面ごと明滅する箇所は見えない。
- [F128〜187](../../assets/v6_retake_assets/reviews/silver07/track128.png) ／ [F188〜247](../../assets/v6_retake_assets/reviews/silver07/track188.png)。F140 でも折れが残り、F180 で細部が解けて火星へ目が移る。天の川を背景に噴口と翼が縮み、右翼端から火星の暗い縁に重なる。F180・212・232・254 の右上480×340の新旧最大差は各色2/255。[F227〜235 拡大](../../assets/v6_retake_assets/reviews/silver07/exit.png) は左から旧原画、新原画、新480p。F231〜232 で翼の格子が細かく浮くが旧原画でも同様。480pでは翼の線が続き、銀の光が再び強く点く変化はない。
- [切り替え前後](../../assets/v6_retake_assets/reviews/silver07/seams.png) ／ [F247〜262の機体・比較版右を3倍](../../assets/v6_retake_assets/reviews/silver07/tail.png)。F79→80 で受信皿が右上へ動き続け、F254→255 でも暗部に翼が残る。[joins.json](../../assets/v6_retake_assets/director/silver07/joins.json) の隣接平均絶対差は順に旧19.27219→新19.27191、旧4.85080→新4.85069。後者は中心F254から次への差。

[MP4の検査](../../assets/v6_retake_assets/reviews/silver07/video.json) は映像情報、固有数、復号した各コマのMD5列のSHA-256の順。F50〜284が復号0〜234。FFmpegのCPU復号で無音3本、音入り2本は各235枚固有、30fps、7.833秒、PTSは512/15360秒刻み。854×480、左右比較1708×480、BT.709行列、TVレンジ。単体・比較とも音入りと無音の復号画が一致。音入り2本は `-re` で映像と音声を最後まで空出力に復号し、目視は連番と切り抜きで実施。実画面での等速視聴、聴取、再描画、立体の干渉は未確認。

次はこの銀箔を維持し、通し720pの等速試写でF230付近の翼の細線と、火星の暗部へ入った後の視認性を再確認する。

VERDICT: PASS 1 / 1
