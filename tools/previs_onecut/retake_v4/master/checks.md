# 閲覧02の再確認と回帰検査

2026-12-26 JST、macOS 26.7.3 arm64、M5 Pro。実機のローカルキャッシュを使用した。合否の根拠は[独立最終審査](review.json)と[閲覧02の検査索引](../../assets/v4_retake_assets/master/screening02/proof.json)。検査コードは既存の承認記録・本編・ZIPを書き換えない。

## 短時間で照合する

リポジトリのルートで Python 3.11 以降の標準ライブラリだけで実行できる。本編・各シーン・試写資料・検査記録を含む制作キャッシュが必要。通常のリポジトリ検査には追加していない。

```bash
python3 -B tools/previs_onecut/retake_v4/master/recheck.py
python3 -B tools/previs_onecut/retake_v4/master/test_recheck.py
```

- [再照合](recheck.py)の[実測](../../assets/v4_retake_assets/master/checks01/recheck.log)は6.78秒、SHA-256を3,045パスで照合。審査と索引のSHAを固定し、全31カット、6境界、重点3件、撮影、試写、各章の静止画・試写・本番の最終合格を確認した。各シーンの承認時のファイル、手渡し、固定した検証記録とその中の Python・シェル・C++・JSON の延べ2,486件、撮影ログを照合した。3,235枚の通し番号・PTS・Chrome提示時刻、計時と光路の集計を確認。採用分の実測は27,315.619秒、平均8.443777秒/枚。
- 本編、クレジット、試写の全164件を基準SHAと比較。ZIP全体のSHAと収録名、展開検査記録も照合する。以前の試写の参照先を記録した一覧、HTMLとそのリンク先ファイルの変更を検知する。再展開、全入力の大型メッシュや原画の個別再計算、映像の再復号、実ブラウザ再生、目視審査は繰り返さない。詳細は[直結01](final01.md)と[閲覧02の全検査手順](final02.md)を参照。
- 対象が欠けている場合や検査不一致の際は標準エラーに FAIL を出して終了する。[異常系](test_recheck.py)では不正なSHA、カット欠番、境界の不合格、末尾の提示時刻の重複を、実ファイルを壊さずに検出した。[4件合格](../../assets/v4_retake_assets/master/checks01/failtests.log)。

## 共通検査

Flutter 3.47.7、Dart 3.13.5、bash 3.2.57。[共通検査の実行記録](../../assets/v4_retake_assets/master/checks01/check.log)。SDKのキャッシュ更新が制限されたため通常の権限確認を経た。初回の解析では既存の生成済み設定にRiveが含まれず、[エラー5件と警告1件](../../assets/v4_retake_assets/master/checks01/check_unresolved.log)で停止した。

ロック済みの Rive 0.14.11 がローカルにあり、追跡中のファイルとその時点の新規ソースを検証用に複製した。下記のオフライン復元と[共通検査](../../assets/v4_retake_assets/master/checks01/copycheck.log)の前後で[2,140件の変更なし](../../assets/v4_retake_assets/master/checks01/copy_diff.log)。検証用の一時コピーを片付けた後、実作業環境でも同じコマンドで無視対象の生成設定を復元した。復元前後の追跡ファイル差分と[3点のバージョン固定ファイル](../../assets/v4_retake_assets/master/checks01/versions.sha)のSHAが一致した。

```bash
export DART_SUPPRESS_ANALYTICS=true FLUTTER_SUPPRESS_ANALYTICS=true CI=true
flutter --no-version-check pub get --offline --enforce-lockfile
bash tools/check.sh
```

両環境で依存方向、98研究、都市建設、モバイル配布用検査6件、絵コンテv5検査8件、Dart書式193ファイル変更なし、静的解析指摘なし、Flutter 722件合格。iOS・Android実機やストア配布は未実施。

## OPの検査

```bash
export R=tools/previs_onecut/retake_v4
export A="$PWD/tools/previs_onecut/assets/v4_retake_assets"
export Q="$A/master/checks01" TMPDIR="$A/master/checks01"
bash "$Q/syntax.sh"
/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 -B -m unittest discover -s tools/previs_onecut/v3
/opt/homebrew/bin/python3.14 -B "$Q/links.py"
git diff --check
```

- [構文検査](../../assets/v4_retake_assets/master/checks01/syntax.sh)と[結果](../../assets/v4_retake_assets/master/checks01/syntax.log)。Python 3.14.10で370本をバイトコード出力なしでコンパイル、JSON 8件を読込、シェル17本を bash -n、Apple clang 21.0.0でC++17の2本を -fsyntax-only、Node.js 26.13.1でJS・CJS 2本と生成したブラウザ試験・閲覧02の埋込みJSを --check。すべて合格。
- Blender 5.3付属Python 3.13.13で[v3の回帰129件](../../assets/v4_retake_assets/master/checks01/v3.log)に合格。
- [リンク検査](../../assets/v4_retake_assets/master/checks01/links.log)は新規Markdownと既存docsの追加行にあるローカル参照1,027件（見出し・行指定17件を含む）を照合し、欠落0件。外部URLは接続しない。git diff --check は合格。未追跡ソースの別検査では scene02/final_frames.py の62行目と scene06/preview01.md の16行目に行末空白各1個を確認。既存の承認対象であり変更していない。インデックスに追加されたファイルはなく、映像・ZIP・試写キャッシュは無視対象。今回のソースに動画やバイナリの混入なし。
