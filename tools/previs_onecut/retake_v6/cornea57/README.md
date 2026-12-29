# 月から図面へ視線を落とす設計者

[bench02](../reviews/bench02.md) の F138・156 接写で、原画の白い芯が虹彩の色に埋まっていた。[全景の縮小](../../assets/v6_retake_assets/cornea57/small.png) と [目元の比較](../../assets/v6_retake_assets/reviews/bench02/eye.png) を確認。眉と肌はそのままにした。

## 組み込み

opal43/leader25.py と同じ探索先で、head.install(shot) と emerald.install(shot) の後に一度だけ呼ぶ。原画ごとのソース記録には cornea57/optics.py を含める。

```python
from cornea57 import optics
optics.install(shot)
```

- 既存の虹彩の半径をたどり、動く UV と同じ原画サンプルを使う。線形色の緑・青の小さい方から明部を取り、虹彩の外周を除く。ランプの白い芯には、上瞼の被覆と照明を受ける元の色を戻す。原画に描かれた映り込みを使った近似なので、灯具の位置から再投影する処理はない。
- 虹彩は上瞼の影と放射模様を残し、外周へ向かって赤を抑える。中心に暗い瞳孔を残す。角膜の鏡面は、反射方向が上を向くほど窓の青い光を多く返す。既存の鏡面と透過の混合、粗さ、まばたきのキーを維持。発光、光源、オブジェクトの追加なし。

## 非描画試験

tools/previs_onecut から実行。

```sh
python3 retake_v6/cornea57/sample.py
blender -b --factory-startup -t 2 --disable-autoexec --python-exit-code 1 -P retake_v6/cornea57/validate.py
```

[原画の部分図](../../assets/v6_retake_assets/cornea57/uv.png) と [8K 原画の測定](../../assets/v6_retake_assets/cornea57/sample.json)。左右の虹彩内で反射マスクが 0.5 以上の画素は L 129/1456、R 46/1804。両側とも最大 1、半径 0.76 以上で 0。ffmpeg の JPEG 展開値を線形化した原画上の試算で、画面の輝度ではない。

[Blender の検証記録](../../assets/v6_retake_assets/cornea57/verified.json)。opal43 の順で組み、F80〜423 の22時刻を追加前の順方向と追加後の逆方向で比較。評価後の身体・角膜の全頂点と変換行列、視線、近接、上瞼、涙膜、照明の位置・色・強さ、露光が一致。頭部と腕のマスクが重なる面はゼロ。両眼の原画への接続、角膜の透過率への元の接続、追加リンクの有効性を確認。初回の検査では簡易組立で支給画像の相対パスが切れており、本撮影と同じ frame04.resolve_textures() を検査に追加した。

GPU と描画は使用していない。次は同条件の regard F138・156 で画面右の虹彩付近 24×14px の最大 Y′ と白い芯、窓の青、瞳孔の読め方を比較する。F130〜169 の等速で反射のちらつきと上瞼の境界、本画角で顔の見え方と描画時間差も確認する。独立審査と採否は未決。
