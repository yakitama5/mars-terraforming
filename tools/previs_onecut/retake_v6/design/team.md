# v6 の担当と検証の分担

[撮影の基準](../README.md) ／ [実写の参照先](README.md) ／ [変更前後と各判定](../reviews/README.md) ／ [Claude Code の作業記録](opus.md)

## 準備と改修

| 工程 | 担当 | 担当した範囲・確認先 |
| --- | --- | --- |
| 統合・撮影管理 | メイン | 変更ファイルと撮影待ちの分離、光学仕上げ、機材と露光の監査、比較台帳、試写室。Metalを使う撮影は[排他処理](../serial.py)と[実行履歴](../../assets/v6_retake_assets/cycles.lock)に集約 |
| 実写調査 | Astra 6.3 High　research | [nanolize](nanolize.md)、競技の投擲・製図・打ち上げ・細砂、[木槍の速度と腕の動き](arm-speed.md) |
| 光と物理量の照合 | Astra 6.3 High　optical_research、flight_audit | [窓と空](optics.md)、[別計算の条件](preflight.md)、[離床からの積分](flight_oracle.py) |
| 離手後の右腕 | Astra 6.3 Medium　throw_swing | [投げ切る肩、肘と手首の軌道](../scene02/extension_push.py)。[指の作業](../scene02/pinch.py)とは別の候補で検証し、組み込み時に同じ動作で再計測 |
| 草原・狩人 | Astra 6.3 Medium　prairie、grip、whip | [穂と接触](../../assets/v6_retake_assets/scene02/branch08/readme.md)、[上腕](../../assets/v6_retake_assets/scene02/crease03/README.md)、[掌と指](../../assets/v6_retake_assets/scene02/press10/README.md)、[離手](../../assets/v6_retake_assets/scene02/whip04/trials.md) |
| 書斎 | Astra 6.3 Medium　study | [家具と照明](../scene04/README.md)、[鎖の開口と可動域](../../assets/v6_retake_assets/scene04/fitChain02/I06k.md)、[筆記と袖口](../scene04/I07f.md) |
| 発射台・月面 | Astra 6.3 Medium　release、lunar | [着座・後退・離隔](../scene05/release_contact.py)、[粉体と靴底](../scene06/README.md) |
| 飛沫と締結部の断面 | Astra 6.3 Medium　release、stud_section | [放水と支持腕の接触計算](../scene05/deluge_bake.py)、[船の窓下の座金と太陽・補助光の遮蔽](../master/seat_section.py) |
| 効果音 | Astra 6.3 Medium　sound | [キュー、出所、ミックス](../audio/README.md)、[先行審査](../reviews/IFX.md)、[反復音の差し戻し](../reviews/IFX2.md)、[3歩目の再審査](../reviews/IFX3.md) |
| 完了条件を切り分けられる計算・検査 | Claude Code　Opus 5.6 | [処理ごとの採用範囲と試験](opus.md)。公開されていない原画やリグの値との照合はこの作業環境で行う |

## 独立審査

各改修につき、実装を担当していない Astra 6.3 High が別のコンテキストで判定する。[比較台帳](../reviews/README.md)の記号は対象と試行を表す。各回の原画、比較画像、判定、未確認の範囲を残す。複数の改修に同じ原画を使う場合は、別の欠点、形状、時刻を検査する。モデルやシェーダーを調べるために条件を一つ外した対照撮影は、単独の改善として数えない。

ゲートは[判定項目](../master/gates.py)と提出資料を固定してから、改善回の審査と分けて行う。Aは静止画と改修の証拠、Bは等速の試写、Cは本番の映像と連続性、Dは実際の音入り映像と監査、Eは両版と試写室。

追加撮影の散水は、review_spray（Astra 6.3 High）が[画面の角張りを指摘](../reviews/spray01.md)し、メインが放水時刻、膜、飛沫を作り直した。spray_steel（Astra 6.3 Medium）が描画に使う粒の吸収と[露光中の面の交差](../spray21/facet.py)を検証。着水計算、差し替え境界の検査、初動の感度を調べる積分は[Claude Code Opus 5.6](opus.md)に分担した。

## 480p の試写後に行った追加撮影

実装と審査のファイルを分け、Metal での撮影はメインが [共通のロック](../serial.py) に通した。監督が追加した要望には、上昇中の演出、見切れ際の造形、小物、腕や衣服の変形、画面に映る素材を含めた。

| 対象 | 分担と記録 |
| --- | --- |
| 監督修正と構成 | メインが[編集の時計・再現像](../director/README.md)と各章の採用範囲を管理。[全章の追加調査](artcheck37.md) は artcheck37（Astra 6.3 High） |
| 接近と投擲 | [風と衝撃](../breeze22/breeze.py)と[逆手](../inside23/README.md)。elbow33 と forearm35（Astra 6.3 Medium）が[右の肘](../elbow33/README.md)と[前腕](../forearm35/README.md)を修正 |
| 草原から書斎まで | メインが[遠い斜面](../sward37/README.md)と[月と雲](../moon24d/README.md)を担当。heritage38（Astra 6.3 Medium）が[第2〜3章の同一位置の再構成](../heritage38/README.md)を検査 |
| 設計台 | [筆圧と引き出し線](../drawing25/README.md)。[表面と袖](../bench29/README.md)、arrow34（Astra 6.3 Medium）による[矢先と外枠との間隔](../arrow34/README.md) |
| 地球の打上げ | service_bay が[油圧機構](../../../../docs/opening-previs/render-inputs.md#v6-発射台の油圧配管)を作成。メインが[機体への光、蒸気、炎と屈折](../ignition26/README.md)を統合。depth26 と opacity36（Astra 6.3 Medium）は[不透明物](../depth26/README.md)と[前景の煙](../opacity36/README.md)を検査 |
| 月面と探査船 | [背嚢と足跡](../life31/README.md)、cladding32・aurora30（Astra 6.3 Medium）が[銀箔](../cladding32/run.py)と[真空の噴射](../aurora30/run.py)を担当 |
| 音響 | sound（Astra 6.3 Medium）が[旋回から離床までの音の立ち上がりと減衰、原音と監査](../rescore/README.md)。採用動画の合成・パケット照合は [dub.py](../director/dub.py) |

担当の撮影前検査は実画像の判定とは区別した。別の独立審査者が元の連番と適用後の原板・試写を確認し、[改修記録](../reviews/README.md)から判定と比較画像を追える。

## 追加の質感・光・動き

| 対象 | 変更と検証の担当 |
|---|---|
| 追走と夕暮れ | hummocks48 が [地形に沿う14,094株の草](../hummocks48/README.md)を構成。メインが [夕暮れの明るさと月](../director/valley.py) を接続。 |
| 指、瞳、ランプ | knuckle40 の [筆記と袖口の接触](../knuckle40/README.md)、portrait41 の [眉とまぶた](../portrait41/README.md)。メインが [緑ガラス](../opal43/README.md) を調整。 |
| 水と床 | torrent39 の [飛沫の軌道と反射](../torrent39/README.md)、waterline49 の [実寸の水の投影](../waterline49/README.md) と [着水時の分裂](../spindrift52/README.md)。 |
| 噴射口と機体 | refinery51 の [ノズルと補給金具](../refinery51/README.md)、メインが [別々の噴流と同じ視線を横切る水・蒸気](../steam50/README.md) を計算。veiled47 の [煙幕の中の光源](../veiled47/README.md) を統合。 |
| 月面 | gasket45 の [ホース受け座](../gasket45/README.md)、メインが [左6歩目の粉の戻り](../settle46/README.md) を担当。 |
| 船体 | folds53 の [銀箔の長い折り目](../folds53/README.md)、メインが [真空での噴射の拡がり](../aurora30/freejet.py) を担当。 |

Astra 6.3 Medium が担当した各実装は、制作に関わらない別の Astra 6.3 High が [独立審査](../reviews/README.md)。個別の比較画像と不合格の理由も残す。

さらに union54 が[酸素ホースの上側継手](../union54/README.md)を、prairie55 が[夕暮れまで見える斜面の草](../grass55/README.md)を担当。同じ箇所の数値変更による反復を避けるため、前者は爪と工具面の形状、後者は草の元形状と風の時刻を変更した。

書斎では palm56 が[指の稜、窪み、荷重変化](../palm56/README.md)、cornea57 が[支給画像の瞳と角膜反射](../cornea57/README.md)を担当。メインが[棚の補助光と笠の干渉](../glass58/README.md)を調査し、3つを同一のテイクへ統合。

散水7番は jet59 が[噴口から水滴への移行と露光中の接触検査](../surf59/README.md)を設計し、メインが[新しい時計での組み立て](../glare59/measured.py)と[追加した飛沫の遮蔽](../waterline49/geometry.py)を担当。

左塔の[座金と六角頭](../bolts62/README.md)は bolts62、[ノズルの間から見える溝と旋回時の蒸気](../depth63/README.md)は depth63、[上昇時の巻き込みと光の階調](../steam50/README.md)はメイン。冒頭の[翼の根元と金帯から引かれる断熱材の折れ](../blanket60/README.md)は blanket60 が実装。

書斎の3回目の差し戻し後、thought64 が[顎を支える左指の運動](../thought64/README.md)、pressure65 が[定規を押さえる指の曲げと指腹](../pressure65/README.md)、portrait66 が[眉の生え際と上唇の色](../portrait66/README.md)を担当。メインが[定規の2方向の接写と窓の反射の検査](../still67/README.md)を加えた。

遠景の放水の検査から jet59 が [10口の投影と可視7口の分裂](../aerosol68/README.md)を、blanket60 が[冒頭で白い円形の反射が出る区画の短い折り返し](../tucks69/README.md)を追加した。

上昇中の白熱と支柱は3回の指摘を受けて、radiometry70 が[燃料の二重吸収を解消し光線の刻みを変更](../radiometry70/README.md)、streak71 が[火花の遮蔽を露光ごとに再計算](../streak71/README.md)。両者は別々の入力で比較し、メインが新しい散水、機体、光とまとめて再検査した。

冒頭の反射が2つの丸い山に見える点で、foil72 が[折れの向きと表面の照り](../foil72/README.md)を局所的に再設計。物体上の同じ折り目を追えるようにして、画面の端でも反射がつながらないかを検査する。

発射塔の合成については、aperture73 が[深度境界での点像と発光](../aperture73/README.md)を実装。メインが有効な原画と照合済みの撮影機の記録を保って[発射部分を再開する処理](../director/continue_flight.py)を担当。

左手はメインが[モデルの元の演技と新しい動きの照合](../still67/compare_pose.py)と[実際に撮影した指先の集計](../still67/readout.py)を実装。新しい運指を既存のポーズと照らし合わせると、左指の意図的な移動が誤差になっていた。原型を照合する間だけキーを戻し、再適用後の頂点列と照合前を全点比較する。

蒸気と散水が重なる箇所を fog74 が[距離別の光路に分離](../fog74/README.md)。前後の水束を一番近い距離で扱っていたため、明るい蒸気の上に出た点描を修正した。

[4回目の書斎の指摘](../reviews/bench04.md)には、thenar75 が[手首と親指の付け根](../thenar75/README.md)、fingers76 が[定規を送る指](../fingers76/README.md)、eyebrow78 が[眉の生え際](../eyebrow78/README.md)を担当。メインは[親指の関節の角度](../opposition77/thumb.py)を検討し、[新しい撮影用の組み立て](../still79/leader25.py)を行った。

- I29e の接写は bench05portrait が甲と親指を差し戻した。I29f の橈側の隆起は relief80、眉と額は brow82 が担当。主担当は[母指の運動](../rest81/README.md)、マスク投影、指先の保護範囲、[統合撮影](../still83/leader25.py)を担当。追走と薄暮の全長審査は sward04motion と dusk04motion が別々に実施。

- 額と眼窩に不自然な帯が出た試行を bench06portrait が差し戻した。主担当が[元の肌と受光を残す方法](../still86/follicle.py)に変更し、bench07portrait は撮影原画36枚、drawing03motion は製図までの動作と露光を確認した。発射の原板と物理は launch05motion、炎と煙の最終合成は plume07motion が独立して検査した。

## 監督修正後の独立判定

2026-12-29（日本時間）。全員Astra 6.3 High、実装担当と別の新しいコンテキストで審査。初回120秒版のA・Bの票と、カメラや音の時刻を変えた後の115.200秒版のA・Bの票を分けて保管した。

| 担当 | 審査と記録 | 判定 |
| --- | --- | --- |
| gate_a02 | [A02　静止画・モデル・反復と採用画像](../reviews/A02.md) | PASS 10/10 |
| gate_b02 | [B02　480p全長と動き](../reviews/B02.md) | PASS 10/10 |
| cinema01judge | [C01　720p・原寸と6境界](../reviews/C01.md) | PASS 11/11 |
| gate_d_audio01 | [D01　音声・同期・ライセンス](../reviews/D01.md) | PASS 9/9 |
| gate_e_cinema01 | [E01　両版・v5との比較と試写室](../reviews/E01.md) | PASS 5/5 |

各票は提出時のファイルをSHA-256で照合。最後の票を組み込んだ試写室と持ち運び用の一式はメインが[全4,032ファイルを照合](../../assets/v6_retake_assets/master_tests/bundle_check.json)し、展開後にもChromeとWebKitで再生した。音の実聴はモノラルで全長、左右の定位とピークは48kHzの数値で確認。劇場の音響装置による上映と、監督本人による採用は含まない。
