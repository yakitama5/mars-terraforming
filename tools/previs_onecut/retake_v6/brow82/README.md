# 月から設計図へ視線を戻す設計者

[bench05](../reviews/bench05.md) の [F120](../../assets/v6_retake_assets/scene04/still79A/regard/0120.png) を[240px](../../assets/v6_retake_assets/brow82/small.png)と等倍で確認。額の光が眉山で折れ、眉尻の上辺につながる。原画には左右別の山と切れ目があるが、旧版の毛束は隙間を埋めていた。支給モデルの変形前の頂点法線も、局所 UV の (626.7,412.7) → (626.2,419.7) → (622.2,429.8) で Z 成分が 0.512 → 0.877 → 0.504 と変わる。実際の光への寄与の比率は未測定。

## 組み込み

still79 の `brow.install(shot)` の直後に一度だけ呼び、署名の対象に brow82/arch.py を加える。

```python
from brow82 import arch
arch.install(shot)
```

- 額の肌と原画の色を使い、眉の地色を細い弧に絞る。左右の山を別に採寸し、根元から徐々に寝る毛と上辺から下りる毛を重ねた。種は8241で固定。接空間に近傍の法線との差を記録し、頭の回転に追従するようにした。
- 頭部かつ眉の UV 内の色と法線に限定。メッシュの面の角に補正値を追加し、元画像、頂点位置、粗さ、反射の入力を維持。
- [色比較](../../assets/v6_retake_assets/brow82/compare.png) と [縮小](../../assets/v6_retake_assets/brow82/distance.png) は上から支給原画、eyebrow78、今回。肌の細部、法線、照明、被写界深度を含まない近似。原画の R が170未満の領域で平均 R が左90.7→121.3、右98.0→126.3。肌が透ける分、少し薄くなる。

## 非描画検査

tools/previs_onecut から実行。

```sh
bash retake_v6/py.sh retake_v6/brow82/swatch.py
blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/brow82/probe.py
blender --factory-startup --disable-autoexec -b -t 2 --python-exit-code 1 -P retake_v6/brow82/validate.py
```

[Blender 5.3.1 の記録](../../assets/v6_retake_assets/brow82/verified.json)。F80〜423 の22時刻を順逆に調べ、身体と角膜の評価頂点・変換、視線、瞼、涙膜、照明と露光の一致を確認。手の最新版との統合、描画と速度比較は対象外。次は同条件の F120、138、156 の接写と全景で眉尻の太さ、眉弓の照り返し、形状による自己影を見て、連続コマで毛先のちらつきを確認する。
