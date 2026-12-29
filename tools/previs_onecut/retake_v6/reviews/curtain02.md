# I28b　塔を抜けた機体を追い、手前の蒸気に入る

CUT curtain02: PASS | F728〜732で白熱した流れが噴口につながったまま機体と一緒に薄れ、遮蔽後に橙の点へ戻らない。下端から上がる火の粉は機体から離れた別の軌跡を通る。

物理 F657〜747、上映 G2446〜2536。原寸の座標は1280×720の左上原点。用いた [原板との比較](../../assets/v6_retake_assets/director/curtain02/pairs/) ／ [光と飛行](../../assets/v6_retake_assets/director/curtain02/light.json) ／ [音入り試写](../../assets/v6_retake_assets/director/curtain02/after_480p30_sfx.mp4)。

## 前回の差し戻しと今回の画

- [塔頂と噴口](../../assets/v6_retake_assets/reviews/curtain02/tower.png) は各組左が原板、右が今回。機体下端はF688→689で121.645→122.416 mと塔頂121.70 mを越える。F688→698で塔頂右角の画面上の高さ y は406→428、中央噴口の上縁は324→323。そこからF712で各558、432へ下がる。視点が上を向き、両方が画面下に流れる中も相対的な上昇は続く。F688の裾（x553〜697、y520〜680）の灰度標準偏差は原板22.34、[前回](curtain01.md) 8.0、今回19.96。白熱した筋の間に橙の乱れが残る。
- [F717](../../assets/v6_retake_assets/director/curtain02/after/2650.png) で塔の左角を残して右側から機体がかすむ。[右上端](../../assets/v6_retake_assets/reviews/curtain02/sky.png) では蒸気の縁が左に抜け、背後の青空がのぞき、手前の煙に再び覆われる。機体、塔、空が一斉に消える境界や画面端で途切れる煙は見えない。
- [噴流の等倍比較](../../assets/v6_retake_assets/reviews/curtain02/jet.png) は各組左が前回（F731以後は原板）、右が今回。x580〜677、y615〜695の平均透過率はF724→728→730→732→734で .148→.209→.169→.074→.022。追加光の係数はこの間1。F728に再び見える機体の下まで白い筋が残り、F733〜735に煙に隠れる。F739〜740で原板と一致。再点灯はない。
- [下端から入る粒](../../assets/v6_retake_assets/reviews/curtain02/spark.png) の明部中心はF732→737で (560,697)→(551,459)。原板でも同じ位置を通り、噴流の左端と一瞬重なってから上に抜ける。まだ噴口が見える時点から細く縦に伸びている。噴口の場所に残っていた前回の橙の斑点とは形も動きも違う。
- [左の逆光](../../assets/v6_retake_assets/reviews/curtain02/lamp.png) は煙が先に暖色に染まり、遅れて横筋が出る。投影中心32×32の平均灰度はF725→729→731で原板187→236→247、今回184→213→237。F729の近い灯までの透過率は .929、噴口付近は .203。右下から近い炎が入る間も、奥の機体と前景の火の粉を区別できる。

## 確認範囲と次の課題

[照合処理](../../assets/v6_retake_assets/reviews/curtain02/proof.py) で84枚ずつの前後画像、比較54組、light記載の入力のハッシュと左右の全画素を照合。[MP4全5本](../../assets/v6_retake_assets/reviews/curtain02/movies.py) はいずれも91枚すべて固有、30fps、3.033秒、PTSは1/15360秒単位で512ずつ。単独854×480、左右1708×480、BT.709行列、原色・伝達特性タグなし。音有無で映像は一致。音入り版の幅240の連続コマは [657〜686](../../assets/v6_retake_assets/reviews/curtain02/frames0.png) ／ [687〜716](../../assets/v6_retake_assets/reviews/curtain02/frames30.png) ／ [717〜746](../../assets/v6_retake_assets/reviews/curtain02/frames60.png) ／ [747](../../assets/v6_retake_assets/reviews/curtain02/last.png)。

F730の逆光中心128×128で平滑化前後の灰度差の標準偏差は原板0.48→今回1.11階調。[24倍強調](../../assets/v6_retake_assets/reviews/curtain02/texture.png) では粒が増えるが、等倍で発光の輪郭に段差や縞は認めない。次は通し版でこの粒の変化と月面までの明るさのつながりを確認する。今回は連続コマと原寸での判定。実時間の等速視聴、聴感、3D再計算と別視点検査は未実施。SFXの本審査とユーザー承認は別。

VERDICT: PASS 1 / 1
