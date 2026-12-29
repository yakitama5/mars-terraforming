# 公開と配布

[ゲーム開発の索引](../README.md) · [開発と検証](../development.md#構造とハーネス)

- [Web 試遊ガイド](web-preview.md) の手順で、M1 と旧体験版のどちらかを指定してローカルでビルドする。
- [Pages](github-pages.md#main-からの手動配信) と [モバイル内部テスト](mobile-cd.md#配信経路) は `main` から手動実行する。Pages の通常版と時間送り付きの試遊版は同じコミットを使う。2026-12-29 の確認では両 URL とも HTTP 404。
- [M1 の UI 見直し中の配信方針](../decisions.md#2026-12-27-m1-の試遊を受けm2-より先に-ui-見直しを優先し内部テストは旧体験版へ戻す) に従い、Google Play 内部テストは旧体験版へ戻す。

## 配信手順と過去の公開記録

- [通常版と試遊版のビルド元、保存名、GitHub Pages の運用](github-pages.md)
- [ルナの初回案内の公開とゲーム検証（2026-10-16）](luna-production-release.md)
- [Android / iOS の内部テスト配信](mobile-cd.md)
- [2026-10-16 本番反映の記録](production-release-2026-10-16.md)
- [PCでのWeb試遊](web-preview.md)
