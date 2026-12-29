# I25b　設計者が F-1 の引出線を仕上げる

CUT drawing02: PASS | F400・423・424で矢じりと外周二重線の間に紙色が残り、F-1 の下線から右上のエンジンベルまで一続きに追える。鉛筆が動く方向も、この引出線を下線側へ引き終える動きと一致する。

[初回と今回の F423 を5倍で比較](../../assets/v6_retake_assets/reviews/drawing02/head.png) ／ [今回の全画面](../../assets/v6_retake_assets/director/drawing02/after/1807.png)

左の初回は三角が外枠の外にあった。今回の右では、線がいったん外で折れ、細い軸だけが二重線を横切る。矢先は画面左上原点で約 (418,481)。三角は枠の内側に収まり、ベルの右下の縁に接する。近くの斜めの支持部と区別でき、底面図の見出し「F-1 ENGINE CLUSTER」と対応する。

## 筆運びと読み取り

[幅240pxの9組](../../assets/v6_retake_assets/reviews/drawing02/small.png)では定規を引いた後に底面図と機体の関係が分かる。矢じりの判別には下記の等倍比較を使った。左が初回通し版、右が今回。[今回の原画9枚の等倍抜粋](../../assets/v6_retake_assets/reviews/drawing02/raw.png)も同じ順に左上から横に読む。

- [F290・307・330](../../assets/v6_retake_assets/reviews/drawing02/pair0.png)　F-1 と下線は先にある。芯は定規に沿って左へ進み、[F307の別角度](../../assets/v6_retake_assets/scene04/arrow34A/trace/0307.png)でも芯の後ろに筆跡が続く。F330では鉛筆と定規が離れて下線へのつながりが見える。まだ定規がベルの大半を隠しており、ここだけでは指示先を断定できない。
- [F350・370・400](../../assets/v6_retake_assets/reviews/drawing02/pair1.png)　定規が下がり、斜めの画でも右上のベルに向く。[斜めの3コマの拡大](../../assets/v6_retake_assets/reviews/drawing02/oblique.png)ではF350の矢じりは小さい。F370で先端がベルの縁に向かうのが分かり、F400で文字からベルまで明瞭に読める。全長寸法の線とは離れている。
- [F423・424・452](../../assets/v6_retake_assets/reviews/drawing02/pair2.png)　骨組みが現れる前後で指示先は変わらない。[下線との接続部6コマ](../../assets/v6_retake_assets/reviews/drawing02/join.png)では終筆部が薄くなるが、等倍で別の線に見える切れはない。F452で文字と筆跡が一緒に薄れる。

[矢先の原寸](../../assets/v6_retake_assets/reviews/drawing02/tip.png)は左720p、右480p。上からF330・350・370・400・423・424。[720p資料](../../assets/v6_retake_assets/master_tests/observed/arrowA720/engines.png)と[480p資料](../../assets/v6_retake_assets/master_tests/observed/arrowA480/engines.png)の右列の6倍表示から各画素を等倍に戻した。480pのF423で、切り抜き左上原点の y=22、x=47〜53 の濃淡は 27・38・149・184・184・92・15（255階調）。三角の背と外枠の暗部が紙色を挟んで分かれる。F424の同じ列も28・46・167・191・182・69・20。

## 照合と次の確認

[投影記録](../../assets/v6_retake_assets/arrow34/test1/projection.json)では00:55:00はG1651、F267で筆跡0mm。F271から伸び始め、F290で85.18mm、F307で158.08mm、F308で158.20mmに達する。F267そのものの実画は今回の9組に含まれない。[撮影記録](../../assets/v6_retake_assets/director/drawing02/light.json)と[比較記録](../../assets/v6_retake_assets/director/drawing02/compare.json)のG=F+1384、原画と別角度10枚、比較用27枚のハッシュと比較左右の画素一致を確認。原画付属JSONの旧 global_frame は上映番号に使っていない。今回の本編原画9枚は32サンプル、計116.097秒。初回との撮影時間差は未計測。

次は同じ矢先を維持し、全コマ試写でF358〜363の定規の通過を確認する。投影上はF360〜362で三角の3頂点が隠れるため、通過後に位置が飛ばないかを追う。等速再生と物理接触の再測定は後段、手と肌の質感はI29の対象。

VERDICT: PASS 1 / 1
