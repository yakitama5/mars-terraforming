CUT dusk04: PASS | 追走から夕空へ振り上げる間、草と毛皮の動きが章をまたいで続く。42秒から引く月は星との位置関係を保ち、海面の反射から窓へ視線がつながる。

## I35c　草原から月を経て窓へ

[修正前後](../../assets/v6_retake_assets/reviews/dusk04/change.png)は左が初回、右が今回。G1085〜1361の277組は[撮影記録](../../assets/v6_retake_assets/director/dusk04/light.json)と前後画像、撮影元のハッシュを照合。うち再撮影103枚は合計1,328.638秒。[比較画像103組](../../assets/v6_retake_assets/director/dusk04/compare.json)はハッシュと左右の全画素を確認した。

- [草](../../assets/v6_retake_assets/reviews/dusk04/grass.png)と[毛皮・足・槍](../../assets/v6_retake_assets/reviews/dusk04/edge.png)はG1081〜1088の等倍、左から行順。G1083→1084、1084→1085、1085→1086の順に、画面上の左移動量の中央値は奥の草で1.44・1.78・1.88px、胴の毛で6.35・6.71・6.55px、頭で7.35・7.53・7.50px。各領域の左上は(650,105)、(680,275)、(785,265)。5px間隔でLucas–Kanade法を使用。章境界で風向きの反転、輪郭の二重化、槍の跳びは見えない。
- G1103〜1115の[斜面3領域](../../assets/v6_retake_assets/director/dusk04/twilight.json)を再計測。表示輝度中央値の前コマとの差は左・中央・右で最大でも−1.72・−2.64・−2.90階調。G1103〜1135の[木陰](../../assets/v6_retake_assets/reviews/dusk04/shade.png)と[樹冠](../../assets/v6_retake_assets/reviews/dusk04/canopy.png)を等倍で確認した。x1140〜1209、y＝129＋9×(G−1103)から20行はG1127〜1130に17.6→3.3→3.3→7.1となる。画面右から樹冠が横切り、幹の根元へ影がつながる。斜面全体の明滅や暗点の列は見えない。
- [振り上げ](../../assets/v6_retake_assets/reviews/dusk04/tilt.png)はG1125〜1140。山と雲が画面下へ流れ、右上の月が入る。G1185〜1361は[moon04](moon04.md)と全画素一致。[月と星の再測定](../../assets/v6_retake_assets/reviews/dusk04/tracks.csv)では緑成分113超の輪郭に円を当て、外れ値を除き、星の明るさの重心を追跡した。G1208に半径245.56pxで最大、以後G1384まで毎コマ縮小。42秒のG1261からG1384まで123区間すべてで中心は上へ進み、y＝303.19→213.35px。右の星2点の高さから月中心の高さを引いて半径で割ると、遠い星は−0.836〜−0.822、近い星は−0.415〜−0.406。変動はどちらも月の直径の1%未満。雲は左下へ抜け、引きで左から来る薄雲が月の左上を横切る。月だけが下がる動きは見えない。
- [差し替え末尾と章境界](../../assets/v6_retake_assets/reviews/dusk04/cross.png)はG1359〜1364、1383〜1386の等倍。G1361→1362の半径は80.64→80.36px。月の縁も海の照り返しも連続する。動画の末尾以降は初回C/01原板で[窓台](../../assets/v6_retake_assets/reviews/dusk04/window.png)と[窓枠から設計者](../../assets/v6_retake_assets/reviews/dusk04/later.png)まで追った。

[試写動画](../../assets/v6_retake_assets/director/dusk04/after_480p30.mp4)を含む単独・比較・音付きの5本すべてで映像を全コマ復号。G1055〜1391、854×480（比較1708×480）、30fps、11.233秒、TVレンジ、BT.709色行列。各337枚すべて固有、PTSは1/15360秒単位で0から512刻み。修正後の全コマを幅240pxで確認した。連続画の開始は[G1055](../../assets/v6_retake_assets/reviews/dusk04/motion1055.png)・[1115](../../assets/v6_retake_assets/reviews/dusk04/motion1115.png)・[1175](../../assets/v6_retake_assets/reviews/dusk04/motion1175.png)・[1235](../../assets/v6_retake_assets/reviews/dusk04/motion1235.png)・[1295](../../assets/v6_retake_assets/reviews/dusk04/motion1295.png)・[1355](../../assets/v6_retake_assets/reviews/dusk04/motion1355.png)。

## 次の課題と未確認

統合後の通し版で日没の階調と窓への引きを等速で再確認する。今回は連番による独立審査。実時間再生時の表示落ち、音、3D空間での風速・天体座標、監督の採否は未確認。草と毛の測定値はカメラ移動を含む。星が画面外や薄雲で測れない箇所はCSVで欠測とした。

VERDICT: PASS 1 / 1
