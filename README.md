# Dear Mars

地球の都市・産業で資金を作り、共用設備を研究・製造・輸送へ配分して、
火星の複数都市へ進むFlutter / FlutterSceneの戦略試作です。
球体の惑星から円形に切り出した都市の3D地形を開き、各都市25区画の配置・隣接効果、3系統の研究を操作できます。
施設を選び、地形上の六角タイルで立地と隣接効果を比較して予約します。
住宅街・研究施設群・工場・発電設備が同じ地図へ現れ、隣接する地区が道路でつながります。
地球では川と橋、火星では枯れ谷を眺めながら、箱庭の全景と市街への接写を切り替えられます。
上部の国力HUDと下部の開発指令から、地図・研究・設備・機関運営を操作します。
住宅は基本5分から。既存地区の増強と別都市への展開を「比較に保存」で比べられます。
都市基盤研究から住宅Lv.2や短い応用研究を選べ、設備画面の「予約の見通し」で離席後を試算できます。
画面下の「ガイド」から最初の1時間の手引きと状況別Tips、「通知」から離席中を含む完了履歴を確認できます。
予約には所要時間・未払い費用を表示し、「次に実行」で優先順を変更できます。
「機関運営」でドル表記の資金と各指標を確認し、研究者・工業員の配分や技術提携・支援を選べます。
iOS先行・Android後発、横画面・日本語・完全オフラインの方針を維持しています。
PCで操作を試せるWeb版も用意しました。UIと数値は仮仕様です。

## ブラウザで遊ぶ

- [main：通常版](https://yakitama5.github.io/mars-terraforming/)
- [develop：時間送り付き試遊版](https://yakitama5.github.io/mars-terraforming/develop/)

Chrome推奨。両方とも公開済みで、保存データは別々です。
まずdevelopで都市の配置・研究投資・設備の順番変更を試せます。初回の読み込みとキャッシュ完了後はオフラインでも再開できます。
2026年12月11日にpushによる自動更新を停止しました。復旧手順と検証記録は [Pages運用ガイド](docs/game/release/github-pages.md) に記録しています。

## iOSで起動

```sh
mise install
mise exec -- flutter pub get --enforce-lockfile
mise exec -- flutter run --dart-define=DEV_TOOLS=true -d <iOS-device-id>
```

`mise install` では OP 制作用の ffmpeg（依存込みで約412MB）も入ります。ゲームだけを動かす場合は、先に `export MISE_DISABLE_TOOLS=conda:ffmpeg` を実行すると省けます。

`DEV_TOOLS=true` で専用の保存枠と「+5分」「+1時間」「+1日」を使えます。
通常プレイではdart-defineを省きます。時間送りは通常セーブへ影響しません。

1. 「惑星マップ」で都市を選び、「都市開発」で施設→六角タイル→建設予約。地図上の「保存」「比較」から、別の区画/都市と費用・工期・収支を比べられます。
2. 「設備・進行 → 製造・受注」で資金を作り、「研究ツリー」で生命維持を実証します。
3. キット製造と火星輸送を予約。工場の無期限受注より製造を前へ動かすと、支払済みの1回の後に着手します。
4. 初輸送後、火星の居住方式を選び、アルカディアの区画へ居住地区を建設します。
5. 工業・宇宙港・温室や別都市へ投資し、次の研究の実証条件を満たしていきます。

研究費・工期・効率上限・区画数は仮値です。建設完了時24人が入居する簡略表現で、
独立した移住操作や全球の屋外居住は未実装です。設計・調整・検証記録は
[都市・惑星の戦略試作](docs/game/progression/strategy-prototype.md)を参照してください。

## このPCのブラウザで試す

ChromeとWebGL2を利用します。FlutterSceneによる3D表示もWeb版で動かします。

```sh
mise exec -- bash tools/build_web_preview.sh
python3 -m http.server 8765 --bind 127.0.0.1 --directory site-preview/dist
```

[ローカル試遊画面](http://127.0.0.1:8765/)を開いてください。
Web試遊は既定で開発用の別セーブと時間送りを使います。
初回にアプリ一式を読み込んでキャッシュした後は、同じURLでオフライン再読み込み・プレイができます。
ブラウザ保存はiOSと別で、ブラウザのサイトデータ削除やプライベートモードでは失われます。

初期版の[所有者向けSites試遊URL](https://mars-terraforming-playtest.yakuran01.chatgpt.site)も残しています。
今回の都市・惑星の改善版は、上記のGitHub Pagesで公開します。
通常時間でのビルド、保存仕様、ブラウザ自動検証、配布手順は
[Web試遊ガイド](docs/game/release/web-preview.md)を参照してください。

## 資料と検証

[資料トップ](docs/README.md) から、各分野の決定事項、進捗、検証記録へ進めます。

- [ゲーム開発](docs/game/README.md)
- [OP 制作](docs/opening-previs/README.md)
- [素材・モデル台帳](docs/assets/README.md)

検証: `mise exec -- bash tools/check.sh`。
Google連携・全球環境・ED・周回・火星復元は今後の段階です。

## ライセンス

本プロジェクトは [MIT License](LICENSE) で公開しています。
第三者のライブラリ・素材には、それぞれのライセンスが適用されます。
同梱のNoto Sans JPは [SIL Open Font License 1.1](assets/fonts/OFL.txt) に従います。
タイトルにはNASAの[天体画像・実測標高](docs/game/title/title-assets.md)と[宇宙機モデル](docs/game/title/title-spacecraft-assets.md)、
ESO/S. Brunierの[全天写真](https://www.eso.org/public/images/eso0932a/)を使用しています。
ESO写真は[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)で、縮小・露光・彩度調整と球面投影を行っています。
素材ごとの出典・変更・条件は[全天素材の台帳](docs/game/title/title-cosmos-assets.md)等を参照してください。
これらの原素材へ本作MITを適用したり、NASA/ESOによる本作の推薦を意味する表示を行ったりはしません。
