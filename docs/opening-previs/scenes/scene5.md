# Scene 5 打ち上げ

[シーン一覧](README.md) ／ [当時の進捗](../TASKS.md#scene-5v4-基準作り直し対象) ／ [採用静止画の検証](../v4-qa/s05_step_a/review.md)

> **旧絵コンテ v4 の6カット版。** [絵コンテ v5 への移行](../decisions.md#v5-採用で置き換えた判断)で構成を変更した。V7 の第5章は[発射・氷片・煙](../../../tools/previs_onecut/retake_v7/pad/README.md)と[管制の声](../../../tools/previs_onecut/retake_v7/sound/README.md)を参照。

<a name="現行の制作条件"></a>

## 6カット版の制作条件

6セットは独立実装。17.5秒、24fps・420コマ。[Scene 4 採用終端](../scene4_handoff.md#現在地) からハードカットで入る。Scene 6 へは時間を省略してハードカットで出る（2026-12-18 決定）。

- [6セットの実装](../../../tools/previs_onecut/v4/s05_step_a_cuts.py) は [Step A の共通処理](../../../tools/previs_onecut/v4/s05_step_a.py) の `plan`・`configure_camera`・`render_still` を利用する。
- [Step A 描画スクリプト](../../../tools/previs_onecut/v4/run_s05_step_a_colab.sh) は Colab L4、Cycles GPU、OptiX デノイズ、48 samples、720p で実行した。比較ボード生成は `s05_step_a_board.py`。
- 採用静止画は [r100 比較ボード](https://drive.google.com/file/d/1mtwdj9J172yOjErHnV8Bu5vr2bEV3_x8/view)を正とする。素材の復元は [制作資産と復元手順](../render-inputs.md) を参照。

## 6カットの構図・動作指定

|画|代表|構図と光|
|---|---|---|
|船内|045|22mmロー、右手前の握り、左女性・右奥男性、右窓の炎と計器が金バイザーに反射。振動はカメラ全体。|
|点火|100|20mm溝縁から左クランプと右マスト越しに5基一体を見上げる。白熱芯、乱流炎、横走りする蒸気。|
|離床|157|24mm地上、左赤塔・中央機体・両端6灯・右球形タンク。紺と橙の夜明け。煤けた溝と地面、海。早回しを避け実写の加速を参照。|
|雲海|229|105mm右上へ追跡。低い朝日、海面と3層の雲、凝結雲、軌跡に残る煙柱。|
|機載|307|18mm斜め下、右に胴体、煙柱の先に発射場。緩曲面の海岸、水域のみ反射、積雲の影。|
|分離|385|65mm左下の第1段から右上へ離れる上段、氷片と青紫のガス、無振動。下1/3の地球は地表・雲・大気の3球。Scene 6 へは時間を省略してハードカット。|

## 過去の制作資料

次の記録は着手時の素材・試写の履歴。現行の構図は r100 の検証記録を参照する。

当時の素材計画では、正本 tools/previs_onecut/assets/tripo_blender/s05_*.glb を台帳照合してリンク配置。新男女は立位、旧4Kリグと比較。旧FBX同期は不要。
Colab L4、Cycles GPU、OptiXデノイズ、48 samples、720p。s05_step_a_board.py で添付6枚と比較。[成果物](https://drive.google.com/drive/folders/1sIXrOokf3O-JG66mgjijMsYoJ_E3eiZi)

旧4カットから6セット案へ切り替えた際の記録。以下の描画・審査状況は当時のもの。

Blender 4.5.18でFBX21点・画像103点の照合、正規化、リンク複製、PBR接続、3尺の主点投影を確認。新6画の描画と審査は未実施。
[旧r27試写](https://drive.google.com/file/d/1T92mOxRni8_xWs3s0CXqcX5kSKtmL7aT/view) ／ [旧検証・実写比較・SHA](https://github.com/yakitama5/mars-terraforming/blob/1c67431/docs/opening-previs/v4-qa/s05_launch_multicut/review.md)

[6カット詳細案](https://github.com/yakitama5/mars-terraforming/blob/1c67431/docs/opening-previs/scene5_six_cuts.md)
