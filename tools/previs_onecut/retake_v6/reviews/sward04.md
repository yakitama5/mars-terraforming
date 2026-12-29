# I34c　投擲と草原の連番審査　2026-12-28

CUT sward04: PASS | G1049で手と柄が離れ、槍が毛並みから分かれて牙の先を抜ける。G1066〜1086で丘の穂に二重像がなく、マンモスの腰の照りが段階的に広がる。

主題は槍を放つ狩人と逃げるマンモス。G917〜1084の全168枚を幅240pxで順に確認した。[接近](../../assets/v6_retake_assets/reviews/sward04/917.png) ／ [追走](../../assets/v6_retake_assets/reviews/sward04/959.png) ／ [引き腕](../../assets/v6_retake_assets/reviews/sward04/1001.png) ／ [離手から俯瞰](../../assets/v6_retake_assets/reviews/sward04/1043.png)。[初回Cと今回の33組](../../assets/v6_retake_assets/reviews/sward04/pairs.png)は各組左が初回。以下の座標は720p左上原点。

## 追走と離手

- [G921](../../assets/v6_retake_assets/director/sward04/after/0921.png)で腹の下から見上げた毛先が右の光に抜け、[G929](../../assets/v6_retake_assets/director/sward04/after/0929.png)で脚の毛束と土煙に分かれる。[狩人の靴](../../assets/v6_retake_assets/reviews/sward04/boot.png)はG998で前足と影の間に隙間があり、G999で踵が影に重なる。[マンモスの後脚](../../assets/v6_retake_assets/reviews/sward04/feet.png)はG1017〜1019で手前の脚が影から離れ、G1021に戻る。[次の踏み込み](../../assets/v6_retake_assets/reviews/sward04/tread.png)で砂が残っている間に反対側が上がる。接地と遊脚を読み分けられる。
- [握り](../../assets/v6_retake_assets/reviews/sward04/hold.png)と[振りかぶり](../../assets/v6_retake_assets/reviews/sward04/throw.png)で右手の甲と指の付け根が柄を覆う。指先の列や爪はカメラ側に見えず、前腕から手首にも余分な折れがない。[G1044〜1052](../../assets/v6_retake_assets/reviews/sward04/release.png)で肘が先行し、G1048の手と柄は流れて重なる。G1049で空が開き、手は前下方へ抜ける。個々の指が開く瞬間は露光ぶれで判別できない。[別角度の検査](inside03.md)も参照。

## 草と毛皮

- [G1066〜1086の斜面](../../assets/v6_retake_assets/reviews/sward04/join.png)で白い裸地と黒い帯は再発していない。[混合前の原板](../../assets/v6_retake_assets/reviews/sward04/plates.png)は左がsward37D、右がorchard38F。追加21,157株は両系統と第3章で位置ハッシュが一致し、位相補正は0。G1067〜1081の15組で x=700〜1119、y=110〜199の原板間RGB絶対差は各コマ平均1.28〜1.52、95百分位3〜4階調。穂の向きと房の抜けが一致する。
- x=675〜1189、y=108〜209を隣接コマ間でLucas–Kanade法により往復追跡。往復差0.5px未満の136〜200点で、移動の中央値はG1084・1085・1086に向け順に（−2.18, −0.65）、（−2.57, −0.58）、（−2.67, −0.57）px。カメラの動きを含む。風の実速度は分離していない。G1085から[dusk04](../../assets/v6_retake_assets/director/dusk04/after/1085.png)に移っても穂の流れが途切れない。
- [腰を追った原寸比較](../../assets/v6_retake_assets/reviews/sward04/hip.png)は各組上が初回C、下が今回。[480pの復号画](../../assets/v6_retake_assets/reviews/sward04/film.png)でも腰の毛が明るくなる一方で、肩の陰は深くなる。G1076〜1086で中心（735−5×経過コマ, 311）の20px四方を追うと、8bit表示輝度（0.2126R＋0.7152G＋0.0722B）の平均は70.4から83.2へ一方向に変化し、隣接差は最大1.9。背の細い毛と肩の毛束に照りが分かれ、硬い反射が胴全体を走る印象はない。槍と牙が重なる間も柄は一本に見える。

## 照合と限界

[撮影記録](../../assets/v6_retake_assets/director/sward04/light.json)と旧新各168枚・入力原板のハッシュ、[比較記録](../../assets/v6_retake_assets/director/sward04/compare.json)と33組のハッシュを照合。左右の画素は全組一致。記録上の描画時間は追走165枚で1,982.62秒、受け渡し18枚で217.89秒。前回の抜粋18枚と同じGの今回のRGB平均絶対差は最大0.049階調未満。

[試写3本](../../assets/v6_retake_assets/director/sward04/joins.json)と[音付き2本](../../assets/v6_retake_assets/director/sward04/sound.json)はG887〜1114を全復号。各228枚すべて固有、30fps、7.6秒、PTSは0から512刻み、時基1/15360、BT.709行列。単画854×480、左右比較1708×480。[新版の復号抜粋](../../assets/v6_retake_assets/reviews/sward04/decoded.png)はG888〜1101の3コマごと。音付き新版のG1084〜1086に入る隣接RGB平均絶対差は8.84、8.79、8.76。

独立判定は連番と復号画による。GPU・Blender・外部送信なし。実時間指定で復号したが、音と同時の等速視聴、別角度のメッシュ再計測、槍と胴の実距離、最終720p圧縮版は未確認。次は通しでG1048の離手と音、G1085以降の毛艶と夕景の連続性を確認する。

VERDICT: PASS 1 / 1
