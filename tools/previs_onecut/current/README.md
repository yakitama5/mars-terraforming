# Dear Mars を現行版から直す

[制作進捗](../../../docs/opening-previs/TASKS.md) ／ [時刻表](../../../docs/opening-previs/scenes/README.md) ／ [原本の扱い](../../../docs/opening-previs/decisions.md#直近版からの改訂と旧版の保管) ／ [航海の制作](../retake_v9/README.md)

## どこから始めるか

**改訂1からの修正。** 新しい36秒の撮影・音と検品は[パターン13](../pattern13/README.md)を参照。以下はその元になる改訂1の記録。前後を含めて追加部 G1231〜2550 の画・尺を保った。次に組み替える際は [カット別の撮影記録](../retake_v9/revision1.md) から入り、特に G1740/1741 の針先、G1890/1891 の机、G2000〜2026 の接眼内と縁、G2270〜2300 の連続した引きと、出入りの音の重なりを一緒に確認する。確認中は 720p・30 fps。高解像度の本出力は未承認。

早く探すには「05 検品と手順」の `timeline.html` をダウンロードして手元で開く。G番号か分・秒・コマで検索すると、画・音の修正先、Blender セット、原撮、合成コード、撮影計画を表示する。各ファイルの下には、取得元の番号と ZIP 名を表示する。下部の「モデルをファイル名・用途で探す」から望遠鏡、旗、機材名などを引ける。モデル一覧は比較候補も含むため、実際に直す対象は撮影票で確認する。文字だけならこの1ファイルで使える。「通し映像を開く」では「01 試写」の本編、無音版、軽量版のうち1本を選ぶ。全区間の内容を照合し、同名の以前の出力が混ざるのを防ぐ。単独の追加44秒は通しの時計と開始位置が異なる。

「パターン13」を開き、新01〜12の番号を押すと[新しい絵コンテ](../../../docs/opening-previs/storyboard-pattern13/README.md)と現行の同じ時刻を見比べられる。00:43:00〜01:19:00直前（G1291〜2370）は原稿の時間表による仮割り。絵コンテや参照図を押すと拡大できる。元の12枚・参照9枚と原稿は05にある `Dear_Mars_pattern_13.zip`。この比較用索引に入っているのは改訂1の撮影票とモデル。パターン13の人物・小物の撮影記録は別に管理する。

一時停止して「修正を依頼する位置を控える」を開くと、G、時刻、通し本編のSHA-256の先頭16桁、原画、撮影票と対象音、仮割り内では新コンテの番号をまとめて選択できる。指示を別の作業機で照らし合わせるときは、同じ索引を開いて G を入力する。アドレスの末尾に `#g3327` のように付けてもよい。修正メモの中の原本情報は本人用。公開する記録は時刻と変更内容に絞る。

本人用 Drive の「OP制作 / 現行版」 を開く。通しの上映順を G1〜4504 で表す。1秒30コマ、1コマは48 kHzの1,600サンプル。時刻は分・秒・コマ、先頭は00:00:00。試写版は1280×720。監督が通しを確認した後に、同じ時計で全章を大きい画寸で撮る想定。

| 目的 | 使うフォルダ | 内容 |
| --- | --- | --- |
| 映像の確認 | 01 試写 | 通し本編と章付き軽量版。試写室のZIPは展開して `index.html` を開く |
| コマ・音を修正 | 02 編集原画と音 | 既存3,184枚、航海1,320枚、編集表、全編の音と素材 |
| 原撮から撮り直す | 03 撮影コードとセット | Blenderセット、撮影のPython・C++、カメラ、合成前の層、露光や照合に使う原板 |
| モデルを触る | 04 モデルと共通素材 | FBX、色や地形のデータ、共通素材。個別の望遠鏡FBXもモデル書庫に含む |
| 必要分を取り出す | 05 検品と手順 | この説明、展開用の `kit.py`、書庫一覧 `catalog.json`、検証記録 |

### 別の制作機に展開する

`develop-op` に版管理するのは撮影・現像・編集のコードと資料。大容量の原画、録音、セット、モデルは本人用 Drive から取得する。現行版だけで展開できる。Git で履歴も追う場合は、作業中の変更がない別の場所で `git clone --branch develop-op --single-branch https://github.com/yakitama5/mars-terraforming.git "$HOME/MarsWork"` を実行した後、同じ場所へ展開する。既存の同名ファイルの内容が一致しなければ停止する。将来ブランチが先に進んだときは、当該書庫と対のコードを空の場所に展開して比較する。

05の `START_HERE.txt` に、保管した一式と対になる Git のコミットと案内の照合値を記載した。最初に05の `README.md`、`kit.py`、`catalog.json`、`inventory.json`、`timeline.html` を同じ場所に置く。この説明の相対リンクは展開後の `tools/previs_onecut/current/README.md` と Git の構成に対応する。以下はその場所で実行する。Python 3.9以降の標準ライブラリで作業できる。`--plan` は必要な書庫、ダウンロード量、展開後の容量を表示する。用途を一つ選ぶ。`review` は上映用の原版、`edit` は全編の原画と音と編集用のコード、`reshoot` は `edit` と再撮影に使うセット・モデル・撮影コード、`all` はこれらと検品記録・絵コンテを含む。軽量版だけを見るときは01のMP4を直接開ける。

```sh
python3 -B kit.py --index catalog.json --check-guides
python3 -B kit.py --index catalog.json --purpose edit --plan
python3 -B kit.py --index catalog.json --purpose reshoot --plan
```

一覧に出たファイルを同じ場所に置く。`.zip.001` から始まる書庫は末尾まで全巻必要。ファイル名を変えずに `kit.py` で読み込む。各巻と全体を照合しながら展開するので、結合したZIPの別コピーは不要。その場合は下の例の `--source ..` を `--source .` に変える。用途別のフォルダ名を維持した場合は、5フォルダがある階層を `--source` で指定する。Drive が複数のファイルを外側のZIPにまとめた場合、その外側だけを先に開く。保存先はリポジトリのルート相当。既存ファイルを上書きせずに確定するため、ハードリンクを使える APFS などに展開する。exFAT の外付けから読むときも、展開先と撮影先は Mac 側の APFS にする。

```sh
python3 -B kit.py --index catalog.json --purpose reshoot --source .. --into "$HOME/MarsWork"
python3 -B kit.py --index catalog.json --purpose reshoot --check-installed "$HOME/MarsWork"
python3 -B kit.py --index catalog.json --find tripo_blender/voyage_occhiale_sleeve_8k.fbx
```

作業の続きを行うときは、同じ展開先を指定して不足分を追加できる。書庫、書庫内の各ファイル、既存の同名ファイルをSHA-256で照合する。別の内容の同名ファイルやリンクを見つけたら停止する。異なる修正が入っていたら別の展開先で比較する。`--into` を外すと照合だけ行う。

### ファイル名から書庫へ戻る

- `--find` は `inventory.json` に登録した相対パスを部分一致で検索する。元の ZIP がなくても、取得するフォルダ、書庫名、展開先、SHA-256 が分かる。モデル書庫と撮影資料の両方に同じ FBX がある場合、編集する基準は `assets/tripo_blender/`。重複する原本の照合値が同じか確かめる。
- `--check-installed` は、その用途で必要なファイルを展開先で再照合する。手で修正した原画や Python も「変更あり」として報告し、保存したまま止まる。未登録の新しいテイクは照合対象外。一般の版管理には引き続き Git を使う。
- 編集だけなら上の `reshoot` を `edit` に変える。最初に書庫一式で確認してから、作業用コピーを切る。変更箇所の元データと次のテイクを同じ名前で置き換えない。

## 原画1枚を直す

以降の作業場所は展開先の `tools/previs_onecut`。出力名は新規のものを指定する。動画の書き出しには `ffmpeg` と `ffprobe` が必要。制作時の版は9.0.2。

```sh
cd "$HOME/MarsWork/tools/previs_onecut"
python3 -B current/edit.py --lookup 2138
python3 -B current/edit.py
python3 -B current/edit.py --into assets/current/CheckFilm --preview
```

[編集処理](edit.py)は編集表に照らして全4,504枚と音を検査する。最初の例で表示した絵を作業用フォルダへコピーして直す。例えば G2138 のみなら新しいフォルダ `assets/current/Changes` に `2138.png` だけを置く。ファイル名は上映Gの4桁、RGB各8ビットのPNG。音も変更するなら `--wav` で7,206,400サンプルの48 kHz・2chのPCMを指定する。差し替え前後の照合値、指定した原画・音声のファイル名、基準にした編集表のSHA-256を出力先の `edit.json` に残す。編集の途中で採用版が変わると記録を確定せずに止まる。出力先に `edit.json` がない場合は映像が残っていても未完了として扱う。

```sh
python3 -B current/edit.py --frames assets/current/Changes --into assets/current/CheckCorrection
```

## どの撮影を直すか調べる

ここからは `reshoot` を展開する。[上映表](lineage.py) は原画と撮影・現像手順、必要な追加原板、時刻を結ぶ。

```sh
python3 -B current/timeline.py --at 01:11:07 --verify
python3 -B current/lineage.py --frame 2005 --verify
python3 -B current/lineage.py --verify --tsv assets/current/lighting.tsv
python3 -B current/audit_plan.py --width 1280 --verify
```

[編集索引](timeline.py)は時刻を G1＝00:00:00 で解釈する。G2138 は 01:11:07。画面の `worksets` は Blender で開くファイル。`set` と同じパスの場合は「原板・別名保存」と表示する。`set` は照合用原板、`adapter` は画寸や時刻を渡す撮影コード、`post` は実際の再現像処理。音声の `start` は0始まり、`stop` は区間の直後。既存効果音199件、追加29件、管制6語と、挿入端の前19・後43コマの重なりを [音の配置表](sound_map.py) で引く。G3327 では管制の ignition と点火の衝撃を別々に追える。木・索・受け台の摩擦は [foley.py](../retake_v9/foley.py) の `friction` で計算する。

[撮影計画の照合](audit_plan.py) は1コマずつ指定した全4,504通りと一括指定の工程・露光を突き合わせる。撮影を実行せずに画寸を指定できる。`--verify` で採用元の原撮・撮影票と追加区間の原本も照合する。

| 項目 | 読み方 |
| --- | --- |
| `G` / `chapter_F` / `sample` | 現行上映順、章の先頭から、PCMの先頭から |
| `image` / `sha256` | 採用RGB原画とその照合値 |
| `take` / `take_F` / `physical` | テイク名、テイク内の番号、発射設備の物理時計。空欄は該当なし、または撮影票を参照 |
| `set` / `start` / `recipe` | Blenderセット、撮影や旧素材の選択の入口、合成・現像またはカット固有の計算 |
| `inputs` / `second` | 主な現像入力、接眼内の別撮りや接眼ガラスの縁 |
| `reshoot` / `additional` / `sky_v8` | 再撮影の入口、必要な追加露光や合成、空の原板の旧番号 |
| `offline_linear` / `offline_sha256` | 旧月面の演算結果を未展開の場合に限り、別途照合するパスと撮影時の値 |
| `v8` / `comparison` / `lookup7` | 旧上映G、同じ動作を見比べるV7のG、旧入力検索用の番号。発射で比較番号が空の区間はV8追加分 |
| `take7` 以降 | 前段の撮影・照合をたどるための情報。未採用の比較画像や再生成できる派生ファイルのパスも含む |

G1230の直後にG1231〜2550を挿入。G2551は旧G1231。後半の旧Gに1,320を足す。G2281はカット08の1コマ目で、07と共有する撮影セットでは271コマ目。G2000〜2010に接眼内の月、G2011〜2026に直前のレンズの縁も必要になる。

「別撮りの原板・追加の層と照合値」では、選んだコマを作るための副露光、露光合わせ、接地影、雲のない月や海の原板も見られる。`timeline.py --at` の `exposures` にも同じ内容を出す。例えば G2009 は望遠鏡の06に07の月面を重ねている。G2011は07の画と06の縁を別々に引ける。G2400には旧G1213付近の空と月の撮影票が必要になる。

波の光を触るときは、例えば G1320（帆の奥の海）、G2608（海）、G2802（窓の外）から「海面の反射・撮影と照合」を開く。水面の動きは前後の撮影票から求める。例えば G2720 は書斎F16で、F15とF17の投影を使う。窓の遮蔽は中央の時刻だけで判定する。波の形・時刻は [swell.py](../v3/swell.py) と投影用の撮影票、反射は [tidal.py](tidal.py)、窓の前景と遠景は [roomprint.py](roomprint.py) で追える。`silver03` は採用時の反射を確かめる基準。再撮影では新しい原画と窓のマスクを使って反射を計算し直す。

照合は2通り。通常の `--verify` は書庫に含めた旧月面の線形画像369件も要求する。診断用の `--production-only` は、その撮影済みの線形画像に限って未展開を報告し、現行の原画、前景と背面を含む撮影入力を検査する。存在するファイルの不一致はどちらでも停止する。月面の地形データ、飛砂の軌跡や煙の原本は別に必要。

## 撮影機で原本を検査する

制作時と同じ構成を用意するには、macOS 26.0 以上の Apple シリコンの Mac で [依存3件](requirements.txt) を専用の環境に入れる。以下は CPython 3.14.10、FFmpeg、Blender、Xcode Command Line Tools をインストール済みの場合。作業中のシェルでも毎回 `export` を行う。展開先の名前には日本語や空白を使えるが、改行やコロンは避ける。

```sh
cd "$HOME/MarsWork/tools/previs_onecut"
python3.14 -m venv "$HOME/MarsPython"
"$HOME/MarsPython/bin/python" -m pip install -r current/requirements.txt
export PREVIS_PYTHON="$HOME/MarsPython/bin/python"
export PREVIS_PYTHONPATH="$HOME/MarsPython"
export PATH="$HOME/MarsPython/bin:/Applications/Blender.app/Contents/MacOS:$PATH"
bash retake_v6/py.sh current/doctor.py
```

[環境検査](doctor.py)は Python 環境、旧章のネイティブライブラリ5件、Blender のビルド、動画・音声の書き出し、試写資料のフォントを確認する。GPUの実動作は次の代表コマで調べる。

制作時は macOS 26.7.3、Blender 5.3.1、Metal、OpenImageDenoise、Apple clang++、Python 3.14.10、NumPy 2.5.5、OpenCV 5.1.0、Pillow 13.0.0、FFmpeg 9.0.2 を使用。Blenderは `/Applications/Blender.app` に置き、`Contents/MacOS` をPATHに加える。Pythonの場所は [起動スクリプト](../retake_v5/py.sh) の `PREVIS_PYTHON`、ライブラリのパスは `PREVIS_PYTHONPATH` で変更できる。別の環境で用意したPythonにパッケージが入っている場合、`PREVIS_PYTHONPATH` に空のディレクトリを指定できる。GPUは1台の制作機につき1組のロックを使う。別の展開先で同じGPUを同時に使わない。

旧版の原撮コードと照合票はそのまま保つ。現行版の撮影器で起動した Blender に限り、[旧章の機種指定](../v3/render.py)を[実行機の Metal GPU 1台](hardware.py)に置き換える。処理本体とデノイズの実行ログを検査し、機種名・Blender 版・ビルドを撮影票に残す。検証した制作機は Apple M5 Pro。旧章の一部はAppleシリコン向けのライブラリとmacOSのフォントにも依存する。異なるGPUやOSで全章の実行を保証していない。旧撮影器が参照するFFmpegの場所とロックは撮影の入口が準備する。この機能が作成した設定だけは、端末移動後に自動で設定し直せる。手動設定の `assets/v2_gallery_models/_pipeline_runs/scene01/ffmpeg.path` が旧端末のままなら、設定を控えて新端末の `command -v ffmpeg` の出力に合わせる。新規の展開には端末固有のパスを入れない。

```sh
export PATH="/Applications/Blender.app/Contents/MacOS:$PATH"
bash retake_v6/py.sh -c 'import numpy, cv2, PIL'
python3 -B current/capture.py FirstLook --width 1280 --samples 8
bash retake_v6/py.sh current/mixdown.py assets/current/FirstSound
```

[各章の代表コマ](capture.py)は原撮の確認用。制作コードが入力とカメラを検査してから新しい画寸を設定する。手順自体の確認には少ない標本数を使い、本撮影前に質感とノイズを再評価する。1章だけを調べるには `--chapter 5` のように指定する。結果の `check.json` は上映番号、画寸、Blenderセット、撮影した画像、実行ログで確認したGPUとデノイズを記録する。撮影票中の旧画寸は仕込み時の設定として扱う。

| 章 | 代表G | 元セット・対応テイク |
| --- | ---: | --- |
| 1 火星へ | 105 | [往路](orbit.py)　Quartz01、往路の探査船 |
| 2 草原 | 820 | [地上](land.py)　Tension02、草原の追走 |
| 3 月と海 | 2608 | 同上　land.blend の海、旧G1288。雲と月の最終投影は別工程 |
| 4 書斎 | 2954 | 同上　Book01 の F250。袖、手、製図道具 |
| 5 発射 | 3552 | [発射・月面](flight.py)　Rise01の物理時計444。煙、散乱、水は再合成する |
| 6 旗 | 3796 | 同上　Regolith01のF212。送話姿勢とヘルメット |
| 7 新たな航路 | 4190 | [帰路](orbit.py)　Quartz01、機外の探査船 |

[音の再合成](mixdown.py)は、録音、加工素材、管制6語と蒸気による減衰から199件の効果音を含む既存の音を再構成し、航海の29件を加える。圧縮前の全編と挿入区間、音の配置、出典を現行版と照合する。新たな録音・音楽生成や外部サービス接続は行わない。

### 効果音や管制を一つずつ直す

[音量の調整](balance.py)では、編集索引の音の項目にある `prior[番号]`、`insert[番号]`、`events[番号]` に、元の値から増減する dB を指定する。順に既存効果音、挿入部、管制の各語。重なった音でも対象の配置だけを変えられる。挿入端の二箇所にまたがる同じ配置を変えると、その両方に効く。次は中央点火と管制の最終語を別々に小さくして、別出力で試聴する例。

```sh
bash retake_v6/py.sh current/balance.py assets/current/Listen --gain 'prior[166]=-1.5' --gain 'events[5]=-0.5'
python3 -B current/edit.py --wav assets/current/Listen/master.wav --into assets/current/Screen
```

調整前の全編の波形が現行版と一致することを先に検査する。変更した項目、変更された最初と最後のG、調整後のピークと照合値を `balance.json` に書き出す。元の PCM と原音は保持する。発音位置・加工や組み立てを変えるときは、索引が示す撮影音の配置と処理を作業用に複製し、変更後の音声も必ず全編を試聴する。

### Blender から素材を直す

編集索引で示した原本のうち、`assets/current/worksets/` 内の4点は、別の場所から開いても画像が読めるよう埋め込んだ編集用コピー。草原が `stage.blend`、海と室内・射場の基になるセットが `land.blend`、書斎の手が `original.blend` と `animated.blend`。航海の7セットは `assets/v9_retake_assets/SetsR3/` に入っている。天体と宇宙機の主原板は該当する `scene01.blend` と `scene06.blend`。「原板・別名保存」のものは開いたら最初に「名前を付けて保存」で作業用に複製する。例えば第1章なら `mkdir -p assets/current/Drafts` の後に `cp -n assets/v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend assets/current/Drafts/Ship.blend` としてから複製を開いてもよい。撮影用に開く原板は照合のため保つ。旧章の4原板は `assets/current/edit.json` の `originals` と異なると撮影開始前に停止する。従来の原板と編集用コピーの対応は `assets/current/worksets.json` で確認する。

- [画像参照の検査](inspect_sets.py) は原板の画像名と SHA-256 を照合してから作業用コピーへ埋め込む。撮影機では銀河を展開先から再指定する。書斎の手の4枚は元の建て込み処理と同じ素材を使う。別の作業コピーが必要な場合は次のコマンドを使う。
- 動く構図・被写体・光は撮影時に生成される。保存したセットを開いて変更しても自動的には反映されない。編集用コピーで形を調べ、`adapter` で指す実行側の Python や、そこから読み込む造形・動きのコードを作業用ブランチで変える。検証済みの設定を読んだ後で新しい変更を適用する。参照する FBX 自体を更新した場合は [船体](../retake_v9/hull.py)・[筒身](../retake_v9/sleeve.py) の原本照合値も新しい素材に対応させ、台帳と記録を一緒に更新する。
- 旧章の採用票と原板の照合を残す。照合対象のファイルそのものを新しい形に替えるときは、基準の原板は別に保持し、新規の撮影用コードと入力で新しいテイクを作る。色や粒子、輪郭、合成だけなら `post` の現像コードに絞ってテストする。

```sh
python3 -B retake_v6/serial.py blender --background --factory-startup --python-exit-code 1 --python current/inspect_sets.py -- assets/current/DeskCopy.json --portable assets/current/DeskCopy
```

## 同じ時刻で撮影し直す

[撮影と編集の入口](reshoot.py)に現行の上映番号を渡す。まず [撮影表](call_sheet.py) と [各露光の対応](cues.py) を確認し、実行時だけ `--run` を付ける。以下は接続と山頂を幅1280で確認する例。サンプル数は試験用。幅は1280以上の32の倍数、縦横比は16:9、時計は30 fps固定。原画の画素を増やすときも、Gと露光時刻、音声のサンプル位置を変えない。

```sh
python3 -B current/reshoot.py Join 1230..1232,2138,2550..2552 --width 1280 --samples 16
python3 -B current/reshoot.py Join 1230..1232,2138,2550..2552 --width 1280 --samples 16 --run
```

1. [原撮](capture.py)は採用セット、撮影票と同じ被写体・レンズ・物理時刻で、指定の画寸の新規テイクを作る。雲のない月面、草、窓の被覆率、書斎の別露光なども要求する。撮影票に残っている旧画寸は仕込み時の値。実露光は各コマの `check.json` と画像で確かめる。
2. [航海](voyage.py)では01と08で必要な背景を先に撮る。[空と海](skies.py)の月、星、薄雲、[波の反射](tidal.py)を同じ画寸で現像する。06と07の間では接眼ガラスの縁と内側の月面を自動で追加する。撮影用セットの先頭を開いただけでは、波、雲、カメラと焦点の時間変化は再現できない。変更は撮影コードと入力素材に反映する。
3. [上映表](conform.py)は蒸気を重ねた後の画を一度だけ選び、コマ番号と寸法、現像票、照合値、音声と映像の時刻を照合する。例では `assets/current/Join_order.json` に `assets/` からの相対パスが残る。航海以外は主に `assets/current/Join_*`、航海の原撮と現像は `assets/v9_retake_assets/Join_Ship*` に入る。
4. 720pの部分撮影は、指定分の原画だけを入れ替えて音付き通し映像まで出力する。別の解像度の部分撮影は上映表まで。残りを旧原画で埋めた混合解像度の本編は作らない。全編撮影なら新しい画寸での音付き通し映像まで `assets/current/テイク名_Show/` に作る。

途中で止まったら、設定もテイク名も変えずに同じ `--run` を実行する。[再開処理](progress.py)は同じ名前の二重起動を防ぐ。撮影を始めたときの `edit.json` の照合値を記録して、各工程と上映表への登録時も確認する。撮影表に列挙したコマンドは内容の確認用。実行には照合票も作る `reshoot.py --run` を使う。[原撮と撮影票](adoption.py)は撮影開始時と終了時、再開時に照合する。macOS の版、GPU の機種・コア数、Blender のビルド、撮影と現像で使う Python・NumPy・OpenCV・Pillow・clang++・FFmpeg の版、撮影スクリプト、撮った画や深度が変わると再開を停止する。別の機材で再開する前には `--check-installed` で入力素材も確認する。現像と編集には先行する撮影・現像の照合値を渡す。編集の再開時には採用表・PCM・差し替え映像の原画を再確認し、書き出し時にAACと映像の開始位置と長さも確認する。書きかけの `unfinished_*` は再利用しない。出力に変更があれば停止する。撮影コード・モデル・設定・撮る範囲を意図的に変更したときは、必ず別のテイク名を使う。

### 通し試写の採用後に全編の画寸を上げる

次は3840×2160の**計画を表示するだけ**の例。実際の画寸とサンプル数は、試し撮りした原寸画像でノイズ、ピント、粒子と光量を確認して決める。試写の採否と本出力の設定は監督判断。書庫の容量に加えて、4,504枚の現像済み原画、主・副露光と深度、途中の撮影記録、映像を書き出す場所が必要になる。

```sh
python3 -B current/reshoot.py Whole all --width 3840 --samples 128
```

| 上映区間 | 原撮後の工程 | 再計算する主なもの |
| --- | --- | --- |
| G1〜360、G3613〜4504 | [宇宙・月面](spaceprint.py) | 往復路のカメラ、船、積分露光、月面、バイザー、火星の大気・題字 |
| G361〜1212 | [地表計測](terrain.py)・[草原と月の出](fieldprint.py) | 地表と槍の深度・照明、草と接地影、稜線・月の遮蔽 |
| G1213〜1230、G2551〜2704 | [空と海](skies.py) | 旧G1213〜1384の月、雲、海の反射。航海の背景にも使用 |
| G1231〜2550 | [航海と天体観測](voyage.py) | 8カット、7セット、原撮1,320枚と接眼内11枚 |
| G2705〜3253 | [書斎](roomprint.py) | 窓・袖の遮蔽、机、手、紙の模型と発射場の合成 |
| G3254〜3489 | [発射場](padprint.py) | 散水、噴煙、[火の粉の軌跡と熱屈折](spray.py)、ピント |
| G3490〜3612 | [蒸気](mist.py) | G3581まで発射場、G3582〜3589は蒸気のみ、G3590から月面に重ねる |

全編の主露光は既存章3,176枚、航海1,320枚。別に副露光451枚、地面の露光265枚、雲のない月1枚、接眼内11枚がある。G3582〜3589の8枚は蒸気の計算が画面を満たす。地表の610時点とシャッター内153時点をほかの画寸で撮る際は計測し直す。720pで再計測した照明の丸めは計測票に記録する。`terrain.py --strict` は元の720pに限りファイル一致まで要求する。

#### 画寸を変えた撮影の検証範囲

- 本人用の書庫を別の場所に展開し、G48、616、2608、3192、3309、3678、4362の主露光を1920×1080で撮影。7章分とも実機のMetalとOpenImageDenoise、画寸、時計、再開時の照合が通った。機種名が違う場合の選択は単体試験のみ。
- G3192〜3250の書斎から発射場へ移る夜明けは、[カメラの画寸を設定した後にマスクを生成](land.py)する。G3220で1920×1080の主露光と副露光を撮り、マスクの画寸と画素のSHA-256が一致。合成して再開時も照合した。
- G221は3840×2160で主露光と船体の副露光、積分露光の現像、上映順の登録、再開をテスト。いずれも承認前の試験記録。一部の高解像度試験は方針の確認後に中止した。以降は720pで検証し、全編の画寸変更は監督の通し確認を待つ。

### 章を分けて撮るときと、修正を後から足すとき

同じ編集表から複数のテイクを撮った場合、`--index` を繰り返して上映順に統合する。例は先に A と B を別名で撮り、A の1カットだけを C で撮り直した場合。最初のコマンドは確認のみ。2番目は差し替えて別出力する。

```sh
python3 -B current/edit.py --index assets/current/A_order.json --index assets/current/B_order.json
python3 -B current/edit.py --index assets/current/A_order.json --index assets/current/B_order.json --replace-index assets/current/C_order.json --into assets/current/Joined
```

同じ画寸で G が重ならないように区切る。`--replace-index` は先に登録した G にだけ適用し、同じ G への二重の指定は拒否する。720p で指定しなかった G は現行原画が残る。画寸を変えるときは全4,504枚が必要。別の機材で撮った結果をまとめる場合、上映表とそこにある `source` の PNG を同じ `assets/` からの相対パスに置く。編集表、時刻、画寸、原画の照合値を確認し、適用した上映表の名前と照合値、G、差し替えの有無を新しい `edit.json` に記録する。次の修正用にはテイク本体、撮影コードと撮影時の素材もセットで保存する。

### 再編集・検品と次の改訂

既存の上映表を指定して音だけを差し替える場合にも [編集処理](edit.py) を使える。例は全編撮影後の別出力。音声は別途用意した48 kHzステレオPCM。

```sh
python3 -B current/edit.py --index assets/current/Whole_order.json --wav assets/current/Mix.wav --into assets/current/WholeSound
```

- [検品の手順](../retake_v9/README.md)では通し映像のG、音声、原画、接続の位置と速度を確認する。画寸の変わった本編では、計測領域と判定しきい値を適切な倍率で見直す。全コマを再び等速で試写・試聴し、別の担当も確認する。
- [編集索引](timeline.py) を再生成するときは `python3 -B current/timeline.py --html assets/current/index.html --verify --movies assets/v9_retake_assets/masterR1` を使う。通し3本があるフォルダを指定する。書庫名も載せるなら `--inventory /path/to/inventory.json` を付ける。絵コンテを含む現在の索引はGitか05の書庫で `docs/opening-previs/storyboard-pattern13/` を配置し、さらに `--compare` を加えて生成する。個別に引くときは `python3 -B current/timeline.py --at 01:17:15 --compare`。この仮割りは改訂1の本編に限る。映像を展開していない場合は `--movies` と引数を省き、検索専用にできる。
- 同じ原本から特定の書庫を作り直すには、リポジトリのルートから `python3 -B tools/previs_onecut/current/assemble.py edit_tools --list /path/to/inventory.json --dest /path/to/new-shelf` とする。指定した書庫の入力だけを読み、採用時の照合値と一致しないものは拒否する。新しい版にする場合は入力一覧を別名にコピーして、新たに採用したファイルのパスと照合値を変更する。書庫には本人用の情報を含むので Git へ追加しない。
- 次の改訂を採用したら、該当する入力素材・制作コード・撮影票・原画・音・上映表を一緒に替え、[書庫を作成](assemble.py)する。初めに作業中の版と別の場所へ展開し、[台帳の作成](catalog.py)で収録内容と照合する。転送前に `--inventory /path/to/inventory.json` で入力一覧を作ってから、その一覧で索引を生成する。転送後は別の新しい出力先に `--inventory` と `--remote --timeline /path/to/timeline.html` を指定して本編・無音・軽量版、索引が指す全ファイル、各書庫の照合票を検査する。再編集の時計と本編、変更した箇所の試し撮りを確認して、最後に案内と `catalog.json` を更新する。
- 保管の単位は次の修正に使う一式。上映や合成で読む旧版の採用素材も残す。保存先は本人限定。公開用のコードと手順に個人用の原本、録音、試写映像を含めない。
