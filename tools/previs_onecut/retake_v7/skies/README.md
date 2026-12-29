# 夕空から月の海へ

[V7 の現像順](../README.md#基本の編集から上映まで) ／ [草原の地形](../basin/README.md) ／ [書斎まで続く海面の採用版](../ocean/CRADLE.md#採用版-cloth02)

旧版の地形と光源を固定し、同じ稜線の奥に薄い雲の層を置いた。草原の太陽から月の方向へカメラが振れる間も、地表と雲は同じ世界座標で投影する。第2章と第3章で共通の岩山は 1,391,138 点、2,769,331 辺。[稜線抽出](ridges.py) は両方の Blender ファイルを別々に読み、投影前に位置と辺の SHA-256 を比較する。

| 採用範囲 | 計算と現像 |
| --- | --- |
| G953〜1074、G1101〜1194 | [大気と雲](troposphere.cpp) を実レンズの視線に沿って積分し、遠い山の陰、光源側の縁、夕日の高さに応じて色を決める。[Gold03](tone.py) は 216 枚。 |
| G1113〜1400 | [月明かりと巻雲](filaments.cpp) を高低の異なる雲の層で追い、[Sable02](nightfall.py) で 288 枚を合わせる。月の輪郭の周囲に暗い縁が出る初案は採用しなかった。 |
| G1278〜1628 | [海面の反射](../ocean/README.md) は空の後に一度だけ加算する。薄雲と同じ画素に海の反射を重ねていないことも検査する。 |

`tools/previs_onecut` からの再現手順。海の反射マップは夜空の検査より先に作る。Apple clang++ を使用。処理を変えてやり直す場合は既存の撮影票を保持し、別名にする。

```sh
blender=/Applications/Blender.app/Contents/MacOS/Blender
"$blender" -b --factory-startup --disable-autoexec assets/v4_retake_assets/scene02/motion01/stage.blend --python-exit-code 1 --python retake_v7/skies/ridges.py
"$blender" -b --factory-startup --disable-autoexec assets/v4_retake_assets/scene03/motion01/land.blend --python-exit-code 1 --python retake_v7/skies/ridges.py
bash retake_v6/py.sh retake_v7/skies/air.py --take Postcard03
bash retake_v6/py.sh retake_v7/skies/tone.py Gold03
bash retake_v6/py.sh retake_v7/skies/audit.py Gold03
bash retake_v6/py.sh retake_v7/skies/loft.py Shed01 all
bash retake_v6/py.sh retake_v7/skies/nightfall.py Sable02 all
bash retake_v6/py.sh retake_v7/skies/audit.py Sable02
```

[コマ間の検査](audit.py) は各区間に前後1枚を足す。Sable02 は重複する範囲で Gold03 を元画像として扱う。旧・新の平均絶対輝度差、前後3組との比較、重複、区間の外側とのつながりを `quality/motion.json` に保存する。
