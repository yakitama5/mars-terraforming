# 『Dear Mars』V9 改訂2を再撮影する

本人用。監督の通し確認前。映像は1280×720、30 fps、G1〜4504。音は48 kHzステレオ、1コマ1,600標本。第3章のG1291〜2370がパターン13。時刻の最初は00:00:00で、G1291は00:43:00、G2371は01:19:00に当たる。

## 試写から修正位置を伝える

「01 試写」の `V9_R2_guide.txt` に本編と44秒版の対応時刻、`V9_R2_SHA256SUMS.txt` に4本の照合値がある。44秒版の開始は本編G1231。絵コンテの新01は抜粋の2秒、新12から改訂1へ戻るのは抜粋の38秒に当たる。通しの修正メモには上映Gか試写名と時刻を書く。

## 必要な原本を調べる

原稿と絵コンテ、人物などの参照画像は「05 検品と手順」の `Dear_Mars_r2_pattern_13.zip`。改訂1の同じ資料は受領時の記録として残し、同じ場所には展開しない。

1. 「05 検品と手順」から改訂2の手順書庫を展開する。`catalog.json`、`inventory.json`、`kit.py`、`README.md`、`timeline.html` は同じ版を使う。改訂1の同名ファイルと混ぜない。
2. `timeline.html` をブラウザで開く。G番号か時刻を入力すると、撮影票・Blenderセット・原画・現像・効果音と各書庫の対応が分かる。通しの本編、無音版または章付き軽量版を選ぶと同じ位置で比べられる。44秒の試写はG1231から始まる。
3. 手順書を展開した場所で下記を実行する。Python 3.11以降を使う。最初に一覧の照合、次に用途に応じた転送計画を表示する。この段階では展開しない。

```sh
python3 kit.py --index catalog.json --check-guides
python3 kit.py --index catalog.json --purpose reshoot --plan
python3 kit.py --index catalog.json --find voyage_p13_ --purpose reshoot
```

- `review` は「01 試写」の音付き本編、無音版、7章付き軽量版と、前後を含めた44秒。
- `edit` は「02 編集原画と音」。全編の原画、差し替え表、PCM、効果音の原音と編集用コード。
- `reshoot` は02に「03 撮影コードとセット」と「04 モデルと共通素材」を加える。撮影する場合に用いる。
- `all` はさらに試写と検査結果、絵コンテを含む。全編の索引再生成や上映版の検証に用いる。

## 転送と照合

手元に素材が揃っている場合は再ダウンロードも再展開も不要。照合だけなら既存のリポジトリのルートを指定する。制作途中の変更やリンク、未取得は差分として報告される。

```sh
python3 kit.py --index catalog.json --purpose reshoot --check-installed /path/to/mars-terraforming
```

別PCでは計画で指定された書庫だけを、01〜05のフォルダか一箇所に集める。改訂1から引き継ぐ書庫と新しい書庫を併用する。分冊もファイル名を変えずに並べる。展開先は新規フォルダにする。古いV8、改訂1、進行中の変更を上書きしない。最初のコマンドは書庫の検査だけを行う。次のコマンドが展開、最後が照合。

```sh
python3 kit.py --index catalog.json --purpose reshoot --source /path/to/packages
python3 kit.py --index catalog.json --purpose reshoot --source /path/to/packages --into /path/to/new-source
python3 kit.py --index catalog.json --purpose reshoot --check-installed /path/to/new-source
```

## 直すとき

展開先の `tools/previs_onecut` で、該当するブロックだけを実行する。版名の例は未使用の名前に置き換える。ファイル内で指定された実行環境か、同じパッケージを用意したPythonを使う。実行環境の詳細は `current/README.md`、撮影手順は `pattern13/README.md` にある。撮影はBlender 5.3、編集はFFmpegとFFprobeが必要。GPUにMetalを使えない場合は撮影に `--cpu`、Mac以外では `PREVIS_BLENDER` でBlenderの実行ファイルを指定する。

- 新しい36秒は `pattern13/produce.py`。G2266〜2313は鏡筒と月の2露光。保存したセットは配置と動きの確認に使い、コマごとの光と合成を含む再現には撮影コードと撮影票を使う。人物はリグの付いた派生から骨と重みだけを取り、Tripoで8Kを生成した元の形状と画像を使う。
- それ以外は `current/reshoot.py`。映像の基準は改訂1で、下の再編集でパターン13の区間を重ねる。修正した別の区間は `--other` で追加する。
- 音だけを直すときは `pattern13/sound13.py` で別の出力を作り、再編集の音の引数だけを変える。受け渡すPCMには全編の `master.wav` と44秒の `insert.wav` がある。各音のG、原音、加工と音量は `cues.json`、出典は `credits.txt` と `rights.json`。
- 本編の再編集中は `--run` を付ける前に計画を照合する。差し替えるコマは一度だけ指定する。出力先には新しい名前を使う。承認前の試写は720p・30 fpsを維持する。

```sh
bash retake_v6/py.sh pattern13/produce.py DetailA 2300 --run --check-code
bash retake_v6/py.sh pattern13/sound13.py SoundB
```
