# Dear Mars v6　改善と差し戻しの記録

[制作の概要](../README.md) ／ [監督指摘の検証](verification.md) ／ [実写資料](../design/README.md) ／ [nanolize](../design/nanolize.md) ／ [分担](../design/team.md)

映像は35テーマ、独立審査205回。170回の差し戻しを含む。変更前後の比較は4,028組。同じ原画で別の部位や不具合を調べた場合は各審査で数えた。各審査は別の Astra 6.3 High が担当。

効果音の審査は映像と分けて行った。[初回](IFX.md) ／ [足音の再検討](IFX2.md) ／ [再試聴](IFX3.md)。

散水の[初回指摘](spray01.md)は変更前の原板66コマを調べたもの。改修の比較数には含めず、初回の実装はI21bから数える。

発射台のFは撮影時の時計。点火を繰り上げた比較ではFから144を引くと、短縮後の章内フレームになる。比較室から動画に移動するときはこの差を補正する。

比較は左が変更前、右が変更後。Fは章内で1から数える。画角が違う組の数値は画面の変化量を表す。全組で nanolize の lensfilm.compare を実行し、画像のハッシュと判定を保存した。

| テーマ | 審査 | 差し戻し | 比較 | 最終審査 |
|---|---:|---:|---:|---|
| I01 穂と接近振動 | 13 | 12 | 214 | [I01m PASS](I01m.md) |
| I02 毛皮・革・自然光 | 11 | 10 | 116 | [I02k PASS](I02k.md) |
| I03 握りと指腹 | 22 | 21 | 374 | [I03v PASS](I03v.md) |
| I04 投擲と振り抜き | 10 | 9 | 244 | [I04j PASS](I04j.md) |
| I05 机と小道具 | 12 | 11 | 54 | [I05l PASS](I05l.md) |
| I06 月光と緑のランプ | 11 | 10 | 84 | [I06k PASS](I06k.md) |
| I07 顎と作図 | 14 | 13 | 400 | [I07n PASS](I07n.md) |
| I08 打ち上げと噴煙 | 14 | 13 | 188 | [I08n PASS](I08n.md) |
| I09 粉体・布・着陸船 | 7 | 6 | 49 | [I09g PASS](I09g.md) |
| I10 全編の現像 | 1 | 0 | 84 | [I10 PASS](I10.md) |
| I11 バイザーと船、火星 | 13 | 12 | 263 | [I11m PASS](I11m.md) |
| I12 空と月、雲の透過 | 8 | 7 | 204 | [I12h PASS](I12h.md) |
| I13 引きの毛艶と革、月への接続 | 1 | 0 | 16 | [I13 PASS](I13.md) |
| I14 草原の青空の暗線 | 1 | 0 | 5 | [I14 PASS](I14.md) |
| I15 草の移植と根の地上高 | 1 | 0 | 12 | [I15 PASS](I15.md) |
| I16 靴底の実寸と月面の足跡 | 3 | 2 | 15 | [I16c PASS](I16c.md) |
| I17 機体図の全長表記 | 1 | 0 | 4 | [I17 PASS](I17.md) |
| I18 草原に入る光と風に動く葉 | 3 | 2 | 72 | [I18c PASS](grass03.md) |
| I19 発射塔の面取りと横斑 | 2 | 1 | 24 | [I19b PASS](signal02.md) |
| I20 塔頂の灯火と鉄骨の遮蔽 | 2 | 1 | 168 | [I20b PASS](marker03.md) |
| I21 散水扇の先端と着水 | 6 | 5 | 110 | [I21g PASS](spray07.md) |
| I22 穂の風とカメラ全体の揺れ | 1 | 0 | 35 | [I22 PASS](breeze01.md) |
| I23 逆手と投擲後の回内 | 3 | 2 | 37 | [I23c PASS](inside03.md) |
| I24 月を星に固定し雲を分離 | 4 | 3 | 122 | [I24d PASS](moon04.md) |
| I25 設計図と鉛筆の運動 | 2 | 1 | 23 | [I25b PASS](drawing02.md) |
| I26 旋回中の点火、配管と機体の離昇 | 3 | 2 | 161 | [I26c PASS](launch03.md) |
| I27 排気、屈折、左右の蒸気と飛沫 | 6 | 5 | 210 | [I27f PASS](plume06.md) |
| I28 煙幕の光学厚と上昇中の噴流 | 2 | 1 | 98 | [I28b PASS](curtain02.md) |
| I29 肌・袖・ランプのガラス | 7 | 6 | 186 | [I29g PASS](bench07.md) |
| I30 AURORAの噴射と反射 | 4 | 3 | 53 | [I30d PASS](aurora04.md) |
| I31 背嚢とホース | 3 | 2 | 86 | [I31c PASS](visor04.md) |
| I32 銀の断熱材と折り返し | 6 | 5 | 59 | [I32f PASS](silver06.md) |
| I33 斜面の足跡と細砂 | 2 | 1 | 28 | [I33b PASS](walkSoil03.md) |
| I34 遠くの草と群落の反射 | 3 | 2 | 87 | [I34c PASS](sward03.md) |
| I35 夕暮れの斜面と草の色 | 3 | 2 | 143 | [I35c PASS](dusk03.md) |

第14項目は検出と補間の検証。最終映像には第15項目で移植し直した草の原画を使う。第18項目からは静止画審査後に通しで判明した問題を扱う。

## I01　風を受ける穂と六つの衝撃　FAIL

44mmから31.5mmに引き、両側に風の位相が異なる9本を追加。遠い5歩と着地を縦の減衰振動でつないだ。

nanolize　camlike、motion、course。三脚の鉛直変位と足の接触を別々に測定。

[F451](../../assets/v6_retake_assets/iterations/I01/01.png) ／ [F526](../../assets/v6_retake_assets/iterations/I01/02.png) ／ [F536](../../assets/v6_retake_assets/iterations/I01/03.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01/04.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I01/metrics.json)

[独立審査](I01.md)　F526で足が黒く迫り、接地直前の引きが急。着地後まで画角を変えずに撮り直す。

## I01b　足を画面に迎える固定構図　FAIL

接地直前の引きを廃止。F390.75から545.25まで水平位置、姿勢、焦点距離を固定した。

nanolize　camlike、compose。固定区間を露光の端で検査。

[F451](../../assets/v6_retake_assets/iterations/I01b/01.png) ／ [F526](../../assets/v6_retake_assets/iterations/I01b/02.png) ／ [F536](../../assets/v6_retake_assets/iterations/I01b/03.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01b/04.png) ／ [F545](../../assets/v6_retake_assets/iterations/I01b/05.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I01b/metrics.json)

[独立審査](I01b.md)　F536の近面を足が塞ぎ、主役の穂が足裏の外に残った。実メッシュから三脚と株の位置を解き直す。

## I01c　足裏の下に根を置く　FAIL

三脚位置21案を実メッシュで照合。F536の近面遮蔽82.5%を24.7%に抑え、F538.5に遊脚が触れ、F541に根元を踏む接触へ変えた。

nanolize　compose、course、proofs.ringdown、proofs.shift。

[F391](../../assets/v6_retake_assets/iterations/I01c/01.png) ／ [F451](../../assets/v6_retake_assets/iterations/I01c/02.png) ／ [F535](../../assets/v6_retake_assets/iterations/I01c/03.png) ／ [F536](../../assets/v6_retake_assets/iterations/I01c/04.png) ／ [F538](../../assets/v6_retake_assets/iterations/I01c/05.png) ／ [F539](../../assets/v6_retake_assets/iterations/I01c/06.png) ／ [F540](../../assets/v6_retake_assets/iterations/I01c/07.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01c/08.png) ／ [F542](../../assets/v6_retake_assets/iterations/I01c/09.png) ／ [F548](../../assets/v6_retake_assets/iterations/I01c/10.png) ／ [F552](../../assets/v6_retake_assets/iterations/I01c/11.png) ／ [F553](../../assets/v6_retake_assets/iterations/I01c/12.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I01c/metrics.json)

[独立審査](I01c.md)　F539〜541で左の穂に主役が隠れた。3度目の差し戻しを受け、一様回転を廃止。節単位の屈曲と穂先の遅れで設計し直す。

## I02　空からの光と土を浴びた皮膚　FAIL

肌、毛皮、革ごとに反射の幅を変え、空の青い回り込みを追加。狩人の肩の赤い照り返しを抑えた。

nanolize　real、light、sky、frame。逆光と補助光を分け、露出変化を領域別に集計。

[F541](../../assets/v6_retake_assets/iterations/I02/01.png) ／ [F552](../../assets/v6_retake_assets/iterations/I02/02.png) ／ [F579](../../assets/v6_retake_assets/iterations/I02/03.png) ／ [F600](../../assets/v6_retake_assets/iterations/I02/04.png) ／ [F612](../../assets/v6_retake_assets/iterations/I02/05.png) ／ [F624](../../assets/v6_retake_assets/iterations/I02/06.png) ／ [F639](../../assets/v6_retake_assets/iterations/I02/07.png) ／ [F649](../../assets/v6_retake_assets/iterations/I02/08.png) ／ [F664](../../assets/v6_retake_assets/iterations/I02/09.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02/10.png) ／ [F687](../../assets/v6_retake_assets/iterations/I02/11.png) ／ [F688](../../assets/v6_retake_assets/iterations/I02/12.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I02/metrics.json)

[独立審査](I02.md)　前腕に白い反射が帯状に残る。足元の毛が黒くつぶれ、背に重なった板が見える。毛束の形と根元の陰影を作り直す。

## I05　胡桃材の木取りと書斎の小物　FAIL

6枚の板ごとに年輪、導管、光沢を分け、紙とカップの擦れ跡や92本の小傷を追加。深い傷は天板を彫り、模型には真鍮の銘板と鋲を付けた。

nanolize　real、fitout、craft.vary、craft.bevel。

[F120](../../assets/v6_retake_assets/iterations/I05/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I05/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I05/03.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I05/metrics.json)

[独立審査](I05.md)　机の縁で木目が縦に伸び、カップの角が見える。木口を分離し、器の面と法線を修正する。

## I05b　木口と陶器の反射　FAIL

前縁と短辺を木取りに合わせて投影し、木目の縦方向の相関を0.743から0.005へ低減。器の同一点を溶接して輪郭を細分化した。

nanolize　real、fitout。側面投影と縁の等倍比較。

[F120](../../assets/v6_retake_assets/iterations/I05b/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I05b/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I05b/03.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I05b/metrics.json)

[独立審査](I05b.md)　胴の多角形は改善したが、飲み口の手前が折れて見える。細分なしの対照と支持ループ付きの口縁を比較する。

## I05c　カップの飲み口を再構築　FAIL

細分を外した対照を撮り、取っ手を保って全周144分割の支持ループで口縁を成形。飲み口の折れを除いた。

nanolize　fitout、real、proof。形状の対照、口縁の拡大と卓上投影の照合。

[F120](../../assets/v6_retake_assets/iterations/I05c/01.png) ／ [F120](../../assets/v6_retake_assets/iterations/I05c/02.png) ／ [F120](../../assets/v6_retake_assets/iterations/I05c/03.png) ／ [F230](../../assets/v6_retake_assets/iterations/I05c/04.png) ／ [F325](../../assets/v6_retake_assets/iterations/I05c/05.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I05c/metrics.json)

[独立審査](I05c.md)　計算尺とマグの底が重なっている。3回目の差し戻しを受け、卓上の小物全体を立体の当たりと俯瞰で再配置する。

## I06　月の青と電球の琥珀色　FAIL

窓の青い面光源、髪と肩への縁光、緑の笠から紙へ届く光と顎へ返る光を分けた。

nanolize　light、real。シェードの発光と照射光を分離し、入射角を変えた反射を計測。

[F120](../../assets/v6_retake_assets/iterations/I06/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I06/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I06/03.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I06/metrics.json)

[独立審査](I06.md)　F120の反射は机0.665、紙0.516。棚と笠にも白い帯が残る。窓から手前に広がる反射を絞り、ランプ直下の琥珀色を戻す。

## I06b　面光源の反射とランプ下の陰影　FAIL

机に映る窓の面積を絞り、紙より明るかった反射を抑えた。F120の電球直下の木はRGB 177,89,38に戻った。

nanolize　light、fitout、frame。暖色と銀色の領域を原寸と縮小で照合。

[F120](../../assets/v6_retake_assets/iterations/I06b/01.png) ／ [F190](../../assets/v6_retake_assets/iterations/I06b/02.png) ／ [F230](../../assets/v6_retake_assets/iterations/I06b/03.png) ／ [F290](../../assets/v6_retake_assets/iterations/I06b/04.png) ／ [F325](../../assets/v6_retake_assets/iterations/I06b/05.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I06b/metrics.json)

[独立審査](I06b.md)　肩と前髪で窓側の縁が消え、緑の笠が樹脂に見える。人物・ガラス・本棚への入射を別々に制御する。

## I08　支持腕の解放から塔を越すまで　FAIL

初動質量と流量から積分し、初動2秒で2.429m、機体下端が塔の目印121.70mを越すまで11.436秒。蒸気を400コマ計算し、機体塗膜、熱変色、反射と照明も再構成した。

nanolize　sim、medium、wet、real、proofs.converge と repeat、craft.vary。

[F111](../../assets/v6_retake_assets/iterations/I08/01.png) ／ [F134](../../assets/v6_retake_assets/iterations/I08/02.png) ／ [F162 → F355](../../assets/v6_retake_assets/iterations/I08/03.png) ／ [F212 → F405](../../assets/v6_retake_assets/iterations/I08/04.png) ／ [F230 → F505](../../assets/v6_retake_assets/iterations/I08/05.png) ／ [F239 → F597](../../assets/v6_retake_assets/iterations/I08/06.png) ／ [F247 → F689](../../assets/v6_retake_assets/iterations/I08/07.png) ／ [F241 → F725](../../assets/v6_retake_assets/iterations/I08/08.png) ／ [F263 → F747](../../assets/v6_retake_assets/iterations/I08/09.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08/metrics.json)

[独立審査](I08.md)　離床時の散水、塔の塗装の反復、見上げの5本の火、煙幕直前のカメラの急変を修正する。

## I09　粉の粒と圧入時の堆積　FAIL

高周波の高さの標準偏差を149から77µmへ下げ、18万8,400粒と微細法線を分離。服の関節の重みを折れと汚れに渡し、着陸船の5材質を分けた。

nanolize　course、density、real、craft.vary、craft.grime。

[F75](../../assets/v6_retake_assets/iterations/I09/01.png) ／ [F94](../../assets/v6_retake_assets/iterations/I09/02.png) ／ [F104](../../assets/v6_retake_assets/iterations/I09/03.png) ／ [F128](../../assets/v6_retake_assets/iterations/I09/04.png) ／ [F183](../../assets/v6_retake_assets/iterations/I09/05.png) ／ [F292](../../assets/v6_retake_assets/iterations/I09/06.png) ／ [F329](../../assets/v6_retake_assets/iterations/I09/07.png) ／ [F360](../../assets/v6_retake_assets/iterations/I09/08.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I09/metrics.json)

[独立審査](I09.md)　溝が白く埋もれ、引くと旗の周りに明るい楕円が出た。砂の明度と影、袖の持続、上段の薄板を修正する。

## I08b　散水から連続する後流と発射塔の鉄骨　FAIL

水滴と飛沫を離床後にも残し、F355は0→29,566、F405は0→26,646。塔に梁と接合板、ボルトを追加。異なる密度場を持つ後流を約137m伸ばし、煙に入るカメラの速度段差を修正した。

nanolize　medium、sim、real、camlike。体積の吸収・散乱・発光を別場で確認。

[F111](../../assets/v6_retake_assets/iterations/I08b/01.png) ／ [F134](../../assets/v6_retake_assets/iterations/I08b/02.png) ／ [F212](../../assets/v6_retake_assets/iterations/I08b/03.png) ／ [F355](../../assets/v6_retake_assets/iterations/I08b/04.png) ／ [F405](../../assets/v6_retake_assets/iterations/I08b/05.png) ／ [F505](../../assets/v6_retake_assets/iterations/I08b/06.png) ／ [F597](../../assets/v6_retake_assets/iterations/I08b/07.png) ／ [F689](../../assets/v6_retake_assets/iterations/I08b/08.png) ／ [F725](../../assets/v6_retake_assets/iterations/I08b/09.png) ／ [F747](../../assets/v6_retake_assets/iterations/I08b/10.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08b/metrics.json)

[独立審査](I08b.md)　後流が塔頂を抜ける噴口を覆った。機軸から横に離し、後流の白熱に奥行きを付け、ズームの揺り戻しを解消する。

## I09b　乾いた地表、堆積の影と着陸船外皮　FAIL

旗周辺の白い楕円を消し、凹凸の影と細粒の反射を独立させた。手前と奥の平均輝度は174と140からともに140。服の皺を寄りまで保ち、着陸船には実面に留め具112個を設けた。

nanolize　real、light、density、craft.vary、craft.grime。

[F75](../../assets/v6_retake_assets/iterations/I09b/01.png) ／ [F94](../../assets/v6_retake_assets/iterations/I09b/02.png) ／ [F104](../../assets/v6_retake_assets/iterations/I09b/03.png) ／ [F128](../../assets/v6_retake_assets/iterations/I09b/04.png) ／ [F183](../../assets/v6_retake_assets/iterations/I09b/05.png) ／ [F292](../../assets/v6_retake_assets/iterations/I09b/06.png) ／ [F329](../../assets/v6_retake_assets/iterations/I09b/07.png) ／ [F360](../../assets/v6_retake_assets/iterations/I09b/08.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I09b/metrics.json)

[独立審査](I09b.md)　土の山頂が竿に隠れる。旗の横に砂を押し出し、靴跡の底、上腕とハッチ脇を作り直す。

## I05d　机上の配置を三角形で照合　FAIL

位置調整の繰り返しをやめ、机上8組をBVHで総当たり。マグと計算尺の1,019面対、尺とランプの111面対の貫通を解消し、全28組で交差ゼロ。

nanolize　fitout、proof、real。俯瞰と実際の机面の両方で照合。

[F120](../../assets/v6_retake_assets/iterations/I05d/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I05d/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I05d/03.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I05d/metrics.json)

[独立審査](I05d.md)　露出した計算尺の赤線が側面に回り、不透明な窓と一体成形の止め枠が残る。実寸の別部品に分割する。

## I06c　月光で拾う毛束とランプ内面　FAIL

月側の髪とベストの反射を分け、書棚の背表紙まで琥珀色を届けた。F230頭頂のRGBは57/44/32から62/52/46へ。

nanolize　light、material、proof。照明別の領域比較と静止画。

[F110](../../assets/v6_retake_assets/iterations/I06c/01.png) ／ [F120](../../assets/v6_retake_assets/iterations/I06c/02.png) ／ [F130](../../assets/v6_retake_assets/iterations/I06c/03.png) ／ [F190](../../assets/v6_retake_assets/iterations/I06c/04.png) ／ [F230](../../assets/v6_retake_assets/iterations/I06c/05.png) ／ [F270](../../assets/v6_retake_assets/iterations/I06c/06.png) ／ [F290](../../assets/v6_retake_assets/iterations/I06c/07.png) ／ [F307](../../assets/v6_retake_assets/iterations/I06c/08.png) ／ [F325](../../assets/v6_retake_assets/iterations/I06c/09.png) ／ [F350](../../assets/v6_retake_assets/iterations/I06c/10.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I06c/metrics.json)

[独立審査](I06c.md)　笠が白帯になり、真鍮も発光して見える。3回連続の指摘を受け、高さと色からの分離を廃止し、実際のガラス壁と金具を面で分ける。

## I08c　塔頂と噴口を同時に見せる引き　FAIL

塔頂通過時に機軸から約42mを確保し、反応帯に移流する温度差を追加。F689で機体と外側ベルが塔の横へ現れ、F739に向け30mmに一度で収束。

nanolize　camlike、sim、medium。機軸からの距離と焦点の傾きを検査。

[F355](../../assets/v6_retake_assets/iterations/I08c/01.png) ／ [F405](../../assets/v6_retake_assets/iterations/I08c/02.png) ／ [F421](../../assets/v6_retake_assets/iterations/I08c/03.png) ／ [F478](../../assets/v6_retake_assets/iterations/I08c/04.png) ／ [F505](../../assets/v6_retake_assets/iterations/I08c/05.png) ／ [F597](../../assets/v6_retake_assets/iterations/I08c/06.png) ／ [F689](../../assets/v6_retake_assets/iterations/I08c/07.png) ／ [F705](../../assets/v6_retake_assets/iterations/I08c/08.png) ／ [F718](../../assets/v6_retake_assets/iterations/I08c/09.png) ／ [F725](../../assets/v6_retake_assets/iterations/I08c/10.png) ／ [F730](../../assets/v6_retake_assets/iterations/I08c/11.png) ／ [F736](../../assets/v6_retake_assets/iterations/I08c/12.png) ／ [F747](../../assets/v6_retake_assets/iterations/I08c/13.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08c/metrics.json)

[独立審査](I08c.md)　直下への進入が52.4m/sとなり、蒸気が来る前に火球が見える。3回目の差し戻しで直下への移動を廃止し、軸外の蒸気へつなぐ。

## I01d　足の実表面と穂首のしなり　FAIL

一本の回転をやめ、F536〜543の57時点で脚へ接触した節を順に曲げた。根のずれ0.000015mm、残存交差0。主穂身が画面高の36.14%になった。

nanolize　motion、compose、proofs.ringdown と再投影。軸を五節に分けて接触で解く。

[F383](../../assets/v6_retake_assets/iterations/I01d/01.png) ／ [F451](../../assets/v6_retake_assets/iterations/I01d/02.png) ／ [F538](../../assets/v6_retake_assets/iterations/I01d/03.png) ／ [F539](../../assets/v6_retake_assets/iterations/I01d/04.png) ／ [F540](../../assets/v6_retake_assets/iterations/I01d/05.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01d/06.png) ／ [F542](../../assets/v6_retake_assets/iterations/I01d/07.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I01d/metrics.json)

[独立審査](I01d.md)　曲げが露光の隙間で完了し、F542は画面外。根を引きずらず穂首を遅らせ、倒した先まで映る方向を探す。

## I02b　肌と縁の反射を切り分ける　FAIL

足首の輝度中央値を7.6から18.9へ回復し、F600の白く光る腕の色をRGB 193/164/146から187/131/96まで戻した。

nanolize　real、people、light、craft。毛の材質を肌と別に測定。

[F541](../../assets/v6_retake_assets/iterations/I02b/01.png) ／ [F600](../../assets/v6_retake_assets/iterations/I02b/02.png) ／ [F612](../../assets/v6_retake_assets/iterations/I02b/03.png) ／ [F624](../../assets/v6_retake_assets/iterations/I02b/04.png) ／ [F639](../../assets/v6_retake_assets/iterations/I02b/05.png) ／ [F649](../../assets/v6_retake_assets/iterations/I02b/06.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02b/07.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I02b/metrics.json)

[独立審査](I02b.md)　肘に毛皮のような色が残り、足首は縦筋、背には硬い段が見える。肌の領域と部位ごとの毛流れを分け直す。

## I05e　滑尺と透明な遊標の組み立て　FAIL

一体だった計算尺を窓や端金など27部品に分解し、A〜Dの604本の目盛りを尺面に配置。部品351組、机上28組の交差ゼロ。

nanolize　fitout、real、proof。原寸の透明面と組立後の部品を検査。

[F120](../../assets/v6_retake_assets/iterations/I05e/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I05e/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I05e/03.png) ／ [F120　bench](../../assets/v6_retake_assets/iterations/I05e/04.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I05e/metrics.json)

[独立審査](I05e.md)　製図コンパスの奥脚が天板から5.40mm浮く。各道具で底面と重心を検証し、支持できる向きに直す。

## I06d　緑の外壁と乳白の裏打ち　FAIL

厚みのある二層ガラスに変更。真鍮の支柱に回り込む橙を遮り、月光で肩と髪に薄い青を入れた。

nanolize　light、real、lensfilm。遮光とガラス内部の減衰を別々に評価。

[F110](../../assets/v6_retake_assets/iterations/I06d/01.png) ／ [F120](../../assets/v6_retake_assets/iterations/I06d/02.png) ／ [F130](../../assets/v6_retake_assets/iterations/I06d/03.png) ／ [F190](../../assets/v6_retake_assets/iterations/I06d/04.png) ／ [F230](../../assets/v6_retake_assets/iterations/I06d/05.png) ／ [F270](../../assets/v6_retake_assets/iterations/I06d/06.png) ／ [F290](../../assets/v6_retake_assets/iterations/I06d/07.png) ／ [F307](../../assets/v6_retake_assets/iterations/I06d/08.png) ／ [F325](../../assets/v6_retake_assets/iterations/I06d/09.png) ／ [F350](../../assets/v6_retake_assets/iterations/I06d/10.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I06d/metrics.json)

[独立審査](I06d.md)　ランプ下縁に黒い欠け、口金に緑が混在し、笠が均一な黄緑になる。電球の重なりを取り除き部材ごとに面を割り当てる。

## I09c　旗の脇の崩れと上腕のたるみ　FAIL

土手の頂点を竿の左へ移動。凝集体を26万6,615個に増やし、上腕の5,873頂点を緩めた。着陸船に2,955面の合わせ目を追加。

nanolize　density、real、craft、light と実カメラへの再投影。上腕の布を動かし、着陸船の外被に折り返しを作る。

[F75](../../assets/v6_retake_assets/iterations/I09c/01.png) ／ [F94](../../assets/v6_retake_assets/iterations/I09c/02.png) ／ [F104](../../assets/v6_retake_assets/iterations/I09c/03.png) ／ [F128](../../assets/v6_retake_assets/iterations/I09c/04.png) ／ [F183](../../assets/v6_retake_assets/iterations/I09c/05.png) ／ [F292](../../assets/v6_retake_assets/iterations/I09c/06.png) ／ [F329](../../assets/v6_retake_assets/iterations/I09c/07.png) ／ [F360](../../assets/v6_retake_assets/iterations/I09c/08.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I09c/metrics.json)

[独立審査](I09c.md)　溝を深くした結果、手前の縁でさらに隠れた。3回目の差し戻しで靴型の押し直しと視線の遮蔽計算へ変更。布の直線状の谷と暗いハッチ側面も残る。

## I03　掌の向きと柄への追従　FAIL

握りを基準に柄を受ける向きを変更。158時点の柄と手の交差は0、保持中のずれは最大0.0043mm。

nanolize　people、motion、proofs。陸上競技の実写と親指側・穂先側からの観察を照合。

[F600](../../assets/v6_retake_assets/iterations/I03/01.png) ／ [F612](../../assets/v6_retake_assets/iterations/I03/02.png) ／ [F624](../../assets/v6_retake_assets/iterations/I03/03.png) ／ [F639](../../assets/v6_retake_assets/iterations/I03/04.png) ／ [F649](../../assets/v6_retake_assets/iterations/I03/05.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03/06.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03/07.png) ／ [F639 穂先側](../../assets/v6_retake_assets/iterations/I03/08.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03/09.png) ／ [F685 穂先側](../../assets/v6_retake_assets/iterations/I03/10.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03/metrics.json)

[独立審査](I03.md)　F639の手首が反り上端の余白が9px。F685に掌が外へ戻る。肘からの逆運動学と親指の腹の接触で直す。

## I12　惑星の縁と月の散乱　FAIL

火星の近くの地表から光を積分し、白い縁の余分な光だけを減らした。銀縁、月の海と星野を保つ。

nanolize　lensfilm.gauss、soft_limit、compare。カメラの投影と球の接線から各画素の深さを計算。

[S1 F198](../../assets/v6_retake_assets/iterations/I12/01.png) ／ [S1 F215](../../assets/v6_retake_assets/iterations/I12/02.png) ／ [S1 F299](../../assets/v6_retake_assets/iterations/I12/03.png) ／ [S1 F345](../../assets/v6_retake_assets/iterations/I12/04.png) ／ [S1 F360](../../assets/v6_retake_assets/iterations/I12/05.png) ／ [S2 F1](../../assets/v6_retake_assets/iterations/I12/06.png) ／ [S2 F36](../../assets/v6_retake_assets/iterations/I12/07.png) ／ [S3 F106](../../assets/v6_retake_assets/iterations/I12/08.png) ／ [S3 F126](../../assets/v6_retake_assets/iterations/I12/09.png) ／ [S3 F175](../../assets/v6_retake_assets/iterations/I12/10.png) ／ [S3 F213](../../assets/v6_retake_assets/iterations/I12/11.png) ／ [S3 F260](../../assets/v6_retake_assets/iterations/I12/12.png) ／ [S3 F300](../../assets/v6_retake_assets/iterations/I12/13.png) ／ [S4 F1](../../assets/v6_retake_assets/iterations/I12/14.png) ／ [S4 F120](../../assets/v6_retake_assets/iterations/I12/15.png) ／ [S7 F356](../../assets/v6_retake_assets/iterations/I12/16.png) ／ [S7 F394](../../assets/v6_retake_assets/iterations/I12/17.png) ／ [S7 F453](../../assets/v6_retake_assets/iterations/I12/18.png) ／ [S7 F483](../../assets/v6_retake_assets/iterations/I12/19.png) ／ [S7 F524](../../assets/v6_retake_assets/iterations/I12/20.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I12/metrics.json)

[独立審査](I12.md)　S3で雲が月の縁で途切れ、低い雲が一列に連なる。S2・7で火星が見える間に補正が弱まる。三次元の雲の密度と光路を使う。

## I04　肩越しへの移動と肘の先行　FAIL

寄り始めから離手を1.30秒に圧縮。速度のピークは肩F685.875、肘F686.125、柄F688。肘の最大先行距離を165mmから209mmへ。

nanolize　motion、proofs、camlike。肩・肘・柄の速度を1/8コマで追跡し、画角と照合。

[F639](../../assets/v6_retake_assets/iterations/I04/01.png) ／ [F649](../../assets/v6_retake_assets/iterations/I04/02.png) ／ [F654](../../assets/v6_retake_assets/iterations/I04/03.png) ／ [F655](../../assets/v6_retake_assets/iterations/I04/04.png) ／ [F656](../../assets/v6_retake_assets/iterations/I04/05.png) ／ [F664](../../assets/v6_retake_assets/iterations/I04/06.png) ／ [F670](../../assets/v6_retake_assets/iterations/I04/07.png) ／ [F677](../../assets/v6_retake_assets/iterations/I04/08.png) ／ [F680](../../assets/v6_retake_assets/iterations/I04/09.png) ／ [F683](../../assets/v6_retake_assets/iterations/I04/10.png) ／ [F684](../../assets/v6_retake_assets/iterations/I04/11.png) ／ [F685](../../assets/v6_retake_assets/iterations/I04/12.png) ／ [F686](../../assets/v6_retake_assets/iterations/I04/13.png) ／ [F687](../../assets/v6_retake_assets/iterations/I04/14.png) ／ [F688](../../assets/v6_retake_assets/iterations/I04/15.png) ／ [F689](../../assets/v6_retake_assets/iterations/I04/16.png) ／ [F690](../../assets/v6_retake_assets/iterations/I04/17.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I04/metrics.json)

[独立審査](I04.md)　柄が一度減速し直後に急伸。前脚を早めに支え、手首を遅らせる。画面上で肩越しと読める時間を1秒以上に。

## I08d　塔の脇から上を追うカメラと冷却水の蒸気　FAIL

直下へ向かう軌道を廃止し、塔頂付近から軸外45.31mを確保。後半の最高速度は52.42→5.83m/s。塔と噴口が同時に見え、炎の吸収と発光を分離した。

nanolize　camera、proofs、density、light。全キーから投影を復元し、白熱・吸収・前景を別撮りで検証。

[F111](../../assets/v6_retake_assets/iterations/I08d/01.png) ／ [F134](../../assets/v6_retake_assets/iterations/I08d/02.png) ／ [F212](../../assets/v6_retake_assets/iterations/I08d/03.png) ／ [F355](../../assets/v6_retake_assets/iterations/I08d/04.png) ／ [F405](../../assets/v6_retake_assets/iterations/I08d/05.png) ／ [F421](../../assets/v6_retake_assets/iterations/I08d/06.png) ／ [F478](../../assets/v6_retake_assets/iterations/I08d/07.png) ／ [F505](../../assets/v6_retake_assets/iterations/I08d/08.png) ／ [F597](../../assets/v6_retake_assets/iterations/I08d/09.png) ／ [F656](../../assets/v6_retake_assets/iterations/I08d/10.png) ／ [F689](../../assets/v6_retake_assets/iterations/I08d/11.png) ／ [F705](../../assets/v6_retake_assets/iterations/I08d/12.png) ／ [F718](../../assets/v6_retake_assets/iterations/I08d/13.png) ／ [F725](../../assets/v6_retake_assets/iterations/I08d/14.png) ／ [F730](../../assets/v6_retake_assets/iterations/I08d/15.png) ／ [F736](../../assets/v6_retake_assets/iterations/I08d/16.png) ／ [F740](../../assets/v6_retake_assets/iterations/I08d/17.png) ／ [F747](../../assets/v6_retake_assets/iterations/I08d/18.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08d/metrics.json)

[独立審査](I08d.md)　F722の右に戻った青空がF725で白熱。3コマで飛び出す火を煙の密度につなぎ、重なる2粒の火の粉を分ける。

## I12b　立体雲の光路と月の散乱　FAIL

月前の雲を新旧の密度差で処理し、月の球の内外に散乱光をつないだ。原雲の透過率は撮影時の測定に対し最大差0.000318。

nanolize　lensfilm.gauss / soft_limit / compare。5層のOpenVDBを実カメラで再積分し、透過光と銀縁の光路を分ける。

[S1 F198](../../assets/v6_retake_assets/iterations/I12b/01.png) ／ [S1 F215](../../assets/v6_retake_assets/iterations/I12b/02.png) ／ [S1 F299](../../assets/v6_retake_assets/iterations/I12b/03.png) ／ [S1 F345](../../assets/v6_retake_assets/iterations/I12b/04.png) ／ [S1 F360](../../assets/v6_retake_assets/iterations/I12b/05.png) ／ [S2 F1](../../assets/v6_retake_assets/iterations/I12b/06.png) ／ [S2 F36](../../assets/v6_retake_assets/iterations/I12b/07.png) ／ [S3 F106](../../assets/v6_retake_assets/iterations/I12b/08.png) ／ [S3 F126](../../assets/v6_retake_assets/iterations/I12b/09.png) ／ [S3 F175](../../assets/v6_retake_assets/iterations/I12b/10.png) ／ [S3 F213](../../assets/v6_retake_assets/iterations/I12b/11.png) ／ [S3 F260](../../assets/v6_retake_assets/iterations/I12b/12.png) ／ [S3 F300](../../assets/v6_retake_assets/iterations/I12b/13.png) ／ [S4 F1](../../assets/v6_retake_assets/iterations/I12b/14.png) ／ [S4 F120](../../assets/v6_retake_assets/iterations/I12b/15.png) ／ [S7 F356](../../assets/v6_retake_assets/iterations/I12b/16.png) ／ [S7 F394](../../assets/v6_retake_assets/iterations/I12b/17.png) ／ [S7 F453](../../assets/v6_retake_assets/iterations/I12b/18.png) ／ [S7 F483](../../assets/v6_retake_assets/iterations/I12b/19.png) ／ [S7 F524](../../assets/v6_retake_assets/iterations/I12b/20.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I12b/metrics.json)

[独立審査](I12b.md)　S2の拡縮中とS7の暗転に火星の帯が戻る。S3のとがった雲、低い二重縁、S4の窓枠への光漏れを直す。

## I01e　踏みつけと穂首のしなり　FAIL

穂が倒れる軌道を延長。F542はシャッター内で動き、F543〜545にも地面の上に残る。側面で足との前後関係を検査した。

nanolize　motion・mass・camera。茎を分節し、接地時刻と変形、側面の像と被写界深度を同時に点検。

[F383](../../assets/v6_retake_assets/iterations/I01e/01.png) ／ [F451](../../assets/v6_retake_assets/iterations/I01e/02.png) ／ [F538](../../assets/v6_retake_assets/iterations/I01e/03.png) ／ [F539](../../assets/v6_retake_assets/iterations/I01e/04.png) ／ [F540](../../assets/v6_retake_assets/iterations/I01e/05.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01e/06.png) ／ [F542](../../assets/v6_retake_assets/iterations/I01e/07.png) ／ [F543](../../assets/v6_retake_assets/iterations/I01e/08.png) ／ [F544](../../assets/v6_retake_assets/iterations/I01e/09.png) ／ [F545](../../assets/v6_retake_assets/iterations/I01e/10.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I01e/metrics.json)

[独立審査](I01e.md)　裸地の上で明るい穂が止まり、F543の穂軸先は地上80.3mm。支持面を複数箇所で求め、衝突後の反動と接触影を加える。

## I05f　製図コンパスの三点支持と重心　FAIL

コンパスを3.626°傾けて奥脚を机につけ、等密度重心の投影は支持多角形の内側13.21mmへ。8群28組の交差なし。

nanolize　mass・real・stress。文具の頂点、机面と重心の投影から支持範囲を計測。

[F120](../../assets/v6_retake_assets/iterations/I05f/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I05f/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I05f/03.png) ／ [F120　gauge](../../assets/v6_retake_assets/iterations/I05f/04.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I05f/metrics.json)

[独立審査](I05f.md)　個々の部品に分けるとマグの取っ手は胴から1.2mm以上離れ、小さな三角定規が浮く。部品ごとに接合と支持面を再検査する。

## I06e　二重の電球とガラスの下縁　FAIL

旧電球の5,513面を除き口金とねじを組み直した。笠を深緑に戻し、下端の黒い斑点列を消した。

nanolize　light・real・wet。ガラスの厚みと表裏を交差光線で測り、内壁とフィラメントの反射を別撮影。

[F110](../../assets/v6_retake_assets/iterations/I06e/01.png) ／ [F120](../../assets/v6_retake_assets/iterations/I06e/02.png) ／ [F130](../../assets/v6_retake_assets/iterations/I06e/03.png) ／ [F190](../../assets/v6_retake_assets/iterations/I06e/04.png) ／ [F230](../../assets/v6_retake_assets/iterations/I06e/05.png) ／ [F270](../../assets/v6_retake_assets/iterations/I06e/06.png) ／ [F290](../../assets/v6_retake_assets/iterations/I06e/07.png) ／ [F307](../../assets/v6_retake_assets/iterations/I06e/08.png) ／ [F325](../../assets/v6_retake_assets/iterations/I06e/09.png) ／ [F350](../../assets/v6_retake_assets/iterations/I06e/10.png) ／ [F120　lamp](../../assets/v6_retake_assets/iterations/I06e/11.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I06e/metrics.json)

[独立審査](I06e.md)　引き鎖の上端が受け金具に届かず、直上内壁まで71.246mm空く。内壁の黒点も確認。

## I12c　火星の縮小と暗転、雲の風下と窓の反射　FAIL

暗転に合わせ日向を相対測光。S7 F552の白帯の段差は約22から7に縮小。S3の3本の尖峰と低い雲の二重縁を解消した。

nanolize　lensfilm・camera・density。火星の166姿勢から外周を再投影し5層の透過率を測定。3案の雲を比較。

[S1 F198](../../assets/v6_retake_assets/iterations/I12c/01.png) ／ [S1 F215](../../assets/v6_retake_assets/iterations/I12c/02.png) ／ [S1 F299](../../assets/v6_retake_assets/iterations/I12c/03.png) ／ [S1 F345](../../assets/v6_retake_assets/iterations/I12c/04.png) ／ [S1 F360](../../assets/v6_retake_assets/iterations/I12c/05.png) ／ [S2 F1](../../assets/v6_retake_assets/iterations/I12c/06.png) ／ [S2 F36](../../assets/v6_retake_assets/iterations/I12c/07.png) ／ [S3 F106](../../assets/v6_retake_assets/iterations/I12c/08.png) ／ [S3 F126](../../assets/v6_retake_assets/iterations/I12c/09.png) ／ [S3 F175](../../assets/v6_retake_assets/iterations/I12c/10.png) ／ [S3 F213](../../assets/v6_retake_assets/iterations/I12c/11.png) ／ [S3 F260](../../assets/v6_retake_assets/iterations/I12c/12.png) ／ [S3 F300](../../assets/v6_retake_assets/iterations/I12c/13.png) ／ [S4 F1](../../assets/v6_retake_assets/iterations/I12c/14.png) ／ [S4 F120](../../assets/v6_retake_assets/iterations/I12c/15.png) ／ [S7 F356](../../assets/v6_retake_assets/iterations/I12c/16.png) ／ [S7 F394](../../assets/v6_retake_assets/iterations/I12c/17.png) ／ [S7 F453](../../assets/v6_retake_assets/iterations/I12c/18.png) ／ [S7 F483](../../assets/v6_retake_assets/iterations/I12c/19.png) ／ [S7 F524](../../assets/v6_retake_assets/iterations/I12c/20.png) ／ [S2 F76](../../assets/v6_retake_assets/iterations/I12c/21.png) ／ [S2 F96](../../assets/v6_retake_assets/iterations/I12c/22.png) ／ [S2 F108](../../assets/v6_retake_assets/iterations/I12c/23.png) ／ [S2 F124](../../assets/v6_retake_assets/iterations/I12c/24.png) ／ [S2 F154](../../assets/v6_retake_assets/iterations/I12c/25.png) ／ [S4 F74](../../assets/v6_retake_assets/iterations/I12c/26.png) ／ [S4 F220](../../assets/v6_retake_assets/iterations/I12c/27.png) ／ [S4 F240](../../assets/v6_retake_assets/iterations/I12c/28.png) ／ [S7 F541](../../assets/v6_retake_assets/iterations/I12c/29.png) ／ [S7 F557](../../assets/v6_retake_assets/iterations/I12c/30.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I12c/metrics.json)

[独立審査](I12c.md)　実寸の柱箱だけでは、窓枠の際に旧雲が数px残り、棚先が消える。実メッシュを透視投影して前景の被覆率を計算する。

## I07　顎の支持、製図の支点と袖の折り返し　FAIL

前腕の支点と視線を連動させ、393標本の芯と紙の間を0.032〜0.037mmに保つ。折り返しを前腕の変形に追従させた。

nanolize　motion・people・mass。原板と1,244姿勢を照合、手元は最小1/32コマで面間距離を点検。

[F110](../../assets/v6_retake_assets/iterations/I07/01.png) ／ [F120](../../assets/v6_retake_assets/iterations/I07/02.png) ／ [F130](../../assets/v6_retake_assets/iterations/I07/03.png) ／ [F190](../../assets/v6_retake_assets/iterations/I07/04.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07/05.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07/06.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07/07.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07/08.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07/09.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07/10.png) ／ [F120　jaw](../../assets/v6_retake_assets/iterations/I07/11.png) ／ [F325　side](../../assets/v6_retake_assets/iterations/I07/12.png) ／ [F270　cuff](../../assets/v6_retake_assets/iterations/I07/13.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07/14.png) ／ [F270　scribe](../../assets/v6_retake_assets/iterations/I07/15.png) ／ [F290　scribe](../../assets/v6_retake_assets/iterations/I07/16.png) ／ [F307　scribe](../../assets/v6_retake_assets/iterations/I07/17.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07/metrics.json)

[独立審査](I07.md)　袖に均一な輪が残る。顎を指腹で支え、離紙時に握りを緩め、芯が64mm跳ね上がる動きを直す。

## I11　金バイザー、AURORAとタンクの反射　FAIL

金面に機内の計器を映したまま、塗膜を寒色寄りに改め銀箔の反射を細かな皺に分散。入口を含む19枚でカメラと姿勢を照合。

nanolize　craft.vary・real・light。窓の透過と反射を二層に分け、塗装、金属部品、断熱箔の材質を分離。

[F1](../../assets/v6_retake_assets/iterations/I11/01.png) ／ [F18](../../assets/v6_retake_assets/iterations/I11/02.png) ／ [F47](../../assets/v6_retake_assets/iterations/I11/03.png) ／ [F62](../../assets/v6_retake_assets/iterations/I11/04.png) ／ [F76](../../assets/v6_retake_assets/iterations/I11/05.png) ／ [F95](../../assets/v6_retake_assets/iterations/I11/06.png) ／ [F115](../../assets/v6_retake_assets/iterations/I11/07.png) ／ [F116](../../assets/v6_retake_assets/iterations/I11/08.png) ／ [F156](../../assets/v6_retake_assets/iterations/I11/09.png) ／ [F179](../../assets/v6_retake_assets/iterations/I11/10.png) ／ [F184](../../assets/v6_retake_assets/iterations/I11/11.png) ／ [F204](../../assets/v6_retake_assets/iterations/I11/12.png) ／ [F232](../../assets/v6_retake_assets/iterations/I11/13.png) ／ [F265](../../assets/v6_retake_assets/iterations/I11/14.png) ／ [F304](../../assets/v6_retake_assets/iterations/I11/15.png) ／ [F336](../../assets/v6_retake_assets/iterations/I11/16.png) ／ [F432](../../assets/v6_retake_assets/iterations/I11/17.png) ／ [F555](../../assets/v6_retake_assets/iterations/I11/18.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I11/metrics.json)

[独立審査](I11.md)　右の窓が開口に見え、枠は箔のように波打つ。船名の明暗差が100→62に落ちる。枠の法線、印字、金帯の陰影を修正。

## I09d　面圧による靴跡と旗元の砂、宇宙服の袖と着陸船　FAIL

旧足跡を取り除き、踏み込みと土の移動で靴底の形を復元。溝の遮蔽は約69%から42%に。袖端を連続面にし、着陸船の開口と蝶番を合わせた。

nanolize　powder・real・proofs。地形の上に押型を再計算し、4,550本の視線で溝を測る。粒の弾道は1.62m/s²。

[F75](../../assets/v6_retake_assets/iterations/I09d/01.png) ／ [F94](../../assets/v6_retake_assets/iterations/I09d/02.png) ／ [F99](../../assets/v6_retake_assets/iterations/I09d/03.png) ／ [F104](../../assets/v6_retake_assets/iterations/I09d/04.png) ／ [F114](../../assets/v6_retake_assets/iterations/I09d/05.png) ／ [F128](../../assets/v6_retake_assets/iterations/I09d/06.png) ／ [F183](../../assets/v6_retake_assets/iterations/I09d/07.png) ／ [F292](../../assets/v6_retake_assets/iterations/I09d/08.png) ／ [F329](../../assets/v6_retake_assets/iterations/I09d/09.png) ／ [F360](../../assets/v6_retake_assets/iterations/I09d/10.png) ／ [F104　nodust](../../assets/v6_retake_assets/iterations/I09d/11.png) ／ [F114　nodust](../../assets/v6_retake_assets/iterations/I09d/12.png) ／ [F128　nodust](../../assets/v6_retake_assets/iterations/I09d/13.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I09d/metrics.json)

[独立審査](I09d.md)　靴跡の底だけを圧密し、旗の影から砂山を手前へ移す。内肘の動きに合わせ圧縮皺をつくる。

## I12d　棚板・窓枠・室内灯の前景を実投影　FAIL

旧来の窓枠の箱を廃止し、58物体の実頂点から画素ごとに透過率を計算。棚先の340画素が回復。

nanolize　camera・density・lensfilm。実測した120万三角形を16点のサブ画素で投影し、249枚の被覆率を検算。

[S4 F74](../../assets/v6_retake_assets/iterations/I12d/01.png) ／ [S4 F120](../../assets/v6_retake_assets/iterations/I12d/02.png) ／ [S4 F220](../../assets/v6_retake_assets/iterations/I12d/03.png) ／ [S4 F240](../../assets/v6_retake_assets/iterations/I12d/04.png) ／ [S3 F126](../../assets/v6_retake_assets/iterations/I12d/05.png) ／ [S3 F175](../../assets/v6_retake_assets/iterations/I12d/06.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I12d/metrics.json)

[独立審査](I12d.md)　F74と220に旧雲の明線が1画素残る。部分被覆画素の背景を分離し、月の明暗差を局所的な薄雲の散乱で和らげる。

## I08e　煙の遮蔽と火の粉の露光軌道　FAIL

F705にノズルが残り、F725の突発的な白熱をなくした。F740に露光中に重なる粒の発生位置を変え、画面上の間隔が−5.08pxから13.93pxになった。

nanolize　density・light・proofs。前景の発光だけを切った対照、右37%の赤・白熱・青の占有率を測定。

[F705](../../assets/v6_retake_assets/iterations/I08e/01.png) ／ [F711](../../assets/v6_retake_assets/iterations/I08e/02.png) ／ [F714](../../assets/v6_retake_assets/iterations/I08e/03.png) ／ [F718](../../assets/v6_retake_assets/iterations/I08e/04.png) ／ [F722](../../assets/v6_retake_assets/iterations/I08e/05.png) ／ [F725](../../assets/v6_retake_assets/iterations/I08e/06.png) ／ [F730](../../assets/v6_retake_assets/iterations/I08e/07.png) ／ [F736](../../assets/v6_retake_assets/iterations/I08e/08.png) ／ [F740](../../assets/v6_retake_assets/iterations/I08e/09.png) ／ [F747](../../assets/v6_retake_assets/iterations/I08e/10.png) ／ [F725 発光なし → あり](../../assets/v6_retake_assets/iterations/I08e/11.png) ／ [F730 発光なし → あり](../../assets/v6_retake_assets/iterations/I08e/12.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08e/metrics.json)

[独立審査](I08e.md)　F724〜726、右中央の黒い煙の出現が2コマに集中しF725に網目が出る。煤と水蒸気の散乱を組み直し、サンプル、体積刻み、OIDNを別撮りで比較。

## I12e　窓越しの旧雲と、月を横切る薄雲の光　FAIL

F74の窓際の輝度56→37。F220で82→54。S3 F126、175の薄雲に隠れた月の境界を和らげた。

nanolize　lensfilm と density。半透明画素の旧空を分離し、VDB から積分した薄雲の散乱光を月の縁に戻す。

[S1 F198](../../assets/v6_retake_assets/iterations/I12e/01.png) ／ [S1 F215](../../assets/v6_retake_assets/iterations/I12e/02.png) ／ [S1 F299](../../assets/v6_retake_assets/iterations/I12e/03.png) ／ [S1 F345](../../assets/v6_retake_assets/iterations/I12e/04.png) ／ [S1 F360](../../assets/v6_retake_assets/iterations/I12e/05.png) ／ [S2 F1](../../assets/v6_retake_assets/iterations/I12e/06.png) ／ [S2 F36](../../assets/v6_retake_assets/iterations/I12e/07.png) ／ [S3 F106](../../assets/v6_retake_assets/iterations/I12e/08.png) ／ [S3 F126](../../assets/v6_retake_assets/iterations/I12e/09.png) ／ [S3 F175](../../assets/v6_retake_assets/iterations/I12e/10.png) ／ [S3 F213](../../assets/v6_retake_assets/iterations/I12e/11.png) ／ [S3 F260](../../assets/v6_retake_assets/iterations/I12e/12.png) ／ [S3 F300](../../assets/v6_retake_assets/iterations/I12e/13.png) ／ [S4 F1](../../assets/v6_retake_assets/iterations/I12e/14.png) ／ [S4 F120](../../assets/v6_retake_assets/iterations/I12e/15.png) ／ [S7 F356](../../assets/v6_retake_assets/iterations/I12e/16.png) ／ [S7 F394](../../assets/v6_retake_assets/iterations/I12e/17.png) ／ [S7 F453](../../assets/v6_retake_assets/iterations/I12e/18.png) ／ [S7 F483](../../assets/v6_retake_assets/iterations/I12e/19.png) ／ [S7 F524](../../assets/v6_retake_assets/iterations/I12e/20.png) ／ [S2 F76](../../assets/v6_retake_assets/iterations/I12e/21.png) ／ [S2 F96](../../assets/v6_retake_assets/iterations/I12e/22.png) ／ [S2 F108](../../assets/v6_retake_assets/iterations/I12e/23.png) ／ [S2 F124](../../assets/v6_retake_assets/iterations/I12e/24.png) ／ [S2 F154](../../assets/v6_retake_assets/iterations/I12e/25.png) ／ [S4 F74](../../assets/v6_retake_assets/iterations/I12e/26.png) ／ [S4 F220](../../assets/v6_retake_assets/iterations/I12e/27.png) ／ [S4 F240](../../assets/v6_retake_assets/iterations/I12e/28.png) ／ [S7 F541](../../assets/v6_retake_assets/iterations/I12e/29.png) ／ [S7 F557](../../assets/v6_retake_assets/iterations/I12e/30.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I12e/metrics.json)

[独立審査](I12e.md)　F120 の窓枠 x369、y159〜162 に旧雲の光が残る。原板のぼけを含む透過率に改める。

## I12f　原板のぼけを含む窓の透過率　FAIL

S4 F120 x369の旧雲の明線が70→46に低下。前後のF118〜122でも同じ光が消えた。

nanolize　lensfilm の線形光とproofsの対照試験。開口率へ撮影時の復元フィルターを畳み込み、画面の内側へ回った光を分離。

[S1 F198](../../assets/v6_retake_assets/iterations/I12f/01.png) ／ [S1 F215](../../assets/v6_retake_assets/iterations/I12f/02.png) ／ [S1 F299](../../assets/v6_retake_assets/iterations/I12f/03.png) ／ [S1 F345](../../assets/v6_retake_assets/iterations/I12f/04.png) ／ [S1 F360](../../assets/v6_retake_assets/iterations/I12f/05.png) ／ [S2 F1](../../assets/v6_retake_assets/iterations/I12f/06.png) ／ [S2 F36](../../assets/v6_retake_assets/iterations/I12f/07.png) ／ [S3 F106](../../assets/v6_retake_assets/iterations/I12f/08.png) ／ [S3 F126](../../assets/v6_retake_assets/iterations/I12f/09.png) ／ [S3 F175](../../assets/v6_retake_assets/iterations/I12f/10.png) ／ [S3 F213](../../assets/v6_retake_assets/iterations/I12f/11.png) ／ [S3 F260](../../assets/v6_retake_assets/iterations/I12f/12.png) ／ [S3 F300](../../assets/v6_retake_assets/iterations/I12f/13.png) ／ [S4 F1](../../assets/v6_retake_assets/iterations/I12f/14.png) ／ [S4 F120](../../assets/v6_retake_assets/iterations/I12f/15.png) ／ [S7 F356](../../assets/v6_retake_assets/iterations/I12f/16.png) ／ [S7 F394](../../assets/v6_retake_assets/iterations/I12f/17.png) ／ [S7 F453](../../assets/v6_retake_assets/iterations/I12f/18.png) ／ [S7 F483](../../assets/v6_retake_assets/iterations/I12f/19.png) ／ [S7 F524](../../assets/v6_retake_assets/iterations/I12f/20.png) ／ [S2 F76](../../assets/v6_retake_assets/iterations/I12f/21.png) ／ [S2 F96](../../assets/v6_retake_assets/iterations/I12f/22.png) ／ [S2 F108](../../assets/v6_retake_assets/iterations/I12f/23.png) ／ [S2 F124](../../assets/v6_retake_assets/iterations/I12f/24.png) ／ [S2 F154](../../assets/v6_retake_assets/iterations/I12f/25.png) ／ [S4 F74](../../assets/v6_retake_assets/iterations/I12f/26.png) ／ [S4 F220](../../assets/v6_retake_assets/iterations/I12f/27.png) ／ [S4 F240](../../assets/v6_retake_assets/iterations/I12f/28.png) ／ [S7 F541](../../assets/v6_retake_assets/iterations/I12f/29.png) ／ [S7 F557](../../assets/v6_retake_assets/iterations/I12f/30.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I12f/metrics.json)

[独立審査](I12f.md)　棚先の反射が幅1画素分太くなった。F114〜116で最大81→85→107の変化が145→90→139になり、手前の光を保存する計算が必要。

## I05g　焼き物の取っ手と製図用具の重なり　FAIL

取っ手と器の1.2mmの隙間を接合。上の三角定規と下の面の最小間隔が0.00081mm、支持域内の重心余裕3.77mm。製図コンパスの軸も接続。

nanolize　craft・contact・proofs。取っ手を釉薬のつながる閉じた一体形状にし、道具の支持面から高さと傾きを解く。

[F120](../../assets/v6_retake_assets/iterations/I05g/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I05g/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I05g/03.png) ／ [F120　handle](../../assets/v6_retake_assets/iterations/I05g/04.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I05g/metrics.json)

[独立審査](I05g.md)　方位磁針に二本の針があり、真鍮の棒と軸が風防を貫通。針を一本にし、筐体、盤、軸、風防の断面を組み直す。

## I06f　ランプの引き鎖に荷重を受ける座金を追加　FAIL

鎖の上端に残った約71mmの空間に受けを設け、真鍮と鎖を接合。鎖から電球までの最小間隔は19.30mmを確保。

nanolize　real・light・proofs。金具を組み、見上げの光、透過した電球、側面、軸の断面を照合。

[F110](../../assets/v6_retake_assets/iterations/I06f/01.png) ／ [F120](../../assets/v6_retake_assets/iterations/I06f/02.png) ／ [F130](../../assets/v6_retake_assets/iterations/I06f/03.png) ／ [F190](../../assets/v6_retake_assets/iterations/I06f/04.png) ／ [F230](../../assets/v6_retake_assets/iterations/I06f/05.png) ／ [F270](../../assets/v6_retake_assets/iterations/I06f/06.png) ／ [F290](../../assets/v6_retake_assets/iterations/I06f/07.png) ／ [F307](../../assets/v6_retake_assets/iterations/I06f/08.png) ／ [F325](../../assets/v6_retake_assets/iterations/I06f/09.png) ／ [F350](../../assets/v6_retake_assets/iterations/I06f/10.png) ／ [F120　lamp](../../assets/v6_retake_assets/iterations/I06f/11.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I06f/metrics.json)

[独立審査](I06f.md)　電球首とソケットが0.339mm離れ、導線が球内で終わっている。口金を合わせ、導線を端子へ通して乳白色の面の黒点を確認する。

## I07b　指の荷重、短い離紙と袖の折り返し　FAIL

顎の示指が0.5mm以内に接する面積2.83→33.86mm²、親指0→37.25mm²。離紙高64.54→8.59mm。紙へ投影した901点に筆跡を確認。

nanolize　motion・contact・cloth・proofs。実写と比較し、1,610時点の指の角度、接触面積、ペン先、布の変形を検査。

[F110](../../assets/v6_retake_assets/iterations/I07b/01.png) ／ [F120](../../assets/v6_retake_assets/iterations/I07b/02.png) ／ [F130](../../assets/v6_retake_assets/iterations/I07b/03.png) ／ [F190](../../assets/v6_retake_assets/iterations/I07b/04.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07b/05.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07b/06.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07b/07.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07b/08.png) ／ [F312](../../assets/v6_retake_assets/iterations/I07b/09.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07b/10.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07b/11.png) ／ [F120　jaw](../../assets/v6_retake_assets/iterations/I07b/12.png) ／ [F325　side](../../assets/v6_retake_assets/iterations/I07b/13.png) ／ [F307　cuff](../../assets/v6_retake_assets/iterations/I07b/14.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07b/15.png) ／ [F350　cuff](../../assets/v6_retake_assets/iterations/I07b/16.png) ／ [F290　trace](../../assets/v6_retake_assets/iterations/I07b/17.png) ／ [F307　trace](../../assets/v6_retake_assets/iterations/I07b/18.png) ／ [F325　trace](../../assets/v6_retake_assets/iterations/I07b/19.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07b/metrics.json)

[独立審査](I07b.md)　F307〜325で離紙時の薬指と小指が硬い。示指の爪・指腹、袖の縁、定規に預ける左手の重みを調整する。

## I12g　窓際の細い反射を守る色の分離　FAIL

棚先のF114〜116が原板の81、85、107と一致。F120は旧雲の明線を除いたまま。

nanolize　lensfilm、proofs、light。前景の色が急変する箇所で、新旧の背景の光量差に沿う成分だけを移す。

[S1 F198](../../assets/v6_retake_assets/iterations/I12g/01.png) ／ [S1 F215](../../assets/v6_retake_assets/iterations/I12g/02.png) ／ [S1 F299](../../assets/v6_retake_assets/iterations/I12g/03.png) ／ [S1 F345](../../assets/v6_retake_assets/iterations/I12g/04.png) ／ [S1 F360](../../assets/v6_retake_assets/iterations/I12g/05.png) ／ [S2 F1](../../assets/v6_retake_assets/iterations/I12g/06.png) ／ [S2 F36](../../assets/v6_retake_assets/iterations/I12g/07.png) ／ [S3 F106](../../assets/v6_retake_assets/iterations/I12g/08.png) ／ [S3 F126](../../assets/v6_retake_assets/iterations/I12g/09.png) ／ [S3 F175](../../assets/v6_retake_assets/iterations/I12g/10.png) ／ [S3 F213](../../assets/v6_retake_assets/iterations/I12g/11.png) ／ [S3 F260](../../assets/v6_retake_assets/iterations/I12g/12.png) ／ [S3 F300](../../assets/v6_retake_assets/iterations/I12g/13.png) ／ [S4 F1](../../assets/v6_retake_assets/iterations/I12g/14.png) ／ [S4 F120](../../assets/v6_retake_assets/iterations/I12g/15.png) ／ [S7 F356](../../assets/v6_retake_assets/iterations/I12g/16.png) ／ [S7 F394](../../assets/v6_retake_assets/iterations/I12g/17.png) ／ [S7 F453](../../assets/v6_retake_assets/iterations/I12g/18.png) ／ [S7 F483](../../assets/v6_retake_assets/iterations/I12g/19.png) ／ [S7 F524](../../assets/v6_retake_assets/iterations/I12g/20.png) ／ [S2 F76](../../assets/v6_retake_assets/iterations/I12g/21.png) ／ [S2 F96](../../assets/v6_retake_assets/iterations/I12g/22.png) ／ [S2 F108](../../assets/v6_retake_assets/iterations/I12g/23.png) ／ [S2 F124](../../assets/v6_retake_assets/iterations/I12g/24.png) ／ [S2 F154](../../assets/v6_retake_assets/iterations/I12g/25.png) ／ [S4 F74](../../assets/v6_retake_assets/iterations/I12g/26.png) ／ [S4 F220](../../assets/v6_retake_assets/iterations/I12g/27.png) ／ [S4 F240](../../assets/v6_retake_assets/iterations/I12g/28.png) ／ [S7 F541](../../assets/v6_retake_assets/iterations/I12g/29.png) ／ [S7 F557](../../assets/v6_retake_assets/iterations/I12g/30.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I12g/metrics.json)

[独立審査](I12g.md)　柱の外の暗点がF136、137で46、50と沈む。空が直接見える箇所は同一の光線で再計算し、手前の光だけ戻す。

## I11b　斜めの積層ガラスと船名の細い線　FAIL

F204の船名の明暗差62→100、細字20→45。右窓に縦の青い反射が現れ、F179の支柱の白いうねりを抑えた。

nanolize　craft・real・camlike。窓の三角面と入射角から別々の反射面を作り、枠の法線と箔の粗さを分離。

[F0](../../assets/v6_retake_assets/iterations/I11b/01.png) ／ [F1](../../assets/v6_retake_assets/iterations/I11b/02.png) ／ [F115](../../assets/v6_retake_assets/iterations/I11b/03.png) ／ [F116](../../assets/v6_retake_assets/iterations/I11b/04.png) ／ [F156](../../assets/v6_retake_assets/iterations/I11b/05.png) ／ [F179](../../assets/v6_retake_assets/iterations/I11b/06.png) ／ [F184](../../assets/v6_retake_assets/iterations/I11b/07.png) ／ [F204](../../assets/v6_retake_assets/iterations/I11b/08.png) ／ [F232](../../assets/v6_retake_assets/iterations/I11b/09.png) ／ [F265](../../assets/v6_retake_assets/iterations/I11b/10.png) ／ [F304](../../assets/v6_retake_assets/iterations/I11b/11.png) ／ [F336](../../assets/v6_retake_assets/iterations/I11b/12.png) ／ [F432](../../assets/v6_retake_assets/iterations/I11b/13.png) ／ [F555](../../assets/v6_retake_assets/iterations/I11b/14.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I11b/metrics.json)

[独立審査](I11b.md)　右窓の反射は残し、窓の上の白い塗装と締結具を枠の処理から除外する。

## I02c　肘の皮膚の陰影とマンモスの毛流れを分離　FAIL

前腕の白い筋が再発せず肘と一続きに見える。肩・背・足首それぞれの方向場で毛を作り直した。

nanolize　real・craft・light。690本の光線で肘に当たる表面を特定し、腕のスキニングと毛の向きから別の材質にした。

[F541](../../assets/v6_retake_assets/iterations/I02c/01.png) ／ [F600](../../assets/v6_retake_assets/iterations/I02c/02.png) ／ [F612](../../assets/v6_retake_assets/iterations/I02c/03.png) ／ [F624](../../assets/v6_retake_assets/iterations/I02c/04.png) ／ [F639](../../assets/v6_retake_assets/iterations/I02c/05.png) ／ [F649](../../assets/v6_retake_assets/iterations/I02c/06.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02c/07.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I02c/metrics.json)

[独立審査](I02c.md)　腕の補正が肩掛けにも広がった。肌と革の境を色から分離し直し、毛に出る黒帯と背の段は形状から作り直す。

## I03b　母指球と示指でシャフトを挟む握り　FAIL

親指と示指の対向を確保。掌の内向きと頭から拳までの余白が改善した。

nanolize　motion・contact・proofs。実写の上内向きの掌を基準に、骨の回転と柄までの面間距離を左右の視点と投影で確認。

[F600](../../assets/v6_retake_assets/iterations/I03b/01.png) ／ [F639](../../assets/v6_retake_assets/iterations/I03b/02.png) ／ [F649](../../assets/v6_retake_assets/iterations/I03b/03.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03b/04.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03b/05.png) ／ [F639 穂先側](../../assets/v6_retake_assets/iterations/I03b/06.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03b/07.png) ／ [F685 穂先側](../../assets/v6_retake_assets/iterations/I03b/08.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03b/metrics.json)

[独立審査](I03b.md)　F685で投影角は4.1度でも実空間の肘・手首・把持点の角度が58.6度。手根の段と爪を整え、投げを連動させて再確認する。

## I12h　窓枠の逆光と柱際の揺らぎを切り分ける　PASS

柱際に一瞬出ていた暗点がF136、137で輝度46、50から59、60へ。光点や棚の細線を残し、柱ににじんだ雲の明るさも除いた。

nanolize の light・comp・proofs。透過率と遮蔽物を実形状から求め、前景と空の輝度差を再投影した。249コマの縁を時系列でも検査。

[S1 F198](../../assets/v6_retake_assets/iterations/I12h/01.png) ／ [S1 F215](../../assets/v6_retake_assets/iterations/I12h/02.png) ／ [S1 F299](../../assets/v6_retake_assets/iterations/I12h/03.png) ／ [S1 F345](../../assets/v6_retake_assets/iterations/I12h/04.png) ／ [S1 F360](../../assets/v6_retake_assets/iterations/I12h/05.png) ／ [S2 F1](../../assets/v6_retake_assets/iterations/I12h/06.png) ／ [S2 F36](../../assets/v6_retake_assets/iterations/I12h/07.png) ／ [S3 F106](../../assets/v6_retake_assets/iterations/I12h/08.png) ／ [S3 F126](../../assets/v6_retake_assets/iterations/I12h/09.png) ／ [S3 F175](../../assets/v6_retake_assets/iterations/I12h/10.png) ／ [S3 F213](../../assets/v6_retake_assets/iterations/I12h/11.png) ／ [S3 F260](../../assets/v6_retake_assets/iterations/I12h/12.png) ／ [S3 F300](../../assets/v6_retake_assets/iterations/I12h/13.png) ／ [S4 F1](../../assets/v6_retake_assets/iterations/I12h/14.png) ／ [S4 F120](../../assets/v6_retake_assets/iterations/I12h/15.png) ／ [S7 F356](../../assets/v6_retake_assets/iterations/I12h/16.png) ／ [S7 F394](../../assets/v6_retake_assets/iterations/I12h/17.png) ／ [S7 F453](../../assets/v6_retake_assets/iterations/I12h/18.png) ／ [S7 F483](../../assets/v6_retake_assets/iterations/I12h/19.png) ／ [S7 F524](../../assets/v6_retake_assets/iterations/I12h/20.png) ／ [S2 F76](../../assets/v6_retake_assets/iterations/I12h/21.png) ／ [S2 F96](../../assets/v6_retake_assets/iterations/I12h/22.png) ／ [S2 F108](../../assets/v6_retake_assets/iterations/I12h/23.png) ／ [S2 F124](../../assets/v6_retake_assets/iterations/I12h/24.png) ／ [S2 F154](../../assets/v6_retake_assets/iterations/I12h/25.png) ／ [S4 F74](../../assets/v6_retake_assets/iterations/I12h/26.png) ／ [S4 F220](../../assets/v6_retake_assets/iterations/I12h/27.png) ／ [S4 F240](../../assets/v6_retake_assets/iterations/I12h/28.png) ／ [S7 F541](../../assets/v6_retake_assets/iterations/I12h/29.png) ／ [S7 F557](../../assets/v6_retake_assets/iterations/I12h/30.png) ／ [S4 F114](../../assets/v6_retake_assets/iterations/I12h/31.png) ／ [S4 F115](../../assets/v6_retake_assets/iterations/I12h/32.png) ／ [S4 F116](../../assets/v6_retake_assets/iterations/I12h/33.png) ／ [S4 F120](../../assets/v6_retake_assets/iterations/I12h/34.png) ／ [S4 F135](../../assets/v6_retake_assets/iterations/I12h/35.png) ／ [S4 F136](../../assets/v6_retake_assets/iterations/I12h/36.png) ／ [S4 F137](../../assets/v6_retake_assets/iterations/I12h/37.png) ／ [S4 F138](../../assets/v6_retake_assets/iterations/I12h/38.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I12h/metrics.json)

[独立審査](I12h.md)　本番の人物遮蔽と最終露出で同じ窓と月前の雲、火星の消失点を再検査する。

## I04b　支持脚を固定し、肩・肘・手の順で槍を加速　FAIL

追走の肩越しは1.10秒。踏み込みを安定させ、肩、肘、手の最大速度が順番に来るように改めた。離手速度は17.9m/s。

nanolize　motion・contact・proofs。支持脚のつま先を実運動から解き、1/8コマ単位で世界座標と体幹座標の速度を比較。

[F655](../../assets/v6_retake_assets/iterations/I04b/01.png) ／ [F658](../../assets/v6_retake_assets/iterations/I04b/02.png) ／ [F664](../../assets/v6_retake_assets/iterations/I04b/03.png) ／ [F685](../../assets/v6_retake_assets/iterations/I04b/04.png) ／ [F686](../../assets/v6_retake_assets/iterations/I04b/05.png) ／ [F688](../../assets/v6_retake_assets/iterations/I04b/06.png) ／ [F690](../../assets/v6_retake_assets/iterations/I04b/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I04b/08.png) ／ [F685 穂先側](../../assets/v6_retake_assets/iterations/I04b/09.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I04b/metrics.json)

[独立審査](I04b.md)　離手後の約1コマで肘が149→135→155度に伸縮。浮いた左脚の軌跡にも逆行があるため、投げから振り切りまで連続した曲線を解き直す。

## I01f　小穂の支持と接地影を地表に合わせる　FAIL

踏み倒した穂の軸先が現地の土から11.8mmまで下がり、茎2点と小穂18本に支持が生まれた。接触前の倒れは0。

nanolize　motion・contact・proofs。穂の各節の高さを土と小葉の支持面と照合し、地表の影と小穂の戻りを作成。

[F451](../../assets/v6_retake_assets/iterations/I01f/01.png) ／ [F535](../../assets/v6_retake_assets/iterations/I01f/02.png) ／ [F536](../../assets/v6_retake_assets/iterations/I01f/03.png) ／ [F537](../../assets/v6_retake_assets/iterations/I01f/04.png) ／ [F538](../../assets/v6_retake_assets/iterations/I01f/05.png) ／ [F539](../../assets/v6_retake_assets/iterations/I01f/06.png) ／ [F540](../../assets/v6_retake_assets/iterations/I01f/07.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01f/08.png) ／ [F542](../../assets/v6_retake_assets/iterations/I01f/09.png) ／ [F543](../../assets/v6_retake_assets/iterations/I01f/10.png) ／ [F544](../../assets/v6_retake_assets/iterations/I01f/11.png) ／ [F545](../../assets/v6_retake_assets/iterations/I01f/12.png) ／ [F537　side](../../assets/v6_retake_assets/iterations/I01f/13.png) ／ [F538　side](../../assets/v6_retake_assets/iterations/I01f/14.png) ／ [F539　side](../../assets/v6_retake_assets/iterations/I01f/15.png) ／ [F540　side](../../assets/v6_retake_assets/iterations/I01f/16.png) ／ [F541　side](../../assets/v6_retake_assets/iterations/I01f/17.png) ／ [F542　side](../../assets/v6_retake_assets/iterations/I01f/18.png) ／ [F536](../../assets/v6_retake_assets/iterations/I01f/19.png) ／ [F537](../../assets/v6_retake_assets/iterations/I01f/20.png) ／ [F538](../../assets/v6_retake_assets/iterations/I01f/21.png) ／ [F539](../../assets/v6_retake_assets/iterations/I01f/22.png) ／ [F540](../../assets/v6_retake_assets/iterations/I01f/23.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01f/24.png) ／ [F542](../../assets/v6_retake_assets/iterations/I01f/25.png) ／ [F543](../../assets/v6_retake_assets/iterations/I01f/26.png) ／ [F544](../../assets/v6_retake_assets/iterations/I01f/27.png) ／ [F545](../../assets/v6_retake_assets/iterations/I01f/28.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I01f/metrics.json)

[独立審査](I01f.md)　反動の途中で籾の断面が7.46→14.73→5.74mmに伸縮。小穂をそれぞれ根元から回し、最大の戻りをF544の露光に入れる。

## I05h　一枚の磁針と独立した風防を作る　FAIL

指針の二重化と風防への埋没が解消。机と紙、定規等の位置関係も確認した。

nanolize　craft・real・proofs。方位板と一体になった針を外し、磁石のある指針、支持軸と曲面ガラスを別々の面で組んだ。

[F120](../../assets/v6_retake_assets/iterations/I05h/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I05h/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I05h/03.png) ／ [F120　rose](../../assets/v6_retake_assets/iterations/I05h/04.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I05h/metrics.json)

[独立審査](I05h.md)　軸の先端と針裏がともに平ら。軸が収まるくぼみを作り、針が安定して回転できる支持にする。

## I06g　フィラメントと導線の接続、シェード内壁の修復　FAIL

内壁の面の折れが174.54度から4.04度になり、球の暗い点の周辺輝度は150から175へ。

nanolize　light・craft・proofs。レンズから黒点を逆投影し、内壁の折り返しを修復。接点と支えを形状から作った。

[F120](../../assets/v6_retake_assets/iterations/I06g/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I06g/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I06g/03.png) ／ [F120　lamp](../../assets/v6_retake_assets/iterations/I06g/04.png) ／ [F120](../../assets/v6_retake_assets/iterations/I06g/05.png) ／ [F230](../../assets/v6_retake_assets/iterations/I06g/06.png) ／ [F325](../../assets/v6_retake_assets/iterations/I06g/07.png) ／ [F120　lamp](../../assets/v6_retake_assets/iterations/I06g/08.png) ／ [F120　neck](../../assets/v6_retake_assets/iterations/I06g/09.png) ／ [F120　rose](../../assets/v6_retake_assets/iterations/I06g/10.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I06g/metrics.json)

[独立審査](I06g.md)　F230の磁針を隠す空の反射を抑え、導線2本が同じ真鍮筒を貫かないように絶縁した2端子と受けを作る。

## I08f　冷えた蒸気と煤を分け、散水を二次飛沫まで追跡する　FAIL

F724〜726で右中央の黒い柱と網目が解消。F405の一様な飛沫の帯は854から27画素へ縮み、翼端の反射が戻った。

nanolize　rocket・light・proofs。煙の到着時刻と発光を分離し、サンプル数・体積の刻み・ノイズ除去・自己発光の寄与を比較。

[F355](../../assets/v6_retake_assets/iterations/I08f/01.png) ／ [F405](../../assets/v6_retake_assets/iterations/I08f/02.png) ／ [F478](../../assets/v6_retake_assets/iterations/I08f/03.png) ／ [F505](../../assets/v6_retake_assets/iterations/I08f/04.png) ／ [F597](../../assets/v6_retake_assets/iterations/I08f/05.png) ／ [F656](../../assets/v6_retake_assets/iterations/I08f/06.png) ／ [F689](../../assets/v6_retake_assets/iterations/I08f/07.png) ／ [F705](../../assets/v6_retake_assets/iterations/I08f/08.png) ／ [F714](../../assets/v6_retake_assets/iterations/I08f/09.png) ／ [F718](../../assets/v6_retake_assets/iterations/I08f/10.png) ／ [F721](../../assets/v6_retake_assets/iterations/I08f/11.png) ／ [F722](../../assets/v6_retake_assets/iterations/I08f/12.png) ／ [F723](../../assets/v6_retake_assets/iterations/I08f/13.png) ／ [F724](../../assets/v6_retake_assets/iterations/I08f/14.png) ／ [F725](../../assets/v6_retake_assets/iterations/I08f/15.png) ／ [F726](../../assets/v6_retake_assets/iterations/I08f/16.png) ／ [F728](../../assets/v6_retake_assets/iterations/I08f/17.png) ／ [F730](../../assets/v6_retake_assets/iterations/I08f/18.png) ／ [F732](../../assets/v6_retake_assets/iterations/I08f/19.png) ／ [F736](../../assets/v6_retake_assets/iterations/I08f/20.png) ／ [F740](../../assets/v6_retake_assets/iterations/I08f/21.png) ／ [F747](../../assets/v6_retake_assets/iterations/I08f/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08f/metrics.json)

[独立審査](I08f.md)　外炎に残る丸い塊は吸収と混合層から作り直す。円形に映る作業灯は反射を分離して照合し、再表示した蒸気の位置は描画時の評価値で確認する。

## I09e　踏面の締まり、砂の寄りと腕の曲げ皺　FAIL

溝に圧縮された底ができ、旗の右手前に粉の稜線が現れた。袖の輪郭変化は小さく、飛砂が再び跳ねる間の地面との交差も残った。

nanolize　powder・cloth・proofs。靴底を圧密し、砂山の体積を保存しながら斜光で読める位置に移す。曲げで袖を縮める。

[F94](../../assets/v6_retake_assets/iterations/I09e/01.png) ／ [F128](../../assets/v6_retake_assets/iterations/I09e/02.png) ／ [F183](../../assets/v6_retake_assets/iterations/I09e/03.png) ／ [F360](../../assets/v6_retake_assets/iterations/I09e/04.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I09e/metrics.json)

[独立審査](I09e.md)　靴跡に欠けと平らな面を加え、三角形に見える砂山の裾を崩す。内肘の圧縮を深くし、時間刻みで見逃す着地を面ごとに検査する。

## I07c　鉛筆を離す薬指と小指、袖の縁、定規に残す二指　FAIL

右手の薬指、小指の順で遅れて曲がり、指先の間が開いた。示指が鉛筆を押す面積は6.65→9.21mm²。手首の反転は見られなかった。

nanolize　motion・cloth・proofs。実写の離紙順を指関節へ分配し、軸との接触面を爪と指腹に分けて測る。

[F120](../../assets/v6_retake_assets/iterations/I07c/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07c/02.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07c/03.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07c/04.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07c/05.png) ／ [F312](../../assets/v6_retake_assets/iterations/I07c/06.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07c/07.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07c/08.png) ／ [F325　side](../../assets/v6_retake_assets/iterations/I07c/09.png) ／ [F307　cuff](../../assets/v6_retake_assets/iterations/I07c/10.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07c/11.png) ／ [F350　cuff](../../assets/v6_retake_assets/iterations/I07c/12.png) ／ [F290　trace](../../assets/v6_retake_assets/iterations/I07c/13.png) ／ [F307　trace](../../assets/v6_retake_assets/iterations/I07c/14.png) ／ [F325　trace](../../assets/v6_retake_assets/iterations/I07c/15.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07c/metrics.json)

[独立審査](I07c.md)　作図する芯と定規の間に約2.62mmの隙間がある。定規を寄せて離紙まで二指の支えと筆跡を再検査する。

## I01g　荷重下で籾の太さを保ち、倒れた穂に反動を出す　FAIL

押された粒の輪郭を保ち、穂が反動でわずかに浮く様子が現れた。小穂単位では隣り合う粒同士をすり抜けた。

nanolize　contact・motion・proofs。籾の断面と長軸を保って根元から回転し、F544で揺り戻しを露光。

[F538](../../assets/v6_retake_assets/iterations/I01g/01.png) ／ [F539](../../assets/v6_retake_assets/iterations/I01g/02.png) ／ [F540](../../assets/v6_retake_assets/iterations/I01g/03.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01g/04.png) ／ [F542](../../assets/v6_retake_assets/iterations/I01g/05.png) ／ [F543](../../assets/v6_retake_assets/iterations/I01g/06.png) ／ [F544](../../assets/v6_retake_assets/iterations/I01g/07.png) ／ [F545](../../assets/v6_retake_assets/iterations/I01g/08.png) ／ [F537　side](../../assets/v6_retake_assets/iterations/I01g/09.png) ／ [F538　side](../../assets/v6_retake_assets/iterations/I01g/10.png) ／ [F539　side](../../assets/v6_retake_assets/iterations/I01g/11.png) ／ [F540　side](../../assets/v6_retake_assets/iterations/I01g/12.png) ／ [F541　side](../../assets/v6_retake_assets/iterations/I01g/13.png) ／ [F542　side](../../assets/v6_retake_assets/iterations/I01g/14.png) ／ [F543　side](../../assets/v6_retake_assets/iterations/I01g/15.png) ／ [F544　side](../../assets/v6_retake_assets/iterations/I01g/16.png) ／ [F545　side](../../assets/v6_retake_assets/iterations/I01g/17.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I01g/metrics.json)

[独立審査](I01g.md)　F543〜545で異なる小穂の籾の交差を104、87、104組以上検出。穂ごとの回転を解き、籾同士がぶつかった所で止める。

## I02d　肩の革と素肌を分離し、マンモスの背の毛をつなぐ　FAIL

体表に沿う26,800束を追加し、黒い帯で肌が露出する画素を3,924→567に減らした。肩の革と肌の色が分かれた。

nanolize　fur・skin・leather・proofs。体表での毛流れを逆投影し、なめし革の艶と腕の法線を別制御。

[F541](../../assets/v6_retake_assets/iterations/I02d/01.png) ／ [F600](../../assets/v6_retake_assets/iterations/I02d/02.png) ／ [F612](../../assets/v6_retake_assets/iterations/I02d/03.png) ／ [F624](../../assets/v6_retake_assets/iterations/I02d/04.png) ／ [F639](../../assets/v6_retake_assets/iterations/I02d/05.png) ／ [F649](../../assets/v6_retake_assets/iterations/I02d/06.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02d/07.png) ／ [F655](../../assets/v6_retake_assets/iterations/I02d/08.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02d/09.png) ／ [F686](../../assets/v6_retake_assets/iterations/I02d/10.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I02d/metrics.json)

[独立審査](I02d.md)　F639の肩掛けに枝分かれした亀裂、F649の内側に青い点。革の変形でUV境界を分離させない。

## I03c　内向きの手首と投げ槍を支える親指・示指　FAIL

手根までの傾きをなだらかにつなぎ、手首の帯状の段を解消。指先から柄の周囲へ回り込む方向を揃えた。

nanolize　motion・anatomy・contact。実写の親指と示指による支持を真横と柄の軸方向から照合。

[F639](../../assets/v6_retake_assets/iterations/I03c/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03c/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03c/03.png) ／ [F686](../../assets/v6_retake_assets/iterations/I03c/04.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03c/05.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03c/06.png) ／ [F689](../../assets/v6_retake_assets/iterations/I03c/07.png) ／ [F690](../../assets/v6_retake_assets/iterations/I03c/08.png) ／ [F691](../../assets/v6_retake_assets/iterations/I03c/09.png) ／ [F692](../../assets/v6_retake_assets/iterations/I03c/10.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03c/11.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03c/12.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03c/13.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03c/14.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03c/metrics.json)

[独立審査](I03c.md)　示指の付け根が丸く浮く。手背と節をつなぎ、指腹に柄の円筒に沿った当たりを作る。

## I04c　投げ終わりの肘と踏み込んだ左脚　FAIL

肘の前後の往復と離手前後の伸び縮みを解消。左爪先も蹴り出しから遊脚まで滑らかにつながった。

nanolize　motion・acting・proofs。実写の上腕と前腕の順を追い、離手前後の肘の軌跡と膝から爪先の弧を拘束。

[F655](../../assets/v6_retake_assets/iterations/I04c/01.png) ／ [F658](../../assets/v6_retake_assets/iterations/I04c/02.png) ／ [F664](../../assets/v6_retake_assets/iterations/I04c/03.png) ／ [F680](../../assets/v6_retake_assets/iterations/I04c/04.png) ／ [F685](../../assets/v6_retake_assets/iterations/I04c/05.png) ／ [F686](../../assets/v6_retake_assets/iterations/I04c/06.png) ／ [F687](../../assets/v6_retake_assets/iterations/I04c/07.png) ／ [F688](../../assets/v6_retake_assets/iterations/I04c/08.png) ／ [F689](../../assets/v6_retake_assets/iterations/I04c/09.png) ／ [F690](../../assets/v6_retake_assets/iterations/I04c/10.png) ／ [F691](../../assets/v6_retake_assets/iterations/I04c/11.png) ／ [F692](../../assets/v6_retake_assets/iterations/I04c/12.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I04c/metrics.json)

[独立審査](I04c.md)　F687.875〜688.25に12.5msで肘が28.4mm上昇する。横から見た上下動を拘束し、踏み込みまで腕を引いた長さを保つ。

## I05i　羅針盤の受け石、回転軸、指針の隙間　FAIL

針の平らな裏面に軸受けを設けた。針を短軸方向へ1mmずらすと最低0.826mmの持ち上げが必要で、中心から滑り落ちない形状になった。

nanolize　real・craft・proofs。軸の先を受ける窪みを設け、受け石断面、風防、指針の離隔を照合。

[F120](../../assets/v6_retake_assets/iterations/I05i/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I05i/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I05i/03.png) ／ [F120　rose](../../assets/v6_retake_assets/iterations/I05i/04.png) ／ [F120　neck](../../assets/v6_retake_assets/iterations/I05i/05.png) ／ [F120　lamp](../../assets/v6_retake_assets/iterations/I05i/06.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I05i/metrics.json)

[独立審査](I05i.md)　左棚の上段・下段でそれぞれ隣り合う本の列が交差。間隔と背革の法線、金属箔状の強い反射を調整する。

## I06h　ガラスの向き、反射光とランプの絶縁座　FAIL

風防の青白い映り込み1,474画素を0に抑えて方位を読みやすくした。球を支える2本の導線を別の端子へ通し、影が出ていた乳白面の最低輝度を145→179に改善。

nanolize　lighting・glass・proofs。月の倒れ込みを抑え、各導線の支持・絶縁と乳白面の局所輝度を実寸照合。

[F120](../../assets/v6_retake_assets/iterations/I06h/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I06h/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I06h/03.png) ／ [F120　rose](../../assets/v6_retake_assets/iterations/I06h/04.png) ／ [F120　neck](../../assets/v6_retake_assets/iterations/I06h/05.png) ／ [F120　lamp](../../assets/v6_retake_assets/iterations/I06h/06.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I06h/metrics.json)

[独立審査](I06h.md)　F325とランプの接写で巻き縁が白くつぶれる。反射源ごとに光を切り分け、真鍮の目立つ斑点とともに調整する。

## I09f　飛砂の再着地を三角面ごとに解き、袖と砂山を造形　FAIL

旧50粒で見逃した再着地をすべて検出し、各2,048分割で地形貫通を解消。内肘で5階調を超えて変わる画素4→762、砂山の三角形の影は18→10画素に。

nanolize　motion・powder・cloth・proofs。法線の投影、経路を面ごとに分けた最初の衝突検査、移動前後の砂量照合。

[F94](../../assets/v6_retake_assets/iterations/I09f/01.png) ／ [F128](../../assets/v6_retake_assets/iterations/I09f/02.png) ／ [F183](../../assets/v6_retake_assets/iterations/I09f/03.png) ／ [F360](../../assets/v6_retake_assets/iterations/I09f/04.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I09f/metrics.json)

[独立審査](I09f.md)　中央から右の靴跡が丸い帯に見える。荷重面を平らな底と立った斜面に作り直し、投影後の幅と影を測る。

## I08g　濡れた床の反射、外炎の流れ、蒸気と発射塔の測量　FAIL

床に浮く円形の照明を抑え、噴流の外縁に細い筋を作った。蒸気を再表示する順を直し、評価位置との差を0.00046mm未満に。

nanolize　rocket・lighting・proofs。5本の噴流の吸収と乱れを移流し、補助灯の鏡面反射と外層の密度を個別に切り替えて比較。

[F355](../../assets/v6_retake_assets/iterations/I08g/01.png) ／ [F405](../../assets/v6_retake_assets/iterations/I08g/02.png) ／ [F478](../../assets/v6_retake_assets/iterations/I08g/03.png) ／ [F505](../../assets/v6_retake_assets/iterations/I08g/04.png) ／ [F597](../../assets/v6_retake_assets/iterations/I08g/05.png) ／ [F656](../../assets/v6_retake_assets/iterations/I08g/06.png) ／ [F689](../../assets/v6_retake_assets/iterations/I08g/07.png) ／ [F705](../../assets/v6_retake_assets/iterations/I08g/08.png) ／ [F714](../../assets/v6_retake_assets/iterations/I08g/09.png) ／ [F724](../../assets/v6_retake_assets/iterations/I08g/10.png) ／ [F725](../../assets/v6_retake_assets/iterations/I08g/11.png) ／ [F726](../../assets/v6_retake_assets/iterations/I08g/12.png) ／ [F732](../../assets/v6_retake_assets/iterations/I08g/13.png) ／ [F355 鏡面反射](../../assets/v6_retake_assets/iterations/I08g/14.png) ／ [F405 鏡面反射](../../assets/v6_retake_assets/iterations/I08g/15.png) ／ [F689 外炎の流れ](../../assets/v6_retake_assets/iterations/I08g/16.png) ／ [F705 外炎の流れ](../../assets/v6_retake_assets/iterations/I08g/17.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08g/metrics.json)

[独立審査](I08g.md)　F656で第一段の翼が塔の梁を貫通する。翼端と縁材を一緒に設計し直し、鉛直移動の全区間で最小距離を計算する。

## I11c　窓上の暗帯と内縁の反射　FAIL

左窓上の暗帯を消し、窓の反射と塗膜の白を分離。支柱の頭に三角形が残る

nanolize　real・craft・camlike。窓の縁を囲む材質境界を追跡し、搭乗口の白化を複数時刻で確認。

[F0](../../assets/v6_retake_assets/iterations/I11c/01.png) ／ [F1](../../assets/v6_retake_assets/iterations/I11c/02.png) ／ [F115](../../assets/v6_retake_assets/iterations/I11c/03.png) ／ [F116](../../assets/v6_retake_assets/iterations/I11c/04.png) ／ [F156](../../assets/v6_retake_assets/iterations/I11c/05.png) ／ [F176](../../assets/v6_retake_assets/iterations/I11c/06.png) ／ [F179](../../assets/v6_retake_assets/iterations/I11c/07.png) ／ [F181](../../assets/v6_retake_assets/iterations/I11c/08.png) ／ [F182](../../assets/v6_retake_assets/iterations/I11c/09.png) ／ [F183](../../assets/v6_retake_assets/iterations/I11c/10.png) ／ [F184](../../assets/v6_retake_assets/iterations/I11c/11.png) ／ [F185](../../assets/v6_retake_assets/iterations/I11c/12.png) ／ [F190](../../assets/v6_retake_assets/iterations/I11c/13.png) ／ [F197](../../assets/v6_retake_assets/iterations/I11c/14.png) ／ [F204](../../assets/v6_retake_assets/iterations/I11c/15.png) ／ [F212](../../assets/v6_retake_assets/iterations/I11c/16.png) ／ [F219](../../assets/v6_retake_assets/iterations/I11c/17.png) ／ [F232](../../assets/v6_retake_assets/iterations/I11c/18.png) ／ [F304](../../assets/v6_retake_assets/iterations/I11c/19.png) ／ [F555](../../assets/v6_retake_assets/iterations/I11c/20.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I11c/metrics.json)

[独立審査](I11c.md)　座面と締結具を立体化し、折り返しの法線を独立にする

## I07d　脇の布、指の接触、定規の退避　FAIL

袖口の反転と把持を修正。左薬指と小指が紙の13、17mm上に浮く

nanolize　motion・cloth・contact。離紙後の補助手と描線を正面・側面・袖口から確認。

[F120](../../assets/v6_retake_assets/iterations/I07d/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07d/02.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07d/03.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07d/04.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07d/05.png) ／ [F312](../../assets/v6_retake_assets/iterations/I07d/06.png) ／ [F315](../../assets/v6_retake_assets/iterations/I07d/07.png) ／ [F318](../../assets/v6_retake_assets/iterations/I07d/08.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07d/09.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07d/10.png) ／ [F307　side](../../assets/v6_retake_assets/iterations/I07d/11.png) ／ [F312　side](../../assets/v6_retake_assets/iterations/I07d/12.png) ／ [F315　side](../../assets/v6_retake_assets/iterations/I07d/13.png) ／ [F318　side](../../assets/v6_retake_assets/iterations/I07d/14.png) ／ [F325　side](../../assets/v6_retake_assets/iterations/I07d/15.png) ／ [F307　cuff](../../assets/v6_retake_assets/iterations/I07d/16.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07d/17.png) ／ [F350　cuff](../../assets/v6_retake_assets/iterations/I07d/18.png) ／ [F290　trace](../../assets/v6_retake_assets/iterations/I07d/19.png) ／ [F307　trace](../../assets/v6_retake_assets/iterations/I07d/20.png) ／ [F325　trace](../../assets/v6_retake_assets/iterations/I07d/21.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07d/metrics.json)

[独立審査](I07d.md)　指腹を紙面で支え、肘を引いて図面を早く開ける

## I02e　植毛と皮膚の継ぎ目　FAIL

肩の黒い割れ118画素、青い点16画素がともに0。脇が革と分離しない

nanolize　skin・fur・proofs。分割されたUV境界を同じ点として変位させ、シルエットを全身と肩で比較。

[F541](../../assets/v6_retake_assets/iterations/I02e/01.png) ／ [F600](../../assets/v6_retake_assets/iterations/I02e/02.png) ／ [F612](../../assets/v6_retake_assets/iterations/I02e/03.png) ／ [F624](../../assets/v6_retake_assets/iterations/I02e/04.png) ／ [F639](../../assets/v6_retake_assets/iterations/I02e/05.png) ／ [F649](../../assets/v6_retake_assets/iterations/I02e/06.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02e/07.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I02e/metrics.json)

[独立審査](I02e.md)　肘の角ばった輪郭と照りを抑え、反射光で脇の明暗を分ける

## I01h　穂先同士の衝突と変形　FAIL

籾10,731組を検査し形状を維持。F543で枝10本が2倍超に伸び、芒の交差が残る

nanolize　contact・motion・proofs。籾を一つずつ剛体として解き、横からの形状変化と照合。

[F538](../../assets/v6_retake_assets/iterations/I01h/01.png) ／ [F539](../../assets/v6_retake_assets/iterations/I01h/02.png) ／ [F540](../../assets/v6_retake_assets/iterations/I01h/03.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01h/04.png) ／ [F542](../../assets/v6_retake_assets/iterations/I01h/05.png) ／ [F543](../../assets/v6_retake_assets/iterations/I01h/06.png) ／ [F544](../../assets/v6_retake_assets/iterations/I01h/07.png) ／ [F545](../../assets/v6_retake_assets/iterations/I01h/08.png) ／ [F537　side](../../assets/v6_retake_assets/iterations/I01h/09.png) ／ [F538　side](../../assets/v6_retake_assets/iterations/I01h/10.png) ／ [F539　side](../../assets/v6_retake_assets/iterations/I01h/11.png) ／ [F540　side](../../assets/v6_retake_assets/iterations/I01h/12.png) ／ [F541　side](../../assets/v6_retake_assets/iterations/I01h/13.png) ／ [F542　side](../../assets/v6_retake_assets/iterations/I01h/14.png) ／ [F543　side](../../assets/v6_retake_assets/iterations/I01h/15.png) ／ [F544　side](../../assets/v6_retake_assets/iterations/I01h/16.png) ／ [F545　side](../../assets/v6_retake_assets/iterations/I01h/17.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I01h/metrics.json)

[独立審査](I01h.md)　枝長の制約と芒のしなりを同時に解く

## I03d　握りの腹と軸の接触幅　FAIL

付け根の輪状の影と圧接は改善。中指の爪の下に溝、示指先に角が残る

nanolize　motion・contact・proofs。三角面で巻き革との距離を求め、母指側と穂先側から拡大。

[F639](../../assets/v6_retake_assets/iterations/I03d/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03d/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03d/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03d/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03d/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03d/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03d/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03d/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03d/09.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03d/metrics.json)

[独立審査](I03d.md)　爪床の丸みを支え、把持力を柄側へ配分する

## I04d　引きと肘の反転　FAIL

F680で後方への引きを279→355mm、離手前後の肘上昇28.44→下降4.66mm。胸の向きが変わるF675〜684で手首が固まる

nanolize　motion・contact・proofs。槍を保持したまま腕の二節を解き、側面から離手の浮きを読む。

[F655](../../assets/v6_retake_assets/iterations/I04d/01.png) ／ [F664](../../assets/v6_retake_assets/iterations/I04d/02.png) ／ [F680](../../assets/v6_retake_assets/iterations/I04d/03.png) ／ [F684](../../assets/v6_retake_assets/iterations/I04d/04.png) ／ [F685](../../assets/v6_retake_assets/iterations/I04d/05.png) ／ [F686](../../assets/v6_retake_assets/iterations/I04d/06.png) ／ [F687](../../assets/v6_retake_assets/iterations/I04d/07.png) ／ [F688](../../assets/v6_retake_assets/iterations/I04d/08.png) ／ [F689](../../assets/v6_retake_assets/iterations/I04d/09.png) ／ [F690](../../assets/v6_retake_assets/iterations/I04d/10.png) ／ [F691](../../assets/v6_retake_assets/iterations/I04d/11.png) ／ [F692](../../assets/v6_retake_assets/iterations/I04d/12.png) ／ [F693](../../assets/v6_retake_assets/iterations/I04d/13.png) ／ [F694](../../assets/v6_retake_assets/iterations/I04d/14.png) ／ [F695](../../assets/v6_retake_assets/iterations/I04d/15.png) ／ [F685　profile](../../assets/v6_retake_assets/iterations/I04d/16.png) ／ [F687　profile](../../assets/v6_retake_assets/iterations/I04d/17.png) ／ [F688　profile](../../assets/v6_retake_assets/iterations/I04d/18.png) ／ [F689　profile](../../assets/v6_retake_assets/iterations/I04d/19.png) ／ [F690　profile](../../assets/v6_retake_assets/iterations/I04d/20.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I04d/metrics.json)

[独立審査](I04d.md)　接地と胸の回旋に合わせ腕の引きを遅らせる

## I09g　砂の踏面と二次飛砂　PASS

F94の中央遮蔽率44.37→23.91%。各溝の締まった底と崩れる縁を分け、粒の最初の接地点を格子の全通過区間で求めた

nanolize　real・craft・grain・contact。斜光の細砂に靴底の8本の溝を圧入し、前景の砂と溝底を投影比較。

[F94](../../assets/v6_retake_assets/iterations/I09g/01.png) ／ [F128](../../assets/v6_retake_assets/iterations/I09g/02.png) ／ [F183](../../assets/v6_retake_assets/iterations/I09g/03.png) ／ [F360](../../assets/v6_retake_assets/iterations/I09g/04.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I09g/metrics.json)

[独立審査](I09g.md)　試写で砂粒の移動、ブーツと旗、固定画から記録映像への移行を確認

## I05j　革装本と窓台の取り合い　FAIL

列同士と窓台の交差はゼロ。箔に見える白い背を修正。0.5mmの接地帯では10列とも重心を支えられない

nanolize　craft・real・proofs。棚の段割り、実寸の背革と箔の反射、窓台の断面を照合。

[F120](../../assets/v6_retake_assets/iterations/I05j/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I05j/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I05j/03.png) ／ [F120　rose](../../assets/v6_retake_assets/iterations/I05j/04.png) ／ [F120　neck](../../assets/v6_retake_assets/iterations/I05j/05.png) ／ [F120　lamp](../../assets/v6_retake_assets/iterations/I05j/06.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I05j/metrics.json)

[独立審査](I05j.md)　重心直下の支持面を水平化し0.01mm以内で支えられるか検査する

## I06i　窓辺の照り返しと笠の透過　FAIL

笠の縁の白飛びがF120で589→0、F325で51→0。接写で乳白の矢じりと三角の欠けが見える

nanolize　real・camlike・proofs。光源の発光面をガラスから出し、反射源を別々に外した対照を撮影。

[F120](../../assets/v6_retake_assets/iterations/I06i/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I06i/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I06i/03.png) ／ [F120　rose](../../assets/v6_retake_assets/iterations/I06i/04.png) ／ [F120　neck](../../assets/v6_retake_assets/iterations/I06i/05.png) ／ [F120　lamp](../../assets/v6_retake_assets/iterations/I06i/06.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I06i/metrics.json)

[独立審査](I06i.md)　笠と巻き縁の三角面の折り返しを解消し、透過と反射を同一画角で照合する

## I08h　翼・塔の離隔と水膜の法線　FAIL

塔と翼は0.7707m離れ、F355の青い弧が解消。F348台に爪先の測点が外皮を通過。白い帯と外炎の筋が残る

nanolize　craft・contact・proofs。後退した翼端と新しい縁を実三角形で掃引し、水膜の反射源を比較。

[F355](../../assets/v6_retake_assets/iterations/I08h/01.png) ／ [F405](../../assets/v6_retake_assets/iterations/I08h/02.png) ／ [F478](../../assets/v6_retake_assets/iterations/I08h/03.png) ／ [F505](../../assets/v6_retake_assets/iterations/I08h/04.png) ／ [F656](../../assets/v6_retake_assets/iterations/I08h/05.png) ／ [F689](../../assets/v6_retake_assets/iterations/I08h/06.png) ／ [F705](../../assets/v6_retake_assets/iterations/I08h/07.png) ／ [F714](../../assets/v6_retake_assets/iterations/I08h/08.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08h/metrics.json)

[独立審査](I08h.md)　接触部を実面で再計測して支持先を退避し、二次飛沫と外炎の混合を直す

## I11d　中央支柱の立体鋲と巻き縁　FAIL

頭と座金が丸くなり内縁の反射を整理。F179右支柱で輝度の95–5百分位差が70から7に縮み、下端に斜めの線

nanolize　real・craft・camlike。三角形に見えた6個の鋲を旋削面にし、枠の面取りを分離。

[F0](../../assets/v6_retake_assets/iterations/I11d/01.png) ／ [F1](../../assets/v6_retake_assets/iterations/I11d/02.png) ／ [F94](../../assets/v6_retake_assets/iterations/I11d/03.png) ／ [F115](../../assets/v6_retake_assets/iterations/I11d/04.png) ／ [F116](../../assets/v6_retake_assets/iterations/I11d/05.png) ／ [F156](../../assets/v6_retake_assets/iterations/I11d/06.png) ／ [F176](../../assets/v6_retake_assets/iterations/I11d/07.png) ／ [F179](../../assets/v6_retake_assets/iterations/I11d/08.png) ／ [F181](../../assets/v6_retake_assets/iterations/I11d/09.png) ／ [F182](../../assets/v6_retake_assets/iterations/I11d/10.png) ／ [F183](../../assets/v6_retake_assets/iterations/I11d/11.png) ／ [F184](../../assets/v6_retake_assets/iterations/I11d/12.png) ／ [F185](../../assets/v6_retake_assets/iterations/I11d/13.png) ／ [F190](../../assets/v6_retake_assets/iterations/I11d/14.png) ／ [F197](../../assets/v6_retake_assets/iterations/I11d/15.png) ／ [F204](../../assets/v6_retake_assets/iterations/I11d/16.png) ／ [F212](../../assets/v6_retake_assets/iterations/I11d/17.png) ／ [F219](../../assets/v6_retake_assets/iterations/I11d/18.png) ／ [F232](../../assets/v6_retake_assets/iterations/I11d/19.png) ／ [F304](../../assets/v6_retake_assets/iterations/I11d/20.png) ／ [F555](../../assets/v6_retake_assets/iterations/I11d/21.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I11d/metrics.json)

[独立審査](I11d.md)　座金ごとに汚れを分け、支柱の反射に曲率と研磨方向を戻す

## I01i　支え枝と芒の干渉、足元の植え直し　FAIL

芒と籾の貫通38組が0、枝長変動0.0052mm。風の振幅が34.71→12.50pxに減り、上部259mmが一体で横滑り

nanolize　motion・contact・proofs。全ての小穂を積み直し、軸の変形を接触時刻から測り直す。

[F451](../../assets/v6_retake_assets/iterations/I01i/01.png) ／ [F538](../../assets/v6_retake_assets/iterations/I01i/02.png) ／ [F539](../../assets/v6_retake_assets/iterations/I01i/03.png) ／ [F540](../../assets/v6_retake_assets/iterations/I01i/04.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01i/05.png) ／ [F542](../../assets/v6_retake_assets/iterations/I01i/06.png) ／ [F543](../../assets/v6_retake_assets/iterations/I01i/07.png) ／ [F544](../../assets/v6_retake_assets/iterations/I01i/08.png) ／ [F545](../../assets/v6_retake_assets/iterations/I01i/09.png) ／ [F537　side](../../assets/v6_retake_assets/iterations/I01i/10.png) ／ [F538　side](../../assets/v6_retake_assets/iterations/I01i/11.png) ／ [F539　side](../../assets/v6_retake_assets/iterations/I01i/12.png) ／ [F540　side](../../assets/v6_retake_assets/iterations/I01i/13.png) ／ [F541　side](../../assets/v6_retake_assets/iterations/I01i/14.png) ／ [F542　side](../../assets/v6_retake_assets/iterations/I01i/15.png) ／ [F543　side](../../assets/v6_retake_assets/iterations/I01i/16.png) ／ [F544　side](../../assets/v6_retake_assets/iterations/I01i/17.png) ／ [F545　side](../../assets/v6_retake_assets/iterations/I01i/18.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I01i/metrics.json)

[独立審査](I01i.md)　支持枝の長さを保ちつつ節ごとの回転と風の遅れを戻し、シルエットを回復する

## I02f　上腕と革紐の追従、体側の陰影　FAIL

1,407頂点の配分を再計算。肩の黒青い色抜けが消え、脇の輝度は5.12から5.91。F639の肘に突起、F655の手首に逆向きの湾曲が残る

nanolize　craft・real・proofs。接写で腕の輪郭と布の継ぎ目を照合し、関節ごとに重みを再配分。

[F541](../../assets/v6_retake_assets/iterations/I02f/01.png) ／ [F600](../../assets/v6_retake_assets/iterations/I02f/02.png) ／ [F612](../../assets/v6_retake_assets/iterations/I02f/03.png) ／ [F624](../../assets/v6_retake_assets/iterations/I02f/04.png) ／ [F639](../../assets/v6_retake_assets/iterations/I02f/05.png) ／ [F649](../../assets/v6_retake_assets/iterations/I02f/06.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02f/07.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I02f/metrics.json)

[独立審査](I02f.md)　肘の外周のみを変形後に均し、脇へ反射光を加え、手根を前腕の軸に戻す

## I03e　指腹と巻き革、末節の丸み　FAIL

末節の折れを修正。160時点と解放中の追加90時点で柄との貫通なし。指先は1/8コマごとに減速し、爪と示指根元に硬さが残る

nanolize　contact・proofs・motion。掌の裏面と爪側を露光中心に加え1/8コマで追跡。

[F639](../../assets/v6_retake_assets/iterations/I03e/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03e/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03e/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03e/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03e/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03e/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03e/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03e/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03e/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03e/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03e/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03e/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03e/13.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03e/metrics.json)

[独立審査](I03e.md)　同一頂点を1/64コマで追跡し、解放の速度をつなぐ。爪の縁と示指の付け根を再調整

## I04e　肘を先行させて手首を引き切る　FAIL

手首と肩の距離が326から354mmに伸び、上腕と前腕の角度が126.4から139.2度に開いた。F672〜678は上腕が前腕に重なり、槍の仰角変化は0.020度未満

nanolize　motion・proofs・contact。肩からの相対距離と槍を放す前後の速度を側面で再測定。

[F655](../../assets/v6_retake_assets/iterations/I04e/01.png) ／ [F664](../../assets/v6_retake_assets/iterations/I04e/02.png) ／ [F680](../../assets/v6_retake_assets/iterations/I04e/03.png) ／ [F684](../../assets/v6_retake_assets/iterations/I04e/04.png) ／ [F685](../../assets/v6_retake_assets/iterations/I04e/05.png) ／ [F686](../../assets/v6_retake_assets/iterations/I04e/06.png) ／ [F687](../../assets/v6_retake_assets/iterations/I04e/07.png) ／ [F688](../../assets/v6_retake_assets/iterations/I04e/08.png) ／ [F689](../../assets/v6_retake_assets/iterations/I04e/09.png) ／ [F690](../../assets/v6_retake_assets/iterations/I04e/10.png) ／ [F691](../../assets/v6_retake_assets/iterations/I04e/11.png) ／ [F692](../../assets/v6_retake_assets/iterations/I04e/12.png) ／ [F693](../../assets/v6_retake_assets/iterations/I04e/13.png) ／ [F694](../../assets/v6_retake_assets/iterations/I04e/14.png) ／ [F695](../../assets/v6_retake_assets/iterations/I04e/15.png) ／ [F685　profile](../../assets/v6_retake_assets/iterations/I04e/16.png) ／ [F687　profile](../../assets/v6_retake_assets/iterations/I04e/17.png) ／ [F688　profile](../../assets/v6_retake_assets/iterations/I04e/18.png) ／ [F689　profile](../../assets/v6_retake_assets/iterations/I04e/19.png) ／ [F690　profile](../../assets/v6_retake_assets/iterations/I04e/20.png) ／ [F672](../../assets/v6_retake_assets/iterations/I04e/21.png) ／ [F680　profile](../../assets/v6_retake_assets/iterations/I04e/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I04e/metrics.json)

[独立審査](I04e.md)　肘を外へ回して上腕を見せ、握りを中心に肩の動きに遅れて穂先を傾ける

## I05k　本の背と棚板の実接地　FAIL

10列とも浮きは0.0048mm以内、重心の余裕は最小4.61mm。机上の図面と下絵は厚みがなく、2.50mmと1.20mm浮く

nanolize　craft・contact・real。全巻の底面を三角形で切断し、支持できる範囲と重心を照合。

[F120](../../assets/v6_retake_assets/iterations/I05k/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I05k/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I05k/03.png) ／ [F120　rose](../../assets/v6_retake_assets/iterations/I05k/04.png) ／ [F120　neck](../../assets/v6_retake_assets/iterations/I05k/05.png) ／ [F120　lamp](../../assets/v6_retake_assets/iterations/I05k/06.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I05k/metrics.json)

[独立審査](I05k.md)　印刷面と筆先を変えず、紙の小口と重なる部分の支持を作る

## I07e　顎を支える指と作図を補助する左手　FAIL

顎への示指の隙間を約0.09mmに調整。F307の左薬指・小指が紙面近くに降り、F315で線が全幅見える。描線中の右薬指と小指は各3関節とも固定、袖の接ぎ目に三角形が残る

nanolize　motion・contact・proofs。顎、定規、筆跡の露出を追い、袖と手元を別角度で検算。

[F120](../../assets/v6_retake_assets/iterations/I07e/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07e/02.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07e/03.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07e/04.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07e/05.png) ／ [F312](../../assets/v6_retake_assets/iterations/I07e/06.png) ／ [F315](../../assets/v6_retake_assets/iterations/I07e/07.png) ／ [F318](../../assets/v6_retake_assets/iterations/I07e/08.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07e/09.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07e/10.png) ／ [F307　side](../../assets/v6_retake_assets/iterations/I07e/11.png) ／ [F312　side](../../assets/v6_retake_assets/iterations/I07e/12.png) ／ [F315　side](../../assets/v6_retake_assets/iterations/I07e/13.png) ／ [F318　side](../../assets/v6_retake_assets/iterations/I07e/14.png) ／ [F325　side](../../assets/v6_retake_assets/iterations/I07e/15.png) ／ [F307　cuff](../../assets/v6_retake_assets/iterations/I07e/16.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07e/17.png) ／ [F350　cuff](../../assets/v6_retake_assets/iterations/I07e/18.png) ／ [F290　trace](../../assets/v6_retake_assets/iterations/I07e/19.png) ／ [F307　trace](../../assets/v6_retake_assets/iterations/I07e/20.png) ／ [F325　trace](../../assets/v6_retake_assets/iterations/I07e/21.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07e/metrics.json)

[独立審査](I07e.md)　右小指と薬指で遅れを変えて支持を受け、袖の接合端を皺に収める

## I11e　鋲まわりの摩耗と窓枠の丸み　FAIL

F179の明暗幅が7から84に戻り、下端の折れを解消。鋲に斜めの筋と黒い尾が残り、右側の照りは高さ方向に単調

nanolize　real・craft・proofs。鋲ごとに色を分け、横断面の曲がりと窓枠の端を追跡。

[F0](../../assets/v6_retake_assets/iterations/I11e/01.png) ／ [F1](../../assets/v6_retake_assets/iterations/I11e/02.png) ／ [F94](../../assets/v6_retake_assets/iterations/I11e/03.png) ／ [F115](../../assets/v6_retake_assets/iterations/I11e/04.png) ／ [F116](../../assets/v6_retake_assets/iterations/I11e/05.png) ／ [F156](../../assets/v6_retake_assets/iterations/I11e/06.png) ／ [F176](../../assets/v6_retake_assets/iterations/I11e/07.png) ／ [F179](../../assets/v6_retake_assets/iterations/I11e/08.png) ／ [F181](../../assets/v6_retake_assets/iterations/I11e/09.png) ／ [F182](../../assets/v6_retake_assets/iterations/I11e/10.png) ／ [F183](../../assets/v6_retake_assets/iterations/I11e/11.png) ／ [F184](../../assets/v6_retake_assets/iterations/I11e/12.png) ／ [F185](../../assets/v6_retake_assets/iterations/I11e/13.png) ／ [F190](../../assets/v6_retake_assets/iterations/I11e/14.png) ／ [F197](../../assets/v6_retake_assets/iterations/I11e/15.png) ／ [F204](../../assets/v6_retake_assets/iterations/I11e/16.png) ／ [F212](../../assets/v6_retake_assets/iterations/I11e/17.png) ／ [F219](../../assets/v6_retake_assets/iterations/I11e/18.png) ／ [F232](../../assets/v6_retake_assets/iterations/I11e/19.png) ／ [F304](../../assets/v6_retake_assets/iterations/I11e/20.png) ／ [F555](../../assets/v6_retake_assets/iterations/I11e/21.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I11e/metrics.json)

[独立審査](I11e.md)　座面の汚れと旧塗膜の寄与を切り分け、長手方向の艶を均す

## I08i　外板を避ける支持金具、散水と炎の縁　FAIL

可動先端と外皮の交差が解消し、F355の白い帯は131pxから8pxへ。金具を収める筒の端が閉じていて退避時に貫通、翼裏は右側が黒く沈む

nanolize　contact・motion・craft。4基の金具を毎秒960回で評価し、放水の反射と外炎のふくらみを分離。

[F345](../../assets/v6_retake_assets/iterations/I08i/01.png) ／ [F347](../../assets/v6_retake_assets/iterations/I08i/02.png) ／ [F349](../../assets/v6_retake_assets/iterations/I08i/03.png) ／ [F355](../../assets/v6_retake_assets/iterations/I08i/04.png) ／ [F358](../../assets/v6_retake_assets/iterations/I08i/05.png) ／ [F405](../../assets/v6_retake_assets/iterations/I08i/06.png) ／ [F478](../../assets/v6_retake_assets/iterations/I08i/07.png) ／ [F505](../../assets/v6_retake_assets/iterations/I08i/08.png) ／ [F656](../../assets/v6_retake_assets/iterations/I08i/09.png) ／ [F669](../../assets/v6_retake_assets/iterations/I08i/10.png) ／ [F689](../../assets/v6_retake_assets/iterations/I08i/11.png) ／ [F705](../../assets/v6_retake_assets/iterations/I08i/12.png) ／ [F714](../../assets/v6_retake_assets/iterations/I08i/13.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08i/metrics.json)

[独立審査](I08i.md)　底のある中空の受けに交換し、実面の支持を測る。翼裏の遮熱板と煙の濃淡を見直す

## I01j　風の遅れと穂の幅、圧迫後の反動　FAIL

F451で幅57.29px、移動幅は12.50→34.83pxに回復。支持枝の伸縮0.0104mm以内、周囲の草と506時点で干渉なし。接触後の茎と穂首に鋭い角が残る

nanolize　motion・contact・proofs。穂を分節し、風で揺れる軸と籾ごとの動きを追跡。

[F451](../../assets/v6_retake_assets/iterations/I01j/01.png) ／ [F538](../../assets/v6_retake_assets/iterations/I01j/02.png) ／ [F539](../../assets/v6_retake_assets/iterations/I01j/03.png) ／ [F540](../../assets/v6_retake_assets/iterations/I01j/04.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01j/05.png) ／ [F542](../../assets/v6_retake_assets/iterations/I01j/06.png) ／ [F543](../../assets/v6_retake_assets/iterations/I01j/07.png) ／ [F544](../../assets/v6_retake_assets/iterations/I01j/08.png) ／ [F545](../../assets/v6_retake_assets/iterations/I01j/09.png) ／ [F537　side](../../assets/v6_retake_assets/iterations/I01j/10.png) ／ [F538　side](../../assets/v6_retake_assets/iterations/I01j/11.png) ／ [F539　side](../../assets/v6_retake_assets/iterations/I01j/12.png) ／ [F540　side](../../assets/v6_retake_assets/iterations/I01j/13.png) ／ [F541　side](../../assets/v6_retake_assets/iterations/I01j/14.png) ／ [F542　side](../../assets/v6_retake_assets/iterations/I01j/15.png) ／ [F543　side](../../assets/v6_retake_assets/iterations/I01j/16.png) ／ [F544　side](../../assets/v6_retake_assets/iterations/I01j/17.png) ／ [F545　side](../../assets/v6_retake_assets/iterations/I01j/18.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I01j/metrics.json)

[独立審査](I01j.md)　接地高さを維持しながら、支持点に集まった曲がりを前後の節へ分ける

## I02g　肘を曲げた後の皮膚と草地からの反射　FAIL

F655の手首の輪郭の逆行は8.76から0.15pxに改善。一方で腰に追従する反射板の光が強く、F639の脇の中央値が5.91から83.81へ上がり革の質感が消えた

nanolize　craft・camlike・proofs。変形後の肘を滑らかにし、衣装と手首への漏れを別に検査。

[F541](../../assets/v6_retake_assets/iterations/I02g/01.png) ／ [F600](../../assets/v6_retake_assets/iterations/I02g/02.png) ／ [F612](../../assets/v6_retake_assets/iterations/I02g/03.png) ／ [F624](../../assets/v6_retake_assets/iterations/I02g/04.png) ／ [F639](../../assets/v6_retake_assets/iterations/I02g/05.png) ／ [F649](../../assets/v6_retake_assets/iterations/I02g/06.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02g/07.png) ／ [F639](../../assets/v6_retake_assets/iterations/I02g/08.png) ／ [F655](../../assets/v6_retake_assets/iterations/I02g/09.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02g/10.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I02g/metrics.json)

[独立審査](I02g.md)　追従する反射板を外し、草地から戻る光を弱く広く固定する。全身動作と同じ位置で再確認する

## I03f　指先に残る減速と手根の向き　FAIL

1/8コマごとに指が止まる現象は解消。手首がF688とF688.125で柄から急に離れ、五指すべての対柄速度が急変。爪の暗い輪も残る

nanolize　motion・contact・proofs。離手を一様3次Bスプラインで補間し、同じ頂点と柄を1/64コマで追跡。

[F639](../../assets/v6_retake_assets/iterations/I03f/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03f/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03f/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03f/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03f/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03f/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03f/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03f/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03f/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03f/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03f/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03f/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03f/13.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03f/metrics.json)

[独立審査](I03f.md)　離手時の手首と柄の接線を合わせ、F688.25以降まで1/64コマで検査。爪と示指根元の厚みを見直す

## I06j　緑の笠と口金の断面　FAIL

笠の三角面158628に折り返しと欠けなし。乳白層の光で右側の表示光は0.116から0.238に上昇。引き鎖の各玉のつなぎが一体に見える

nanolize　craft・contact・proofs。巻き縁を連続面で作り、窓の映り込みと乳白色の光を個別に測光。

[F120](../../assets/v6_retake_assets/iterations/I06j/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I06j/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I06j/03.png) ／ [F120　rose](../../assets/v6_retake_assets/iterations/I06j/04.png) ／ [F120　neck](../../assets/v6_retake_assets/iterations/I06j/05.png) ／ [F120　lamp](../../assets/v6_retake_assets/iterations/I06j/06.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I06j/metrics.json)

[独立審査](I06j.md)　鎖の玉に開口と内部を作り、連結軸を独立させる

## I11f　旋削した座金と支柱の研磨目　FAIL

左下の座金はF156の明度残差が15.42から4.88へ下がった。右支柱にも明暗の幅が出た。F179〜197の左下には三角面の境に沿う暗い筋が残る

nanolize　craft・camlike・proofs。金面の手渡しを保ち、座金の斜めの照りを地金の色と法線に分けて3条件で追跡。

[F0](../../assets/v6_retake_assets/iterations/I11f/01.png) ／ [F1](../../assets/v6_retake_assets/iterations/I11f/02.png) ／ [F94](../../assets/v6_retake_assets/iterations/I11f/03.png) ／ [F115](../../assets/v6_retake_assets/iterations/I11f/04.png) ／ [F116](../../assets/v6_retake_assets/iterations/I11f/05.png) ／ [F156](../../assets/v6_retake_assets/iterations/I11f/06.png) ／ [F176](../../assets/v6_retake_assets/iterations/I11f/07.png) ／ [F179](../../assets/v6_retake_assets/iterations/I11f/08.png) ／ [F181](../../assets/v6_retake_assets/iterations/I11f/09.png) ／ [F182](../../assets/v6_retake_assets/iterations/I11f/10.png) ／ [F183](../../assets/v6_retake_assets/iterations/I11f/11.png) ／ [F184](../../assets/v6_retake_assets/iterations/I11f/12.png) ／ [F185](../../assets/v6_retake_assets/iterations/I11f/13.png) ／ [F190](../../assets/v6_retake_assets/iterations/I11f/14.png) ／ [F197](../../assets/v6_retake_assets/iterations/I11f/15.png) ／ [F204](../../assets/v6_retake_assets/iterations/I11f/16.png) ／ [F212](../../assets/v6_retake_assets/iterations/I11f/17.png) ／ [F219](../../assets/v6_retake_assets/iterations/I11f/18.png) ／ [F232](../../assets/v6_retake_assets/iterations/I11f/19.png) ／ [F304](../../assets/v6_retake_assets/iterations/I11f/20.png) ／ [F555](../../assets/v6_retake_assets/iterations/I11f/21.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I11f/metrics.json)

[独立審査](I11f.md)　座金の外周まで下地の法線が連続するよう、三角形の重心で決めていた範囲を直す

## I01k　圧力を受けた茎の曲線と穂首のしなり　FAIL

F544の曲率ピークは28.53から9.91/mへ下がり、茎の鋭角が消えた。周囲506時点で交差なし。F451と544の右手前の草が平たい帯になり、F536の奥で葉先が孤立する

nanolize　motion・contact・proofs。支点の前後に曲げを分散し、足の下と側面から荷重後の曲率を比較。

[F391](../../assets/v6_retake_assets/iterations/I01k/01.png) ／ [F397](../../assets/v6_retake_assets/iterations/I01k/02.png) ／ [F421](../../assets/v6_retake_assets/iterations/I01k/03.png) ／ [F437](../../assets/v6_retake_assets/iterations/I01k/04.png) ／ [F451](../../assets/v6_retake_assets/iterations/I01k/05.png) ／ [F470](../../assets/v6_retake_assets/iterations/I01k/06.png) ／ [F498](../../assets/v6_retake_assets/iterations/I01k/07.png) ／ [F522](../../assets/v6_retake_assets/iterations/I01k/08.png) ／ [F536](../../assets/v6_retake_assets/iterations/I01k/09.png) ／ [F538](../../assets/v6_retake_assets/iterations/I01k/10.png) ／ [F539](../../assets/v6_retake_assets/iterations/I01k/11.png) ／ [F540](../../assets/v6_retake_assets/iterations/I01k/12.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01k/13.png) ／ [F542](../../assets/v6_retake_assets/iterations/I01k/14.png) ／ [F543](../../assets/v6_retake_assets/iterations/I01k/15.png) ／ [F544](../../assets/v6_retake_assets/iterations/I01k/16.png) ／ [F545](../../assets/v6_retake_assets/iterations/I01k/17.png) ／ [F537　side](../../assets/v6_retake_assets/iterations/I01k/18.png) ／ [F538　side](../../assets/v6_retake_assets/iterations/I01k/19.png) ／ [F539　side](../../assets/v6_retake_assets/iterations/I01k/20.png) ／ [F540　side](../../assets/v6_retake_assets/iterations/I01k/21.png) ／ [F541　side](../../assets/v6_retake_assets/iterations/I01k/22.png) ／ [F542　side](../../assets/v6_retake_assets/iterations/I01k/23.png) ／ [F543　side](../../assets/v6_retake_assets/iterations/I01k/24.png) ／ [F544　side](../../assets/v6_retake_assets/iterations/I01k/25.png) ／ [F545　side](../../assets/v6_retake_assets/iterations/I01k/26.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I01k/metrics.json)

[独立審査](I01k.md)　葉の上と裏、枯れ具合で光を変える。山に重なる葉が根元までつながっているか検証する

## I05l　図面と下絵を支える台紙と小口　PASS

浮いていた2.50mmと1.20mmが紙束と台紙の厚みになり、上下6面の隙間が0になった。接触影が小口の下に落ち、木目と道具、本の接地も保たれた

nanolize　craft・contact・proofs。描く面を保ち、用紙ごとに積層と切り欠きを設けて机との接地と筆記面を照合。

[F120](../../assets/v6_retake_assets/iterations/I05l/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I05l/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I05l/03.png) ／ [F120　rose](../../assets/v6_retake_assets/iterations/I05l/04.png) ／ [F120　neck](../../assets/v6_retake_assets/iterations/I05l/05.png) ／ [F120　lamp](../../assets/v6_retake_assets/iterations/I05l/06.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I05l/metrics.json)

[独立審査](I05l.md)　照明と演技の統合後に、手元が紙端を横切る際の影を動画で確認する

## I07f　袖の折り返しと右薬指、小指の支点　FAIL

右薬指と小指に遅れが生じ、F325の袖の突起は解消。離紙時に芯と小指が同時に浮き、線の端が角張る。F130〜138では頭と両肩が約7.8mm一緒に上がる

nanolize　motion・contact・proofs。筆記中の指を関節ごとに時間差で動かし、照明と台紙を固定した対照も撮影。

[F120](../../assets/v6_retake_assets/iterations/I07f/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07f/02.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07f/03.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07f/04.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07f/05.png) ／ [F312](../../assets/v6_retake_assets/iterations/I07f/06.png) ／ [F315](../../assets/v6_retake_assets/iterations/I07f/07.png) ／ [F318](../../assets/v6_retake_assets/iterations/I07f/08.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07f/09.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07f/10.png) ／ [F307　side](../../assets/v6_retake_assets/iterations/I07f/11.png) ／ [F312　side](../../assets/v6_retake_assets/iterations/I07f/12.png) ／ [F315　side](../../assets/v6_retake_assets/iterations/I07f/13.png) ／ [F318　side](../../assets/v6_retake_assets/iterations/I07f/14.png) ／ [F325　side](../../assets/v6_retake_assets/iterations/I07f/15.png) ／ [F307　cuff](../../assets/v6_retake_assets/iterations/I07f/16.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07f/17.png) ／ [F350　cuff](../../assets/v6_retake_assets/iterations/I07f/18.png) ／ [F290　trace](../../assets/v6_retake_assets/iterations/I07f/19.png) ／ [F307　trace](../../assets/v6_retake_assets/iterations/I07f/20.png) ／ [F325　trace](../../assets/v6_retake_assets/iterations/I07f/21.png) ／ [F360](../../assets/v6_retake_assets/iterations/I07f/22.png) ／ [F365](../../assets/v6_retake_assets/iterations/I07f/23.png) ／ [F120](../../assets/v6_retake_assets/iterations/I07f/24.png) ／ [F280](../../assets/v6_retake_assets/iterations/I07f/25.png) ／ [F285](../../assets/v6_retake_assets/iterations/I07f/26.png) ／ [F286](../../assets/v6_retake_assets/iterations/I07f/27.png) ／ [F287](../../assets/v6_retake_assets/iterations/I07f/28.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07f/29.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07f/30.png) ／ [F280　side](../../assets/v6_retake_assets/iterations/I07f/31.png) ／ [F285　side](../../assets/v6_retake_assets/iterations/I07f/32.png) ／ [F286　side](../../assets/v6_retake_assets/iterations/I07f/33.png) ／ [F287　side](../../assets/v6_retake_assets/iterations/I07f/34.png) ／ [F290　side](../../assets/v6_retake_assets/iterations/I07f/35.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07f/metrics.json)

[独立審査](I07f.md)　筆圧の抜けを始点と終点に作り、小指で一瞬支える。首と肩の追従に時間差を出す

## I08j　中空の支持筒と翼の遮熱板、蒸気の厚み　FAIL

4本の筒で425時点の干渉なし。取付端のF348の輝度が157から111、F505の右翼裏は8から31に改善。飛行中の散水に現在の圧力を再適用したためF405で262粒の速度の向きが露光と逆転

nanolize　craft・contact・motion・proofs。筒の内側を造形し、退避の実面と反射の投影、渦の粗密、噴射後の飛沫を検査。

[F345](../../assets/v6_retake_assets/iterations/I08j/01.png) ／ [F346](../../assets/v6_retake_assets/iterations/I08j/02.png) ／ [F347](../../assets/v6_retake_assets/iterations/I08j/03.png) ／ [F348](../../assets/v6_retake_assets/iterations/I08j/04.png) ／ [F349](../../assets/v6_retake_assets/iterations/I08j/05.png) ／ [F350](../../assets/v6_retake_assets/iterations/I08j/06.png) ／ [F355](../../assets/v6_retake_assets/iterations/I08j/07.png) ／ [F358](../../assets/v6_retake_assets/iterations/I08j/08.png) ／ [F405](../../assets/v6_retake_assets/iterations/I08j/09.png) ／ [F478](../../assets/v6_retake_assets/iterations/I08j/10.png) ／ [F505](../../assets/v6_retake_assets/iterations/I08j/11.png) ／ [F656](../../assets/v6_retake_assets/iterations/I08j/12.png) ／ [F669](../../assets/v6_retake_assets/iterations/I08j/13.png) ／ [F689](../../assets/v6_retake_assets/iterations/I08j/14.png) ／ [F705](../../assets/v6_retake_assets/iterations/I08j/15.png) ／ [F714](../../assets/v6_retake_assets/iterations/I08j/16.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08j/metrics.json)

[独立審査](I08j.md)　初速と粒径は放出時の圧力で決め、空中の押しは別に積分して実際の露光位置と照合する

## I11g　鋲の下の三角面と中央の縦溝　FAIL

左下の暗い尾の原因が三角面の境と分かった。左だけの対照で解消したが、左右の座面に同じ補正を入れると中央溝の最暗部がF179で40から110へ明るくなり溝が途切れた

nanolize　craft・camlike・proofs。画素の投影から面を特定し、左下の法線だけを研磨する対照と左右の打ち出しを比較。

[F0](../../assets/v6_retake_assets/iterations/I11g/01.png) ／ [F1](../../assets/v6_retake_assets/iterations/I11g/02.png) ／ [F94](../../assets/v6_retake_assets/iterations/I11g/03.png) ／ [F115](../../assets/v6_retake_assets/iterations/I11g/04.png) ／ [F116](../../assets/v6_retake_assets/iterations/I11g/05.png) ／ [F156](../../assets/v6_retake_assets/iterations/I11g/06.png) ／ [F176](../../assets/v6_retake_assets/iterations/I11g/07.png) ／ [F179](../../assets/v6_retake_assets/iterations/I11g/08.png) ／ [F180](../../assets/v6_retake_assets/iterations/I11g/09.png) ／ [F181](../../assets/v6_retake_assets/iterations/I11g/10.png) ／ [F182](../../assets/v6_retake_assets/iterations/I11g/11.png) ／ [F183](../../assets/v6_retake_assets/iterations/I11g/12.png) ／ [F184](../../assets/v6_retake_assets/iterations/I11g/13.png) ／ [F185](../../assets/v6_retake_assets/iterations/I11g/14.png) ／ [F190](../../assets/v6_retake_assets/iterations/I11g/15.png) ／ [F197](../../assets/v6_retake_assets/iterations/I11g/16.png) ／ [F204](../../assets/v6_retake_assets/iterations/I11g/17.png) ／ [F212](../../assets/v6_retake_assets/iterations/I11g/18.png) ／ [F219](../../assets/v6_retake_assets/iterations/I11g/19.png) ／ [F232](../../assets/v6_retake_assets/iterations/I11g/20.png) ／ [F304](../../assets/v6_retake_assets/iterations/I11g/21.png) ／ [F555](../../assets/v6_retake_assets/iterations/I11g/22.png) ／ [F156](../../assets/v6_retake_assets/iterations/I11g/23.png) ／ [F179](../../assets/v6_retake_assets/iterations/I11g/24.png) ／ [F184](../../assets/v6_retake_assets/iterations/I11g/25.png) ／ [F197](../../assets/v6_retake_assets/iterations/I11g/26.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I11g/metrics.json)

[独立審査](I11g.md)　中央の縦溝と右支柱を保ち、左下の三角面の接線だけを補正する

## I02h　草地からの反射と上腕の縫い目　FAIL

F639、655の投げ手が自然な明るさに戻り、肌と革を分けて追える。上腕の局所交差も解消。F654〜656の先行者の腰革が薄く、マンモスの耳側の毛の厚みが読みにくい

nanolize　craft・camlike・contact。照明の比較は統合版の同一画角を固定し、旧追走の画角との違いも別組で提示。

[F639](../../assets/v6_retake_assets/iterations/I02h/01.png) ／ [F654](../../assets/v6_retake_assets/iterations/I02h/02.png) ／ [F655](../../assets/v6_retake_assets/iterations/I02h/03.png) ／ [F656](../../assets/v6_retake_assets/iterations/I02h/04.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02h/05.png) ／ [F687](../../assets/v6_retake_assets/iterations/I02h/06.png) ／ [F688](../../assets/v6_retake_assets/iterations/I02h/07.png) ／ [F541](../../assets/v6_retake_assets/iterations/I02h/08.png) ／ [F600](../../assets/v6_retake_assets/iterations/I02h/09.png) ／ [F612](../../assets/v6_retake_assets/iterations/I02h/10.png) ／ [F624](../../assets/v6_retake_assets/iterations/I02h/11.png) ／ [F639](../../assets/v6_retake_assets/iterations/I02h/12.png) ／ [F649](../../assets/v6_retake_assets/iterations/I02h/13.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02h/14.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I02h/metrics.json)

[独立審査](I02h.md)　腰革に厚みと反りをつけ、耳際の短い毛に逆光の差を付ける。主役の毛皮の投影を広い範囲で検査する

## I03g　示指根元の曲面と手首の接線　FAIL

F688と688.125の対柄速度段差を抑えた。示指根元の折れ角は17.42→7.72度。F687.375から指が離れ、掌だけで柄を固定したまま約5.5m/s加速する。母指の爪の先が淡い

nanolize　craft・motion・contact。爪の巻き込みと示指根元を造形し、手首と柄を別々に1/64コマで測定。

[F639](../../assets/v6_retake_assets/iterations/I03g/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03g/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03g/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03g/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03g/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03g/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03g/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03g/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03g/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03g/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03g/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03g/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03g/13.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03g/metrics.json)

[独立審査](I03g.md)　加速の最後まで示指と母指で押し、柄から離れる間隔を改める。母指の爪先と側縁を分ける

## I04f　投擲前の胸のひねりと右肘の先行　FAIL

F672〜678の上腕の見え幅を16→33px、肘の投影差を0.07→20.88pxに拡大。持ち替え端の速度の跳びを3.598→0.049m/sへ軽減した。

nanolize Blender の動きの弧、節ごとの遅れと多視点比較。

[F655](../../assets/v6_retake_assets/iterations/I04f/01.png) ／ [F664](../../assets/v6_retake_assets/iterations/I04f/02.png) ／ [F672](../../assets/v6_retake_assets/iterations/I04f/03.png) ／ [F675](../../assets/v6_retake_assets/iterations/I04f/04.png) ／ [F676](../../assets/v6_retake_assets/iterations/I04f/05.png) ／ [F677](../../assets/v6_retake_assets/iterations/I04f/06.png) ／ [F678](../../assets/v6_retake_assets/iterations/I04f/07.png) ／ [F679](../../assets/v6_retake_assets/iterations/I04f/08.png) ／ [F680](../../assets/v6_retake_assets/iterations/I04f/09.png) ／ [F681](../../assets/v6_retake_assets/iterations/I04f/10.png) ／ [F682](../../assets/v6_retake_assets/iterations/I04f/11.png) ／ [F683](../../assets/v6_retake_assets/iterations/I04f/12.png) ／ [F684](../../assets/v6_retake_assets/iterations/I04f/13.png) ／ [F685](../../assets/v6_retake_assets/iterations/I04f/14.png) ／ [F686](../../assets/v6_retake_assets/iterations/I04f/15.png) ／ [F687](../../assets/v6_retake_assets/iterations/I04f/16.png) ／ [F688](../../assets/v6_retake_assets/iterations/I04f/17.png) ／ [F689](../../assets/v6_retake_assets/iterations/I04f/18.png) ／ [F690](../../assets/v6_retake_assets/iterations/I04f/19.png) ／ [F691](../../assets/v6_retake_assets/iterations/I04f/20.png) ／ [F692](../../assets/v6_retake_assets/iterations/I04f/21.png) ／ [F693](../../assets/v6_retake_assets/iterations/I04f/22.png) ／ [F694](../../assets/v6_retake_assets/iterations/I04f/23.png) ／ [F695](../../assets/v6_retake_assets/iterations/I04f/24.png) ／ [F675　profile](../../assets/v6_retake_assets/iterations/I04f/25.png) ／ [F678　profile](../../assets/v6_retake_assets/iterations/I04f/26.png) ／ [F680　profile](../../assets/v6_retake_assets/iterations/I04f/27.png) ／ [F682　profile](../../assets/v6_retake_assets/iterations/I04f/28.png) ／ [F684　profile](../../assets/v6_retake_assets/iterations/I04f/29.png) ／ [F685　profile](../../assets/v6_retake_assets/iterations/I04f/30.png) ／ [F687　profile](../../assets/v6_retake_assets/iterations/I04f/31.png) ／ [F688　profile](../../assets/v6_retake_assets/iterations/I04f/32.png) ／ [F689　profile](../../assets/v6_retake_assets/iterations/I04f/33.png) ／ [F690　profile](../../assets/v6_retake_assets/iterations/I04f/34.png) ／ [F691　profile](../../assets/v6_retake_assets/iterations/I04f/35.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I04f/metrics.json)

[独立審査](I04f.md)　離手時の手首が肘に68.7mm遅れる。左膝の沈みを抑えて肩を引き、肘の加速を早める。

## I06k　真鍮の引き鎖に中空の玉と連結軸を組む　PASS

41玉に受け穴と頭付きの連結軸を付け、接写y310で軸の幅を7.121→2.023pxに変更。玉底の二重反射が細い陰に変化した。

nanolize Blender の実寸加工・映り込みの分離・マクロでの形状確認。

[F120](../../assets/v6_retake_assets/iterations/I06k/01.png) ／ [F230](../../assets/v6_retake_assets/iterations/I06k/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I06k/03.png) ／ [F120　rose](../../assets/v6_retake_assets/iterations/I06k/04.png) ／ [F120　neck](../../assets/v6_retake_assets/iterations/I06k/05.png) ／ [F120　lamp](../../assets/v6_retake_assets/iterations/I06k/06.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I06k/metrics.json)

[独立審査](I06k.md)　本番では手と髪の輪郭、月光と局所光の移り方を確認する。

## I01l　葉の縁の透過光と奥の穂の分岐を作り直す　FAIL

510株5,608枚で乾き・厚み・色素に応じて透過と反射を変更。F536で奥の枝と茎の隙間は最大4.461→0.00133mm。

nanolize Blender の葉の透過と表面の粗さ、実寸の断面、画素ごとの遮蔽と多視点での検査。

[F391](../../assets/v6_retake_assets/iterations/I01l/01.png) ／ [F397](../../assets/v6_retake_assets/iterations/I01l/02.png) ／ [F421](../../assets/v6_retake_assets/iterations/I01l/03.png) ／ [F437](../../assets/v6_retake_assets/iterations/I01l/04.png) ／ [F451](../../assets/v6_retake_assets/iterations/I01l/05.png) ／ [F470](../../assets/v6_retake_assets/iterations/I01l/06.png) ／ [F498](../../assets/v6_retake_assets/iterations/I01l/07.png) ／ [F522](../../assets/v6_retake_assets/iterations/I01l/08.png) ／ [F536](../../assets/v6_retake_assets/iterations/I01l/09.png) ／ [F538](../../assets/v6_retake_assets/iterations/I01l/10.png) ／ [F539](../../assets/v6_retake_assets/iterations/I01l/11.png) ／ [F540](../../assets/v6_retake_assets/iterations/I01l/12.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01l/13.png) ／ [F542](../../assets/v6_retake_assets/iterations/I01l/14.png) ／ [F543](../../assets/v6_retake_assets/iterations/I01l/15.png) ／ [F544](../../assets/v6_retake_assets/iterations/I01l/16.png) ／ [F545](../../assets/v6_retake_assets/iterations/I01l/17.png) ／ [F537　side](../../assets/v6_retake_assets/iterations/I01l/18.png) ／ [F538　side](../../assets/v6_retake_assets/iterations/I01l/19.png) ／ [F539　side](../../assets/v6_retake_assets/iterations/I01l/20.png) ／ [F540　side](../../assets/v6_retake_assets/iterations/I01l/21.png) ／ [F541　side](../../assets/v6_retake_assets/iterations/I01l/22.png) ／ [F542　side](../../assets/v6_retake_assets/iterations/I01l/23.png) ／ [F543　side](../../assets/v6_retake_assets/iterations/I01l/24.png) ／ [F544　side](../../assets/v6_retake_assets/iterations/I01l/25.png) ／ [F545　side](../../assets/v6_retake_assets/iterations/I01l/26.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I01l/metrics.json)

[独立審査](I01l.md)　F451・498の主穂右下に黄土色の平たい葉の帯が残る。合焦する全域で葉の物性と法線を揃える。

## I11h　中央窓の柱の目地を保ち鋲の外周を研ぐ　FAIL

研磨面の法線を左下の共有辺だけに限定。F179の溝の最小明度は114→43、F156は127→61。左右に並んだ角張った影を縮小。

nanolize Blender の接写での法線・反射分離、視線から投影面を逆算して照合。

[F156](../../assets/v6_retake_assets/iterations/I11h/01.png) ／ [F179](../../assets/v6_retake_assets/iterations/I11h/02.png) ／ [F180](../../assets/v6_retake_assets/iterations/I11h/03.png) ／ [F184](../../assets/v6_retake_assets/iterations/I11h/04.png) ／ [F197](../../assets/v6_retake_assets/iterations/I11h/05.png) ／ [F204](../../assets/v6_retake_assets/iterations/I11h/06.png) ／ [F0](../../assets/v6_retake_assets/iterations/I11h/07.png) ／ [F1](../../assets/v6_retake_assets/iterations/I11h/08.png) ／ [F94](../../assets/v6_retake_assets/iterations/I11h/09.png) ／ [F115](../../assets/v6_retake_assets/iterations/I11h/10.png) ／ [F116](../../assets/v6_retake_assets/iterations/I11h/11.png) ／ [F176](../../assets/v6_retake_assets/iterations/I11h/12.png) ／ [F181](../../assets/v6_retake_assets/iterations/I11h/13.png) ／ [F182](../../assets/v6_retake_assets/iterations/I11h/14.png) ／ [F183](../../assets/v6_retake_assets/iterations/I11h/15.png) ／ [F185](../../assets/v6_retake_assets/iterations/I11h/16.png) ／ [F190](../../assets/v6_retake_assets/iterations/I11h/17.png) ／ [F212](../../assets/v6_retake_assets/iterations/I11h/18.png) ／ [F219](../../assets/v6_retake_assets/iterations/I11h/19.png) ／ [F232](../../assets/v6_retake_assets/iterations/I11h/20.png) ／ [F304](../../assets/v6_retake_assets/iterations/I11h/21.png) ／ [F555](../../assets/v6_retake_assets/iterations/I11h/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I11h/metrics.json)

[独立審査](I11h.md)　左鋲の真下に小さいV形の陰が残る。素地の色と粗さ、白色灯の丸みと台座を改善する。

## I07g　顎を上げる目線、鉛筆の離れと止めた線の先　FAIL

線の中央1.05mmから抜きの先端0.247mmへ細めた。芯と小指の離れは分かれ、首の回転も先行した。1,968時点の接触検査と54組の画像で比較。

nanolize Blender の先行動作と末端の追従、接触と手元の固定別角度。

[F130](../../assets/v6_retake_assets/iterations/I07g/01.png) ／ [F134](../../assets/v6_retake_assets/iterations/I07g/02.png) ／ [F138](../../assets/v6_retake_assets/iterations/I07g/03.png) ／ [F144](../../assets/v6_retake_assets/iterations/I07g/04.png) ／ [F150](../../assets/v6_retake_assets/iterations/I07g/05.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07g/06.png) ／ [F308](../../assets/v6_retake_assets/iterations/I07g/07.png) ／ [F309](../../assets/v6_retake_assets/iterations/I07g/08.png) ／ [F310](../../assets/v6_retake_assets/iterations/I07g/09.png) ／ [F311](../../assets/v6_retake_assets/iterations/I07g/10.png) ／ [F312](../../assets/v6_retake_assets/iterations/I07g/11.png) ／ [F313](../../assets/v6_retake_assets/iterations/I07g/12.png) ／ [F314](../../assets/v6_retake_assets/iterations/I07g/13.png) ／ [F315](../../assets/v6_retake_assets/iterations/I07g/14.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07g/15.png) ／ [F130　profile](../../assets/v6_retake_assets/iterations/I07g/16.png) ／ [F134　profile](../../assets/v6_retake_assets/iterations/I07g/17.png) ／ [F138　profile](../../assets/v6_retake_assets/iterations/I07g/18.png) ／ [F144　profile](../../assets/v6_retake_assets/iterations/I07g/19.png) ／ [F150　profile](../../assets/v6_retake_assets/iterations/I07g/20.png) ／ [F130　regard](../../assets/v6_retake_assets/iterations/I07g/21.png) ／ [F134　regard](../../assets/v6_retake_assets/iterations/I07g/22.png) ／ [F138　regard](../../assets/v6_retake_assets/iterations/I07g/23.png) ／ [F144　regard](../../assets/v6_retake_assets/iterations/I07g/24.png) ／ [F150　regard](../../assets/v6_retake_assets/iterations/I07g/25.png) ／ [F307　lift](../../assets/v6_retake_assets/iterations/I07g/26.png) ／ [F308　lift](../../assets/v6_retake_assets/iterations/I07g/27.png) ／ [F309　lift](../../assets/v6_retake_assets/iterations/I07g/28.png) ／ [F310　lift](../../assets/v6_retake_assets/iterations/I07g/29.png) ／ [F311　lift](../../assets/v6_retake_assets/iterations/I07g/30.png) ／ [F312　lift](../../assets/v6_retake_assets/iterations/I07g/31.png) ／ [F313　lift](../../assets/v6_retake_assets/iterations/I07g/32.png) ／ [F314　lift](../../assets/v6_retake_assets/iterations/I07g/33.png) ／ [F315　lift](../../assets/v6_retake_assets/iterations/I07g/34.png) ／ [F305　finish](../../assets/v6_retake_assets/iterations/I07g/35.png) ／ [F307　finish](../../assets/v6_retake_assets/iterations/I07g/36.png) ／ [F312　finish](../../assets/v6_retake_assets/iterations/I07g/37.png) ／ [F315　finish](../../assets/v6_retake_assets/iterations/I07g/38.png) ／ [F325　finish](../../assets/v6_retake_assets/iterations/I07g/39.png) ／ [F325　trace](../../assets/v6_retake_assets/iterations/I07g/40.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07g/41.png) ／ [F17](../../assets/v6_retake_assets/iterations/I07g/42.png) ／ [F110](../../assets/v6_retake_assets/iterations/I07g/43.png) ／ [F120](../../assets/v6_retake_assets/iterations/I07g/44.png) ／ [F136](../../assets/v6_retake_assets/iterations/I07g/45.png) ／ [F137](../../assets/v6_retake_assets/iterations/I07g/46.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07g/47.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07g/48.png) ／ [F285](../../assets/v6_retake_assets/iterations/I07g/49.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07g/50.png) ／ [F318](../../assets/v6_retake_assets/iterations/I07g/51.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07g/52.png) ／ [F360](../../assets/v6_retake_assets/iterations/I07g/53.png) ／ [F365](../../assets/v6_retake_assets/iterations/I07g/54.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07g/metrics.json)

[独立審査](I07g.md)　頭と肩の上昇半量の差は0.26コマ。視線を月から紙へ移す追従と定規側の指の緩みを作る。

## I08k　飛沫の放出時の圧力と排炎の押しを積分　FAIL

放出時点の噴射圧と飛行中の外力を別々に解いた。F405で一次飛沫6,491粒中、位置と速度の鉛直方向が逆のものは262→0。20コマで550,255粒の露光入力が計算と一致。

nanolize Blender の実寸弾道とシャッター中の速度検証、同じ種とカメラの対照撮影。

[F405](../../assets/v6_retake_assets/iterations/I08k/01.png) ／ [F344](../../assets/v6_retake_assets/iterations/I08k/02.png) ／ [F345](../../assets/v6_retake_assets/iterations/I08k/03.png) ／ [F348](../../assets/v6_retake_assets/iterations/I08k/04.png) ／ [F355](../../assets/v6_retake_assets/iterations/I08k/05.png) ／ [F358](../../assets/v6_retake_assets/iterations/I08k/06.png) ／ [F478](../../assets/v6_retake_assets/iterations/I08k/07.png) ／ [F505](../../assets/v6_retake_assets/iterations/I08k/08.png) ／ [F689](../../assets/v6_retake_assets/iterations/I08k/09.png) ／ [F714](../../assets/v6_retake_assets/iterations/I08k/10.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08k/metrics.json)

[独立審査](I08k.md)　F405で支持腕の内部に中心がある一次飛沫51粒を検出。最初の金属面との接触で弾道を打ち切り、再出現も検査する。

## I01m　逆光で重なる穂と草の密度をそろえる　PASS

刈り残しのような帯を生んだ奥行き別の間引きを改め、59,230本の草に同じ風と接触計算を適用。F451・498で主穂右下の平たい帯と山際の浮きが消えた。

nanolize Blender の焦点面の密度、逆光と地面の接触を本画角と検査側面で比較。

[F391](../../assets/v6_retake_assets/iterations/I01m/01.png) ／ [F397](../../assets/v6_retake_assets/iterations/I01m/02.png) ／ [F421](../../assets/v6_retake_assets/iterations/I01m/03.png) ／ [F437](../../assets/v6_retake_assets/iterations/I01m/04.png) ／ [F451](../../assets/v6_retake_assets/iterations/I01m/05.png) ／ [F470](../../assets/v6_retake_assets/iterations/I01m/06.png) ／ [F498](../../assets/v6_retake_assets/iterations/I01m/07.png) ／ [F522](../../assets/v6_retake_assets/iterations/I01m/08.png) ／ [F536](../../assets/v6_retake_assets/iterations/I01m/09.png) ／ [F538](../../assets/v6_retake_assets/iterations/I01m/10.png) ／ [F539](../../assets/v6_retake_assets/iterations/I01m/11.png) ／ [F540](../../assets/v6_retake_assets/iterations/I01m/12.png) ／ [F541](../../assets/v6_retake_assets/iterations/I01m/13.png) ／ [F542](../../assets/v6_retake_assets/iterations/I01m/14.png) ／ [F543](../../assets/v6_retake_assets/iterations/I01m/15.png) ／ [F544](../../assets/v6_retake_assets/iterations/I01m/16.png) ／ [F545](../../assets/v6_retake_assets/iterations/I01m/17.png) ／ [F537　side](../../assets/v6_retake_assets/iterations/I01m/18.png) ／ [F538　side](../../assets/v6_retake_assets/iterations/I01m/19.png) ／ [F539　side](../../assets/v6_retake_assets/iterations/I01m/20.png) ／ [F540　side](../../assets/v6_retake_assets/iterations/I01m/21.png) ／ [F541　side](../../assets/v6_retake_assets/iterations/I01m/22.png) ／ [F542　side](../../assets/v6_retake_assets/iterations/I01m/23.png) ／ [F543　side](../../assets/v6_retake_assets/iterations/I01m/24.png) ／ [F544　side](../../assets/v6_retake_assets/iterations/I01m/25.png) ／ [F545　side](../../assets/v6_retake_assets/iterations/I01m/26.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I01m/metrics.json)

[独立審査](I01m.md)　全長では初めの5拍を、音入れ後に足音と縦振動の同期を確認する。

## I02i　把持した革の折り返しと耳の冬毛、遊脚の補間　FAIL

折り返しの厚みを9.86→12.02mmにして斜めの溝を解消。耳に7,662本を加え、先行者の右腿の補間で1/1024コマ当たりの飛びを1.49→0.02pxに抑えた。

nanolize Blender の逆光リムと厚み、露光内の動きと遮蔽を同じ光源で検証。

[F541](../../assets/v6_retake_assets/iterations/I02i/01.png) ／ [F600](../../assets/v6_retake_assets/iterations/I02i/02.png) ／ [F612](../../assets/v6_retake_assets/iterations/I02i/03.png) ／ [F624](../../assets/v6_retake_assets/iterations/I02i/04.png) ／ [F639](../../assets/v6_retake_assets/iterations/I02i/05.png) ／ [F649](../../assets/v6_retake_assets/iterations/I02i/06.png) ／ [F654](../../assets/v6_retake_assets/iterations/I02i/07.png) ／ [F655](../../assets/v6_retake_assets/iterations/I02i/08.png) ／ [F656](../../assets/v6_retake_assets/iterations/I02i/09.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02i/10.png) ／ [F687](../../assets/v6_retake_assets/iterations/I02i/11.png) ／ [F688](../../assets/v6_retake_assets/iterations/I02i/12.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I02i/metrics.json)

[独立審査](I02i.md)　F612・639・655で耳が滑らかな塊に見える。長さ・傾きの異なる束で縁を崩し、腰革の先端を腿に沿わせる。

## I03h　投げ切る直前まで示指と母指の腹で挟む　FAIL

示指がほどける角度と柄を離れる距離を分けた。離手時の対向角は172.57°、柄の0.5mm以内に示指29.69mm²と母指41.2mm²が残る。母指の爪先に光を戻した。

nanolize Blender の握りの接地検証。手のひら側と軸の両端からの接写を併用。

[F639](../../assets/v6_retake_assets/iterations/I03h/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03h/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03h/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03h/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03h/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03h/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03h/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03h/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03h/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03h/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03h/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03h/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03h/13.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03h/metrics.json)

[独立審査](I03h.md)　握りを開くと示指の同じ爪の面積が81.99→122.61mm²に増える。爪を末節と一体にして動かす。

## I04g　踏み込む左足で重心を受け、鎖骨から前へ振る　FAIL

左すねの前傾を48.2→20.2°に減らし、肘が手首より35.9ms先に速度の頂点を迎えるようにした。離手で手首と肘の投影の横方向の差は−4.9→−0.5px。

nanolize の運動の重さと時間差、Blenderの実寸リグの側面と本画角を実写と照合。

[F655](../../assets/v6_retake_assets/iterations/I04g/01.png) ／ [F664](../../assets/v6_retake_assets/iterations/I04g/02.png) ／ [F672](../../assets/v6_retake_assets/iterations/I04g/03.png) ／ [F675](../../assets/v6_retake_assets/iterations/I04g/04.png) ／ [F676](../../assets/v6_retake_assets/iterations/I04g/05.png) ／ [F677](../../assets/v6_retake_assets/iterations/I04g/06.png) ／ [F678](../../assets/v6_retake_assets/iterations/I04g/07.png) ／ [F679](../../assets/v6_retake_assets/iterations/I04g/08.png) ／ [F680](../../assets/v6_retake_assets/iterations/I04g/09.png) ／ [F681](../../assets/v6_retake_assets/iterations/I04g/10.png) ／ [F682](../../assets/v6_retake_assets/iterations/I04g/11.png) ／ [F683](../../assets/v6_retake_assets/iterations/I04g/12.png) ／ [F684](../../assets/v6_retake_assets/iterations/I04g/13.png) ／ [F685](../../assets/v6_retake_assets/iterations/I04g/14.png) ／ [F686](../../assets/v6_retake_assets/iterations/I04g/15.png) ／ [F687](../../assets/v6_retake_assets/iterations/I04g/16.png) ／ [F688](../../assets/v6_retake_assets/iterations/I04g/17.png) ／ [F689](../../assets/v6_retake_assets/iterations/I04g/18.png) ／ [F690](../../assets/v6_retake_assets/iterations/I04g/19.png) ／ [F691](../../assets/v6_retake_assets/iterations/I04g/20.png) ／ [F692](../../assets/v6_retake_assets/iterations/I04g/21.png) ／ [F693](../../assets/v6_retake_assets/iterations/I04g/22.png) ／ [F694](../../assets/v6_retake_assets/iterations/I04g/23.png) ／ [F695](../../assets/v6_retake_assets/iterations/I04g/24.png) ／ [F675　profile](../../assets/v6_retake_assets/iterations/I04g/25.png) ／ [F678　profile](../../assets/v6_retake_assets/iterations/I04g/26.png) ／ [F680　profile](../../assets/v6_retake_assets/iterations/I04g/27.png) ／ [F682　profile](../../assets/v6_retake_assets/iterations/I04g/28.png) ／ [F684　profile](../../assets/v6_retake_assets/iterations/I04g/29.png) ／ [F685　profile](../../assets/v6_retake_assets/iterations/I04g/30.png) ／ [F687　profile](../../assets/v6_retake_assets/iterations/I04g/31.png) ／ [F688　profile](../../assets/v6_retake_assets/iterations/I04g/32.png) ／ [F689　profile](../../assets/v6_retake_assets/iterations/I04g/33.png) ／ [F690　profile](../../assets/v6_retake_assets/iterations/I04g/34.png) ／ [F691　profile](../../assets/v6_retake_assets/iterations/I04g/35.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I04g/metrics.json)

[独立審査](I04g.md)　手首が離手時にまだ肘より52.8mm後ろ。柄と手を一緒に前へ送り、投げ終わる前に腕を伸ばす。

## I11i　船外の鋲を旋削し、白色灯と計器周りを組み直す　FAIL

輪郭12分割の灯体を周囲128分割の乳白カバーと押さえ輪にした。窓周囲も外周9本を含む15本の鋲に組み直した。F179の反射奥の明暗幅は10.72→36.01。F205〜211はv5原板と比較。

nanolize Blender の曲率、細い縁の反射、隣り合う素材の接触と発光タイミングを実寸比較。

[F156](../../assets/v6_retake_assets/iterations/I11i/01.png) ／ [F179](../../assets/v6_retake_assets/iterations/I11i/02.png) ／ [F180](../../assets/v6_retake_assets/iterations/I11i/03.png) ／ [F184](../../assets/v6_retake_assets/iterations/I11i/04.png) ／ [F197](../../assets/v6_retake_assets/iterations/I11i/05.png) ／ [F204](../../assets/v6_retake_assets/iterations/I11i/06.png) ／ [F0](../../assets/v6_retake_assets/iterations/I11i/07.png) ／ [F1](../../assets/v6_retake_assets/iterations/I11i/08.png) ／ [F94](../../assets/v6_retake_assets/iterations/I11i/09.png) ／ [F115](../../assets/v6_retake_assets/iterations/I11i/10.png) ／ [F116](../../assets/v6_retake_assets/iterations/I11i/11.png) ／ [F176](../../assets/v6_retake_assets/iterations/I11i/12.png) ／ [F181](../../assets/v6_retake_assets/iterations/I11i/13.png) ／ [F182](../../assets/v6_retake_assets/iterations/I11i/14.png) ／ [F183](../../assets/v6_retake_assets/iterations/I11i/15.png) ／ [F185](../../assets/v6_retake_assets/iterations/I11i/16.png) ／ [F190](../../assets/v6_retake_assets/iterations/I11i/17.png) ／ [F212](../../assets/v6_retake_assets/iterations/I11i/18.png) ／ [F219](../../assets/v6_retake_assets/iterations/I11i/19.png) ／ [F232](../../assets/v6_retake_assets/iterations/I11i/20.png) ／ [F304](../../assets/v6_retake_assets/iterations/I11i/21.png) ／ [F555](../../assets/v6_retake_assets/iterations/I11i/22.png) ／ [F205](../../assets/v6_retake_assets/iterations/I11i/23.png) ／ [F206](../../assets/v6_retake_assets/iterations/I11i/24.png) ／ [F207](../../assets/v6_retake_assets/iterations/I11i/25.png) ／ [F208](../../assets/v6_retake_assets/iterations/I11i/26.png) ／ [F209](../../assets/v6_retake_assets/iterations/I11i/27.png) ／ [F210](../../assets/v6_retake_assets/iterations/I11i/28.png) ／ [F211](../../assets/v6_retake_assets/iterations/I11i/29.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I11i/metrics.json)

[独立審査](I11i.md)　点灯ピークで白飛びし、F184〜190で左下の座金直下に三角形の影が残る。発光面の透過と、鋲・座面・受ける光を個別に検査する。

## I07h　月から紙へ眼球を送り、首の動きに肩を遅らせる　FAIL

首の運動を分離。頭から肩までの上昇の時間差は0.26→2.00コマ。F138で手前の虹彩を眼裂の中で右9.49px、下3.05px移した。中指と親指の抜重を1.84コマずらした。

nanolize の目線、芝居の時間差、道具と手の接地を同じレンズと別角度の接写で検査。

[F17](../../assets/v6_retake_assets/iterations/I07h/01.png) ／ [F110](../../assets/v6_retake_assets/iterations/I07h/02.png) ／ [F120](../../assets/v6_retake_assets/iterations/I07h/03.png) ／ [F130](../../assets/v6_retake_assets/iterations/I07h/04.png) ／ [F134](../../assets/v6_retake_assets/iterations/I07h/05.png) ／ [F136](../../assets/v6_retake_assets/iterations/I07h/06.png) ／ [F137](../../assets/v6_retake_assets/iterations/I07h/07.png) ／ [F138](../../assets/v6_retake_assets/iterations/I07h/08.png) ／ [F144](../../assets/v6_retake_assets/iterations/I07h/09.png) ／ [F150](../../assets/v6_retake_assets/iterations/I07h/10.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07h/11.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07h/12.png) ／ [F285](../../assets/v6_retake_assets/iterations/I07h/13.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07h/14.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07h/15.png) ／ [F309](../../assets/v6_retake_assets/iterations/I07h/16.png) ／ [F311](../../assets/v6_retake_assets/iterations/I07h/17.png) ／ [F313](../../assets/v6_retake_assets/iterations/I07h/18.png) ／ [F315](../../assets/v6_retake_assets/iterations/I07h/19.png) ／ [F318](../../assets/v6_retake_assets/iterations/I07h/20.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07h/21.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07h/22.png) ／ [F365](../../assets/v6_retake_assets/iterations/I07h/23.png) ／ [F130　profile](../../assets/v6_retake_assets/iterations/I07h/24.png) ／ [F134　profile](../../assets/v6_retake_assets/iterations/I07h/25.png) ／ [F138　profile](../../assets/v6_retake_assets/iterations/I07h/26.png) ／ [F144　profile](../../assets/v6_retake_assets/iterations/I07h/27.png) ／ [F150　profile](../../assets/v6_retake_assets/iterations/I07h/28.png) ／ [F130　regard](../../assets/v6_retake_assets/iterations/I07h/29.png) ／ [F134　regard](../../assets/v6_retake_assets/iterations/I07h/30.png) ／ [F138　regard](../../assets/v6_retake_assets/iterations/I07h/31.png) ／ [F144　regard](../../assets/v6_retake_assets/iterations/I07h/32.png) ／ [F150　regard](../../assets/v6_retake_assets/iterations/I07h/33.png) ／ [F307　lift](../../assets/v6_retake_assets/iterations/I07h/34.png) ／ [F310　lift](../../assets/v6_retake_assets/iterations/I07h/35.png) ／ [F312　lift](../../assets/v6_retake_assets/iterations/I07h/36.png) ／ [F315　lift](../../assets/v6_retake_assets/iterations/I07h/37.png) ／ [F325　trace](../../assets/v6_retake_assets/iterations/I07h/38.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07h/39.png) ／ [F132](../../assets/v6_retake_assets/iterations/I07h/40.png) ／ [F140](../../assets/v6_retake_assets/iterations/I07h/41.png) ／ [F146](../../assets/v6_retake_assets/iterations/I07h/42.png) ／ [F156](../../assets/v6_retake_assets/iterations/I07h/43.png) ／ [F165](../../assets/v6_retake_assets/iterations/I07h/44.png) ／ [F140　regard](../../assets/v6_retake_assets/iterations/I07h/45.png) ／ [F156　regard](../../assets/v6_retake_assets/iterations/I07h/46.png) ／ [F165　regard](../../assets/v6_retake_assets/iterations/I07h/47.png) ／ [F270　anchor](../../assets/v6_retake_assets/iterations/I07h/48.png) ／ [F290　anchor](../../assets/v6_retake_assets/iterations/I07h/49.png) ／ [F307　anchor](../../assets/v6_retake_assets/iterations/I07h/50.png) ／ [F315　anchor](../../assets/v6_retake_assets/iterations/I07h/51.png) ／ [F325　anchor](../../assets/v6_retake_assets/iterations/I07h/52.png) ／ [F350　anchor](../../assets/v6_retake_assets/iterations/I07h/53.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07h/metrics.json)

[独立審査](I07h.md)　F150で顎と左親指の輪郭が2.24pxまで再接近。左手を早く下ろし、F315〜325で示指を支点に手首も返す。

## I08l　噴流が支持腕に達する最初の時刻を求め、露光中に接触した水滴を止める　FAIL

4本の支持腕20部品に対し、一次6,880軌道と床へ向かう746軌道に吸収を設定した。指摘420点の貫通と同じ周期内での再出現は0。新撮影の水滴入力も全数照合した。

nanolize Blender の実寸衝突、モーションブラーと粒の一生を照合。交差点の指摘を元の弾道に戻して再検査。

[F405](../../assets/v6_retake_assets/iterations/I08l/01.png) ／ [F355](../../assets/v6_retake_assets/iterations/I08l/02.png) ／ [F345](../../assets/v6_retake_assets/iterations/I08l/03.png) ／ [F348](../../assets/v6_retake_assets/iterations/I08l/04.png) ／ [F358](../../assets/v6_retake_assets/iterations/I08l/05.png) ／ [F403](../../assets/v6_retake_assets/iterations/I08l/06.png) ／ [F404](../../assets/v6_retake_assets/iterations/I08l/07.png) ／ [F406](../../assets/v6_retake_assets/iterations/I08l/08.png) ／ [F407](../../assets/v6_retake_assets/iterations/I08l/09.png) ／ [F111](../../assets/v6_retake_assets/iterations/I08l/10.png) ／ [F219](../../assets/v6_retake_assets/iterations/I08l/11.png) ／ [F344](../../assets/v6_retake_assets/iterations/I08l/12.png) ／ [F460](../../assets/v6_retake_assets/iterations/I08l/13.png) ／ [F478](../../assets/v6_retake_assets/iterations/I08l/14.png) ／ [F505](../../assets/v6_retake_assets/iterations/I08l/15.png) ／ [F656](../../assets/v6_retake_assets/iterations/I08l/16.png) ／ [F689](../../assets/v6_retake_assets/iterations/I08l/17.png) ／ [F714](../../assets/v6_retake_assets/iterations/I08l/18.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08l/metrics.json)

[独立審査](I08l.md)　F405で一次飛沫20,076粒のうち48粒が発射塔を貫通。腕に限った計算を改め、固定設備と機体を含む最初の接触を調べる。

## I02j　風を受ける耳と走者の腰革　FAIL

足首を横切る明線3本を消し、腿が腰革の先を最大20.82mm押し出す動きを加えた。耳の毛251本を4房に分けると、逆光で爪に似た輪郭が残った。

nanolize Blender の毛の密度と逆光、脚と革の重なりを実寸・同露光で確認。

[F541](../../assets/v6_retake_assets/iterations/I02j/01.png) ／ [F600](../../assets/v6_retake_assets/iterations/I02j/02.png) ／ [F612](../../assets/v6_retake_assets/iterations/I02j/03.png) ／ [F624](../../assets/v6_retake_assets/iterations/I02j/04.png) ／ [F639](../../assets/v6_retake_assets/iterations/I02j/05.png) ／ [F649](../../assets/v6_retake_assets/iterations/I02j/06.png) ／ [F654](../../assets/v6_retake_assets/iterations/I02j/07.png) ／ [F655](../../assets/v6_retake_assets/iterations/I02j/08.png) ／ [F656](../../assets/v6_retake_assets/iterations/I02j/09.png) ／ [F657](../../assets/v6_retake_assets/iterations/I02j/10.png) ／ [F658](../../assets/v6_retake_assets/iterations/I02j/11.png) ／ [F662](../../assets/v6_retake_assets/iterations/I02j/12.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02j/13.png) ／ [F687](../../assets/v6_retake_assets/iterations/I02j/14.png) ／ [F688](../../assets/v6_retake_assets/iterations/I02j/15.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I02j/metrics.json)

[独立審査](I02j.md)　房の数、幅、流れる方向と毛先の長さをばらす。

## I04h　肘を先に運び、離手までに手を追い越させる　FAIL

離手時の手首が肘の52.78mm後ろから54.24mm前へ出た。前脚を維持し、左袖の交差も修正。肘内角が167.6→136.7→154.4°と折り返した。

nanolize の動作の予備、追従と慣性。側面と本画角の露光、3Dでの関節速度を照合。

[F655](../../assets/v6_retake_assets/iterations/I04h/01.png) ／ [F664](../../assets/v6_retake_assets/iterations/I04h/02.png) ／ [F672](../../assets/v6_retake_assets/iterations/I04h/03.png) ／ [F675](../../assets/v6_retake_assets/iterations/I04h/04.png) ／ [F676](../../assets/v6_retake_assets/iterations/I04h/05.png) ／ [F677](../../assets/v6_retake_assets/iterations/I04h/06.png) ／ [F678](../../assets/v6_retake_assets/iterations/I04h/07.png) ／ [F679](../../assets/v6_retake_assets/iterations/I04h/08.png) ／ [F680](../../assets/v6_retake_assets/iterations/I04h/09.png) ／ [F681](../../assets/v6_retake_assets/iterations/I04h/10.png) ／ [F682](../../assets/v6_retake_assets/iterations/I04h/11.png) ／ [F683](../../assets/v6_retake_assets/iterations/I04h/12.png) ／ [F684](../../assets/v6_retake_assets/iterations/I04h/13.png) ／ [F685](../../assets/v6_retake_assets/iterations/I04h/14.png) ／ [F686](../../assets/v6_retake_assets/iterations/I04h/15.png) ／ [F687](../../assets/v6_retake_assets/iterations/I04h/16.png) ／ [F688](../../assets/v6_retake_assets/iterations/I04h/17.png) ／ [F689](../../assets/v6_retake_assets/iterations/I04h/18.png) ／ [F690](../../assets/v6_retake_assets/iterations/I04h/19.png) ／ [F691](../../assets/v6_retake_assets/iterations/I04h/20.png) ／ [F692](../../assets/v6_retake_assets/iterations/I04h/21.png) ／ [F693](../../assets/v6_retake_assets/iterations/I04h/22.png) ／ [F694](../../assets/v6_retake_assets/iterations/I04h/23.png) ／ [F695](../../assets/v6_retake_assets/iterations/I04h/24.png) ／ [F675　profile](../../assets/v6_retake_assets/iterations/I04h/25.png) ／ [F678　profile](../../assets/v6_retake_assets/iterations/I04h/26.png) ／ [F680　profile](../../assets/v6_retake_assets/iterations/I04h/27.png) ／ [F682　profile](../../assets/v6_retake_assets/iterations/I04h/28.png) ／ [F684　profile](../../assets/v6_retake_assets/iterations/I04h/29.png) ／ [F685　profile](../../assets/v6_retake_assets/iterations/I04h/30.png) ／ [F687　profile](../../assets/v6_retake_assets/iterations/I04h/31.png) ／ [F688　profile](../../assets/v6_retake_assets/iterations/I04h/32.png) ／ [F689　profile](../../assets/v6_retake_assets/iterations/I04h/33.png) ／ [F690　profile](../../assets/v6_retake_assets/iterations/I04h/34.png) ／ [F691　profile](../../assets/v6_retake_assets/iterations/I04h/35.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I04h/metrics.json)

[独立審査](I04h.md)　離手後に腕を一度で振り抜き、手首の急減速と肘の反転を抑える。

## I03i　握りから抜ける爪を末節と一緒に回す　FAIL

示指爪の面積は離手まで81.99→122.61から81.99→81.99mm²へ。親指との対向168.21°。離手後の同じ指腹の面は約3.3倍まで伸びた。

nanolize Blender の実寸接触と手の予備動作を、軸端・手のひら・全景で照合。

[F639](../../assets/v6_retake_assets/iterations/I03i/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03i/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03i/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03i/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03i/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03i/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03i/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03i/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03i/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03i/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03i/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03i/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03i/13.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03i/metrics.json)

[独立審査](I03i.md)　爪と指腹を同じ末節で運び、軸を押す部分にだけ局所変形を残す。

## I07i　思案から手を下ろし、指を残して尺を送る　FAIL

F150の顎と指のすき間が2.24→24.84px。F156も25.5px以上。尺を送る左手首を0.055→1.744°に、示指第二関節を0.76→8.76°に。前腕の反転は見えない。

nanolize の演技の間、接触、手と小道具の役割。別角度も含む37組を照合。

[F120](../../assets/v6_retake_assets/iterations/I07i/01.png) ／ [F130](../../assets/v6_retake_assets/iterations/I07i/02.png) ／ [F134](../../assets/v6_retake_assets/iterations/I07i/03.png) ／ [F136](../../assets/v6_retake_assets/iterations/I07i/04.png) ／ [F137](../../assets/v6_retake_assets/iterations/I07i/05.png) ／ [F138](../../assets/v6_retake_assets/iterations/I07i/06.png) ／ [F144](../../assets/v6_retake_assets/iterations/I07i/07.png) ／ [F146](../../assets/v6_retake_assets/iterations/I07i/08.png) ／ [F150](../../assets/v6_retake_assets/iterations/I07i/09.png) ／ [F156](../../assets/v6_retake_assets/iterations/I07i/10.png) ／ [F165](../../assets/v6_retake_assets/iterations/I07i/11.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07i/12.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07i/13.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07i/14.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07i/15.png) ／ [F311](../../assets/v6_retake_assets/iterations/I07i/16.png) ／ [F315](../../assets/v6_retake_assets/iterations/I07i/17.png) ／ [F318](../../assets/v6_retake_assets/iterations/I07i/18.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07i/19.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07i/20.png) ／ [F365](../../assets/v6_retake_assets/iterations/I07i/21.png) ／ [F134　regard](../../assets/v6_retake_assets/iterations/I07i/22.png) ／ [F138　regard](../../assets/v6_retake_assets/iterations/I07i/23.png) ／ [F144　regard](../../assets/v6_retake_assets/iterations/I07i/24.png) ／ [F150　regard](../../assets/v6_retake_assets/iterations/I07i/25.png) ／ [F156　regard](../../assets/v6_retake_assets/iterations/I07i/26.png) ／ [F165　regard](../../assets/v6_retake_assets/iterations/I07i/27.png) ／ [F270　anchor](../../assets/v6_retake_assets/iterations/I07i/28.png) ／ [F290　anchor](../../assets/v6_retake_assets/iterations/I07i/29.png) ／ [F307　anchor](../../assets/v6_retake_assets/iterations/I07i/30.png) ／ [F315　anchor](../../assets/v6_retake_assets/iterations/I07i/31.png) ／ [F325　anchor](../../assets/v6_retake_assets/iterations/I07i/32.png) ／ [F350　anchor](../../assets/v6_retake_assets/iterations/I07i/33.png) ／ [F307　lift](../../assets/v6_retake_assets/iterations/I07i/34.png) ／ [F312　lift](../../assets/v6_retake_assets/iterations/I07i/35.png) ／ [F315　lift](../../assets/v6_retake_assets/iterations/I07i/36.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07i/37.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07i/metrics.json)

[独立審査](I07i.md)　動きは保ち、左の爪床と指の多角形状に見える溝を直す。

## I08m　塔の鉄骨と配管の内側を通る飛沫を止める　FAIL

支持腕に加えて187部品と照合。鋼材を抜ける48粒と支持腕の420点が消え、12コマ242,396粒は描画と計算が一致。

nanolize Blender の実寸尺度とモーションブラー。露光中の水滴を半径のある軌跡として検査。

[F111](../../assets/v6_retake_assets/iterations/I08m/01.png) ／ [F219](../../assets/v6_retake_assets/iterations/I08m/02.png) ／ [F345](../../assets/v6_retake_assets/iterations/I08m/03.png) ／ [F348](../../assets/v6_retake_assets/iterations/I08m/04.png) ／ [F355](../../assets/v6_retake_assets/iterations/I08m/05.png) ／ [F403](../../assets/v6_retake_assets/iterations/I08m/06.png) ／ [F404](../../assets/v6_retake_assets/iterations/I08m/07.png) ／ [F405](../../assets/v6_retake_assets/iterations/I08m/08.png) ／ [F406](../../assets/v6_retake_assets/iterations/I08m/09.png) ／ [F407](../../assets/v6_retake_assets/iterations/I08m/10.png) ／ [F478](../../assets/v6_retake_assets/iterations/I08m/11.png) ／ [F505](../../assets/v6_retake_assets/iterations/I08m/12.png) ／ [F656](../../assets/v6_retake_assets/iterations/I08m/13.png) ／ [F689](../../assets/v6_retake_assets/iterations/I08m/14.png) ／ [F714](../../assets/v6_retake_assets/iterations/I08m/15.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08m/metrics.json)

[独立審査](I08m.md)　F478、505で薄い渦と奥の陰影が平板に重なる。水蒸気を奥行きごとに分ける。

## I02k　耳の縁で冬毛が途切れるよう毛束をほぐす　PASS

耳の太い4房を8か所の短い毛束に分散。F655で耳の輪郭の急な戻りが13→1pxに減り、足首を横切る線はなく、腰革は腿について動く。

nanolize Blender の逆光下の輪郭・毛先の密度と圧縮、付け根から先端への動きを同露光で照合。

[F541](../../assets/v6_retake_assets/iterations/I02k/01.png) ／ [F600](../../assets/v6_retake_assets/iterations/I02k/02.png) ／ [F612](../../assets/v6_retake_assets/iterations/I02k/03.png) ／ [F624](../../assets/v6_retake_assets/iterations/I02k/04.png) ／ [F639](../../assets/v6_retake_assets/iterations/I02k/05.png) ／ [F649](../../assets/v6_retake_assets/iterations/I02k/06.png) ／ [F654](../../assets/v6_retake_assets/iterations/I02k/07.png) ／ [F655](../../assets/v6_retake_assets/iterations/I02k/08.png) ／ [F656](../../assets/v6_retake_assets/iterations/I02k/09.png) ／ [F657](../../assets/v6_retake_assets/iterations/I02k/10.png) ／ [F658](../../assets/v6_retake_assets/iterations/I02k/11.png) ／ [F662](../../assets/v6_retake_assets/iterations/I02k/12.png) ／ [F685](../../assets/v6_retake_assets/iterations/I02k/13.png) ／ [F687](../../assets/v6_retake_assets/iterations/I02k/14.png) ／ [F688](../../assets/v6_retake_assets/iterations/I02k/15.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I02k/metrics.json)

[独立審査](I02k.md)　本番の逆光、走者の腕と腰革、肩越しでの滑りを等速でも確認。

## I11j　外板になじむ座金と白色灯のレンズ　FAIL

F184の座金下の三角形の落差が25.1→−2.2に。F208の発光面で全チャンネルが白い画素は389→0。星空に接する火星の原画で均一な白帯が残る。

nanolize Blender の反射とハイライトの保護。鋲の影と鋲自体を外す対照撮影で原因を分離。

[F179](../../assets/v6_retake_assets/iterations/I11j/01.png) ／ [F190](../../assets/v6_retake_assets/iterations/I11j/02.png) ／ [F184](../../assets/v6_retake_assets/iterations/I11j/03.png) ／ [F197](../../assets/v6_retake_assets/iterations/I11j/04.png) ／ [F208](../../assets/v6_retake_assets/iterations/I11j/05.png) ／ [F156](../../assets/v6_retake_assets/iterations/I11j/06.png) ／ [F181](../../assets/v6_retake_assets/iterations/I11j/07.png) ／ [F204](../../assets/v6_retake_assets/iterations/I11j/08.png) ／ [F212](../../assets/v6_retake_assets/iterations/I11j/09.png) ／ [F219](../../assets/v6_retake_assets/iterations/I11j/10.png) ／ [F205](../../assets/v6_retake_assets/iterations/I11j/11.png) ／ [F206](../../assets/v6_retake_assets/iterations/I11j/12.png) ／ [F207](../../assets/v6_retake_assets/iterations/I11j/13.png) ／ [F209](../../assets/v6_retake_assets/iterations/I11j/14.png) ／ [F210](../../assets/v6_retake_assets/iterations/I11j/15.png) ／ [F211](../../assets/v6_retake_assets/iterations/I11j/16.png) ／ [F0](../../assets/v6_retake_assets/iterations/I11j/17.png) ／ [F1](../../assets/v6_retake_assets/iterations/I11j/18.png) ／ [F94](../../assets/v6_retake_assets/iterations/I11j/19.png) ／ [F115](../../assets/v6_retake_assets/iterations/I11j/20.png) ／ [F116](../../assets/v6_retake_assets/iterations/I11j/21.png) ／ [F176](../../assets/v6_retake_assets/iterations/I11j/22.png) ／ [F180](../../assets/v6_retake_assets/iterations/I11j/23.png) ／ [F182](../../assets/v6_retake_assets/iterations/I11j/24.png) ／ [F183](../../assets/v6_retake_assets/iterations/I11j/25.png) ／ [F185](../../assets/v6_retake_assets/iterations/I11j/26.png) ／ [F232](../../assets/v6_retake_assets/iterations/I11j/27.png) ／ [F304](../../assets/v6_retake_assets/iterations/I11j/28.png) ／ [F555](../../assets/v6_retake_assets/iterations/I11j/29.png) ／ [F253](../../assets/v6_retake_assets/iterations/I11j/30.png) ／ [F298](../../assets/v6_retake_assets/iterations/I11j/31.png) ／ [F489](../../assets/v6_retake_assets/iterations/I11j/32.png) ／ [F530](../../assets/v6_retake_assets/iterations/I11j/33.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I11j/metrics.json)

[独立審査](I11j.md)　新しい船体の原画を薄い火星大気の光学処理と合わせ、上辺と右縁を再審査。

## I11k　新撮した船体と火星の大気を合わせる　FAIL

上端の白い段を緩和し、F489の明るさが188→158と落ちる一段を171、170、163、157、153、148、146に分散。昼夜の境目では外気と地表の間に暗い線が残る。

nanolize lensfilm の露出と色の保護。球の接線と実カメラを照合して船の原画に薄い大気を合成。

[S7 F1](../../assets/v6_retake_assets/iterations/I11k/01.png) ／ [S7 F94](../../assets/v6_retake_assets/iterations/I11k/02.png) ／ [S7 F115](../../assets/v6_retake_assets/iterations/I11k/03.png) ／ [S7 F116](../../assets/v6_retake_assets/iterations/I11k/04.png) ／ [S7 F156](../../assets/v6_retake_assets/iterations/I11k/05.png) ／ [S7 F176](../../assets/v6_retake_assets/iterations/I11k/06.png) ／ [S7 F179](../../assets/v6_retake_assets/iterations/I11k/07.png) ／ [S7 F180](../../assets/v6_retake_assets/iterations/I11k/08.png) ／ [S7 F181](../../assets/v6_retake_assets/iterations/I11k/09.png) ／ [S7 F182](../../assets/v6_retake_assets/iterations/I11k/10.png) ／ [S7 F183](../../assets/v6_retake_assets/iterations/I11k/11.png) ／ [S7 F184](../../assets/v6_retake_assets/iterations/I11k/12.png) ／ [S7 F185](../../assets/v6_retake_assets/iterations/I11k/13.png) ／ [S7 F190](../../assets/v6_retake_assets/iterations/I11k/14.png) ／ [S7 F197](../../assets/v6_retake_assets/iterations/I11k/15.png) ／ [S7 F204](../../assets/v6_retake_assets/iterations/I11k/16.png) ／ [S7 F205](../../assets/v6_retake_assets/iterations/I11k/17.png) ／ [S7 F206](../../assets/v6_retake_assets/iterations/I11k/18.png) ／ [S7 F207](../../assets/v6_retake_assets/iterations/I11k/19.png) ／ [S7 F208](../../assets/v6_retake_assets/iterations/I11k/20.png) ／ [S7 F209](../../assets/v6_retake_assets/iterations/I11k/21.png) ／ [S7 F210](../../assets/v6_retake_assets/iterations/I11k/22.png) ／ [S7 F211](../../assets/v6_retake_assets/iterations/I11k/23.png) ／ [S7 F212](../../assets/v6_retake_assets/iterations/I11k/24.png) ／ [S7 F219](../../assets/v6_retake_assets/iterations/I11k/25.png) ／ [S7 F232](../../assets/v6_retake_assets/iterations/I11k/26.png) ／ [S7 F253](../../assets/v6_retake_assets/iterations/I11k/27.png) ／ [S7 F298](../../assets/v6_retake_assets/iterations/I11k/28.png) ／ [S7 F304](../../assets/v6_retake_assets/iterations/I11k/29.png) ／ [S7 F489](../../assets/v6_retake_assets/iterations/I11k/30.png) ／ [S7 F530](../../assets/v6_retake_assets/iterations/I11k/31.png) ／ [S7 F555](../../assets/v6_retake_assets/iterations/I11k/32.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I11k/metrics.json)

[独立審査](I11k.md)　光が差す側の減光に加え、昼夜境界での砂塵の散乱を扱う。

## I07j　両手の爪を爪床と縁に分け、指節の凹凸を作り直す　FAIL

F270の左中指で爪と肌の明度差8.45→2.81。F290の示指の高周波成分の標準偏差5.79→1.08と溝が弱まる一方、左親指の爪先が折れて見える。

nanolize Blender の材質境界と粗さ。照明と骨を固定して指の同一範囲で比較。

[F120](../../assets/v6_retake_assets/iterations/I07j/01.png) ／ [F136](../../assets/v6_retake_assets/iterations/I07j/02.png) ／ [F137](../../assets/v6_retake_assets/iterations/I07j/03.png) ／ [F138](../../assets/v6_retake_assets/iterations/I07j/04.png) ／ [F150](../../assets/v6_retake_assets/iterations/I07j/05.png) ／ [F165](../../assets/v6_retake_assets/iterations/I07j/06.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07j/07.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07j/08.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07j/09.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07j/10.png) ／ [F311](../../assets/v6_retake_assets/iterations/I07j/11.png) ／ [F315](../../assets/v6_retake_assets/iterations/I07j/12.png) ／ [F318](../../assets/v6_retake_assets/iterations/I07j/13.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07j/14.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07j/15.png) ／ [F138　regard](../../assets/v6_retake_assets/iterations/I07j/16.png) ／ [F150　regard](../../assets/v6_retake_assets/iterations/I07j/17.png) ／ [F270　anchor](../../assets/v6_retake_assets/iterations/I07j/18.png) ／ [F290　anchor](../../assets/v6_retake_assets/iterations/I07j/19.png) ／ [F307　anchor](../../assets/v6_retake_assets/iterations/I07j/20.png) ／ [F315　anchor](../../assets/v6_retake_assets/iterations/I07j/21.png) ／ [F325　anchor](../../assets/v6_retake_assets/iterations/I07j/22.png) ／ [F307　lift](../../assets/v6_retake_assets/iterations/I07j/23.png) ／ [F315　lift](../../assets/v6_retake_assets/iterations/I07j/24.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07j/25.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07j/metrics.json)

[独立審査](I07j.md)　親指の先端の白い縁を連続させ、右中指の横を切る直線状の境界をなじませる。

## I11l　地表光を使い、昼夜境界の黒い線を薄くする　FAIL

斜めの左上F489 y118で、暗い谷の表示輝度が44→71。F530の右下も解消したが、星のそばの暗い部分に1pxで25→51へ跳ぶ箇所が残った。

nanolize lensfilm の暗部保護とハイライトの階調。火星を横切る法線に沿った断面で照合。

[S7 F489](../../assets/v6_retake_assets/iterations/I11l/01.png) ／ [S7 F530](../../assets/v6_retake_assets/iterations/I11l/02.png) ／ [S7 F555](../../assets/v6_retake_assets/iterations/I11l/03.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I11l/metrics.json)

[独立審査](I11l.md)　画素の明るさによる切替をやめ、外気に沿う光路と接線直下の色を連続に推定する。

## I08n　手前の水蒸気と奥の排煙を深さと速度で分ける　PASS

右側300×90画素の中程度の明暗差の標準偏差がF478で2.92→8.83、F505で2.70→6.60。濃い核と手前の渦が異なる速さで流れ、機体下端から塔の標識灯まで11.436秒を維持。

nanolize Blender の体積光、逆光、運動の重さ。流体格子の実測と同露光、隣接時刻で比較。

[F345](../../assets/v6_retake_assets/iterations/I08n/01.png) ／ [F355](../../assets/v6_retake_assets/iterations/I08n/02.png) ／ [F405](../../assets/v6_retake_assets/iterations/I08n/03.png) ／ [F478](../../assets/v6_retake_assets/iterations/I08n/04.png) ／ [F505](../../assets/v6_retake_assets/iterations/I08n/05.png) ／ [F656](../../assets/v6_retake_assets/iterations/I08n/06.png) ／ [F689](../../assets/v6_retake_assets/iterations/I08n/07.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I08n/metrics.json)

[独立審査](I08n.md)　全尺で煙の濃度、噴射の芯と揺らぎ、チルトの速度を見直す。

## I11m　火星の夕暮れの縁を、外気を通る距離から求める　PASS

接線に沿った大気の光路長を使い、地表のすぐ内側の照度を投影。星の脇で1pxの輝度差がF489で22→1、F530で26→1。残り29組の船体や題字は同一。

nanolize lensfilm の光学合成と暗部保護。接線での断面、星の光、昼夜と暗転の連続性を個別確認。

[S7 F489](../../assets/v6_retake_assets/iterations/I11m/01.png) ／ [S7 F530](../../assets/v6_retake_assets/iterations/I11m/02.png) ／ [S7 F555](../../assets/v6_retake_assets/iterations/I11m/03.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I11m/metrics.json)

[独立審査](I11m.md)　全編の接続と暗転までの星・題字の見え方を確認する。

## I04i　前脚を支点に腕を一度で振り抜く　FAIL

離手後にもう一度肘が伸びる量は17.77→0°。手の先行は69.34mm、肩→肘→手首の速度の順も保った。F689の露光中に肘を曲げる面が61°戻り、手が一瞬上に残った。

nanolize Blender の速度曲線と実寸カメラ。全景と側面、肩・肘・手首の回転を同じ露光で照合。

[F655](../../assets/v6_retake_assets/iterations/I04i/01.png) ／ [F664](../../assets/v6_retake_assets/iterations/I04i/02.png) ／ [F672](../../assets/v6_retake_assets/iterations/I04i/03.png) ／ [F675](../../assets/v6_retake_assets/iterations/I04i/04.png) ／ [F676](../../assets/v6_retake_assets/iterations/I04i/05.png) ／ [F677](../../assets/v6_retake_assets/iterations/I04i/06.png) ／ [F678](../../assets/v6_retake_assets/iterations/I04i/07.png) ／ [F679](../../assets/v6_retake_assets/iterations/I04i/08.png) ／ [F680](../../assets/v6_retake_assets/iterations/I04i/09.png) ／ [F681](../../assets/v6_retake_assets/iterations/I04i/10.png) ／ [F682](../../assets/v6_retake_assets/iterations/I04i/11.png) ／ [F683](../../assets/v6_retake_assets/iterations/I04i/12.png) ／ [F684](../../assets/v6_retake_assets/iterations/I04i/13.png) ／ [F685](../../assets/v6_retake_assets/iterations/I04i/14.png) ／ [F686](../../assets/v6_retake_assets/iterations/I04i/15.png) ／ [F687](../../assets/v6_retake_assets/iterations/I04i/16.png) ／ [F688](../../assets/v6_retake_assets/iterations/I04i/17.png) ／ [F689](../../assets/v6_retake_assets/iterations/I04i/18.png) ／ [F690](../../assets/v6_retake_assets/iterations/I04i/19.png) ／ [F691](../../assets/v6_retake_assets/iterations/I04i/20.png) ／ [F692](../../assets/v6_retake_assets/iterations/I04i/21.png) ／ [F693](../../assets/v6_retake_assets/iterations/I04i/22.png) ／ [F694](../../assets/v6_retake_assets/iterations/I04i/23.png) ／ [F695](../../assets/v6_retake_assets/iterations/I04i/24.png) ／ [F675　profile](../../assets/v6_retake_assets/iterations/I04i/25.png) ／ [F678　profile](../../assets/v6_retake_assets/iterations/I04i/26.png) ／ [F680　profile](../../assets/v6_retake_assets/iterations/I04i/27.png) ／ [F682　profile](../../assets/v6_retake_assets/iterations/I04i/28.png) ／ [F684　profile](../../assets/v6_retake_assets/iterations/I04i/29.png) ／ [F685　profile](../../assets/v6_retake_assets/iterations/I04i/30.png) ／ [F687　profile](../../assets/v6_retake_assets/iterations/I04i/31.png) ／ [F688　profile](../../assets/v6_retake_assets/iterations/I04i/32.png) ／ [F689　profile](../../assets/v6_retake_assets/iterations/I04i/33.png) ／ [F690　profile](../../assets/v6_retake_assets/iterations/I04i/34.png) ／ [F691　profile](../../assets/v6_retake_assets/iterations/I04i/35.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I04i/metrics.json)

[独立審査](I04i.md)　伸展と手の先行を保ち、上腕の向きを除いたひねり戻しと手首の返りをなだらかにする。

## I03j　末節と指腹を一緒に回し、爪の変形を防ぐ　FAIL

F689で示指腹の面積比が3.31→1.007、中指腹が3.38→1.008。爪床の剛性を保ったが、柄側の隣の帯が示指2.62倍、中指2.67倍の長さに伸びた。

nanolize Blender の実寸の接触、同一表面の追跡、握りと離手を3方向から比較。

[F639](../../assets/v6_retake_assets/iterations/I03j/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03j/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03j/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03j/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03j/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03j/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03j/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03j/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03j/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03j/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03j/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03j/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03j/13.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03j/metrics.json)

[独立審査](I03j.md)　末節だけの補正を改め、指の付け根から先端までまとめて測る。

## I07k　左親指の爪の白い縁と、節の皮膚の反射を作り直す　FAIL

F290左親指の白縁の縦重心の二階差最大1.12→0.24px。F307右中指の側面は13地点の明暗差平均16.52→11.32階調に減ったが、右上が明るい直線は残る。

nanolize の形状に沿う質感と寄りの比較を併用。指骨の長軸に爪表面の深さと曲率を加え、節ではUV境界をまたいで変形前の肌に毛穴と皮下散乱を与えた。

[F120](../../assets/v6_retake_assets/iterations/I07k/01.png) ／ [F136](../../assets/v6_retake_assets/iterations/I07k/02.png) ／ [F137](../../assets/v6_retake_assets/iterations/I07k/03.png) ／ [F138](../../assets/v6_retake_assets/iterations/I07k/04.png) ／ [F150](../../assets/v6_retake_assets/iterations/I07k/05.png) ／ [F165](../../assets/v6_retake_assets/iterations/I07k/06.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07k/07.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07k/08.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07k/09.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07k/10.png) ／ [F311](../../assets/v6_retake_assets/iterations/I07k/11.png) ／ [F315](../../assets/v6_retake_assets/iterations/I07k/12.png) ／ [F318](../../assets/v6_retake_assets/iterations/I07k/13.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07k/14.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07k/15.png) ／ [F138　regard](../../assets/v6_retake_assets/iterations/I07k/16.png) ／ [F150　regard](../../assets/v6_retake_assets/iterations/I07k/17.png) ／ [F270　anchor](../../assets/v6_retake_assets/iterations/I07k/18.png) ／ [F290　anchor](../../assets/v6_retake_assets/iterations/I07k/19.png) ／ [F307　anchor](../../assets/v6_retake_assets/iterations/I07k/20.png) ／ [F315　anchor](../../assets/v6_retake_assets/iterations/I07k/21.png) ／ [F325　anchor](../../assets/v6_retake_assets/iterations/I07k/22.png) ／ [F307　lift](../../assets/v6_retake_assets/iterations/I07k/23.png) ／ [F315　lift](../../assets/v6_retake_assets/iterations/I07k/24.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07k/25.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07k/metrics.json)

[独立審査](I07k.md)　右中指の三角形の境界と斜光の関係を切り分け、実形状の曲率を復元する。

## I04j　投げ腕の曲げ面を保ちながら、手首と前腕を続けて下ろす　PASS

F689露光中の曲げ面の変動は60.96→3.89°。横46.2mmの手首の振れに肘が同方向へ40.4mm動き、同時に手首は前進161.7mm、下降148.7mm。肩越し1.10秒と再伸展0°を維持。

nanolize の基準点の軌道と補助カメラを使用。上腕の回転を分離して、手の先行から回内、投げ終わりまでを再設計。側面と本編の露光、離手中の小数フレームを照合。

[F639](../../assets/v6_retake_assets/iterations/I04j/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I04j/02.png) ／ [F675](../../assets/v6_retake_assets/iterations/I04j/03.png) ／ [F684](../../assets/v6_retake_assets/iterations/I04j/04.png) ／ [F685](../../assets/v6_retake_assets/iterations/I04j/05.png) ／ [F686](../../assets/v6_retake_assets/iterations/I04j/06.png) ／ [F687](../../assets/v6_retake_assets/iterations/I04j/07.png) ／ [F688](../../assets/v6_retake_assets/iterations/I04j/08.png) ／ [F689](../../assets/v6_retake_assets/iterations/I04j/09.png) ／ [F690](../../assets/v6_retake_assets/iterations/I04j/10.png) ／ [F691](../../assets/v6_retake_assets/iterations/I04j/11.png) ／ [F692](../../assets/v6_retake_assets/iterations/I04j/12.png) ／ [F693](../../assets/v6_retake_assets/iterations/I04j/13.png) ／ [F675　profile](../../assets/v6_retake_assets/iterations/I04j/14.png) ／ [F678　profile](../../assets/v6_retake_assets/iterations/I04j/15.png) ／ [F680　profile](../../assets/v6_retake_assets/iterations/I04j/16.png) ／ [F682　profile](../../assets/v6_retake_assets/iterations/I04j/17.png) ／ [F684　profile](../../assets/v6_retake_assets/iterations/I04j/18.png) ／ [F685　profile](../../assets/v6_retake_assets/iterations/I04j/19.png) ／ [F687　profile](../../assets/v6_retake_assets/iterations/I04j/20.png) ／ [F688　profile](../../assets/v6_retake_assets/iterations/I04j/21.png) ／ [F689　profile](../../assets/v6_retake_assets/iterations/I04j/22.png) ／ [F690　profile](../../assets/v6_retake_assets/iterations/I04j/23.png) ／ [F691　profile](../../assets/v6_retake_assets/iterations/I04j/24.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I04j/metrics.json)

[独立審査](I04j.md)　等速で左靴底と手首の横方向を再検査。指の質感はI03の対象。

## I03k　爪先だけに集まる変形を指全体の断面へ分ける　FAIL

指の内側の最大伸びは示指2.62→1.73倍、中指2.67→1.77倍。そこの面積比2.25超は979→0面。背側で縮んだ469面は隠れたが、接写F685の示指は節が弱く、F639とF687.125で爪が平たい色斑に見える。

nanolize の接触面、指関節、側面検査を併用。指全体の伸縮を点検し、末節から隣の節へ無理に押し戻していた形を、関節ごとに配分する曲面に変更。

[F639](../../assets/v6_retake_assets/iterations/I03k/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03k/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03k/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03k/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03k/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03k/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03k/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03k/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03k/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03k/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03k/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03k/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03k/13.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03k/metrics.json)

[独立審査](I03k.md)　柄と指の対向、開放の時刻を保ち、関節の太さと皺、爪の側壁、白い先と爪床の反射を補う。

## I07l　指の接平面を補って節の曲率を再構築　FAIL

元の111,079頂点は同じ位置に残ったが、番号の変化で袖の参照320点すべてが別の場所を指し、袖が顔や筆先を覆った。中指の明暗差も11.32→11.37階調。

nanolize の変形前後の表面比較と別角度の確認。スキニング後に右中指を2段分割し、接平面から求めた弧を補った。

[F120](../../assets/v6_retake_assets/iterations/I07l/01.png) ／ [F136](../../assets/v6_retake_assets/iterations/I07l/02.png) ／ [F137](../../assets/v6_retake_assets/iterations/I07l/03.png) ／ [F138](../../assets/v6_retake_assets/iterations/I07l/04.png) ／ [F150](../../assets/v6_retake_assets/iterations/I07l/05.png) ／ [F165](../../assets/v6_retake_assets/iterations/I07l/06.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07l/07.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07l/08.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07l/09.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07l/10.png) ／ [F311](../../assets/v6_retake_assets/iterations/I07l/11.png) ／ [F315](../../assets/v6_retake_assets/iterations/I07l/12.png) ／ [F318](../../assets/v6_retake_assets/iterations/I07l/13.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07l/14.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07l/15.png) ／ [F138　regard](../../assets/v6_retake_assets/iterations/I07l/16.png) ／ [F150　regard](../../assets/v6_retake_assets/iterations/I07l/17.png) ／ [F270　anchor](../../assets/v6_retake_assets/iterations/I07l/18.png) ／ [F290　anchor](../../assets/v6_retake_assets/iterations/I07l/19.png) ／ [F307　anchor](../../assets/v6_retake_assets/iterations/I07l/20.png) ／ [F315　anchor](../../assets/v6_retake_assets/iterations/I07l/21.png) ／ [F325　anchor](../../assets/v6_retake_assets/iterations/I07l/22.png) ／ [F307　lift](../../assets/v6_retake_assets/iterations/I07l/23.png) ／ [F315　lift](../../assets/v6_retake_assets/iterations/I07l/24.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07l/25.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07l/metrics.json)

[独立審査](I07l.md)　この造形を破棄。袖を決める320点の番号と座標を固定し、節の皮下散乱を独立させる。

## I07m　袖と胴の順番を戻し、指の中節に独立した皮下散乱を設定　FAIL

失敗版I07lで2,080点すべてずれた袖の参照は0点に戻る。F307右中指はI07kからの13点の明暗差平均が11.32→9.69階調。下側の広い帯では差が増えて線が残る。

nanolize の参照点検査と材質分解を適用。破棄した細分版を外してI07kを対照とし、袖への頂点番号を固定。中節だけ別の拡散プロファイルで照らす。

[F120](../../assets/v6_retake_assets/iterations/I07m/01.png) ／ [F136](../../assets/v6_retake_assets/iterations/I07m/02.png) ／ [F137](../../assets/v6_retake_assets/iterations/I07m/03.png) ／ [F138](../../assets/v6_retake_assets/iterations/I07m/04.png) ／ [F150](../../assets/v6_retake_assets/iterations/I07m/05.png) ／ [F165](../../assets/v6_retake_assets/iterations/I07m/06.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07m/07.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07m/08.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07m/09.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07m/10.png) ／ [F311](../../assets/v6_retake_assets/iterations/I07m/11.png) ／ [F315](../../assets/v6_retake_assets/iterations/I07m/12.png) ／ [F318](../../assets/v6_retake_assets/iterations/I07m/13.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07m/14.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07m/15.png) ／ [F138　regard](../../assets/v6_retake_assets/iterations/I07m/16.png) ／ [F150　regard](../../assets/v6_retake_assets/iterations/I07m/17.png) ／ [F270　anchor](../../assets/v6_retake_assets/iterations/I07m/18.png) ／ [F290　anchor](../../assets/v6_retake_assets/iterations/I07m/19.png) ／ [F307　anchor](../../assets/v6_retake_assets/iterations/I07m/20.png) ／ [F315　anchor](../../assets/v6_retake_assets/iterations/I07m/21.png) ／ [F325　anchor](../../assets/v6_retake_assets/iterations/I07m/22.png) ／ [F307　lift](../../assets/v6_retake_assets/iterations/I07m/23.png) ／ [F315　lift](../../assets/v6_retake_assets/iterations/I07m/24.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07m/25.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07m/metrics.json)

[独立審査](I07m.md)　光源ごとに照射面と指の距離を調べ、形・材質・影・間接光の対照を同じ露光で撮る。

## I03l　示指の節に起伏を作り、爪床と側壁を分ける　FAIL

示指の関節幅22.85→24.58mm、爪側22.34→20.69mm。爪周りの面角は初案71.07→18.50°、柄との交差0。F639、685で白い弧が揃い、F687.125で二重皺が帯状に続く。

nanolize の持ち物との接点を固定し、指の断面と爪の反射を分離して作り込んだ。接写と720p本編を同じ動作時刻で比較した。

[F639](../../assets/v6_retake_assets/iterations/I03l/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03l/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03l/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03l/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03l/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03l/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03l/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03l/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03l/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03l/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03l/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03l/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03l/13.png) ／ [F689](../../assets/v6_retake_assets/iterations/I03l/14.png) ／ [F600](../../assets/v6_retake_assets/iterations/I03l/15.png) ／ [F639](../../assets/v6_retake_assets/iterations/I03l/16.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03l/17.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03l/18.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03l/19.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03l/20.png) ／ [F690](../../assets/v6_retake_assets/iterations/I03l/21.png) ／ [F705](../../assets/v6_retake_assets/iterations/I03l/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03l/metrics.json)

[独立審査](I03l.md)　爪先の欠け、汚れ、爪根の皮膚、関節皺の分岐や長さを指別に調整する。

## I03m　指ごとの欠けと摩耗を作り、皺の繰り返しを消す　FAIL

F687.125で示指の爪先の明度差25.6→11.1、二重線が主皺と短い枝に変化。握り160時点は一致。F639と685では穂先側の示指の節まで平らに見えた。

nanolize の材質の展開と接触プローブを併用。全169,321頂点と49形状キーを保持し、爪先の長さ・汚れ、関節の皺の枝と方向を指別に設定。

[F639](../../assets/v6_retake_assets/iterations/I03m/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03m/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03m/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03m/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03m/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03m/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03m/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03m/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03m/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03m/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03m/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03m/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03m/13.png) ／ [F689](../../assets/v6_retake_assets/iterations/I03m/14.png) ／ [F600](../../assets/v6_retake_assets/iterations/I03m/15.png) ／ [F639](../../assets/v6_retake_assets/iterations/I03m/16.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03m/17.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03m/18.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03m/19.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03m/20.png) ／ [F690](../../assets/v6_retake_assets/iterations/I03m/21.png) ／ [F705](../../assets/v6_retake_assets/iterations/I03m/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03m/metrics.json)

[独立審査](I03m.md)　手の内外の曲率を使い、曲げた節の一部だけに深い谷と片側の張りを出す。爪床に指ごとの色むらを残す。

## I07n　書斎で指を横切っていた反射用の面光源を移す　PASS

F307の緑の差は斜めの縁をまたぐ8pxで+14.14→−1.74階調。中指の暗い帯が消えた。袖の復元2,080点のずれ0。顎からの離脱と筆記、鉛筆を送る腕、定規、机上の反射を28組で確認。

nanolize の寄りの対照、照明の分解、遮蔽の検証。66行の境界位置と面光源を照合し、材質・遮蔽・光源を13条件に分けた。光量と向きを保って円盤を机と手から離し、423時点の動作を再検査。

[F120](../../assets/v6_retake_assets/iterations/I07n/01.png) ／ [F136](../../assets/v6_retake_assets/iterations/I07n/02.png) ／ [F137](../../assets/v6_retake_assets/iterations/I07n/03.png) ／ [F138](../../assets/v6_retake_assets/iterations/I07n/04.png) ／ [F150](../../assets/v6_retake_assets/iterations/I07n/05.png) ／ [F165](../../assets/v6_retake_assets/iterations/I07n/06.png) ／ [F230](../../assets/v6_retake_assets/iterations/I07n/07.png) ／ [F270](../../assets/v6_retake_assets/iterations/I07n/08.png) ／ [F290](../../assets/v6_retake_assets/iterations/I07n/09.png) ／ [F307](../../assets/v6_retake_assets/iterations/I07n/10.png) ／ [F311](../../assets/v6_retake_assets/iterations/I07n/11.png) ／ [F315](../../assets/v6_retake_assets/iterations/I07n/12.png) ／ [F318](../../assets/v6_retake_assets/iterations/I07n/13.png) ／ [F325](../../assets/v6_retake_assets/iterations/I07n/14.png) ／ [F350](../../assets/v6_retake_assets/iterations/I07n/15.png) ／ [F138　regard](../../assets/v6_retake_assets/iterations/I07n/16.png) ／ [F150　regard](../../assets/v6_retake_assets/iterations/I07n/17.png) ／ [F270　anchor](../../assets/v6_retake_assets/iterations/I07n/18.png) ／ [F290　anchor](../../assets/v6_retake_assets/iterations/I07n/19.png) ／ [F307　anchor](../../assets/v6_retake_assets/iterations/I07n/20.png) ／ [F315　anchor](../../assets/v6_retake_assets/iterations/I07n/21.png) ／ [F325　anchor](../../assets/v6_retake_assets/iterations/I07n/22.png) ／ [F307　lift](../../assets/v6_retake_assets/iterations/I07n/23.png) ／ [F315　lift](../../assets/v6_retake_assets/iterations/I07n/24.png) ／ [F325　cuff](../../assets/v6_retake_assets/iterations/I07n/25.png) ／ [F120　rose](../../assets/v6_retake_assets/iterations/I07n/26.png) ／ [F120　neck](../../assets/v6_retake_assets/iterations/I07n/27.png) ／ [F120　lamp](../../assets/v6_retake_assets/iterations/I07n/28.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I07n/metrics.json)

[独立審査](I07n.md)　等速で顔の抜け、筆記から俯瞰へ移る袖、朝の灯りと模型の受け渡しを確認する。

## I03n　指を曲げた位置の皮下の張りと皮膚の細かな擦れを作る　FAIL

F685の折れ目の明度差は2.25→18.77。中央に短い皺が戻ったが、穂先側の4本の弧が揃い、示指の側面は丸棒に見える。F688までの軸ずれ最大0.0054mm。

nanolize の幾何の寄りと接点検証。骨の曲げ位置から皮膚が寄る側と伸びる側を分けて光沢、表面の丘と主皺を作る。

[F639](../../assets/v6_retake_assets/iterations/I03n/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03n/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03n/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03n/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03n/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03n/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03n/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03n/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03n/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03n/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03n/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03n/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03n/13.png) ／ [F689](../../assets/v6_retake_assets/iterations/I03n/14.png) ／ [F600](../../assets/v6_retake_assets/iterations/I03n/15.png) ／ [F639](../../assets/v6_retake_assets/iterations/I03n/16.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03n/17.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03n/18.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03n/19.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03n/20.png) ／ [F690](../../assets/v6_retake_assets/iterations/I03n/21.png) ／ [F705](../../assets/v6_retake_assets/iterations/I03n/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03n/metrics.json)

[独立審査](I03n.md)　溝の調整を切り上げ、側面の外形と腱を組み直す。指固有の摩耗と爪床の光のむらを描く。

## I10　7章の色と反射を同じ光学処理で仕上げる　PASS

全84組で火星の縁と月前の雲の切れ目を緩和。77,414,400画素でRGB平均絶対差2.271、新たに全成分が白飛びした画素0。草原のF705→706は原画時点で毛艶が変わる。

nanolize の lensfilm を使用。線形光で露光・反射の肩・周辺減光・ハレーションを時間連続で変え、星、月の雲、火星の輪郭に別の保護処理を組み合わせた。

[S1 F83](../../assets/v6_retake_assets/iterations/I10/01.png) ／ [S1 F198](../../assets/v6_retake_assets/iterations/I10/02.png) ／ [S1 F299](../../assets/v6_retake_assets/iterations/I10/03.png) ／ [S1 F345](../../assets/v6_retake_assets/iterations/I10/04.png) ／ [S1 F360](../../assets/v6_retake_assets/iterations/I10/05.png) ／ [S2 F1](../../assets/v6_retake_assets/iterations/I10/06.png) ／ [S2 F36](../../assets/v6_retake_assets/iterations/I10/07.png) ／ [S2 F108](../../assets/v6_retake_assets/iterations/I10/08.png) ／ [S2 F370](../../assets/v6_retake_assets/iterations/I10/09.png) ／ [S2 F371](../../assets/v6_retake_assets/iterations/I10/10.png) ／ [S2 F421](../../assets/v6_retake_assets/iterations/I10/11.png) ／ [S2 F451](../../assets/v6_retake_assets/iterations/I10/12.png) ／ [S2 F498](../../assets/v6_retake_assets/iterations/I10/13.png) ／ [S2 F536](../../assets/v6_retake_assets/iterations/I10/14.png) ／ [S2 F541](../../assets/v6_retake_assets/iterations/I10/15.png) ／ [S2 F542](../../assets/v6_retake_assets/iterations/I10/16.png) ／ [S2 F543](../../assets/v6_retake_assets/iterations/I10/17.png) ／ [S2 F544](../../assets/v6_retake_assets/iterations/I10/18.png) ／ [S2 F545](../../assets/v6_retake_assets/iterations/I10/19.png) ／ [S2 F600](../../assets/v6_retake_assets/iterations/I10/20.png) ／ [S2 F639](../../assets/v6_retake_assets/iterations/I10/21.png) ／ [S2 F655](../../assets/v6_retake_assets/iterations/I10/22.png) ／ [S2 F685](../../assets/v6_retake_assets/iterations/I10/23.png) ／ [S2 F687](../../assets/v6_retake_assets/iterations/I10/24.png) ／ [S2 F688](../../assets/v6_retake_assets/iterations/I10/25.png) ／ [S2 F690](../../assets/v6_retake_assets/iterations/I10/26.png) ／ [S2 F705](../../assets/v6_retake_assets/iterations/I10/27.png) ／ [S2 F706](../../assets/v6_retake_assets/iterations/I10/28.png) ／ [S3 F5](../../assets/v6_retake_assets/iterations/I10/29.png) ／ [S3 F106](../../assets/v6_retake_assets/iterations/I10/30.png) ／ [S3 F126](../../assets/v6_retake_assets/iterations/I10/31.png) ／ [S3 F175](../../assets/v6_retake_assets/iterations/I10/32.png) ／ [S3 F213](../../assets/v6_retake_assets/iterations/I10/33.png) ／ [S3 F260](../../assets/v6_retake_assets/iterations/I10/34.png) ／ [S3 F300](../../assets/v6_retake_assets/iterations/I10/35.png) ／ [S4 F1](../../assets/v6_retake_assets/iterations/I10/36.png) ／ [S4 F120](../../assets/v6_retake_assets/iterations/I10/37.png) ／ [S4 F136](../../assets/v6_retake_assets/iterations/I10/38.png) ／ [S4 F137](../../assets/v6_retake_assets/iterations/I10/39.png) ／ [S4 F138](../../assets/v6_retake_assets/iterations/I10/40.png) ／ [S4 F150](../../assets/v6_retake_assets/iterations/I10/41.png) ／ [S4 F165](../../assets/v6_retake_assets/iterations/I10/42.png) ／ [S4 F230](../../assets/v6_retake_assets/iterations/I10/43.png) ／ [S4 F270](../../assets/v6_retake_assets/iterations/I10/44.png) ／ [S4 F290](../../assets/v6_retake_assets/iterations/I10/45.png) ／ [S4 F307](../../assets/v6_retake_assets/iterations/I10/46.png) ／ [S4 F311](../../assets/v6_retake_assets/iterations/I10/47.png) ／ [S4 F315](../../assets/v6_retake_assets/iterations/I10/48.png) ／ [S4 F318](../../assets/v6_retake_assets/iterations/I10/49.png) ／ [S4 F325](../../assets/v6_retake_assets/iterations/I10/50.png) ／ [S4 F350](../../assets/v6_retake_assets/iterations/I10/51.png) ／ [S5 F111](../../assets/v6_retake_assets/iterations/I10/52.png) ／ [S5 F345](../../assets/v6_retake_assets/iterations/I10/53.png) ／ [S5 F355](../../assets/v6_retake_assets/iterations/I10/54.png) ／ [S5 F405](../../assets/v6_retake_assets/iterations/I10/55.png) ／ [S5 F478](../../assets/v6_retake_assets/iterations/I10/56.png) ／ [S5 F597](../../assets/v6_retake_assets/iterations/I10/57.png) ／ [S5 F656](../../assets/v6_retake_assets/iterations/I10/58.png) ／ [S5 F689](../../assets/v6_retake_assets/iterations/I10/59.png) ／ [S5 F705](../../assets/v6_retake_assets/iterations/I10/60.png) ／ [S5 F725](../../assets/v6_retake_assets/iterations/I10/61.png) ／ [S5 F736](../../assets/v6_retake_assets/iterations/I10/62.png) ／ [S6 F94](../../assets/v6_retake_assets/iterations/I10/63.png) ／ [S6 F128](../../assets/v6_retake_assets/iterations/I10/64.png) ／ [S6 F183](../../assets/v6_retake_assets/iterations/I10/65.png) ／ [S6 F360](../../assets/v6_retake_assets/iterations/I10/66.png) ／ [S7 F1](../../assets/v6_retake_assets/iterations/I10/67.png) ／ [S7 F94](../../assets/v6_retake_assets/iterations/I10/68.png) ／ [S7 F115](../../assets/v6_retake_assets/iterations/I10/69.png) ／ [S7 F116](../../assets/v6_retake_assets/iterations/I10/70.png) ／ [S7 F156](../../assets/v6_retake_assets/iterations/I10/71.png) ／ [S7 F179](../../assets/v6_retake_assets/iterations/I10/72.png) ／ [S7 F184](../../assets/v6_retake_assets/iterations/I10/73.png) ／ [S7 F190](../../assets/v6_retake_assets/iterations/I10/74.png) ／ [S7 F197](../../assets/v6_retake_assets/iterations/I10/75.png) ／ [S7 F204](../../assets/v6_retake_assets/iterations/I10/76.png) ／ [S7 F208](../../assets/v6_retake_assets/iterations/I10/77.png) ／ [S7 F212](../../assets/v6_retake_assets/iterations/I10/78.png) ／ [S7 F219](../../assets/v6_retake_assets/iterations/I10/79.png) ／ [S7 F232](../../assets/v6_retake_assets/iterations/I10/80.png) ／ [S7 F304](../../assets/v6_retake_assets/iterations/I10/81.png) ／ [S7 F489](../../assets/v6_retake_assets/iterations/I10/82.png) ／ [S7 F530](../../assets/v6_retake_assets/iterations/I10/83.png) ／ [S7 F555](../../assets/v6_retake_assets/iterations/I10/84.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I10/metrics.json)

[独立審査](I10.md)　投擲後の草原の撮影を延長し、入射光の連続性と旧原画への接続を検証する。等速と圧縮後も色と線を再確認する。

## I03o　握り込んだ指の側面を彫り直し、爪床を分ける　FAIL

2,966頂点を最大2.97mm変形。297時点で干渉なし、F688.02734で離手。側面に節が出たが、F639・685の爪に同じ白い半月と平行の縦筋が残り、示指の一部は平らに見える。

nanolize の接写と接点検証。指ごとに腱と腹の高さを変え、握る力に応じた爪の根元と節の反射を足した。

[F639](../../assets/v6_retake_assets/iterations/I03o/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03o/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03o/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03o/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03o/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03o/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03o/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03o/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03o/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03o/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03o/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03o/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03o/13.png) ／ [F689](../../assets/v6_retake_assets/iterations/I03o/14.png) ／ [F600](../../assets/v6_retake_assets/iterations/I03o/15.png) ／ [F639](../../assets/v6_retake_assets/iterations/I03o/16.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03o/17.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03o/18.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03o/19.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03o/20.png) ／ [F690](../../assets/v6_retake_assets/iterations/I03o/21.png) ／ [F705](../../assets/v6_retake_assets/iterations/I03o/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03o/metrics.json)

[独立審査](I03o.md)　爪板の流れを局所に限り、甘皮からの距離と摩耗に応じて半月の大きさを変える。示指の白い面を張りと谷に分ける。

## I13　投擲後の引きで毛皮と革の反射をつなぐ　PASS

F706の動き補正後の色差上位5%平均が26.29→23.53。尻の黒い線と革の照りの急変が消えた。F714で槍と牙に二重像なし、F721では2画素のみ1階調差、F722で原画に一致。

nanolize の同一時刻比較と線形光での現像。原板の3Dカメラと被写体の時刻を照合し、再撮影した16枚から以前の遠景へ5次曲線で光の寄与を移した。

[S2 F706](../../assets/v6_retake_assets/iterations/I13/01.png) ／ [S2 F707](../../assets/v6_retake_assets/iterations/I13/02.png) ／ [S2 F708](../../assets/v6_retake_assets/iterations/I13/03.png) ／ [S2 F709](../../assets/v6_retake_assets/iterations/I13/04.png) ／ [S2 F710](../../assets/v6_retake_assets/iterations/I13/05.png) ／ [S2 F711](../../assets/v6_retake_assets/iterations/I13/06.png) ／ [S2 F712](../../assets/v6_retake_assets/iterations/I13/07.png) ／ [S2 F713](../../assets/v6_retake_assets/iterations/I13/08.png) ／ [S2 F714](../../assets/v6_retake_assets/iterations/I13/09.png) ／ [S2 F715](../../assets/v6_retake_assets/iterations/I13/10.png) ／ [S2 F716](../../assets/v6_retake_assets/iterations/I13/11.png) ／ [S2 F717](../../assets/v6_retake_assets/iterations/I13/12.png) ／ [S2 F718](../../assets/v6_retake_assets/iterations/I13/13.png) ／ [S2 F719](../../assets/v6_retake_assets/iterations/I13/14.png) ／ [S2 F720](../../assets/v6_retake_assets/iterations/I13/15.png) ／ [S2 F721](../../assets/v6_retake_assets/iterations/I13/16.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I13/metrics.json)

[独立審査](I13.md)　試写で遠ざかる最中の毛艶、槍、月への接続を等速と圧縮後の両方で見る。

## I03p　爪の縦筋を中央に絞り、示指の山を手前に出す　FAIL

F639の中指の横・縦の隣接差4.09・1.49→1.42・1.29。縦筋と五指の白い半月は消えたが、中指と小指の爪は平らに見えた。F685の節に赤褐色の斑が残った。

nanolize の形状と光源別の比較。甘皮からの距離と爪板ごとの欠けを分離し、示指側面の隆起と谷の影を変えた。

[F639](../../assets/v6_retake_assets/iterations/I03p/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03p/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03p/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03p/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03p/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03p/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03p/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03p/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03p/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03p/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03p/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03p/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03p/13.png) ／ [F689](../../assets/v6_retake_assets/iterations/I03p/14.png) ／ [F600](../../assets/v6_retake_assets/iterations/I03p/15.png) ／ [F639](../../assets/v6_retake_assets/iterations/I03p/16.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03p/17.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03p/18.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03p/19.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03p/20.png) ／ [F690](../../assets/v6_retake_assets/iterations/I03p/21.png) ／ [F705](../../assets/v6_retake_assets/iterations/I03p/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03p/metrics.json)

[独立審査](I03p.md)　爪の曲面と視線で反射を制御する。示指の斑を陰影に置き換え、中指と薬指の形を分け、掌の主線を作り直す。

## I03q　爪の反射を曲面に沿わせ、掌の折れ目を作る　FAIL

F685の示指の赤と緑の差は71.9→61.6。四指の立体感が戻った一方、F639で二本の爪に白点が並び、小指は平坦。F687.125で掌の二本の線が約28〜31階調沈んだ。

nanolize の材質と光源別の比較。視点による爪板の凸面反射を作り、示指の着色を削って中指と薬指の基節の角度を分け、掌に主線と枝を配置。

[F639](../../assets/v6_retake_assets/iterations/I03q/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03q/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03q/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03q/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03q/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03q/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03q/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03q/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03q/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03q/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03q/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03q/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03q/13.png) ／ [F689](../../assets/v6_retake_assets/iterations/I03q/14.png) ／ [F600](../../assets/v6_retake_assets/iterations/I03q/15.png) ／ [F639](../../assets/v6_retake_assets/iterations/I03q/16.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03q/17.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03q/18.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03q/19.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03q/20.png) ／ [F690](../../assets/v6_retake_assets/iterations/I03q/21.png) ／ [F705](../../assets/v6_retake_assets/iterations/I03q/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03q/metrics.json)

[独立審査](I03q.md)　母指側の斜線を残し、掌の谷と光を受ける縁を細く分ける。爪の反射は周囲の景色と結び付け、小指に片側から明暗を作る。

## I03r　掌の谷の形を変え、草原と空の照りを爪に移す　FAIL

F639で並んだ白点が消え、小指は明るさの幅が約3→9階調。ただしF685の15×9画素で中・薬指の幅は11.76・10.93→3.11・2.82と減り、二本だけ平らに見えた。掌の線も薄すぎた。

nanolize の反射と接写比較。爪ごとの反射方向で空と草原の映り方を分け、皮膚の溝には片側に薄い縁を作った。

[F639](../../assets/v6_retake_assets/iterations/I03r/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03r/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03r/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03r/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03r/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03r/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03r/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03r/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03r/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03r/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03r/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03r/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03r/13.png) ／ [F689](../../assets/v6_retake_assets/iterations/I03r/14.png) ／ [F600](../../assets/v6_retake_assets/iterations/I03r/15.png) ／ [F639](../../assets/v6_retake_assets/iterations/I03r/16.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03r/17.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03r/18.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03r/19.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03r/20.png) ／ [F690](../../assets/v6_retake_assets/iterations/I03r/21.png) ／ [F705](../../assets/v6_retake_assets/iterations/I03r/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03r/metrics.json)

[独立審査](I03r.md)　一律の反射調整をやめ、過去の接写から測った光の幅と爪の曲率で中・薬指を別々に補正する。握力に応じて斜めの皺を戻す。

## I03s　撮影した反射から爪の曲率と掌の陰を決め直す　FAIL

F685の中・薬指の明暗幅は3.11・2.82→18.95・16.01。掌の線はF687.125〜688の間に10.05→3.53階調へ緩み、爪と掌は改善。切っ先側から見ると柄の下で四指が同じように折れていた。

nanolize の実写・露光比較。指ごとの光路長を、過去の原画の9×15画素から測った照りの幅で校正。開放とともに緩む掌の折れ目を作り直した。

[F639](../../assets/v6_retake_assets/iterations/I03s/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03s/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03s/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03s/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03s/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03s/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03s/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03s/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03s/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03s/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03s/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03s/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03s/13.png) ／ [F689](../../assets/v6_retake_assets/iterations/I03s/14.png) ／ [F600](../../assets/v6_retake_assets/iterations/I03s/15.png) ／ [F639](../../assets/v6_retake_assets/iterations/I03s/16.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03s/17.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03s/18.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03s/19.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03s/20.png) ／ [F690](../../assets/v6_retake_assets/iterations/I03s/21.png) ／ [F705](../../assets/v6_retake_assets/iterations/I03s/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03s/metrics.json)

[独立審査](I03s.md)　柄を支える面を動かさず、各指の骨頭・腱の向きと節ごとの陰を下半分まで作る。

## I14　草原の空を縦切る暗い筋を補う　PASS

F371で連続する暗い領域が152→1、57→1画素。2解像度の5組6か所で薄雲を維持し、F539の前脚は保護。補正前後で差があるのは5組合計2,195画素。

nanolize の原画と現像後の比較。青空に限り周囲の散乱光を推定し、孤立した短い暗線だけを補った。山と雲の縁、接地前後の毛の領域は対象外。

[S2 F371 lens03](../../assets/v6_retake_assets/iterations/I14/01.png) ／ [S2 F372 lens03](../../assets/v6_retake_assets/iterations/I14/02.png) ／ [S2 F600 lens03](../../assets/v6_retake_assets/iterations/I14/03.png) ／ [S2 F600 lens10](../../assets/v6_retake_assets/iterations/I14/04.png) ／ [S2 F600 mane09](../../assets/v6_retake_assets/iterations/I14/05.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I14/metrics.json)

[独立審査](I14.md)　等速試写と本番で補正した全領域を照合し、空のきめの局所的な違いや時間的な変化を確認する。

## I03t　骨頭と伸筋腱の位置を変え、指同士の重なりを直す　FAIL

F685で四指の外周が異なる位置で4.8〜8.4画素動き、節の山と陰の並びは崩れた。示指の根元は球状に出すぎ、薬指の細い皺が薄れた。爪の5帯の明暗幅は中指18.90、薬指15.94。

nanolize の輪郭比較と組織ごとの反射。柄の下にある15,531頂点の位置を変え、四指の節と腱の形を別々にした。

[F639](../../assets/v6_retake_assets/iterations/I03t/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03t/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03t/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03t/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03t/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03t/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03t/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03t/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03t/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03t/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03t/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03t/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03t/13.png) ／ [F689](../../assets/v6_retake_assets/iterations/I03t/14.png) ／ [F600](../../assets/v6_retake_assets/iterations/I03t/15.png) ／ [F639](../../assets/v6_retake_assets/iterations/I03t/16.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03t/17.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03t/18.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03t/19.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03t/20.png) ／ [F690](../../assets/v6_retake_assets/iterations/I03t/21.png) ／ [F705](../../assets/v6_retake_assets/iterations/I03t/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03t/metrics.json)

[独立審査](I03t.md)　示指の骨頭を長手に延ばし、下の赤みを取り除く。中指から小指の各側面に異なる細い溝と照り返しを作り直す。

## I15　草の移植を実寸の地表でやり直し、空を原画から直す　PASS

浮いた122枚と埋まった52枚の根をすべて地表下13.06〜14.92mmに戻した。空の視線2,744本で交差74→0。主穂と枝は506時点で交差0。足内部の重なりは残るが、撮影画像に飛び出しや先行倒れは見えない。

nanolize の幾何・視線・輪郭の比較で影の元を特定。移植の行列をF1からF541の実寸に変え、風と押圧の評価後に原画を再撮影。I14の補間は検査用だけに残した。

[F371](../../assets/v6_retake_assets/iterations/I15/01.png) ／ [F372](../../assets/v6_retake_assets/iterations/I15/02.png) ／ [F421](../../assets/v6_retake_assets/iterations/I15/03.png) ／ [F451](../../assets/v6_retake_assets/iterations/I15/04.png) ／ [F498](../../assets/v6_retake_assets/iterations/I15/05.png) ／ [F536](../../assets/v6_retake_assets/iterations/I15/06.png) ／ [F541](../../assets/v6_retake_assets/iterations/I15/07.png) ／ [F542](../../assets/v6_retake_assets/iterations/I15/08.png) ／ [F543](../../assets/v6_retake_assets/iterations/I15/09.png) ／ [F544](../../assets/v6_retake_assets/iterations/I15/10.png) ／ [F545](../../assets/v6_retake_assets/iterations/I15/11.png) ／ [F600](../../assets/v6_retake_assets/iterations/I15/12.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I15/metrics.json)

[独立審査](I15.md)　本編の全351コマで暗線を再検査し、等速とコマ送りで踏圧の順序と縁を照合する。

## I03u　示指の輪郭をなだらかにし、指ごとに短い皺を造形する　FAIL

F685で示指外縁を4.47画素抑え、薬指の溝と縁の明るさの差は0.58→5.81。ただし示指の基部は147→160階調と明るくなりすぎ、皺から離れた四指にも粉のような斑が並んだ。

nanolize の投影比較と皮膚の粗さの調整。示指の出っ張りを骨の長手に延ばし、骨頭ごとに短い谷と縁の向き、繊維の反射を変えた。

[F639](../../assets/v6_retake_assets/iterations/I03u/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03u/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03u/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03u/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03u/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03u/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03u/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03u/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03u/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03u/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03u/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03u/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03u/13.png) ／ [F689](../../assets/v6_retake_assets/iterations/I03u/14.png) ／ [F600](../../assets/v6_retake_assets/iterations/I03u/15.png) ／ [F639](../../assets/v6_retake_assets/iterations/I03u/16.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03u/17.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03u/18.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03u/19.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03u/20.png) ／ [F690](../../assets/v6_retake_assets/iterations/I03u/21.png) ／ [F705](../../assets/v6_retake_assets/iterations/I03u/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03u/metrics.json)

[独立審査](I03u.md)　溝と縁以外は手全体に使っている毛穴を見せる。側面は骨頭の方向に沿った反射で色と明暗を戻す。

## I16　旗の右に続く足跡を同じ8本の靴底の型にそろえる　FAIL

右3歩の地形で溝の周期33.992・33.992・33.921mm。竿と支持脚の地形は不変、飛砂の貫通0。F183の左手前に長さ384mm、溝の周期29.205mmの旧い足跡が見えた。

nanolize の地表の接写、実寸の形と光の比較。型の中心座標と細分格子で踏面を分け、着地時の粒子を再計算。船に移る冒頭でも同じ地表を再現した。

[F94](../../assets/v6_retake_assets/iterations/I16/01.png) ／ [F128](../../assets/v6_retake_assets/iterations/I16/02.png) ／ [F183](../../assets/v6_retake_assets/iterations/I16/03.png) ／ [F360](../../assets/v6_retake_assets/iterations/I16/04.png) ／ [S7 F1](../../assets/v6_retake_assets/iterations/I16/05.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I16/metrics.json)

[独立審査](I16.md)　着陸船側の蛇行する経路にも同じ靴底を使い、遠近で崩れの細かさを変えながら、踏み跡と飛砂を再度照合する。

## I03v　指の側面を覆う斑を消し、皺の内側だけに繊維を残す　PASS

F685の示指の明度160.35→149.87、赤と緑の差47.90→59.36。白い粉と横斑が消え、爪と掌を保持。297時点で自己と柄の交差0、F688.027344で両指が離れ、再接触なし。

nanolize の材質と原寸露光比較。骨頭に沿う広い反射と、皺にだけ残る微細な粗さを分けた。繊維対象10,949→505頂点。

[F639](../../assets/v6_retake_assets/iterations/I03v/01.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03v/02.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03v/03.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03v/04.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03v/05.png) ／ [F639 親指側](../../assets/v6_retake_assets/iterations/I03v/06.png) ／ [F639 切っ先側](../../assets/v6_retake_assets/iterations/I03v/07.png) ／ [F685 親指側](../../assets/v6_retake_assets/iterations/I03v/08.png) ／ [F685 切っ先側](../../assets/v6_retake_assets/iterations/I03v/09.png) ／ [F0687.125 掌](../../assets/v6_retake_assets/iterations/I03v/10.png) ／ [F0687.500 掌](../../assets/v6_retake_assets/iterations/I03v/11.png) ／ [F0687.875 掌](../../assets/v6_retake_assets/iterations/I03v/12.png) ／ [F0688.000 掌](../../assets/v6_retake_assets/iterations/I03v/13.png) ／ [F689](../../assets/v6_retake_assets/iterations/I03v/14.png) ／ [F600](../../assets/v6_retake_assets/iterations/I03v/15.png) ／ [F639](../../assets/v6_retake_assets/iterations/I03v/16.png) ／ [F655](../../assets/v6_retake_assets/iterations/I03v/17.png) ／ [F685](../../assets/v6_retake_assets/iterations/I03v/18.png) ／ [F687](../../assets/v6_retake_assets/iterations/I03v/19.png) ／ [F688](../../assets/v6_retake_assets/iterations/I03v/20.png) ／ [F690](../../assets/v6_retake_assets/iterations/I03v/21.png) ／ [F705](../../assets/v6_retake_assets/iterations/I03v/22.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I03v/metrics.json)

[独立審査](I03v.md)　等速試写で肩、肘、手首、指の順と飛翔への接続を確認。

## I16b　旗の左の足跡も同じ靴底に揃える　FAIL

水平面では溝のピッチが33.89〜33.97mmに揃った。斜面に沿って測るとF183左6歩目の間隔39.88mm、縦長の跡が次章にも残る。

nanolize の空間尺度と終始フレーム対照。既存の左6歩の古い型を取り替えた。

[F94](../../assets/v6_retake_assets/iterations/I16b/01.png) ／ [F128](../../assets/v6_retake_assets/iterations/I16b/02.png) ／ [F183](../../assets/v6_retake_assets/iterations/I16b/03.png) ／ [F360](../../assets/v6_retake_assets/iterations/I16b/04.png) ／ [S7 F1](../../assets/v6_retake_assets/iterations/I16b/05.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I16b/metrics.json)

[独立審査](I16b.md)　地表の接平面を使って長さと幅を決め直す。

## I17　図面の全長をメートル表記と照合し、元の活字で訂正　PASS

363 FT 0 IN と 110.54 m にあった換算差102.4mmを、362 FT 8 IN（110.5408m）に修正。修正欄外の差は最大2階調、F350で16階調以上変化した画素は93個。

nanolize の原寸比較と材質の実寸管理。元の文字を印刷と反射の両方で読み替え、図面の傷や紙目は維持。

[F307](../../assets/v6_retake_assets/iterations/I17/01.png) ／ [F318](../../assets/v6_retake_assets/iterations/I17/02.png) ／ [F325](../../assets/v6_retake_assets/iterations/I17/03.png) ／ [F350](../../assets/v6_retake_assets/iterations/I17/04.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I17/metrics.json)

[独立審査](I17.md)　章全体に同じ活字を適用し、動作中も訂正が逆戻りしないか確認。

## I16c　地形の傾斜に沿わせ、靴底の実寸で踏み跡を押し直す　PASS

左6歩目は39.88→33.95mm、F183の投影長28.12→24.06px。9歩63区間で33.843〜34.179mm。左下の跡と地形の境界移動の差は両軸0.25px以内。

nanolize の実寸と接地検査。27歩ごとに接平面の直交軸を決め、粉体の縁と影を元の照明で再計算。前章末と次章冒頭を並べて比較。

[F94](../../assets/v6_retake_assets/iterations/I16c/01.png) ／ [F128](../../assets/v6_retake_assets/iterations/I16c/02.png) ／ [F183](../../assets/v6_retake_assets/iterations/I16c/03.png) ／ [F360](../../assets/v6_retake_assets/iterations/I16c/04.png) ／ [S7 F1](../../assets/v6_retake_assets/iterations/I16c/05.png) ／ [測定記録](../../assets/v6_retake_assets/iterations/I16c/metrics.json)

[独立審査](I16c.md)　等速で旗の根元の飛砂、周回中の溝と影、次章のつながりを確かめる。

## I18　草原の明るさを同じ時刻の原画で合わせる　FAIL

F370→371で手前の草が一段暗くなる。線形光で測った低周波の露光差を滑らかに解消。明度差は−5.72→−0.86に縮まったが、葉の反射が消え空の粒が粗くなる。

nanolize　lensfilm.compare と露光比較。光学フローで草の受光量だけを追跡。

[F368](../../assets/v6_retake_assets/B/01/grass01/pairs/0368.png) ／ [F369](../../assets/v6_retake_assets/B/01/grass01/pairs/0369.png) ／ [F370](../../assets/v6_retake_assets/B/01/grass01/pairs/0370.png) ／ [F371](../../assets/v6_retake_assets/B/01/grass01/pairs/0371.png) ／ [F372](../../assets/v6_retake_assets/B/01/grass01/pairs/0372.png) ／ [F373](../../assets/v6_retake_assets/B/01/grass01/pairs/0373.png) ／ [F374](../../assets/v6_retake_assets/B/01/grass01/pairs/0374.png) ／ [F375](../../assets/v6_retake_assets/B/01/grass01/pairs/0375.png) ／ [F376](../../assets/v6_retake_assets/B/01/grass01/pairs/0376.png) ／ [F377](../../assets/v6_retake_assets/B/01/grass01/pairs/0377.png) ／ [F378](../../assets/v6_retake_assets/B/01/grass01/pairs/0378.png) ／ [F379](../../assets/v6_retake_assets/B/01/grass01/pairs/0379.png) ／ [F380](../../assets/v6_retake_assets/B/01/grass01/pairs/0380.png) ／ [F381](../../assets/v6_retake_assets/B/01/grass01/pairs/0381.png) ／ [F382](../../assets/v6_retake_assets/B/01/grass01/pairs/0382.png) ／ [F383](../../assets/v6_retake_assets/B/01/grass01/pairs/0383.png) ／ [F384](../../assets/v6_retake_assets/B/01/grass01/pairs/0384.png) ／ [F385](../../assets/v6_retake_assets/B/01/grass01/pairs/0385.png) ／ [F386](../../assets/v6_retake_assets/B/01/grass01/pairs/0386.png) ／ [F387](../../assets/v6_retake_assets/B/01/grass01/pairs/0387.png) ／ [F388](../../assets/v6_retake_assets/B/01/grass01/pairs/0388.png) ／ [F389](../../assets/v6_retake_assets/B/01/grass01/pairs/0389.png) ／ [F390](../../assets/v6_retake_assets/B/01/grass01/pairs/0390.png) ／ [F391](../../assets/v6_retake_assets/B/01/grass01/pairs/0391.png) ／ [測定記録](../../assets/v6_retake_assets/B/01/grass01/compare.json)

[独立審査](grass01.md)　右手前の反射と、縮小された空とネイティブ解像度の空のノイズを調整する。

## I18b　空の粒を合わせ、同時刻に光る葉を引き継ぐ　FAIL

G730→731の空と右側の葉の跳ねは解消。G735〜738の下端に解像感の境が横一線に出て、近い穂に遠くの細い葉が巻き付いて見えた。

nanolize　lensfilm.compare で24組を原寸比較。両原画の動きに沿って反射の細部を同じ時刻に渡す。

[F368](../../assets/v6_retake_assets/B/01/grass02/pairs/0368.png) ／ [F369](../../assets/v6_retake_assets/B/01/grass02/pairs/0369.png) ／ [F370](../../assets/v6_retake_assets/B/01/grass02/pairs/0370.png) ／ [F371](../../assets/v6_retake_assets/B/01/grass02/pairs/0371.png) ／ [F372](../../assets/v6_retake_assets/B/01/grass02/pairs/0372.png) ／ [F373](../../assets/v6_retake_assets/B/01/grass02/pairs/0373.png) ／ [F374](../../assets/v6_retake_assets/B/01/grass02/pairs/0374.png) ／ [F375](../../assets/v6_retake_assets/B/01/grass02/pairs/0375.png) ／ [F376](../../assets/v6_retake_assets/B/01/grass02/pairs/0376.png) ／ [F377](../../assets/v6_retake_assets/B/01/grass02/pairs/0377.png) ／ [F378](../../assets/v6_retake_assets/B/01/grass02/pairs/0378.png) ／ [F379](../../assets/v6_retake_assets/B/01/grass02/pairs/0379.png) ／ [F380](../../assets/v6_retake_assets/B/01/grass02/pairs/0380.png) ／ [F381](../../assets/v6_retake_assets/B/01/grass02/pairs/0381.png) ／ [F382](../../assets/v6_retake_assets/B/01/grass02/pairs/0382.png) ／ [F383](../../assets/v6_retake_assets/B/01/grass02/pairs/0383.png) ／ [F384](../../assets/v6_retake_assets/B/01/grass02/pairs/0384.png) ／ [F385](../../assets/v6_retake_assets/B/01/grass02/pairs/0385.png) ／ [F386](../../assets/v6_retake_assets/B/01/grass02/pairs/0386.png) ／ [F387](../../assets/v6_retake_assets/B/01/grass02/pairs/0387.png) ／ [F388](../../assets/v6_retake_assets/B/01/grass02/pairs/0388.png) ／ [F389](../../assets/v6_retake_assets/B/01/grass02/pairs/0389.png) ／ [F390](../../assets/v6_retake_assets/B/01/grass02/pairs/0390.png) ／ [F391](../../assets/v6_retake_assets/B/01/grass02/pairs/0391.png) ／ [測定記録](../../assets/v6_retake_assets/B/01/grass02/compare.json)

[独立審査](grass02.md)　ピントの浅い手前の穂では反射を早めに切り替え、細部と中間の大きさの模様を分ける。

## I18c　草の反射をピントの深さと動きに合わせる　PASS

24組のうち18枚に補正。G730→731の草の反射と空の粒が連続。手前に回り込む細線と下辺の横線を解消した。G736の下端2領域の高域標準偏差は11.62／5.83から6.53／5.88へ。

nanolize　lensfilm.compareで同一時刻の24組を比較。移動量と焦点、細部のばらつきに合わせて葉の反射を切り替える。

[F368](../../assets/v6_retake_assets/B/01/grass03/pairs/0368.png) ／ [F369](../../assets/v6_retake_assets/B/01/grass03/pairs/0369.png) ／ [F370](../../assets/v6_retake_assets/B/01/grass03/pairs/0370.png) ／ [F371](../../assets/v6_retake_assets/B/01/grass03/pairs/0371.png) ／ [F372](../../assets/v6_retake_assets/B/01/grass03/pairs/0372.png) ／ [F373](../../assets/v6_retake_assets/B/01/grass03/pairs/0373.png) ／ [F374](../../assets/v6_retake_assets/B/01/grass03/pairs/0374.png) ／ [F375](../../assets/v6_retake_assets/B/01/grass03/pairs/0375.png) ／ [F376](../../assets/v6_retake_assets/B/01/grass03/pairs/0376.png) ／ [F377](../../assets/v6_retake_assets/B/01/grass03/pairs/0377.png) ／ [F378](../../assets/v6_retake_assets/B/01/grass03/pairs/0378.png) ／ [F379](../../assets/v6_retake_assets/B/01/grass03/pairs/0379.png) ／ [F380](../../assets/v6_retake_assets/B/01/grass03/pairs/0380.png) ／ [F381](../../assets/v6_retake_assets/B/01/grass03/pairs/0381.png) ／ [F382](../../assets/v6_retake_assets/B/01/grass03/pairs/0382.png) ／ [F383](../../assets/v6_retake_assets/B/01/grass03/pairs/0383.png) ／ [F384](../../assets/v6_retake_assets/B/01/grass03/pairs/0384.png) ／ [F385](../../assets/v6_retake_assets/B/01/grass03/pairs/0385.png) ／ [F386](../../assets/v6_retake_assets/B/01/grass03/pairs/0386.png) ／ [F387](../../assets/v6_retake_assets/B/01/grass03/pairs/0387.png) ／ [F388](../../assets/v6_retake_assets/B/01/grass03/pairs/0388.png) ／ [F389](../../assets/v6_retake_assets/B/01/grass03/pairs/0389.png) ／ [F390](../../assets/v6_retake_assets/B/01/grass03/pairs/0390.png) ／ [F391](../../assets/v6_retake_assets/B/01/grass03/pairs/0391.png) ／ [測定記録](../../assets/v6_retake_assets/B/01/grass03/compare.json)

[独立審査](grass03.md)　本番の露光は720pの原画から別に求め、圧縮後にも確認する。

## I19　塔頂の設備室を同じ時刻の高密度露光で検査する　FAIL

480p・10サンプルのF17にだけ黒い横斑が見えた。露光数を増やしても設備室の明度は11.03→10.51、前後の平均19.57には戻らなかった。

nanolize　lensfilm.compare と照明比較。F17〜20を720p・32サンプルで撮影し、問題のあるF17の設備室を高密度の原画から解像した。

[F13](../../assets/v6_retake_assets/B/01/signal01/pairs/0013.png) ／ [F14](../../assets/v6_retake_assets/B/01/signal01/pairs/0014.png) ／ [F15](../../assets/v6_retake_assets/B/01/signal01/pairs/0015.png) ／ [F16](../../assets/v6_retake_assets/B/01/signal01/pairs/0016.png) ／ [F17](../../assets/v6_retake_assets/B/01/signal01/pairs/0017.png) ／ [F18](../../assets/v6_retake_assets/B/01/signal01/pairs/0018.png) ／ [F19](../../assets/v6_retake_assets/B/01/signal01/pairs/0019.png) ／ [F20](../../assets/v6_retake_assets/B/01/signal01/pairs/0020.png) ／ [F21](../../assets/v6_retake_assets/B/01/signal01/pairs/0021.png) ／ [F22](../../assets/v6_retake_assets/B/01/signal01/pairs/0022.png) ／ [F23](../../assets/v6_retake_assets/B/01/signal01/pairs/0023.png) ／ [F24](../../assets/v6_retake_assets/B/01/signal01/pairs/0024.png) ／ [測定記録](../../assets/v6_retake_assets/B/01/signal01/compare.json)

[独立審査](signal01.md)　塔の面取りが幅ゼロになったときの法線を確認する。

## I19b　塔の角の反射を最初のコマからつなぐ　PASS

F17だけ塔の面取り幅がゼロになり、壁に暗い横斑が出た。F18と同じ最小幅を残し、壁の明るさが11.03から19.36に戻った。前後2コマの平均との差は約44%から約1%に縮小。

nanolize　lensfilm.compare と照明比較。各12コマを同じ座標で比較し、480pと720pの撮り直しで手すりと灯りの連続性を確認。

[F13](../../assets/v6_retake_assets/B/01/signal02/pairs/0013.png) ／ [F14](../../assets/v6_retake_assets/B/01/signal02/pairs/0014.png) ／ [F15](../../assets/v6_retake_assets/B/01/signal02/pairs/0015.png) ／ [F16](../../assets/v6_retake_assets/B/01/signal02/pairs/0016.png) ／ [F17](../../assets/v6_retake_assets/B/01/signal02/pairs/0017.png) ／ [F18](../../assets/v6_retake_assets/B/01/signal02/pairs/0018.png) ／ [F19](../../assets/v6_retake_assets/B/01/signal02/pairs/0019.png) ／ [F20](../../assets/v6_retake_assets/B/01/signal02/pairs/0020.png) ／ [F21](../../assets/v6_retake_assets/B/01/signal02/pairs/0021.png) ／ [F22](../../assets/v6_retake_assets/B/01/signal02/pairs/0022.png) ／ [F23](../../assets/v6_retake_assets/B/01/signal02/pairs/0023.png) ／ [F24](../../assets/v6_retake_assets/B/01/signal02/pairs/0024.png) ／ [測定記録](../../assets/v6_retake_assets/B/01/signal02/compare.json)

[独立審査](signal02.md)　試写のG1950だけを置換。720pの全長と圧縮後の画像でも横斑の有無を調べる。

## I20　鉄骨の隙間からのぞく塔頂灯の消灯を防ぐ　FAIL

F644・645・657で見えているはずの光が暗く落ちる現象は消えた。480pに縮小するとF667・672で光芯が鈍った。F671〜673のピーク輝度は218、176、214。

nanolize　lensfilm.compare、light、proofs。5時点の遮蔽と同じ時刻に、カメラや架構を動かさず灯火の周囲を384サンプルで追加撮影。

[F631](../../assets/v6_retake_assets/B/01/marker02/pairs/0631.png) ／ [F632](../../assets/v6_retake_assets/B/01/marker02/pairs/0632.png) ／ [F633](../../assets/v6_retake_assets/B/01/marker02/pairs/0633.png) ／ [F634](../../assets/v6_retake_assets/B/01/marker02/pairs/0634.png) ／ [F635](../../assets/v6_retake_assets/B/01/marker02/pairs/0635.png) ／ [F636](../../assets/v6_retake_assets/B/01/marker02/pairs/0636.png) ／ [F637](../../assets/v6_retake_assets/B/01/marker02/pairs/0637.png) ／ [F638](../../assets/v6_retake_assets/B/01/marker02/pairs/0638.png) ／ [F639](../../assets/v6_retake_assets/B/01/marker02/pairs/0639.png) ／ [F640](../../assets/v6_retake_assets/B/01/marker02/pairs/0640.png) ／ [F641](../../assets/v6_retake_assets/B/01/marker02/pairs/0641.png) ／ [F642](../../assets/v6_retake_assets/B/01/marker02/pairs/0642.png) ／ [F643](../../assets/v6_retake_assets/B/01/marker02/pairs/0643.png) ／ [F644](../../assets/v6_retake_assets/B/01/marker02/pairs/0644.png) ／ [F645](../../assets/v6_retake_assets/B/01/marker02/pairs/0645.png) ／ [F646](../../assets/v6_retake_assets/B/01/marker02/pairs/0646.png) ／ [F647](../../assets/v6_retake_assets/B/01/marker02/pairs/0647.png) ／ [F648](../../assets/v6_retake_assets/B/01/marker02/pairs/0648.png) ／ [F649](../../assets/v6_retake_assets/B/01/marker02/pairs/0649.png) ／ [F650](../../assets/v6_retake_assets/B/01/marker02/pairs/0650.png) ／ [F651](../../assets/v6_retake_assets/B/01/marker02/pairs/0651.png) ／ [F652](../../assets/v6_retake_assets/B/01/marker02/pairs/0652.png) ／ [F653](../../assets/v6_retake_assets/B/01/marker02/pairs/0653.png) ／ [F654](../../assets/v6_retake_assets/B/01/marker02/pairs/0654.png) ／ [F655](../../assets/v6_retake_assets/B/01/marker02/pairs/0655.png) ／ [F656](../../assets/v6_retake_assets/B/01/marker02/pairs/0656.png) ／ [F657](../../assets/v6_retake_assets/B/01/marker02/pairs/0657.png) ／ [F658](../../assets/v6_retake_assets/B/01/marker02/pairs/0658.png) ／ [F659](../../assets/v6_retake_assets/B/01/marker02/pairs/0659.png) ／ [F660](../../assets/v6_retake_assets/B/01/marker02/pairs/0660.png) ／ [F661](../../assets/v6_retake_assets/B/01/marker02/pairs/0661.png) ／ [F662](../../assets/v6_retake_assets/B/01/marker02/pairs/0662.png) ／ [F663](../../assets/v6_retake_assets/B/01/marker02/pairs/0663.png) ／ [F664](../../assets/v6_retake_assets/B/01/marker02/pairs/0664.png) ／ [F665](../../assets/v6_retake_assets/B/01/marker02/pairs/0665.png) ／ [F666](../../assets/v6_retake_assets/B/01/marker02/pairs/0666.png) ／ [F667](../../assets/v6_retake_assets/B/01/marker02/pairs/0667.png) ／ [F668](../../assets/v6_retake_assets/B/01/marker02/pairs/0668.png) ／ [F669](../../assets/v6_retake_assets/B/01/marker02/pairs/0669.png) ／ [F670](../../assets/v6_retake_assets/B/01/marker02/pairs/0670.png) ／ [F671](../../assets/v6_retake_assets/B/01/marker02/pairs/0671.png) ／ [F672](../../assets/v6_retake_assets/B/01/marker02/pairs/0672.png) ／ [F673](../../assets/v6_retake_assets/B/01/marker02/pairs/0673.png) ／ [F674](../../assets/v6_retake_assets/B/01/marker02/pairs/0674.png) ／ [F675](../../assets/v6_retake_assets/B/01/marker02/pairs/0675.png) ／ [F676](../../assets/v6_retake_assets/B/01/marker02/pairs/0676.png) ／ [F677](../../assets/v6_retake_assets/B/01/marker02/pairs/0677.png) ／ [F678](../../assets/v6_retake_assets/B/01/marker02/pairs/0678.png) ／ [F679](../../assets/v6_retake_assets/B/01/marker02/pairs/0679.png) ／ [F680](../../assets/v6_retake_assets/B/01/marker02/pairs/0680.png) ／ [F681](../../assets/v6_retake_assets/B/01/marker02/pairs/0681.png) ／ [F682](../../assets/v6_retake_assets/B/01/marker02/pairs/0682.png) ／ [F683](../../assets/v6_retake_assets/B/01/marker02/pairs/0683.png) ／ [F684](../../assets/v6_retake_assets/B/01/marker02/pairs/0684.png) ／ [F685](../../assets/v6_retake_assets/B/01/marker02/pairs/0685.png) ／ [F686](../../assets/v6_retake_assets/B/01/marker02/pairs/0686.png) ／ [測定記録](../../assets/v6_retake_assets/B/01/marker02/compare.json)

[独立審査](marker02.md)　同じ露光の表示光を線形化し、光の広がりを画素の面積で積分する。梁の輪郭と遮蔽を残す。

## I20b　塔頂灯の光量を保ち、遮蔽と明るさを合わせる　PASS

F642〜674では元の試写から隣り合うコマの最大輝度差が138.5から16.1へ、遮蔽を含む光の予測位置と重心の最大差が1.64から0.50画素に縮小。F667とF672で光芯が隣の画素へ移る際も、急に鈍って戻る見え方が消えた。

nanolize　lensfilm.compare と線形光の処理。画素の受光面を積分し、光源の周りだけ縦横の縮小率に合わせて帯域を制限。

[480p F631](../../assets/v6_retake_assets/B/01/marker03/pairs/0631.png) ／ [480p F632](../../assets/v6_retake_assets/B/01/marker03/pairs/0632.png) ／ [480p F633](../../assets/v6_retake_assets/B/01/marker03/pairs/0633.png) ／ [480p F634](../../assets/v6_retake_assets/B/01/marker03/pairs/0634.png) ／ [480p F635](../../assets/v6_retake_assets/B/01/marker03/pairs/0635.png) ／ [480p F636](../../assets/v6_retake_assets/B/01/marker03/pairs/0636.png) ／ [480p F637](../../assets/v6_retake_assets/B/01/marker03/pairs/0637.png) ／ [480p F638](../../assets/v6_retake_assets/B/01/marker03/pairs/0638.png) ／ [480p F639](../../assets/v6_retake_assets/B/01/marker03/pairs/0639.png) ／ [480p F640](../../assets/v6_retake_assets/B/01/marker03/pairs/0640.png) ／ [480p F641](../../assets/v6_retake_assets/B/01/marker03/pairs/0641.png) ／ [480p F642](../../assets/v6_retake_assets/B/01/marker03/pairs/0642.png) ／ [480p F643](../../assets/v6_retake_assets/B/01/marker03/pairs/0643.png) ／ [480p F644](../../assets/v6_retake_assets/B/01/marker03/pairs/0644.png) ／ [480p F645](../../assets/v6_retake_assets/B/01/marker03/pairs/0645.png) ／ [480p F646](../../assets/v6_retake_assets/B/01/marker03/pairs/0646.png) ／ [480p F647](../../assets/v6_retake_assets/B/01/marker03/pairs/0647.png) ／ [480p F648](../../assets/v6_retake_assets/B/01/marker03/pairs/0648.png) ／ [480p F649](../../assets/v6_retake_assets/B/01/marker03/pairs/0649.png) ／ [480p F650](../../assets/v6_retake_assets/B/01/marker03/pairs/0650.png) ／ [480p F651](../../assets/v6_retake_assets/B/01/marker03/pairs/0651.png) ／ [480p F652](../../assets/v6_retake_assets/B/01/marker03/pairs/0652.png) ／ [480p F653](../../assets/v6_retake_assets/B/01/marker03/pairs/0653.png) ／ [480p F654](../../assets/v6_retake_assets/B/01/marker03/pairs/0654.png) ／ [480p F655](../../assets/v6_retake_assets/B/01/marker03/pairs/0655.png) ／ [480p F656](../../assets/v6_retake_assets/B/01/marker03/pairs/0656.png) ／ [480p F657](../../assets/v6_retake_assets/B/01/marker03/pairs/0657.png) ／ [480p F658](../../assets/v6_retake_assets/B/01/marker03/pairs/0658.png) ／ [480p F659](../../assets/v6_retake_assets/B/01/marker03/pairs/0659.png) ／ [480p F660](../../assets/v6_retake_assets/B/01/marker03/pairs/0660.png) ／ [480p F661](../../assets/v6_retake_assets/B/01/marker03/pairs/0661.png) ／ [480p F662](../../assets/v6_retake_assets/B/01/marker03/pairs/0662.png) ／ [480p F663](../../assets/v6_retake_assets/B/01/marker03/pairs/0663.png) ／ [480p F664](../../assets/v6_retake_assets/B/01/marker03/pairs/0664.png) ／ [480p F665](../../assets/v6_retake_assets/B/01/marker03/pairs/0665.png) ／ [480p F666](../../assets/v6_retake_assets/B/01/marker03/pairs/0666.png) ／ [480p F667](../../assets/v6_retake_assets/B/01/marker03/pairs/0667.png) ／ [480p F668](../../assets/v6_retake_assets/B/01/marker03/pairs/0668.png) ／ [480p F669](../../assets/v6_retake_assets/B/01/marker03/pairs/0669.png) ／ [480p F670](../../assets/v6_retake_assets/B/01/marker03/pairs/0670.png) ／ [480p F671](../../assets/v6_retake_assets/B/01/marker03/pairs/0671.png) ／ [480p F672](../../assets/v6_retake_assets/B/01/marker03/pairs/0672.png) ／ [480p F673](../../assets/v6_retake_assets/B/01/marker03/pairs/0673.png) ／ [480p F674](../../assets/v6_retake_assets/B/01/marker03/pairs/0674.png) ／ [480p F675](../../assets/v6_retake_assets/B/01/marker03/pairs/0675.png) ／ [480p F676](../../assets/v6_retake_assets/B/01/marker03/pairs/0676.png) ／ [480p F677](../../assets/v6_retake_assets/B/01/marker03/pairs/0677.png) ／ [480p F678](../../assets/v6_retake_assets/B/01/marker03/pairs/0678.png) ／ [480p F679](../../assets/v6_retake_assets/B/01/marker03/pairs/0679.png) ／ [480p F680](../../assets/v6_retake_assets/B/01/marker03/pairs/0680.png) ／ [480p F681](../../assets/v6_retake_assets/B/01/marker03/pairs/0681.png) ／ [480p F682](../../assets/v6_retake_assets/B/01/marker03/pairs/0682.png) ／ [480p F683](../../assets/v6_retake_assets/B/01/marker03/pairs/0683.png) ／ [480p F684](../../assets/v6_retake_assets/B/01/marker03/pairs/0684.png) ／ [480p F685](../../assets/v6_retake_assets/B/01/marker03/pairs/0685.png) ／ [480p F686](../../assets/v6_retake_assets/B/01/marker03/pairs/0686.png) ／ [720p F631](../../assets/v6_retake_assets/C/01/marker03/pairs/0631.png) ／ [720p F632](../../assets/v6_retake_assets/C/01/marker03/pairs/0632.png) ／ [720p F633](../../assets/v6_retake_assets/C/01/marker03/pairs/0633.png) ／ [720p F634](../../assets/v6_retake_assets/C/01/marker03/pairs/0634.png) ／ [720p F635](../../assets/v6_retake_assets/C/01/marker03/pairs/0635.png) ／ [720p F636](../../assets/v6_retake_assets/C/01/marker03/pairs/0636.png) ／ [720p F637](../../assets/v6_retake_assets/C/01/marker03/pairs/0637.png) ／ [720p F638](../../assets/v6_retake_assets/C/01/marker03/pairs/0638.png) ／ [720p F639](../../assets/v6_retake_assets/C/01/marker03/pairs/0639.png) ／ [720p F640](../../assets/v6_retake_assets/C/01/marker03/pairs/0640.png) ／ [720p F641](../../assets/v6_retake_assets/C/01/marker03/pairs/0641.png) ／ [720p F642](../../assets/v6_retake_assets/C/01/marker03/pairs/0642.png) ／ [720p F643](../../assets/v6_retake_assets/C/01/marker03/pairs/0643.png) ／ [720p F644](../../assets/v6_retake_assets/C/01/marker03/pairs/0644.png) ／ [720p F645](../../assets/v6_retake_assets/C/01/marker03/pairs/0645.png) ／ [720p F646](../../assets/v6_retake_assets/C/01/marker03/pairs/0646.png) ／ [720p F647](../../assets/v6_retake_assets/C/01/marker03/pairs/0647.png) ／ [720p F648](../../assets/v6_retake_assets/C/01/marker03/pairs/0648.png) ／ [720p F649](../../assets/v6_retake_assets/C/01/marker03/pairs/0649.png) ／ [720p F650](../../assets/v6_retake_assets/C/01/marker03/pairs/0650.png) ／ [720p F651](../../assets/v6_retake_assets/C/01/marker03/pairs/0651.png) ／ [720p F652](../../assets/v6_retake_assets/C/01/marker03/pairs/0652.png) ／ [720p F653](../../assets/v6_retake_assets/C/01/marker03/pairs/0653.png) ／ [720p F654](../../assets/v6_retake_assets/C/01/marker03/pairs/0654.png) ／ [720p F655](../../assets/v6_retake_assets/C/01/marker03/pairs/0655.png) ／ [720p F656](../../assets/v6_retake_assets/C/01/marker03/pairs/0656.png) ／ [720p F657](../../assets/v6_retake_assets/C/01/marker03/pairs/0657.png) ／ [720p F658](../../assets/v6_retake_assets/C/01/marker03/pairs/0658.png) ／ [720p F659](../../assets/v6_retake_assets/C/01/marker03/pairs/0659.png) ／ [720p F660](../../assets/v6_retake_assets/C/01/marker03/pairs/0660.png) ／ [720p F661](../../assets/v6_retake_assets/C/01/marker03/pairs/0661.png) ／ [720p F662](../../assets/v6_retake_assets/C/01/marker03/pairs/0662.png) ／ [720p F663](../../assets/v6_retake_assets/C/01/marker03/pairs/0663.png) ／ [720p F664](../../assets/v6_retake_assets/C/01/marker03/pairs/0664.png) ／ [720p F665](../../assets/v6_retake_assets/C/01/marker03/pairs/0665.png) ／ [720p F666](../../assets/v6_retake_assets/C/01/marker03/pairs/0666.png) ／ [720p F667](../../assets/v6_retake_assets/C/01/marker03/pairs/0667.png) ／ [720p F668](../../assets/v6_retake_assets/C/01/marker03/pairs/0668.png) ／ [720p F669](../../assets/v6_retake_assets/C/01/marker03/pairs/0669.png) ／ [720p F670](../../assets/v6_retake_assets/C/01/marker03/pairs/0670.png) ／ [720p F671](../../assets/v6_retake_assets/C/01/marker03/pairs/0671.png) ／ [720p F672](../../assets/v6_retake_assets/C/01/marker03/pairs/0672.png) ／ [720p F673](../../assets/v6_retake_assets/C/01/marker03/pairs/0673.png) ／ [720p F674](../../assets/v6_retake_assets/C/01/marker03/pairs/0674.png) ／ [720p F675](../../assets/v6_retake_assets/C/01/marker03/pairs/0675.png) ／ [720p F676](../../assets/v6_retake_assets/C/01/marker03/pairs/0676.png) ／ [720p F677](../../assets/v6_retake_assets/C/01/marker03/pairs/0677.png) ／ [720p F678](../../assets/v6_retake_assets/C/01/marker03/pairs/0678.png) ／ [720p F679](../../assets/v6_retake_assets/C/01/marker03/pairs/0679.png) ／ [720p F680](../../assets/v6_retake_assets/C/01/marker03/pairs/0680.png) ／ [720p F681](../../assets/v6_retake_assets/C/01/marker03/pairs/0681.png) ／ [720p F682](../../assets/v6_retake_assets/C/01/marker03/pairs/0682.png) ／ [720p F683](../../assets/v6_retake_assets/C/01/marker03/pairs/0683.png) ／ [720p F684](../../assets/v6_retake_assets/C/01/marker03/pairs/0684.png) ／ [720p F685](../../assets/v6_retake_assets/C/01/marker03/pairs/0685.png) ／ [720p F686](../../assets/v6_retake_assets/C/01/marker03/pairs/0686.png) ／ [測定記録](../../assets/v6_retake_assets/B/01/marker03/compare.json)

[独立審査](marker03.md)　720pでは塔頂灯を同時刻に384標本で撮影。遮蔽面積と光量の相関が0.936から0.977へ上がり、隣り合うコマの輝度差の最大値は13.94から8.23に低下。480pと720pをそれぞれ原寸で比較できます。

720p　[測定記録](../../assets/v6_retake_assets/C/01/marker03/compare.json) ／ [独立確認](marker03_native.md)

## I21b　放水の末端を細かな粒に分ける　FAIL

散水扇が台の手前でまっすぐ切れていた。水面が伸びる間に膜を細らせ、弧を描く飛沫と着水の跳ねに分けた。

nanolize　lensfilm.compare。薄い膜と飛沫を別々に移流。

[F89](../../assets/v6_retake_assets/C/01/spray02/pairs/0089.png) ／ [F108](../../assets/v6_retake_assets/C/01/spray02/pairs/0108.png) ／ [F120](../../assets/v6_retake_assets/C/01/spray02/pairs/0120.png) ／ [F133](../../assets/v6_retake_assets/C/01/spray02/pairs/0133.png) ／ [F136](../../assets/v6_retake_assets/C/01/spray02/pairs/0136.png) ／ [F138](../../assets/v6_retake_assets/C/01/spray02/pairs/0138.png) ／ [F141](../../assets/v6_retake_assets/C/01/spray02/pairs/0141.png) ／ [F143](../../assets/v6_retake_assets/C/01/spray02/pairs/0143.png) ／ [F145](../../assets/v6_retake_assets/C/01/spray02/pairs/0145.png) ／ [F151](../../assets/v6_retake_assets/C/01/spray02/pairs/0151.png) ／ [F155](../../assets/v6_retake_assets/C/01/spray02/pairs/0155.png) ／ [F156](../../assets/v6_retake_assets/C/01/spray02/pairs/0156.png) ／ [F157](../../assets/v6_retake_assets/C/01/spray02/pairs/0157.png) ／ [F161](../../assets/v6_retake_assets/C/01/spray02/pairs/0161.png) ／ [F163](../../assets/v6_retake_assets/C/01/spray02/pairs/0163.png) ／ [F165](../../assets/v6_retake_assets/C/01/spray02/pairs/0165.png) ／ [F170](../../assets/v6_retake_assets/C/01/spray02/pairs/0170.png) ／ [F184](../../assets/v6_retake_assets/C/01/spray02/pairs/0184.png) ／ [F207](../../assets/v6_retake_assets/C/01/spray02/pairs/0207.png) ／ [F235](../../assets/v6_retake_assets/C/01/spray02/pairs/0235.png) ／ [F258](../../assets/v6_retake_assets/C/01/spray02/pairs/0258.png) ／ [F294](../../assets/v6_retake_assets/C/01/spray02/pairs/0294.png) ／ [F343](../../assets/v6_retake_assets/C/01/spray02/pairs/0343.png) ／ [F360](../../assets/v6_retake_assets/C/01/spray02/pairs/0360.png) ／ [F375](../../assets/v6_retake_assets/C/01/spray02/pairs/0375.png) ／ [F398](../../assets/v6_retake_assets/C/01/spray02/pairs/0398.png) ／ [F409](../../assets/v6_retake_assets/C/01/spray02/pairs/0409.png) ／ [測定記録](../../assets/v6_retake_assets/C/01/spray02/compare.json)

[独立審査](spray02.md)　4番の霧の中に約100画素の黒い筋が残る。透過の積み重なりと着水時の隅を検査する。

## I21c　重なった透明な水面から黒い筋を除く　FAIL

旧点火時刻の同じ20コマを照合した。右奥の霧を横切る暗線は消え、F156で横97画素の上下に対する濃度差が38.65から2.23階調に下がった。

nanolize　lensfilm.compare。空気だけの四角面を削除し、透過の上限を48に設定。

[F133](../../assets/v6_retake_assets/director/spray03/pairs/0133.png) ／ [F136](../../assets/v6_retake_assets/director/spray03/pairs/0136.png) ／ [F138](../../assets/v6_retake_assets/director/spray03/pairs/0138.png) ／ [F141](../../assets/v6_retake_assets/director/spray03/pairs/0141.png) ／ [F143](../../assets/v6_retake_assets/director/spray03/pairs/0143.png) ／ [F145](../../assets/v6_retake_assets/director/spray03/pairs/0145.png) ／ [F151](../../assets/v6_retake_assets/director/spray03/pairs/0151.png) ／ [F154](../../assets/v6_retake_assets/director/spray03/pairs/0154.png) ／ [F155](../../assets/v6_retake_assets/director/spray03/pairs/0155.png) ／ [F156](../../assets/v6_retake_assets/director/spray03/pairs/0156.png) ／ [F157](../../assets/v6_retake_assets/director/spray03/pairs/0157.png) ／ [F158](../../assets/v6_retake_assets/director/spray03/pairs/0158.png) ／ [F159](../../assets/v6_retake_assets/director/spray03/pairs/0159.png) ／ [F161](../../assets/v6_retake_assets/director/spray03/pairs/0161.png) ／ [F163](../../assets/v6_retake_assets/director/spray03/pairs/0163.png) ／ [F165](../../assets/v6_retake_assets/director/spray03/pairs/0165.png) ／ [F170](../../assets/v6_retake_assets/director/spray03/pairs/0170.png) ／ [F184](../../assets/v6_retake_assets/director/spray03/pairs/0184.png) ／ [F207](../../assets/v6_retake_assets/director/spray03/pairs/0207.png) ／ [F258](../../assets/v6_retake_assets/director/spray03/pairs/0258.png) ／ [測定記録](../../assets/v6_retake_assets/director/spray03/compare.json)

[独立審査](spray03.md)　手前の白い水筋の折れと跳ね返りの細さは残る。扇を一枚の面で描く構造を改め、水束、飛沫と床の跳ねを一体で追う。

## I21d　水の膜を56束の飛沫と跳ね返りに変更　FAIL

6番の折れた白線と4番に残っていた暗い筋が消え、床からの跳ねと反射が見える。

nanolize　lensfilm.compare。圧力、初速、床面での着水、反跳の飛跡を計算し、着水する範囲に小さな波を立てた。

[F133](../../assets/v6_retake_assets/director/spray04/pairs/0133.png) ／ [F136](../../assets/v6_retake_assets/director/spray04/pairs/0136.png) ／ [F138](../../assets/v6_retake_assets/director/spray04/pairs/0138.png) ／ [F141](../../assets/v6_retake_assets/director/spray04/pairs/0141.png) ／ [F143](../../assets/v6_retake_assets/director/spray04/pairs/0143.png) ／ [F145](../../assets/v6_retake_assets/director/spray04/pairs/0145.png) ／ [F151](../../assets/v6_retake_assets/director/spray04/pairs/0151.png) ／ [F155](../../assets/v6_retake_assets/director/spray04/pairs/0155.png) ／ [F156](../../assets/v6_retake_assets/director/spray04/pairs/0156.png) ／ [F157](../../assets/v6_retake_assets/director/spray04/pairs/0157.png) ／ [F158](../../assets/v6_retake_assets/director/spray04/pairs/0158.png) ／ [F161](../../assets/v6_retake_assets/director/spray04/pairs/0161.png) ／ [F163](../../assets/v6_retake_assets/director/spray04/pairs/0163.png) ／ [F165](../../assets/v6_retake_assets/director/spray04/pairs/0165.png) ／ [F170](../../assets/v6_retake_assets/director/spray04/pairs/0170.png) ／ [F184](../../assets/v6_retake_assets/director/spray04/pairs/0184.png) ／ [F195](../../assets/v6_retake_assets/director/spray04/pairs/0195.png) ／ [F207](../../assets/v6_retake_assets/director/spray04/pairs/0207.png) ／ [F258](../../assets/v6_retake_assets/director/spray04/pairs/0258.png) ／ [F286](../../assets/v6_retake_assets/director/spray04/pairs/0286.png) ／ [F365](../../assets/v6_retake_assets/director/spray04/pairs/0365.png) ／ [測定記録](../../assets/v6_retake_assets/director/spray04/compare.json)

[独立審査](spray04.md)　旧F195・207で大粒が白い小石に見える。着水時に分裂する粒に変え、新時計で最も大きく映るF295付近も比較。

## I21e　発射台の床で跳ね返る水を細かく分ける　FAIL

6番の着水で白い石に見えた粒が消えた。旧F195・207の粒の見かけの大きさの95%点は6.79・7.42から3.18・3.34px。

nanolize　lensfilm.compare。着水前の軌道を保存したまま、床に当たった時点で速度が異なる粒へ分け、鋼材との交差を検査した。

[F136](../../assets/v6_retake_assets/director/spray05/pairs/0136.png) ／ [F145](../../assets/v6_retake_assets/director/spray05/pairs/0145.png) ／ [F156](../../assets/v6_retake_assets/director/spray05/pairs/0156.png) ／ [F161](../../assets/v6_retake_assets/director/spray05/pairs/0161.png) ／ [F165](../../assets/v6_retake_assets/director/spray05/pairs/0165.png) ／ [F184](../../assets/v6_retake_assets/director/spray05/pairs/0184.png) ／ [F189](../../assets/v6_retake_assets/director/spray05/pairs/0189.png) ／ [F195](../../assets/v6_retake_assets/director/spray05/pairs/0195.png) ／ [F199](../../assets/v6_retake_assets/director/spray05/pairs/0199.png) ／ [F207](../../assets/v6_retake_assets/director/spray05/pairs/0207.png) ／ [F258](../../assets/v6_retake_assets/director/spray05/pairs/0258.png) ／ [F286](../../assets/v6_retake_assets/director/spray05/pairs/0286.png) ／ [F295](../../assets/v6_retake_assets/director/spray05/pairs/0295.png) ／ [F365](../../assets/v6_retake_assets/director/spray05/pairs/0365.png) ／ [測定記録](../../assets/v6_retake_assets/director/spray05/compare.json)

[独立審査](spray05.md)　7番の流れの途中に折れた白い筋がある。束のまま伸ばさず、角に達する前に霧状の水滴へ連続的に移す。

## I21f　手前の7番を水滴へ、止まった折れ線を解消　FAIL

旧F136・156・195で白く折れた筋がなくなり、6番の着水も維持。追加分の粒は延べ約226万件で露光中の鋼材との干渉0。

nanolize　lensfilm.compare。噴口から最初の5断面だけを水柱に残し、下流は流速を引き継いだ個々の飛沫に切り替えた。

[F136](../../assets/v6_retake_assets/director/spray06/pairs/0136.png) ／ [F145](../../assets/v6_retake_assets/director/spray06/pairs/0145.png) ／ [F156](../../assets/v6_retake_assets/director/spray06/pairs/0156.png) ／ [F161](../../assets/v6_retake_assets/director/spray06/pairs/0161.png) ／ [F165](../../assets/v6_retake_assets/director/spray06/pairs/0165.png) ／ [F184](../../assets/v6_retake_assets/director/spray06/pairs/0184.png) ／ [F189](../../assets/v6_retake_assets/director/spray06/pairs/0189.png) ／ [F195](../../assets/v6_retake_assets/director/spray06/pairs/0195.png) ／ [F199](../../assets/v6_retake_assets/director/spray06/pairs/0199.png) ／ [F207](../../assets/v6_retake_assets/director/spray06/pairs/0207.png) ／ [F258](../../assets/v6_retake_assets/director/spray06/pairs/0258.png) ／ [F286](../../assets/v6_retake_assets/director/spray06/pairs/0286.png) ／ [F295](../../assets/v6_retake_assets/director/spray06/pairs/0295.png) ／ [F365](../../assets/v6_retake_assets/director/spray06/pairs/0365.png) ／ [測定記録](../../assets/v6_retake_assets/director/spray06/compare.json)

[独立審査](spray06.md)　旧F184・189・195に右奥4番の水が黒い折れ線として残る。10か所すべてで画面に出る折れを調べて流れを分ける。

## I21g　奥の水柱も着水前に細かく分ける　PASS

右奥の折れ線が消え、旧F156で暗い飛沫の面積率は14.96%から14.77%に。6番の跳ねと7番の透け、床の反射を保持した。

nanolize　lensfilm.compare。10口を旧42枚と新21枚に投影し、右奥の4番を含む7口で速度を引き継いだ飛沫を増やした。

[F136](../../assets/v6_retake_assets/director/spray07/pairs/0136.png) ／ [F145](../../assets/v6_retake_assets/director/spray07/pairs/0145.png) ／ [F156](../../assets/v6_retake_assets/director/spray07/pairs/0156.png) ／ [F161](../../assets/v6_retake_assets/director/spray07/pairs/0161.png) ／ [F165](../../assets/v6_retake_assets/director/spray07/pairs/0165.png) ／ [F184](../../assets/v6_retake_assets/director/spray07/pairs/0184.png) ／ [F189](../../assets/v6_retake_assets/director/spray07/pairs/0189.png) ／ [F195](../../assets/v6_retake_assets/director/spray07/pairs/0195.png) ／ [F199](../../assets/v6_retake_assets/director/spray07/pairs/0199.png) ／ [F207](../../assets/v6_retake_assets/director/spray07/pairs/0207.png) ／ [F258](../../assets/v6_retake_assets/director/spray07/pairs/0258.png) ／ [F286](../../assets/v6_retake_assets/director/spray07/pairs/0286.png) ／ [F295](../../assets/v6_retake_assets/director/spray07/pairs/0295.png) ／ [F365](../../assets/v6_retake_assets/director/spray07/pairs/0365.png) ／ [測定記録](../../assets/v6_retake_assets/director/spray07/compare.json)

[独立審査](spray07.md)　旧F195は短い飛沫が重なる。旋回中に点火する新しい時計の連番で、途切れと点滅がないか確認する。

## I22　風で揺れる草と足音の揺れを分ける　PASS

草の動きに溜まった22コマ分のずれを80コマに分けて吸収。画面全体に足音6拍の縦揺れを加え、中央の振幅は0.86、1.52、2.65、4.32、7.18、13.25画素。28秒前後で2コマごとの明滅を示した領域の最大値は2.47%から0.053%へ縮小。

nanolize　lensfilm.compare。露光中の風の位相とカメラの角度を1/8コマ刻みで計算し、画面中央と四隅へ再投影。

[F397](../../assets/v6_retake_assets/director/breeze01/pairs/0397.png) ／ [F399](../../assets/v6_retake_assets/director/breeze01/pairs/0399.png) ／ [F401](../../assets/v6_retake_assets/director/breeze01/pairs/0401.png) ／ [F413](../../assets/v6_retake_assets/director/breeze01/pairs/0413.png) ／ [F425](../../assets/v6_retake_assets/director/breeze01/pairs/0425.png) ／ [F437](../../assets/v6_retake_assets/director/breeze01/pairs/0437.png) ／ [F440](../../assets/v6_retake_assets/director/breeze01/pairs/0440.png) ／ [F448](../../assets/v6_retake_assets/director/breeze01/pairs/0448.png) ／ [F461](../../assets/v6_retake_assets/director/breeze01/pairs/0461.png) ／ [F470](../../assets/v6_retake_assets/director/breeze01/pairs/0470.png) ／ [F472](../../assets/v6_retake_assets/director/breeze01/pairs/0472.png) ／ [F474](../../assets/v6_retake_assets/director/breeze01/pairs/0474.png) ／ [F476](../../assets/v6_retake_assets/director/breeze01/pairs/0476.png) ／ [F478](../../assets/v6_retake_assets/director/breeze01/pairs/0478.png) ／ [F480](../../assets/v6_retake_assets/director/breeze01/pairs/0480.png) ／ [F482](../../assets/v6_retake_assets/director/breeze01/pairs/0482.png) ／ [F484](../../assets/v6_retake_assets/director/breeze01/pairs/0484.png) ／ [F486](../../assets/v6_retake_assets/director/breeze01/pairs/0486.png) ／ [F488](../../assets/v6_retake_assets/director/breeze01/pairs/0488.png) ／ [F490](../../assets/v6_retake_assets/director/breeze01/pairs/0490.png) ／ [F492](../../assets/v6_retake_assets/director/breeze01/pairs/0492.png) ／ [F494](../../assets/v6_retake_assets/director/breeze01/pairs/0494.png) ／ [F496](../../assets/v6_retake_assets/director/breeze01/pairs/0496.png) ／ [F498](../../assets/v6_retake_assets/director/breeze01/pairs/0498.png) ／ [F501](../../assets/v6_retake_assets/director/breeze01/pairs/0501.png) ／ [F510](../../assets/v6_retake_assets/director/breeze01/pairs/0510.png) ／ [F522](../../assets/v6_retake_assets/director/breeze01/pairs/0522.png) ／ [F524](../../assets/v6_retake_assets/director/breeze01/pairs/0524.png) ／ [F531](../../assets/v6_retake_assets/director/breeze01/pairs/0531.png) ／ [F541](../../assets/v6_retake_assets/director/breeze01/pairs/0541.png) ／ [F542](../../assets/v6_retake_assets/director/breeze01/pairs/0542.png) ／ [F543](../../assets/v6_retake_assets/director/breeze01/pairs/0543.png) ／ [F545](../../assets/v6_retake_assets/director/breeze01/pairs/0545.png) ／ [F550](../../assets/v6_retake_assets/director/breeze01/pairs/0550.png) ／ [F556](../../assets/v6_retake_assets/director/breeze01/pairs/0556.png) ／ [測定記録](../../assets/v6_retake_assets/director/breeze01/compare.json)

[独立審査](breeze01.md)　原寸の草と、試写で同じ方向に揺れる木・山を独立確認。音との同時再生と最終圧縮は通しで再確認する。

## I23　右手の握りを内側に返す　FAIL

シャフトの周りで掌を返し、前腕へひねりを分散させた。単独試験の形を通し撮影で再現できず、右手が柄から消え、肩から面が画面外へ伸びた。

nanolize　lensfilm.compare と、カメラから粒度1画素の投影、柄の接触面の時間検査。

[F579](../../assets/v6_retake_assets/director/inside01/pairs/0579.png) ／ [F639](../../assets/v6_retake_assets/director/inside01/pairs/0639.png) ／ [F655](../../assets/v6_retake_assets/director/inside01/pairs/0655.png) ／ [F675](../../assets/v6_retake_assets/director/inside01/pairs/0675.png) ／ [F676](../../assets/v6_retake_assets/director/inside01/pairs/0676.png) ／ [F685](../../assets/v6_retake_assets/director/inside01/pairs/0685.png) ／ [F687](../../assets/v6_retake_assets/director/inside01/pairs/0687.png) ／ [F688](../../assets/v6_retake_assets/director/inside01/pairs/0688.png) ／ [F689](../../assets/v6_retake_assets/director/inside01/pairs/0689.png) ／ [F690](../../assets/v6_retake_assets/director/inside01/pairs/0690.png) ／ [測定記録](../../assets/v6_retake_assets/director/inside01/compare.json)

[独立審査](inside01.md)　撮影と単独試験の対象が78,280頂点と77,649頂点で食い違った。F639の姿勢を確定してから握りを組み直し、メッシュの大きさも確認する。

## I23b　握りを作る前に走者の姿勢を確定する　FAIL

撮影でも77,649頂点で右手の形を再現。F655の爪は129画素から0になり、F689で手が槍と離れた。

nanolize　lensfilm.compare と柄の周りの手指・腕の画素単位の投影検査。

[F578](../../assets/v6_retake_assets/director/inside02/pairs/0578.png) ／ [F579](../../assets/v6_retake_assets/director/inside02/pairs/0579.png) ／ [F639](../../assets/v6_retake_assets/director/inside02/pairs/0639.png) ／ [F655](../../assets/v6_retake_assets/director/inside02/pairs/0655.png) ／ [F675](../../assets/v6_retake_assets/director/inside02/pairs/0675.png) ／ [F676](../../assets/v6_retake_assets/director/inside02/pairs/0676.png) ／ [F685](../../assets/v6_retake_assets/director/inside02/pairs/0685.png) ／ [F687](../../assets/v6_retake_assets/director/inside02/pairs/0687.png) ／ [F688](../../assets/v6_retake_assets/director/inside02/pairs/0688.png) ／ [F689](../../assets/v6_retake_assets/director/inside02/pairs/0689.png) ／ [F690](../../assets/v6_retake_assets/director/inside02/pairs/0690.png) ／ [F694](../../assets/v6_retake_assets/director/inside02/pairs/0694.png) ／ [F700](../../assets/v6_retake_assets/director/inside02/pairs/0700.png) ／ [F706](../../assets/v6_retake_assets/director/inside02/pairs/0706.png) ／ [測定記録](../../assets/v6_retake_assets/director/inside02/compare.json)

[独立審査](inside02.md)　F655と685で前腕の途中に角ができる。手根から肘にかけて、断面中心と回旋を再配分する。

## I23c　槍を体側から握り、肘から離手までつなぐ　PASS

手の甲をカメラに向けたまま、前腕の不要な折れがF655で31.16°から7.98°、F685で46.22°から18.43°に減った。F688で離れた後、再接触なし。

nanolize　lensfilm.compare。逆手の指節、手根骨と前腕の支点を同じ空間で評価。

[手首の検査 F579](../../assets/v6_retake_assets/director/inside03/pairs/0579.png) ／ [手首の検査 F591](../../assets/v6_retake_assets/director/inside03/pairs/0591.png) ／ [手首の検査 F639](../../assets/v6_retake_assets/director/inside03/pairs/0639.png) ／ [手首の検査 F655](../../assets/v6_retake_assets/director/inside03/pairs/0655.png) ／ [手首の検査 F675](../../assets/v6_retake_assets/director/inside03/pairs/0675.png) ／ [手首の検査 F676](../../assets/v6_retake_assets/director/inside03/pairs/0676.png) ／ [手首の検査 F685](../../assets/v6_retake_assets/director/inside03/pairs/0685.png) ／ [手首の検査 F687](../../assets/v6_retake_assets/director/inside03/pairs/0687.png) ／ [手首の検査 F688](../../assets/v6_retake_assets/director/inside03/pairs/0688.png) ／ [手首の検査 F689](../../assets/v6_retake_assets/director/inside03/pairs/0689.png) ／ [手首の検査 F690](../../assets/v6_retake_assets/director/inside03/pairs/0690.png) ／ [手首の検査 F694](../../assets/v6_retake_assets/director/inside03/pairs/0694.png) ／ [手首の検査 F706](../../assets/v6_retake_assets/director/inside03/pairs/0706.png) ／ [測定記録](../../assets/v6_retake_assets/director/inside03/compare.json)

[独立審査](inside03.md)　夕方の斜面の露光でも握りと肘を確認し、投擲の全コマをつなぐ。

## I24　月の方向を固定　FAIL

月が下がる補間を廃止。42秒の月は止まったが、谷の雲が画面の内側で消えて別の雲が出た。

nanolize　lensfilm.compare と星の方向。天体は光学的な角度で再投影。

[F97](../../assets/v6_retake_assets/director/moon01/pairs/0097.png) ／ [F103](../../assets/v6_retake_assets/director/moon01/pairs/0103.png) ／ [F106](../../assets/v6_retake_assets/director/moon01/pairs/0106.png) ／ [F109](../../assets/v6_retake_assets/director/moon01/pairs/0109.png) ／ [F113](../../assets/v6_retake_assets/director/moon01/pairs/0113.png) ／ [F117](../../assets/v6_retake_assets/director/moon01/pairs/0117.png) ／ [F121](../../assets/v6_retake_assets/director/moon01/pairs/0121.png) ／ [F124](../../assets/v6_retake_assets/director/moon01/pairs/0124.png) ／ [F131](../../assets/v6_retake_assets/director/moon01/pairs/0131.png) ／ [F141](../../assets/v6_retake_assets/director/moon01/pairs/0141.png) ／ [F147](../../assets/v6_retake_assets/director/moon01/pairs/0147.png) ／ [F153](../../assets/v6_retake_assets/director/moon01/pairs/0153.png) ／ [F160](../../assets/v6_retake_assets/director/moon01/pairs/0160.png) ／ [F169](../../assets/v6_retake_assets/director/moon01/pairs/0169.png) ／ [F177](../../assets/v6_retake_assets/director/moon01/pairs/0177.png) ／ [F186](../../assets/v6_retake_assets/director/moon01/pairs/0186.png) ／ [F195](../../assets/v6_retake_assets/director/moon01/pairs/0195.png) ／ [F202](../../assets/v6_retake_assets/director/moon01/pairs/0202.png) ／ [F210](../../assets/v6_retake_assets/director/moon01/pairs/0210.png) ／ [F222](../../assets/v6_retake_assets/director/moon01/pairs/0222.png) ／ [F233](../../assets/v6_retake_assets/director/moon01/pairs/0233.png) ／ [F244](../../assets/v6_retake_assets/director/moon01/pairs/0244.png) ／ [F255](../../assets/v6_retake_assets/director/moon01/pairs/0255.png) ／ [F260](../../assets/v6_retake_assets/director/moon01/pairs/0260.png) ／ [F264](../../assets/v6_retake_assets/director/moon01/pairs/0264.png) ／ [F270](../../assets/v6_retake_assets/director/moon01/pairs/0270.png) ／ [F277](../../assets/v6_retake_assets/director/moon01/pairs/0277.png) ／ [測定記録](../../assets/v6_retake_assets/director/moon01/compare.json)

[独立審査](moon01.md)　画面端まで雲を抜き、引きの途中の減速を消す。

## I24b　雲が画面から出るまで流す　FAIL

引きの速度を一本につなぎ、谷の雲が見える間に消えないようにした。

nanolize　lensfilm.compare。被写体ごとに光学的な進行と時間曲線を分けて検査。

[F97](../../assets/v6_retake_assets/director/moon02/pairs/0097.png) ／ [F103](../../assets/v6_retake_assets/director/moon02/pairs/0103.png) ／ [F106](../../assets/v6_retake_assets/director/moon02/pairs/0106.png) ／ [F109](../../assets/v6_retake_assets/director/moon02/pairs/0109.png) ／ [F113](../../assets/v6_retake_assets/director/moon02/pairs/0113.png) ／ [F117](../../assets/v6_retake_assets/director/moon02/pairs/0117.png) ／ [F121](../../assets/v6_retake_assets/director/moon02/pairs/0121.png) ／ [F124](../../assets/v6_retake_assets/director/moon02/pairs/0124.png) ／ [F131](../../assets/v6_retake_assets/director/moon02/pairs/0131.png) ／ [F141](../../assets/v6_retake_assets/director/moon02/pairs/0141.png) ／ [F147](../../assets/v6_retake_assets/director/moon02/pairs/0147.png) ／ [F153](../../assets/v6_retake_assets/director/moon02/pairs/0153.png) ／ [F160](../../assets/v6_retake_assets/director/moon02/pairs/0160.png) ／ [F169](../../assets/v6_retake_assets/director/moon02/pairs/0169.png) ／ [F177](../../assets/v6_retake_assets/director/moon02/pairs/0177.png) ／ [F186](../../assets/v6_retake_assets/director/moon02/pairs/0186.png) ／ [F195](../../assets/v6_retake_assets/director/moon02/pairs/0195.png) ／ [F202](../../assets/v6_retake_assets/director/moon02/pairs/0202.png) ／ [F210](../../assets/v6_retake_assets/director/moon02/pairs/0210.png) ／ [F222](../../assets/v6_retake_assets/director/moon02/pairs/0222.png) ／ [F233](../../assets/v6_retake_assets/director/moon02/pairs/0233.png) ／ [F244](../../assets/v6_retake_assets/director/moon02/pairs/0244.png) ／ [F255](../../assets/v6_retake_assets/director/moon02/pairs/0255.png) ／ [F260](../../assets/v6_retake_assets/director/moon02/pairs/0260.png) ／ [F264](../../assets/v6_retake_assets/director/moon02/pairs/0264.png) ／ [F270](../../assets/v6_retake_assets/director/moon02/pairs/0270.png) ／ [F277](../../assets/v6_retake_assets/director/moon02/pairs/0277.png) ／ [測定記録](../../assets/v6_retake_assets/director/moon02/compare.json)

[独立審査](moon02.md)　谷と海に同じ鉤形の雲が現れる。雲の形自体を作り直す。

## I24c　谷側の雲の形を組み直す　FAIL

谷のために別の雲を作り、同じ形が左下と左上に出る問題を解消した。

nanolize　lensfilm.compare と、体積内の散乱光・光学厚・背景の分離。

[F32](../../assets/v6_retake_assets/director/moon03/pairs/0032.png) ／ [F44](../../assets/v6_retake_assets/director/moon03/pairs/0044.png) ／ [F53](../../assets/v6_retake_assets/director/moon03/pairs/0053.png) ／ [F69](../../assets/v6_retake_assets/director/moon03/pairs/0069.png) ／ [F74](../../assets/v6_retake_assets/director/moon03/pairs/0074.png) ／ [F83](../../assets/v6_retake_assets/director/moon03/pairs/0083.png) ／ [F91](../../assets/v6_retake_assets/director/moon03/pairs/0091.png) ／ [F97](../../assets/v6_retake_assets/director/moon03/pairs/0097.png) ／ [F103](../../assets/v6_retake_assets/director/moon03/pairs/0103.png) ／ [F106](../../assets/v6_retake_assets/director/moon03/pairs/0106.png) ／ [F109](../../assets/v6_retake_assets/director/moon03/pairs/0109.png) ／ [F113](../../assets/v6_retake_assets/director/moon03/pairs/0113.png) ／ [F117](../../assets/v6_retake_assets/director/moon03/pairs/0117.png) ／ [F121](../../assets/v6_retake_assets/director/moon03/pairs/0121.png) ／ [F124](../../assets/v6_retake_assets/director/moon03/pairs/0124.png) ／ [F131](../../assets/v6_retake_assets/director/moon03/pairs/0131.png) ／ [F141](../../assets/v6_retake_assets/director/moon03/pairs/0141.png) ／ [F147](../../assets/v6_retake_assets/director/moon03/pairs/0147.png) ／ [F153](../../assets/v6_retake_assets/director/moon03/pairs/0153.png) ／ [F160](../../assets/v6_retake_assets/director/moon03/pairs/0160.png) ／ [F169](../../assets/v6_retake_assets/director/moon03/pairs/0169.png) ／ [F177](../../assets/v6_retake_assets/director/moon03/pairs/0177.png) ／ [F186](../../assets/v6_retake_assets/director/moon03/pairs/0186.png) ／ [F195](../../assets/v6_retake_assets/director/moon03/pairs/0195.png) ／ [F202](../../assets/v6_retake_assets/director/moon03/pairs/0202.png) ／ [F210](../../assets/v6_retake_assets/director/moon03/pairs/0210.png) ／ [F222](../../assets/v6_retake_assets/director/moon03/pairs/0222.png) ／ [F233](../../assets/v6_retake_assets/director/moon03/pairs/0233.png) ／ [F244](../../assets/v6_retake_assets/director/moon03/pairs/0244.png) ／ [F255](../../assets/v6_retake_assets/director/moon03/pairs/0255.png) ／ [F260](../../assets/v6_retake_assets/director/moon03/pairs/0260.png) ／ [F264](../../assets/v6_retake_assets/director/moon03/pairs/0264.png) ／ [F270](../../assets/v6_retake_assets/director/moon03/pairs/0270.png) ／ [F277](../../assets/v6_retake_assets/director/moon03/pairs/0277.png) ／ [測定記録](../../assets/v6_retake_assets/director/moon03/compare.json)

[独立審査](moon03.md)　雲の隙間で背景に水平の明るい帯が現れる。画像から空の明るさを推定する工程を見直す。

## I24d　薄暮の空を高度と時刻から求める　PASS

月の仰角は42秒以降7.595～7.604度に収まった。雲の隙間の横帯が消え、海面の画素は初回原板と同一。

nanolize　lensfilm.compare。夕方の色を計算してから、光学厚を使って谷と海の雲を別々に合成。

[F32](../../assets/v6_retake_assets/director/moon04/pairs/0032.png) ／ [F44](../../assets/v6_retake_assets/director/moon04/pairs/0044.png) ／ [F53](../../assets/v6_retake_assets/director/moon04/pairs/0053.png) ／ [F69](../../assets/v6_retake_assets/director/moon04/pairs/0069.png) ／ [F74](../../assets/v6_retake_assets/director/moon04/pairs/0074.png) ／ [F83](../../assets/v6_retake_assets/director/moon04/pairs/0083.png) ／ [F91](../../assets/v6_retake_assets/director/moon04/pairs/0091.png) ／ [F97](../../assets/v6_retake_assets/director/moon04/pairs/0097.png) ／ [F103](../../assets/v6_retake_assets/director/moon04/pairs/0103.png) ／ [F106](../../assets/v6_retake_assets/director/moon04/pairs/0106.png) ／ [F109](../../assets/v6_retake_assets/director/moon04/pairs/0109.png) ／ [F113](../../assets/v6_retake_assets/director/moon04/pairs/0113.png) ／ [F117](../../assets/v6_retake_assets/director/moon04/pairs/0117.png) ／ [F121](../../assets/v6_retake_assets/director/moon04/pairs/0121.png) ／ [F124](../../assets/v6_retake_assets/director/moon04/pairs/0124.png) ／ [F131](../../assets/v6_retake_assets/director/moon04/pairs/0131.png) ／ [F141](../../assets/v6_retake_assets/director/moon04/pairs/0141.png) ／ [F147](../../assets/v6_retake_assets/director/moon04/pairs/0147.png) ／ [F153](../../assets/v6_retake_assets/director/moon04/pairs/0153.png) ／ [F160](../../assets/v6_retake_assets/director/moon04/pairs/0160.png) ／ [F169](../../assets/v6_retake_assets/director/moon04/pairs/0169.png) ／ [F177](../../assets/v6_retake_assets/director/moon04/pairs/0177.png) ／ [F186](../../assets/v6_retake_assets/director/moon04/pairs/0186.png) ／ [F195](../../assets/v6_retake_assets/director/moon04/pairs/0195.png) ／ [F202](../../assets/v6_retake_assets/director/moon04/pairs/0202.png) ／ [F210](../../assets/v6_retake_assets/director/moon04/pairs/0210.png) ／ [F222](../../assets/v6_retake_assets/director/moon04/pairs/0222.png) ／ [F233](../../assets/v6_retake_assets/director/moon04/pairs/0233.png) ／ [F244](../../assets/v6_retake_assets/director/moon04/pairs/0244.png) ／ [F255](../../assets/v6_retake_assets/director/moon04/pairs/0255.png) ／ [F260](../../assets/v6_retake_assets/director/moon04/pairs/0260.png) ／ [F264](../../assets/v6_retake_assets/director/moon04/pairs/0264.png) ／ [F270](../../assets/v6_retake_assets/director/moon04/pairs/0270.png) ／ [F277](../../assets/v6_retake_assets/director/moon04/pairs/0277.png) ／ [測定記録](../../assets/v6_retake_assets/director/moon04/compare.json)

[独立審査](moon04.md)　海面から窓への引きを含む連番で審査。通しでも星に対する位置と露出を確認する。

## I25　鉛筆でF-1の引き出し線を仕上げる　FAIL

S-ICの底面図とF-1の文字の間に158.2mmの線が延びるようにした。筆圧と定規の動きを変えず、F328から完成した線が読める。

nanolize　lensfilm.compare。鉛筆と紙の座標に注記を配置し、定規と指の遮蔽を実寸で照合。

[F120](../../assets/v6_retake_assets/director/drawing01/pairs/0120.png) ／ [F230](../../assets/v6_retake_assets/director/drawing01/pairs/0230.png) ／ [F270](../../assets/v6_retake_assets/director/drawing01/pairs/0270.png) ／ [F290](../../assets/v6_retake_assets/director/drawing01/pairs/0290.png) ／ [F307](../../assets/v6_retake_assets/director/drawing01/pairs/0307.png) ／ [F315](../../assets/v6_retake_assets/director/drawing01/pairs/0315.png) ／ [F325](../../assets/v6_retake_assets/director/drawing01/pairs/0325.png) ／ [F330](../../assets/v6_retake_assets/director/drawing01/pairs/0330.png) ／ [F350](../../assets/v6_retake_assets/director/drawing01/pairs/0350.png) ／ [F370](../../assets/v6_retake_assets/director/drawing01/pairs/0370.png) ／ [F400](../../assets/v6_retake_assets/director/drawing01/pairs/0400.png) ／ [F423](../../assets/v6_retake_assets/director/drawing01/pairs/0423.png) ／ [F424](../../assets/v6_retake_assets/director/drawing01/pairs/0424.png) ／ [F452](../../assets/v6_retake_assets/director/drawing01/pairs/0452.png) ／ [測定記録](../../assets/v6_retake_assets/director/drawing01/compare.json)

[独立審査](drawing01.md)　F400～424で矢じりがベルと外枠の重なりを指す。外枠と離れたベルの輪郭を選び直し、矢印が読めるか再検査する。

## I25b　引き出し線の矢じりをエンジンの縁へ　PASS

底面図の右上ベルの輪郭を指す矢じりへ差し替えた。F400・423・424で外枠との間に紙色が残り、480pでも注記との対応が読める。

nanolize　lensfilm.compare。手と鉛筆の遮蔽と、矢じりから外周二重線までの位置を投影。

[図面の検査 F290](../../assets/v6_retake_assets/director/drawing02/pairs/0290.png) ／ [図面の検査 F307](../../assets/v6_retake_assets/director/drawing02/pairs/0307.png) ／ [図面の検査 F330](../../assets/v6_retake_assets/director/drawing02/pairs/0330.png) ／ [図面の検査 F350](../../assets/v6_retake_assets/director/drawing02/pairs/0350.png) ／ [図面の検査 F370](../../assets/v6_retake_assets/director/drawing02/pairs/0370.png) ／ [図面の検査 F400](../../assets/v6_retake_assets/director/drawing02/pairs/0400.png) ／ [図面の検査 F423](../../assets/v6_retake_assets/director/drawing02/pairs/0423.png) ／ [図面の検査 F424](../../assets/v6_retake_assets/director/drawing02/pairs/0424.png) ／ [図面の検査 F452](../../assets/v6_retake_assets/director/drawing02/pairs/0452.png) ／ [測定記録](../../assets/v6_retake_assets/director/drawing02/compare.json)

[独立審査](drawing02.md)　手の仕上げを反映した通しで、定規が一時的に線を隠すF358〜363とその直後を検査。

## I26　旋回中に点火し、離床までの光が機体へ戻る　FAIL

点火から離床まで6.70秒から4.20秒に。上昇13点は元の上昇カメラと一致。

nanolize　lensfilm.compare と craft。点火時計と旋回を分け、実寸の油圧配管を8Kで組み、濡れ床と遮熱板を再照明。

[F195](../../assets/v6_retake_assets/director/launch01/pairs/0195.png) ／ [F206](../../assets/v6_retake_assets/director/launch01/pairs/0206.png) ／ [F219](../../assets/v6_retake_assets/director/launch01/pairs/0219.png) ／ [F223](../../assets/v6_retake_assets/director/launch01/pairs/0223.png) ／ [F229](../../assets/v6_retake_assets/director/launch01/pairs/0229.png) ／ [F238](../../assets/v6_retake_assets/director/launch01/pairs/0238.png) ／ [F246](../../assets/v6_retake_assets/director/launch01/pairs/0246.png) ／ [F255](../../assets/v6_retake_assets/director/launch01/pairs/0255.png) ／ [F265](../../assets/v6_retake_assets/director/launch01/pairs/0265.png) ／ [F276](../../assets/v6_retake_assets/director/launch01/pairs/0276.png) ／ [F288](../../assets/v6_retake_assets/director/launch01/pairs/0288.png) ／ [F309](../../assets/v6_retake_assets/director/launch01/pairs/0309.png) ／ [F325](../../assets/v6_retake_assets/director/launch01/pairs/0325.png) ／ [F345](../../assets/v6_retake_assets/director/launch01/pairs/0345.png) ／ [F364](../../assets/v6_retake_assets/director/launch01/pairs/0364.png) ／ [F381](../../assets/v6_retake_assets/director/launch01/pairs/0381.png) ／ [F400](../../assets/v6_retake_assets/director/launch01/pairs/0400.png) ／ [F419](../../assets/v6_retake_assets/director/launch01/pairs/0419.png) ／ [F442](../../assets/v6_retake_assets/director/launch01/pairs/0442.png) ／ [F460](../../assets/v6_retake_assets/director/launch01/pairs/0460.png) ／ [F481](../../assets/v6_retake_assets/director/launch01/pairs/0481.png) ／ [F503](../../assets/v6_retake_assets/director/launch01/pairs/0503.png) ／ [F527](../../assets/v6_retake_assets/director/launch01/pairs/0527.png) ／ [F565](../../assets/v6_retake_assets/director/launch01/pairs/0565.png) ／ [F595](../../assets/v6_retake_assets/director/launch01/pairs/0595.png) ／ [測定記録](../../assets/v6_retake_assets/director/launch01/compare.json)

[独立審査](launch01.md)　点火の最初のコマで橙の光が二か所に先行。噴射口の外壁や塔の継ぎ板、真鍮配管にも反射の差が必要。

## I26b　点火前の光漏れを止め、管とベルを照らし分ける　FAIL

物理F219で点火に先行する橙の光斑が消えた。ベルの継ぎ目と右脚の配管は分離し、機体とカメラの動きは時計に一致。

nanolize　lensfilm.compare。点火時刻ごとの流量に露光を合わせて、鋼板と8K配管に照り返しを与えた。

[F195](../../assets/v6_retake_assets/director/launch02/pairs/0195.png) ／ [F206](../../assets/v6_retake_assets/director/launch02/pairs/0206.png) ／ [F218](../../assets/v6_retake_assets/director/launch02/pairs/0218.png) ／ [F219](../../assets/v6_retake_assets/director/launch02/pairs/0219.png) ／ [F223](../../assets/v6_retake_assets/director/launch02/pairs/0223.png) ／ [F229](../../assets/v6_retake_assets/director/launch02/pairs/0229.png) ／ [F238](../../assets/v6_retake_assets/director/launch02/pairs/0238.png) ／ [F246](../../assets/v6_retake_assets/director/launch02/pairs/0246.png) ／ [F255](../../assets/v6_retake_assets/director/launch02/pairs/0255.png) ／ [F265](../../assets/v6_retake_assets/director/launch02/pairs/0265.png) ／ [F276](../../assets/v6_retake_assets/director/launch02/pairs/0276.png) ／ [F288](../../assets/v6_retake_assets/director/launch02/pairs/0288.png) ／ [F295](../../assets/v6_retake_assets/director/launch02/pairs/0295.png) ／ [F309](../../assets/v6_retake_assets/director/launch02/pairs/0309.png) ／ [F325](../../assets/v6_retake_assets/director/launch02/pairs/0325.png) ／ [F345](../../assets/v6_retake_assets/director/launch02/pairs/0345.png) ／ [F364](../../assets/v6_retake_assets/director/launch02/pairs/0364.png) ／ [F381](../../assets/v6_retake_assets/director/launch02/pairs/0381.png) ／ [F400](../../assets/v6_retake_assets/director/launch02/pairs/0400.png) ／ [F419](../../assets/v6_retake_assets/director/launch02/pairs/0419.png) ／ [F442](../../assets/v6_retake_assets/director/launch02/pairs/0442.png) ／ [F460](../../assets/v6_retake_assets/director/launch02/pairs/0460.png) ／ [F481](../../assets/v6_retake_assets/director/launch02/pairs/0481.png) ／ [F503](../../assets/v6_retake_assets/director/launch02/pairs/0503.png) ／ [F527](../../assets/v6_retake_assets/director/launch02/pairs/0527.png) ／ [F565](../../assets/v6_retake_assets/director/launch02/pairs/0565.png) ／ [F595](../../assets/v6_retake_assets/director/launch02/pairs/0595.png) ／ [F626](../../assets/v6_retake_assets/director/launch02/pairs/0626.png) ／ [測定記録](../../assets/v6_retake_assets/director/launch02/compare.json)

[独立審査](launch02.md)　左の水束が白い紐状、赤い段差部のボルトが平らな点に見える。水を分裂させ、留め具の頭と座に奥行きを付ける。

## I26c　発射塔の座金に厚みを付け、手前の水束を砕く　PASS

旋回中に点火し、左の水束の奥に配管が透けた。物理F381〜442の赤い鋼材でボルトの頭と座金の影が分かれた。

nanolize　lensfilm.compare。塔の赤い継ぎ板に座金と六角頭を12組造形し、細く見える水の飛沫と奥の配管を原寸で比較した。

[座金と手前の水 F195](../../assets/v6_retake_assets/director/launch03/pairs/0195.png) ／ [座金と手前の水 F206](../../assets/v6_retake_assets/director/launch03/pairs/0206.png) ／ [座金と手前の水 F218](../../assets/v6_retake_assets/director/launch03/pairs/0218.png) ／ [座金と手前の水 F219](../../assets/v6_retake_assets/director/launch03/pairs/0219.png) ／ [座金と手前の水 F223](../../assets/v6_retake_assets/director/launch03/pairs/0223.png) ／ [座金と手前の水 F229](../../assets/v6_retake_assets/director/launch03/pairs/0229.png) ／ [座金と手前の水 F238](../../assets/v6_retake_assets/director/launch03/pairs/0238.png) ／ [座金と手前の水 F246](../../assets/v6_retake_assets/director/launch03/pairs/0246.png) ／ [座金と手前の水 F255](../../assets/v6_retake_assets/director/launch03/pairs/0255.png) ／ [座金と手前の水 F265](../../assets/v6_retake_assets/director/launch03/pairs/0265.png) ／ [座金と手前の水 F276](../../assets/v6_retake_assets/director/launch03/pairs/0276.png) ／ [座金と手前の水 F288](../../assets/v6_retake_assets/director/launch03/pairs/0288.png) ／ [座金と手前の水 F295](../../assets/v6_retake_assets/director/launch03/pairs/0295.png) ／ [座金と手前の水 F309](../../assets/v6_retake_assets/director/launch03/pairs/0309.png) ／ [座金と手前の水 F325](../../assets/v6_retake_assets/director/launch03/pairs/0325.png) ／ [座金と手前の水 F345](../../assets/v6_retake_assets/director/launch03/pairs/0345.png) ／ [座金と手前の水 F364](../../assets/v6_retake_assets/director/launch03/pairs/0364.png) ／ [座金と手前の水 F381](../../assets/v6_retake_assets/director/launch03/pairs/0381.png) ／ [座金と手前の水 F400](../../assets/v6_retake_assets/director/launch03/pairs/0400.png) ／ [座金と手前の水 F419](../../assets/v6_retake_assets/director/launch03/pairs/0419.png) ／ [座金と手前の水 F442](../../assets/v6_retake_assets/director/launch03/pairs/0442.png) ／ [座金と手前の水 F460](../../assets/v6_retake_assets/director/launch03/pairs/0460.png) ／ [座金と手前の水 F481](../../assets/v6_retake_assets/director/launch03/pairs/0481.png) ／ [座金と手前の水 F503](../../assets/v6_retake_assets/director/launch03/pairs/0503.png) ／ [座金と手前の水 F527](../../assets/v6_retake_assets/director/launch03/pairs/0527.png) ／ [座金と手前の水 F565](../../assets/v6_retake_assets/director/launch03/pairs/0565.png) ／ [座金と手前の水 F595](../../assets/v6_retake_assets/director/launch03/pairs/0595.png) ／ [座金と手前の水 F626](../../assets/v6_retake_assets/director/launch03/pairs/0626.png) ／ [全噴口の散水 F195](../../assets/v6_retake_assets/director/launch04/pairs/0195.png) ／ [全噴口の散水 F206](../../assets/v6_retake_assets/director/launch04/pairs/0206.png) ／ [全噴口の散水 F218](../../assets/v6_retake_assets/director/launch04/pairs/0218.png) ／ [全噴口の散水 F219](../../assets/v6_retake_assets/director/launch04/pairs/0219.png) ／ [全噴口の散水 F223](../../assets/v6_retake_assets/director/launch04/pairs/0223.png) ／ [全噴口の散水 F229](../../assets/v6_retake_assets/director/launch04/pairs/0229.png) ／ [全噴口の散水 F238](../../assets/v6_retake_assets/director/launch04/pairs/0238.png) ／ [全噴口の散水 F246](../../assets/v6_retake_assets/director/launch04/pairs/0246.png) ／ [全噴口の散水 F255](../../assets/v6_retake_assets/director/launch04/pairs/0255.png) ／ [全噴口の散水 F265](../../assets/v6_retake_assets/director/launch04/pairs/0265.png) ／ [全噴口の散水 F276](../../assets/v6_retake_assets/director/launch04/pairs/0276.png) ／ [全噴口の散水 F288](../../assets/v6_retake_assets/director/launch04/pairs/0288.png) ／ [全噴口の散水 F295](../../assets/v6_retake_assets/director/launch04/pairs/0295.png) ／ [全噴口の散水 F309](../../assets/v6_retake_assets/director/launch04/pairs/0309.png) ／ [全噴口の散水 F325](../../assets/v6_retake_assets/director/launch04/pairs/0325.png) ／ [全噴口の散水 F345](../../assets/v6_retake_assets/director/launch04/pairs/0345.png) ／ [全噴口の散水 F364](../../assets/v6_retake_assets/director/launch04/pairs/0364.png) ／ [全噴口の散水 F381](../../assets/v6_retake_assets/director/launch04/pairs/0381.png) ／ [全噴口の散水 F400](../../assets/v6_retake_assets/director/launch04/pairs/0400.png) ／ [全噴口の散水 F419](../../assets/v6_retake_assets/director/launch04/pairs/0419.png) ／ [全噴口の散水 F442](../../assets/v6_retake_assets/director/launch04/pairs/0442.png) ／ [全噴口の散水 F460](../../assets/v6_retake_assets/director/launch04/pairs/0460.png) ／ [全噴口の散水 F481](../../assets/v6_retake_assets/director/launch04/pairs/0481.png) ／ [全噴口の散水 F503](../../assets/v6_retake_assets/director/launch04/pairs/0503.png) ／ [全噴口の散水 F527](../../assets/v6_retake_assets/director/launch04/pairs/0527.png) ／ [全噴口の散水 F565](../../assets/v6_retake_assets/director/launch04/pairs/0565.png) ／ [全噴口の散水 F595](../../assets/v6_retake_assets/director/launch04/pairs/0595.png) ／ [全噴口の散水 F626](../../assets/v6_retake_assets/director/launch04/pairs/0626.png) ／ [旋回と水の全長 F195](../../assets/v6_retake_assets/director/launch05/pairs/0195.png) ／ [旋回と水の全長 F198](../../assets/v6_retake_assets/director/launch05/pairs/0198.png) ／ [旋回と水の全長 F206](../../assets/v6_retake_assets/director/launch05/pairs/0206.png) ／ [旋回と水の全長 F212](../../assets/v6_retake_assets/director/launch05/pairs/0212.png) ／ [旋回と水の全長 F216](../../assets/v6_retake_assets/director/launch05/pairs/0216.png) ／ [旋回と水の全長 F219](../../assets/v6_retake_assets/director/launch05/pairs/0219.png) ／ [旋回と水の全長 F221](../../assets/v6_retake_assets/director/launch05/pairs/0221.png) ／ [旋回と水の全長 F223](../../assets/v6_retake_assets/director/launch05/pairs/0223.png) ／ [旋回と水の全長 F225](../../assets/v6_retake_assets/director/launch05/pairs/0225.png) ／ [旋回と水の全長 F229](../../assets/v6_retake_assets/director/launch05/pairs/0229.png) ／ [旋回と水の全長 F232](../../assets/v6_retake_assets/director/launch05/pairs/0232.png) ／ [旋回と水の全長 F238](../../assets/v6_retake_assets/director/launch05/pairs/0238.png) ／ [旋回と水の全長 F246](../../assets/v6_retake_assets/director/launch05/pairs/0246.png) ／ [旋回と水の全長 F252](../../assets/v6_retake_assets/director/launch05/pairs/0252.png) ／ [旋回と水の全長 F255](../../assets/v6_retake_assets/director/launch05/pairs/0255.png) ／ [旋回と水の全長 F265](../../assets/v6_retake_assets/director/launch05/pairs/0265.png) ／ [旋回と水の全長 F276](../../assets/v6_retake_assets/director/launch05/pairs/0276.png) ／ [旋回と水の全長 F288](../../assets/v6_retake_assets/director/launch05/pairs/0288.png) ／ [旋回と水の全長 F297](../../assets/v6_retake_assets/director/launch05/pairs/0297.png) ／ [旋回と水の全長 F309](../../assets/v6_retake_assets/director/launch05/pairs/0309.png) ／ [旋回と水の全長 F325](../../assets/v6_retake_assets/director/launch05/pairs/0325.png) ／ [旋回と水の全長 F336](../../assets/v6_retake_assets/director/launch05/pairs/0336.png) ／ [旋回と水の全長 F342](../../assets/v6_retake_assets/director/launch05/pairs/0342.png) ／ [旋回と水の全長 F345](../../assets/v6_retake_assets/director/launch05/pairs/0345.png) ／ [旋回と水の全長 F347](../../assets/v6_retake_assets/director/launch05/pairs/0347.png) ／ [旋回と水の全長 F354](../../assets/v6_retake_assets/director/launch05/pairs/0354.png) ／ [旋回と水の全長 F360](../../assets/v6_retake_assets/director/launch05/pairs/0360.png) ／ [旋回と水の全長 F364](../../assets/v6_retake_assets/director/launch05/pairs/0364.png) ／ [旋回と水の全長 F369](../../assets/v6_retake_assets/director/launch05/pairs/0369.png) ／ [旋回と水の全長 F381](../../assets/v6_retake_assets/director/launch05/pairs/0381.png) ／ [旋回と水の全長 F389](../../assets/v6_retake_assets/director/launch05/pairs/0389.png) ／ [旋回と水の全長 F400](../../assets/v6_retake_assets/director/launch05/pairs/0400.png) ／ [旋回と水の全長 F409](../../assets/v6_retake_assets/director/launch05/pairs/0409.png) ／ [旋回と水の全長 F419](../../assets/v6_retake_assets/director/launch05/pairs/0419.png) ／ [旋回と水の全長 F432](../../assets/v6_retake_assets/director/launch05/pairs/0432.png) ／ [旋回と水の全長 F442](../../assets/v6_retake_assets/director/launch05/pairs/0442.png) ／ [旋回と水の全長 F450](../../assets/v6_retake_assets/director/launch05/pairs/0450.png) ／ [旋回と水の全長 F460](../../assets/v6_retake_assets/director/launch05/pairs/0460.png) ／ [旋回と水の全長 F472](../../assets/v6_retake_assets/director/launch05/pairs/0472.png) ／ [旋回と水の全長 F481](../../assets/v6_retake_assets/director/launch05/pairs/0481.png) ／ [旋回と水の全長 F491](../../assets/v6_retake_assets/director/launch05/pairs/0491.png) ／ [旋回と水の全長 F503](../../assets/v6_retake_assets/director/launch05/pairs/0503.png) ／ [旋回と水の全長 F515](../../assets/v6_retake_assets/director/launch05/pairs/0515.png) ／ [旋回と水の全長 F527](../../assets/v6_retake_assets/director/launch05/pairs/0527.png) ／ [旋回と水の全長 F543](../../assets/v6_retake_assets/director/launch05/pairs/0543.png) ／ [旋回と水の全長 F565](../../assets/v6_retake_assets/director/launch05/pairs/0565.png) ／ [旋回と水の全長 F579](../../assets/v6_retake_assets/director/launch05/pairs/0579.png) ／ [旋回と水の全長 F595](../../assets/v6_retake_assets/director/launch05/pairs/0595.png) ／ [旋回と水の全長 F607](../../assets/v6_retake_assets/director/launch05/pairs/0607.png) ／ [旋回と水の全長 F612](../../assets/v6_retake_assets/director/launch05/pairs/0612.png) ／ [旋回と水の全長 F620](../../assets/v6_retake_assets/director/launch05/pairs/0620.png) ／ [旋回と水の全長 F626](../../assets/v6_retake_assets/director/launch05/pairs/0626.png) ／ [測定記録](../../assets/v6_retake_assets/director/launch03/compare.json)

[独立審査](launch03.md)　546コマの原板で旋回中に発光が1基、3基、5基へ増えた。右奥の水は支柱を隠し続けず、床に残る映り込みも読める。通し試写で音と速度を確認。

全噴口の散水　[測定記録](../../assets/v6_retake_assets/director/launch04/compare.json) ／ [独立確認](launch04.md)

旋回と水の全長　[測定記録](../../assets/v6_retake_assets/director/launch05/compare.json) ／ [独立確認](launch05.md)

## I27　台座に回り込む雲と上昇する五つの噴流　FAIL

左右の雲が膨らみ、離床の前から排炎路の照り返しが広がった。

nanolize　lensfilm.compare。328×165×123の気化雲を光路に沿って積分し、軌道別の火花と屈折を加えた。

[F223](../../assets/v6_retake_assets/director/plume01/pairs/0223.png) ／ [F229](../../assets/v6_retake_assets/director/plume01/pairs/0229.png) ／ [F238](../../assets/v6_retake_assets/director/plume01/pairs/0238.png) ／ [F246](../../assets/v6_retake_assets/director/plume01/pairs/0246.png) ／ [F255](../../assets/v6_retake_assets/director/plume01/pairs/0255.png) ／ [F265](../../assets/v6_retake_assets/director/plume01/pairs/0265.png) ／ [F276](../../assets/v6_retake_assets/director/plume01/pairs/0276.png) ／ [F288](../../assets/v6_retake_assets/director/plume01/pairs/0288.png) ／ [F309](../../assets/v6_retake_assets/director/plume01/pairs/0309.png) ／ [F325](../../assets/v6_retake_assets/director/plume01/pairs/0325.png) ／ [F345](../../assets/v6_retake_assets/director/plume01/pairs/0345.png) ／ [F364](../../assets/v6_retake_assets/director/plume01/pairs/0364.png) ／ [F381](../../assets/v6_retake_assets/director/plume01/pairs/0381.png) ／ [F400](../../assets/v6_retake_assets/director/plume01/pairs/0400.png) ／ [F419](../../assets/v6_retake_assets/director/plume01/pairs/0419.png) ／ [F442](../../assets/v6_retake_assets/director/plume01/pairs/0442.png) ／ [F460](../../assets/v6_retake_assets/director/plume01/pairs/0460.png) ／ [F481](../../assets/v6_retake_assets/director/plume01/pairs/0481.png) ／ [F503](../../assets/v6_retake_assets/director/plume01/pairs/0503.png) ／ [F527](../../assets/v6_retake_assets/director/plume01/pairs/0527.png) ／ [F565](../../assets/v6_retake_assets/director/plume01/pairs/0565.png) ／ [F595](../../assets/v6_retake_assets/director/plume01/pairs/0595.png) ／ [F639](../../assets/v6_retake_assets/director/plume01/pairs/0639.png) ／ [F679](../../assets/v6_retake_assets/director/plume01/pairs/0679.png) ／ [F695](../../assets/v6_retake_assets/director/plume01/pairs/0695.png) ／ [測定記録](../../assets/v6_retake_assets/director/plume01/compare.json)

[独立審査](plume01.md)　F265の白い穴、左側の水束の切断、F419のノズルの下の茶色い帯。原撮影の蒸気、水、追加の炎を同じ視線に統合する。

## I27b　蒸気の透過と火花の露光を噴流に同期　FAIL

噴口直下の暗部、床の白熱と反射、火花が読める。右側の大きな渦が上がり、床を這う煙が広がった。

nanolize　lensfilm.compare。機体とカメラの移動を露光内で補間し、手前の水滴、蒸気、鋼材を光線ごとに評価した。

[F223](../../assets/v6_retake_assets/director/plume02/pairs/0223.png) ／ [F229](../../assets/v6_retake_assets/director/plume02/pairs/0229.png) ／ [F238](../../assets/v6_retake_assets/director/plume02/pairs/0238.png) ／ [F246](../../assets/v6_retake_assets/director/plume02/pairs/0246.png) ／ [F255](../../assets/v6_retake_assets/director/plume02/pairs/0255.png) ／ [F265](../../assets/v6_retake_assets/director/plume02/pairs/0265.png) ／ [F276](../../assets/v6_retake_assets/director/plume02/pairs/0276.png) ／ [F288](../../assets/v6_retake_assets/director/plume02/pairs/0288.png) ／ [F295](../../assets/v6_retake_assets/director/plume02/pairs/0295.png) ／ [F309](../../assets/v6_retake_assets/director/plume02/pairs/0309.png) ／ [F325](../../assets/v6_retake_assets/director/plume02/pairs/0325.png) ／ [F345](../../assets/v6_retake_assets/director/plume02/pairs/0345.png) ／ [F364](../../assets/v6_retake_assets/director/plume02/pairs/0364.png) ／ [F381](../../assets/v6_retake_assets/director/plume02/pairs/0381.png) ／ [F400](../../assets/v6_retake_assets/director/plume02/pairs/0400.png) ／ [F419](../../assets/v6_retake_assets/director/plume02/pairs/0419.png) ／ [F442](../../assets/v6_retake_assets/director/plume02/pairs/0442.png) ／ [F460](../../assets/v6_retake_assets/director/plume02/pairs/0460.png) ／ [F481](../../assets/v6_retake_assets/director/plume02/pairs/0481.png) ／ [F503](../../assets/v6_retake_assets/director/plume02/pairs/0503.png) ／ [F527](../../assets/v6_retake_assets/director/plume02/pairs/0527.png) ／ [F565](../../assets/v6_retake_assets/director/plume02/pairs/0565.png) ／ [F595](../../assets/v6_retake_assets/director/plume02/pairs/0595.png) ／ [F626](../../assets/v6_retake_assets/director/plume02/pairs/0626.png) ／ [測定記録](../../assets/v6_retake_assets/director/plume02/compare.json)

[独立審査](plume02.md)　物理F481で炎が平行な縦筋になり、F527は白熱部の階調が不足。F265は手前の白い逆三角も再検査する。

## I27c　噴口ごとに炎を巻き込み、白熱に濃淡を戻す　FAIL

物理F481で縦60画素の輝度相関が0.72から0.57に低下。F527の中央下部でRGB全成分248以上の面積が41.3%から0%になった。

nanolize　lensfilm.compare。渦と燃料層を噴口別に移流し、溝の発光を床に沿わせて調整。明るい領域は線形光で比較した。

[F223](../../assets/v6_retake_assets/director/plume03/pairs/0223.png) ／ [F229](../../assets/v6_retake_assets/director/plume03/pairs/0229.png) ／ [F238](../../assets/v6_retake_assets/director/plume03/pairs/0238.png) ／ [F246](../../assets/v6_retake_assets/director/plume03/pairs/0246.png) ／ [F255](../../assets/v6_retake_assets/director/plume03/pairs/0255.png) ／ [F265](../../assets/v6_retake_assets/director/plume03/pairs/0265.png) ／ [F276](../../assets/v6_retake_assets/director/plume03/pairs/0276.png) ／ [F288](../../assets/v6_retake_assets/director/plume03/pairs/0288.png) ／ [F295](../../assets/v6_retake_assets/director/plume03/pairs/0295.png) ／ [F309](../../assets/v6_retake_assets/director/plume03/pairs/0309.png) ／ [F325](../../assets/v6_retake_assets/director/plume03/pairs/0325.png) ／ [F345](../../assets/v6_retake_assets/director/plume03/pairs/0345.png) ／ [F364](../../assets/v6_retake_assets/director/plume03/pairs/0364.png) ／ [F381](../../assets/v6_retake_assets/director/plume03/pairs/0381.png) ／ [F400](../../assets/v6_retake_assets/director/plume03/pairs/0400.png) ／ [F419](../../assets/v6_retake_assets/director/plume03/pairs/0419.png) ／ [F442](../../assets/v6_retake_assets/director/plume03/pairs/0442.png) ／ [F460](../../assets/v6_retake_assets/director/plume03/pairs/0460.png) ／ [F481](../../assets/v6_retake_assets/director/plume03/pairs/0481.png) ／ [F503](../../assets/v6_retake_assets/director/plume03/pairs/0503.png) ／ [F527](../../assets/v6_retake_assets/director/plume03/pairs/0527.png) ／ [F565](../../assets/v6_retake_assets/director/plume03/pairs/0565.png) ／ [F595](../../assets/v6_retake_assets/director/plume03/pairs/0595.png) ／ [F626](../../assets/v6_retake_assets/director/plume03/pairs/0626.png) ／ [測定記録](../../assets/v6_retake_assets/director/plume03/compare.json)

[独立審査](plume03.md)　F527で周囲より最大59階調暗い粒が生じ、F265右支柱には幅1画素の明線が残る。F442右の煙を含めて光線の積分を再検討する。

## I27d　蒸気と燃料の吸収を分け、火花に露光中の遮蔽を適用　FAIL

F527の暗点の最大差が59から6階調、F265支柱の3画素連なる縦の光が50から4階調。F442右の蒸気やF503・595の炎の暗点も減った。

nanolize　lensfilm.compare。光線の各区間で中点を取り、噴口直下と蒸気で刻みを変更。火花は11時点それぞれの支柱や蒸気を通った後で積算。

[F223](../../assets/v6_retake_assets/director/plume04/pairs/0223.png) ／ [F229](../../assets/v6_retake_assets/director/plume04/pairs/0229.png) ／ [F238](../../assets/v6_retake_assets/director/plume04/pairs/0238.png) ／ [F246](../../assets/v6_retake_assets/director/plume04/pairs/0246.png) ／ [F255](../../assets/v6_retake_assets/director/plume04/pairs/0255.png) ／ [F265](../../assets/v6_retake_assets/director/plume04/pairs/0265.png) ／ [F276](../../assets/v6_retake_assets/director/plume04/pairs/0276.png) ／ [F288](../../assets/v6_retake_assets/director/plume04/pairs/0288.png) ／ [F295](../../assets/v6_retake_assets/director/plume04/pairs/0295.png) ／ [F309](../../assets/v6_retake_assets/director/plume04/pairs/0309.png) ／ [F325](../../assets/v6_retake_assets/director/plume04/pairs/0325.png) ／ [F345](../../assets/v6_retake_assets/director/plume04/pairs/0345.png) ／ [F364](../../assets/v6_retake_assets/director/plume04/pairs/0364.png) ／ [F381](../../assets/v6_retake_assets/director/plume04/pairs/0381.png) ／ [F400](../../assets/v6_retake_assets/director/plume04/pairs/0400.png) ／ [F419](../../assets/v6_retake_assets/director/plume04/pairs/0419.png) ／ [F442](../../assets/v6_retake_assets/director/plume04/pairs/0442.png) ／ [F460](../../assets/v6_retake_assets/director/plume04/pairs/0460.png) ／ [F481](../../assets/v6_retake_assets/director/plume04/pairs/0481.png) ／ [F503](../../assets/v6_retake_assets/director/plume04/pairs/0503.png) ／ [F527](../../assets/v6_retake_assets/director/plume04/pairs/0527.png) ／ [F565](../../assets/v6_retake_assets/director/plume04/pairs/0565.png) ／ [F595](../../assets/v6_retake_assets/director/plume04/pairs/0595.png) ／ [F626](../../assets/v6_retake_assets/director/plume04/pairs/0626.png) ／ [測定記録](../../assets/v6_retake_assets/director/plume04/compare.json)

[独立審査](plume04.md)　塔の奥の蒸気が鉄骨で途切れる所に階段状の輪郭が出た。F442右支柱の明縁と共に、原画と噴煙のレンズの応答をそろえる。

## I27e　鉄骨で切れる煙と光を原板と同じ幅で積分する　FAIL

左塔の斜材に出た階段が消えた。F527で隣り合う3点の明度が24・153・19から67・72・61に変わり、F442右支柱の明縁も改善した。

nanolize　lensfilm.compare。深度の異なる面が接するところで、光源と背景の被覆率を細かく求め、散乱と透過を同じ幅で受けた。

[F223](../../assets/v6_retake_assets/director/plume05/pairs/0223.png) ／ [F229](../../assets/v6_retake_assets/director/plume05/pairs/0229.png) ／ [F238](../../assets/v6_retake_assets/director/plume05/pairs/0238.png) ／ [F246](../../assets/v6_retake_assets/director/plume05/pairs/0246.png) ／ [F255](../../assets/v6_retake_assets/director/plume05/pairs/0255.png) ／ [F265](../../assets/v6_retake_assets/director/plume05/pairs/0265.png) ／ [F276](../../assets/v6_retake_assets/director/plume05/pairs/0276.png) ／ [F288](../../assets/v6_retake_assets/director/plume05/pairs/0288.png) ／ [F295](../../assets/v6_retake_assets/director/plume05/pairs/0295.png) ／ [F309](../../assets/v6_retake_assets/director/plume05/pairs/0309.png) ／ [F325](../../assets/v6_retake_assets/director/plume05/pairs/0325.png) ／ [F345](../../assets/v6_retake_assets/director/plume05/pairs/0345.png) ／ [F364](../../assets/v6_retake_assets/director/plume05/pairs/0364.png) ／ [F381](../../assets/v6_retake_assets/director/plume05/pairs/0381.png) ／ [F400](../../assets/v6_retake_assets/director/plume05/pairs/0400.png) ／ [F419](../../assets/v6_retake_assets/director/plume05/pairs/0419.png) ／ [F442](../../assets/v6_retake_assets/director/plume05/pairs/0442.png) ／ [F460](../../assets/v6_retake_assets/director/plume05/pairs/0460.png) ／ [F481](../../assets/v6_retake_assets/director/plume05/pairs/0481.png) ／ [F503](../../assets/v6_retake_assets/director/plume05/pairs/0503.png) ／ [F527](../../assets/v6_retake_assets/director/plume05/pairs/0527.png) ／ [F565](../../assets/v6_retake_assets/director/plume05/pairs/0565.png) ／ [F595](../../assets/v6_retake_assets/director/plume05/pairs/0595.png) ／ [F626](../../assets/v6_retake_assets/director/plume05/pairs/0626.png) ／ [測定記録](../../assets/v6_retake_assets/director/plume05/compare.json)

[独立審査](plume05.md)　F381の右支持腕の先の下に、周辺より10階調超暗い粒が12画素残っている。露光ごとに透過と散乱を確認する。

## I27f　飛沫を奥行きごとに分けて蒸気の明るさを計算　PASS

右の支持腕下で周辺より10階調超暗い点は12画素から0。最大差18.94から6.71階調。鉄骨・散水・白熱の芯と炎の奥行きも保った。

nanolize　lensfilm.compare。手前20.6mの飛沫と奥27.6mの水束をそれぞれの距離と被覆率で積分し、水の手前と奥を通る光を分けた。

[右奥の散水と蒸気 F223](../../assets/v6_retake_assets/director/plume06/pairs/0223.png) ／ [右奥の散水と蒸気 F229](../../assets/v6_retake_assets/director/plume06/pairs/0229.png) ／ [右奥の散水と蒸気 F238](../../assets/v6_retake_assets/director/plume06/pairs/0238.png) ／ [右奥の散水と蒸気 F246](../../assets/v6_retake_assets/director/plume06/pairs/0246.png) ／ [右奥の散水と蒸気 F255](../../assets/v6_retake_assets/director/plume06/pairs/0255.png) ／ [右奥の散水と蒸気 F265](../../assets/v6_retake_assets/director/plume06/pairs/0265.png) ／ [右奥の散水と蒸気 F276](../../assets/v6_retake_assets/director/plume06/pairs/0276.png) ／ [右奥の散水と蒸気 F288](../../assets/v6_retake_assets/director/plume06/pairs/0288.png) ／ [右奥の散水と蒸気 F295](../../assets/v6_retake_assets/director/plume06/pairs/0295.png) ／ [右奥の散水と蒸気 F309](../../assets/v6_retake_assets/director/plume06/pairs/0309.png) ／ [右奥の散水と蒸気 F325](../../assets/v6_retake_assets/director/plume06/pairs/0325.png) ／ [右奥の散水と蒸気 F345](../../assets/v6_retake_assets/director/plume06/pairs/0345.png) ／ [右奥の散水と蒸気 F364](../../assets/v6_retake_assets/director/plume06/pairs/0364.png) ／ [右奥の散水と蒸気 F381](../../assets/v6_retake_assets/director/plume06/pairs/0381.png) ／ [右奥の散水と蒸気 F400](../../assets/v6_retake_assets/director/plume06/pairs/0400.png) ／ [右奥の散水と蒸気 F419](../../assets/v6_retake_assets/director/plume06/pairs/0419.png) ／ [右奥の散水と蒸気 F442](../../assets/v6_retake_assets/director/plume06/pairs/0442.png) ／ [右奥の散水と蒸気 F460](../../assets/v6_retake_assets/director/plume06/pairs/0460.png) ／ [右奥の散水と蒸気 F481](../../assets/v6_retake_assets/director/plume06/pairs/0481.png) ／ [右奥の散水と蒸気 F503](../../assets/v6_retake_assets/director/plume06/pairs/0503.png) ／ [右奥の散水と蒸気 F527](../../assets/v6_retake_assets/director/plume06/pairs/0527.png) ／ [右奥の散水と蒸気 F565](../../assets/v6_retake_assets/director/plume06/pairs/0565.png) ／ [右奥の散水と蒸気 F595](../../assets/v6_retake_assets/director/plume06/pairs/0595.png) ／ [右奥の散水と蒸気 F626](../../assets/v6_retake_assets/director/plume06/pairs/0626.png) ／ [点火から煙幕までの全長 F221](../../assets/v6_retake_assets/director/plume07/pairs/0221.png) ／ [点火から煙幕までの全長 F223](../../assets/v6_retake_assets/director/plume07/pairs/0223.png) ／ [点火から煙幕までの全長 F225](../../assets/v6_retake_assets/director/plume07/pairs/0225.png) ／ [点火から煙幕までの全長 F229](../../assets/v6_retake_assets/director/plume07/pairs/0229.png) ／ [点火から煙幕までの全長 F232](../../assets/v6_retake_assets/director/plume07/pairs/0232.png) ／ [点火から煙幕までの全長 F238](../../assets/v6_retake_assets/director/plume07/pairs/0238.png) ／ [点火から煙幕までの全長 F246](../../assets/v6_retake_assets/director/plume07/pairs/0246.png) ／ [点火から煙幕までの全長 F252](../../assets/v6_retake_assets/director/plume07/pairs/0252.png) ／ [点火から煙幕までの全長 F255](../../assets/v6_retake_assets/director/plume07/pairs/0255.png) ／ [点火から煙幕までの全長 F265](../../assets/v6_retake_assets/director/plume07/pairs/0265.png) ／ [点火から煙幕までの全長 F276](../../assets/v6_retake_assets/director/plume07/pairs/0276.png) ／ [点火から煙幕までの全長 F288](../../assets/v6_retake_assets/director/plume07/pairs/0288.png) ／ [点火から煙幕までの全長 F297](../../assets/v6_retake_assets/director/plume07/pairs/0297.png) ／ [点火から煙幕までの全長 F309](../../assets/v6_retake_assets/director/plume07/pairs/0309.png) ／ [点火から煙幕までの全長 F325](../../assets/v6_retake_assets/director/plume07/pairs/0325.png) ／ [点火から煙幕までの全長 F336](../../assets/v6_retake_assets/director/plume07/pairs/0336.png) ／ [点火から煙幕までの全長 F342](../../assets/v6_retake_assets/director/plume07/pairs/0342.png) ／ [点火から煙幕までの全長 F345](../../assets/v6_retake_assets/director/plume07/pairs/0345.png) ／ [点火から煙幕までの全長 F347](../../assets/v6_retake_assets/director/plume07/pairs/0347.png) ／ [点火から煙幕までの全長 F354](../../assets/v6_retake_assets/director/plume07/pairs/0354.png) ／ [点火から煙幕までの全長 F360](../../assets/v6_retake_assets/director/plume07/pairs/0360.png) ／ [点火から煙幕までの全長 F364](../../assets/v6_retake_assets/director/plume07/pairs/0364.png) ／ [点火から煙幕までの全長 F369](../../assets/v6_retake_assets/director/plume07/pairs/0369.png) ／ [点火から煙幕までの全長 F381](../../assets/v6_retake_assets/director/plume07/pairs/0381.png) ／ [点火から煙幕までの全長 F389](../../assets/v6_retake_assets/director/plume07/pairs/0389.png) ／ [点火から煙幕までの全長 F400](../../assets/v6_retake_assets/director/plume07/pairs/0400.png) ／ [点火から煙幕までの全長 F409](../../assets/v6_retake_assets/director/plume07/pairs/0409.png) ／ [点火から煙幕までの全長 F419](../../assets/v6_retake_assets/director/plume07/pairs/0419.png) ／ [点火から煙幕までの全長 F432](../../assets/v6_retake_assets/director/plume07/pairs/0432.png) ／ [点火から煙幕までの全長 F442](../../assets/v6_retake_assets/director/plume07/pairs/0442.png) ／ [点火から煙幕までの全長 F450](../../assets/v6_retake_assets/director/plume07/pairs/0450.png) ／ [点火から煙幕までの全長 F460](../../assets/v6_retake_assets/director/plume07/pairs/0460.png) ／ [点火から煙幕までの全長 F472](../../assets/v6_retake_assets/director/plume07/pairs/0472.png) ／ [点火から煙幕までの全長 F481](../../assets/v6_retake_assets/director/plume07/pairs/0481.png) ／ [点火から煙幕までの全長 F491](../../assets/v6_retake_assets/director/plume07/pairs/0491.png) ／ [点火から煙幕までの全長 F503](../../assets/v6_retake_assets/director/plume07/pairs/0503.png) ／ [点火から煙幕までの全長 F515](../../assets/v6_retake_assets/director/plume07/pairs/0515.png) ／ [点火から煙幕までの全長 F527](../../assets/v6_retake_assets/director/plume07/pairs/0527.png) ／ [点火から煙幕までの全長 F543](../../assets/v6_retake_assets/director/plume07/pairs/0543.png) ／ [点火から煙幕までの全長 F565](../../assets/v6_retake_assets/director/plume07/pairs/0565.png) ／ [点火から煙幕までの全長 F579](../../assets/v6_retake_assets/director/plume07/pairs/0579.png) ／ [点火から煙幕までの全長 F595](../../assets/v6_retake_assets/director/plume07/pairs/0595.png) ／ [点火から煙幕までの全長 F607](../../assets/v6_retake_assets/director/plume07/pairs/0607.png) ／ [点火から煙幕までの全長 F612](../../assets/v6_retake_assets/director/plume07/pairs/0612.png) ／ [点火から煙幕までの全長 F620](../../assets/v6_retake_assets/director/plume07/pairs/0620.png) ／ [点火から煙幕までの全長 F626](../../assets/v6_retake_assets/director/plume07/pairs/0626.png) ／ [点火から煙幕までの全長 F631](../../assets/v6_retake_assets/director/plume07/pairs/0631.png) ／ [点火から煙幕までの全長 F639](../../assets/v6_retake_assets/director/plume07/pairs/0639.png) ／ [点火から煙幕までの全長 F656](../../assets/v6_retake_assets/director/plume07/pairs/0656.png) ／ [点火から煙幕までの全長 F669](../../assets/v6_retake_assets/director/plume07/pairs/0669.png) ／ [点火から煙幕までの全長 F679](../../assets/v6_retake_assets/director/plume07/pairs/0679.png) ／ [点火から煙幕までの全長 F687](../../assets/v6_retake_assets/director/plume07/pairs/0687.png) ／ [点火から煙幕までの全長 F695](../../assets/v6_retake_assets/director/plume07/pairs/0695.png) ／ [点火から煙幕までの全長 F698](../../assets/v6_retake_assets/director/plume07/pairs/0698.png) ／ [点火から煙幕までの全長 F703](../../assets/v6_retake_assets/director/plume07/pairs/0703.png) ／ [点火から煙幕までの全長 F708](../../assets/v6_retake_assets/director/plume07/pairs/0708.png) ／ [点火から煙幕までの全長 F714](../../assets/v6_retake_assets/director/plume07/pairs/0714.png) ／ [点火から煙幕までの全長 F718](../../assets/v6_retake_assets/director/plume07/pairs/0718.png) ／ [点火から煙幕までの全長 F722](../../assets/v6_retake_assets/director/plume07/pairs/0722.png) ／ [点火から煙幕までの全長 F726](../../assets/v6_retake_assets/director/plume07/pairs/0726.png) ／ [点火から煙幕までの全長 F730](../../assets/v6_retake_assets/director/plume07/pairs/0730.png) ／ [点火から煙幕までの全長 F732](../../assets/v6_retake_assets/director/plume07/pairs/0732.png) ／ [点火から煙幕までの全長 F734](../../assets/v6_retake_assets/director/plume07/pairs/0734.png) ／ [点火から煙幕までの全長 F736](../../assets/v6_retake_assets/director/plume07/pairs/0736.png) ／ [点火から煙幕までの全長 F738](../../assets/v6_retake_assets/director/plume07/pairs/0738.png) ／ [測定記録](../../assets/v6_retake_assets/director/plume06/compare.json)

[独立審査](plume06.md)　上昇中の256区間すべてで噴流の筋は下向きに走り、煙に入った噴流は再び現れない。通し映像で月面への移行と減衰を確認。

点火から煙幕までの全長　[測定記録](../../assets/v6_retake_assets/director/plume07/compare.json) ／ [独立確認](plume07.md)

## I28　前景の煙の厚みに合わせた噴射光の遮蔽　FAIL

同じ蒸気の向こうにある機体と光源を厚みごとに減衰。噴流を画面全体で一括して隠す箇所は減った。

nanolize　lensfilm.compare。2層の実際の煙とカメラから画素別の直達光透過率を計算。

[F663](../../assets/v6_retake_assets/director/curtain01/pairs/0663.png) ／ [F669](../../assets/v6_retake_assets/director/curtain01/pairs/0669.png) ／ [F678](../../assets/v6_retake_assets/director/curtain01/pairs/0678.png) ／ [F683](../../assets/v6_retake_assets/director/curtain01/pairs/0683.png) ／ [F687](../../assets/v6_retake_assets/director/curtain01/pairs/0687.png) ／ [F688](../../assets/v6_retake_assets/director/curtain01/pairs/0688.png) ／ [F689](../../assets/v6_retake_assets/director/curtain01/pairs/0689.png) ／ [F690](../../assets/v6_retake_assets/director/curtain01/pairs/0690.png) ／ [F693](../../assets/v6_retake_assets/director/curtain01/pairs/0693.png) ／ [F696](../../assets/v6_retake_assets/director/curtain01/pairs/0696.png) ／ [F697](../../assets/v6_retake_assets/director/curtain01/pairs/0697.png) ／ [F698](../../assets/v6_retake_assets/director/curtain01/pairs/0698.png) ／ [F699](../../assets/v6_retake_assets/director/curtain01/pairs/0699.png) ／ [F700](../../assets/v6_retake_assets/director/curtain01/pairs/0700.png) ／ [F701](../../assets/v6_retake_assets/director/curtain01/pairs/0701.png) ／ [F702](../../assets/v6_retake_assets/director/curtain01/pairs/0702.png) ／ [F703](../../assets/v6_retake_assets/director/curtain01/pairs/0703.png) ／ [F704](../../assets/v6_retake_assets/director/curtain01/pairs/0704.png) ／ [F705](../../assets/v6_retake_assets/director/curtain01/pairs/0705.png) ／ [F706](../../assets/v6_retake_assets/director/curtain01/pairs/0706.png) ／ [F707](../../assets/v6_retake_assets/director/curtain01/pairs/0707.png) ／ [F708](../../assets/v6_retake_assets/director/curtain01/pairs/0708.png) ／ [F709](../../assets/v6_retake_assets/director/curtain01/pairs/0709.png) ／ [F710](../../assets/v6_retake_assets/director/curtain01/pairs/0710.png) ／ [F711](../../assets/v6_retake_assets/director/curtain01/pairs/0711.png) ／ [F712](../../assets/v6_retake_assets/director/curtain01/pairs/0712.png) ／ [F713](../../assets/v6_retake_assets/director/curtain01/pairs/0713.png) ／ [F714](../../assets/v6_retake_assets/director/curtain01/pairs/0714.png) ／ [F715](../../assets/v6_retake_assets/director/curtain01/pairs/0715.png) ／ [F716](../../assets/v6_retake_assets/director/curtain01/pairs/0716.png) ／ [F717](../../assets/v6_retake_assets/director/curtain01/pairs/0717.png) ／ [F718](../../assets/v6_retake_assets/director/curtain01/pairs/0718.png) ／ [F719](../../assets/v6_retake_assets/director/curtain01/pairs/0719.png) ／ [F720](../../assets/v6_retake_assets/director/curtain01/pairs/0720.png) ／ [F721](../../assets/v6_retake_assets/director/curtain01/pairs/0721.png) ／ [F722](../../assets/v6_retake_assets/director/curtain01/pairs/0722.png) ／ [F723](../../assets/v6_retake_assets/director/curtain01/pairs/0723.png) ／ [F724](../../assets/v6_retake_assets/director/curtain01/pairs/0724.png) ／ [F725](../../assets/v6_retake_assets/director/curtain01/pairs/0725.png) ／ [F726](../../assets/v6_retake_assets/director/curtain01/pairs/0726.png) ／ [F727](../../assets/v6_retake_assets/director/curtain01/pairs/0727.png) ／ [F728](../../assets/v6_retake_assets/director/curtain01/pairs/0728.png) ／ [F729](../../assets/v6_retake_assets/director/curtain01/pairs/0729.png) ／ [F730](../../assets/v6_retake_assets/director/curtain01/pairs/0730.png) ／ [測定記録](../../assets/v6_retake_assets/director/curtain01/compare.json)

[独立審査](curtain01.md)　F724〜728で煙が薄くなっても橙の点に戻る。手前の光源への距離と機体が消えるまでの光路を測り直す。

## I28b　煙の手前と奥の火の粉を分ける　PASS

F688の噴流の明暗差は標準偏差8.0から19.96へ。F728〜732で機体と噴流が一緒に消え、橙の点へ戻らない。

nanolize　lensfilm.compare。実カメラの前景透過をF740まで測り、白熱域の重複を減らした。

[F663](../../assets/v6_retake_assets/director/curtain02/pairs/0663.png) ／ [F669](../../assets/v6_retake_assets/director/curtain02/pairs/0669.png) ／ [F678](../../assets/v6_retake_assets/director/curtain02/pairs/0678.png) ／ [F683](../../assets/v6_retake_assets/director/curtain02/pairs/0683.png) ／ [F687](../../assets/v6_retake_assets/director/curtain02/pairs/0687.png) ／ [F688](../../assets/v6_retake_assets/director/curtain02/pairs/0688.png) ／ [F689](../../assets/v6_retake_assets/director/curtain02/pairs/0689.png) ／ [F690](../../assets/v6_retake_assets/director/curtain02/pairs/0690.png) ／ [F693](../../assets/v6_retake_assets/director/curtain02/pairs/0693.png) ／ [F696](../../assets/v6_retake_assets/director/curtain02/pairs/0696.png) ／ [F697](../../assets/v6_retake_assets/director/curtain02/pairs/0697.png) ／ [F698](../../assets/v6_retake_assets/director/curtain02/pairs/0698.png) ／ [F699](../../assets/v6_retake_assets/director/curtain02/pairs/0699.png) ／ [F700](../../assets/v6_retake_assets/director/curtain02/pairs/0700.png) ／ [F701](../../assets/v6_retake_assets/director/curtain02/pairs/0701.png) ／ [F702](../../assets/v6_retake_assets/director/curtain02/pairs/0702.png) ／ [F703](../../assets/v6_retake_assets/director/curtain02/pairs/0703.png) ／ [F704](../../assets/v6_retake_assets/director/curtain02/pairs/0704.png) ／ [F705](../../assets/v6_retake_assets/director/curtain02/pairs/0705.png) ／ [F706](../../assets/v6_retake_assets/director/curtain02/pairs/0706.png) ／ [F707](../../assets/v6_retake_assets/director/curtain02/pairs/0707.png) ／ [F708](../../assets/v6_retake_assets/director/curtain02/pairs/0708.png) ／ [F709](../../assets/v6_retake_assets/director/curtain02/pairs/0709.png) ／ [F710](../../assets/v6_retake_assets/director/curtain02/pairs/0710.png) ／ [F711](../../assets/v6_retake_assets/director/curtain02/pairs/0711.png) ／ [F712](../../assets/v6_retake_assets/director/curtain02/pairs/0712.png) ／ [F713](../../assets/v6_retake_assets/director/curtain02/pairs/0713.png) ／ [F714](../../assets/v6_retake_assets/director/curtain02/pairs/0714.png) ／ [F715](../../assets/v6_retake_assets/director/curtain02/pairs/0715.png) ／ [F716](../../assets/v6_retake_assets/director/curtain02/pairs/0716.png) ／ [F717](../../assets/v6_retake_assets/director/curtain02/pairs/0717.png) ／ [F718](../../assets/v6_retake_assets/director/curtain02/pairs/0718.png) ／ [F719](../../assets/v6_retake_assets/director/curtain02/pairs/0719.png) ／ [F720](../../assets/v6_retake_assets/director/curtain02/pairs/0720.png) ／ [F721](../../assets/v6_retake_assets/director/curtain02/pairs/0721.png) ／ [F722](../../assets/v6_retake_assets/director/curtain02/pairs/0722.png) ／ [F723](../../assets/v6_retake_assets/director/curtain02/pairs/0723.png) ／ [F724](../../assets/v6_retake_assets/director/curtain02/pairs/0724.png) ／ [F725](../../assets/v6_retake_assets/director/curtain02/pairs/0725.png) ／ [F726](../../assets/v6_retake_assets/director/curtain02/pairs/0726.png) ／ [F727](../../assets/v6_retake_assets/director/curtain02/pairs/0727.png) ／ [F728](../../assets/v6_retake_assets/director/curtain02/pairs/0728.png) ／ [F729](../../assets/v6_retake_assets/director/curtain02/pairs/0729.png) ／ [F730](../../assets/v6_retake_assets/director/curtain02/pairs/0730.png) ／ [F731](../../assets/v6_retake_assets/director/curtain02/pairs/0731.png) ／ [F732](../../assets/v6_retake_assets/director/curtain02/pairs/0732.png) ／ [F733](../../assets/v6_retake_assets/director/curtain02/pairs/0733.png) ／ [F734](../../assets/v6_retake_assets/director/curtain02/pairs/0734.png) ／ [F735](../../assets/v6_retake_assets/director/curtain02/pairs/0735.png) ／ [F736](../../assets/v6_retake_assets/director/curtain02/pairs/0736.png) ／ [F737](../../assets/v6_retake_assets/director/curtain02/pairs/0737.png) ／ [F738](../../assets/v6_retake_assets/director/curtain02/pairs/0738.png) ／ [F739](../../assets/v6_retake_assets/director/curtain02/pairs/0739.png) ／ [F740](../../assets/v6_retake_assets/director/curtain02/pairs/0740.png) ／ [測定記録](../../assets/v6_retake_assets/director/curtain02/compare.json)

[独立審査](curtain02.md)　下端から上がる点は別の火の粉。月面へ移る全尺と音、煙の中の粒立ちを通し試写で検査。

## I29　手と袖の表面、ランプの巻き縁と角膜　FAIL

袖の糸とランプの乳白内層を分け、3.6mmのガラスの透過と反射を調整した。接写6枚と本編13枚を確認。

nanolize　craft._noise と lensfilm.compare。皮膚と布で方向を分け、手首と肘の骨に凹凸を固定。

[F80](../../assets/v6_retake_assets/director/bench01/pairs/0080.png) ／ [F110](../../assets/v6_retake_assets/director/bench01/pairs/0110.png) ／ [F120](../../assets/v6_retake_assets/director/bench01/pairs/0120.png) ／ [F138](../../assets/v6_retake_assets/director/bench01/pairs/0138.png) ／ [F156](../../assets/v6_retake_assets/director/bench01/pairs/0156.png) ／ [F175](../../assets/v6_retake_assets/director/bench01/pairs/0175.png) ／ [F190](../../assets/v6_retake_assets/director/bench01/pairs/0190.png) ／ [F230](../../assets/v6_retake_assets/director/bench01/pairs/0230.png) ／ [F270](../../assets/v6_retake_assets/director/bench01/pairs/0270.png) ／ [F290](../../assets/v6_retake_assets/director/bench01/pairs/0290.png) ／ [F307](../../assets/v6_retake_assets/director/bench01/pairs/0307.png) ／ [F325](../../assets/v6_retake_assets/director/bench01/pairs/0325.png) ／ [F350](../../assets/v6_retake_assets/director/bench01/pairs/0350.png) ／ [測定記録](../../assets/v6_retake_assets/director/bench01/compare.json)

[独立審査](bench01.md)　前腕の縞と丸棒状の指が目立つ。眉と虹彩、頬の色むら、窓の白い反射を局所的に作り直す。

## I29b　右袖の織りと爪、内側に乳白ガラスを被せた緑の笠　FAIL

前腕のしまを抑え、袖口に折り返しを設けた。21組の比較と7枚の接写で作図時の爪と袖が分かれて見える。

nanolize　craft._noise と lensfilm.compare。手指に乗る節と腱、接地時の形を調整し、眉・角膜・虹彩とガラスで反射の出方を変えた。

[F80](../../assets/v6_retake_assets/director/bench02/pairs/0080.png) ／ [F110](../../assets/v6_retake_assets/director/bench02/pairs/0110.png) ／ [F120](../../assets/v6_retake_assets/director/bench02/pairs/0120.png) ／ [F138](../../assets/v6_retake_assets/director/bench02/pairs/0138.png) ／ [F156](../../assets/v6_retake_assets/director/bench02/pairs/0156.png) ／ [F175](../../assets/v6_retake_assets/director/bench02/pairs/0175.png) ／ [F190](../../assets/v6_retake_assets/director/bench02/pairs/0190.png) ／ [F230](../../assets/v6_retake_assets/director/bench02/pairs/0230.png) ／ [F267](../../assets/v6_retake_assets/director/bench02/pairs/0267.png) ／ [F270](../../assets/v6_retake_assets/director/bench02/pairs/0270.png) ／ [F290](../../assets/v6_retake_assets/director/bench02/pairs/0290.png) ／ [F307](../../assets/v6_retake_assets/director/bench02/pairs/0307.png) ／ [F325](../../assets/v6_retake_assets/director/bench02/pairs/0325.png) ／ [F330](../../assets/v6_retake_assets/director/bench02/pairs/0330.png) ／ [F350](../../assets/v6_retake_assets/director/bench02/pairs/0350.png) ／ [F360](../../assets/v6_retake_assets/director/bench02/pairs/0360.png) ／ [F370](../../assets/v6_retake_assets/director/bench02/pairs/0370.png) ／ [F400](../../assets/v6_retake_assets/director/bench02/pairs/0400.png) ／ [F423](../../assets/v6_retake_assets/director/bench02/pairs/0423.png) ／ [F424](../../assets/v6_retake_assets/director/bench02/pairs/0424.png) ／ [F452](../../assets/v6_retake_assets/director/bench02/pairs/0452.png) ／ [測定記録](../../assets/v6_retake_assets/director/bench02/compare.json)

[独立審査](bench02.md)　顎を支える甲と指の付け根が丸い。虹彩の黄褐色を抑え、角膜の小さな光を回復する。緑の下端に残る三角の反射は光源を調べる。

## I29c　指の稜と腱、原画の角膜反射を戻し棚の補助光を分離　FAIL

掌・袖・道具の交差を32枚で照合。目の反射が戻り、緑の笠の下縁の三角が消えた。

nanolize　craft._noise と lensfilm.compare。指腹の形を接触に合わせて変え、8K原画の瞳に残る照りを着色と分けた。

[F80](../../assets/v6_retake_assets/director/bench03/pairs/0080.png) ／ [F110](../../assets/v6_retake_assets/director/bench03/pairs/0110.png) ／ [F120](../../assets/v6_retake_assets/director/bench03/pairs/0120.png) ／ [F138](../../assets/v6_retake_assets/director/bench03/pairs/0138.png) ／ [F156](../../assets/v6_retake_assets/director/bench03/pairs/0156.png) ／ [F175](../../assets/v6_retake_assets/director/bench03/pairs/0175.png) ／ [F190](../../assets/v6_retake_assets/director/bench03/pairs/0190.png) ／ [F230](../../assets/v6_retake_assets/director/bench03/pairs/0230.png) ／ [F267](../../assets/v6_retake_assets/director/bench03/pairs/0267.png) ／ [F270](../../assets/v6_retake_assets/director/bench03/pairs/0270.png) ／ [F290](../../assets/v6_retake_assets/director/bench03/pairs/0290.png) ／ [F307](../../assets/v6_retake_assets/director/bench03/pairs/0307.png) ／ [F325](../../assets/v6_retake_assets/director/bench03/pairs/0325.png) ／ [F330](../../assets/v6_retake_assets/director/bench03/pairs/0330.png) ／ [F350](../../assets/v6_retake_assets/director/bench03/pairs/0350.png) ／ [F360](../../assets/v6_retake_assets/director/bench03/pairs/0360.png) ／ [F370](../../assets/v6_retake_assets/director/bench03/pairs/0370.png) ／ [F400](../../assets/v6_retake_assets/director/bench03/pairs/0400.png) ／ [F423](../../assets/v6_retake_assets/director/bench03/pairs/0423.png) ／ [F424](../../assets/v6_retake_assets/director/bench03/pairs/0424.png) ／ [F452](../../assets/v6_retake_assets/director/bench03/pairs/0452.png) ／ [測定記録](../../assets/v6_retake_assets/director/bench03/compare.json)

[独立審査](bench03.md)　顎で示指と母指が輪に見える。元の指の曲げを実際に変え、定規を押す左手の荷重を接写で再検査する。

## I29d　指の骨と定規への接触を変え、瞳と緑の笠の光を整える　FAIL

示指と母指の重なりが消え、ランプの黄白斑がなくなった。撮影中の11回の運指の切り替えで11万1,079頂点の位置がすべて元通り。

nanolize　lensfilm.compare。顎に当てる4指を動かし、定規の2本の指の荷重を時間ごとに変えて、本画角と接写36枚で検査。

[F80](../../assets/v6_retake_assets/director/bench04/pairs/0080.png) ／ [F110](../../assets/v6_retake_assets/director/bench04/pairs/0110.png) ／ [F120](../../assets/v6_retake_assets/director/bench04/pairs/0120.png) ／ [F138](../../assets/v6_retake_assets/director/bench04/pairs/0138.png) ／ [F156](../../assets/v6_retake_assets/director/bench04/pairs/0156.png) ／ [F175](../../assets/v6_retake_assets/director/bench04/pairs/0175.png) ／ [F190](../../assets/v6_retake_assets/director/bench04/pairs/0190.png) ／ [F230](../../assets/v6_retake_assets/director/bench04/pairs/0230.png) ／ [F267](../../assets/v6_retake_assets/director/bench04/pairs/0267.png) ／ [F270](../../assets/v6_retake_assets/director/bench04/pairs/0270.png) ／ [F290](../../assets/v6_retake_assets/director/bench04/pairs/0290.png) ／ [F307](../../assets/v6_retake_assets/director/bench04/pairs/0307.png) ／ [F325](../../assets/v6_retake_assets/director/bench04/pairs/0325.png) ／ [F330](../../assets/v6_retake_assets/director/bench04/pairs/0330.png) ／ [F350](../../assets/v6_retake_assets/director/bench04/pairs/0350.png) ／ [F360](../../assets/v6_retake_assets/director/bench04/pairs/0360.png) ／ [F370](../../assets/v6_retake_assets/director/bench04/pairs/0370.png) ／ [F400](../../assets/v6_retake_assets/director/bench04/pairs/0400.png) ／ [F423](../../assets/v6_retake_assets/director/bench04/pairs/0423.png) ／ [F424](../../assets/v6_retake_assets/director/bench04/pairs/0424.png) ／ [F452](../../assets/v6_retake_assets/director/bench04/pairs/0452.png) ／ [測定記録](../../assets/v6_retake_assets/director/bench04/compare.json)

[独立審査](bench04.md)　本画角では母指の付け根が棒のように見え、甲は平ら。定規を押す指と力を抜く指の違いも弱い。関節を曲げる方向と指腹の陰影を変える。

## I29e　親指を掌へ曲げ、腱を造形し、定規を押す指の荷重を分ける　FAIL

示指と親指の間が2.48画素空き、定規に残す示指と、力を抜いて7.7画素移動する中指の爪を区別できる。眉と額の境も修正した。

nanolize　lensfilm.compare。顎への接触と指間を102時点、照合用の原型を92時点で調べ、光を変えず本画角と寄りで検査した。

[F80](../../assets/v6_retake_assets/director/bench05/pairs/0080.png) ／ [F110](../../assets/v6_retake_assets/director/bench05/pairs/0110.png) ／ [F120](../../assets/v6_retake_assets/director/bench05/pairs/0120.png) ／ [F138](../../assets/v6_retake_assets/director/bench05/pairs/0138.png) ／ [F156](../../assets/v6_retake_assets/director/bench05/pairs/0156.png) ／ [F175](../../assets/v6_retake_assets/director/bench05/pairs/0175.png) ／ [F190](../../assets/v6_retake_assets/director/bench05/pairs/0190.png) ／ [F230](../../assets/v6_retake_assets/director/bench05/pairs/0230.png) ／ [F267](../../assets/v6_retake_assets/director/bench05/pairs/0267.png) ／ [F270](../../assets/v6_retake_assets/director/bench05/pairs/0270.png) ／ [F290](../../assets/v6_retake_assets/director/bench05/pairs/0290.png) ／ [F307](../../assets/v6_retake_assets/director/bench05/pairs/0307.png) ／ [F325](../../assets/v6_retake_assets/director/bench05/pairs/0325.png) ／ [F330](../../assets/v6_retake_assets/director/bench05/pairs/0330.png) ／ [F350](../../assets/v6_retake_assets/director/bench05/pairs/0350.png) ／ [F360](../../assets/v6_retake_assets/director/bench05/pairs/0360.png) ／ [F370](../../assets/v6_retake_assets/director/bench05/pairs/0370.png) ／ [F400](../../assets/v6_retake_assets/director/bench05/pairs/0400.png) ／ [F423](../../assets/v6_retake_assets/director/bench05/pairs/0423.png) ／ [F424](../../assets/v6_retake_assets/director/bench05/pairs/0424.png) ／ [F452](../../assets/v6_retake_assets/director/bench05/pairs/0452.png) ／ [測定記録](../../assets/v6_retake_assets/director/bench05/compare.json)

[独立審査](bench05.md)　親指から手首まで斜めに続く面で、筋の隆起とくぼみの影がまだ読めない。親指を三指へ寄せる構えと甲の骨格を立体から作り直す。

## I29f　甲の中央の骨に沿って起伏を戻し、指先の向きと眉尻の毛を作り直す　FAIL

手首のくびれが甲につながり、親指の先が関節から曲がって見える。示指との輪郭の隙間は2.48から3.80画素に。定規を押す指も維持。

nanolize　lensfilm.compare。指を保護する範囲を実寸で指定し、眉は8K原画のUVに沿って左右別に毛を流した。

[F80](../../assets/v6_retake_assets/director/bench06/pairs/0080.png) ／ [F110](../../assets/v6_retake_assets/director/bench06/pairs/0110.png) ／ [F120](../../assets/v6_retake_assets/director/bench06/pairs/0120.png) ／ [F138](../../assets/v6_retake_assets/director/bench06/pairs/0138.png) ／ [F156](../../assets/v6_retake_assets/director/bench06/pairs/0156.png) ／ [F175](../../assets/v6_retake_assets/director/bench06/pairs/0175.png) ／ [F190](../../assets/v6_retake_assets/director/bench06/pairs/0190.png) ／ [F230](../../assets/v6_retake_assets/director/bench06/pairs/0230.png) ／ [F267](../../assets/v6_retake_assets/director/bench06/pairs/0267.png) ／ [F270](../../assets/v6_retake_assets/director/bench06/pairs/0270.png) ／ [F290](../../assets/v6_retake_assets/director/bench06/pairs/0290.png) ／ [F307](../../assets/v6_retake_assets/director/bench06/pairs/0307.png) ／ [F325](../../assets/v6_retake_assets/director/bench06/pairs/0325.png) ／ [F330](../../assets/v6_retake_assets/director/bench06/pairs/0330.png) ／ [F350](../../assets/v6_retake_assets/director/bench06/pairs/0350.png) ／ [F360](../../assets/v6_retake_assets/director/bench06/pairs/0360.png) ／ [F370](../../assets/v6_retake_assets/director/bench06/pairs/0370.png) ／ [F400](../../assets/v6_retake_assets/director/bench06/pairs/0400.png) ／ [F423](../../assets/v6_retake_assets/director/bench06/pairs/0423.png) ／ [F424](../../assets/v6_retake_assets/director/bench06/pairs/0424.png) ／ [F452](../../assets/v6_retake_assets/director/bench06/pairs/0452.png) ／ [測定記録](../../assets/v6_retake_assets/director/bench06/compare.json)

[独立審査](bench06.md)　毛の下に補った肌が明るすぎ、F80〜175で眉を白い帯が囲んだ。元の肌の上で毛の部分だけを描き直す。

## I29g　眉尻の細い毛を、額の肌と同じ光の中に植え直す　PASS

眉を囲っていた明るい帯が消え、額とまぶたの濃淡が回復した。顎を支える指と親指の違い、甲から手首のくびれ、定規を押す示指と中指の差が残る。

nanolize　lensfilm.compare。支給8K画像を持つ顔の材質に毛先と根元を分けて載せ、額、目の周囲、手の陰影の変化を本編と寄りで確認。

[眉と甲の静止画 F80](../../assets/v6_retake_assets/director/bench07/pairs/0080.png) ／ [眉と甲の静止画 F110](../../assets/v6_retake_assets/director/bench07/pairs/0110.png) ／ [眉と甲の静止画 F120](../../assets/v6_retake_assets/director/bench07/pairs/0120.png) ／ [眉と甲の静止画 F138](../../assets/v6_retake_assets/director/bench07/pairs/0138.png) ／ [眉と甲の静止画 F156](../../assets/v6_retake_assets/director/bench07/pairs/0156.png) ／ [眉と甲の静止画 F175](../../assets/v6_retake_assets/director/bench07/pairs/0175.png) ／ [眉と甲の静止画 F190](../../assets/v6_retake_assets/director/bench07/pairs/0190.png) ／ [眉と甲の静止画 F230](../../assets/v6_retake_assets/director/bench07/pairs/0230.png) ／ [眉と甲の静止画 F267](../../assets/v6_retake_assets/director/bench07/pairs/0267.png) ／ [眉と甲の静止画 F270](../../assets/v6_retake_assets/director/bench07/pairs/0270.png) ／ [眉と甲の静止画 F290](../../assets/v6_retake_assets/director/bench07/pairs/0290.png) ／ [眉と甲の静止画 F307](../../assets/v6_retake_assets/director/bench07/pairs/0307.png) ／ [眉と甲の静止画 F325](../../assets/v6_retake_assets/director/bench07/pairs/0325.png) ／ [眉と甲の静止画 F330](../../assets/v6_retake_assets/director/bench07/pairs/0330.png) ／ [眉と甲の静止画 F350](../../assets/v6_retake_assets/director/bench07/pairs/0350.png) ／ [眉と甲の静止画 F360](../../assets/v6_retake_assets/director/bench07/pairs/0360.png) ／ [眉と甲の静止画 F370](../../assets/v6_retake_assets/director/bench07/pairs/0370.png) ／ [眉と甲の静止画 F400](../../assets/v6_retake_assets/director/bench07/pairs/0400.png) ／ [眉と甲の静止画 F423](../../assets/v6_retake_assets/director/bench07/pairs/0423.png) ／ [眉と甲の静止画 F424](../../assets/v6_retake_assets/director/bench07/pairs/0424.png) ／ [眉と甲の静止画 F452](../../assets/v6_retake_assets/director/bench07/pairs/0452.png) ／ [横顔、手を下ろす動き、図面への筆記 F17](../../assets/v6_retake_assets/director/drawing03/pairs/0017.png) ／ [横顔、手を下ろす動き、図面への筆記 F38](../../assets/v6_retake_assets/director/drawing03/pairs/0038.png) ／ [横顔、手を下ろす動き、図面への筆記 F74](../../assets/v6_retake_assets/director/drawing03/pairs/0074.png) ／ [横顔、手を下ろす動き、図面への筆記 F81](../../assets/v6_retake_assets/director/drawing03/pairs/0081.png) ／ [横顔、手を下ろす動き、図面への筆記 F94](../../assets/v6_retake_assets/director/drawing03/pairs/0094.png) ／ [横顔、手を下ろす動き、図面への筆記 F107](../../assets/v6_retake_assets/director/drawing03/pairs/0107.png) ／ [横顔、手を下ろす動き、図面への筆記 F120](../../assets/v6_retake_assets/director/drawing03/pairs/0120.png) ／ [横顔、手を下ろす動き、図面への筆記 F139](../../assets/v6_retake_assets/director/drawing03/pairs/0139.png) ／ [横顔、手を下ろす動き、図面への筆記 F162](../../assets/v6_retake_assets/director/drawing03/pairs/0162.png) ／ [横顔、手を下ろす動き、図面への筆記 F181](../../assets/v6_retake_assets/director/drawing03/pairs/0181.png) ／ [横顔、手を下ろす動き、図面への筆記 F196](../../assets/v6_retake_assets/director/drawing03/pairs/0196.png) ／ [横顔、手を下ろす動き、図面への筆記 F213](../../assets/v6_retake_assets/director/drawing03/pairs/0213.png) ／ [横顔、手を下ろす動き、図面への筆記 F230](../../assets/v6_retake_assets/director/drawing03/pairs/0230.png) ／ [横顔、手を下ろす動き、図面への筆記 F240](../../assets/v6_retake_assets/director/drawing03/pairs/0240.png) ／ [横顔、手を下ろす動き、図面への筆記 F247](../../assets/v6_retake_assets/director/drawing03/pairs/0247.png) ／ [横顔、手を下ろす動き、図面への筆記 F251](../../assets/v6_retake_assets/director/drawing03/pairs/0251.png) ／ [横顔、手を下ろす動き、図面への筆記 F259](../../assets/v6_retake_assets/director/drawing03/pairs/0259.png) ／ [横顔、手を下ろす動き、図面への筆記 F262](../../assets/v6_retake_assets/director/drawing03/pairs/0262.png) ／ [横顔、手を下ろす動き、図面への筆記 F270](../../assets/v6_retake_assets/director/drawing03/pairs/0270.png) ／ [横顔、手を下ろす動き、図面への筆記 F278](../../assets/v6_retake_assets/director/drawing03/pairs/0278.png) ／ [横顔、手を下ろす動き、図面への筆記 F286](../../assets/v6_retake_assets/director/drawing03/pairs/0286.png) ／ [横顔、手を下ろす動き、図面への筆記 F290](../../assets/v6_retake_assets/director/drawing03/pairs/0290.png) ／ [横顔、手を下ろす動き、図面への筆記 F295](../../assets/v6_retake_assets/director/drawing03/pairs/0295.png) ／ [横顔、手を下ろす動き、図面への筆記 F300](../../assets/v6_retake_assets/director/drawing03/pairs/0300.png) ／ [横顔、手を下ろす動き、図面への筆記 F307](../../assets/v6_retake_assets/director/drawing03/pairs/0307.png) ／ [横顔、手を下ろす動き、図面への筆記 F315](../../assets/v6_retake_assets/director/drawing03/pairs/0315.png) ／ [横顔、手を下ろす動き、図面への筆記 F320](../../assets/v6_retake_assets/director/drawing03/pairs/0320.png) ／ [横顔、手を下ろす動き、図面への筆記 F325](../../assets/v6_retake_assets/director/drawing03/pairs/0325.png) ／ [横顔、手を下ろす動き、図面への筆記 F327](../../assets/v6_retake_assets/director/drawing03/pairs/0327.png) ／ [横顔、手を下ろす動き、図面への筆記 F330](../../assets/v6_retake_assets/director/drawing03/pairs/0330.png) ／ [横顔、手を下ろす動き、図面への筆記 F335](../../assets/v6_retake_assets/director/drawing03/pairs/0335.png) ／ [横顔、手を下ろす動き、図面への筆記 F350](../../assets/v6_retake_assets/director/drawing03/pairs/0350.png) ／ [横顔、手を下ろす動き、図面への筆記 F362](../../assets/v6_retake_assets/director/drawing03/pairs/0362.png) ／ [横顔、手を下ろす動き、図面への筆記 F365](../../assets/v6_retake_assets/director/drawing03/pairs/0365.png) ／ [横顔、手を下ろす動き、図面への筆記 F370](../../assets/v6_retake_assets/director/drawing03/pairs/0370.png) ／ [横顔、手を下ろす動き、図面への筆記 F383](../../assets/v6_retake_assets/director/drawing03/pairs/0383.png) ／ [横顔、手を下ろす動き、図面への筆記 F400](../../assets/v6_retake_assets/director/drawing03/pairs/0400.png) ／ [横顔、手を下ろす動き、図面への筆記 F410](../../assets/v6_retake_assets/director/drawing03/pairs/0410.png) ／ [横顔、手を下ろす動き、図面への筆記 F420](../../assets/v6_retake_assets/director/drawing03/pairs/0420.png) ／ [横顔、手を下ろす動き、図面への筆記 F423](../../assets/v6_retake_assets/director/drawing03/pairs/0423.png) ／ [横顔、手を下ろす動き、図面への筆記 F424](../../assets/v6_retake_assets/director/drawing03/pairs/0424.png) ／ [横顔、手を下ろす動き、図面への筆記 F430](../../assets/v6_retake_assets/director/drawing03/pairs/0430.png) ／ [横顔、手を下ろす動き、図面への筆記 F437](../../assets/v6_retake_assets/director/drawing03/pairs/0437.png) ／ [横顔、手を下ろす動き、図面への筆記 F445](../../assets/v6_retake_assets/director/drawing03/pairs/0445.png) ／ [横顔、手を下ろす動き、図面への筆記 F452](../../assets/v6_retake_assets/director/drawing03/pairs/0452.png) ／ [横顔、手を下ろす動き、図面への筆記 F461](../../assets/v6_retake_assets/director/drawing03/pairs/0461.png) ／ [横顔、手を下ろす動き、図面への筆記 F469](../../assets/v6_retake_assets/director/drawing03/pairs/0469.png) ／ [測定記録](../../assets/v6_retake_assets/director/bench07/compare.json)

[独立審査](bench07.md)　連番ではF230から235へ肘の明部が徐々に隠れ、F271から308にF-1の引出線が0.487mmから158.2mmへ伸びた。窓と発射への接続を全長で確認する。

横顔、手を下ろす動き、図面への筆記　[測定記録](../../assets/v6_retake_assets/director/drawing03/compare.json) ／ [独立確認](drawing03.md)

## I30　3基の排気の開きとノズル内側の焼け　FAIL

細い直線の尾を広がって薄まる体積にし、5種の金属表面にも熱の履歴に応じた色を付けた。

nanolize　lensfilm.compare。体積の発光密度に半径と寿命を適用し、流れに沿って濃淡を移動。

[F285](../../assets/v6_retake_assets/director/aurora01/pairs/0285.png) ／ [F296](../../assets/v6_retake_assets/director/aurora01/pairs/0296.png) ／ [F331](../../assets/v6_retake_assets/director/aurora01/pairs/0331.png) ／ [F373](../../assets/v6_retake_assets/director/aurora01/pairs/0373.png) ／ [F405](../../assets/v6_retake_assets/director/aurora01/pairs/0405.png) ／ [F489](../../assets/v6_retake_assets/director/aurora01/pairs/0489.png) ／ [F530](../../assets/v6_retake_assets/director/aurora01/pairs/0530.png) ／ [測定記録](../../assets/v6_retake_assets/director/aurora01/compare.json)

[独立審査](aurora01.md)　F373でベルが白く埋まり、F405の3本の芯が重なる。内壁の陰と高温の軸を分ける。

## I30b　真空の主機の内壁と広がりを分ける　FAIL

銅の内壁が戻り、F405で青い光が一つの塊になる問題は解消。

nanolize　lensfilm.compare。噴口壁を見通せるよう喉からの放射と、速度分散を持つ二層の拡散光を別々に積分。

[F285](../../assets/v6_retake_assets/director/aurora02/pairs/0285.png) ／ [F296](../../assets/v6_retake_assets/director/aurora02/pairs/0296.png) ／ [F331](../../assets/v6_retake_assets/director/aurora02/pairs/0331.png) ／ [F373](../../assets/v6_retake_assets/director/aurora02/pairs/0373.png) ／ [F405](../../assets/v6_retake_assets/director/aurora02/pairs/0405.png) ／ [F489](../../assets/v6_retake_assets/director/aurora02/pairs/0489.png) ／ [F530](../../assets/v6_retake_assets/director/aurora02/pairs/0530.png) ／ [測定記録](../../assets/v6_retake_assets/director/aurora02/compare.json)

[独立審査](aurora02.md)　F331の幅が26→29→33画素と細い。内壁を白い帯が横切り、3本のサーチライトに見える。出口での拡張を早める。

## I30c　真空中で放射の強さが異なる4成分へ分離　FAIL

F331の白い線が消え、内壁にも陰が残った。

nanolize　lensfilm.compare。内壁にかかる光を絞り、出口で速度の違う光を広げた。

[F285](../../assets/v6_retake_assets/director/aurora03/pairs/0285.png) ／ [F296](../../assets/v6_retake_assets/director/aurora03/pairs/0296.png) ／ [F331](../../assets/v6_retake_assets/director/aurora03/pairs/0331.png) ／ [F373](../../assets/v6_retake_assets/director/aurora03/pairs/0373.png) ／ [F405](../../assets/v6_retake_assets/director/aurora03/pairs/0405.png) ／ [F489](../../assets/v6_retake_assets/director/aurora03/pairs/0489.png) ／ [F530](../../assets/v6_retake_assets/director/aurora03/pairs/0530.png) ／ [測定記録](../../assets/v6_retake_assets/director/aurora03/compare.json)

[独立審査](aurora03.md)　F405で3つの噴口の流れが青くつながる。無限に裾が広がる分布をやめ、有限の出口と速度の分散で拡散を計算する。

## I30d　有限の噴口の形から真空中の流れを計算　PASS

1m先の投影半値全幅は0.92mから0.72m。F331でサーチライト状の線が消え、F405で開口から12pxの断面でも3つの芯が分かれた。

nanolize　lensfilm.compare。噴口の半径方向の移動と速度の分散を分け、出口の内側から外へ光が開くようにした。

[静止画 F285](../../assets/v6_retake_assets/director/aurora04/pairs/0285.png) ／ [静止画 F296](../../assets/v6_retake_assets/director/aurora04/pairs/0296.png) ／ [静止画 F331](../../assets/v6_retake_assets/director/aurora04/pairs/0331.png) ／ [静止画 F373](../../assets/v6_retake_assets/director/aurora04/pairs/0373.png) ／ [静止画 F405](../../assets/v6_retake_assets/director/aurora04/pairs/0405.png) ／ [静止画 F489](../../assets/v6_retake_assets/director/aurora04/pairs/0489.png) ／ [静止画 F530](../../assets/v6_retake_assets/director/aurora04/pairs/0530.png) ／ [連番の比較 F271](../../assets/v6_retake_assets/director/aurora05/pairs/0271.png) ／ [連番の比較 F274](../../assets/v6_retake_assets/director/aurora05/pairs/0274.png) ／ [連番の比較 F279](../../assets/v6_retake_assets/director/aurora05/pairs/0279.png) ／ [連番の比較 F283](../../assets/v6_retake_assets/director/aurora05/pairs/0283.png) ／ [連番の比較 F285](../../assets/v6_retake_assets/director/aurora05/pairs/0285.png) ／ [連番の比較 F291](../../assets/v6_retake_assets/director/aurora05/pairs/0291.png) ／ [連番の比較 F296](../../assets/v6_retake_assets/director/aurora05/pairs/0296.png) ／ [連番の比較 F307](../../assets/v6_retake_assets/director/aurora05/pairs/0307.png) ／ [連番の比較 F320](../../assets/v6_retake_assets/director/aurora05/pairs/0320.png) ／ [連番の比較 F331](../../assets/v6_retake_assets/director/aurora05/pairs/0331.png) ／ [連番の比較 F345](../../assets/v6_retake_assets/director/aurora05/pairs/0345.png) ／ [連番の比較 F361](../../assets/v6_retake_assets/director/aurora05/pairs/0361.png) ／ [連番の比較 F373](../../assets/v6_retake_assets/director/aurora05/pairs/0373.png) ／ [連番の比較 F389](../../assets/v6_retake_assets/director/aurora05/pairs/0389.png) ／ [連番の比較 F405](../../assets/v6_retake_assets/director/aurora05/pairs/0405.png) ／ [連番の比較 F424](../../assets/v6_retake_assets/director/aurora05/pairs/0424.png) ／ [連番の比較 F445](../../assets/v6_retake_assets/director/aurora05/pairs/0445.png) ／ [連番の比較 F462](../../assets/v6_retake_assets/director/aurora05/pairs/0462.png) ／ [連番の比較 F476](../../assets/v6_retake_assets/director/aurora05/pairs/0476.png) ／ [連番の比較 F489](../../assets/v6_retake_assets/director/aurora05/pairs/0489.png) ／ [連番の比較 F510](../../assets/v6_retake_assets/director/aurora05/pairs/0510.png) ／ [連番の比較 F530](../../assets/v6_retake_assets/director/aurora05/pairs/0530.png) ／ [連番の比較 F545](../../assets/v6_retake_assets/director/aurora05/pairs/0545.png) ／ [連番の比較 F550](../../assets/v6_retake_assets/director/aurora05/pairs/0550.png) ／ [連番の比較 F559](../../assets/v6_retake_assets/director/aurora05/pairs/0559.png) ／ [測定記録](../../assets/v6_retake_assets/director/aurora04/compare.json)

[独立審査](aurora04.md)　撮影した289コマ、前後の映像を含む320コマの比較で、青い光が1本の棒や塊に戻らず、金属と火星、題字までつながった。通しで月面の音からの移行を確認する。

連番の比較　[測定記録](../../assets/v6_retake_assets/director/aurora05/compare.json) ／ [独立確認](aurora05.md)

## I31　背嚢の切れ目を閉じてホースをつなぐ　FAIL

125辺の開口と保護管の折れを修復。月面から金面へ寄る二つの章で同じ装具を使い、背景と姿勢を保った。

nanolize　lensfilm.compare。支給メッシュの開口を同じ法線で閉じ、蛇腹、継手、締輪を曲面で構成。

[月面 F110](../../assets/v6_retake_assets/director/walk01/pairs/0110.png) ／ [月面 F183](../../assets/v6_retake_assets/director/walk01/pairs/0183.png) ／ [月面 F212](../../assets/v6_retake_assets/director/walk01/pairs/0212.png) ／ [月面 F289](../../assets/v6_retake_assets/director/walk01/pairs/0289.png) ／ [月面 F360](../../assets/v6_retake_assets/director/walk01/pairs/0360.png) ／ [金のバイザー F1](../../assets/v6_retake_assets/director/visor01/pairs/0001.png) ／ [金のバイザー F40](../../assets/v6_retake_assets/director/visor01/pairs/0040.png) ／ [金のバイザー F56](../../assets/v6_retake_assets/director/visor01/pairs/0056.png) ／ [金のバイザー F64](../../assets/v6_retake_assets/director/visor01/pairs/0064.png) ／ [金のバイザー F80](../../assets/v6_retake_assets/director/visor01/pairs/0080.png) ／ [測定記録](../../assets/v6_retake_assets/director/walk01/compare.json)

[独立審査](walk01.md)　下の締輪が銀の薄片に見える。背嚢から張り出す取付座と影、摩耗を加える。

金のバイザー　[測定記録](../../assets/v6_retake_assets/director/visor01/compare.json) ／ [独立確認](visor01.md)

## I31b　蛇腹と下側の金具の厚み、塵と取付座　FAIL

第6章で下側の固定が見える。第7章の振り向きで肌と服を保ったまま14段の蛇腹が読める。

nanolize　lensfilm.compare。実寸の受け座と締輪を形成し、蛇腹の山と谷で塵と摩耗を描き分けた。

[バイザーへ寄る場面 F1](../../assets/v6_retake_assets/director/visor03/pairs/0001.png) ／ [バイザーへ寄る場面 F20](../../assets/v6_retake_assets/director/visor03/pairs/0020.png) ／ [バイザーへ寄る場面 F40](../../assets/v6_retake_assets/director/visor03/pairs/0040.png) ／ [バイザーへ寄る場面 F56](../../assets/v6_retake_assets/director/visor03/pairs/0056.png) ／ [バイザーへ寄る場面 F64](../../assets/v6_retake_assets/director/visor03/pairs/0064.png) ／ [バイザーへ寄る場面 F80](../../assets/v6_retake_assets/director/visor03/pairs/0080.png) ／ [バイザーへ寄る場面 F105](../../assets/v6_retake_assets/director/visor03/pairs/0105.png) ／ [月面 F6](../../assets/v6_retake_assets/director/walk03/pairs/0006.png) ／ [月面 F88](../../assets/v6_retake_assets/director/walk03/pairs/0088.png) ／ [月面 F110](../../assets/v6_retake_assets/director/walk03/pairs/0110.png) ／ [月面 F183](../../assets/v6_retake_assets/director/walk03/pairs/0183.png) ／ [月面 F206](../../assets/v6_retake_assets/director/walk03/pairs/0206.png) ／ [月面 F212](../../assets/v6_retake_assets/director/walk03/pairs/0212.png) ／ [月面 F218](../../assets/v6_retake_assets/director/walk03/pairs/0218.png) ／ [月面 F244](../../assets/v6_retake_assets/director/walk03/pairs/0244.png) ／ [月面 F289](../../assets/v6_retake_assets/director/walk03/pairs/0289.png) ／ [月面 F330](../../assets/v6_retake_assets/director/walk03/pairs/0330.png) ／ [月面 F360](../../assets/v6_retake_assets/director/walk03/pairs/0360.png) ／ [測定記録](../../assets/v6_retake_assets/director/visor03/compare.json)

[独立審査](visor03.md)　接写で上の金具に丸い照りが二つ並ぶ。上側だけ留め具の形、継ぎ目と平面を加える。

月面　[測定記録](../../assets/v6_retake_assets/director/walk03/compare.json) ／ [独立確認](walk03.md)

## I31c　上側の締輪に掛け爪と工具が当たる面を追加　PASS

F56の強い照りは127＋66画素から23画素の1か所に。銀の工具面と褐色の受け座が分かれ、蛇腹と下の金具、手袋と金面の反射を保った。

nanolize　lensfilm.compare。丸い反射の位置に平らな座と掛け爪を造形し、月面11組、バイザー接写7組を照合した。

[バイザーの接写 F1](../../assets/v6_retake_assets/director/visor04/pairs/0001.png) ／ [バイザーの接写 F20](../../assets/v6_retake_assets/director/visor04/pairs/0020.png) ／ [バイザーの接写 F40](../../assets/v6_retake_assets/director/visor04/pairs/0040.png) ／ [バイザーの接写 F56](../../assets/v6_retake_assets/director/visor04/pairs/0056.png) ／ [バイザーの接写 F64](../../assets/v6_retake_assets/director/visor04/pairs/0064.png) ／ [バイザーの接写 F80](../../assets/v6_retake_assets/director/visor04/pairs/0080.png) ／ [バイザーの接写 F105](../../assets/v6_retake_assets/director/visor04/pairs/0105.png) ／ [月面 F6](../../assets/v6_retake_assets/director/walk04/pairs/0006.png) ／ [月面 F88](../../assets/v6_retake_assets/director/walk04/pairs/0088.png) ／ [月面 F110](../../assets/v6_retake_assets/director/walk04/pairs/0110.png) ／ [月面 F183](../../assets/v6_retake_assets/director/walk04/pairs/0183.png) ／ [月面 F206](../../assets/v6_retake_assets/director/walk04/pairs/0206.png) ／ [月面 F212](../../assets/v6_retake_assets/director/walk04/pairs/0212.png) ／ [月面 F218](../../assets/v6_retake_assets/director/walk04/pairs/0218.png) ／ [月面 F244](../../assets/v6_retake_assets/director/walk04/pairs/0244.png) ／ [月面 F289](../../assets/v6_retake_assets/director/walk04/pairs/0289.png) ／ [月面 F330](../../assets/v6_retake_assets/director/walk04/pairs/0330.png) ／ [月面 F360](../../assets/v6_retake_assets/director/walk04/pairs/0360.png) ／ [月面の動画 F6](../../assets/v6_retake_assets/director/walk05/pairs/0006.png) ／ [月面の動画 F72](../../assets/v6_retake_assets/director/walk05/pairs/0072.png) ／ [月面の動画 F88](../../assets/v6_retake_assets/director/walk05/pairs/0088.png) ／ [月面の動画 F103](../../assets/v6_retake_assets/director/walk05/pairs/0103.png) ／ [月面の動画 F110](../../assets/v6_retake_assets/director/walk05/pairs/0110.png) ／ [月面の動画 F124](../../assets/v6_retake_assets/director/walk05/pairs/0124.png) ／ [月面の動画 F134](../../assets/v6_retake_assets/director/walk05/pairs/0134.png) ／ [月面の動画 F155](../../assets/v6_retake_assets/director/walk05/pairs/0155.png) ／ [月面の動画 F171](../../assets/v6_retake_assets/director/walk05/pairs/0171.png) ／ [月面の動画 F182](../../assets/v6_retake_assets/director/walk05/pairs/0182.png) ／ [月面の動画 F200](../../assets/v6_retake_assets/director/walk05/pairs/0200.png) ／ [月面の動画 F212](../../assets/v6_retake_assets/director/walk05/pairs/0212.png) ／ [月面の動画 F226](../../assets/v6_retake_assets/director/walk05/pairs/0226.png) ／ [月面の動画 F239](../../assets/v6_retake_assets/director/walk05/pairs/0239.png) ／ [月面の動画 F256](../../assets/v6_retake_assets/director/walk05/pairs/0256.png) ／ [月面の動画 F290](../../assets/v6_retake_assets/director/walk05/pairs/0290.png) ／ [月面の動画 F312](../../assets/v6_retake_assets/director/walk05/pairs/0312.png) ／ [月面の動画 F332](../../assets/v6_retake_assets/director/walk05/pairs/0332.png) ／ [月面の動画 F345](../../assets/v6_retake_assets/director/walk05/pairs/0345.png) ／ [月面の動画 F359](../../assets/v6_retake_assets/director/walk05/pairs/0359.png) ／ [月面の動画 F360](../../assets/v6_retake_assets/director/walk05/pairs/0360.png) ／ [接写の動画 F1](../../assets/v6_retake_assets/director/visor05/pairs/0001.png) ／ [接写の動画 F4](../../assets/v6_retake_assets/director/visor05/pairs/0004.png) ／ [接写の動画 F8](../../assets/v6_retake_assets/director/visor05/pairs/0008.png) ／ [接写の動画 F15](../../assets/v6_retake_assets/director/visor05/pairs/0015.png) ／ [接写の動画 F22](../../assets/v6_retake_assets/director/visor05/pairs/0022.png) ／ [接写の動画 F30](../../assets/v6_retake_assets/director/visor05/pairs/0030.png) ／ [接写の動画 F37](../../assets/v6_retake_assets/director/visor05/pairs/0037.png) ／ [接写の動画 F45](../../assets/v6_retake_assets/director/visor05/pairs/0045.png) ／ [接写の動画 F50](../../assets/v6_retake_assets/director/visor05/pairs/0050.png) ／ [接写の動画 F56](../../assets/v6_retake_assets/director/visor05/pairs/0056.png) ／ [接写の動画 F59](../../assets/v6_retake_assets/director/visor05/pairs/0059.png) ／ [接写の動画 F62](../../assets/v6_retake_assets/director/visor05/pairs/0062.png) ／ [接写の動画 F67](../../assets/v6_retake_assets/director/visor05/pairs/0067.png) ／ [接写の動画 F75](../../assets/v6_retake_assets/director/visor05/pairs/0075.png) ／ [接写の動画 F80](../../assets/v6_retake_assets/director/visor05/pairs/0080.png) ／ [接写の動画 F89](../../assets/v6_retake_assets/director/visor05/pairs/0089.png) ／ [接写の動画 F94](../../assets/v6_retake_assets/director/visor05/pairs/0094.png) ／ [接写の動画 F105](../../assets/v6_retake_assets/director/visor05/pairs/0105.png) ／ [接写の動画 F110](../../assets/v6_retake_assets/director/visor05/pairs/0110.png) ／ [測定記録](../../assets/v6_retake_assets/director/visor04/compare.json)

[独立審査](visor04.md)　月面360コマと接写115コマの審査で、継手の隙間と二重の反射を認めなかった。章の境界で測った接線の差は8項目とも0。通しで煙幕と呼吸の接続を再確認する。

月面　[測定記録](../../assets/v6_retake_assets/director/walk04/compare.json) ／ [独立確認](walk04.md)

月面の動画　[測定記録](../../assets/v6_retake_assets/director/walk05/compare.json) ／ [独立確認](walk05.md)

接写の動画　[測定記録](../../assets/v6_retake_assets/director/visor05/compare.json) ／ [独立確認](visor05.md)

## I32　銀箔の折り返しと反射の統一　FAIL

金色の帯の手前に折り返しが見えるようになった。第1章の画角と星の位置は原板と一致。

nanolize　craft.vary と lensfilm.compare。第7章の同じ船体と座標尺度を合わせ、箔と微細な傷を分離。

[F90](../../assets/v6_retake_assets/director/silver01/pairs/0090.png) ／ [F99](../../assets/v6_retake_assets/director/silver01/pairs/0099.png) ／ [F106](../../assets/v6_retake_assets/director/silver01/pairs/0106.png) ／ [F115](../../assets/v6_retake_assets/director/silver01/pairs/0115.png) ／ [F140](../../assets/v6_retake_assets/director/silver01/pairs/0140.png) ／ [F180](../../assets/v6_retake_assets/director/silver01/pairs/0180.png) ／ [測定記録](../../assets/v6_retake_assets/director/silver01/compare.json)

[独立審査](silver01.md)　G106で明るい最大領域が585画素から805画素に増え、G140は白い照りが単調になった。折り目の山谷で粗さを分ける。

## I32b　銀箔の山と谷に別の艶を与える　FAIL

G106・115の白い面積が縮小。金箔、接合部、星を維持。

nanolize　craft._noise と lensfilm.compare。表面の折り返しと局所法線、艶の写真上の位置を合わせた。

[F90](../../assets/v6_retake_assets/director/silver02/pairs/0090.png) ／ [F99](../../assets/v6_retake_assets/director/silver02/pairs/0099.png) ／ [F106](../../assets/v6_retake_assets/director/silver02/pairs/0106.png) ／ [F115](../../assets/v6_retake_assets/director/silver02/pairs/0115.png) ／ [F140](../../assets/v6_retake_assets/director/silver02/pairs/0140.png) ／ [F180](../../assets/v6_retake_assets/director/silver02/pairs/0180.png) ／ [測定記録](../../assets/v6_retake_assets/director/silver02/compare.json)

[独立審査](silver02.md)　同じ大きさの暗い斑点が継ぎ目を隠す。大きく長短のある折れを追加し、光を横切る法線の向きを変える。

## I32c　銀箔に巻き付けた方向の長い折り目を加える　FAIL

細かい灰色の粒と丸い反射が減り、帯から走る折り筋の幅が読める。

nanolize　craft._noise と lensfilm.compare。展開した断熱材の座標に合わせ照りと粗さを変えた。

[F90](../../assets/v6_retake_assets/director/silver03/pairs/0090.png) ／ [F99](../../assets/v6_retake_assets/director/silver03/pairs/0099.png) ／ [F106](../../assets/v6_retake_assets/director/silver03/pairs/0106.png) ／ [F115](../../assets/v6_retake_assets/director/silver03/pairs/0115.png) ／ [F140](../../assets/v6_retake_assets/director/silver03/pairs/0140.png) ／ [F180](../../assets/v6_retake_assets/director/silver03/pairs/0180.png) ／ [測定記録](../../assets/v6_retake_assets/director/silver03/compare.json)

[独立審査](silver03.md)　F106・115で定規のような筋と平行な溝が残った。翼座と帯の両方から張力を受ける方向の違う折れに作り替える。

## I32d　金帯と翼の付け根に別の向きの折り目を集める　FAIL

F106で一直線の溝が解消し、F115・140の暗い粒や白い丸も消えた。

nanolize　craft._noise と lensfilm.compare。円筒を展開し、二方向から引かれる箔の法線を布の上の位置に固定した。

[F90](../../assets/v6_retake_assets/director/silver04/pairs/0090.png) ／ [F99](../../assets/v6_retake_assets/director/silver04/pairs/0099.png) ／ [F106](../../assets/v6_retake_assets/director/silver04/pairs/0106.png) ／ [F115](../../assets/v6_retake_assets/director/silver04/pairs/0115.png) ／ [F140](../../assets/v6_retake_assets/director/silver04/pairs/0140.png) ／ [F180](../../assets/v6_retake_assets/director/silver04/pairs/0180.png) ／ [測定記録](../../assets/v6_retake_assets/director/silver04/compare.json)

[独立審査](silver04.md)　F90下端とF99の本体上側で白い照りがまだ滑らかに丸い。入射光の方向から該当部分を逆算し、短い斜めの折れを加える。

## I32e　銀箔が白く照る箇所に、短く斜めの折れを作る　FAIL

F99の照りが短く分かれ、F90下端のグレー240以上で連なる範囲は1,043画素から215画素に縮まった。

nanolize　lensfilm.compare。光を受ける銀箔の位置を逆算し、表面の0.871%に短い折れを加えて原寸で照合した。

[F90](../../assets/v6_retake_assets/director/silver05/pairs/0090.png) ／ [F99](../../assets/v6_retake_assets/director/silver05/pairs/0099.png) ／ [F106](../../assets/v6_retake_assets/director/silver05/pairs/0106.png) ／ [F115](../../assets/v6_retake_assets/director/silver05/pairs/0115.png) ／ [F140](../../assets/v6_retake_assets/director/silver05/pairs/0140.png) ／ [F180](../../assets/v6_retake_assets/director/silver05/pairs/0180.png) ／ [測定記録](../../assets/v6_retake_assets/director/silver05/compare.json)

[独立審査](silver05.md)　F90の白い山の上端がつながり、丸みが残っている。上側に向かって折り目を片方に曲げて通す。

## I32f　銀箔の折れがくぼむ位置をずらし、光が通る方向を分ける　PASS

F90のグレー230以上で連なっていた1,306画素が左570・右414画素に分かれた。F99以降の金帯と周囲の短い折れも維持した。

nanolize　lensfilm.compare。折れの最も急な面を、反射がつながる高さで曲げた。別角度での照りと機体の輪郭を再確認。

[照りの接写 F90](../../assets/v6_retake_assets/director/silver06/pairs/0090.png) ／ [照りの接写 F99](../../assets/v6_retake_assets/director/silver06/pairs/0099.png) ／ [照りの接写 F106](../../assets/v6_retake_assets/director/silver06/pairs/0106.png) ／ [照りの接写 F115](../../assets/v6_retake_assets/director/silver06/pairs/0115.png) ／ [照りの接写 F140](../../assets/v6_retake_assets/director/silver06/pairs/0140.png) ／ [照りの接写 F180](../../assets/v6_retake_assets/director/silver06/pairs/0180.png) ／ [遠ざかる機体 F80](../../assets/v6_retake_assets/director/silver07/pairs/0080.png) ／ [遠ざかる機体 F83](../../assets/v6_retake_assets/director/silver07/pairs/0083.png) ／ [遠ざかる機体 F87](../../assets/v6_retake_assets/director/silver07/pairs/0087.png) ／ [遠ざかる機体 F90](../../assets/v6_retake_assets/director/silver07/pairs/0090.png) ／ [遠ざかる機体 F95](../../assets/v6_retake_assets/director/silver07/pairs/0095.png) ／ [遠ざかる機体 F99](../../assets/v6_retake_assets/director/silver07/pairs/0099.png) ／ [遠ざかる機体 F102](../../assets/v6_retake_assets/director/silver07/pairs/0102.png) ／ [遠ざかる機体 F106](../../assets/v6_retake_assets/director/silver07/pairs/0106.png) ／ [遠ざかる機体 F110](../../assets/v6_retake_assets/director/silver07/pairs/0110.png) ／ [遠ざかる機体 F115](../../assets/v6_retake_assets/director/silver07/pairs/0115.png) ／ [遠ざかる機体 F120](../../assets/v6_retake_assets/director/silver07/pairs/0120.png) ／ [遠ざかる機体 F127](../../assets/v6_retake_assets/director/silver07/pairs/0127.png) ／ [遠ざかる機体 F136](../../assets/v6_retake_assets/director/silver07/pairs/0136.png) ／ [遠ざかる機体 F140](../../assets/v6_retake_assets/director/silver07/pairs/0140.png) ／ [遠ざかる機体 F155](../../assets/v6_retake_assets/director/silver07/pairs/0155.png) ／ [遠ざかる機体 F166](../../assets/v6_retake_assets/director/silver07/pairs/0166.png) ／ [遠ざかる機体 F180](../../assets/v6_retake_assets/director/silver07/pairs/0180.png) ／ [遠ざかる機体 F197](../../assets/v6_retake_assets/director/silver07/pairs/0197.png) ／ [遠ざかる機体 F211](../../assets/v6_retake_assets/director/silver07/pairs/0211.png) ／ [遠ざかる機体 F228](../../assets/v6_retake_assets/director/silver07/pairs/0228.png) ／ [遠ざかる機体 F240](../../assets/v6_retake_assets/director/silver07/pairs/0240.png) ／ [遠ざかる機体 F252](../../assets/v6_retake_assets/director/silver07/pairs/0252.png) ／ [遠ざかる機体 F254](../../assets/v6_retake_assets/director/silver07/pairs/0254.png) ／ [測定記録](../../assets/v6_retake_assets/director/silver06/compare.json)

[独立審査](silver06.md)　F79/80・254/255で新たな跳びはない。遠くの翼の格子がF231前後で細く浮く傾向は元の原画にもあり、圧縮後に再確認する。

遠ざかる機体　[測定記録](../../assets/v6_retake_assets/director/silver07/compare.json) ／ [独立確認](silver07.md)

## I33　左6歩目の粉が斜面に戻る形　FAIL

日陰の大きな穴を減らし、F212の暗部は708画素から133画素になった。靴底の溝は維持。

nanolize　lensfilm.compare。地形と日射の交差を測り、谷側の斜面だけを削り直した。

[月面 F110](../../assets/v6_retake_assets/director/walk02/pairs/0110.png) ／ [月面 F183](../../assets/v6_retake_assets/director/walk02/pairs/0183.png) ／ [月面 F206](../../assets/v6_retake_assets/director/walk02/pairs/0206.png) ／ [月面 F212](../../assets/v6_retake_assets/director/walk02/pairs/0212.png) ／ [月面 F218](../../assets/v6_retake_assets/director/walk02/pairs/0218.png) ／ [月面 F360](../../assets/v6_retake_assets/director/walk02/pairs/0360.png) ／ [章の切り替え直後 F1](../../assets/v6_retake_assets/director/visor02/pairs/0001.png) ／ [章の切り替え直後 F40](../../assets/v6_retake_assets/director/visor02/pairs/0040.png) ／ [章の切り替え直後 F56](../../assets/v6_retake_assets/director/visor02/pairs/0056.png) ／ [章の切り替え直後 F64](../../assets/v6_retake_assets/director/visor02/pairs/0064.png) ／ [測定記録](../../assets/v6_retake_assets/director/walk02/compare.json)

[独立審査](walk02.md)　反対側に20mm幅で約49mm立ち上がる壁が残る。つま先、かかとと両脇へ崩落を広げる。

章の切り替え直後　[測定記録](../../assets/v6_retake_assets/director/visor02/compare.json) ／ [独立確認](visor02.md)

## I33b　左6歩目のつま先とかかと、溝の両側で砂を戻す　PASS

G2892で輝度40未満の領域は708→133→2画素。G3040から3041で白い縁と黒い穴はゼロ。239,340粒の飛砂の着地も検査。

nanolize　lensfilm.compare。靴底の溝を残し、実際の地形の勾配を使って粉を四方から落とした。

[月面 F6](../../assets/v6_retake_assets/director/walkSoil03/pairs/0006.png) ／ [月面 F88](../../assets/v6_retake_assets/director/walkSoil03/pairs/0088.png) ／ [月面 F110](../../assets/v6_retake_assets/director/walkSoil03/pairs/0110.png) ／ [月面 F183](../../assets/v6_retake_assets/director/walkSoil03/pairs/0183.png) ／ [月面 F206](../../assets/v6_retake_assets/director/walkSoil03/pairs/0206.png) ／ [月面 F212](../../assets/v6_retake_assets/director/walkSoil03/pairs/0212.png) ／ [月面 F218](../../assets/v6_retake_assets/director/walkSoil03/pairs/0218.png) ／ [月面 F244](../../assets/v6_retake_assets/director/walkSoil03/pairs/0244.png) ／ [月面 F289](../../assets/v6_retake_assets/director/walkSoil03/pairs/0289.png) ／ [月面 F330](../../assets/v6_retake_assets/director/walkSoil03/pairs/0330.png) ／ [月面 F360](../../assets/v6_retake_assets/director/walkSoil03/pairs/0360.png) ／ [接写への移行 F1](../../assets/v6_retake_assets/director/visorSoil03/pairs/0001.png) ／ [接写への移行 F20](../../assets/v6_retake_assets/director/visorSoil03/pairs/0020.png) ／ [接写への移行 F40](../../assets/v6_retake_assets/director/visorSoil03/pairs/0040.png) ／ [接写への移行 F56](../../assets/v6_retake_assets/director/visorSoil03/pairs/0056.png) ／ [接写への移行 F64](../../assets/v6_retake_assets/director/visorSoil03/pairs/0064.png) ／ [接写への移行 F80](../../assets/v6_retake_assets/director/visorSoil03/pairs/0080.png) ／ [接写への移行 F105](../../assets/v6_retake_assets/director/visorSoil03/pairs/0105.png) ／ [測定記録](../../assets/v6_retake_assets/director/walkSoil03/compare.json)

[独立審査](walkSoil03.md)　左右の砂の反射と接地は、バイザーまでの連番にも残るか確認する。

接写への移行　[測定記録](../../assets/v6_retake_assets/director/visorSoil03/compare.json) ／ [独立確認](visorSoil03.md)

## I34　追走の奥で光る草原を日射に合わせる　FAIL

G1084の遠景の輝度中央値は177から138へ。投擲する腕の形を維持し、夕暮れの始まりまで同じ草色が続く。

nanolize　craft._noise と lensfilm.compare。地表の発光を外し、斜面の草を拡散と繊維反射に分けた。

[F557](../../assets/v6_retake_assets/director/sward01/pairs/0557.png) ／ [F561](../../assets/v6_retake_assets/director/sward01/pairs/0561.png) ／ [F572](../../assets/v6_retake_assets/director/sward01/pairs/0572.png) ／ [F583](../../assets/v6_retake_assets/director/sward01/pairs/0583.png) ／ [F620](../../assets/v6_retake_assets/director/sward01/pairs/0620.png) ／ [F639](../../assets/v6_retake_assets/director/sward01/pairs/0639.png) ／ [F655](../../assets/v6_retake_assets/director/sward01/pairs/0655.png) ／ [F675](../../assets/v6_retake_assets/director/sward01/pairs/0675.png) ／ [F685](../../assets/v6_retake_assets/director/sward01/pairs/0685.png) ／ [F689](../../assets/v6_retake_assets/director/sward01/pairs/0689.png) ／ [F695](../../assets/v6_retake_assets/director/sward01/pairs/0695.png) ／ [F706](../../assets/v6_retake_assets/director/sward01/pairs/0706.png) ／ [F708](../../assets/v6_retake_assets/director/sward01/pairs/0708.png) ／ [F716](../../assets/v6_retake_assets/director/sward01/pairs/0716.png) ／ [F721](../../assets/v6_retake_assets/director/sward01/pairs/0721.png) ／ [F722](../../assets/v6_retake_assets/director/sward01/pairs/0722.png) ／ [F723](../../assets/v6_retake_assets/director/sward01/pairs/0723.png) ／ [F724](../../assets/v6_retake_assets/director/sward01/pairs/0724.png) ／ [測定記録](../../assets/v6_retake_assets/director/sward01/compare.json)

[独立審査](sward01.md)　上端の茎が疎らで生え際が直線に見える。高さと密度が異なる実際の草の房を加える。

## I34b　奥の丘に高さと向きが異なる草の房を生やす　FAIL

生え際に茎が伸びたものの、G1068以降でマンモスの背の上に黒い茂みの帯が出た。

nanolize　craft._noise と lensfilm.compare。14,094株を地形に固定し、2つの節の開き、反射と透過を別々に設定。

[F557](../../assets/v6_retake_assets/director/sward02/pairs/0557.png) ／ [F561](../../assets/v6_retake_assets/director/sward02/pairs/0561.png) ／ [F572](../../assets/v6_retake_assets/director/sward02/pairs/0572.png) ／ [F583](../../assets/v6_retake_assets/director/sward02/pairs/0583.png) ／ [F620](../../assets/v6_retake_assets/director/sward02/pairs/0620.png) ／ [F639](../../assets/v6_retake_assets/director/sward02/pairs/0639.png) ／ [F655](../../assets/v6_retake_assets/director/sward02/pairs/0655.png) ／ [F675](../../assets/v6_retake_assets/director/sward02/pairs/0675.png) ／ [F685](../../assets/v6_retake_assets/director/sward02/pairs/0685.png) ／ [F689](../../assets/v6_retake_assets/director/sward02/pairs/0689.png) ／ [F695](../../assets/v6_retake_assets/director/sward02/pairs/0695.png) ／ [F706](../../assets/v6_retake_assets/director/sward02/pairs/0706.png) ／ [F708](../../assets/v6_retake_assets/director/sward02/pairs/0708.png) ／ [F716](../../assets/v6_retake_assets/director/sward02/pairs/0716.png) ／ [F721](../../assets/v6_retake_assets/director/sward02/pairs/0721.png) ／ [F722](../../assets/v6_retake_assets/director/sward02/pairs/0722.png) ／ [F723](../../assets/v6_retake_assets/director/sward02/pairs/0723.png) ／ [F724](../../assets/v6_retake_assets/director/sward02/pairs/0724.png) ／ [測定記録](../../assets/v6_retake_assets/director/sward02/compare.json)

[独立審査](sward02.md)　手前と同じ5種の原型と2つの受光設定へ移行し、二重に加えていた32コマの風の補正も外す。

## I34c　追走する斜面に手前と同じ草を移し、風の時刻を一致させる　PASS

マンモスの背の上に出ていた黒い帯が消え、草の下に細い影が残った。二重だった風の補正を外し、原画F739の株の変換が全数一致。

nanolize　craft._noise と lensfilm.compare。穂の原型5種と受光設定2種を共用し、2つの原板で21,157株の位置と向きを照合した。

[追走の静止画 F557](../../assets/v6_retake_assets/director/sward03/pairs/0557.png) ／ [追走の静止画 F561](../../assets/v6_retake_assets/director/sward03/pairs/0561.png) ／ [追走の静止画 F572](../../assets/v6_retake_assets/director/sward03/pairs/0572.png) ／ [追走の静止画 F583](../../assets/v6_retake_assets/director/sward03/pairs/0583.png) ／ [追走の静止画 F620](../../assets/v6_retake_assets/director/sward03/pairs/0620.png) ／ [追走の静止画 F639](../../assets/v6_retake_assets/director/sward03/pairs/0639.png) ／ [追走の静止画 F655](../../assets/v6_retake_assets/director/sward03/pairs/0655.png) ／ [追走の静止画 F675](../../assets/v6_retake_assets/director/sward03/pairs/0675.png) ／ [追走の静止画 F685](../../assets/v6_retake_assets/director/sward03/pairs/0685.png) ／ [追走の静止画 F689](../../assets/v6_retake_assets/director/sward03/pairs/0689.png) ／ [追走の静止画 F695](../../assets/v6_retake_assets/director/sward03/pairs/0695.png) ／ [追走の静止画 F706](../../assets/v6_retake_assets/director/sward03/pairs/0706.png) ／ [追走の静止画 F708](../../assets/v6_retake_assets/director/sward03/pairs/0708.png) ／ [追走の静止画 F716](../../assets/v6_retake_assets/director/sward03/pairs/0716.png) ／ [追走の静止画 F721](../../assets/v6_retake_assets/director/sward03/pairs/0721.png) ／ [追走の静止画 F722](../../assets/v6_retake_assets/director/sward03/pairs/0722.png) ／ [追走の静止画 F723](../../assets/v6_retake_assets/director/sward03/pairs/0723.png) ／ [追走の静止画 F724](../../assets/v6_retake_assets/director/sward03/pairs/0724.png) ／ [追走と薄暮の境界まで F557](../../assets/v6_retake_assets/director/sward04/pairs/0557.png) ／ [追走と薄暮の境界まで F558](../../assets/v6_retake_assets/director/sward04/pairs/0558.png) ／ [追走と薄暮の境界まで F561](../../assets/v6_retake_assets/director/sward04/pairs/0561.png) ／ [追走と薄暮の境界まで F564](../../assets/v6_retake_assets/director/sward04/pairs/0564.png) ／ [追走と薄暮の境界まで F568](../../assets/v6_retake_assets/director/sward04/pairs/0568.png) ／ [追走と薄暮の境界まで F574](../../assets/v6_retake_assets/director/sward04/pairs/0574.png) ／ [追走と薄暮の境界まで F583](../../assets/v6_retake_assets/director/sward04/pairs/0583.png) ／ [追走と薄暮の境界まで F596](../../assets/v6_retake_assets/director/sward04/pairs/0596.png) ／ [追走と薄暮の境界まで F610](../../assets/v6_retake_assets/director/sward04/pairs/0610.png) ／ [追走と薄暮の境界まで F620](../../assets/v6_retake_assets/director/sward04/pairs/0620.png) ／ [追走と薄暮の境界まで F639](../../assets/v6_retake_assets/director/sward04/pairs/0639.png) ／ [追走と薄暮の境界まで F655](../../assets/v6_retake_assets/director/sward04/pairs/0655.png) ／ [追走と薄暮の境界まで F675](../../assets/v6_retake_assets/director/sward04/pairs/0675.png) ／ [追走と薄暮の境界まで F685](../../assets/v6_retake_assets/director/sward04/pairs/0685.png) ／ [追走と薄暮の境界まで F687](../../assets/v6_retake_assets/director/sward04/pairs/0687.png) ／ [追走と薄暮の境界まで F688](../../assets/v6_retake_assets/director/sward04/pairs/0688.png) ／ [追走と薄暮の境界まで F689](../../assets/v6_retake_assets/director/sward04/pairs/0689.png) ／ [追走と薄暮の境界まで F695](../../assets/v6_retake_assets/director/sward04/pairs/0695.png) ／ [追走と薄暮の境界まで F700](../../assets/v6_retake_assets/director/sward04/pairs/0700.png) ／ [追走と薄暮の境界まで F706](../../assets/v6_retake_assets/director/sward04/pairs/0706.png) ／ [追走と薄暮の境界まで F707](../../assets/v6_retake_assets/director/sward04/pairs/0707.png) ／ [追走と薄暮の境界まで F708](../../assets/v6_retake_assets/director/sward04/pairs/0708.png) ／ [追走と薄暮の境界まで F709](../../assets/v6_retake_assets/director/sward04/pairs/0709.png) ／ [追走と薄暮の境界まで F710](../../assets/v6_retake_assets/director/sward04/pairs/0710.png) ／ [追走と薄暮の境界まで F712](../../assets/v6_retake_assets/director/sward04/pairs/0712.png) ／ [追走と薄暮の境界まで F714](../../assets/v6_retake_assets/director/sward04/pairs/0714.png) ／ [追走と薄暮の境界まで F716](../../assets/v6_retake_assets/director/sward04/pairs/0716.png) ／ [追走と薄暮の境界まで F718](../../assets/v6_retake_assets/director/sward04/pairs/0718.png) ／ [追走と薄暮の境界まで F720](../../assets/v6_retake_assets/director/sward04/pairs/0720.png) ／ [追走と薄暮の境界まで F721](../../assets/v6_retake_assets/director/sward04/pairs/0721.png) ／ [追走と薄暮の境界まで F722](../../assets/v6_retake_assets/director/sward04/pairs/0722.png) ／ [追走と薄暮の境界まで F723](../../assets/v6_retake_assets/director/sward04/pairs/0723.png) ／ [追走と薄暮の境界まで F724](../../assets/v6_retake_assets/director/sward04/pairs/0724.png) ／ [測定記録](../../assets/v6_retake_assets/director/sward03/compare.json)

[独立審査](sward03.md)　168コマの追走で指先が柄の陰に隠れ、離手まで手の甲が手前。章の境で毛皮の照りと風がつながった。圧縮後も逆手の見え方を確認。

追走と薄暮の境界まで　[測定記録](../../assets/v6_retake_assets/director/sward04/compare.json) ／ [独立確認](sward04.md)

## I35　夕暮れまで斜面の照りを連続させる　FAIL

章をまたいで遠景の白い帯は消えた。曇り空への移行中、G1108から1112で斜面が87.0から97.4へ再び明るくなる。

nanolize　craft._noise と lensfilm.compare。第2章と同じ空間座標で斜面の乾いた穂を照らした。

[F1](../../assets/v6_retake_assets/director/dusk01/pairs/0001.png) ／ [F2](../../assets/v6_retake_assets/director/dusk01/pairs/0002.png) ／ [F7](../../assets/v6_retake_assets/director/dusk01/pairs/0007.png) ／ [F14](../../assets/v6_retake_assets/director/dusk01/pairs/0014.png) ／ [F19](../../assets/v6_retake_assets/director/dusk01/pairs/0019.png) ／ [F24](../../assets/v6_retake_assets/director/dusk01/pairs/0024.png) ／ [F28](../../assets/v6_retake_assets/director/dusk01/pairs/0028.png) ／ [F31](../../assets/v6_retake_assets/director/dusk01/pairs/0031.png) ／ [測定記録](../../assets/v6_retake_assets/director/dusk01/compare.json)

[独立審査](dusk01.md)　斜面が画面外へ抜けるまで同じ材質を維持し、手前の茎が途切れる境を分散させる。

## I35b　日暮れの途中で明度が戻る箇所を修正　FAIL

斜面は72.5→57.5→44.3→36.1。逆転と手前の斜線は消え、月と雲の二重像もなかった。

nanolize　craft._noise と lensfilm.compare。地平が抜けるF103まで材料を保ち、月と雲の再現性も比較。

[F1](../../assets/v6_retake_assets/director/dusk02/pairs/0001.png) ／ [F2](../../assets/v6_retake_assets/director/dusk02/pairs/0002.png) ／ [F7](../../assets/v6_retake_assets/director/dusk02/pairs/0007.png) ／ [F14](../../assets/v6_retake_assets/director/dusk02/pairs/0014.png) ／ [F19](../../assets/v6_retake_assets/director/dusk02/pairs/0019.png) ／ [F24](../../assets/v6_retake_assets/director/dusk02/pairs/0024.png) ／ [F28](../../assets/v6_retake_assets/director/dusk02/pairs/0028.png) ／ [F31](../../assets/v6_retake_assets/director/dusk02/pairs/0031.png) ／ [F32](../../assets/v6_retake_assets/director/dusk02/pairs/0032.png) ／ [F40](../../assets/v6_retake_assets/director/dusk02/pairs/0040.png) ／ [F51](../../assets/v6_retake_assets/director/dusk02/pairs/0051.png) ／ [F67](../../assets/v6_retake_assets/director/dusk02/pairs/0067.png) ／ [F83](../../assets/v6_retake_assets/director/dusk02/pairs/0083.png) ／ [F91](../../assets/v6_retake_assets/director/dusk02/pairs/0091.png) ／ [F96](../../assets/v6_retake_assets/director/dusk02/pairs/0096.png) ／ [F103](../../assets/v6_retake_assets/director/dusk02/pairs/0103.png) ／ [測定記録](../../assets/v6_retake_assets/director/dusk02/compare.json)

[独立審査](dusk02.md)　G1112の木の後ろに黒い筋が残る。風で傾く向き、密度と反射の違う茎を増やし周りの穂とつなぐ。

## I35c　斜面の上の穂を薄暮までつなぎ、木陰の形を残す　PASS

G1103・1108・1112・1115で95.9→75.9→60.5→51.1。黒い粒の帯が消え、木の影に沿う明暗が地面に残った。

nanolize　lensfilm.compare。手前と同じ風を受ける草を第3章にも追加、日没の前後で斜面の明るさと寄りの月を比較した。

[薄暮の静止画 F1](../../assets/v6_retake_assets/director/dusk03/pairs/0001.png) ／ [薄暮の静止画 F2](../../assets/v6_retake_assets/director/dusk03/pairs/0002.png) ／ [薄暮の静止画 F7](../../assets/v6_retake_assets/director/dusk03/pairs/0007.png) ／ [薄暮の静止画 F14](../../assets/v6_retake_assets/director/dusk03/pairs/0014.png) ／ [薄暮の静止画 F19](../../assets/v6_retake_assets/director/dusk03/pairs/0019.png) ／ [薄暮の静止画 F24](../../assets/v6_retake_assets/director/dusk03/pairs/0024.png) ／ [薄暮の静止画 F28](../../assets/v6_retake_assets/director/dusk03/pairs/0028.png) ／ [薄暮の静止画 F31](../../assets/v6_retake_assets/director/dusk03/pairs/0031.png) ／ [薄暮の静止画 F32](../../assets/v6_retake_assets/director/dusk03/pairs/0032.png) ／ [薄暮の静止画 F40](../../assets/v6_retake_assets/director/dusk03/pairs/0040.png) ／ [薄暮の静止画 F51](../../assets/v6_retake_assets/director/dusk03/pairs/0051.png) ／ [薄暮の静止画 F67](../../assets/v6_retake_assets/director/dusk03/pairs/0067.png) ／ [薄暮の静止画 F83](../../assets/v6_retake_assets/director/dusk03/pairs/0083.png) ／ [薄暮の静止画 F91](../../assets/v6_retake_assets/director/dusk03/pairs/0091.png) ／ [薄暮の静止画 F96](../../assets/v6_retake_assets/director/dusk03/pairs/0096.png) ／ [薄暮の静止画 F103](../../assets/v6_retake_assets/director/dusk03/pairs/0103.png) ／ [薄暮から雲、月と窓へ F1](../../assets/v6_retake_assets/director/dusk04/pairs/0001.png) ／ [薄暮から雲、月と窓へ F2](../../assets/v6_retake_assets/director/dusk04/pairs/0002.png) ／ [薄暮から雲、月と窓へ F3](../../assets/v6_retake_assets/director/dusk04/pairs/0003.png) ／ [薄暮から雲、月と窓へ F4](../../assets/v6_retake_assets/director/dusk04/pairs/0004.png) ／ [薄暮から雲、月と窓へ F5](../../assets/v6_retake_assets/director/dusk04/pairs/0005.png) ／ [薄暮から雲、月と窓へ F6](../../assets/v6_retake_assets/director/dusk04/pairs/0006.png) ／ [薄暮から雲、月と窓へ F7](../../assets/v6_retake_assets/director/dusk04/pairs/0007.png) ／ [薄暮から雲、月と窓へ F8](../../assets/v6_retake_assets/director/dusk04/pairs/0008.png) ／ [薄暮から雲、月と窓へ F9](../../assets/v6_retake_assets/director/dusk04/pairs/0009.png) ／ [薄暮から雲、月と窓へ F10](../../assets/v6_retake_assets/director/dusk04/pairs/0010.png) ／ [薄暮から雲、月と窓へ F11](../../assets/v6_retake_assets/director/dusk04/pairs/0011.png) ／ [薄暮から雲、月と窓へ F12](../../assets/v6_retake_assets/director/dusk04/pairs/0012.png) ／ [薄暮から雲、月と窓へ F13](../../assets/v6_retake_assets/director/dusk04/pairs/0013.png) ／ [薄暮から雲、月と窓へ F14](../../assets/v6_retake_assets/director/dusk04/pairs/0014.png) ／ [薄暮から雲、月と窓へ F15](../../assets/v6_retake_assets/director/dusk04/pairs/0015.png) ／ [薄暮から雲、月と窓へ F16](../../assets/v6_retake_assets/director/dusk04/pairs/0016.png) ／ [薄暮から雲、月と窓へ F17](../../assets/v6_retake_assets/director/dusk04/pairs/0017.png) ／ [薄暮から雲、月と窓へ F18](../../assets/v6_retake_assets/director/dusk04/pairs/0018.png) ／ [薄暮から雲、月と窓へ F19](../../assets/v6_retake_assets/director/dusk04/pairs/0019.png) ／ [薄暮から雲、月と窓へ F20](../../assets/v6_retake_assets/director/dusk04/pairs/0020.png) ／ [薄暮から雲、月と窓へ F21](../../assets/v6_retake_assets/director/dusk04/pairs/0021.png) ／ [薄暮から雲、月と窓へ F22](../../assets/v6_retake_assets/director/dusk04/pairs/0022.png) ／ [薄暮から雲、月と窓へ F23](../../assets/v6_retake_assets/director/dusk04/pairs/0023.png) ／ [薄暮から雲、月と窓へ F24](../../assets/v6_retake_assets/director/dusk04/pairs/0024.png) ／ [薄暮から雲、月と窓へ F25](../../assets/v6_retake_assets/director/dusk04/pairs/0025.png) ／ [薄暮から雲、月と窓へ F26](../../assets/v6_retake_assets/director/dusk04/pairs/0026.png) ／ [薄暮から雲、月と窓へ F27](../../assets/v6_retake_assets/director/dusk04/pairs/0027.png) ／ [薄暮から雲、月と窓へ F28](../../assets/v6_retake_assets/director/dusk04/pairs/0028.png) ／ [薄暮から雲、月と窓へ F29](../../assets/v6_retake_assets/director/dusk04/pairs/0029.png) ／ [薄暮から雲、月と窓へ F30](../../assets/v6_retake_assets/director/dusk04/pairs/0030.png) ／ [薄暮から雲、月と窓へ F31](../../assets/v6_retake_assets/director/dusk04/pairs/0031.png) ／ [薄暮から雲、月と窓へ F32](../../assets/v6_retake_assets/director/dusk04/pairs/0032.png) ／ [薄暮から雲、月と窓へ F33](../../assets/v6_retake_assets/director/dusk04/pairs/0033.png) ／ [薄暮から雲、月と窓へ F34](../../assets/v6_retake_assets/director/dusk04/pairs/0034.png) ／ [薄暮から雲、月と窓へ F35](../../assets/v6_retake_assets/director/dusk04/pairs/0035.png) ／ [薄暮から雲、月と窓へ F36](../../assets/v6_retake_assets/director/dusk04/pairs/0036.png) ／ [薄暮から雲、月と窓へ F37](../../assets/v6_retake_assets/director/dusk04/pairs/0037.png) ／ [薄暮から雲、月と窓へ F38](../../assets/v6_retake_assets/director/dusk04/pairs/0038.png) ／ [薄暮から雲、月と窓へ F39](../../assets/v6_retake_assets/director/dusk04/pairs/0039.png) ／ [薄暮から雲、月と窓へ F40](../../assets/v6_retake_assets/director/dusk04/pairs/0040.png) ／ [薄暮から雲、月と窓へ F41](../../assets/v6_retake_assets/director/dusk04/pairs/0041.png) ／ [薄暮から雲、月と窓へ F42](../../assets/v6_retake_assets/director/dusk04/pairs/0042.png) ／ [薄暮から雲、月と窓へ F43](../../assets/v6_retake_assets/director/dusk04/pairs/0043.png) ／ [薄暮から雲、月と窓へ F44](../../assets/v6_retake_assets/director/dusk04/pairs/0044.png) ／ [薄暮から雲、月と窓へ F45](../../assets/v6_retake_assets/director/dusk04/pairs/0045.png) ／ [薄暮から雲、月と窓へ F46](../../assets/v6_retake_assets/director/dusk04/pairs/0046.png) ／ [薄暮から雲、月と窓へ F47](../../assets/v6_retake_assets/director/dusk04/pairs/0047.png) ／ [薄暮から雲、月と窓へ F48](../../assets/v6_retake_assets/director/dusk04/pairs/0048.png) ／ [薄暮から雲、月と窓へ F49](../../assets/v6_retake_assets/director/dusk04/pairs/0049.png) ／ [薄暮から雲、月と窓へ F50](../../assets/v6_retake_assets/director/dusk04/pairs/0050.png) ／ [薄暮から雲、月と窓へ F51](../../assets/v6_retake_assets/director/dusk04/pairs/0051.png) ／ [薄暮から雲、月と窓へ F52](../../assets/v6_retake_assets/director/dusk04/pairs/0052.png) ／ [薄暮から雲、月と窓へ F53](../../assets/v6_retake_assets/director/dusk04/pairs/0053.png) ／ [薄暮から雲、月と窓へ F54](../../assets/v6_retake_assets/director/dusk04/pairs/0054.png) ／ [薄暮から雲、月と窓へ F55](../../assets/v6_retake_assets/director/dusk04/pairs/0055.png) ／ [薄暮から雲、月と窓へ F56](../../assets/v6_retake_assets/director/dusk04/pairs/0056.png) ／ [薄暮から雲、月と窓へ F57](../../assets/v6_retake_assets/director/dusk04/pairs/0057.png) ／ [薄暮から雲、月と窓へ F58](../../assets/v6_retake_assets/director/dusk04/pairs/0058.png) ／ [薄暮から雲、月と窓へ F59](../../assets/v6_retake_assets/director/dusk04/pairs/0059.png) ／ [薄暮から雲、月と窓へ F60](../../assets/v6_retake_assets/director/dusk04/pairs/0060.png) ／ [薄暮から雲、月と窓へ F61](../../assets/v6_retake_assets/director/dusk04/pairs/0061.png) ／ [薄暮から雲、月と窓へ F62](../../assets/v6_retake_assets/director/dusk04/pairs/0062.png) ／ [薄暮から雲、月と窓へ F63](../../assets/v6_retake_assets/director/dusk04/pairs/0063.png) ／ [薄暮から雲、月と窓へ F64](../../assets/v6_retake_assets/director/dusk04/pairs/0064.png) ／ [薄暮から雲、月と窓へ F65](../../assets/v6_retake_assets/director/dusk04/pairs/0065.png) ／ [薄暮から雲、月と窓へ F66](../../assets/v6_retake_assets/director/dusk04/pairs/0066.png) ／ [薄暮から雲、月と窓へ F67](../../assets/v6_retake_assets/director/dusk04/pairs/0067.png) ／ [薄暮から雲、月と窓へ F68](../../assets/v6_retake_assets/director/dusk04/pairs/0068.png) ／ [薄暮から雲、月と窓へ F69](../../assets/v6_retake_assets/director/dusk04/pairs/0069.png) ／ [薄暮から雲、月と窓へ F70](../../assets/v6_retake_assets/director/dusk04/pairs/0070.png) ／ [薄暮から雲、月と窓へ F71](../../assets/v6_retake_assets/director/dusk04/pairs/0071.png) ／ [薄暮から雲、月と窓へ F72](../../assets/v6_retake_assets/director/dusk04/pairs/0072.png) ／ [薄暮から雲、月と窓へ F73](../../assets/v6_retake_assets/director/dusk04/pairs/0073.png) ／ [薄暮から雲、月と窓へ F74](../../assets/v6_retake_assets/director/dusk04/pairs/0074.png) ／ [薄暮から雲、月と窓へ F75](../../assets/v6_retake_assets/director/dusk04/pairs/0075.png) ／ [薄暮から雲、月と窓へ F76](../../assets/v6_retake_assets/director/dusk04/pairs/0076.png) ／ [薄暮から雲、月と窓へ F77](../../assets/v6_retake_assets/director/dusk04/pairs/0077.png) ／ [薄暮から雲、月と窓へ F78](../../assets/v6_retake_assets/director/dusk04/pairs/0078.png) ／ [薄暮から雲、月と窓へ F79](../../assets/v6_retake_assets/director/dusk04/pairs/0079.png) ／ [薄暮から雲、月と窓へ F80](../../assets/v6_retake_assets/director/dusk04/pairs/0080.png) ／ [薄暮から雲、月と窓へ F81](../../assets/v6_retake_assets/director/dusk04/pairs/0081.png) ／ [薄暮から雲、月と窓へ F82](../../assets/v6_retake_assets/director/dusk04/pairs/0082.png) ／ [薄暮から雲、月と窓へ F83](../../assets/v6_retake_assets/director/dusk04/pairs/0083.png) ／ [薄暮から雲、月と窓へ F84](../../assets/v6_retake_assets/director/dusk04/pairs/0084.png) ／ [薄暮から雲、月と窓へ F85](../../assets/v6_retake_assets/director/dusk04/pairs/0085.png) ／ [薄暮から雲、月と窓へ F86](../../assets/v6_retake_assets/director/dusk04/pairs/0086.png) ／ [薄暮から雲、月と窓へ F87](../../assets/v6_retake_assets/director/dusk04/pairs/0087.png) ／ [薄暮から雲、月と窓へ F88](../../assets/v6_retake_assets/director/dusk04/pairs/0088.png) ／ [薄暮から雲、月と窓へ F89](../../assets/v6_retake_assets/director/dusk04/pairs/0089.png) ／ [薄暮から雲、月と窓へ F90](../../assets/v6_retake_assets/director/dusk04/pairs/0090.png) ／ [薄暮から雲、月と窓へ F91](../../assets/v6_retake_assets/director/dusk04/pairs/0091.png) ／ [薄暮から雲、月と窓へ F92](../../assets/v6_retake_assets/director/dusk04/pairs/0092.png) ／ [薄暮から雲、月と窓へ F93](../../assets/v6_retake_assets/director/dusk04/pairs/0093.png) ／ [薄暮から雲、月と窓へ F94](../../assets/v6_retake_assets/director/dusk04/pairs/0094.png) ／ [薄暮から雲、月と窓へ F95](../../assets/v6_retake_assets/director/dusk04/pairs/0095.png) ／ [薄暮から雲、月と窓へ F96](../../assets/v6_retake_assets/director/dusk04/pairs/0096.png) ／ [薄暮から雲、月と窓へ F97](../../assets/v6_retake_assets/director/dusk04/pairs/0097.png) ／ [薄暮から雲、月と窓へ F98](../../assets/v6_retake_assets/director/dusk04/pairs/0098.png) ／ [薄暮から雲、月と窓へ F99](../../assets/v6_retake_assets/director/dusk04/pairs/0099.png) ／ [薄暮から雲、月と窓へ F100](../../assets/v6_retake_assets/director/dusk04/pairs/0100.png) ／ [薄暮から雲、月と窓へ F101](../../assets/v6_retake_assets/director/dusk04/pairs/0101.png) ／ [薄暮から雲、月と窓へ F102](../../assets/v6_retake_assets/director/dusk04/pairs/0102.png) ／ [薄暮から雲、月と窓へ F103](../../assets/v6_retake_assets/director/dusk04/pairs/0103.png) ／ [測定記録](../../assets/v6_retake_assets/director/dusk03/compare.json)

[独立審査](dusk03.md)　277コマで斜面が連続して暗くなり、42秒からの123区間の全てで月が画面上方へ。窓から書斎への接続を通しでも確認。

薄暮から雲、月と窓へ　[測定記録](../../assets/v6_retake_assets/director/dusk04/compare.json) ／ [独立確認](dusk04.md)
