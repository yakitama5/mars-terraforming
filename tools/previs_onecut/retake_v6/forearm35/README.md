# 逆手を保ち、右前腕の輪郭をつなぐ

2026-12-28。第2章の走者が右肘を先行させて槍を放つ場面。[inside02 の指摘](../reviews/inside02.md)を受け、[inside23 の仕上げ](../inside23/finish/plate.py)と [elbow33 の肘の逃がし](../elbow33/fold.py)を保った。逆手へ返す断面の中心が手根と筋腹で左右にずれ、階段状の輪郭になっていた。[spine.py](spine.py)は手根に沿う弧長70〜286mmに限り、断面ごとの中心と幅を調整する。補正は回内の既存キーで振り抜きとともに消える。骨格、離手時刻、指、材質、光、カメラは既存の設定を使う。

## 形状の比較

[カメラ投影と差分](../../assets/v6_retake_assets/forearm35/verified/contours.png) ／ [柄の方向と直交方向からの平行投影](../../assets/v6_retake_assets/forearm35/verified/sides.png) ／ [輪郭の交点](../../assets/v6_retake_assets/forearm35/verified/curve.json)

シーン内のコマ番号は1始まり。1280×720の本編カメラ。各行で柄に隠れない右手・前腕の最左画素を取り、隣り合う2区間の方向差を測った。右列は同じ画素の中心を通る走査線と、腕の三角形の辺の交点から測った方向差。投影の屈曲の大きさを示す。

| F | y | 左端 x の変化 | 画素での方向差 | 左辺の交点 | 右辺の交点 |
|---|---|---|---|---|---|
| 655 | 155,175,195 | 356,371,373 → 358,365,369 | 31.16° → 7.98° | 31.48° → 8.27° | 12.93° → 12.82° |
| 685 | 372,384,396 | 306,309,330 → 304,310,322 | 46.22° → 18.43° | 46.08° → 20.16° | 22.55° → 22.41° |

- [爪と指の可視画素数](../../assets/v6_retake_assets/forearm35/verified/view.json)と[位置の差分](../../assets/v6_retake_assets/forearm35/verified/occlusion.json)。F600・620・639・655・675・685・687・688で爪、末節、親指の画素は各位置まで従来版と一致。F655の爪は0、末節は11画素。F687は0と27、開き始めるF688は18と152。柄と右腕の三角形を対象とする。
- [面の変化](../../assets/v6_retake_assets/forearm35/verified/faces.json)。上の8コマとF688.125、688.5、689、690。法線ベクトルに面積の2倍を掛けた値の差が0.001mm²を超える面のうち、前後の法線の内積が負の面は0。最大変位15.54mm未満。面積比は約0.66〜1.41。F675で筋腹の陰影を要確認。
- 初期案で母指球側まで広く動かすと、F688.05付近や振り抜きで[自己交差が計16面対](../../assets/v6_retake_assets/forearm35/final/summary.json)生じた。試験フォルダ名が final の案は棄却した。今回の候補は **verified**。

[検査の集計](../../assets/v6_retake_assets/forearm35/verified/summary.json) ／ [全標本](../../assets/v6_retake_assets/forearm35/verified/contacts.json)。F578〜706の全整数コマと離手・肘屈曲・回内の中間を含む846標本。右手と前腕の非隣接面同士、上腕・体幹・衣装との境界、柄との交差はすべて0。elbow33と全標本で近接面積が一致。柄から面重心まで0.5mm未満の面積が最初に0になる時刻は示指F688.03515625、母指F688.015625、掌F688.00390625。再近接は0。

## 再検査と撮影

tools/previs_onecut で実行する。CPU検査は inside23qa/test.blend、rest.npz、wood.npz、旧版の評価後座標、本編カメラと elbow33/contacts.json の標本時刻を使う。Blender 5.3.1を1プロセスで使用。集計にはNumPy、図にはPillowとmacOSのヒラギノ角ゴシックを使用。

~~~sh
python3 -B retake_v6/forearm35/test_entry.py
bash retake_v6/forearm35/check.sh verified full
python3 -B retake_v6/forearm35/curves.py verified
python3 -B retake_v6/forearm35/chart.py verified
~~~

[入口の引数確認](../../assets/v6_retake_assets/forearm35/dry.json)は撮影プロセスだけをモックに置換。Python構文とシェル構文も確認。次は撮影担当が同設定の原板で肩からのつながり、手首の陰影、F688のぶれの中の爪と離手を確認する。F685の左輪郭には方向差が約18°残る。撮影とレンダー時間の比較、実写との同期、等速動画、第三者の審査、ゲームとiOSの確認は未実施。

~~~sh
python3 -B retake_v6/serial.py python3 -B retake_v6/forearm35/run.py forearm35A '579,591,639,655,675,676,685,687,688,689,690,694,706' final
python3 -B retake_v6/serial.py python3 -B retake_v6/forearm35/run.py forearm35A '578-706' final
~~~
