# 書斎 bench29A

C/01 G1540（F156）の月を見上げる手と笠を基準にした。drawing25 の処理を読み込み、F-1 注記、定規と鉛筆を組み込んだ直後に finish29.install を呼ぶ。原版のモジュールは編集しない。色を描き足さず、既存の明かりが材質に映る量と広がりを部位ごとに調整した。

- 皮膚は手首、手の甲、前腕だけ。rest座標と左右の骨軸から原版の形状に固定した皮溝の法線と粗さを作る。肌の地色入力は同一。指節と顔の陰影は除外。
- 袖は腕の軸、折返しは既存の Weave 属性を使い、糸束の向きが腕に追従する。細部の生成は無改変の nanolize craft._noise を利用。
- 角膜の既存フレネルとまぶたのカーブを活かす。粗さ0.043〜0.082で反射の裾を広げ、正面付近の反射寄与を最大17%補う。発光点は追加しない。
- 笠は原板の3.60mmのガラスと巻き縁に沿う透過を維持。成形方向に沿って表面の波打ちと深さ方向の吸収を連動させる。胴は吸収密度785〜928/m、表面粗さ0.062〜0.148、巻き縁ではより拡散させる。光源、乳白内層、屈折率1.517、外層発光ゼロを維持。

## 再現

tools/previs_onecut で実施。検査は背景CPUのみ。撮影はメインが担当する。

```sh
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/bench29/validate.py
python3 -B retake_v6/serial.py python3 -B retake_v6/bench29/run.py bench29A 'frames:80,110,120,138,156,175,190,230,270,290,307,325,350;lamp:120,156;regard:138,156;cuff:325;lift:307' final
```

assets/v6_retake_assets/bench29/verified.json および 1.log に20時刻の比較記録。手・腕822頂点、袖2136頂点の主要領域が分離。人体、角膜、折返し、灯具、尺、鉛筆の評価後座標と変換行列、14灯の色・位置・エネルギー、露光、眼瞼値、筆長の全項目一致。撮影先は assets/v6_retake_assets/scene04/bench29A。室内小道具の対象はF17〜423。F424以降の図面はdrawing25Bと同じ。描画後の反射と肌の彩度、袖のモアレ、眼鏡状の光沢やガラスの斑点の有無は未確認。
