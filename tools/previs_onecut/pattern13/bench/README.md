# 光源から工房へ

30 fpsの上映番号GをBlenderフレームに直接対応させる。1単位は1 m。仕上げの解像度は1280×720で、試写は主に640×360を使う。

## 区間と座標

| 区間 | カメラ | 被写体 |
| --- | --- | --- |
| G1621〜1710 | `sea.orbit` から `lantern.lantern_camera` | 船体に固定したガラス灯。立ち上がる気流と光は `combustion` |
| G1711〜1770 | `bench.workshop` から `look.framing` | 同じ気流を受けた蜜蝋、手と両凸レンズ |
| G1771〜1890 | 同じカメラとセット | 着座した老天文学者が灯に透かして検品 |
| G1891〜2010 | 同じカメラとセット | 研磨皿、布、組立中の鏡筒。手前の柱へパン |
| G2011〜 | `window` 側から `tracking.track_window` を継続 | `room.build_room` が同じ工房を組み立てる |

工房は+Xが撮影開始時の画面右、−Yが手前、床Z=0、天板Z=0.78。窓の中心方向は+Xと+Yの間。柱で画面が覆われる間に机での作業から窓辺での観測へ移る。船と室内の空間の切替は、画面いっぱいに炎の見えるG1710とG1711の露光の間に置いた。

### 光学

`glass.py` は直径78.4 mm、両面の曲率半径193 mm、研削面幅4.75 mm、屈折率1.52の手磨きガラスを作る。厚肉レンズの近似焦点距離は187.93 mm。気泡と縁を実寸で作り、研削面に微小な拡散、光学面に弱い色分散を加える。

新05では `reflection.py` が手前の研削面を炎が通る間と、実炎と拡大像が左右に分かれる間に、同じ蝋燭を透過光線専用に副露光する。両球面への入出射をたどり、角度と距離を調整する。レンズの右移動に合わせて拡大像の位置と倍率を変えるのは撮影上の演出。明かりを室内に追加せず、影と照り返しは実物で計算する。

新06では `action.inspection` が眼と炎の間でレンズを傾ける。透過した正立拡大像が左縁を通り切るまで倍率を保ち、手を返してから小さな鏡面反射を別に見せる。数画素になる反射には `highlights.py` で界面の法線と撮影機からの光線を使い、映る芯、気化層、蝋の縁を補う。`scratches.py` はガラス上の細い摺り目に一度だけ斜光を拾う。天文学者の顔と眼は共通の `people`、目線と体の運びは `player`、指先・爪・掌は `hand` と `polish`、手根と袖口の曲げは `cuff` と `linen` が担当する。

新07ではレンズを木皿の研磨砂に水平に置き、回転の中心をわずかにずらした布で磨く。`detail.py` は指の皮膚と爪床、紙端の反りと光学図に使う。鏡筒は口金にガラスを寄せるところまでを見せ、柱の裏で組み立てる時間を省く。

## 撮影と検証

`tools/previs_onecut` で共用の直列実行を使う。各テイク名は条件やコードの変更ごとに新しくする。通常の撮影条件や現像は `pattern13` 共通の手順に従う。

```sh
python3 -B retake_v6/serial.py /Applications/Blender.app/Contents/MacOS/Blender -b -t 6 -noaudio --factory-startup --python-exit-code 1 -P pattern13/film.py -- Bench OpticianA bench.workshop 1711..2010 --width 640 --samples 16 --blend
bash retake_v6/py.sh pattern13/bench/proof.py OpticianA 1711..2010 --movie
bash retake_v6/py.sh pattern13/bench/review.py OpticianA
bash retake_v6/py.sh pattern13/bench/readability.py OpticianA
bash retake_v6/py.sh pattern13/bench/seams.py TrialA 1620 2025 --sea VoyageA --bench OpticianA --window ObservationA
python3 -B retake_v6/serial.py /Applications/Blender.app/Contents/MacOS/Blender -b -t 6 -noaudio --factory-startup --python-exit-code 1 -P pattern13/bench/audit.py -- GeometryA --full-mesh
bash retake_v6/py.sh pattern13/bench/review.py GeometryA --contacts
bash retake_v6/py.sh pattern13/bench/sight.py GeometryA OpticianA
```

- `proof.py` は原画のSHA-256と撮影票を照合して30 fpsの音声なし試写を作り、実時間で全コマ復号する。比較は `--movie` の代わりに `--before` と同じ区間の旧テイク名を指定する。
- `review.py` は画面内の高輝度部とコマ間の移動を記録する。反射と拡大像の種類や可読性は比較画像と動画で判断する。
- `readability.py` は `bench.workshop` のレンズ行列を使い、外接円筒の画面内投影率、縁の明暗差、単純な薄レンズモデルによる焦点のずれを計測。内外の暖色の高輝度部が左右に分かれた区間を記録する。`secondary_active` は副露光を有効にしている区間を示し、反射像との重なりを含む。
- `seams.py` は共通現像の上で `Sea`、`Bench`、`Window` を実際の露光のまま接続する。3つのテイク名は同一画寸で指定する。前後3コマの一覧と、全コマの輝度・色・差分・上映時計を出力する。
- `audit.py` は変形後の皮膚面とガラス、指と皿、左右の手の接近、長衣と机、手首の到達倍率を調べる。`eyes` は瞳から炎への直線がレンズ主平面の内側を通るかを記録する。屈折像の鮮明さは別途原画で確認する。
- `sight.py` は両球面の屈折をたどり、瞳から出る光線が炎の中心に到達できるかを数値的に探索する。採寸票では炎の公称中心、撮影票ではそのコマで揺れた光源を使う。`point` は20 µm以内、`flame` は6 mm以内に達した結果で、解を得られない場合にも視認不能を断定しない。`open` はまばたきの閉じ量が61%未満の区間。
- 指腹の接触は0 mm近傍を狙い、数十µmの負値は指腹の圧縮として扱う。砂の高さは粒ごとの凹凸を除いた平均面、皿と胴の検査は保守的な外接形状に基づく。両手間の最短値は近傍の皮膚頂点を間引いた標本値。
- `bench.fire`、`room_test`、`hands_test` は個別確認用。上映用の船と工房は表のモジュールで組み立てる。

原本は既存のTripo革張り鏡筒FBXとパターン13の老天文学者8K FBXおよびウェイト参照用FBX。手の接触、透明材、発光体、旋盤加工品は撮影寸法に合わせてBlenderで造形する。原本、試写、保存したBlenderセットはGitへ追加しない。
