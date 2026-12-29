# Dear Mars v6　35項目の変更前後と独立審査

[時刻別の検証](verification.md) ／ [全205回の画像・指摘・次の課題](README.md) ／ [担当](../design/team.md) ／ [実写と出典](../design/README.md) ／ [nanolizeの参照範囲](../design/nanolize.md)

## 映像での見え方

下のリンクは3列の比較で、左からv5、初回試写時のv6、修正後のv6。カメラの位置と動作の時刻のどちらを揃えたかは各画像の上部に記した。

| 章 | 見どころ |
|---|---|
| 1 | [銀の断熱材、翼と火星](../../assets/v6_retake_assets/A/02/comparison/01-2.png) ／ [消失点](../../assets/v6_retake_assets/A/02/comparison/01-3.png) |
| 2 | [穂と踏み込み](../../assets/v6_retake_assets/A/02/comparison/02-2.png) ／ [毛と革](../../assets/v6_retake_assets/A/02/comparison/03-1.png) ／ [握りと離手](../../assets/v6_retake_assets/A/02/comparison/03-2.png) |
| 3 | [斜面と夕暮れ](../../assets/v6_retake_assets/A/02/comparison/04-1.png) ／ [月の方向と雲](../../assets/v6_retake_assets/A/02/comparison/04-3.png) |
| 4 | [月光、ランプと顎](../../assets/v6_retake_assets/A/02/comparison/05-1.png) ／ [木目と筆記](../../assets/v6_retake_assets/A/02/comparison/06-1.png) ／ [図面と引出線](../../assets/v6_retake_assets/A/02/comparison/06-3.png) |
| 5 | [旋回中の点火](../../assets/v6_retake_assets/A/02/comparison/07-1.png) ／ [濡れた床と支持腕](../../assets/v6_retake_assets/A/02/comparison/08-1.png) ／ [上昇中の炎と蒸気](../../assets/v6_retake_assets/A/02/comparison/08-2.png) ／ [煙幕](../../assets/v6_retake_assets/A/02/comparison/08-5.png) |
| 6 | [砂と踏み跡](../../assets/v6_retake_assets/A/02/comparison/09-1.png) ／ [圧入と飛砂](../../assets/v6_retake_assets/A/02/comparison/09-2.png) ／ [宇宙服の布と着陸船](../../assets/v6_retake_assets/A/02/comparison/09-3.png) |
| 7 | [金面、ホースと金具](../../assets/v6_retake_assets/A/02/comparison/10-1.png) ／ [AURORAと火星](../../assets/v6_retake_assets/A/02/comparison/11-2.png) |

## 各改修の記録の読み方

以下の「左右」リンクは左が変更前、右が変更後。各テーマの最終比較から1組ずつ選んだ。初回試写後に撮り直した箇所は、静止画の判定に続いて動作を確認した連番の比較も含む。表の数値は各審査時のもの。上映版の値は時刻別の検証にまとめた。

比較には全件で nanolize の `lensfilm.compare` を使用。下表には各回で特に調べた手順や対象を示す。I14の補間は検出用で、最終映像にはI15の修正版を使った。独立審査205回の内訳は差し戻し170回と合格35回。4,028組のうち左右の画素に差がある組は3,824組で、同じ画像を別の着眼点から調べた場合を含む。

## 当初の10項目

| 対象 | nanolizeでの着眼点 | 変更前からの差 | 比較 | 独立審査 |
|---|---|---|---|---|
| I01 草と穂 | Blenderの焦点面・接触 | 刈り残しに見えた帯を消し、59,230本の風と倒れる時刻を揃えた。 | [左右](../../assets/v6_retake_assets/iterations/I01m/18.png) | [I01m PASS](I01m.md) |
| I02 マンモスと狩人 | 逆光の毛先と革の反射 | 耳の4房を短い8束に分け、輪郭の跳ねを13画素から1画素に。足首の余計な線を除いた。 | [左右](../../assets/v6_retake_assets/iterations/I02k/07.png) | [I02k PASS](I02k.md) |
| I03 槍を握る指 | 肌の反射・原寸露光 | 指に付いた白い粉状の反射と横斑を除去。指腹の照りと皺を分けた。向きはI23で再調整。 | [左右](../../assets/v6_retake_assets/iterations/I03v/09.png) | [I03v PASS](I03v.md) |
| I04 投擲 | 関節の軌道・別視点 | 離手直後に肘だけが折れ返る動きを修正。F689の露光中の屈曲面の振れを60.96°から3.89°に。 | [左右](../../assets/v6_retake_assets/iterations/I04j/23.png) | [I04j PASS](I04j.md) |
| I05 机と小道具 | craft・contact・proofs | 天板に木目と導管、傷、艶の差を付けた。紙束と台紙の厚みを作り、6面の浮きを解消。 | [左右](../../assets/v6_retake_assets/iterations/I05l/01.png) | [I05l PASS](I05l.md) |
| I06 月光と緑のランプ | 実寸・反射の分離 | 冷たい窓の縁と手元の暖色を分離。引き鎖41玉に穴と軸を作り、反射が二重に見える箇所を修正。 | [左右](../../assets/v6_retake_assets/iterations/I06k/06.png) | [I06k PASS](I06k.md) |
| I07 思案と筆記 | 照明分解・遮蔽 | 顎を支える指、肘から袖の向きをつなぎ、中指を横切る暗い帯を消した。 | [左右](../../assets/v6_retake_assets/iterations/I07n/23.png) | [I07n PASS](I07n.md) |
| I08 離床と煙 | 体積光・運動の照合 | 自重と燃料消費を含む上昇に変更。平たかった右の煙に濃い核と薄い縁を作った。 | [左右](../../assets/v6_retake_assets/iterations/I08n/04.png) | [I08n PASS](I08n.md) |
| I09 月の砂と宇宙服 | real・craft・grain・contact | 粉の溝を締まった底と崩れる縁に分け、画面中央を塞ぐ粒の割合を44.37%から23.91%に。 | [左右](../../assets/v6_retake_assets/iterations/I09g/01.png) | [I09g PASS](I09g.md) |
| I10 全7章 | lensfilm・線形光 | 火星の縁と月を横切る雲の切れ目を和らげ、比較84組で新たなRGB全成分の白飛びは0画素。 | [左右](../../assets/v6_retake_assets/iterations/I10/31.png) | [I10 PASS](I10.md) |

## 反射・接地と全編再生で見つけた箇所

| 対象 | nanolizeでの着眼点 | 変更前からの差 | 比較 | 独立審査 |
|---|---|---|---|---|
| I11 金面から火星 | 暗部と光路長 | 惑星の接線に沿う光の道のりから大気を計算。星の脇の1画素の輝度差がF489で22から1へ。 | [左右](../../assets/v6_retake_assets/iterations/I11m/01.png) | [I11m PASS](I11m.md) |
| I12 星・月・雲・窓 | light・comp・proofs | 窓の柱を横切る雲の光と遮蔽を分け、柱際で一瞬だけ現れた暗点を除いた。 | [左右](../../assets/v6_retake_assets/iterations/I12h/38.png) | [I12h PASS](I12h.md) |
| I13 遠ざかる槍 | 同時刻・線形光 | 毛皮を横切る黒い筋と革の照りの飛びを抑え、槍と牙の輪郭を残した。 | [左右](../../assets/v6_retake_assets/iterations/I13/01.png) | [I13 PASS](I13.md) |
| I14 空に出る黒い線 | 検出と補間試験 | 散乱光から線を推定して発生範囲を確認。上映には次のI15の修正原画を採用。 | [左右](../../assets/v6_retake_assets/iterations/I14/04.png) | [I14 PASS](I14.md) |
| I15 草の移植 | 形状・光線の交差 | 浮いた122枚と埋まった52枚の根を植え直し、空を横切る原因を取り除いた。 | [左右](../../assets/v6_retake_assets/iterations/I15/05.png) | [I15 PASS](I15.md) |
| I16 足跡の実寸 | 斜面の接地 | 靴型を各斜面に合わせ、左6歩目の溝間隔を39.88mmから33.95mmに。 | [左右](../../assets/v6_retake_assets/iterations/I16c/04.png) | [I16c PASS](I16c.md) |
| I17 ロケットの図面 | 実寸・印字と映り込み | 図面の全長の換算差を検出し、110.54mに対応する362 FT 8 INに訂正。 | [左右](../../assets/v6_retake_assets/iterations/I17/04.png) | [I17 PASS](I17.md) |
| I18 草原の入り | 同時刻の露光 | 空の粒と草の反射を接続。下端を走る線と手前に回り込む細い線を除いた。 | [左右](../../assets/v6_retake_assets/B/01/grass03/pairs/0371.png) | [I18c PASS](grass03.md) |
| I19 発射塔の壁 | 照明の比較 | 第5章のF17で面取り幅が消えたために出た横斑を修正。 | [左右](../../assets/v6_retake_assets/B/01/signal02/pairs/0017.png) | [I19b PASS](signal02.md) |
| I20 塔頂灯 | 遮蔽と輝度 | 鉄骨の隙間を灯りが通過するときの隣接フレームの最大輝度差を138.5から16.1に。 | [左右](../../assets/v6_retake_assets/B/01/marker03/pairs/0657.png) | [I20b PASS](marker03.md) |
| I21 散水と着水 | 水束と床の反射 | 10口の扇状の水を比較し、奥の折れ線を除去。着水後の跳ねと奥が透ける飛沫を分離。 | [左右](../../assets/v6_retake_assets/director/spray07/pairs/0156.png) | [I21g PASS](spray07.md) |

## 480p試写後の監督修正と全編のモデル・効果

| 対象 | nanolizeでの着眼点 | 変更前からの差 | 比較 | 独立審査 |
|---|---|---|---|---|
| I22 足音と視界 | 風とカメラの位相 | 穂に集まって見えた衝撃を、山と木を含む画面全体に6回伝えた。風は独立して継続。 | [左右](../../assets/v6_retake_assets/director/breeze01/pairs/0542.png) | [I22 PASS](breeze01.md) |
| I23 逆手 | 指節と手根骨の投影 | 手の甲を手前にして指先を柄の奥へ。F685で前腕の余分な折れを46.22°から18.43°に。 | [左右](../../assets/v6_retake_assets/director/inside03/pairs/0685.png) | [I23c PASS](inside03.md) |
| I24 月の方向 | 投影と雲の透過 | 月を星に対して固定。42秒以降の仰角を7.595〜7.604°に収め、雲の隙間に出た横帯も除去。 | [左右](../../assets/v6_retake_assets/director/moon04/pairs/0160.png) | [I24d PASS](moon04.md) |
| I25 製図 | 遮蔽と筆先の軌道 | 行き先のない直線を底面図の右上のF-1エンジンを指す引出線へ。注記の下線と接続。 | [左右](../../assets/v6_retake_assets/director/drawing02/pairs/0423.png) | [I25b PASS](drawing02.md) |
| I26 点火と金属 | 実寸の部品・発光時刻 | 旋回中に点火し、離床までの待ちを4.8秒短縮。配管、座金、ボルトの影を分離。 | [左右](../../assets/v6_retake_assets/director/launch05/pairs/0276.png) | [I26c PASS](launch03.md) |
| I27 水・炎・蒸気 | 距離別の合成 | 水と火花の前後関係、ノズルの暗部、橙の筋、白熱の中心を分離。支持腕直下の点状の黒つぶれを除去。 | [左右](../../assets/v6_retake_assets/director/plume07/pairs/0527.png) | [I27f PASS](plume06.md) |
| I28 上昇と煙幕 | 前景の透過率 | 噴流の筋を上昇中も残し、機体と一緒に煙の奥へ隠した。隠れた後の橙色の再出現を解消。 | [左右](../../assets/v6_retake_assets/director/curtain02/pairs/0683.png) | [I28b PASS](curtain02.md) |
| I29 書斎の接写 | 顔・布・ガラスの反射 | 眉の周囲の明るい帯を消し、額の陰影を戻した。親指と示指の高さ、甲と手首のくびれを分けた。 | [左右](../../assets/v6_retake_assets/director/bench07/pairs/0120.png) | [I29g PASS](bench07.md) |
| I30 AURORA | 噴口と噴流の投影 | サーチライト状の直線を消し、噴口から1m先の半値幅を0.92mから0.72mに。 | [左右](../../assets/v6_retake_assets/director/aurora05/pairs/0331.png) | [I30d PASS](aurora04.md) |
| I31 宇宙服の背嚢 | 金具と布の反射 | 蛇腹、受け座、工具面を立体化。F56の金具の強い照りを2か所計193画素から1か所23画素へ。 | [左右](../../assets/v6_retake_assets/director/visor05/pairs/0075.png) | [I31c PASS](visor04.md) |
| I32 船の銀箔 | 折れと反射の幅 | 大きな白い一枚板に見えた反射を、箔の折り返しを境に左右へ分けた。 | [左右](../../assets/v6_retake_assets/director/silver07/pairs/0095.png) | [I32f PASS](silver06.md) |
| I33 踏み跡と細砂 | 地形と粒の遮蔽 | 斜面の靴跡に重なった黒い穴を補修。比較用の旧G2892で暗部を708画素から2画素へ。 | [左右](../../assets/v6_retake_assets/director/visorSoil03/pairs/0020.png) | [I33b PASS](walkSoil03.md) |
| I34 遠景の群落 | craft._noise・風の位相 | 草の二重の風補正を外し、マンモスの背の上の黒帯を消した。株元には細い影を残した。 | [左右](../../assets/v6_retake_assets/director/sward04/pairs/0723.png) | [I34c PASS](sward03.md) |
| I35 夕暮れの斜面 | 日没と光の推移 | 追走から同じ草と風を引き継ぎ、黒い粒の帯を消した。木陰を残して月のカットまで連続して暗くした。 | [左右](../../assets/v6_retake_assets/director/dusk04/pairs/0103.png) | [I35c PASS](dusk03.md) |
