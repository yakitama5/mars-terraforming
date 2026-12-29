CUT moon04: PASS | 42秒の月は星に対して位置を保つ。谷側の雲の隙間に出ていた光の帯は消え、引きから海面・窓へ滑らかにつながる。

## 根拠

主題は「月を見つめたまま、谷から海を越えて窓辺の設計者に出会う」。[比較動画](../../assets/v6_retake_assets/moon24d/compare.mp4)は1280×360、30fps、18秒、TVレンジ、BT.709色行列。全540枚を復号し、すべて固有でPTSは1/15360秒単位で0から512刻み。右画面を幅240pxで[前半](../../assets/v6_retake_assets/reviews/moon04/watch1085.png)・[後半](../../assets/v6_retake_assets/reviews/moon04/watch1355.png)の5コマ間隔とG1115〜1402の連続画で見た。light.jsonの246枚はC/01原板、moon24d出力、afterとハッシュが一致し、compare.jsonの34組もハッシュと左右の全画素を照合した。

- **月の固定**　[明度110を超す輪郭から外れ値を除いて求めた円](../../assets/v6_retake_assets/reviews/moon04/measure.csv)のG1261の中心は(638.95, 303.30)、半径187.65px。G1384までの123区間すべてで画面上の中心は上へ進む。月の右約2.73半径にある星と月の高さの差を半径で割ると−0.839〜−0.822、変動は月の直径の1%未満。[カメラ行列と独立測定した中心から求めた仰角](../../assets/v6_retake_assets/reviews/moon04/angles.csv)は7.582〜7.607°。[制作側の測定](../../assets/v6_retake_assets/moon24d/track.json)は旧版12.356→7.603°、今回は7.595〜7.604°。雲越しの輪郭の取り方でわずかに幅が出るが、下がり続ける動きはない。
- **空と雲**　[夕空からの寄り](../../assets/v6_retake_assets/reviews/moon04/seq1151.png)とG1171〜1186の[等倍](../../assets/v6_retake_assets/reviews/moon04/band.png)・[動画復号](../../assets/v6_retake_assets/reviews/moon04/bandmp.png)で雲の間から深い青が続く。G1178のx432〜476の緑成分平均はy375、381、385の順に前回56.0、51.8、56.1から今回21.5、22.0、22.4へ。右の空との差は各1階調未満。雲の明るい上縁と暗い下面は保たれ、[左下へ抜ける房](../../assets/v6_retake_assets/reviews/moon04/seq1187.png)と[左から入る雲](../../assets/v6_retake_assets/reviews/moon04/seq1223.png)は輪郭も陰影も異なる。moon02と同じG1187の391×197pxを用いてG1294・1306の左上を照合した最大正規化相関は0.587・0.576。
- **引きと章境界**　[42秒前後](../../assets/v6_retake_assets/reviews/moon04/seq1259.png)でG1246、1254、1267、1277、1282、1292、1300から各5コマの半径の縮小速度は順に1.45、1.52、1.61、1.70、1.72、1.65、1.46px/コマ。二段加速は見えない。[月面の模様](../../assets/v6_retake_assets/reviews/moon04/aligned.png)の向きはG1208基準でG1261、1284、1306、1344、1361、1384、1385の各差0.04°未満。[S4への接続](../../assets/v6_retake_assets/reviews/moon04/seq1367.png)でG1384→1385は中心(639.87, 213.53)→(639.86, 213.35)、半径74.51→74.22px。海の反射は月の下に続き、薄雲越しの縁や窓の出現にも跳ねは認めない。

## 次の課題と未確認

統合後の720p本編で夕空から窓までの階調と月の位置を再確認する。実時間再生時の表示落ち、音、最終通し版、Blender内の3D座標、監督の採否は未確認。

VERDICT: PASS 1 / 1
