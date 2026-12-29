# Cradle01　顎を受ける示指

[書斎の撮影順](../README.md) ／ [上映用の材質と原画 Cloth02](../cloth/README.md) ／ [採用版の海面差分](../../ocean/CRADLE.md#採用版-cloth02)

第4章F45〜177（G1429〜1561）の独立テイク。Support02 の母指と示指の対向を解き、曲げた示指の中節の背で顎先の斜め下を受ける。母指は少し奥に引く。奥側の3本の屈曲と開きに差をつけ、手を下ろす前に母指を逃がす。手首の制御は前腕と掌に分けた。F165以降でSupport02と一致する。

## 照合

測定と撮影を `assets/v7_retake_assets/workshop/Cradle01/` に集める。`proof.json` は判定と個別の検査票の署名、`jaw.png` は原版と同じカメラで測った顎先の可視域。示指との最近接点の上35mmから下10mm、顔の投影輪郭の左端15mm以内を測る。数値はその帯の可視率で、顔全体に占める比率は示さない。

- `proof3/contacts.json` と `proof3/elbow.json` でF44〜180の整数、F125〜173.75の0.25コマ刻みを重複を除き284時点照合する。`proof3/arm.json` ではF45〜177の全整数コマで別途、手と製図用具、袖口の折り返し、頂点の署名を照合する。
- `proof/` は左袖の補正前、`proof2/` は人物の移動を追わずF87で紙面に0.08mm入り、後半の袖口に自己交差が出た不採用の実験。`proof3/` は描画時の身体から見た紙面を使い、紙から12mm以内の左袖のみ持ち上げる。肘の骨は動かさない。`proof3/cloth.json` は補正前後の同一姿勢で面の向きと、袖以外の頂点の不変を調べる。
- `proof3/subframe.json` は整数の133コマを除く151時点にも袖と筆記具の別経路の検査を加えた記録。合計284時点で、左右の指と筆記具、顎と示指、前腕と袖口に交差や面の反転はない。左肘と紙面の最小距離0.548mm、左袖口と前腕は1.248mm。肘の骨の中心はV6との照合15時点で最大差0.004mm未満。
- `proof3/motion.png` が撮影側、`proof3/reverse.png` が反対側からの投影検査。`motion.mp4` は頭部、左腕、手のみの無音・30fpsのカメラ投影で、下部は手首の1コマあたりの回転角。F60〜177の118コマを再復号した。`comparison.png` は共通の現像を経たSupport02と同時刻の比較。

F87の顎先の帯の可視率は4.4%から87.4%。保持中は示指中節から顎まで0.300〜0.409mm、母指先は3.731〜4.418mm。F144〜152で手首の回転の最大値は3.30度から2.84度に下がる。F156〜157の弧では、示指の画面位置の二階差分の最大値が1.94から2.75画素/コマ²に上がる。速度はF154〜158で6.40、5.85、5.36、5.65、6.86画素/コマと連続する。

## 袖口の再現性

両袖口のメッシュは前腕の細分面に追従する。Blender 5.3.1 でCPU検査の5スレッド固定と撮影の自動設定を切り替えると、細分後の袖口で頂点番号の順だけが変わり、座標の列と変換行列を保存順で比較する署名に差が出た。右袖は8,160点のうち4,076点、左袖は6,864点のうち3,428点が別の番号になる。

1. F67、87、135、148、158の5枚で、同じ室内をWorkbenchとCyclesの各設定で評価した。2つのスレッド設定で変換行列と座標を照合し、頂点対応を求めた。座標で照合した頂点は重複を含まず完全に一致した。右袖16,000面、左袖13,376面の三角形を同じ頂点番号に戻し、表裏を保って比較した。両袖・5コマ・2設定の20件すべて一致した。参照先は `proof3/order.json` と `proof3/order.npz`。
2. この対応を全133コマに同じまま適用し、左右の変換行列と座標の署名を5スレッドの検査票と照合した。全件一致を `proof3/permutation.json` に記録した。
3. `proof3/automatic.json` に撮影と同じ自動設定で組み直した133コマの接触検査と署名を保存した。撮影票とは頂点を並べ替えずに `knuckle40` の全項目を照合する。

計測は評価面における指定時点の近接距離。指と顎の軟部組織の圧縮や連続時刻すべての衝突判定は含まない。顎への接点は前下方を向く面にあり、母指は浮かせる。机の検査は机・紙の範囲に投影した頂点の高さを使う。袖口の三角形のつながりを直接再検査したのは上記試写5枚。全コマの投影検査は、中央露光時の掌と指の投影が前景マットに含まれることを調べる。前景には人物のほか家具も含まれる。

## 再現

`tools/previs_onecut` から実行する。支給のV4〜V6資産とSupport02の照合票・原画が必要。既存の測定結果を上書きしないため、最初の2行は検査先が空のときに限る。撮影はV5・V6と共有する排他で行う。

```sh
blender -b --factory-startup --disable-autoexec -t 5 --python-exit-code 1 -P retake_v7/workshop/cradle/precontact.py -- proof --full
blender -b --factory-startup --disable-autoexec -t 5 --python-exit-code 1 -P retake_v7/workshop/cradle/probe.py -- proof3 --full
bash retake_v6/py.sh retake_v7/workshop/cradle/check.py
blender -b --factory-startup --disable-autoexec -t 5 --python-exit-code 1 -P retake_v7/workshop/cradle/subframe.py
bash retake_v6/py.sh retake_v7/workshop/cradle/check.py
bash retake_v6/py.sh retake_v7/workshop/cradle/motion.py
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/workshop/cradle/run.py
blender -b --factory-startup --disable-autoexec -t 5 --python-exit-code 1 -P retake_v7/workshop/cradle/cuff_probe.py -- counts5
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P retake_v7/workshop/cradle/cuff_probe.py -- countsAuto
bash retake_v6/py.sh retake_v7/workshop/cradle/cuff_compare.py
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P retake_v7/workshop/cradle/automatic.py
bash retake_v6/py.sh retake_v7/workshop/cradle/check.py
bash retake_v6/py.sh retake_v7/workshop/cradle/compare.py
bash retake_v6/py.sh retake_v6/serial.py python3 -B retake_v7/workshop/cradle/remaining.py
bash retake_v6/py.sh retake_v7/workshop/cradle/deliver.py
bash retake_v6/py.sh retake_v7/ocean/cradle_bake.py
bash retake_v6/py.sh retake_v7/workshop/cradle/window.py
```
