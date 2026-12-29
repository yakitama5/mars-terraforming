# ルナの表情と2Dアニメーション

表示名はルナ。既存のファイル名と識別子は Mina を維持する。
2026-12-23に、会話と初回ガイドの立ち絵を [Rive 版](#rive-の立ち絵) に更新した。
[調整前後の比較動画](../../videos/mina-live-portrait.mp4) は左が待機も大きく揺れる前稿、右が会話・表情の反応を強調した組み込み版。16秒、60fps、無音。
冒頭4秒で呼吸を1周期見せ、4秒で話し始め、7秒で大喜びになる。左右に同じタイミングで操作を渡した。

2026-10-16。ユーザーの「めっちゃいい感じ」「これを通常絵として」に基づき、3e59910のマットなウルフカット稿を通常絵として採用した。通常画像は変更せず、同じ顔・髪・制服・メガネ・ほくろを維持した差分を内蔵 image_gen の編集モードで制作した。

## 表情の使い分け

| 表情 | 素材 | 意図 |
| --- | --- | --- |
| 通常 | [mission_control.png](../../../assets/images/mission_control.png) | 操作・手順の落ち着いた説明 |
| 喜 | [mina_joy.png](../../../assets/images/mina_joy.png) | 目を開いた明るい笑顔。初着陸・開発完了・居住編の達成 |
| 怒 | [mina_anger.png](../../../assets/images/mina_anger.png) | 眉と口を引き締める。反復や上限などの注意。プレイヤーを責める演出にしない |
| 哀 | [mina_sorrow.png](../../../assets/images/mina_sorrow.png) | 心配して寄り添う表情。資金不足・計画の停止 |
| 楽 | [mina_delight.png](../../../assets/images/mina_delight.png) | 目を細めた楽しげな笑顔。新しい機会や宇宙の暮らしの展望 |
| 瞬き | [mina_blink.png](../../../assets/images/mina_blink.png) | 通常絵の口元を維持し、目だけを閉じる動作用フレーム |

表情は表示の補助。台詞、注意の文言、アイコン、費用や進行条件は維持する。表情を読み取れなくても判断材料を失わない。最小32pxでは眉や口の細部が控えめになる。

## Rive の立ち絵

### 使い方

Flutter の通常のビルドは [配布用の .riv](../../../assets/rive/mina_portrait.riv) を読み込む。
Rive アカウント、Editor、CLI、作業機の素材フォルダは不要。ゲーム内では画像も動きも端末内で完結する。
SDK とパッケージ、`rive_native` が初回ビルドで使う各OSのライブラリは開発環境に取得する必要がある。
[Web 試遊](../release/web-preview.md) は通常版と互換版の WASM を [リポジトリに同梱](../../../third_party/rive/README.md) し、ベースパス内で配信する。
Apple 向けの CocoaPods では [セットアップの実行場所](../../../tool/rive_pods.rb) をプロジェクトのルートに合わせる。
CI で初回だけ `ios/Pods` に `pubspec.yaml` が見つからず失敗したため。プラグインを更新したら、この補正の要否を空のキャッシュで確認する。

初回は `mise install` と `mise exec -- flutter pub get --enforce-lockfile` で開発環境を準備する。
`mise exec -- flutter run -t lib/mina_preview.dart` でセーブに触れない [確認画面](../../../lib/mina_preview.dart) を起動できる。
5表情、呼吸と髪の揺れ、自動・手動の瞬き、発話、手動の開口、背景の明暗を切り替えられる。
「原画」が出ている間は PNG 表示。アニメーションを減らす端末設定も尊重する。

ゲームでは [会話](../../../lib/presentation/mission_dialogue.dart) の文字送り開始時に一度うなずく。文字送り中は口を動かし、全文表示・タップで止める。
音声解析は行わない。[初回ガイド](../../../lib/presentation/first_run_coach.dart) は同じ立ち絵を使う。
画面が覆われた時、TickerMode 無効時、アプリ休止中は再生を止める。
丸型の小さな `MinaAvatar` は従来の低負荷な表示を維持する。読み込み失敗時には原画で案内を続ける。

```dart
import 'package:flutter/widgets.dart';
import 'package:mars_terraforming/widgets/mina_live_portrait.dart';

// State のフィールドで保持し、その State の dispose で controller.dispose() を呼ぶ。
final controller = MinaLivePortraitController();

Widget portrait(bool speaking) => MinaLivePortrait(
  expression: MinaExpression.joy,
  isTalking: speaking,
  controller: controller,
);

void blinkOnce() => controller.blink();
```

### リグと外部入力

[Rive プロジェクト](../../../rive/mina/rive.yaml) のアートボードは `Mina`、透過1280px四方。
[portrait.rml](../../../rive/mina/portrait.rml) に同梱画像と ViewModel `MinaPortrait` の既定インスタンス `Default`、
[scene.rml](../../../rive/mina/scene.rml) に描画とステートマシン `Portrait` を置く。
[Flutter 側](../../../lib/widgets/mina_live_portrait.dart) はプロパティ参照を保持し、入力が変わった時だけ更新する。
破棄時は描画コントローラ、各プロパティ、モデル、ファイルを解放する。

| 入力 | 型・初期値 | 動作 |
| --- | --- | --- |
| `expression` | Number 0 | 0 neutral（Dart の normal / neutral）、1 anger、2 sorrow、3 joy、4 delight。Dart の enum.index は使わない |
| `blink` | Trigger | 11フレーム、約183ms。大喜びでは自動と手動の両方を抑止 |
| `isTalking` | Boolean false | 話し始めに一度だけうなずく。口は71フレーム周期で開閉し、停止すると表情固有の形へ戻る |
| `mouthOpenness` | Number 0 | 手動同期は `isTalking: false` で0〜1。0は表情本来の形、1はそこから最大52pxの追加開口 |
| `idle` | Boolean true | 呼吸と、それに伴う揺れ・視差。オフでも表情変化と話し始めの反応は残る |
| `autoBlink` | Boolean true | 短中長の待ち時間を重み付きで選択。オフでも手動瞬きは有効 |

描画は奥から襟足、体・首・襟、耳・イヤホン・鼻・ほくろを残した顔、表情、耳際の毛束、メガネ、両横髪・前髪。
左レンズの上側に前髪が重なる。ステートマシンは次の6層で同時に動く。

- `Respiration` は60fpsの240フレームで1周期。胸に遅れて頭を傾け、メガネと後頭部に視差をつける。前髪・左右・耳際・襟足の5メッシュに根元、毛先、表情反応を割り当てた。
- `Brows` は左右各1本の輪郭を3本ずつのボーンで変形する。`Eyelids` はまつ毛と瞳のクリップを連動させ、閉眼と復帰を補間する。
- `Expression` は目元の傾き、口の形、怒りで引く動き、悲しみの俯き、喜びと大喜びの弾みを制御する。毛先を遅らせて追従させる。
- `Speech` は下唇のボーンを動かし、唇の輪郭で歯と舌を切り抜く。途中で表情が変わっても目、眉、口の輪郭は各1組を維持する。
- `Utterance` は `isTalking` が有効になるたびに28フレームの `Speaking nod` を一度だけ再生する。胸が先に寄り、頭が8フレーム目に下がり、毛先が12フレーム目までついてくる。発話が続いても、うなずきは繰り返さない。

### ゲーム内の動きの基準

初稿では小さな会話枠で動きが伝わりにくかった。前稿では待機中も大きく揺れ、反応との違いが弱まった。
ユーザーの追加指示に合わせて、待機を穏やかにし、動き始めと表情が変わる瞬間を少し大きく演じる。

- 待機中は4秒で1呼吸。胸が66フレーム目、頭が78フレーム目で上がり切り、100フレーム目で傾きが最大になる。毛束ごとに切り返す時刻をずらし、細かい揺り戻しを減らした。
- 喜びと大喜びは軽く沈んでから弾む。頭は12フレーム目、毛先は16フレーム目に上がり切る。頭が戻った後も毛先だけが少し動く。
- 怒りでは短く顎を引き、悲しみでは肩からゆっくり俯く。通常表情での初期表示は静かに始め、ほかの表情から通常に戻るときだけ軽く顔を上げる。
- 話し始めは同じ表情のままでも反応する。表情の変化とは別の軸で動かし、同時に始まるときは襟足が肩に触れないように補正する。

| CLI の実描画で測った頭頂の移動幅 | 前稿 | 組み込み版 | 220論理pxでの組み込み版 |
| --- | ---: | ---: | ---: |
| 呼吸の最上点から最下点 | 40px | 15px | 約2.6px |
| 話し始めに下がる幅（呼吸オフ） | 0px | 15px | 約2.6px |
| 呼吸の最上点から大喜びでさらに上がる幅 | 33px | 42px | 約7.2px |

待機時の髪の振れ幅は、頭の移動を除き、揺れの影響を最も強く受ける頂点で比較した。
ボーンの移動幅に頂点の重みを掛けた原画座標で、前髪は34.1から11.4、左横髪は47.0から15.9、
右横髪は43.2から13.3、襟足は38.1から13.3に抑えた。検証結果の `sway_span_x` に出力する。

頭上を確保するため、原画を1280px四方の座標（38, 61）に96%で置いた。読み込み中の原画も同じ配置にする。
比較動画は髪の輪郭を見るために背景を付けた。ゲーム用のアートボードは透過。

今後のキャラクターでは、この立ち絵の入力の役割、頭と髪の時間差、手動・自動の切り替えを出発点にする。
UI は感情と発話の指示だけを渡し、演技は各キャラクターの Rive 側で作る。
体格や髪形が異なる場合は原画に合わせて軸とメッシュを作り直す。実際の表示寸法で、表情の割り込み、
頭頂や肩の見切れ、手前の髪と顔の重なり、動きを減らす設定を確認する。

### 再生成と検証

検証環境は Rive CLI 1.16.0、Python 3.14.10。作業場所はリポジトリのルート。
初期化済みのため `rive create` の再実行は不要。RML を変更する前に [プロジェクトの手順](../../../rive/mina/AGENTS.md) と
`rive docs`、`rive schema`、`rive inspect` で対象を確認する。

```sh
rive doctor
python3 -m venv build/mina_env
build/mina_env/bin/python -m pip install -r tool/requirements-mina.txt
build/mina_env/bin/python tool/extract_mina_parts.py
rive rive/mina --verify
rive inspect rive/mina --summary
build/mina_env/bin/python tool/check_mina_visuals.py --movie
```

[分離](../../../tool/extract_mina_parts.py) は `assets/images/` 直下の1254px四方の6原画に合わせたマスクを使う。
主線の色と被覆率から境界を復元し、メガネの弧、肌、首、髪の裏側を補完する。原画の構図が変わる場合はマスクとボーンを再調整する。
[分離PNG](../../../rive/mina/assets/) 34枚のうち14枚を同梱する。6表情の眉・目・口の18枚と眉の拡大2枚は作画照合用。
中間で二重像が生じないよう、眉と口は原画に合わせたベジェ曲線、目は共通の瞳とまぶたを用いた。各差分とは瞳の傾き、口元の線、舌の陰影にわずかな差がある。

[視覚検証](../../../tool/check_mina_visuals.py) の出力先は Git 対象外の `build/mina_visual_check/`。
静止比較も状態を進めて撮影する。連続操作は同一インスタンスで実行し、`--reuse` で保存済みのフレームを再検査できる。
RML やパーツの変更後は `--reuse` を外して撮り直す。

次の調整では、変更前に `--movie` で作った `mina.mp4` を同じフォルダに `before.mp4` としてコピーしておく。
変更後も同じ [操作列](../../../tool/check_mina_visuals.py) で撮影し、次のコマンドで左に変更前、右に変更後を並べる。
注釈と明るい背景を付けた今回の[比較動画](../../videos/mina-live-portrait.mp4)は、そのまま再生できる。

```sh
out=build/mina_visual_check
ffmpeg_bin=$(build/mina_env/bin/python -c 'import imageio_ffmpeg as ff; print(ff.get_ffmpeg_exe())')
"$ffmpeg_bin" -i "$out/before.mp4" -i "$out/mina.mp4" \
  -filter_complex hstack=inputs=2:shortest=1 -an -c:v libx264 -crf 16 \
  -pix_fmt yuv420p -movflags +faststart "$out/compare.mp4"
```

| 出力 | 確認内容 |
| --- | --- |
| `all_parts.png`、`parts.png`、`expressions.png`、`moving.png`、`extraction.json` | 市松模様での切り出し、各原画の差分量と配置 |
| `full.png`、`comparison.png` | 通常・怒り・悲しみ・喜び・大喜びと瞬きの原画対照 |
| `transitions.png`、`from_*.png`、`interruptions.png` | 5表情の全20方向と割り込み |
| `blink.png`、`speech.png`、`idle.png`、`follow_through.png` | 瞬き、口パク、手動開口、呼吸の両端、各表情での頭と毛先の切り返し |
| `utterance.png` | 話し始め、口パクの反復、発話を切って再開したときの動き |
| `checks.json`、`mina.mp4` | 終端・閉眼・輪郭・メッシュの検査、CLI 実描画による16秒の無音動画 |

半眼の肌色の粒とまつ毛の重なり、笑い目から戻る途中の急な開眼、歯の残像、顎と襟足の隙間を修正した。
振れ幅を増やした直後は、跳ね上がりで襟の上に背景が見え、俯いたときは毛先が肩に重なった。
髪の裏を曲線で延長し、襟に残った突起を取り除き、毛先の戻りと前髪の高さを調整した。
うなずきを追加した際、右の襟足が肩に触れ、顎の下の毛束も詰まった。襟足の補正を表情と発話で分け、顎側の毛束は根元の重みを増やした。右の横髪と前髪が重なる縁も切り直した。
5メッシュの全164三角形は呼吸・表情・発話・肩の補正の端点を組み合わせても反転せず、面積比は約0.45〜1.44。
輪郭検査では4画素以下の丸めを除き、原画にある頭頂と頬下の透け2か所の位置と面積を照合する。

### 2026-12-23 の実描画と計測

- `bash tools/check.sh` が成功。依存方向・データ・整形・静的解析、Flutter 全722件、既存の Python 14件を確認した。[ウィジェット試験](../../../test/mina_live_portrait_test.dart) では配布アセット、読込中の位置と入力更新、破棄、代替、プレビューの操作を検査する。
- Desktop 用のライブラリがない作業ツリーで、Rive の初期化中に既存の画面試験6件が失敗した。[通常の画面試験](../../../test/flutter_test_config.dart) では初期化を差し替え、原画での動作を確認する。共有ライブラリを準備した macOS では `flutter test --dart-define=RIVE_NATIVE_TESTS=true` で実ライブラリを有効にし、こちらでも全722件が成功した。
- CLI の `--verify` はエラー・警告とも0件。静止6枚、連続操作253枚、呼吸18枚、自動瞬き400枚、呼吸8位相と表情を重ねた360枚、発話の開始や表情との重なり227枚、動画960枚を検査した。自動瞬きのサンプル間隔は3.1秒と5.9秒。再抽出した34枚の PNG は全バイト一致した。
- 呼吸の前後1フレームで移動量が急変しないこと、全トラックの始点と終点が一致することを検査した。跳ね上がりを含めた試験で頭上の余白は最小20pxだった。
- [Editor 用の .rev](../../../rive/mina_portrait.rev) を新規ディレクトリに復元し、1,798オブジェクトを確認。5表情、通常への復帰、瞬き、呼吸、弾み、発話、割り込みを含む38場面が全画素一致した。
- 空の `PUB_CACHE` からロック済みの依存を取得し、iOS Simulator 用のアプリと macOS の単独プレビューをビルドした。同梱した `.riv` は1,029,577バイト。CLI の出力、iOS アプリ、macOS アプリ、Android APK、[Web 配布物](../release/web-preview.md)で SHA-256 が一致した。
- 初回案内で髪が地図の操作説明に重なったため、案内中は説明を左上に置き、吹き出しを立ち絵の枠外に移した。幅667・高さ320では文末だけが折り返し、地図は高さ86pxになった。幅680未満または高さ350未満のときは、立ち絵を130論理pxに抑え、地区開発中の台詞を右欄に表示する。[6画面サイズのテスト](../../../test/first_run_tutorial_widget_test.dart) と [iOS での初回案内](../../../integration_test/luna_tutorial_test.dart) で住宅の選択から研究解放まで確認した。
- Chrome では別の作業ツリーからビルドし、幅568・667・844・1024・1170の計7サイズで[案内と地図](../../screenshots/mina-live-tutorial.png)を目視した。初回案内の再開時、画像より先に眉と口だけが出ていた。タイトルを閉じる間に該当表情の原画を先読みし、Rive 内の14画像が描画可能になってから切り替える。オフライン再読み込み2回で各30枚を連続撮影し、撮影開始から顔・髪の欠けがなく、外部オリジンへのリクエストも0件だった。
- [実ファイルでの統合試験](../../../integration_test/mina_live_portrait_test.dart) では表情割り込み時のコントローラ維持、入力値、手動瞬き、開口、発話、非表示・再表示、動きの抑制・再開を確認した。iOS では既存の丸型アイコンの統合試験も通過した。

```sh
mise exec -- flutter devices
MARS_SCREENSHOT_DIR=build/mina_visual_check mise exec -- flutter drive --debug \
  --driver=test_driver/integration_test.dart \
  --target=integration_test/mina_live_portrait_test.dart -d "$DEVICE_ID"
```

`DEVICE_ID` に `mise exec -- flutter devices` の対象 ID を指定する。Android の計測では `--debug` を `--profile` に変更する。Web release 後は検証用プラグインを再登録するため、上のコマンドで pub get を省略しない。
各場面で2秒待ち、撮影用に描画先を切り替える前に、8秒ずつ Flutter の FrameTiming を収集した。
各欄の数字は次の順で、呼吸と自動瞬きは3場面とも有効。

1. 会話と同じ幅220論理pxで、通常の表情のまま話し続ける。
2. 同じ立ち絵を保持し、1秒ごとに発話の停止・再開や表情変更を8回行う。同じ表情の第一声と、発話と同時の表情変更も含む。
3. 操作パネル付きの拡大プレビューで話し続ける。iOS は幅302.5、Android は幅362.3論理px。

iOS は iPhone 18 Pro / iOS 27.2 Simulator の debug。Android は Android 17 arm64 Emulator、ホスト GPU の profile。
「初回」は各ビルド直後の計測。「25ms超」は連続する vsync 開始時刻の差が25msを超えた回数。

| 環境と計測 | 平均fps | ビルド p95（ms） | ラスター p95（ms） | 25ms超（回） | 最大間隔（ms） |
| --- | ---: | ---: | ---: | ---: | ---: |
| iOS 初回 | 59.8 / 59.6 / 60.0 | 1.15 / 0.84 / 0.82 | 1.45 / 0.77 / 0.93 | 2 / 2 / 0 | 34.5 / 54.7 / 16.7 |
| iOS 同じビルドで再計測 | 60.0 / 60.0 / 60.0 | 1.04 / 0.74 / 0.67 | 0.82 / 0.65 / 0.82 | 0 / 0 / 0 | 16.7 / 16.7 / 16.7 |
| Android 初回 | 59.4 / 60.0 / 60.0 | 4.54 / 3.12 / 3.77 | 15.55 / 7.14 / 16.88 | 4 / 0 / 0 | 50.0 / 16.7 / 16.7 |
| Android 同じ APK で再計測 1 | 60.0 / 60.0 / 58.1 | 2.43 / 2.52 / 3.80 | 17.32 / 17.24 / 6.95 | 0 / 0 / 10 | 16.7 / 16.7 / 66.7 |
| Android 同じ APK で再計測 2 | 60.0 / 58.1 / 60.0 | 2.80 / 3.55 / 2.30 | 16.98 / 15.72 / 1.94 | 0 / 10 / 0 | 16.7 / 66.7 / 16.7 |

通常の会話サイズの発話は両環境で59.4〜60.0fps。iOS の初回と Android の再計測では表情切り替え中にも25msを超える間隔があった。
Android のラスター時間は p95 でも16.7msを超えることがあり、全フレームでの60fpsは未確認。
計測項目を追加する前の iOS の別試行でも、拡大時に一度間隔が空き、平均57.3fpsだった。

さらに同じ Android 仮想端末で `Factory.rive` と `Factory.flutter` を交互に試した。
Rive の追加3回は表情切替59.3〜60.0fps、拡大58.0〜59.1fpsで、表情切替中に最長83msの間隔があった。
Flutter のキャンバスに直接描画した2回は表情切替60.0fps、拡大59.8〜60.0fpsだったが、喜びの眉と口の輪郭に階段状の縁が目立った。
会話画面での見え方から Rive レンダラーを優先し、非対応環境では Flutter レンダラーを使う。
端末実機の長時間性能、ゲーム本体と同時描画した際の消費電力や GPU メモリは未測定。
Android ビルドで `rive_native` の従来の Kotlin Gradle Plugin への警告が出た。次の Flutter 更新前にプラグインの対応状況を確認する。

### Editor とランタイムへの書き出し

ローカルプレビューは `cd rive/mina` 後に `rive .` を実行する。以下はリポジトリのルートから実行する。

```sh
mkdir -p rive/mina/build
rive rive/mina --publish=local --rev="$PWD/rive/mina/build/mina_portrait.rev"
cp rive/mina/build/mina_portrait.riv assets/rive/mina_portrait.riv
cp rive/mina/build/mina_portrait.rev rive/mina_portrait.rev
```

同梱の `rive/mina_portrait.rev` はそのまま Editor へ読み込める。
CLI の別作業場所に展開するときは `rive create build/mina_rev_check --from-rev=rive/mina_portrait.rev` で新しいディレクトリを指定する。
Editor 用だけを書き出す場合は `rive rive/mina --rev="$PWD/rive/mina_portrait.rev"`。
認証が必要。今回のローカル書き出しは成功した。CLI は現在のプランで Rive スプラッシュ付きと表示した。再発行時はプランの発行枠に注意する。
アカウント上で編集するときは `rive push rive/mina` で初回のプロジェクト・フォルダを選ぶ。
次回は `rive.yaml` に紐付いたファイルを置き換えるため、Editor 側で編集済みなら先に退避する。今回はクラウドへの push は実施していない。

## 2026-10-16 の方式と範囲

今回の方式はFlutter標準の画像差分と小さな移動・回転による2D演出。通常絵の瞬きと、出現/表情切替に合わせる小さな動きを用いる。円枠と周囲の文字は動かさない。画像は全て同梱し、追加SDKや常時通信は不要。

- 出現と表情変更で420msの小さなうなずき。アイドルは5秒間隔で短く揺れ、通常表情だけ120msの瞬きを挟む。
- 瞬き画像は表示時と同じ解像度・AssetBundleで先に読み込み、準備ができるまで通常絵を維持する。
- 動きを減らす設定、TickerModeの非表示、別ルート/ダイアログによる被覆、アプリ休止、Widget削除でタイマーと動作を止める。再表示時に新しく開始する。
- 差分が読み込めない場合は通常絵、それも読めない場合は案内アイコンを使い、既存の読み上げラベルを維持する。
- スクロールのキャッシュ範囲に残る顔は画面外でも短いアイドル動作が続く場合がある。視野との交差判定は今回追加していない。

「Face2d」の製品名・意図は断定していない。Live2Dのようなパーツ変形リグは導入していない。本格的なリグ化では目・眉・口・髪などを分けた素材と隠れ部分、モデルとパラメータ、ランタイムの接続が必要になる。[Live2Dの素材分割](https://docs.live2d.com/en/cubism-editor-manual/divide-the-material/)・[モデル/モーション書き出し](https://docs.live2d.com/en/cubism-editor-manual/export-moc3-motion3-files/)。

## 2026-10-16 の検証と制約

- `mise exec -- bash tools/check.sh`: 依存方向・整形・静的解析と387テストが成功。新規は動作/停止/欠損画像の10件と、説明別表情の5件。
- 表情変更、通常だけの瞬き、動きを減らす設定の途中切替、TickerMode、透明ダイアログによる被覆、アプリ休止/再開、瞬き中の削除、画像欠損を確認。説明画面では表情変更によって保存JSONが変わらないことも確認した。
- Web releaseビルド成功。オフライン配布資源は57件。専用ChromeでOPの章切替・待機・ガイドを操作し、ブラウザ例外なし。オフライン再読込後に通常＋5差分の全6画像をデコードできることを確認。
- iPhone 17 Pro / iOS 26.1 Simulatorで `integration_test/mina_portrait_test.dart` が成功し、ドライバも終了コード0。全5表情を96pxで表示し、有限動作・通常の目閉じを実描画で確認。動きを減らす切替後は6秒経っても描画領域の画素が一致した。
- 親と別担当で原画、Webの40px/34px表示、iOSの表情一覧と瞬き画像を目視確認。通常絵 `mission_control.png`、依存の採用版、lockfileは変更していない。
- iOS検証は表情コンポーネント用ギャラリー。ゲーム全体の `prototype_test.dart` は今回は再実行していない。実機での電池/長時間負荷、Android、Safari/Firefoxは未実施。
- 表情差分は内蔵生成によるPNG。パーツ分割モデル・視線追従・髪の変形・口パク・音声同期は未実装。本格的なリグが必要になった段階で別途素材分けと方式を検討する。
- 表情の実装完了時点ではローカル検証までで公開を保留。その後、実動作動画の確認を受けてユーザーが今回分の本番反映を明示承認。公開の経緯は [改善記録](blue-horizon-improvements.md#公開反映の状態) を参照。

実画面: [5表情](../../screenshots/mina-ios-five-expressions.png)、[瞬き](../../screenshots/mina-ios-normal-blink.png)、[有限動作](../../screenshots/mina-ios-finite-gesture.png)、[動きを減らす](../../screenshots/mina-ios-reduced-motion.png)、[Web OP](../../screenshots/mina-expression-web-opening.png)、[通常説明](../../screenshots/mina-expression-web-normal.png)、[ガイド](../../screenshots/mina-expression-web-guide.png)。

## 2026-10-16 のアイコン動画

ユーザーの「いい感じ！」「実際に表情が切り替わったり、まばたきするところを動画で見せて」に対応し、[約24秒のMP4](../../videos/mina-expressions.mp4)を収録した。ゲームと同じ `MinaAvatar` を220pxに拡大した専用画面のiOS Simulator録画。通常→喜→怒→哀→楽→通常と切り替わり、約7秒と23秒に通常表情の瞬きが入る。説明文の横に「ゲーム内の表示を拡大」と明記している。

- 収録用の画面は `integration_test/mina_video_capture_test.dart`。全6画像を先読みし、表情ごとの実画像描画と同じWidget状態の維持を確認してから実時間で動かす。
- iPhone 17 Pro / iOS 26.1 Simulatorで `flutter drive --driver=test_driver/integration_test.dart --target=integration_test/mina_video_capture_test.dart -d <device-id>` が成功。`MINA_VIDEO_READY` を合図に `simctl io <device-id> recordVideo --codec=h264 --mask=ignored` を開始し、`MINA_VIDEO_DONE` でSIGINTを送って保存を完了した。
- 収録後は映像の向きと解像度を調整し、H.264のMP4として保存（1280×588、24.160秒、約19MB）。原本と長さが一致し、再生速度・表情のタイミングは変更せず、生成映像の補間や音声は追加していない。
- 新規の収録用ファイルは整形チェックと静的解析を通過。動画の再生可否、長さ、全表情と2回の目閉じを抽出フレームで確認。ゲーム本体・画像素材・依存は変更していないため、上記387テスト・Web・ゲーム全体のiOS検証は今回再実行していない。
- 今回の確認対象はSimulator上の拡大表示。実機でのサイズ感や長時間負荷は未検証。次はユーザーの動画評価を受けて、動きの強さや頻度を調整する。

## 生成プロンプト

すべて `assets/images/mission_control.png` を参照する個別の編集呼び出し。内蔵生成のみ使用し、CLI/APIは使用していない。通常絵の制作履歴は [生成素材記録](generated-story-assets.md) を参照。

### mina_joy.png

Use case: identity-preserve. Asset type: one facial-expression variant of the approved 2D game adviser Mina. Input image 1 is the APPROVED BASE and exact edit target. Preserve her identity, dark wolf-cut hair silhouette and all hair locks, round navy glasses, mole beside the mouth on the viewer's right, earpiece, navy uniform, line weight, matte simple color palette, head tilt, neck, shoulders, scale, position, and square crop EXACTLY. Change ONLY the eyes, eyebrows and mouth to the expression described below. This is a matched expression sprite, not a new portrait: DO NOT move or resize the face or redraw the haircut, glasses, outfit or pose. Keep the existing simplified flat 2D drawing, no additional glossy highlights, sparkles, blush gradients, cinematic lighting, detailed textures, or accessories. One character only, no text, no emotion symbols, no decorations, no frame. Genuine transparent background with clean alpha edges. Same square canvas and full silhouette as the input. Expression JOY (喜), delighted by a successful mission milestone: open eyes with slightly raised eyebrows, brown irises without shiny points, a bright clearly open smile showing a simple white upper-teeth shape. Friendly proud happiness, more energetic than the base expression. Keep her adult chibi charm; no tears or exaggerated face distortions.

### mina_anger.png

Use case: identity-preserve. Asset type: one facial-expression variant of the approved 2D game adviser Mina. Input image 1 is the APPROVED BASE and exact edit target. Preserve her identity, dark wolf-cut hair silhouette and all hair locks, round navy glasses, mole beside the mouth on the viewer's right, earpiece, navy uniform, line weight, matte simple color palette, head tilt, neck, shoulders, scale, position, and square crop EXACTLY. Change ONLY the eyes, eyebrows and mouth to the expression described below. This is a matched expression sprite, not a new portrait: DO NOT move or resize the face or redraw the haircut, glasses, outfit or pose. Keep the existing simplified flat 2D drawing, no additional glossy highlights, sparkles, blush gradients, cinematic lighting, detailed textures, or accessories. One character only, no text, no emotion symbols, no decorations, no frame. Genuine transparent background with clean alpha edges. Same square canvas and full silhouette as the input. Expression ANGER / FIRM CAUTION (怒), a serious but caring mission adviser explaining a preventable operational problem: eyebrows angled down toward the nose, subtly narrowed slightly upturned eyes, small firm closed mouth with corners slightly down. Restrained cute sternness, not furious or aggressive, no fangs, no angry vein symbol, no flushed cheeks. She is taking the situation seriously, not scolding the player.

### mina_sorrow.png

Use case: identity-preserve. Asset type: one facial-expression variant of the approved 2D game adviser Mina. Input image 1 is the APPROVED BASE and exact edit target. Preserve her identity, dark wolf-cut hair silhouette and all hair locks, round navy glasses, mole beside the mouth on the viewer's right, earpiece, navy uniform, line weight, matte simple color palette, head tilt, neck, shoulders, scale, position, and square crop EXACTLY. Change ONLY the eyes, eyebrows and mouth to the expression described below. This is a matched expression sprite, not a new portrait: DO NOT move or resize the face or redraw the haircut, glasses, outfit or pose. Keep the existing simplified flat 2D drawing, no additional glossy highlights, sparkles, blush gradients, cinematic lighting, detailed textures, or accessories. One character only, no text, no emotion symbols, no decorations, no frame. Genuine transparent background with clean alpha edges. Same square canvas and full silhouette as the input. Expression SORROW / CONCERN (哀), gently concerned about a stalled plan: eyebrows raised at their inner ends, slightly lowered eyelids and softened eyes looking a little downward, small downturned closed mouth. Sympathy and concern, still approachable and cute. No tears, no dramatic crying, no facial color change.

### mina_delight.png

Use case: identity-preserve. Asset type: one facial-expression variant of the approved 2D game adviser Mina. Input image 1 is the APPROVED BASE and exact edit target. Preserve her identity, dark wolf-cut hair silhouette and all hair locks, round navy glasses, mole beside the mouth on the viewer's right, earpiece, navy uniform, line weight, matte simple color palette, head tilt, neck, shoulders, scale, position, and square crop EXACTLY. Change ONLY the eyes, eyebrows and mouth to the expression described below. This is a matched expression sprite, not a new portrait: DO NOT move or resize the face or redraw the haircut, glasses, outfit or pose. Keep the existing simplified flat 2D drawing, no additional glossy highlights, sparkles, blush gradients, cinematic lighting, detailed textures, or accessories. One character only, no text, no emotion symbols, no decorations, no frame. Genuine transparent background with clean alpha edges. Same square canvas and full silhouette as the input. Expression DELIGHT / RELAXED FUN (楽), enjoying the prospect of a new home in space: both eyes gently closed into upward smiling arcs behind the glasses, relaxed friendly eyebrows, a small open laughing smile. Calm warm amusement, distinctly different from the open-eyed celebratory JOY variant. No tears, no blush gradients, no symbols.

### mina_blink.png

Use case: identity-preserve. Asset type: one facial-expression variant of the approved 2D game adviser Mina. Input image 1 is the APPROVED BASE and exact edit target. Preserve her identity, dark wolf-cut hair silhouette and all hair locks, round navy glasses, mole beside the mouth on the viewer's right, earpiece, navy uniform, line weight, matte simple color palette, head tilt, neck, shoulders, scale, position, and square crop EXACTLY. Change ONLY the eyes, eyebrows and mouth to the expression described below. This is a matched expression sprite, not a new portrait: DO NOT move or resize the face or redraw the haircut, glasses, outfit or pose. Keep the existing simplified flat 2D drawing, no additional glossy highlights, sparkles, blush gradients, cinematic lighting, detailed textures, or accessories. One character only, no text, no emotion symbols, no decorations, no frame. Genuine transparent background with clean alpha edges. Same square canvas and full silhouette as the input. Animation frame: NORMAL EXPRESSION BLINK. Change ONLY the eyes to naturally closed relaxed eyelids with simple curved dark lines at the same eye positions; hide irises and pupils. The mouth, eyebrows, cheeks and every other pixel region should remain as close to the input as possible. Keep the SAME small closed smile as the base. This is a brief blink between two identical normal frames, so do not change the emotion, mouth, head position, pose, silhouette, scale or alignment.
