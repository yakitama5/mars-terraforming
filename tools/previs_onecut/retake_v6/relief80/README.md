# 顎を支える左手の甲と前腕

[bench05 の差し戻し](../reviews/bench05.md)と[横 F120](../../assets/v6_retake_assets/scene04/still79A/jaw/0120.png)。橈骨から手の甲へ続く一枚の明部を、手首で一度絞って示指と母指の方向に分ける。

`tissue.install(shot)` の直後に一度だけ呼ぶ。撮影コードの収集に `root/'relief80/ridge.py'` を加える。

```python
from relief80 import ridge
ridge.install(shot)
```

手首原点の T75 座標を使い、前腕から示指の付け根まで断面を変えた。P56 の4回平均を通った変位を、K40 の接触保護直前で局所的に置換する。橈骨の端に続く幅広いくびれに、母指の伸筋の斜めの谷と骨間筋の起伏をつなぐ。筋の半幅は約5mm、谷は6.5〜9mm。色むらの座標と粒度は T75 を引き継ぎ、色差を抑えて実際の起伏に応じて肌の色、粗さ、法線を変えた。F133〜155で元に戻す。

## CPU 照合

`tools/previs_onecut` で `blender -b --factory-startup -t 2 --python-exit-code 1 -P retake_v6/relief80/check.py` を実行。[記録](../../assets/v6_retake_assets/relief80/test.json) ／ [ログ](../../assets/v6_retake_assets/relief80/check.log)

- Blender 5.3.1、opposition77 の親指と fingers76 の定規。F80・110・120・131・134・138・143・150・155・157・239・290・307・331 の14件で K40 合格。検査対象の指・掌・頭部間の交差と面反転は0。
- F120 の T75 からの最大移動は手部2.869mm、前腕1.899mm。適用率90%超の227頂点で移動の中央値0.842mm。全14件で最大ウェイトが左手部・左前腕以外の頂点差は0。F110・120 の示指と母指の投影上の隙間は2.58・2.48px。F155 以降の6件で人物全頂点差0、適用率0。
- 追加変更される母指の曲げ、露光中の補間、同一部位内の自己交差、完成画の色と陰影・描画時間は未検査。F80・120 の本画角で明部を分ける谷、横 F120 で手首のくびれ、F138・156 で筋の消え方を確認する。
