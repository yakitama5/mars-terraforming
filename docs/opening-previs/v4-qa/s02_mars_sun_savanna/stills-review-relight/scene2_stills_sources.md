# Dear Mars Scene 2 の素材とクレジット

## 空

絵コンテ v4 の Frame 07 を参照して、ImageGen の組み込みツールで空の球面素材を生成した。青空、巻雲、低い雲の色を基準にした。Blender で球面に投影し、太陽の円盤とハレーションを合成した。採用版の雲と砂煙は下記の密度素材とシーンコードを使う。

- [空の試作用素材](../../../../../tools/previs_onecut/assets/textures_v4/s02_storyboard_sky.png)
- [元の絵コンテ Frame 07](../../../storyboard-v4/part1_frames/frame_07_bright_sun_sky_descent.png)

生成プロンプト

```text
Use case: lighting-weather. Asset type: 360-degree sky-only equirectangular environment image for a Blender cinematic. The input is the user's own Dear Mars storyboard and gives the specific appearance of the sky to retain. Transform this reference into a very wide 2:1 seamless equirectangular sky atlas. Reconstruct the reference's deeply saturated cobalt and azure clear blue, its turquoise-pale-blue aerial gradient near the horizon, its fine translucent wind-combed feather cirrus with warm peach and ivory highlights, and its tiny layered soft clouds very low near the horizon. Keep generous expanses of blue between clouds. Allow asymmetry and detail in the upper hemisphere, with subtle sparse long wisp ribbons around all 360 degrees. Cloud filament scale, brightness, warm rim light, calm atmosphere and palette should closely match the provided frame. Pure sky texture edge-to-edge. Reproject the horizon to the middle line of this 2:1 UV atlas and continue smooth pale-blue atmosphere below it. Mild warm glow in one area slightly above the horizon, but remove the actual solar disc and lens flare because a single white-gold solar emitter will be added later as real 3D geometry. Fully remove all mountains, ground, plants, trees and silhouettes. Do not leave a visibly straight join, bottom border, ground strip, graphic geometry, purple gradient, stars, painted hard-edged streaks, words or watermark. Far sky matte only, as a production asset.
```

## 地形

Copernicus DEM GLO-30 の Drakensberg 周辺を切り出した。元データをリサンプリングして16bitの高さマップに変換し、古い台地と峡谷の形状へ転用した。出典は DLR e.V. と Airbus Defence and Space GmbH の標高データを欧州連合と ESA が Copernicus で提供したもの。[Copernicus DEM 配布情報](https://copernicus-dem-30m.s3.amazonaws.com/readme.html) ・ [GLO-30 ライセンス](https://dataspace.copernicus.eu/sites/default/files/media/files/2025-06/copernicus_contributing_mission_data_access_v2_cop_dem_licenses.pdf)

- [入力タイル S29 E028](https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S29_00_E028_00_DEM/Copernicus_DSM_COG_10_S29_00_E028_00_DEM.tif)
- 高さ素材 `s02_tugela_relief.png`、`s02_draken_relief.png`

公開時の地形クレジットには、改変用の出典表記（第6条(b)）を使う。権利表記は DLR e.V.（2010–2014）と Airbus Defence and Space GmbH（2014–2018）、提供は欧州連合と ESA。配布時の告知には、第6条(c)の免責も含める。Copernicus を所管する機関はこのデータの使用に関する責任を負わない。[GLO-30 ライセンス第6条](https://dataspace.copernicus.eu/sites/default/files/media/files/2025-06/copernicus_contributing_mission_data_access_v2_cop_dem_licenses.pdf#page=23)

## マンモスとアカシア

既存の Tripo 原型から、マンモスは82万7,512頂点、アカシア2種は約18万〜19万頂点を保持する描画用GLBを用意した。マンモスのUVと疾走リグを引き継ぎ、Tripoで生成した4K色テクスチャと法線、Blenderの毛束と蹄の擦れを重ねた。

天の川には Scene 1 と同じ ESO/S. Brunier の素材を使っている。素材の表記は OP 全体の最後か、プレイヤーが読めるゲーム内クレジットに集約する方針。[The Milky Way panorama](https://www.eso.org/public/images/eso0932a/) ・ [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

## 岩壁と斜面の素材

Rock Face（Dario Barresi、Greg Zaal）の色・高さ・AO／粗さ、Rocky Terrain（Amal Kumar）の色・高さを使用。Blenderで岩壁と緩い斜面に別の投影尺度で割り当て、鉄分の濃淡、割れ目と草が残る斜面の色に混ぜた。ライセンスはいずれも CC0。 [Rock Face](https://polyhaven.com/a/rock_face) · [Rocky Terrain](https://polyhaven.com/a/rocky_terrain) · [Poly Haven のライセンス](https://polyhaven.com/license)

## 雲と砂煙の密度

JangaFX の EmberGen Cloud Pack（CC0）から 04 と 10 の密度グリッドを使用。Blenderで雲の高さ、奥行き、輪郭の厚さを調整し、太陽に対する散乱と陰影を描画した。10は縮小・変形して砂を巻き上げる一部のボリュームにも使用。砂を発生させる地点はマンモスと狩人の足裏から決め、着地後の拡大、移流、減衰をBlender上で設定した。土の粒のメッシュはFormaで作成。 [JangaFX の公開ページとライセンス](https://jangafx.com/software/embergen/download/free-vdb-animations/)
