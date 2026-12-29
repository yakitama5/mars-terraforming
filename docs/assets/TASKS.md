# 素材の保管・検証

[素材トップ](README.md) ／ [OP の進捗](../opening-previs/TASKS.md)

## 2026-12-29 OP 通し映像 v7

- [x] [油圧配管の 8K FBX](../opening-previs/render-inputs.md#v6-発射台の油圧配管) を個人 Drive の tripo_blender に保管。既存100件の同フォルダに同名はなく、登録後に親・所有者のみの非共有・11,874,428バイト・サーバー側の SHA-256 を原本と照合。[台帳](models.yaml) を再生成し、200件から201件になった。Tripo では進行中0件、直近のモデルIDと撮影原本の対応を確認。
- [x] [撮影素材の照合表](../opening-previs/tripo_blender.sha256)107件のうち、制作機にある16件を実ファイルで検証。保管先でも個人 Drive 102件と Git の地面・背景5件を全件照合した。Drive ではファイル名、親フォルダ、非共有、サーバーの SHA-256 が一致。男女の宇宙服と F-1 ベルの3件は同名の別ファイルも同じ内容だった。台帳の ID を維持し、削除・移動していない。
- [ ] 制作機にない91件の実ダウンロードと別端末での再撮影は未検証。

## 2026-12-28 OP 通し映像 v6

- [x] [発射台用の Tripo 8K 部品](../opening-previs/render-inputs.md#v6-発射台の油圧配管) のモデル ID、書き出し ID、ローカル配置、寸法と SHA-256 の照合手順を記録した。Blender 読み込み時に 8K の色画像を確認した。
- [x] 当時はローカルのみ。Drive と共通台帳への登録は翌日の v7 作業で実施。

## 2026-12-23 OP 通し映像 v4

ローカルの [v4 参照素材](../opening-previs/render-inputs.md#通し映像-v4-の出典と復元) にゾウの走行 GLB と実写2本を保存。GLB は公開リリースのサイズと SHA-256 が一致した。実写の用途は動作の照合のみ。既存の v40 FBX も [台帳](models.yaml) と SHA-256 が一致。ローカルキャッシュは Git・Drive のモデル台帳の対象外。実際の使用範囲と審査結果は [OP の進捗](../opening-previs/TASKS.md#v4-の検証) に記録する。

## 2026-12-18 の参照画像の台帳登録

- [x] Git にある Tripo の参照画像30件を[対応表](../opening-previs/tripo-refs/references.tsv)に登録し、[台帳](models.yaml)と[一覧](models.md#参照画像)に生成したモデルとの対応と SHA-256 を出力。対応はファイル名と記録から確かなものだけで、リグ・動作付きの派生モデルは含めない。工房の机と工具は対応モデル未確認。F27 ヘルメットは Tripo 制作待ち。
- 照合用の合成画像（`_contact_sheet.jpg`）と、Git 管理外の分割画像（`tripo-refs/wave*_ready/`）は対象外。

## 2026-12-18 の Scene 6 機体 v01

- [x] [CSM・LM の FBX 原本と Blender 調整版](../opening-previs/render-inputs.md#scene-6-の機体-v01) を Drive の `tripo_blender` に保存し、親フォルダ・サイズ・SHA-256 を照合。[台帳](models.yaml) は130件、ローカルの SHA-256 一覧は106件すべて一致。
- [ ] 組み込み時に [両機の接触と境界辺、LM の脚の非対称性](../opening-previs/v4-qa/s06_step_a/review.md#tripo-max-v01-のモデル確認) を再確認する。

## 2026-12-18 の Scene 2 復元

- [x] [追加 ZIP と GLB 4点](../opening-previs/render-inputs.md#scene-2-追加モデルの復元2026-12-18) を復元し、元の SHA-256 と照合。ローカルの現行一覧102件と v4 一覧36件も全件一致。
- [x] 4点を個別の Drive ID で登録し、[一覧](models.md) と [YAML](models.yaml) を再生成。全126件の内訳は Git 19件、Drive 86件、FBX 原本21件。ZIP 限定は0件。マンモスの個別 ID も再生成時に保持する。
- [x] Drive に個別 GLB 4点、追加 ZIP、[12月18日の台帳と SHA-256 一覧](README.md#3dモデル) を保存。7件の親フォルダ、サイズと Drive 側の SHA-256 を照合。前日の控えは保持。Drive からの全件再ダウンロード、Colab 描画、iOS 実機検証は未実施。
- [x] Scene 5 の照合処理を共通台帳の `tripo_blender/` 配下に限定。旧 pass10 の読込記録3件に対し、残存 ZIP は10件で一覧不一致を検出。記録に対応する3件を一時 ZIP に取り出し、台帳・ローカル・ZIP・読込記録の一致を確認。
- [x] 台帳の再生成検査、YAML 解析、ローカルリンク、`mise exec -- bash tools/check.sh` を確認。Flutter テスト711件通過。

## 2026-12-17 の整理

- [x] 絵コンテ v4 の原画32枚を含む ZIP を展開検査し、3枚の一覧画像と保管。r100 の比較ボードは Scene 05 に分離。
- [x] 3Dモデルに混在していた36項目を OP制作へ移し、移動先と既存 ID を照合。原本の ZIP 21点と FBX 21組を分け、FBX はファイル ID とサイズを照合。
- [x] 8K FBX 6点を補完。加工済みモデルと付属ファイル、背景・地面の計98件はローカルで SHA-256 一致を確認。Drive から全件を再ダウンロードしてのハッシュ検査は未実施。
- [x] [YAML 台帳の控え](https://drive.google.com/file/d/18aqLOhz7Gbh-xkOpzlCEwT2JBTZ85CTl/view) を保管。Git 19件・Drive 82件・FBX 原本21件。台帳の再生成、YAML 解析、原本と加工後の対応、資料のローカルリンク、旧パスの残存、Colab コードの構文を確認。
- [x] ゲームの依存方向・研究・地図・配布関連の検査、書式、Flutter 静的解析は通過。前回は待受制限で開始できなかった Flutter テストも、今回の `bash tools/check.sh` で711件すべて通過。iOS 実機検証と Colab 描画は未実施。
- [x] 上記の控え122件に [Scene 2 追加 ZIP](../opening-previs/render-inputs.md#動画とモデルの保管先) の4件を加え、リポジトリの台帳126件を照合。ローカルの現行 SHA 一覧98件も再確認。Drive の控えは変更していない。

## 次の確認

- [ ] 新しい環境でモデルを復元するとき、[復元手順](../opening-previs/render-inputs.md) に従い取得後のハッシュを確認する。
- [ ] 次回のモデル追加時は [台帳の更新](README.md#台帳の更新) に沿って一覧と YAML を同時に更新する。
