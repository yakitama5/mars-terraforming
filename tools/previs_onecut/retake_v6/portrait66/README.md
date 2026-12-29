# 月から図面へ視線を落とす設計者

[全景240px](../../assets/v6_retake_assets/cornea57/small.png) で月と横顔の明暗を確認。[bench03](../reviews/bench03.md) の [F120 等倍](../../assets/v6_retake_assets/scene04/slate58A/regard/0120.png) では眉上の照り返しが長く、上唇が頬と同じ色に近かった。

## 接続

retake_v6 を探索先に置き、次の順に一度だけ呼ぶ。原画ごとの記録には portrait66/pigment66.py も含める。

```python
from cornea57 import optics
from portrait66 import pigment66
optics.install(shot)
pigment66.install(shot)
```

支給8Kの正面を portrait41 と同じ座標で採寸した。原画の眉には左右異なる山と束がある。R が170/255を下回る位置を10画素おきにたどり、上縁の地色に原画を戻す。細い毛先は portrait41 の既存の毛束を9〜19画素ずらし、上縁の一部に重ねる。唇は20画素ごとの合わせ目に沿い、上唇の赤みを原画の線形 G/R 比で拾う。口角と人中に向けて効果を弱め、髭の線を描かない。

共有材質の Base Color だけに作用し、頭部と局所 UV で限定する。原画、他の材質、形状、法線、光源は書き換えない。

## 非描画試験

tools/previs_onecut から実行。

```sh
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/portrait66/validate.py
```

[Blender 5.3.1 の検査記録](../../assets/v6_retake_assets/portrait66/verified.json)。F80〜423 の22時刻を順逆で比較し、身体・角膜の評価後頂点と行列、視線、まぶた、涙膜、光源の位置・色・強さと露光が一致した。法線、粗さ、鏡面の入力は同一。角膜と左右の虹彩の接続を確認。頭部と腕のマスクの共通面はゼロ。0.3を超えた局所マスクの画素数は眉上15,230、毛先7,533、上唇12,558。色差による絞り込み前の値。

単体試験には他担当の新しい手と照明を含めていない。描画は未実施。F110・120・138・156 の全景と接写で眉の照り返し、毛先の重なり、上唇が口髭に見えないかを同条件で比較し、連続コマでちらつきと描画時間も確認する。
