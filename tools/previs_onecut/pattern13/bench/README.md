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

新05では卓上の蝋燭を一本だけ使う。灯具から引いた直後は実際の炎が見え、左から右へ凸レンズの縁を横切らせる。工房が見え始めると、左に燭台の金属風防に反射した小さい像、右にガラスの両球面を通る正立の拡大像が並ぶ。`reflection.py` は風防の磨いた錫面、飾り縁と真鍮の支持金具を作る。光源と平面鏡による虚像の位置の差を `SHIFT` で指定し、両者の垂直二等分面上に反射面を置く。像の大きさと位置は両凸レンズの曲率、手の軌道、反射板とカメラの位置で決まる。

新06では `action.inspection` が眼と炎の間でレンズを傾ける。手首を回して右眼の前を空け、面の摺り目を見つけて一拍止まる。透過した正立拡大像が左縁を通り切るまで倍率を保ち、手を返してから小さな鏡面反射を別に見せる。数画素になる反射には `highlights.py` で界面の法線と撮影機からの光線を使い、映る芯、気化層、蝋の縁を補う。`scratches.py` はガラス上の細い摺り目に一度だけ斜光を拾う。`highlights.Updraft` は上昇する微粒子の濃度場に吸収と一回散乱の近似を与える。天文学者の顔と眼は共通の `people`、目線と体の運びは `player`、指先・爪・掌は `hand` と `polish`、手根と袖口の曲げは `cuff` と `linen` が担当する。

新07ではレンズを木皿の研磨砂に水平に置き、回転の中心をわずかにずらした布で磨く。`support.py` で左中指と爪に同じ関節の回転を渡す。置く間は親指と人差し指が支え、皿上では中指を添えてから離す。`audit.py` は変形後の手とレンズ、皿、布、反対の手を採寸する。`detail.py` は指の皮膚と爪床、紙端の反りと光学図に使う。磨いたレンズは左手のまま鏡筒の下受けへ差し下ろす。G1985の着座を見せ、手前の柱で留め環の取付と窓際へ移動する時間を省く。ここでカメラは玉を中心に回り、図面が大きく透ける斜めから開口が見える角度へ寄る。`rays.py` の `mouth` はG1985〜1993の各コマでガラス前面の720点から光線を逆算し、両球面を通るうち何本が32 mm奥の直径65 mmの円内へ向かうかを示す。レンズの向きと撮影角度の比較用で、指・金具の遮蔽や反射の見え方は原画と試写で判断する。

## 撮影と検証

`tools/previs_onecut` で共用の直列実行を使う。各テイク名は条件やコードの変更ごとに新しくする。通常の撮影条件や現像は `pattern13` 共通の手順に従う。

```sh
python3 -B retake_v6/serial.py /Applications/Blender.app/Contents/MacOS/Blender -b -t 6 -noaudio --factory-startup --python-exit-code 1 -P pattern13/film.py -- Bench OpticianA bench.workshop 1711..2010 --width 640 --samples 16 --blend
bash retake_v6/py.sh pattern13/bench/proof.py OpticianA 1711..2010 --movie
bash retake_v6/py.sh pattern13/bench/review.py OpticianA
bash retake_v6/py.sh pattern13/bench/readability.py OpticianA
bash retake_v6/py.sh pattern13/bench/rays.py OpticianA
bash retake_v6/py.sh pattern13/bench/mirror.py OpticianA
bash retake_v6/py.sh pattern13/bench/seams.py TrialA 1620 2025 --sea VoyageA --bench OpticianA --window ObservationA
python3 -B retake_v6/serial.py /Applications/Blender.app/Contents/MacOS/Blender -b -t 6 -noaudio --factory-startup --python-exit-code 1 -P pattern13/bench/audit.py -- GeometryA --full-mesh
bash retake_v6/py.sh pattern13/bench/review.py GeometryA --contacts
bash retake_v6/py.sh pattern13/bench/sight.py GeometryA OpticianA
bash retake_v6/py.sh pattern13/bench/review.py OpticianA --survey GeometryA
```

- `proof.py` は原画のSHA-256と撮影票を照合して30 fpsの音声なし試写を作り、実時間で全コマ復号する。比較は `--movie` の代わりに `--before` と同じ区間の旧テイク名を指定する。
- `review.py` は画面内の高輝度部とコマ間の移動を記録する。反射と拡大像の種類や可読性は比較画像と動画で判断する。`--survey` は採寸時のコードとG1902〜2000のレンズ行列を照合し、研磨の回数と運んだ距離、布の押し込みと口金の位置を `milling.json` に書く。
- `readability.py` は `bench.workshop` のレンズ行列を使い、外接円筒の画面内投影率、縁の明暗差、単純な薄レンズモデルによる焦点のずれを計測。内外の暖色の高輝度部が左右に分かれた区間を記録する。`enlarged` は実炎の中心高に暖色部があり、ガラス内の暖色部がより縦長に写った区間。高さの比には縁で欠けた部分の影響も出る。
- G1723〜1744では炎の芯の周囲に見える明部を一続きの領域として測る。`lost` は領域を失った区間、`jump_720` は重心の横移動量を720p換算した値、`area_relative` は前後の明部面積の幾何平均に対する当該コマの比率。引きによる縮小と、径の端で炎が隠れる現象を区別する。手首、カメラ、ピントを変えたら3項目と等速試写で判断する。
- `rays.py` は新05の原画で測ったレンズ内の高輝度部の重心から、2球面の屈折と風防上の平面反射を逆にたどる。風防のみを通る左の像は `side`、両球面のみを通る右の像は `through`。どちらの測定光線も芯から6 mm以内を通るコマを `seen_both`、右の像の倍率を `direct_scale` に記録する。縁の通過時には屈折と反射の双方を経由する別の経路 `folded` も調べる。撮影票の光源位置までの最短距離が6 mm未満なら `within_flame` に含める。`both` は直視できる炎の中心がガラスの外側にあり、反射・屈折経路が得られた区間。`scale` は光源位置の鉛直方向1 mmの変化を直視と反射・屈折で比べた局所倍率。光学面は緑の主波長の滑らかな球面として扱う。
- `mirror.py` は球面の法線が撮影機と光源のなす角を二等分する点を算出する。予測した点の周囲（幅640で前後4 px）のうち暖色の画素が3点以上ある区間を `visible` とする。`errors1797_1854` はこの区間内で計測できたG1797〜1854の発光重心とのずれを、最小、中央値、90百分位、最大の順に画素で記録する。
- `seams.py` は共通現像の上で `Sea`、`Bench`、`Window` を実際の露光のまま接続する。3つのテイク名は同一画寸で指定する。前後3コマの一覧と、全コマの輝度・色・差分・上映時計を出力する。`post` は柱の正面へ投影した画角の四隅からの余裕。露光中央の値で、面取りを除いた正面に四隅が収まれば正値になる。
- `audit.py` は変形後の皮膚面とガラス、指と皿、左右の手の接近、長衣と机、手首の到達倍率を調べる。`eyes` は瞳から炎への直線がレンズ主平面の内側を通るかを記録する。`face.line.visible` はカメラと右眼の間を握り手の皮膚が遮らないかをBVHで判定する。`tube.offer` は口金座面からの距離、偏芯とガラス面の傾きを示す。屈折像の鮮明さは別途原画で確認する。
- `sight.py` は両球面の屈折をたどり、瞳から出る光線が炎の中心に到達できるかを数値的に探索する。採寸票では炎の公称中心、撮影票ではそのコマで揺れた光源を使う。`point` は20 µm以内、`flame` は6 mm以内に達した結果で、解を得られない場合にも視認不能を断定しない。`open` はまばたきの閉じ量が61%未満の区間。
- 指腹の接触は0 mm近傍を狙い、わずかな負値は指腹の圧縮として扱う。`patch` は指腹がガラスの研削縁から0.1 mm以内にある頂点の広がり。砂の高さは粒ごとの凹凸を除いた平均面、皿と胴の検査は保守的な外接形状に基づく。両手間の最短値は近傍の皮膚頂点を間引いた標本値。
- `bench.fire`、`room_test`、`hands_test` は個別確認用。上映用の船と工房は表のモジュールで組み立てる。

原本は既存のTripo革張り鏡筒FBXとパターン13の老天文学者8K FBXおよびウェイト参照用FBX。手の接触、透明材、発光体、旋盤加工品は撮影寸法に合わせてBlenderで造形する。原本、試写、保存したBlenderセットはGitへ追加しない。
