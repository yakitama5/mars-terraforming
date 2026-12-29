# 00:34　右の投げ手を内向きに直す

2026-12-28。Scene 2 の F は1始まり、カメラは本編。監督指定どおり撮影済みの腕の位置と柄を保ち、右手だけを逆手にした。撮影用ソースはこのディレクトリ内、測定記録は [inside23qa](../../assets/v6_retake_assets/scene02/inside23qa/)。

## 再現

P は tools/previs_onecut。既存の直列撮影の排他内で P から実行。テイク名は未使用のものを指定。カンマ列と単独範囲を混ぜない。フレームの桁・保存形式、Metal 検査は scene02/run.py のまま。共通の scene02/plate.py を読み込み、設定1234で右腕に関する最後の処理 extension_cuff_fix.settle の直後に追加する。各テイクの inside_*.py が追加ソースの写し。上書き撮影時に一致しない場合は止める。

~~~sh
python3 -B retake_v6/inside23/run.py inside23eExample 579,639,655,675,676,685,687,688,689,690 final
python3 -B retake_v6/inside23/polish.py inside23gExample 578,579,639,655,675,676,685,687,688,689,690,694,700,706 final
~~~

- **e** は run.py → plate.py → reverse_hold.py（7f9d08af）。右手の末節を石突側が示指・母指になるよう半回転。中心から軸方向へ5.27mm動かし、革巻きの凹凸に合わせた。握りを10°傾け、手根から前腕の曲がった芯線に沿ってねじりを分配する。閉じた形と49個の形状キーに同じ局所変換を使い、柄・石刃と肘・腕の骨のキーは変えない。手のみの画面進入はF579。F721も手の向きの差が残り最大6.82px。e は比較用。
- **g** は polish.py → finish/plate.py。e の回転に recoil.py（ef56c6d2）でF690〜706に16段の回内を追加し、開放後の手を旧姿勢へ戻す。burnish.py（d230e5fa）は第2走者の槍と肌、肩の革・毛皮だけのPBR。F655で柄位置の投影が約0.53px/mm。細かい毛穴だけに頼らず木理、巻き紐の山と谷、石の割れ面、前腕の乾きと土、起毛の方向に異なる色・粗さ・反射・凹凸を設ける。画面座標を使わず変形前のmm座標に固定。既存の法線を維持し、発光や形状変位を加えない。3.1〜5.7mで寄り用の効果を落とす。穂側はF578から入るので、**本編候補はF578〜706**。
- 実写と指導資料は [TrackWired](https://www.trackwired.com/blog/training-tips/grip-hold-techniques-for-throwing-javelin-fork-grip-vs-finnish-grip-vs-american-grip)、[インド陸連の握り実例](https://indianathletics.in/wp-content/uploads/2020/05/SAI-AFI-Online-Coaching-Course-Javelin-Basics.pdf#page=7)、[Special Olympics の指の対向例](https://specialolympicswisconsin.org/wp-content/uploads/2024/10/Athletics-Coaching-Mini-Javelin.pdf#page=2)の公開検索情報と[既存の動作資料](../design/README.md)を参照。競技用の実演から示指・母指の対向と後端側で支える向きを採用。写真の直接取得と動画の新規解析は行っていない。

## CPU照合

Pから背景 Blender のみを直列に使う。キャッシュは右手と腕の評価用で、照明・カメラ・植生の撮影原板には使わない。撮影は必ず上の専用入口から旧 stage.blend を開く。

~~~sh
I=retake_v6/inside23
bash "$I/bg.sh" cache --push --elbow
bash "$I/bg.sh" base
bash "$I/bg.sh" measure eaudit 10 5.27 .039 -1 audit
bash "$I/bg.sh" measure final 10 5.27 .039 -1 exit
bash "$I/bg.sh" rays old final
bash retake_v6/py.sh "$I/chart.py" final
bash "$I/bg.sh" border
bash "$I/bg.sh" probe2
~~~

- eaudit/check.json はF578〜721の毎コマ、F673〜679の1/8、F685.75〜690.03125の1/64、F687.95703125〜688.0625の1/256を合わせた477標本。右手・前腕と柄の交差0。自己交差はF591の右肘2面対。details.log の orig と g で同じ三角形。手の変更範囲は芯線座標287mm未満、該当する肘の頂点は338.7〜344.9mm。未使用の画面外のリグではF575以前にも交差がある。観察区間外に広げて使わない。
- 0.5mm未満に近接した三角形重心の面積を集計。F688 示指29.26、母指16.74、掌0.58mm²。最初に0となる標本は示指F688.03515625、母指F688.015625、掌F688.00390625。離手開始と柄の飛翔軌道は原板どおり。接触面の変化で近接判定の時刻は旧版とわずかに異なる。
- finish_border/edge.json はF577〜721の145標本。右手・前腕と上腕や衣装・体幹の非隣接三角面交差0。F706〜721で旧版との差は対応頂点の投影で最大0.00012px未満。probe2/lod.json ではF577に変更対象の投影点0、F578は槍4,264点、F579から投げ手が映る。F700の肌と槍の最短距離7.52m、8.11m。probe2/inside.json の材質は木9,887・紐10,250・石4,096・肌16,907・肩22,676頂点、掌マスクへの重なり0。全ノードのリンク有効。
- visibility.png は1280×720の実カメラ行列で各画素中心から右腕・柄への最初の交差を分類。上段が従来、下段が変更後。赤が爪、橙は四指末節の広めの領域（静止時 y>16mm、z<5mm）、黄は母指側、緑は手背側。顔や衣装の追加遮蔽、被写界深度、モーションブラーを含まない。d は手根のウェイト調整前の比較用。物理検査は標本時刻に限る。最終の見え、質感や物理的な照明、実際の露光・ブラーは主担当の撮影で確認する。

[集計](../../assets/v6_retake_assets/scene02/inside23qa/summary.json) ／ [比較図](../../assets/v6_retake_assets/scene02/inside23qa/final/visibility.png)。final/check.json の離手・回内を含む434標本で柄交差・自己交差・再近接0。F591の既存肘交差はこの追加試験の時刻外。F639・655・675・685で爪の投影26/129/134/79→全0画素。四指先側の広い領域は137/814/741/370→1/11/6/0画素。F687では側縁27画素、F688は指を開くので爪18画素。F685の投影データは回内前で同じ形状のeauditを使用。再実行時はF685を直接測定するよう exit に追加したので435標本。集計は `bash retake_v6/py.sh retake_v6/inside23/result.py`。
