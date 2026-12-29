# PCでのWeb試遊

[ゲーム開発の索引](../README.md) · [試作ごとの操作](../development.md#起動と遊び方) · [公開版の運用](github-pages.md)

ターン制 M1 と放置型の旧体験版を PC で試すための手順。iOS シミュレーターと同じゲーム進行・日本語 UI・FlutterScene 描画を使い、保存先はブラウザごとに分ける。

## 起動

[ゲーム用の作業ツリー](../../branches.md)のルートで環境を準備したあと、試す版を1つ選ぶ。通常の開発は `develop-game` で行う。以下のローカル試遊に Pages の公開操作は不要。

```sh
mise install
mise exec -- flutter pub get --enforce-lockfile
```

### ターン制 M1

```sh
MARS_ENTRYPOINT=lib/main_turn.dart mise exec -- bash tools/build_web_preview.sh
python3 -m http.server 8766 --bind 127.0.0.1 --directory site-preview/dist
```

Chrome で [M1](http://127.0.0.1:8766/) を開く。ルナの案内とアルカディアの街から始まる。

### 放置型の旧体験版

```sh
mise exec -- bash tools/build_web_preview.sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory site-preview/dist
```

Chrome で [旧体験版](http://127.0.0.1:8765/) を開く。`MARS_ENTRYPOINT` を省略すると `lib/main.dart` が選ばれる。

### 版を切り替えるとき

両方とも出力先は `site-preview/dist` で、次のビルド時に置き換わる。開いているタブを閉じてサーバーを停止し、もう一方の版をビルドする。
上記の例では版ごとに別のポートを使い、前の版の Service Worker とキャッシュが混ざるのを避けている。
WebGL2が利用できる環境を使用する。初回は3Dシェーダと描画の初期化に時間がかかることがある。
配信を終了する場合はHTTPサーバーのターミナルでCtrl+Cを押す。
Web LocksとService Workerを使うため、HTTPSまたはlocalhost/127.0.0.1で配信する。
HTMLファイルを直接開く方法では動作しない。

`tools/build_web_preview.sh` はFlutterのreleaseビルドを作り、
[`tool/prepare_rive_web.py`](../../../tool/prepare_rive_web.py) でルナ用の Rive WASM、互換版、ライセンスを同梱する。
その後に `tools/prepare_web_preview.py` でオフライン用ファイルを生成して
`site-preview/dist/` に配布物を配置する。
Flutter SDK・依存は `mise.toml`、`pubspec.yaml`、`pubspec.lock` で固定する。

| 対象 | 採用版・設定 |
| --- | --- |
| Flutter / Dart | 3.47.7 / 3.13.5。今回のWeb対応でSDKは更新していない |
| flutter_scene | 0.24.3。ChromeのWebGL2で3Dを描画 |
| rive | 0.14.11。rive_native 0.1.11 に対応する WASM 44.0.0 を同一オリジンで配信 |
| package:web | 1.1.1を直接依存として固定。ブラウザ保存とWeb Locksに使用 |
| 日本語フォント | Noto Sans JPを `assets/fonts/NotoSansJP.ttf` に同梱 |
| フォントのライセンス | `assets/fonts/OFL.txt`。外部フォントホストに依存しない |
| Webビルド | release / JavaScript、`--no-web-resources-cdn`。描画エンジンも同梱 |

[リポジトリ同梱の Rive ランタイム](../../../third_party/rive/README.md) を、版と SHA-512 の照合後に展開する。
初回ビルドでも npm の取得やローカルの Rive CLI は不要。
配信元は `RIVE_NATIVE_WASM_HOST` にベースパス込みで設定する。指定のない Web 起動では原画を使い、CDN へは接続しない。

[ビルドスクリプト](../../../tools/build_web_preview.sh) は既定で `DEV_TOOLS=true` を設定し、どちらの版も開発用の保存枠を使う。
通常用の保存枠に切り替えるときは、以下のどちらか一方で `MARS_DEV_TOOLS=false` を指定してビルドし直す。

```sh
# M1
MARS_DEV_TOOLS=false MARS_ENTRYPOINT=lib/main_turn.dart mise exec -- bash tools/build_web_preview.sh
# 旧体験版
MARS_DEV_TOOLS=false mise exec -- bash tools/build_web_preview.sh
```

旧体験版では開発用の「+5分／+1時間／+1日」で工事や資源の蓄積を進められる。
新しい研究は都市の条件と共通 RP がそろうと即時に解放できる。M1 では「確定」するたびに1ターン進む。

## 操作を試す

**ターン制 M1** は [街づくりの手順](../development.md#ターン制-m1-を試す) に沿って地区を配置し、「予測」「確定」を試す。
再読み込みで未読の報告と次のターンが復元されるか確認する。

**放置型の旧体験版** は次の順に進める。

1. 「惑星マップ」で都市を選び、「都市開発」で区画の地形・隣接・費用を比較する。
2. 「研究ツリー」で研究と実証条件を見る。小画面は「全体表示」で経路を俯瞰できる。
3. 「設備・進行」の製造・受注／輸送・居住から計画を予約する。
4. 稼働状況の↑↓で外部受注と自分の計画の順番を変更する。支払済みの1回は継続する。
5. [月での拠点建設と火星探査](../progression/space-progression.md#進め方) を経て火星へ居住キットを送る。居住方式と区画を選び、居住地区を建設する。
6. 開発版の+5分／時間送りメニューの+1時間・+1日で経過を確認し、再読み込みで区画・予約・成果の保持を確認する。

設備の休止中、資金・資源不足、研究や分岐待ちも設備ごとに表示する。
金額・工程時間・設備能力は共通の `lib/domain/game_content.dart` が起点。

## 保存と複数タブ

[保存先の選択](../../../lib/infrastructure/save_factory.dart) でネイティブは `FileSaveStore`、Web は `BrowserSaveStore` を使う。
以下はローカル版の保存キー。[Pages 用に名前空間を指定](github-pages.md#ビルド設定と保存キャッシュの分離) した場合は [Web の保存先](../../../lib/infrastructure/save_factory_web.dart) が保存枠の先頭に名前空間と `_` を付ける。

| 保存枠 | ブラウザのlocalStorageキー |
| --- | --- |
| M1 通常 | `mars_terraforming.save.turn_p1_normal` |
| M1 開発用 | `mars_terraforming.save.turn_p1_development` |
| 旧体験版 通常 | `mars_terraforming.save.normal` |
| 旧体験版 開発用 | `mars_terraforming.save.development` |

1つのキーに現在と直前の2世代をまとめ、1回の `localStorage.setItem` で一括確定する。
各世代は SHA-256 付きの JSON。M1 では街・ターン・計画・報告、旧体験版では資金・進行時刻・計画・研究・報酬取得記録などを保存する。
現在世代が破損していれば正常な前世代を採用する。
両世代が破損している場合や未対応の形式の場合は、新規ゲームで上書きせず説明を表示する。

読み込み前に保存枠ごとのWeb Locksを確保し、開いている間は保持する。
同じ保存枠を別のタブでも開いた場合、2つ目は進行前に停止する。
最初のタブを閉じてから、2つ目を再読み込みすると再開できる。
保存内容が外部で変わった場合も、古い世界で上書きせず進行と後続保存を停止する。
時計を使ったロックの期限切れは設けず、端末時計変更の許容方針を維持する。

初回保存に失敗した場合は、ゲームを開始せず説明を表示する。
プレイ中の空き容量不足などは保存エラーを表示し、保存に成功するまでエラーを維持する。

ブラウザ保存はブラウザのプロファイルとorigin（スキーム・ホスト・ポート）に属する。
`localhost` と `127.0.0.1`、違うポート、SitesのURLは別セーブになる。
iOSのファイル保存からの移行・同期は行わない。
サイトデータを削除するとセーブも消える。プライベートモードの終了やブラウザによる
サイトデータの削除でも保持されない場合がある。Googleバックアップはまだ未実装。

## オフライン配信

初回アクセスではアプリ一式の取得とキャッシュ完了のため通信が必要。
取得後のゲーム進行・描画・保存にサーバー接続は必要ない。
キャッシュ完了後は同じURLのオフライン再読み込みも使える。
ブラウザのキャッシュやサイトデータを消した場合は、再取得のため通信が必要になる。

`tools/prepare_web_preview.py` が配布物の内容ハッシュを使った
`offline_worker.js` を生成する。アプリ・CanvasKit・Scene・日本語フォントを
同じoriginから取得し、ゲーム専用のキャッシュへ保存する。
`web/flutter_bootstrap.js` ではFlutterの旧Service Workerを登録せず、
オフラインキャッシュをこのworkerに一本化している。
ブラウザ保存とアプリ配布用キャッシュは別で、アプリ更新時のキャッシュ変更でセーブを消さない。

## ブラウザ検証

まずゲームの進行・保存・UIを検証する。

```sh
mise exec -- bash tools/check.sh game
```

M1 の画面と再開の検証結果は [M1 の現在地](../TASKS.md#m1-の現在地2026-12-27) を参照する。
以下の自動操作は **旧体験版の開発用ビルド** をポート8765で配信してから実行する。
インストール済みPlaywrightとChromeを指定できる。個人のChromeプロファイルは使用せず、
検証用の独立したブラウザコンテキストを作る。

```sh
PLAYWRIGHT_MODULE='/path/to/node_modules/playwright' \
CHROME_BIN='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' \
MARS_BASE_URL='http://127.0.0.1:8765/' \
node tools/web_smoke.cjs
```

PlaywrightがNodeのモジュール検索パスにあれば `PLAYWRIGHT_MODULE` は省略できる。
Playwright管理下のChromiumを使う場合は `CHROME_BIN` も省略できる。
この自動操作は「+5分」を使うため、既定の開発用ビルドで実行する。

[自動操作](../../../tools/web_smoke.cjs) では、製造反復の順序と支払済み工程の継続、都市の条件と研究の即時解放、
着工と保有上限、再読み込み、2タブ目の停止、オフライン再読み込みなどを検証する。
外部ホストからのリソース取得がないことを確認し、スクリーンショットを `docs/screenshots/` に出力する。
`MARS_SCREENSHOT_DIR` で出力先、`MARS_SAVE_KEY` でPagesなどの保存キーを指定できる。
実施結果と残る確認事項は [開発・検証の引き継ぎ](../development.md) に記録する。
iOS実機・Android・別ブラウザの検証とは区別する。

### 検証プロセスの終了待ちの修正（2026-10-13）

原因は検証用Chromeから起動したGoogle Updaterへの標準出力・標準エラーの継承だった。
Playwrightはブラウザの子プロセスの `close`（stdioの終了を含む）を待つ。
Chrome本体が終了してもUpdaterが同じソケットを保持することを、NodeとUpdaterの
ファイル記述子・ソケット識別子の一致で確認した。再現時の `browser.close()` は約110秒待った。
[Nodeのcloseイベント](https://nodejs.org/api/child_process.html#event-close)

両スクリプトのChrome起動に `--disable-updater-scheduler` を追加した。
Chromium自身のブラウザテストでも使用する引数で、この検証プロセスでのUpdater起動を抑える。
通常のChromeやOSの更新設定は変更しない。
[Chromiumのテスト](https://chromium.googlesource.com/chromium/src.git/+/21b80f4fd64669a95201f9d192258355a264dfbb/chrome/test/base/in_process_browser_test.cc)

context・pageの生成も `try/finally` 内へ入れ、初期化失敗時も起動したbrowserを閉じる。
context終了処理が例外になってもbrowser終了を試みる。最終 `result: PASS` は両方のclose後に出し、
エラー時は `process.exitCode = 1` として後片付け後に自然終了させる。
[Playwrightの終了順序](https://playwright.dev/docs/api/class-browser#browser-close)

macOS 27.0.1 / Node 26.5.0 / Playwright 1.57.0 / Chrome 154.0.8037.99 で確認。
公開main/developを使い、独立したブラウザ・セーブで実行した。

| 検証 | 結果 | 経過時間 |
| --- | --- | --- |
| `pages_smoke.cjs` 連続2回 | 各回とも全項目PASS、自然終了0 | 11.7秒 / 8.5秒 |
| `web_smoke.cjs` | 開発循環・保存・オフラインがPASS、自然終了0 | 17.2秒 |
| Pagesの接続先を利用できないURLに変更 | 最終PASSなし、自然終了1 | 1.6秒 |
| `newContext()` / `newPage()` に例外を注入 | 最終PASSなし、各回とも自然終了1 | 各0.5秒 |

別の親プロセスから子の終了コード・終了シグナル・Chrome PID消滅を検査した。
90秒の監視上限は全6ケースで作動せず、手動kill・強制的な成功終了は使っていない。
追加の計測実行でも `browser.close()` は約0.28秒で完了し、Nodeの通信リソースが
なくなってから `beforeExit=0` / `exit=0` になることを確認した。
初期化例外の注入と詳細計測は一時preloadを使い、通常スクリプトには残していない。

通常の再確認は上記コマンドを使い、公開時には [Pages のビルド元](github-pages.md#ブランチ運用)も照合する。
PASS 出力と、シェルへ戻った際の終了コード 0 を確認する。
両スクリプトの `node --check` と `git diff --check` も成功。
ゲーム・保存処理・配信YAMLは変更していないため、この修正ではローカルのFlutterテストや
iOSの再実行は行っていない。ブラウザ検証はこのMacのChromeが対象。
修正は [4594759](https://github.com/yakitama5/mars-terraforming/commit/4594759) に記録した。

## 初期版のSites配置履歴

都市・惑星の戦略試作の更新先はGitHub Pages。以下は初期試作の保存記録。

所有者向けの非公開試遊として配置済み（2026-10-13）。
[Web試遊URL](https://mars-terraforming-playtest.yakuran01.chatgpt.site) のデプロイ成功をSitesで確認。
Chromeの実操作は同一配布物のlocalhost版で検証済み。ホスト先の認証を含む操作は未検証。
一般公開やiOS版の配信先変更を意味しない。

| 項目 | 値 |
| --- | --- |
| Sites project ID | `appgprj_6acd985756048191813dd5e095593a45` |
| 専用ソースディレクトリ | `site-preview/` |
| Sites設定の原本 | `tools/site_hosting.json`（Gitで管理） |
| 生成したSites設定 | `site-preview/.openai/hosting.json` |
| 静的配布物 | `site-preview/dist/`（ビルドから生成） |

Sitesへ同期する範囲は `site-preview/`。ゲームの開発元はこのリポジトリのFlutterソースに保つ。
`dist/`を直接編集せず、Flutterソースとビルド・梱包スクリプトを変更して再生成する。
`tools/site_hosting.json` のproject IDは同じ試遊サイトを更新するために保持する。
ビルド時にこの設定を `site-preview/.openai/hosting.json` へコピーする。
Sites専用の入れ子Gitをゲーム本体へ誤登録しないよう `site-preview/` 全体をignoreし、
ゲーム本体ではFlutterソース・生成手順・Sites設定原本を管理する。

配置記録:

- Source commit: `6c32ff5be9b7796118e66e831ba63d21f1df8a0e`（Sites専用Git）。Sites初回配置時点ではゲーム本体のGitは未コミットだった。
- Saved version: `appgprj_6acd985756048191813dd5e095593a45~appgver_1132ecb4aab88191930c8294278a008c`
- Deployment: `appgdep_6acd9db7eb1c81918cf5385f9270d5d2`、状態 `succeeded`。
- 公開範囲は所有者のみを維持。アクセス制御は変更していない。
- ローカル確認サーバーは配置完了後に終了。再確認時は上記コマンドで起動する。
- Sites helper実行時はNodeをPATHへ含める。最初の梱包はPATH不足で失敗したが、
  同じSite ID・ソースのまま再実行して成功。認証トークンはファイルへ保存していない。
