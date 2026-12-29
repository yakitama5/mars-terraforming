---
name: mars-model-query
description: Dear Mars の既存3D素材を探す。GLB・FBX の採用版、利用シーン、原本と加工後の対応、Drive の場所、再利用可否やハッシュを確認する。AI モデルや Dart のデータモデルは対象外。
---

# 3D素材を特定する

1. [用途別の入口](../../../docs/assets/models.md)で[ゲーム用](../../../docs/assets/game/models.yaml)か[OP 用](../../../docs/assets/op/models.yaml)を選ぶ。分類、制作 ID、ファイル名で検索し、同名のモデルは path と sha256 で区別する。ゲームの制作途中は[Tripo の記録](../../../docs/assets/game/tripo.json)、OP は[撮影素材の記録](../../../docs/opening-previs/tripo-refs/README.md)を確認する。
2. storage が git ならリポジトリの path、drive なら drive_id から実体をたどる。archive は [追加 ZIP の復元記録](../../../docs/opening-previs/render-inputs.md#動画とモデルの保管先) を参照する。drive_source は原本。drive_path は原本フォルダからの相対位置、path は Colab での配置先。derived_path を加工済みモデルの path と照合する。drive_folder_id とファイル ID を混同しない。
3. 採用版は [シーン別記録](../../../docs/opening-previs/scenes/README.md)・描画コードまたは [ゲーム用モデルの記録](../../../docs/assets/game/README.md)・[タイトル資料](../../../docs/game/title/README.md) で確かめる。連番や更新日時だけで選ばない。再利用時は [出典・利用条件](../../../docs/opening-previs/render-inputs.md) も確認する。
4. 質問に必要な範囲で、使うファイルと根拠、配置先や取得リンクを返す。台帳の登録、Drive 上の存在、ローカルのハッシュ一致は別々に扱う。

一覧の整合性はルートで `python3 tools/model_catalog.py --scope game --check` または `python3 tools/model_catalog.py --scope op --check`、取得済みの単体は `shasum -a 256 ファイルパス` で確認する。参照だけの依頼では再生成や Drive の変更を行わない。
