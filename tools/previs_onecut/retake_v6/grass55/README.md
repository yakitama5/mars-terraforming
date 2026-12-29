# 追走と夕闇の草原をつなぐ

2026-12-28　I34c・I35c。狩人とマンモスを追う目が草原の縁で止まらないようにする。新旧追走と夕闇で同じ草を使う。

追走 F721 の x410〜980、y84〜245 では [A](../../assets/v6_retake_assets/scene02/sward37A/frames/0721.png) に裸地と細い茎が見える。[B](../../assets/v6_retake_assets/scene02/sward37B/frames/0721.png) と[旧追走 F756](../../assets/v6_retake_assets/heritage38/orchard38B/S2/frames/0756.png) では奥が暗い低木の帯に変わり、裸地との際に丸い黒点が並んだ。[第3章 F14](../../assets/v6_retake_assets/heritage38/orchard38B/S3/frames/0014.png) では左下の斜面も境目が残る。

## 撮影への組み込み

[sward37/loam.py](../sward37/loam.py) の地表処理後に一度だけ呼ぶ。hummocks48 と併用しない。

```python
from grass55 import grazing
roots = grazing.install(scene, chapter)
assert (roots['far'], roots['flank']) == (18617, 2540)
```

[草原の原型](../../v4/s02_grass.py) の5種と風のノード群を直接参照する。新規の点群10個だけを Grazing で始まる名前にし、入力属性をノード内で読み替える。[Fields](../../v3/fields.py) が収集する元のメッシュと属性列を変えない。倒伏と回復の属性は走路外なので0。[元の受光設定](../../v3/hunt.py) に合わせ、新規10個だけを穂の斜光と谷の朝日の受光集合に加える。既存の光沢、透過、葉の色、穂の発光、影を原型から引き継ぐ。

西端 x=−49m と南端 y=−26m の外に L1 を、北端 y=28m の外に L0 を追加する。地形を回転する前の座標で抽選し、既存の株種選択、葉の向き、地表のうねりに応じた丈・密度、遠方の間引きと寸法制限を継承。候補はそれぞれ10.23株/m²、53.85株/m²。外縁では場所によって減衰幅を変え、密度と同時に幅と丈を落とす。株元は撮影用の地形の三角面から9mm下げる。

新追走 F707 は既にシーンの F739。追加の時計補正は0。第3章は原型と同じ Continued wind によって F757 以降も風が続く。[nanokit](../nanokit.py) で原典を照合した nanolize の craft.curves で時計を取り出す。

## 非描画検査

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --factory-startup --python-exit-code 1 --python tools/previs_onecut/retake_v6/grass55/check.py
```

[検査結果](../../assets/v6_retake_assets/grass55/check.json) はローカル生成物。Blender 5.3.1 の初期シーンに各原板の地形と L0/L1、二つの受光集合を読み込んだ。両集合に新規10個だけが加わったことを確認。新旧追走は同じ stage.blend を別々に読み込み、第3章は land.blend を使用。scene.frame_current_final を739にそろえ、21,157株の評価済み変換行列がすべて一致。F748.25、752.75、753、756でも時計が一致し、根元中心の埋まりは8.993〜9.012mm。

新追走 F557〜721、旧追走 F739〜756、第3章 F1〜103 の保存済みカメラ計286件で投影。試写にない時刻は masterV6_01 と旧 final01 の行列を使用。画角内で最も近い株元は G1065 で9.71m。中央奥 x450〜929、y105〜209 に G1081 は新旧同じ6,076株、G1084 は5,881株、G1085 は5,796株。G1098 で左下の斜線上下45pxに102株。投影長は F739 の各株のローカルZ軸上の50cmを基準とした目安。

検査は根と配置が対象。人物・他の草による遮蔽、穂先の正確な投影、実際の明暗やちらつきは未判定。描画と撮影時間の比較は未実施。上記4枚の等倍と連続再生で境目、黒点、棒状の穂、鼠色の丘や空へのはみ出しを再検査する。

## 章の組み立て後の検査

本撮影用の第3章は、槍が穂に当たった時刻に同じノード群へ `Value.001` を増設する。草を抜粋した非描画検査にはこの処理がなく、部分一致で数えると2本となって orchard38C の撮影前に停止した。風の基準をノード `Value` の出力のフルパスで特定するよう修正。槍の影響下にある既存の草と、風だけを受ける追加の株を分ける。撮影直前の組み立てで[旧追走の2枚](../../assets/v6_retake_assets/heritage38/audit38E/S2/dry.log)と[第3章の7枚](../../assets/v6_retake_assets/heritage38/audit38E/S3/dry.log)のカメラ、光源、時刻が元の原板に一致した。
