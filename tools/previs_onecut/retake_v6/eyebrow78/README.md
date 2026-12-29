# 月から図面へ視線を戻す設計者

[前回審査](../reviews/bench04.md)の [F120 等倍](../../assets/v6_retake_assets/eyebrow78/crop120.png)では眉の上縁が長くつながる。[F138](../../assets/v6_retake_assets/eyebrow78/crop138.png)では動きで毛束がぼける。眉頭から眉山へ角度を寝かせながら、上縁で重なった P66 の地色と毛先を左右各4か所だけ薄くする。細い束の間に肌がのぞくようにし、毛先を肌側へ増やさない。

## 組み込み

still67/leader25.py 相当の optics.install(shot) と links.install(shot) の間で以下を呼ぶ。pigment66.install は内部で一度だけ呼ぶ。署名と探索先には portrait66 と eyebrow78 の両方を含める。

```python
from eyebrow78 import brow
brow.install(shot)
```

## CPU 検証

tools/previs_onecut で `bash retake_v6/py.sh retake_v6/eyebrow78/check.py` を実行。[比較図](../../assets/v6_retake_assets/eyebrow78/compare.png)は上から支給8K原画、P66、今回。下2段は原画と portrait41 の毛束に P66 の色合成を適用した近似で、肌の細部、照明、反射、被写界深度は含まない。

- 毛先マスクが0.25超減った連結領域のうち50画素を超えるものは8つ。原画Rが170未満の眉周辺で平均Rは左90.62→91.05、右97.81→98.30。5×5、σ1で平滑化後、Rが130未満で100画素未満の孤立領域は前後とも同位置の2画素1組。
- マスク差分は局所 x207〜651、y406〜478。上唇チャンネルと y490 以降は完全一致。眼球、反射、粗さ、法線の入力は変更しない。
- Blender、GPU、実描画は未実施。次の同条件比較で F120・138・156 の切れ目、肌の点、眼の反射、唇の赤みと連続コマのちらつき、描画時間を確認する。
