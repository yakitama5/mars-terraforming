---
name: mars-model-write
description: Dear Mars の3D素材を登録・差し替え・移動・復元する。Tripo 原本の整理、Drive への保管、GLB・FBX の配置、SHA-256 と YAML 台帳の更新に使う。モデル台帳の再生成・整合性修正も対象。
---

# 3D素材を登録・復元する

[Assets](../../../docs/assets/README.md) で保管先を確認し、[既存素材](../mars-model-query/SKILL.md) と照合する。[担当の作業場所](../../../docs/branches.md)を確認し、コマンドはそのルートで実行する。

## ゲーム用

`develop-game` では [ゲームの登録・復元手順](../../../docs/assets/game/README.md) に従う。`tripo.json` に制作中の ID と状態を記録する。原本・参照画像・編集版は本人用 Drive の `ゲーム制作/3Dモデル` と Git 管理外の `.game-models/` に置く。Flutter の `assets/` に入れるのは公開・採用する軽量 GLB だけ。対象を絞ってステージした後、`python3 tools/model_catalog.py --scope game` と `python3 tools/model_catalog.py --scope game --check` を実行する。OP の棚卸しや制作表は更新しない。

## OP 用

`develop-op` では [OP の Tripo 制作手順](../previs-tripo-hd-asset/SKILL.md) を参照する。以下は撮影用の [OP 台帳](../../../docs/assets/op/models.yaml) の手順。

**復元のみ**なら指定版を一時領域で照合し、必要な付属画像も含めて配置する。ローカルに異なる内容があれば保全する。不一致を解消するために台帳のハッシュを書き換えない。

**登録・差し替え・移動**では依頼範囲内の実体と対応する入力を更新する。採用済みの版を残し、Drive の既存ファイルを移すときは ID を維持する。移動後に親フォルダ、ID、サイズを確認する。

| 対象 | 更新する入力 |
| --- | --- |
| Git のモデル | 配置先と出典・利用条件。生成器は git ls-files を使うため、新規登録は対象ファイルだけをインデックスに追加してから再生成する。 |
| OP の加工済みモデル | [SHA 一覧](../../../docs/opening-previs/tripo_blender.sha256) の対象行と [出典・復元手順](../../../docs/opening-previs/render-inputs.md)。個別 ID はファイル名をキーとする JSON で渡す。 |
| Tripo の参照画像 | 画像を Git に置き、[対応表](../../../docs/opening-previs/tripo-refs/references.tsv) に画像・生成したモデルのファイル名・内容を追記。モデル未制作なら models を空にする。 |
| ZIP 限定のモデル | [ZIP の SHA 一覧](../../../docs/opening-previs/render-inputs-v4.sha256) と復元手順。所在を確認できない場合はその旨を明記する。 |
| Scene 5 の原本・変換 | [原本 TSV](../../../docs/opening-previs/s05-tripo/sources.tsv) に FBX と付属画像を記録し、変換した場合は [変換記録](../../../docs/opening-previs/s05-tripo/models.json) と加工後の SHA も照合する。 |

Scene 5 の原本 TSV に FBX を追加すると、生成器は対応する `s05_<原本フォルダ名>.glb` の登録も検査する。未変換の原本だけを保管するときは、取得 ID と SHA、変換待ちを素材の進捗に記録し、加工後に両方を登録する。架空の GLB を記入しない。

[生成器](../../../tools/model_catalog.py) は既存 YAML から加工済みモデルの ID を引き継ぐ。YAML を削除せず、生成物だけを直接修正しない。新しい用途・保管先・同名別個体を現行の分類や ID 対応で表せない場合は、先に生成器の対応範囲を確認する。

```bash
# ID 追加・変更時のみ、確認した {"ファイル名": "ファイルID"} の JSON を指定
if [ -n "${ID_JSON:-}" ]; then
  python3 tools/model_catalog.py --scope op --drive-ids "$ID_JSON"
else
  python3 tools/model_catalog.py --scope op
fi
python3 tools/model_catalog.py --scope op --check
python3 tools/build_ref_gallery.py
python3 tools/build_ref_gallery.py --check
```

YAML と Markdown の差分、原本との対応、利用コード・コメント・資料の旧パスを確認する。全素材があるときは `shasum -a 256 -c docs/opening-previs/tripo_blender.sha256`、部分復元では対象分を照合する。保管・検証状況は [素材の進捗](../../../docs/assets/TASKS.md) へ。登録だけでシーンの採用判断を変えない。
