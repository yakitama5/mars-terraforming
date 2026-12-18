# Scene 6 Step A 機体の再制作と r03 の検証（2026-12-18）

[絵コンテとの比較](r03/compare_board.png) ／ [絵コンテ Part 3](../../storyboard-v4/part3_orbit_moon_finale.md) ／ [制作進捗](../../TASKS.md)

Scene 5 の第1段分離から時間を省略し、結合済みの司令船・機械船（CSM）と月着陸船（LM）にハードカットする。

## 再制作用の参照画像

[絵コンテ F23](../../storyboard-v4/part3_frames/frame_23_space_rocket_pushin.png) を基にした参照画像 v01（[CSM](tripo_ref_v01/csm.png) ／ [LM](tripo_ref_v01/lm.png)）をユーザーが承認。[Tripo Max の生成履歴と復元手順](../../render-inputs.md#scene-6-の機体-v01)

### Tripo Max v01 のモデル確認

両機とも形状・テクスチャ・PBR の各プレビューと FBX の6方向画像を制作中に目視確認。Blender 4.5.18 でベースカラー 8192 × 8192、法線・粗さ・金属度は各 4096 × 4096 と確認した。

| FBX 原本の6方向画像 | 頂点 | 三角形 | 境界辺 | 本体から離れた部品と最短の頂点・面間隔 |
| --- | ---: | ---: | ---: | --- |
| [CSM](tripo_v01/csm.png) | 123,475 | 248,090 | 32 | 後部下面の1,420頂点。全長0.981に対して0.00256 |
| [LM](tripo_v01/lm.png) | 123,829 | 248,396 | 20 | 背面中央の142頂点。全長0.981に対して0.00345 |

両機とも FBX 原本を保持し、[Blender 調整版](../../render-inputs.md#scene-6-の機体-v01) で離れた部品だけを移動した。再読込後の BVH 検査で、CSM は6組、LM は9組の面の接触を確認。頂点は溶接しておらず、境界辺は残る。

移動量は CSM が 0.00257028、LM が 0.00345908。脚とアンテナの形状は維持した。背面の大きな接地パッドは上に2枚、左下と下に各1枚。右と右下には小さい円盤状の節があり、脚の支柱配置は非対称。参照画像との形状差が残る。

新モデルの Step A への統合、独立検品、ユーザーによるモデル採用は未実施。以下の r03 は再制作前の記録。

## r03 の機体

[結合状態の全景](model_r03/assembly.png) ／ [CSM の細部](model_r03/csm.png) ／ [LM の細部](model_r03/lm.png)

[機体プレビューの生成処理](../../../../tools/previs_onecut/v4/s06_model_preview.py) では、静止画と同じ機体を別の照明と画角で描画した（1920 × 1080、24 サンプル）。

- [r01 初稿](r01/compare_board.png) から [r02](r02/compare_board.png) で外板とベルの反射、脚の開き、アンテナの取り付けを修正した。Opus 5.5 High の独立検品は **F23・F24 ともに FAIL**。LM が小さく、脚を囲む骨組みが足りない。外板のしわ、窓とベルの色や形にも絵コンテとの差があった。
- r03 は Forma で [CSM の外板・窓・ベル](../../../../tools/previs_onecut/v4/s06_csm.py) と [LM の乗員区画・窓・脚の骨組み](../../../../tools/previs_onecut/v4/s06_lm.py) を作り直した。LM には既存の金箔外装を再利用。アンテナの台座から皿までの連結と、台座と屋根の接触を確認した。

**未解消の箇所** — [LM の原寸画像](model_r03/lm.png) では、アンテナの右にある金箔外装の上端に細い金色の断片が見える。外装側面の右寄りには黒い穴のような箇所が複数ある。

## r03 の静止画と検品

ローカルの Blender Cycles で 1664 × 936、32 サンプルの両コマを描画した。

| 原寸画像 | 絵コンテ | 制作時の目視確認 | 独立検品 |
| --- | --- | --- | --- |
| [F23](r03/f23.png) | [機体に寄る](../../storyboard-v4/part3_frames/frame_23_space_rocket_pushin.png) | 単一ベルからの噴流、結合部、LM の黒い窓と金色のトラスを確認。ベル内側は絵より明るい | BLOCKED（未判定） |
| [F24](r03/f24.png) | [引いて月を見せる](../../storyboard-v4/part3_frames/frame_24_zoomout_rocket_moon.png) | 同じ機体と姿勢を保ち、噴流が消え、右に月縁とクレーターが見える | BLOCKED（未判定） |

r03 の独立検品では Claude Code にログインできたが、サブスクリプションを利用できないエラーで 2 回とも画像検査前に停止した。再制作後に両コマを独立検品し、合格後にユーザーの構図承認を受ける。動画制作、動作の検品、iOS 検証は未実施。

2026-12-18 の再現確認では r03 の F23・F24 と比較ボードを 640 × 360・2サンプルの試し描きから再生成した。`mise exec -- bash tools/check.sh` は Flutter テスト711件を含めて通過した。

## ローカルでの再現

[機体の復元手順](../../render-inputs.md#tripo--blender-用モデル一式google-drive-の写し最優先の取得元) に従って `tools/previs_onecut/assets/tripo_blender/ship_apollo_lm.glb` を配置する。ローカルの SHA-256 は [台帳](../../tripo_blender.sha256) と一致した。r03 の CSM は Forma から生成する。Forma CLI 0.4.2 を PATH に置く。F24 には [月面素材の取得と照合](../../render-inputs.md#scene-6-f24-の月面色と標高) も必要。

リポジトリのルートで実行する。環境を作成済みなら先頭 2 行は省略できる。

```bash
uv venv --python 3.11 /tmp/s06-bl
uv pip install --python /tmp/s06-bl/bin/python bpy==4.5.18 numpy==1.26.4 scipy==1.17.1 Pillow==13.0.0
/tmp/s06-bl/bin/python -m tools.previs_onecut.v4.s06_model_preview
/tmp/s06-bl/bin/python -m tools.previs_onecut.v4.s06_step_a
```

機体プレビューは `model_r03/` に、[静止画の生成処理](../../../../tools/previs_onecut/v4/s06_step_a.py) は両コマと比較ボードを `r03/` に出力する。静止画だけ別の場所へ出す場合は最後の行に `--out 出力先` を付ける。月面の取得先を変更した場合は同じ `V4_ENV_CACHE` を指定する。今回の描画では `V4_ENV_CACHE=/tmp/s06-moon` を使用した。
