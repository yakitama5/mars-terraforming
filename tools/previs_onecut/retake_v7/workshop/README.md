# 第4章　窓辺の左手

[V7 の上映順と現像](../README.md#基本の編集から上映まで) ／ [採用版の海面差分](../ocean/CRADLE.md#採用版-cloth02)

V7の差し替えは章内F45〜177、通しG1429〜1561の133枚。先頭は画面端から指が入る前、末尾は紙に向けて手を返した後に取る。G1471（00:49.000）はF87。旧室内シーン内の `global_frame` は空と波の時計なので、編集には `G = F + 1384` を使う。

## 採用版 Cloth02

[Cloth02 の撮影と検査](cloth/README.md) では、Cradle01で確定した左手の演技とカメラを引き継いだ。Cloth01で袖の布目・折り目の陰影と毛束の反射を整え、Cloth02ではそのまま顔の材質の変化を約6割に抑えた。[顔の比較](../../assets/v7_retake_assets/workshop/Cloth02/face.png) は左からCradle01、採用版Cloth02、Cloth01。

上映には [Cloth02 の現像済み原画](../../assets/v7_retake_assets/workshop/Cloth02/plates/) と同じテイクの `mattes/`、`frames/`、`development.json` を使い、[対応する海面差分](../ocean/CRADLE.md) を一度だけ加える。比較用のCradle01とSupport02は独立して残している。

姿勢の根拠はCradle01の `proof3/` にある。Cloth02 では材質を変えた状態で本体・両袖口・製図用具を284時点で再測定し、以前のスレッド数による左右袖口の頂点順の違いも照合した。撮影用と検査用の幾何測定を `Cloth02/proof.json` の `checks` からたどれる。

[新旧の材質比較](../../assets/v7_retake_assets/workshop/Cloth02/comparison.mp4) は左がCradle01、右がCloth02。前後1コマを含む135コマを原寸の切り出しで並べている。原画133枚すべてで前景マットが一致し、左手の投影1,226,386画素のマット漏れは0。仕上げ側の `grade.source` でG1427〜1563の接続を確認し、`timing.workshop()` で採用版の測定票を照合した。

## 演技を確定した Cradle01

左示指の中節を曲げ、顎先を斜め下から受ける。母指は顎から約4mm離して奥へ引く。F87で顎先の輪郭から15mmの帯が見える割合は、比較版の4.4%から87.4%に増えた。手を下ろすときは母指を先に開き、F144〜152の手首の回転を最大3.30度から2.84度/コマに抑えた。F165以降で比較版、F173以降で支給V6の身体・袖・製図用具の形状へ戻る。

[原画と検査票](../../assets/v7_retake_assets/workshop/Cradle01/) はこのテイク専用。比較に使う原画は `Cradle01/plates/0045.png` 〜 `0177.png`、前景は同じテイクの `mattes/`、撮影票は `frames/` にある。[現像票](../../assets/v7_retake_assets/workshop/Cradle01/development.json) に通し番号、章内番号、原画・マット・撮影票のSHA-256を記録した。比較時は [Cradle01用の差分](../ocean/CRADLE.md) を一度だけ加える。

- [新旧の比較動画](../../assets/v7_retake_assets/workshop/Cradle01/window.mp4) は前後2コマを含む137コマ、1280×720、30fps、無音。左がSupport02、右がCradle01。両版とも対応する海面差分を適用した。最終の色調整前に[顎先の拡大](../../assets/v7_retake_assets/workshop/Cradle01/comparison.png)、[離手と製図](../../assets/v7_retake_assets/workshop/Cradle01/release.png)、[連続20コマの手首](../../assets/v7_retake_assets/workshop/Cradle01/transfer.png)も確認した。
- [リグ検査](../../assets/v7_retake_assets/workshop/Cradle01/proof.json) では284時点で指同士、手と顔・身体、製図用具との交差0。支持中の示指と顎の最短距離は0.300〜0.409mm。前腕の回転で左袖が紙に入るのを防ぎ、左肘の袖と紙面は最小0.548mm、袖口と前腕は最小1.248mm離した。
- 133枚すべてで、撮影と同じ自動スレッドの独立組み立てと撮影票の身体・左右袖口・鉛筆・定規の全署名と接触値が一致。5スレッド固定での検査は袖の細分後の頂点順が異なる。試写5枚の両袖で面の向きとつながりを比較し、同じ対応で全133枚の頂点番号を戻して座標・変換行列の署名一致を確認した。
- 掌・指の投影は累計1,226,386画素でマット欠落0。海面はG1429〜1561の133枚を焼き直し、他218枚は初版と同一。[海面検査](../../assets/v7_retake_assets/ocean/review02.json) で空・前景・暖色の変更と新規白飛びは0。仕上げ側の `grade.source` でG1427〜1563の接続も照合した。
- [コマ間の測定値](../../assets/v7_retake_assets/workshop/Cradle01/image_motion.json) ではF68〜130で画面上の移動と投影上の移動の差の中央値が手0.105、示指0.174、母指0.313画素。支持から製図までの前後に同一コマの連続はなかった。評価面の離隔と指定時刻の投影を検査し、軟部組織の圧縮や時刻間すべての接触は扱っていない。

### 再現

`tools/previs_onecut` で [Cradle01の手順](cradle/README.md) に沿い、CPUで対照と採用版を測定し、試写5枚、袖口の比較、残り128枚の順に撮影する。GPUは両方とも `retake_v6/serial.py` の排他を使用する。撮影済みの原画からは下記で現像、海面差分、比較動画を再現できる。

```sh
bash retake_v6/py.sh retake_v7/workshop/cradle/deliver.py
bash retake_v6/py.sh retake_v7/ocean/cradle_bake.py
bash retake_v6/py.sh retake_v7/workshop/cradle/window.py
```

## 前段の比較版 Support02

以下はV6から最初に撮り直した段階の記録。直下の `plates/` と `development.json` は比較に使用し、上映時は上記のCradle01を参照する。

### 演技と撮影

V6の `scene04/still86B` で使った人物と衣装、製図用具、照明、窓、カメラを再使用。F120の側面と窓側で試し、母指が首に近く見えた初案から支点を顎先に寄せた。母指と示指の指腹で下顎を受け、薬指と小指の第2関節を緩める。F87の手根制御骨のX軸は−21.51°から−17.18°。

- `chin_support.py` で前腕と手根の制御骨、5指の各3節を調整。手の骨は手根リグの回転転写を維持する。F129に前腕を動かし始め、F132から掌、母指と示指、中指、薬指、小指の順に力を抜く。前腕の長軸を先に紙面側へ回し、5次補間と四元数の球面補間でF173から元の製図へ戻す。
- `skin_bounce.py` で左手の腱、節の色、皮下散乱、細かな起伏を調整。伸縮する肌の座標で評価し、F45〜51に入れF147〜172に戻す。輪郭や指腹の位置は変えない。
- `capture.py` がV6の組み立てを呼ぶ。旧版の形状照合中のみ以前のキーへ戻し、V7の68チャンネルを照合してから露光する。右手、筆記具、カメラ、光源のキーは変更しない。
- `develop.py` は各時刻の人物マットとV6の現像処理を使う。比較用の原画は `assets/v7_retake_assets/workshop/plates/0045.png` から `0177.png` まで。各PNGは1280×720、30 fps、C/01/show/plates と同じ現像段階。

### 検品

Blender 5.3.1で制約と衣装を適用した状態を評価。F44〜180は1コマごと、離手から製図へのF125〜174はさらに1/4コマ刻みで計284時点を照合した。接触は指の頂点から頭・首の評価三角形への最短距離で見る。貫通を避けるため支持中も0.5 mm未満の微小な隙間を残す。

| 観察量 | V6 | V7 |
| --- | ---: | ---: |
| F45〜130 母指と顔の距離 | 21.519〜21.658 mm | 0.244〜0.281 mm |
| F45〜130 示指と顔の距離 | 0.187〜0.251 mm | 0.199〜0.318 mm |
| 手の非隣接三角形同士の自己交差、1時点の最大対数 | 19 | 0 |
| F129〜177 手の最大回転量 | 6.76°/コマ | 6.36°/コマ |
| F129〜177 示指末節の最大回転量 | 9.87°/コマ | 8.66°/コマ |
| F129〜177 母指末節の最大回転量 | 8.20°/コマ | 6.77°/コマ |

V7で手と身体、指同士の貫通は0。指節・手根の制約まで最小約1°の余裕。F173〜180は比較した65,489点のカメラ空間座標と左手ボーンの回転がV6と一致。手の移動量は回転と別に調べた。掌の最大移動は11.97から13.76 px/コマ、最大速度は0.66から0.73 m/s。計測値は `proof02/proof.json` 、各時刻の姿勢は `proof02/contacts.json` 、撮影側・窓側の輪郭確認は `proof02/motion.png` と `proof02/reverse.png`。

F68〜130の支持中は、掌と示指・母指の末節それぞれの投影位置の周辺でオプティカルフローを測定。映像内の移動と各部位の頂点重心の投影移動との差は、掌・示指・母指の順に中央値0.12、0.13、0.16 px、最大0.74、0.53、0.56 px。カメラに対して指が重なる離手中は、評価済みの形状とカラー連番で確認した。

### 撮影結果と引き継ぎ

2026-12-29に `Support02` の試写8枚と残り125枚をMetalで撮影。32サンプル、中央シャッター0.5コマ、GPUのOpen Image Denoiseを使用。撮影中の現像と確定時の現像は全133枚で一致し、画像署名はすべて異なる。

- 独立に組み立てた室内の身体・鉛筆・定規の頂点と変換行列が全露光の中央で一致。顔と指の最短距離は別経路の測定と最大差0.004 mm未満。左袖の折り返しと前腕は最小1.248 mm離れ、反転0。元の袖口縫い目の重なりは変位前後で同数。
- V6とカメラ・照明・室内の時計・鉛筆・定規・右袖の署名を照合。F173〜177では身体と左袖も一致。境界のF45、177はGPU再撮影による画素差がV6比で平均0.022、0.012階調（8 bit）。両側の元映像を含むF43〜179に同一コマの連続なし。
- `development.json` に対応するF・Gと原画署名、`image_motion.json` に接触と前後差を記録。同じ場所の `comparison.png` がV6・V7の同時刻比較、`release.png` がF129〜177の2コマごとの離手。中間コマの確認には `Support02/transfer.png` と `Support02/drafting.png` を使える。

V8でさらに寄る場合は、指腹が頬に触れたときの軟部組織の沈み込みを検討する。今回は接触部を保護し、顔そのものは変形していない。全編の映像・音声の結合、配布MP4の復号、Claude Codeによる独立試写は統括側の検証範囲。

### 再現手順

`tools/previs_onecut` で実行。支給のV4〜V6アセットと同じ版のBlender、書斎撮影用のMetal環境が必要。測定では既存ディレクトリを上書きしないため、再測定時は新しい識別子を使う。撮影の実行はV5・V6と共有する排他経由。撮影中に設定変更があれば新しいテイク名を使用する。

```sh
blender -b --factory-startup --disable-autoexec -t 6 --python-exit-code 1 -P retake_v7/workshop/motion_probe.py -- control86 --full --original
blender -b --factory-startup --disable-autoexec -t 6 --python-exit-code 1 -P retake_v7/workshop/motion_probe.py -- proof02 --full
bash retake_v6/py.sh retake_v7/workshop/motion_sheet.py control86
bash retake_v6/py.sh retake_v7/workshop/motion_sheet.py proof02
bash retake_v6/py.sh retake_v7/workshop/proof.py control86 proof02
blender -b --factory-startup --disable-autoexec -t 5 --python-exit-code 1 -P retake_v7/workshop/inspect_rig.py -- --native
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/workshop/run.py Support02 "frames:87,120,144,153,162,172,56,69"
bash retake_v6/py.sh retake_v7/workshop/develop.py Support02 56,69,87,120,144,153,162,172
bash retake_v6/py.sh retake_v7/workshop/review.py proof02 --take Support02 --frames 56,69,87,120,144,153,162,172
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/workshop/run.py Support02 "frames:45..177"
bash retake_v6/py.sh retake_v7/workshop/develop.py Support02 45..177 --deliver
bash retake_v6/py.sh retake_v7/workshop/review.py proof02
```
