# I22　風を受ける穂と、足音で揺れる視界

[V4〜V6 の保管先と閲覧手順](../../../../docs/opening-previs/render-inputs.md#v4v6-の試写版の復元)

2026-12-28　Scene 2　G757〜916（F397〜556）。独立審査。監督採否は別。

[旧版](../../assets/v6_retake_assets/director/breeze01/before/0841.png)・新版（V6原画 `plates/0841.png`）とも、28秒ちょうどに中央の穂が逆光で山から抜ける。[同時刻前後の試写拡大](../../assets/v6_retake_assets/reviews/breeze01/grain.jpg)では左の旧版にあった、茎の両脇で草むら全体が交互に解像しては流れる動きが右で消えた。G821〜867で主穂下の交互の鮮明度低下は最大53.6%から2.4%へ。[計測](../../assets/v6_retake_assets/director/breeze01/anchors.json)の2コマ周期検出はゼロではない。最悪窓でも2,529→54画素／102,240画素。[G854〜865の下草拡大](../../assets/v6_retake_assets/reviews/breeze01/low.jpg)で細い反射が移るが、草の束の震えや面の明滅は見えない。主穂は横にしなり、足音ごとに会釈したり立ち直ったりしない。

[音入り試写](../../assets/v6_retake_assets/director/breeze01/after_480p30_sfx.mp4)の低域（120Hzローパス後の1コマRMS）はG757・797・830・858・882・901で順に−23.0・−20.6・−18.9・−16.8・−15.1・−9.3 dBFS。[復号画の行輝度](../../assets/v6_retake_assets/reviews/breeze01/probe.py)で左奥の木の次コマの上方変位は約0.6・1.0・1.8・2.9・4.7・8.8px。旧版は全て0.1px以内。[5拍目](../../assets/v6_retake_assets/reviews/breeze01/near.jpg)では山・穂・右草も一緒に上がり、3コマ後には木が基準から下へ約2.9px戻る。手前ほど少し大きく、常時揺れや横滑りは見えない。

[接触の連番](../../assets/v6_retake_assets/reviews/breeze01/hit.jpg)でG898に穂が脚で隠れ、G900に左へ払われ、G901に弓なりの茎が見える。[接触の記録](../../assets/v6_retake_assets/scene02/breeze01/grain-report.json)は未変形でF538.552に初交差。[周囲の株](../../assets/v6_retake_assets/scene02/breeze01/foot.json)はF541まで倒伏0、F541.5で1,856株。G902〜903は穂が左下へ流れ、G903は木も縦にブレる。G904には木も地面に沿う細い茎も読める。焦点が行き来する兆候はない。

[撮影記録](../../assets/v6_retake_assets/director/breeze01/light.json)と[比較記録](../../assets/v6_retake_assets/director/breeze01/compare.json)に対し旧新各160枚と35組のハッシュが一致。720p原寸の要所、比較35組、旧Bの抜粋と新版全編の連番を目視。[前後の継ぎ目](../../assets/v6_retake_assets/director/breeze01/joins.json)に飛びなし。無音の旧・新・左右比較はG727〜946を全復号、各220枚固有、30fps、PTS正常、BT.709。音声は分離試聴。映像との同時等速再生、別角度でのメッシュ再評価、最終720p圧縮版は未確認。次は本編でG902〜904のブレから茎と地面が再び読めるまでを音と同時に確認する。

CUT breeze01: PASS | 28秒の下草の交互振動が収まり、足音6拍で木と草が同方向に揺れる。穂が脚に払われ、接地後に周囲の株が倒れる。
VERDICT: PASS 1 / 1
