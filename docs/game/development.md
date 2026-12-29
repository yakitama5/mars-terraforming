# 開発・検証の引き継ぎ

[ゲーム開発の索引](README.md) · [採用版](#作業環境と採用版) · [起動と遊び方](#起動と遊び方) · [構造と検証](#構造とハーネス) · [Web 試遊](release/web-preview.md)

開発の優先項目は [ターン制 M1 の UI 見直し](TASKS.md#ターン制への転換m1-の-ui-見直し)。通常の `flutter run` は放置型の旧体験版を起動する。
M1 の iOS 確認にはシミュレーターを指定する。[内部テスト配信](release/mobile-cd.md#配信経路) は別途、手動で行う。

[ゲーム用の作業ツリー](../branches.md)は `develop-game` を使う。以下のコマンドはそのルートから実行する。Flutter の依存解決とビルドは各作業ツリーで行い、生成先の `.dart_tool/` と `build/` は分ける。確認後の統合先と手動配信元は `main`。[Pages の開発版](release/github-pages.md#ブランチ運用)では、従来の URL と保存名を引き続き使う。

## 旧体験版の更新履歴

<details>
<summary>2026年10〜12月の変更と検証を開く</summary>

以下は各変更を実施した時点の記録。検証件数、配信済みの版、保留中の課題には当時の状況を残す。

2026-12-23に会話と初回案内の立ち絵を Rive に移行した。
立ち絵の単独起動は `mise exec -- flutter run -t lib/mina_preview.dart`。
[ルナの立ち絵](experience/mina-expressions.md#rive-の立ち絵) に入力、検証結果、RML と PNG の更新、Editor 連携の手順をまとめた。
今後のキャラクターは[比較動画](../videos/mina-live-portrait.mp4)の右側を基準にする。待機を抑え、話し始めと表情の変化に合わせて頭と髪を動かし、表示サイズごとに調整する。

2026-10-26進行方針: 都市の基盤と研究固有条件、即時着手、人口に応じた資金/RP上限、
専門職の人数管理廃止を採用した。研究へ追加時間は設けない。
実装・仮値・保存移行・最新検証と内部配信結果は[都市基盤と即時着手](progression/city-progression-v11.md)を参照する。
以下の予約や人員配分を操作する手順は、旧版の記録として扱う。

2026-10-26回答反映: ユーザーは「実際の比率を保って一律に拡大（模様や環が少し分かる）」を明示採用。
地球/木星/土星の角径に共通128倍を適用し、太陽1倍・主火星/全球/近接表示は維持する。
描ける大きさの球には光点を重ねず、未分解の場合だけ0.5〜1.5 render pxで点像をfadeする。
下記1倍版は回答到着前の履歴。最終倍率と検証・反映は[タイトル画面](title/title-screen.md)へ記録する。
全684テスト・解析・Web release/独立Chrome・最終iOS GPUが成功。実meshの角径/惑星間比率を4時点で照合し、
環/本体比・PSF停止・既存の開始/再開/保存・主火星/施設・全球/近接表示も通過した。実機性能は未測定。

2026-10-26遠景の縮尺: ユーザーの実際のサイズ感へ寄せる依頼により、地球/木星/土星と太陽光球の
角径を実半径・実AU距離から1倍で求める。主火星とゲームの全球/近接表示は維持する。
遠景はカメラ起点へ置き、実際の惑星→太陽の光方向を使う。未分解天体は弱い1pixelの光学点で補い、
球/環を最低pixelへ拡大しない。[物理値・計算・PSFと検証](title/title-apparent-scale.md)を参照。
全684テスト・解析・Web release/Chrome・iOS実GPUが成功。角径の4時点照合と光点の投影/自己深度も確認した。
PR #54→#55でmain `b5a459318d8ba88e67ceb5aba4816ce67338481c`へ反映。
全CI/Pages SHA・公開両版Chrome・Android1601/iOS16.1の内部配信とrecord/digest/cleanupまで照合した。
確定記録は[タイトル画面](title/title-screen.md)と両PR本文を参照。実機性能はユーザー確認予定。

2026-10-26追加依頼: 採用モデルの品質を維持し、火星の地表がカメラからも自転して見える視点へ変更する。
カメラ周回は火星自転の25%とし、地形・施設・大気を一体で回す。遠景には木星・土星を追加する。
土星は立体の環と球体との遮蔽・相互影を持つ。天体の開発/研究/解放・保存形式は変更しない。
素材の出典と再生成は[木星・土星の台帳](title/title-gas-giant-assets.md)、検証と反映は[タイトル画面](title/title-screen.md)へ記録する。
全674テスト・解析・Web release/Chrome・iOS実GPUが成功。統合試験のPNGは独立ファイルとして保存し、
結果JSONは画像名/byte数だけを残す。SDK既定の画像byte再保存による作業容量不足を避ける。
PR #52→#53でmain `402ff2cc4461b0ed2650b9f276ad7ddd8525db79`へ反映し、
全CI/Pages SHA・公開両版Chrome・Android1501/iOS15.1の内部配信とrecord/digest/cleanupを確認した。
実機評価はユーザー確認予定。配信後の詳細記録は[タイトル画面](title/title-screen.md)と両PR本文を参照。

2026-10-26追加修正: 写実モデルは採用評価。タイトルと開始操作はモデル読込を待たずに出し、
背景だけ準備後900msで黒からフェードインする。地球/太陽/星空の見かけは共通の自転・公転で変わり、
小さくした宇宙機は火星中心の傾斜楕円を接線へ姿勢を向けて回る。
惑星マップの地球/火星も観測画像・実測地形を共有し、都市のトゥーン箱庭と月は維持する。
画像/地形は生存Scene間で共有、材質パラメーターはScene別。静的cacheは弱参照と読込中Futureだけを持つ。
今回の最終検証・反映結果は[タイトル画面](title/title-screen.md)へ追記する。
全665テスト・Web/iOS GPU検証後、PR #50→#51でmainへ反映し、Android1401/iOS14.1の内部配信、
全CI/Pages SHAと公開両版のChrome表示・操作も確認した。配信後の詳細記録は上記文書と両PR本文を参照。

以下は直前の配信版の記録（開始のロード待ちは上記指示で更新）。
2026-10-26追補: タイトルをNASAの観測画像/MOLA実測地形、ESOの全天写真、NASAの詳細宇宙機へ更新。
起動は素材とシェーダーのロード完了後に開始操作を有効化し、下端のCreditsで素材条件を確認できる。
独自build hookと固定版hooksを採用し、GLBと`.fmat`を対象環境へ事前変換する。
描画は最大30fps・倍率2、全天写真のGPU最大辺4096。全652テスト・解析・Webスモークが成功。
最終照明/姿勢と4k星空でiOS GPU試験・撮影も成功。全CI後にmainへ反映し、
Android1301/Google Play internalとiOS13.1/TestFlight内部配信、公開通常版/試遊版のChrome試験も確認した。
実機負荷と長時間の熱・メモリは未測定。
詳細は[タイトル画面](title/title-screen.md)、再生成は[タイトルの素材とbuild hook](#タイトルの素材とbuild-hook)を参照する。

2026-10-25追補: [3Dタイトル画面](title/title-screen.md)を毎回のコールド起動で表示する。
保存の読み込み/初回保存が成功してから、タップ/クリックまたはEnter/Spaceで新規はOP、既存はゲームへ。
背景復帰だけではタイトルへ戻らない。新規の資金保護・既存の放置進行と保存ガードを維持する。
タイトルのGPU通し検証は `integration_test/title_screen_test.dart`、一時保存だけを使う。
全球気温/気圧は未実装で、タイトルの色・大気光・雲は既存火星施設を根拠にした装飾表現。

2026-10-21追補: [研究施設の地図建設](city/map-buildings.md)により、優先12系統を都市の区画へ建設する。
通常2棟・大型専有、施設ごとの仕事、配属、局所在庫、電源共用と蓄電、機体の整備・再出発を追加。
既存設備と支払済み工程を保持し、schema 2 / content district-10へ移行する。
以下のdistrict-9以前は当時の記録。最終検証とmain・内部テスト反映は上記の実装記録を参照する。

過去記録（以下は今回の実装承認前の企画時点）:

2026-10-21企画追補: [研究から街が変わる施設拡張案](progression/city-building-expansion-proposal.md)を作成。
研究施設を地図へ建て、外観・役割・都市から次の天体への循環を深める方向を記録した。
区画内併設・32候補・優先12系統は未採用の案で、今回アプリの実装・配信は行っていない。
文書の件数・研究ID・リンク・差分を確認。数値試走、ゲームテスト、両OS検証は未実施。

2026-10-21追加: [研究と施設の段階表示](research/facility-research-unlocks.md)により、
研究が必要な新設施設は対応研究をすべて解放した後だけ都市開発へ表示する。
研究不要の基礎施設と既設/予約の確認は保持し、費用・研究前提・保存形式は変えない。

2026-10-21追補: [天体の段階開発](progression/space-progression.md)を追加。現在はschema 2 / content district-9。
新規世界では地球→初打ち上げ→月面基地・打ち上げ基地→火星探査→火星の順で解放する。
旧世界の火星進捗と未完了予約は継続する。以下のdistrict-8以前の説明は当時の履歴。
今回の全体チェックは564テスト・静的解析が成功。iOS Simulator通し試験とWeb releaseビルドも成功した。
月と宇宙エレベーターの実画面、仮値、未実施の実機/長期検証は上記の記録を参照する。

更新: 2026-10-20。最新の発見順は[必ず子へ深まる研究](research/research-discovery-depth.md)、
配置は[横へ深まる研究ツリー](research/research-horizontal-tree.md)、
人員・RP・詳細の開閉は[小画面対応](research/research-mobile-ui.md)を参照。
4分類・共通RPの研究ツリーは未選択で全幅表示し、技術の選択後に詳細を開く。
ヘッダーは共通RPと使用中/部門総数の人員を表示。科学メモの導線を外し、全研究に創作文を表示する。
進行データはcontent district-8。以下の過去の日付の検証は各段階の履歴として扱う。
導入変更は [3Dの未来序章](experience/cinematic-introduction.md) を参照。
表情素材、表示の使い分け、動きと検証の詳細は [ミナの表情](experience/mina-expressions.md) を参照。
今回の統合結果は [青い地球と物語の改善](experience/blue-horizon-improvements.md) を参照。
再開時は [決定と保留事項](decisions.md) と [進捗](TASKS.md) を参照。
Android / iOSの署名・ストア登録・内部テストCDは [モバイル内部配信](release/mobile-cd.md) を参照。
2026-10-20の研究相談に続き、ユーザーは実装・細かいコミット・main反映・内部配信を依頼した。
過去の「まだ実装しない」を更新し、4分類・共通RP・段階発見と都市設備／機体の導入を実装する。
[実装・移行・検証](research/research-implementation.md)、[研究候補](research/research-tree-catalog.md)、
[解放先の企画](research/research-unlocks.md)を参照。進行データはcontent district-8、schema 2を維持。
円形の箱庭はユーザーから「いい感じ！」と評価され、以後の見た目の基準とする。細部は引き続き調整対象。
前回の変更と検証は [製品としての操作性レビュー](experience/product-usability.md) を参照。
案内と通知の基盤は [導入ガイド](experience/first-hour-guidance.md)、採用した景観は [円形の箱庭](city/circular-terrarium.md) を参照。
前回の接写・素材・投影影は [箱庭景観](city/city-diorama.md) を参照。
施設先行の配置操作は [六角地形と街区配置](city/district-landscape.md) を参照。
前版の地形・指令画面の基盤は [地形と指令UI](city/terrain-command-ui.md) を参照。
序盤の数値・機関運営は [並行開発と機関運営](progression/agency-development.md) を参照。
前段の変更と検証は [序盤の投資と予約の見通し](progression/early-development.md)、
20時間の方針・投資の基礎数値は [都市投資と序盤のペース](progression/investment-pacing.md)、
球体・六角区画・研究ツリーの初期改善は [戦略試作の記録](progression/strategy-prototype.md) を参照。
企画書は原本を保持。仮仕様は `decisions.md` に分けた。

</details>

## 作業環境と採用版

[リポジトリ](https://github.com/yakitama5/mars-terraforming) の名前は `mars-terraforming`、Dart のパッケージ名は `mars_terraforming`。
コマンドは [mise.toml](../../mise.toml) と [pubspec.yaml](../../pubspec.yaml) のあるルートから実行する。
[Android](../../android/app/build.gradle.kts) と [iOS](../../ios/Runner.xcodeproj/project.pbxproj) では、どちらの起動口もアプリ ID `io.github.yakitama5.marsterraforming` を使う。
初期の雛形で使った `com.example.marsTerraforming` から切り替えた経緯は [内部配信の記録](release/mobile-cd.md) に残している。

| 対象 | 採用版・記録 |
| --- | --- |
| Flutter stable | 3.47.7 / framework abaf9c523780a608bd46686fd5e53740a07077f8 |
| Dart（付属） | 3.13.5 |
| FlutterScene | 0.24.3、最低Flutter3.47.0 / Dart ^3.10.0 |
| 立ち絵 | [rive](https://pub.dev/packages/rive/versions/0.14.11) 0.14.11、rive_native 0.1.11、Rive CLI 1.16.0 |
| Xcode / Simulator runtime（検証時） | 26.1.1 / iOS26.1 |
| 依存の固定 | [pubspec.yaml](../../pubspec.yaml) で直依存、[pubspec.lock](../../pubspec.lock) で推移依存を固定 |
| SDK管理 | mise.toml、SDK制約も完全一致 |
| ffmpeg（OP 制作用） | 9.0.2（`conda:ffmpeg`）。ゲームの実行・ビルドには不要 |
| タイトルのbuild hook | hooks 2.0.2をpubspec/lockfileへ固定。FlutterScene 0.24.3のbuildScenes/buildMaterialsを使用 |

着手時の公式確認:
[Flutter公式配布JSON](https://storage.googleapis.com/flutter_infra_release/releases/releases_macos.json)、
[SDK archive](https://docs.flutter.dev/install/archive)、
[flutter_scene公開版](https://pub.dev/packages/flutter_scene)、
[pub.dev API](https://pub.dev/api/packages/flutter_scene)。検索結果の過去の版で固定しない。
3.47.7 macOS arm64 SDKのSHA-256は
`dd9da574c3168460550117eb0e8dd0313ae934fabf64a82a6d557fff5fd1422e`。

iOS/macOSはInfo.plistで `FLTEnableFlutterGPU=true`、AndroidはmanifestのEnableFlutterGPUを設定。
iOSのInfo.plistとDart側の両方で横画面指定。iPadは試作中fullscreen。
タイトルのGLB・独自シェーダーは`hook/build.dart`で事前変換する。
Scene依存自身のシェーダー生成と併せて生成物を配布時に同梱し、起動時の素材取得は不要。

## 起動と遊び方

### iOS シミュレーターでの準備

```sh
mise install
mise exec -- flutter pub get --enforce-lockfile
mise exec -- flutter devices
```

起動したシミュレーターの ID で以下の `SIMULATOR_ID` を置き換える。
`--dart-define=DEV_TOOLS=true` を指定すると開発用の保存枠を開く。Web のビルドは [Web 試遊ガイド](release/web-preview.md#起動) を参照する。

| 起動口 | 通常枠 | 開発枠 | 進行 |
| --- | --- | --- | --- |
| [ターン制 M1](../../lib/main_turn.dart) | `turn_p1_normal` | `turn_p1_development` | 計画を確定すると1ターン進む |
| [放置型の旧体験版](../../lib/main.dart) | `normal` | `development` | 端末の時刻で進む。開発枠では時間を送れる |

[ターン制の保存枠](../../lib/application/turn/turn_save_slot.dart) は旧体験版から独立している。切り替え時のセーブ変換は行わない。

### ターン制 M1 を試す

```sh
mise exec -- flutter run --target=lib/main_turn.dart -d SIMULATOR_ID
```

1. ルナの説明から「街づくりを始める」を押す。アルカディアの25ターン目から始まる。
2. 25・29・33ターン目には3候補から開発ドクトリンを1つ選ぶ。条件を満たす配置で地区の生産が増える。
3. 地図で区画と地区を決める。初期は5地区、上限は15地区。1ターンに建てられる地区は1つで、建てずに進むこともできる。
4. 「予測」でこのターンと次のターンの収支を比べ、「確定」で進める。計画や未読の報告は再起動後も確認できる。
5. 40ターン目までに住民25.0万人以上と水・食料・機材・電力の各収支0以上を同時に一度でも満たせば試作目標に達する。達成後も40ターン目まで続けられる。

[シナリオ定義](../../lib/domain/game_content.dart) · [ターンの計算と目標](../../lib/domain/turn/turn_resolver.dart) · [操作と保存](../../lib/application/turn/turn_game_controller.dart) · [試遊結果と制約](TASKS.md#m1-の現在地2026-12-27)

### 放置型の旧体験版を試す

```sh
mise exec -- flutter run --target=lib/main.dart -d SIMULATOR_ID
```

1. タイトルから開始する。新規ゲームは [40秒の3D序章](../../lib/presentation/mission_cinematic.dart)、ルナとの会話と命名、初回案内へ進む。OP はスキップできる。
2. 「都市開発」で施設と区画を比較し、費用・条件がそろえば着工する。「研究ツリー」の4分野では、都市基盤と個別の条件を満たし、共通 RP を使うと即時に技術を解放できる。
3. 「設備・進行」で製造・受注・輸送を管理する。「予約の見通し」は着工済みの建設や製造・輸送の反復を試算する。研究・建設・設備導入の先行予約や個別の人員配分は廃止した。
4. 衛星打ち上げ後に月へ居住キットを送り、月面基地と打ち上げ基地を建設する。火星探査と初輸送を経て居住方式を選び、火星に居住地区を建設する。
5. 再起動すると不在中の進行を反映する。開発用は「+5分」「+1時間」「+1日」で試せる。

[都市基盤と即時着手](progression/city-progression-v11.md) · [地球・月・火星の段階開発](progression/space-progression.md) · [ルナの演出](experience/mina-expressions.md)

<details>
<summary>過去の操作記録　先行予約を廃止する前の手順</summary>

毎回のコールド起動でタイトルと開始操作を表示する。タップ/クリックまたはEnter/Spaceで開始し、背景は別途フェードインする。
新規ゲームは40秒の3Dの未来序章から、ミナとの3幕の会話へ進む。地球の街・火星の街・輸送ロケットを命名して開発を開始する。
OPはスキップ可能。既存セーブでは自動再生せず、「ガイド」で再視聴・全都市の改名ができる。

1. 「惑星マップ」は地球だけから開始する。初打ち上げで月、月面開発と火星探査で火星を選べる。球体を回転・拡大できる。
2. 「都市開発」で区画を選び、地図上の「保存」。別の区画/都市で「比較」を開くと増強と展開の費用・工期・隣接効果を比べられる。
3. 「研究ツリー」で4分類を切り替え、発見した技術を選んで必要RP・導入先を確認する。
   必要量があれば確実に解放し、不足時はRP待ちを予約する。詳細を閉じると全幅へ戻る。
4. 「設備・進行 → 製造・受注／輸送・居住」で受注・製造・輸送を予約する。
   衛星打ち上げ→月へキット2基→月面基地・打ち上げ基地→火星探査→火星輸送と進める。
5. 「稼働状況」で次の予約を↑↓変更。「予約の見通し」で30分/1時間/8時間後を試算し、必要なら順序を組み替える。支払済みの現在の1回は継続する。
6. 初回の火星輸送後に居住方式を選び、火星の都市区画へ居住地区を建設すると24人が入居する。通知かガイドの「物語の記録」でドーム/地下の居住編EDを鑑賞でき、同じ世界で続けられる。
7. 地区や研究の完成で次の都市・製造・輸送を解放し、現地実証を進める。
8. 通常は端末時刻で進む。開発用は「+5分」と時間送りメニューの「+1時間／+1日」で確認できる。
9. 再起動時も同じ世界で予約の続きを進める。旧形式の市街・住民・成果・予約は保持する。

予約は設備ごとに並び、↑↓で次の着手順を変更できる。費用を確保済みの現在の1回は、
順序変更後も残り時間から続く。例えば工場の無期限受注中に居住キット製造を予約し、
キットの↑を押すと、現在の受注1回→キット製造→受注の再開となる。
反復をすべて取り消す必要はない。「次の予約」の停止アイコンは、未着手なら予約取消、
実行中なら現在の1回を最後に反復終了する。返金は行わない。
先頭が前提・資材・資金・分岐待ちなら後続も待つので、別の予約を前へ移動して配分を変えられる。
設備休止中も次の順番を編集でき、再開後は支払済みの現在の1回から続ける。

設備一覧は画面幅いっぱいに開き、広いPC画面は2列、iPhone横画面相当は1列で表示する。
各カードには稼働/休止と維持費、現在の進捗・残り時間、予約の種別・反復数・停止理由がある。
「惑星マップ」で球体へ戻る。「開発記録」は設備画面のサブタブで確認できる。

</details>

## タイトルの素材とbuild hook

タイトルの入力素材は`assets/title/planets/`・`assets/title/cosmos/`・`assets/title/spacecraft/`、
独自材質は`assets/title/shaders/*.fmat`に置く。採用元・利用条件・寸法・ハッシュは
[天体](title/title-assets.md)、[全天写真と太陽](title/title-cosmos-assets.md)、[宇宙機](title/title-spacecraft-assets.md)を参照する。
NASA/ESOの原素材を本作MITへ変更せず、アプリのCreditsと出典文書を併せて維持する。

`hook/build.dart`はFlutterScene 0.24.3の`buildScenes`・`buildMaterials`を呼ぶ。
通常のFlutter build/run/driveで、GLBから対象環境のScene、`.fmat`から対象GPU用のshader bundleと
参照情報を再生成する。`pubspec.yaml`は`flutter_scene_generated/`を同梱対象にする。
生成物を手編集せず、GLB・`.fmat`・hookの入力を変更して通常ビルドで更新する。
原GLBと生成Scene binaryをアプリへ二重に詰めない。
MROの元GLBは約4MB、生成Scene binaryは約39MB。配布容量・実行時メモリは区別し、
4k星空・惑星・機体・ポスト処理を合わせたAndroidのピークメモリは実測前として扱う。

```sh
mise exec -- flutter pub get --enforce-lockfile
mise exec -- bash tools/build_web_preview.sh
mise exec -- flutter build ios --simulator --debug
```

これらと`flutter test`/`flutter drive`は同じcheckoutで並列実行しない。
依存・フォーマット・進行と画面の単体検証は `mise exec -- bash tools/check.sh game`、
シェーダー/Sceneの生成とGPU読込はbuildと通し試験で確認する。

宇宙機の派生GLBを作り直す場合は、PillowとNumPyのあるPythonで以下を実行する。
固定コミットのNASA原素材を一時キャッシュへ取得し、元SHAを検証してから材質・補助normalを調整する。

```sh
python3 assets/title/spacecraft/prepare_assets.py
```

生成したGLBと`asset-manifest.json`を、[宇宙機台帳](title/title-spacecraft-assets.md)のハッシュ・
元の形状/画像の保持・外部URI非使用と照合する。標高や天体画像の再取得・縮小は
[天体台帳](title/title-assets.md)の8分割配置、経度/南北方向、単位、出力寸法とハッシュを使う。
現時点で天体画像の一括再生成スクリプトは同梱していないため、縮小画像を作り直す際は
同台帳の手順と実測値域を再確認する。出典の新版を自動的に採用しない。

ESOの元JPEGは6000×3000で同梱し、実行時のGPU読込は4096×2048に制限する。
素材を再取得した場合は、[全天素材台帳](title/title-cosmos-assets.md)の公式URL・SHA-256・CC BY 4.0と
`ESO/S. Brunier`の表記を照合する。ゲーム起動時の素材ダウンロード処理は追加しない。

タイトル専用のGPU通し試験は一時セーブだけを使う。

```sh
mise exec -- flutter drive --driver=test_driver/integration_test.dart \
  --target=integration_test/title_screen_test.dart -d SIMULATOR_ID
```

Webは配信したpreviewに対して`tools/title_smoke.cjs`を実行する。
Chrome/Playwrightの用意は[Web検証ガイド](release/web-preview.md)を参照する。
必要に応じて`MARS_BASE_URL`と`MARS_SCREENSHOT_DIR`を指定し、独立したブラウザcontextで
タイトルの読込、動き、大小画面、OP前の順序、既存継続とオフラインを確認する。
正式な通常/開発セーブで撮影しない。最新の結果と実機未測定の範囲は[タイトルの記録](title/title-screen.md)へ残す。

## 構造とハーネス

参考リポジトリ `material_github_searcher` の依存方向、版固定、チェック、
ドキュメントによる引き継ぎを採用。過剰なpackage分割を避け1package内で分離した。

| 場所 | 責務 |
| --- | --- |
| lib/domain | 純 Dart の数値定義・状態・時間またはターンの進行・保存インターフェース |
| lib/application | 操作・自動保存、放置型の時刻取得。ChangeNotifier で画面へ通知 |
| lib/infrastructure | ネイティブの2世代ファイル保存 / Webの2世代localStorage・Web Locks |
| lib/presentation | 日本語Flutter UI。計算結果を表示し、操作をcontrollerへ渡す |
| lib/rendering | FlutterScene。数値を受け取るだけでゲームの進行・保存を行わない |
| lib/main.dart | 放置型の起動口。composition root、保存先と開発枠の選択、横画面 |
| lib/main_turn.dart | ターン制の試作（M1）の起動口。専用の保存枠だけを開き、放置型の進行と画面は読み込まない |
| lib/domain/turn、lib/application/turn、lib/presentation/turn | ターン制の計算、操作と保存、画面。放置型とは互いに参照しない |
| tools/check_architecture.dart | 層を逆向きに参照しないか、放置型とターン制が混ざらないかを検査 |

ゲームの変更は下記の順で検証する。共通の設定や OP も変更するときは[統合時の検査](../branches.md#統合と配信)に合わせ、先頭のコマンドを `mise exec -- bash tools/check.sh` にして全体を確認する。

```sh
mise exec -- bash tools/check.sh game
mise exec -- flutter build ios --simulator --debug --target=lib/main_turn.dart
mise exec -- flutter drive --driver=test_driver/integration_test.dart \
  --target=integration_test/turn_city_test.dart -d SIMULATOR_ID
mise exec -- flutter build ios --simulator --debug --target=lib/main.dart
mise exec -- flutter drive --driver=test_driver/integration_test.dart \
  --target=integration_test/city_progression_test.dart -d SIMULATOR_ID
```

[基本チェック](../../tools/check.sh) と Flutter の test・build・drive は同じ checkout で順に実行する。並列実行すると native assets の生成が競合する。

- [ターン制の通し試験](../../integration_test/turn_city_test.dart) は25〜40ターン目の操作と途中・終了後の復元を確認する。
- [旧体験版の通し試験](../../integration_test/city_progression_test.dart) は都市の条件、即時着手、人員配分の撤去、保有上限と不在後の再開を確認する。従来の [prototype_test.dart](../../integration_test/prototype_test.dart) も同じ試験を呼ぶ。
- どちらも一時保存を使う。[ドライバー](../../test_driver/integration_test.dart) の画像出力先は `MARS_SCREENSHOT_DIR` で変更でき、省略時は `docs/screenshots` を使う。

## 初期版からの検証履歴

以下は各段階の履歴であり、テスト件数や未実施項目も当時の記録。
進行の数値と試験結果は [M1 の現在地](TASKS.md#m1-の現在地2026-12-27) と [旧体験版の都市基盤](progression/city-progression-v11.md) を参照する。

## GitHub Pages / main・developの初回公開

ユーザーの追加相談に合わせ、`.github/workflows/pages.yaml` と
[運用・公開手順](release/github-pages.md) を追加。当初GitHub側はPRIVATE・空だったが、ユーザーがPublic化し、
初回コミット、main/developの作成・push、両方のPages配信を承認。公開リポジトリを確認済み。
初回一式を9つの意味あるコミットに分け、両ブランチを同じ履歴でpush済み。
PagesはActions方式で有効化し、github-pages環境はmainとdevelopの2ブランチを許可。
既存の非公開Sites試遊URLはそのまま残っている。

- mainの通常版を `/mars-terraforming/`、developの時間送り付き版を
  `/mars-terraforming/develop/` へ同梱するワークフローで公開した。
- ビルドごとに `MARS_WEB_BASE_HREF` と `MARS_WEB_SAVE_NAMESPACE` を指定。
  namespace未指定なら既存Sitesの保存キーを維持し、ネイティブ保存は変更しない。
- CacheStorageの削除範囲をService Workerの配信パスに限定した。
  Pagesが除外する `.last_build_id`・`.gitignore` などの隠しファイルをprecache/配布からも除外し、
  存在しないファイルでキャッシュ登録が全失敗する問題を防いだ。
- main/develop相当のWeb releaseビルドをそれぞれ成功。
  2パスを同一localhost originで配信し、Chromeで `tools/pages_smoke.cjs` 成功。
  mainの時間送り非表示、developだけの時間送り、別の世界/保存/ロック、キャッシュ共存、
  両タブのオフライン再読み込みと操作を確認。Pages成果物にsymlinkはなかった。
  最初は検証完了後のブラウザ終了待ちが残ったため、ネットワーク状態を戻してcontextを閉じる
  後片付けを追加し再実行、終了コード0を確認。前回こちらで起動したSimulatorはデータを
  消さず終了し、ローカル検証サーバーも終了した。
- `bash tools/check.sh` 成功: 依存方向・整形・静的解析OK、84テスト成功。
- ワークフローのYAML、Bash6本、埋込Pythonの構文検査成功。
  仮のGitHub APIと一時ディレクトリで、SHA固定・2ビルド同梱・配信記録、
  main/developどちらかのHEAD更新時に古いビルドを配信しない条件を確認。
- [初回Actions配信](https://github.com/yakitama5/mars-terraforming/actions/runs/38349251445) 成功。
  両ブランチの解析・テスト・releaseビルドをGitHubのLinux環境で実行し、配信まで成功。
  配信対象は `52781db8e9d7fe21f8ef55dd136061e1fec0ca20`。
  最新の配信対象は [deployment.json](https://yakitama5.github.io/mars-terraforming/deployment.json) に記録する。
- 公開された [main](https://yakitama5.github.io/mars-terraforming/) と
  [develop](https://yakitama5.github.io/mars-terraforming/develop/) でChrome実操作を実施。
  `pages_smoke.cjs` 成功: 保存/ロック/キャッシュ分離、mainに時間送りなし、developのみ加速、
  両方のオフライン再読み込みと操作。終了コード0。
- 公開developで `web_smoke.cjs` 成功: 3D表示、設備順序変更、支払済み工程継続、順序保存、
  研究→製造→輸送→居住1棟/12人、2タブ目停止、報酬保持、オフライン再開。
  検証用ブラウザの終了待ちはcontextを先に閉じる修正で解消し、再実行で終了コード0を確認。
  実URLの [設備一覧](../screenshots/pages-equipment.png)・[居住完成](../screenshots/pages-habitat.png) を保存。
- 初回の自動run未登録は、リポジトリのActionsを一度無効化して元の設定で再有効化すると復旧した。
  ワークフロー単位の再有効化では改善しなかった。YAML・認証方法・push条件は変更していない。
  GitHub側のリポジトリ単位の状態不整合が疑われるが、内部原因は断定しない。
- developの [push配信38360523899](https://github.com/yakitama5/mars-terraforming/actions/runs/38360523899)、
  mainの [push配信38361236614](https://github.com/yakitama5/mars-terraforming/actions/runs/38361236614) が成功。
  どちらも `event=push`・`head_sha=c8ed72c`、deploy step実行成功、公開JSONのSHA/run一致を確認。
  両ブランチの84テスト・解析・Webビルドを再実行して成功。調査と復旧手順はgithub-pages.mdへ記録した。
- 復旧後の公開URLでChromeの `pages_smoke.cjs` の全機能チェックがPASS。
  保存/ロック/キャッシュ分離、時間送りの分離、両方のオフライン再開を再確認した。
  この時点ではPASS後にNodeの終了待ちが再発し、手動終了したため完走とは扱わなかった。
- 後続調査で、Google UpdaterがChromeのstdioを継承してPlaywrightのcloseを遅らせる原因を確認。
  両検証スクリプトに `--disable-updater-scheduler` を追加し、初期化失敗時もbrowserを閉じ、
  全close後に最終PASSを出すよう修正した。Nodeの強制終了は使わない。
  公開版のPages連続2回・開発循環1回が自然終了0、通信/初期化失敗3ケースが自然終了1。
  全6ケースでChrome終了・タイムアウトなし・手動killなしを確認。終了待ちの残件は解消。
  環境・実測・再確認手順は [Web検証ガイド](release/web-preview.md#検証プロセスの終了待ちの修正2026-10-13) に記録した。
- GitHubは標準ActionsのNode.js 20非推奨を通知したが、Node.js 24による実行と配信は成功。
  Actionの更新とrunner環境変更時にはこのハーネスで互換性を再確認する。
- iOS再実行は行わず直前の設備操作検証を参照。Safari/Firefox・実機iOS/AndroidのWeb試遊、
  キャッシュ済み旧版からの更新切替は未検証。次は設備一覧の情報量と↑↓操作の試遊をもとに改善する。

## 今回の設備配分・Web対応の検証

- `bash tools/check.sh`: 依存方向・24ファイル整形・静的解析OK、84テスト成功。
  初回43件に、設備順序/画面11件、ブラウザ保存24件、Controller6件を追加。
- 設備単位の入替、支払済み工程継続、無期限反復の後回し、停止理由の再評価、
  並べ替え後の一括/分割進行一致、保存/再開での順序保持を確認。
- ブラウザ保存の2世代回復、保存失敗時保全、未知版保護、外部変更検出、
  初回保存失敗時の進行停止、競合後の待機中保存の破棄を確認。
- Web releaseビルド成功。Chromeの独立プロファイルで `tools/web_smoke.cjs` 成功。
  実際のFlutterScene描画、外部受注の無期限反復より居住キットを前にする操作、
  実行中の受注継続、再読込後の順序保持、研究→製造→輸送→居住1棟/12人を確認。
- 同じセーブの2タブ目は日本語説明を出し進行前に停止。再読み込み時の実績報酬保持、
  ネットワークを切った状態でのコールド再読み込み・設備画面の操作も成功。
  アプリから取得したHTTPリソースのoriginはローカル配信元だけだった。
- [Web初期拠点](../screenshots/web-initial.png)、[設備一覧](../screenshots/web-equipment.png)、
  [居住完成](../screenshots/web-habitat.png)、[2タブ目停止](../screenshots/web-second-tab.png) を保存。
- Web版のビルド・保存・検証・配置手順は [web-preview.md](release/web-preview.md)。
  同じWebビルドをCIに追加。GitHub上での初回実行結果は上のPages公開記録を参照。
- iPhone17 Pro / iOS26.1 の `flutter drive` 成功。実GPU、設備一覧の↑操作、現在の受注継続、
  予約順変更、一覧から3D画面への復帰、居住1棟/12人、保存再開を確認。
  [iOS設備一覧](../screenshots/prototype-equipment.png) などのスクリーンショットを更新。
  初回はSimulator起動で停滞し、今回の検証プロセス・使用端末だけを終了。
  データを消さず再起動（17秒）して単独再試行すると、Xcode build 16.7秒・テスト30秒で成功。
- Sitesへ同じ配布物を非公開配置し、デプロイ `succeeded` を確認。URLと配置IDはweb-preview.md。
  ローカル検証サーバーは終了、SitesのURLをアプリ内ブラウザで開くよう要求済み。
- Safari/Firefox、実機iOS、Android、Sitesの認証を含む実操作は未検証。
  Web初回取得とキャッシュ完了には通信が必要。保存はoriginごとでiOSとは同期しない。

## 初回小循環の検証記録

- `bash tools/check.sh` 最終成功: 依存方向OK、15 Dartファイル整形差分なし、静的解析指摘なし、43テスト成功。
- 内訳: 進行19・保存20・Widget/Controller4。100通りの一括/分割一致、
  無期限受注1年分350,400完了、10年の無予約放置、時計前後退、資金不足/再建、
  資材不足、3回反復終了、分岐局所停止、保存/再開重複防止、破損/中断回復、未知版保護を確認。
- iOS Simulator向けdebugビルド成功（Flutter3.47.7 / Xcode26.1.1）。
- iPhone17 Pro / iOS26.1で実GPUを使うintegration_testが成功。
  研究予約、外部受注3回との工場共有、製造、輸送、建設の分岐待ち、
  ドーム選択、居住1棟/12人/方法別実績、保存再読み込みの重複防止を確認。
- 実際のiOSスクリーンショットを [初期拠点](../screenshots/prototype-initial.png)、
  [居住施設完成](../screenshots/prototype-habitat.png)、[地球拠点](../screenshots/prototype-earth.png) に保存。
- 進行/保存/WidgetテストはGPUを差し替え、描画とは分離して検証する。
- 初回Scene描画時にシェーダpipeline生成約0.7秒などの停止がログに出た。
  現時点で読み込み画面からの事前描画最適化は未実装。実機性能の測定は別途必要。
- 最初のSimulator起動はホストのメモリ/ランタイム画像I/O負荷でSpringBoard初期化が停滞。
  今回起動した端末だけを通常終了し、ビルドと起動を直列にした後は24秒で起動、検証成功。
  ユーザーデータの消去・端末リセット・他アプリの終了は行っていない。
- 保存テストで不正UTF-8がI/O失敗として扱われる不具合を発見し、
  バイト読み込み→明示的decodeへ修正。正常な前世代への回復を再検証した。
- ゲーム本体も開発モードで起動。path_provider経由のiOS Application Support内に
  development.jsonと前世代が生成され、5秒ごとに保存世代が更新されることを確認。
  simctlでこのアプリだけを終了/再起動し、同じworldId・予約・取得記録を保持して
  経過時間が進むことを確認（無予約状態でのコールド起動）。シミュレータには操作可能な本体を残した。
- 実機・Android・電源断・長期の通常時間プレイ、OSでの休止復帰、GPU初期化失敗の故障注入は未実施。

## 残る範囲

以下は初回小循環の検証時に残っていた項目。現在の優先順位は [タスク](TASKS.md) にまとめている。

- iOS実機の描画負荷・電池消費・バックグラウンド復帰、Androidでの起動。
- 通常時間による長期試遊、4〜6週間のゲームバランス。
- 保存形式の旧版移行（初版のみ）、実機の電源断試験。
- 3Dの選択/配置、方式別施設の固有表現、政策・税率、大きな研究ツリー。
- 火星復元、事故、全球環境、ED、周回、任意Googleバックアップ。

次にユーザーと決めることは、設備一覧の情報量、↑↓の使いやすさ、
予測完了時刻やドラッグ操作を追加するか。現段階は予約順の編集で配分し、割合配分は未実装。

## 2026-10-15: 導入ガイド・Tips・完了通知の改善

最初の1時間を6工程で案内し、状況別Tipsと対応画面へのリンク、予約の先頭移動・取消確認、
永続的なアプリ内完了通知を追加。案内と通知の表示設定は任意。ゲームの数値・解放条件は維持。
保存形式2/content district-5に省略可能な通知・案内項目を追加し、旧セーブの過去完了は通知し直さない。
5巡の改善内容・保存仕様・実施/未実施検証は[今回の記録](experience/first-hour-guidance.md)を参照。

## 2026-10-15: 製品としての操作性と導線

地図の都市選択、施設の比較、研究の前提、予約の進行、機関の指標、ガイドと通知を横断して改善。
提携・居住方式を確認後に決定し、詳細説明は必要に応じて開く。数値・進行・保存形式は変更していない。
当時の反映順は作業ブランチ、`develop`、`main`。[現在の統合手順](../branches.md)は分野ごとに作業先を分ける。
具体的な変更と検証は [操作性レビュー](experience/product-usability.md) を参照。

## 2026-10-16: ルナの初回操作とOP音楽

初回段階と建設補助の永続化、保存成功後だけ公開する導入操作、ゲーム画面内の小さな立ち絵を追加。
OP用の音声再生にaudioplayers 6.8.1を固定採用。英語TTSは外部キーを使う開発時生成のみを想定し、
ゲームは同梱音源だけを使う。実施・未実施の検証は [ルナの初回案内](experience/luna-guided-introduction.md)。
