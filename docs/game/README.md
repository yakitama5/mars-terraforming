# ゲーム開発

[資料トップ](../README.md) · [ブランチと作業場所](../branches.md) · [共通方針](../project-memory.md) · [ゲームの履歴](../archive/game.md)

**次はターン制 M1 の UI 見直しです。** Android の実機試遊で、操作が分かりにくく最後まで進められないという課題が出ました。
見直し後の試遊をもとに M2 に進むかを判断します。[進捗と次の作業](TASKS.md#ターン制への転換m1-の-ui-見直し) · [決定と保留事項](decisions.md)

## 試作を選ぶ

| 対象 | 実装範囲 | 参照先 |
| --- | --- | --- |
| [ターン制 M1](../../lib/main_turn.dart) | 火星の1都市、25〜40ターン目。開発ドクトリン、地区の配置、住民と資源の収支 | [試作の範囲](decisions.md#承認した内容) · [試遊と検証結果](TASKS.md#m1-の現在地2026-12-27) |
| [放置型の旧体験版](../../lib/main.dart) | 既定の起動口。タイトルと導入、地球・月・火星の開発、不在中の進行 | [都市基盤と即時着手](progression/city-progression-v11.md) · [天体の段階開発](progression/space-progression.md) |

[開発・検証の手順](development.md#起動と遊び方) と [Web 試遊ガイド](release/web-preview.md) に、起動口と保存枠の切り替え方をまとめています。

ゲーム本体とタイトル画面は `develop-game` の作業ツリーで変更し、確認後に `main` に統合します。モデルの追加と差し替えは[ゲーム用台帳の手順](../assets/game/README.md)に沿って進めます。

## 企画と実装範囲

- [ターン制への転換案](progression/turn-based-redesign.md) は、宇宙開発競争とシナリオの全体構想です。ライバル企業、契約や自立試験は M1 の範囲外です。
- [街づくりの設計と試算](city/turn-based-city-design.md) では、開発ドクトリンと資源4種・電力の働きを検討しています。数値は試遊で調整します。
- [ゲーム企画書](game-design.md) は当初の放置型の構想と追補を残しています。採用日と適用対象は [決定記録](decisions.md) を確認してください。

## 分野別の資料

| 分野 | 収録内容 |
| --- | --- |
| [ゲーム進行と経済](progression/README.md) | ターン制への転換、旧体験版の都市基盤、事業・投資、天体の段階開発 |
| [都市と地図](city/README.md) | 開発ドクトリン、区画・施設の配置、景観、操作 |
| [研究](research/README.md) | 研究ツリー、技術の解放先、科学資料 |
| [導入と操作体験](experience/README.md) | 初回案内、会話、演出、使いやすさの評価 |
| [タイトル画面](title/README.md) | タイトル演出と天体・宇宙船の素材 |
| [公開と配布](release/README.md) | Web プレビュー、モバイル CD、公開履歴 |
