# ゲーム画面の比較用スクリーンショット

[ゲーム開発](../game/README.md) ／ [動画の索引](../videos/README.md) ／ [素材の再利用](../assets/reuse.md)

ここには初期の試作から放置型の旧体験版までの200枚と、ターン制 M1 の19枚、計219枚の PNG がある。撮影当時のボタン、数値、画面構成を確認する資料。ターン制 M1 の仕様と見直し状況は[街づくりの設計](../game/city/turn-based-city-design.md)と[進捗](../game/TASKS.md#ターン制への転換m1-の-ui-見直し)で確認する。

## 目的から探す

このフォルダをファイル名の先頭で絞る。`ios`、`web` は撮影環境、`small` や `phone` は小画面向けの検証を探す手掛かりになる。

| 画面 | ファイル名の先頭 | 枚数 | 画像例と関連資料 |
| --- | --- | ---: | --- |
| 初期拠点・設備・公開時の表示 | `prototype-` `web-` `pages-` | 10 | [初期拠点](prototype-initial.png) ／ [設備一覧](pages-equipment.png) ／ [初期版の検証](../game/development.md#初期版からの検証履歴) |
| タイトルと天体 | `title-` | 29 | [初期状態](title-magnified-ios-pristine.png) ／ [公転後](title-magnified-ios-phase.png) ／ [タイトル画面](../game/title/title-screen.md) |
| 物語・命名・3D 導入 | `blue-` `cinematic-` | 21 | [命名](blue-ios-naming.png) ／ [月面基地](cinematic-ios-3.png) ／ [導入の流れ](../game/experience/cinematic-introduction.md#導入の流れ) |
| ルナの表情と初回案内 | `luna-` `mina-` | 20 | [案内開始](luna-ios-tutorial-start.png) ／ [立ち絵](mina-live-tutorial.png) ／ [表情と動き](../game/experience/mina-expressions.md) |
| 手引き・完了通知・操作性 | `guidance-` `product-` | 15 | [小画面の通知](guidance-web-small-completions.png) ／ [案内の検証](../game/experience/first-hour-guidance.md) ／ [操作性](../game/experience/product-usability.md) |
| 開発方針・地球・月・火星 | `strategy-` `space-` | 18 | [月面基地](space-ios-moon-base.png) ／ [戦略試作](../game/progression/strategy-prototype.md) ／ [天体の開発](../game/progression/space-progression.md) |
| 組織運営・見通し・投資 | `agency-` `forecast-` `investment-` | 17 | [組織の概要](agency-ios-overview.png) ／ [開発の見通し](../game/progression/early-development.md) ／ [投資比較](../game/progression/investment-pacing.md) |
| 施設と都市基盤 | `buildings-` `city-v11-` | 6 | [建設画面](city-v11-ios-construction.png) ／ [地図上の施設](../game/city/map-buildings.md) ／ [都市基盤 v11](../game/progression/city-progression-v11.md) |
| 地形・街区・箱庭 | `terrain-` `district-` `diorama-` `terrarium-` | 27 | [街区](district-web-neighborhood.png) ／ [接写](diorama-web-close.png) ／ [地図と景観](../game/city/README.md#放置型の地図と景観) |
| ターン制 M1 の全画面 HUD | `turn-` | 19 | [コンパクト箱庭（Web）](turn-web-1280-fullscreen.png) ／ [詳細展開](turn-web-1280-status-detail.png) ／ [右上設定](turn-web-1280-settings.png) ／ [915×412](turn-web-915-compact.png) ／ [改定構成](../game/decisions.md#2026-12-30-m1-の-hud-を安全領域に収め数値と常設メニューを減らす) |
| 研究ツリー・施設解放 | `research-` `facility-unlocks-` | 37 | [研究による解放](facility-unlocks-ios-urban.png) ／ [研究の実装履歴](../game/research/README.md#研究の実装履歴と設計案) |

`turn-web-` と `turn-iconic-web-` はローカル Web（ヘッドレスの Chrome）、番号付きの `turn-` と `turn-iconic-ios-` は iPhone 17 のシミュレーター（2622×1206、論理サイズ874×402）で撮影した。Web のファイル名の数字は画面の幅で、画像は論理サイズの2倍で保存している。

## 同じ条件で見比べる

- **ターン制 M1 のアイコン中心の画面（Issue #99）**　Web（915×412）の[ドクトリン](turn-iconic-web-doctrine.png)・[建設](turn-iconic-web-plot.png)・[収支](turn-iconic-web-balance.png)・[予測](turn-iconic-web-forecast.png)と、iOS の[導入](turn-iconic-ios-opening.png)。
- **ターン制 M1 のコンパクト HUD と展開表示（Issue #88）**　Web（1280×800）の[折りたたみ箱庭](turn-web-1280-fullscreen.png) → [ステータス詳細展開](turn-web-1280-status-detail.png) → [右上設定](turn-web-1280-settings.png)、Pixel 8a 横相当（915×412）の[折りたたみ箱庭](turn-web-915-compact.png)。
- **ターン制 M1 の箱庭とラジアル**　メニューを閉じた状態 → 区画をタップした状態。iOS の通常・左は[箱庭](turn-12-fullscreen-city.png) → [ラジアル](turn-13-radial.png)、Web（1280×800）の通常・左は[箱庭](turn-web-1280-fullscreen.png) → [ラジアル](turn-web-1280-radial.png)、Web（667×375）の小・右は[箱庭](turn-web-667-compact-right.png) → [ラジアル](turn-web-667-radial.png)。
- **ターン制 M1 のメニューの大きさ**　設定を開いた右配置で、iOS の[大](turn-14-large-right.png)と[小](turn-15-compact-right.png)を比べられる（ターンと計画は異なる）。[Web の大・右](turn-web-844-large-right.png)は844×390。
- **タイトルの遠景**　iOS の初期状態（2868×1320）で[大きな円盤の旧案](title-giants-ios-pristine.png) → [実角径1倍](title-angular-ios-pristine.png) → [共通128倍](title-magnified-ios-pristine.png)。[旧体験版で採用した128倍](../game/title/title-apparent-scale.md)は地球・木星・土星に適用し、太陽は1倍。
- **研究画面**　同じ iOS の全体表示（2622×1206）で[分岐の深さ](research-depth-ios-overview.png)・[横方向](research-horizontal-ios-overview.png)・[小画面対応](research-mobile-ios-overview.png)の配置と情報量を比較できる。
- **建設の進み方**　Web（1440×1000）の[着工前](terrain-web-before.png) → [建設中](terrain-web-construction.png) → [完成](terrain-web-completed.png)で、地形上の変化と指令欄を追える。
