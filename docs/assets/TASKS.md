# 素材の保管・検証

[素材トップ](README.md) ／ [OP の進捗](../opening-previs/TASKS.md)

## 2026-12-17 の整理

- [x] 絵コンテ v4 の原画32枚を含む ZIP を展開検査し、3枚の一覧画像と保管。r100 の比較ボードは Scene 05 に分離。
- [x] 3Dモデルに混在していた36項目を OP制作へ移し、移動先と既存 ID を照合。原本の ZIP 21点と FBX 21組を分け、FBX はファイル ID とサイズを照合。
- [x] 8K FBX 6点を補完。加工済みモデルと付属ファイル、背景・地面の計98件はローカルで SHA-256 一致を確認。Drive から全件を再ダウンロードしてのハッシュ検査は未実施。
- [x] [YAML 台帳の控え](https://drive.google.com/file/d/18aqLOhz7Gbh-xkOpzlCEwT2JBTZ85CTl/view) を保管。Git 19件・Drive 82件・FBX 原本21件。台帳の再生成、YAML 解析、原本と加工後の対応、資料のローカルリンク、旧パスの残存、Colab コードの構文を確認。
- [x] ゲームの依存方向・研究・地図・配布関連の検査、書式、Flutter 静的解析は通過。前回は待受制限で開始できなかった Flutter テストも、今回の `bash tools/check.sh` で711件すべて通過。iOS 実機検証と Colab 描画は未実施。
- [x] 上記の控え122件に [Scene 2 追加 ZIP](../opening-previs/render-inputs.md#動画とモデルの保管先) の4件を加え、リポジトリの台帳126件を照合。ローカルの現行 SHA 一覧98件も再確認。Drive の控えは変更していない。

## 次の確認

- [ ] Scene 2 の再制作前に追加 ZIP の所在を確認し、ZIP と展開後の4件を照合する。
- [ ] 新しい環境でモデルを復元するとき、[復元手順](../opening-previs/render-inputs.md) に従い取得後のハッシュを確認する。
- [ ] 次回のモデル追加時は [台帳の更新](README.md#台帳の更新) に沿って一覧と YAML を同時に更新する。
