CUT bench01: FAIL | F307・325で前腕に縞が強まり、定規を押さえる指が丸棒のように見える。F110・120の顎に添えた手とF138・156の顔にも人形感が残る。まず皮膚の縞を抑え、指節、眉、目元の造形と陰影を見直す。

## I29 で確認した画

主題は「月を見上げた設計者が、手を顎から離し図面に向かう」。[絵コンテ14〜17](../../../../docs/opening-previs/storyboard-v5/part2_frames_11-17.jpg)と[左右各240pxの全13組](../../assets/v6_retake_assets/reviews/bench01/pairs.png)を照合。月とその水面反射、顔、紙へと視線を移せる。左右は C/01 と今回の仕上げ。上から左組、右組の順で F80、110、120、138、156、175、190、230、270、290、307、325、350。[本番原画](../../assets/v6_retake_assets/scene04/bench29A/frames/)13枚と別角度6枚を1280×720で確認した。[照合表](../../assets/v6_retake_assets/reviews/bench01/audit.csv)は比較板・左右・原画の SHA-256 と各板の左右全画素が一致。通し番号は比較台帳の G を使用した。F156 は G1540 で、原画 JSON の global_frame は1572と異なる。

## 差し戻しの根拠と再撮影

1. **手と袖**　[作図する両手の等倍](../../assets/v6_retake_assets/reviews/bench01/hands.png)の F270、290、307、325 で左手の指先が同じ丸みで終わり、爪の面、関節のくびれ、押し付けた指腹の差が読めない。[鉛筆側の接写](../../assets/v6_retake_assets/scene04/bench29A/lift/0307.png)には爪があるが、節の陰影は薄く、[drawing25B](../../assets/v6_retake_assets/scene04/drawing25B/lift/0307.png)から印象は変わらない。[F307の右前腕3倍](../../assets/v6_retake_assets/reviews/bench01/arm.png)は左が drawing25B、右が今回。手首寄りに同方向の薄い筋が数本並び、腕の下面が赤褐色に沈む。[F307](../../assets/v6_retake_assets/reviews/bench01/base0307.png)・[F325](../../assets/v6_retake_assets/reviews/bench01/base0325.png)の上が drawing25B、下が今回。[F325袖口](../../assets/v6_retake_assets/scene04/bench29A/cuff/0325.png)では布の織りが見える一方、前腕に広い波状の濃淡が出る。[F175・190・230の左腕2倍](../../assets/v6_retake_assets/reviews/bench01/sleeves.png)は旧版にも前腕上縁の角と袖口の黒い隙間がある。貫通は断定しない。まず前腕の法線の方向性だけを弱め同条件で比較し、次に手指の節と爪に面の差を付ける。左肘の変形と袖の開口は側面から再検査する。
2. **横顔と顎**　[顔の2倍比較](../../assets/v6_retake_assets/reviews/bench01/face.png)の F110・120 では指が顎に届く。親指と人差し指が作る輪の内側が硬く、甲から指の根元まで丸い塊に見える。F138・156 は離した後で、隙間は失点に含めない。[F138](../../assets/v6_retake_assets/scene04/bench29A/regard/0138.png)・[F156](../../assets/v6_retake_assets/scene04/bench29A/regard/0156.png)の角膜に小さな反射がある。眼鏡のような広い反射はないが、黒目と虹彩の階調差が乏しく、太い眉の直線的な縁、頬から上唇の平滑さが人形らしさを強める。眉頭と眉尻の毛束を分け、上瞼の落ち影と虹彩を分離する。顎を支える時刻の接写も追加する。
3. **ランプ**　[等倍の笠](../../assets/v6_retake_assets/reviews/bench01/lamp.png)は F80・120・156・190 で下縁の白い三角形と均一な緑の面が目立ち、樹脂に見える。[F120](../../assets/v6_retake_assets/scene04/bench29A/lamp/0120.png)・[F156](../../assets/v6_retake_assets/scene04/bench29A/lamp/0156.png)の接写では乳白内層、巻き縁、電球、鎖、右肩の窓の反射を区別できる。本番角度で三角形を生む反射源の形と広がりを調整し、曲面の奥行きが残るか確認する。

## 保てた点と限界

[F120の上下比較](../../assets/v6_retake_assets/reviews/bench01/base0120.png)と[図面版の一覧](../../assets/v6_retake_assets/reviews/bench01/drawing.png)では模型、カップ、コンパス、方位磁針と本の配置は読み取れる。俯瞰では机の木目と細い傷が見え、紙と光沢の違いがある。露光は抜き取り原画で +0.037〜+0.341 EV、仕上げ後13枚の RGB 全成分255の画素は0。赤単独は上限に達する。全体の増感は勧めない。

静止画による独立審査。評価後メッシュの接触距離、動作中の貫通、袖のモアレや露出の時間変化、通し映像は未検証。矢じりは I25b に委ねる。実装変更、再描画、GPU 使用、外部送信なし。

VERDICT: PASS 0 / 1
