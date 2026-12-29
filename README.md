# Dear Mars

火星に人が暮らせる街をつくる、日本語・横画面の戦略ゲームです。Flutter と FlutterScene で開発しています。
いま試作しているのは、**ターンごとに地区を配置して街の収支を整える遊び**です。地球から月を経て火星へ進む従来の体験版も遊べます。

| 遊びたい内容 | 起動口 | 進め方 |
| --- | --- | --- |
| ターン制の試作 M1 | [lib/main_turn.dart](lib/main_turn.dart) | 火星のアルカディアを25〜40ターン目の16回で育てる。街づくりの方針「開発ドクトリン」を選び、地区の配置を工夫する |
| 放置型の旧体験版（既定） | [lib/main.dart](lib/main.dart) | ルナの案内で地球の都市を育て、研究・製造・輸送を進める。着工済みの工事はゲームを閉じている間も進む |

M1 では住民25.0万人以上を目指し、水・食料・機材・電力の収支をすべて0以上にします。
競争相手、外交、自立試験はまだ登場しません。Android での試遊を受け、次は [M1 の操作と説明を見直します](docs/game/TASKS.md#ターン制への転換m1-の-ui-見直し)。

## 手元で試す

リポジトリのルートで、[mise.toml](mise.toml) と [pubspec.lock](pubspec.lock) に固定した環境を用意します。
ゲームだけを動かす場合は、最初に `export MISE_DISABLE_TOOLS=conda:ffmpeg` を実行すると OP 制作用の ffmpeg を省けます。

```sh
mise install
mise exec -- flutter pub get --enforce-lockfile
```

### ブラウザで M1 を遊ぶ

```sh
MARS_ENTRYPOINT=lib/main_turn.dart mise exec -- bash tools/build_web_preview.sh
python3 -m http.server 8766 --bind 127.0.0.1 --directory site-preview/dist
```

Chrome で [M1 を開きます](http://127.0.0.1:8766/)。WebGL2 が必要です。
旧体験版を試すときはサーバーを停止し、[Web 試遊ガイド](docs/game/release/web-preview.md#起動) の手順で別のポートへ切り替えます。
どちらも出力先は `site-preview/dist` で、既定では開発用の保存枠を使います。ブラウザのサイトデータを消すと保存内容も失われます。

### iOS シミュレーターで M1 を遊ぶ

起動したシミュレーターの ID を `mise exec -- flutter devices` で調べ、下の `SIMULATOR_ID` を置き換えます。
M1 の iOS 確認にはシミュレーターを使います。

```sh
mise exec -- flutter run --target=lib/main_turn.dart -d SIMULATOR_ID
```

旧体験版は `--target=lib/main.dart` で起動します。開発用の時間送りを使う場合は `--dart-define=DEV_TOOLS=true` を付けます。
M1 と旧体験版は、それぞれ通常用と開発用の [別々の保存枠](docs/game/development.md#起動と遊び方) を使います。

## 開発と資料

[並行制作の手順](docs/branches.md)に沿って、`develop-game` でゲームを、`develop-op` で映像を作り、`main` に統合します。[ゲームの台帳](docs/assets/game/models.md)と[OP の台帳](docs/assets/op/models.md)は別々に更新できます。

- [資料トップ](docs/README.md) から [ゲーム開発](docs/game/README.md)、[OP 制作](docs/opening-previs/README.md)、[素材の再利用](docs/assets/reuse.md) と [モデル台帳](docs/assets/README.md) へ進めます。
- [実装と検証の手順](docs/game/development.md) で両方の起動口と通し試験を確認できます。基本のチェックは `mise exec -- bash tools/check.sh` です。
- [GitHub Pages](docs/game/release/github-pages.md) は2026年12月11日に自動更新を停止しました。手元の版は [ローカル試遊](docs/game/release/web-preview.md#起動) で確認できます。
- [モバイル内部テスト](docs/game/release/mobile-cd.md#配信経路) は手動配信です。公開時期や収益化は未定です。

## ライセンス

本プロジェクトは [MIT License](LICENSE) で公開しています。
第三者のライブラリ・素材には、それぞれのライセンスが適用されます。
同梱のNoto Sans JPは [SIL Open Font License 1.1](assets/fonts/OFL.txt) に従います。
タイトルにはNASAの[天体画像・実測標高](docs/game/title/title-assets.md)と[宇宙機モデル](docs/game/title/title-spacecraft-assets.md)、
ESO/S. Brunierの[全天写真](https://www.eso.org/public/images/eso0932a/)を使用しています。
ESO写真は[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)で、縮小・露光・彩度調整と球面投影を行っています。
素材ごとの出典・変更・条件は[全天素材の台帳](docs/game/title/title-cosmos-assets.md)等を参照してください。
これらの原素材へ本作MITを適用したり、NASA/ESOによる本作の推薦を意味する表示を行ったりはしません。
