# Dear Mars OP の制作資産と復元手順

[OP 資料トップ](README.md) ／ [制作素材の保管先](../assets/README.md) ／ [章別の再利用ガイド](../assets/reuse.md)

現行の試写版は [V9 改訂1の7章](scenes/README.md)。[絵コンテ v5](storyboard-v5/README.md)、次の改稿用の[パターン13](storyboard-pattern13/README.md)、制作コード、[OP 用モデル一覧](../assets/op/models.md)、軽量なモデルと動作、テクスチャ、雲の VDB、検品記録を Git に残す。改訂1の原画と撮影素材は下の「現行版」から取得する。[初回試写の復元](#v9-試写版の復元)と[以前の素材の保管先](../assets/README.md)は比較用。

## 現行版からの編集と再撮影

監督本人の Drive「OP制作 / 現行版」 で、上映用MP4、編集用の全章の原画と音、各セットの撮影に必要な原本を分けて管理する。編集・撮影を再開するときは [使う書庫と手順](../../tools/previs_onecut/current/README.md) を参照。V8 の原画や V4 のセットを含む既存の相対パスは撮影コードが参照する。旧版の試写書庫を別々に戻す作業は不要。30 fps を固定し、現行の確認用画寸を 1280 × 720 とする。

別の制作機では「05 検品と手順」の `START_HERE.txt` から始める。対応する Git コミットの `docs/opening-previs/render-outputs-current.sha256` に、試写10点と案内5点の照合値を記録した。`timeline.html` を手元で開き、時刻から原板・撮影票・現像処理・録音と収録書庫を特定する。通しのMP4を開く場合は「01 試写」の映像を指定する。初回試写も同じファイル名を使うため、フォルダを分けて扱う。試写室だけなら01の `Dear_Mars_v9_review.zip` を展開して `index.html` を開く。

新コンテは05の `Dear_Mars_pattern_13.zip` と [Gitの画像付き原稿](storyboard-pattern13/issue_71_comment.md) にある。`timeline.html` の「パターン13」で、新01〜12の絵と現在の同じ時刻を並べられる。G1291〜2370は仮の割り当て。

- `kit.py` と `catalog.json` で、編集だけなら `edit`、撮影も行うなら `reshoot` の一覧を出す。書庫名と展開先は `inventory.json` からも引ける。保存したままの原板と編集用コピーは別のファイル。旧章の一部のセットには画像を埋め込んだコピーを用意した。
- 再撮影に使う旧章のライブラリは macOS 26.0 以上の Apple シリコン向け。[環境と撮影手順](../../tools/previs_onecut/current/README.md)を確認し、`doctor.py` を実行する。全7章の再撮影と映像の再編集で必要な環境は異なる。旧章には同名のPythonモジュールがある。独自の検品を足すときも、編集索引と各章の現像は手順どおり別々のプロセスで起動する。

## 撮影素材の準備と検査

1. [各章の入力](#素材を復元するときの参照先)から使う素材と版を特定し、[OP 用台帳](../assets/op/models.yaml)の `path` で配置先を確認する。
2. `tools/previs_onecut/assets/` には Git 管理の素材もある。未復元のファイルだけを追加し、配置後に対象の SHA-256 を照合する。既存のファイルと照合値が異なる場合は両方の版を保全する。
3. 同じ GPU を使う撮影ではロックファイルを共有する。[V6〜V9 の排他処理](../../tools/previs_onecut/retake_v6/serial.py)は `tools/previs_onecut/assets/` 配下の `v5_retake_assets/cycles.lock` を先に開き、続いて `v6_retake_assets/cycles.lock` を使う。複製したロックファイルでは同時使用を防げない。
4. 素材を追加したら[台帳の更新](../assets/README.md#台帳の更新)に従い、出典、取得 ID、配置先を記録する。タイトルやゲーム内で使うモデルは[ゲーム用台帳](../assets/game/README.md)で扱う。

リポジトリのルートで[検査](../../tools/check.sh)を実行する。OP だけの変更は `bash tools/check.sh op`、ゲームや共通設定にも変更がある場合は `bash tools/check.sh` を使う。制作機では `python3 -B tools/check_docs.py --local` で Git 管理外の試写・検品メディアも照合できる。

## v9 試写版の復元

以下は初回試写の記録。改訂1の作業には[現行版](#現行版からの編集と再撮影)を使う。

制作機の [V9 試写室](../../tools/previs_onecut/assets/v9_retake_assets/master/index.html) は本編・軽量版・追加44秒・無音の4版を切り替えられる。制作機では `tools/previs_onecut/assets/v9_retake_assets/delivery/` に本人用の13件をまとめた。別端末で試写だけするには、本人用の非共有 Drive「Dear Mars / OP制作 / V9」から **`Dear_Mars_v9_review.zip` を取得し、展開して `index.html` を開く**。軽量版の7章、8カット、20か所の目印とコマ送りが使える。HTML を使わずに `Dear_Mars_v9_preview.mp4` を直接再生することもできる。

| 目的 | `delivery/` のファイル | 内容 |
| --- | --- | --- |
| 見どころを拾う | `Dear_Mars_v9_changes.jpg` | 本編の8カット、白点から山頂へ光が広がる4コマ、満月の接続と後半の同期位置。試写 ZIP にも同梱 |
| 全編を見る | `Dear_Mars_720p30_mb_v9_sfx.mp4` | 音付き本編。1280 × 720、30 fps、4,504コマ。音は 48 kHz、2 ch |
| 追加の8カットを見る | `Dear_Mars_v9_voyage.mp4` | 音付き44秒。単体の00:00:00が本編00:41:00、G1231。[追加分だけの復元](../../tools/previs_onecut/retake_v9/README.md#追加44秒だけを復元する)も可能 |
| 音を外して確認する | `Dear_Mars_720p30_mb_v9.mp4` | 音付き本編と同じ圧縮映像 |
| 4版で見比べる | 上記の3本、軽量版、`index.html`、`credits.txt` | 6件を同じフォルダへ。試写 ZIP の HTML は軽量版専用 |
| 上映原版を再出力する | `Dear_Mars_v9_originals.zip`、`Dear_Mars_v9_recovery.zip` | 追加1,320枚の現像済み原画、通し順、音、復元コード、検査票。既存3,184枚は [V8 の原画 ZIP](#v8-試写版の復元)を使う |
| 立体を修正する | `Dear_Mars_v9_blender.zip` | テクスチャ同梱の7セット、撮影コードと計算済みの地形。カメラと水面の毎コマの更新、別撮りの空・月、現像は[制作手順](../../tools/previs_onecut/retake_v9/README.md)を併用する |
| 出典と照合 | `V9_guide.txt`、`V9_SHA256SUMS.txt` | 見どころと使い方。SHA-256 一覧は[公開用照合表](render-outputs-v9.sha256)と同じ。撮影時の OP 台帳は復元 ZIP の `models/` に固定 |

2026-12-30 に、この版（制作コミット `51c31ae`）の13件、計6,333,406,971バイトを本人用 Drive から読み戻した。全件で非共有、保存名、親、バイト数、SHA-256 が一致した。`V9_SHA256SUMS.txt` は残り12件を検査する。照合表自体の SHA-256 は `bcffeaba0a7df311731e79d1b5fa0957bfd6a547d4d94550bd6f411590fbb3a2`。

V9 一式を同じフォルダに置いた場合は1行目で照合する。再出力だけなら V9 の原画・復元 ZIP と `Dear_Mars_v8_originals.zip` の計3本を揃え、各版の照合表で確認する。Python 3.9 以降の標準ライブラリと ffmpeg / ffprobe が必要。復元 ZIP だけを先に展開し、次を実行する。出力先 `rebuilt` は既存のものと重ならない名前にする。

```sh
shasum -a 256 -c V9_SHA256SUMS.txt
python3 Dear_Mars_v9_recovery/restore.py --verify Dear_Mars_v9_recovery.zip Dear_Mars_v9_originals.zip
python3 Dear_Mars_v9_recovery/restore.py \
  --prior Dear_Mars_v8_originals.zip --originals Dear_Mars_v9_originals.zip \
  --recovery Dear_Mars_v9_recovery.zip --encode rebuilt
```

`--verify` は ZIP 内を展開しながら全ファイルを照合する。新規の場所へ書き出して読み戻す場合は `--unpack 展開先` を加える。`--encode` は圧縮前の原画順・全バイトと PCM を照合する。復元するのは無音・音付き本編と章付き軽量版。`--strict` を付けると3本の圧縮後のバイト差もエラーにする。同じ制作機でも並列圧縮で差が出る場合がある。差が出た場合は再度、復号と試写で確認する。

制作機の Python 3.9.6 と FFmpeg 9.0.2 で末尾に `--strict` を加えて再出力し、3本とも [V9 の照合表](render-outputs-v9.sha256)と一致した。[追加44秒だけの再出力と ZIP の展開検査](../../tools/previs_onecut/retake_v9/README.md#保管と復元の検査)も同じ制作機で行った。

## V9 航海と天体観測の素材

『Dear Mars』[A案](storyboard-v5/voyage/README.md)の02の船体と05〜06の望遠鏡は、現行版の「04 モデルと共通素材」の `Dear_Mars_models.zip` にある。[展開手順](../../tools/previs_onecut/current/README.md)で `tools/previs_onecut/assets/tripo_blender/` に置き、[照合表](tripo_blender.sha256)と [OP 台帳](../assets/op/models.yaml)で照合する。生成・書き出しの識別子は本人用の「05 検品と手順」の Tripo 制作記録に残す。

`voyage_carrack_hull_8k.fbx` は 19,240,092 バイト。船体のみを Tripo Studio でテキストから生成した。HD 3.5、Texture 3.5、PBR を経て Blender 5.3.1 で246,496面、色8192²、法線・粗さ・金属度各4096²、埋め込み4枚を確認。船首・船尾楼、板の継ぎ目と窓、反射を照合した。ゲーム配布時の利用条件は別途確認する。

船は1550年頃を想定した架空のカラック。前檣と主檣に横帆、後檣に三角のラティーンセイルを張る。[Mariners’ Museum の船型資料](https://exploration.marinersmuseum.org/watercraft/carrack-nao/) と [Gresham College の帆装解説](https://www.gresham.ac.uk/watch-now/elizabethan-merchant-ships-and-shipbuilding) を参照した。生成絵は構図の基準とし、帆装は撮影用に組む。

03は [Mariners’ Museum のアストロラーベ](https://exploration.marinersmuseum.org/object/astrolabe/) を参考に、吊り輪、目盛りの刻線、二つの照準孔を持つ回転定規を作った。観測者の横から、孔を結んだ直線の先に星が来る瞬間を撮る。

月面の広域は [NASA Scientific Visualization Studio の CGI Moon Kit](https://science.nasa.gov/svs/cgi-moon-kit/)（Ernie Wright、LRO、LROC・LOLA）を使用。高度は [ldem_64_uint.tif](https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/ldem_64_uint.tif)、濃淡は [lroc_color_16bit_srgb_16k.tif](https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/lroc_color_16bit_srgb_16k.tif)、位置合わせは [lroc_color_2k.jpg](https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720/lroc_color_2k.jpg)。既存の [Apollo 11 の月面写真 AS11-44-6665](https://esrs.jsc.nasa.gov/SearchPhotos/photo.pl?frame=6665&mission=AS11&roll=44) に合わせて向きと投影を調整した。

07の山頂と小衝突孔は演出用の造形。右下、上、左の大きな孔には [Copernicus](https://planetarynames.wr.usgs.gov/Feature/1296)、[Tycho](https://science.nasa.gov/photojournal/ejecta-in-tycho-crater/)、[Eratosthenes](https://planetarynames.wr.usgs.gov/Feature/1820) 付近の標高を使い、縮尺・向きと崩れ方を変えた。影は同じ立体に光を当てて撮った。実際の天体上の配置、特定の夜に地球から見える月や月相の経過時間とは異なる。

### パターン13の人物

[4面図](storyboard-pattern13/assets/)から Tripo Studio で作った2人。本人用の「04 モデルと共通素材」から以下の FBX 4点を `tools/previs_onecut/assets/tripo_blender/` に置く。ファイル名の共通部分は `voyage_p13_`。4面図の入力、Tripo の生成指定、原本、リグをまとめた37点の書庫 `Dear_Mars_r2_figures.zip` も同じ場所に保存し、転送後に照合した。改訂1の書庫だけではこの2人が揃わない。[照合表](tripo_blender.sha256)と [OP 台帳](../assets/op/models.md)で確認する。

| 人物 | 造形用の接尾部 | バイト数 | リグ付きの接尾部 | バイト数 |
| --- | --- | ---: | --- | ---: |
| 航海士 | `navigator_8k.fbx` | 15,590,076 | `navigator_8k_rigged.fbx` | 3,951,548 |
| 天文学者 | `astronomer_8k.fbx` | 16,080,444 | `astronomer_8k_rigged.fbx` | 3,967,868 |

監督指定の人物の8Kは Tripo のテクスチャ生成時から指定する。両者とも四面を入力し、HD v3.5 の形状に Texture 3.5 の `texture_quality=extreme` を適用。PBRを生成して `texture_size=8192` の埋め込みFBXを書き出した。2027-01-01に照合した生成工程4件ずつはすべて成功。軽量版は骨と頂点ウェイトの転送に使い、形状とテクスチャは造形用から取る。保存した撮影セットは [再読込検査](../../tools/previs_onecut/pattern13/inspect_set.py)で描画に使う各画像を造形用FBXの内部データと照合する。

造形用は航海士249,800三角形、天文学者245,414三角形。各モデルに色8192²、法線・金属度・粗さ各4096²を内蔵。各65本の骨を持つリグで動きを付け、撮影用の顔や手、衣装は Blender で仕上げる。OP 用の素材で、ゲーム配布用の検証は含まない。

### 改訂1の革張り望遠鏡

05と06の外筒原本は `tools/previs_onecut/assets/tripo_blender/voyage_occhiale_sleeve_8k.fbx`。14,976,396 バイト、SHA-256 は `a88449e63db319e7ec0996bae27d27f7a3d793d8d634b89e0cb4e7110adce5b2`。本人限定の保存先から読み戻して照合済み。書き出しを再実行しても同一ファイルになる保証はないため、同名の別モデルで上書きしない。

Tripo Studio の HD 3.5（詳細、25万面）、Texture 3.5（extreme、delight）で生成し、PBR 初回は理由表示なしで失敗。再試行後に FBX を取得した。Blender 5.3.1 で123,549頂点、247,202面、色8192²、法線・金属度・粗さ各4096²を確認。[外筒](../../tools/previs_onecut/retake_v9/sleeve.py)は原本の頂点と UV を使い、光軸、外径と受け台の接触部を撮影用に調整した。真鍮の金具、革の継ぎと型押し、木の台、石窓は撮影セットで追加した。[接触検査](../../tools/previs_onecut/retake_v9/benchcheck.py)では、筒内を通る33本の光線、木の受け各1,547点、革の継ぎと糸、台と紙の接地を確認できる。初回試写版の復元にはこの FBX は要らない。

## v8 試写版の復元

制作機では [V8 の試写室](../../tools/previs_onecut/assets/v8_retake_assets/master/index.html) を開く。`master` には試写 ZIP を展開したものと同じ一式を置き、撮影時の配置に戻すときは試写・復元・原画の ZIP を `master` の一つ上に置く。必要なときは本人用の非共有 Drive「Dear Mars / OP制作 / V8」から目的に応じて次のファイルを取得する。元の V7 は別フォルダに残す。

| 目的 | 取得するファイル | 内容 |
| --- | --- | --- |
| 見どころを確認する | `Dear_Mars_v8_changes.jpg`、`V8_guide.txt` | 新旧の同じ瞬間、管制と煙の動き、章別の確認位置 |
| 音付きで通す | `Dear_Mars_v8_preview.mp4` | 720p、7章の頭出し、本編と同じ音声 |
| 高画質で確認する | `Dear_Mars_720p30_mb_v8_sfx.mp4` | 1280 × 720、30 fps、3,184コマ、48 kHz ステレオ |
| 新旧を比較する | `Dear_Mars_v8_review.zip` | 全体を展開して `index.html` を開く。V7とV8の本編、軽量版、無音版、左右比較、抜粋4本、原寸60組、試聴6場面、波形、クレジット |
| 音を直す、時計や検品結果を照合する | `Dear_Mars_v8_recovery.zip` | 原音と編集済みの効果音、声、ミックス、AAC、原画の出典、撮影票、復号記録、比較表、検品結果。照合は同梱の `restore.py` |
| 音付き本編を再出力する | 復元資料と `Dear_Mars_v8_originals.zip` | 上映用の現像済み PNG 3,184枚。3D からの再撮影は[担当別の入力と手順](../../tools/previs_onecut/retake_v8/README.md)を参照 |

個人用フォルダの `V8_SHA256SUMS.txt` は、上の7件と撮影時の OP 用 `models.md`、`models.yaml`、`tripo_blender.sha256` の計10件を照合する。[Git の照合表](render-outputs-v8.sha256)も同じ内容。復元 ZIP の `models/` には同じ台帳を収録した。V7 の照合には[当時の統合台帳](#v7-試写版の復元)を使う。

全10件と照合表を取得した場合は1行目を実行する。続いて、3種類の ZIP を同じ場所に展開し、照合と再出力を行う。照合は Python 3 の標準ライブラリで動く。再出力には ffmpeg と ffprobe が必要。既存のファイルは上書きしない。

```sh
shasum -a 256 -c V8_SHA256SUMS.txt
python3 Dear_Mars_v8_recovery/restore.py \
  --originals Dear_Mars_v8_originals \
  --film Dear_Mars_v8_review/Dear_Mars_720p30_mb_v8_sfx.mp4
python3 Dear_Mars_v8_recovery/restore.py \
  --originals Dear_Mars_v8_originals --encode Dear_Mars_v8_rebuilt.mp4
```

[試写室の検査](../../tools/previs_onecut/retake_v8/review/checkroom.py)には、展開した試写室のフォルダと、案内にある試写室内の照合表の SHA-256 を渡す。写真と比較時刻、保存用ファイル、HTML の参照先も確認する。

制作機で照合する例。リポジトリのルートから実行し、別の端末では `master` のパスを ZIP の展開先 `Dear_Mars_v8_review` に置き換える。末尾の照合値は試写室内の `SHA256SUMS.txt` に対するもの。

```sh
python3 -B tools/previs_onecut/retake_v8/review/checkroom.py \
  tools/previs_onecut/assets/v8_retake_assets/master d5016f44ca0976ef99ea5efb5decfd4ab65ab9fdaf43ffb55a5c5041131d56b5
```

## v7 試写版の復元

V7 の試写室や採用原画は必要時に取得する。上映は試写 ZIP 内の `Dear_Mars_v7_review/index.html` を開く。撮影時の配置に戻すには、`tools/previs_onecut/assets/v7_retake_assets/` の下で試写フォルダの中身を `master/`、原画 ZIP の `Dear_Mars_v7_originals/plates/` を `prints/RunA/plates/` に置く。撮影コードと検査手順は [retake_v7](../../tools/previs_onecut/retake_v7/README.md) にある。個人用 Drive の「OP制作 / V7」は非共有で保管する。閲覧、音の修正、映像の再出力で必要なファイルが異なる。

復元 ZIP の `catalog/` と Drive の V7 台帳は、[納品時のコミット 8d57212](https://github.com/yakitama5/mars-terraforming/tree/8d57212a6189329162881cc12f9d76a03154f9de)に対応する。ZIP の `README.txt` が案内する `develop` は当時のブランチ名。撮影時の制作コードはこのコミットで参照できる。

V7 の再照合には同梱の `catalog/models.md`・`catalog/models.yaml`・`catalog/tripo_blender.sha256` を使う。当時の統合台帳はタイトル用を含む201件。現在の用途別台帳は登録範囲・参照画像・流用情報が異なる。納品時の [復元 ZIP 作成](../../tools/previs_onecut/retake_v7/room/recovery.py) と [保管用の照合](../../tools/previs_onecut/retake_v7/room/archive.py) は当時の統合台帳を前提とする。映像の再出力には ZIP 内の `restore.py` を使う。

撮影時の履歴が手元にあれば、`git show 8d57212:docs/assets/models.yaml | shasum -a 256` で当時の台帳を照合できる。出力を [V7 の照合値](render-outputs-v7.sha256)の `models.yaml` と比較する。

| 目的 | 取得するもの | 使い方 |
| --- | --- | --- |
| 通しで確認 | `Dear_Mars_v7_preview.mp4` | 音声と7章のチャプター付き |
| 試写と比較 | `Dear_Mars_v7_review.zip` | 一式を展開し、フォルダ内の `index.html` を開く。音声入り本編、無音版、v6との左右比較、4本の抜粋も収録 |
| 音の再編集、時計とカットの照合 | `Dear_Mars_v7_recovery.zip` | 展開先の `README.txt` と `restore.py` を使用。声、効果音、PCM、AAC、出典、撮影記録、比較表、章境界の静止画を収録 |
| 上映用映像の再出力 | 上記の復元資料と `Dear_Mars_v7_originals.zip` | 同じ階層に展開する。全3,200枚の現像済みPNGは本編の圧縮前の画像 |
| 撮り直し | [各章の入力](#素材を復元するときの参照先)、[OP 用モデル一覧](../assets/op/models.md)、v4〜6 の制作原画と中間素材 | 上映原画から3Dリグやシミュレーションは復元できない。編集と再撮影の入力を分ける |

[v7 試写版の照合値](render-outputs-v7.sha256) は非共有フォルダ内の `V7_SHA256SUMS.txt` と同じ内容。全10ファイルを取得した場合、そのフォルダで `shasum -a 256 -c V7_SHA256SUMS.txt` を実行する。試写室内の `SHA256SUMS.txt` の照合値は `e1617e6b1b3bc34f1e2b3833943a4b8431f10d7631ea98c4ee7bb1325415beac`。ダウンロードした試写室の検査では、この値を [verify_room.py](../../tools/previs_onecut/retake_v7/review/verify_room.py) の展開ルートに続く引数に指定できる。

制作機では復元資料670件と現像原画3,200件を検証し、ZIPの中の原画とAACから再出力した。ffmpeg 9.0.2と同じ制作機の設定で、音声入り本編は633,853,182バイトすべてが一致した。別環境でのエンコーダーの出力は一致しないことがある。

3種類のZIPを展開した親フォルダで行う照合と再出力の例。照合には Python 3、映像の再圧縮には ffmpeg と ffprobe も必要。元のファイルはそのまま残る。

```sh
python3 Dear_Mars_v7_recovery/restore.py \
  --originals Dear_Mars_v7_originals \
  --film Dear_Mars_v7_review/Dear_Mars_720p30_mb_v7_sfx.mp4
python3 Dear_Mars_v7_recovery/restore.py \
  --originals Dear_Mars_v7_originals --encode Dear_Mars_v7_rebuilt.mp4
```

## V4〜V6 の試写版の復元

2026-12-31。本人用 Drive の「Dear Mars / OP制作」で、見たい版のフォルダを開く。各版とも V8 と同じ11点。本編、軽量版、見どころの一覧、試写・原画・復元の ZIP、案内、モデル台帳3点、SHA-256 の照合表を収める。V4 は無音、V5 と V6 は効果音入り。軽量版と一覧は今回の保管用に追加した。試写 ZIP は当時の内容をそのまま使うため、開くファイル名が版ごとに違う。試写用の空フォルダで展開する。

| フォルダと照合表 | 採用映像（30 fps） | 試写 ZIP を展開して開くファイル | 再出力の内訳 |
| --- | ---: | --- | --- |
| [V4](render-outputs-v4.sha256) | 3,235コマ | `Dear_Mars_review_v4/Dear_Mars_review_v4.html` | 7章を個別に圧縮して結合。FFmpeg 9.0 |
| [V5](render-outputs-v5.sha256) | 3,116コマ | `Dear_Mars_review_v5/Dear_Mars_review_v5.html` | 2,075コマを再圧縮し、同梱のV4から1,041コマを継承。音は試写 ZIP の採用 AAC。FFmpeg 9.0.2 |
| [V6](render-outputs-v6.sha256) | 3,456コマ | `index.html` | [監督修正版](history/v6.md#2026-12-28-通し映像-v6-の監督修正)の原画と復元 ZIP の `sound/preview.m4a`。FFmpeg 9.0.2 |

当時の制作記録で「試写」「原画」「復元」と付けたパスは、同じ版の `Dear_Mars_vN_review.zip`、`Dear_Mars_vN_originals.zip`、`Dear_Mars_vN_recovery.zip` の順に対応する。`N` を版番号に置き換える。試写は ZIP の直下から、原画と復元は展開した同名フォルダの中からたどる。「V4記録」などは復元 ZIP 内の `records/tools/previs_onecut/assets/vN_retake_assets/` 以下を示す。

本編を取り出すには MP4 を直接取得するか、試写 ZIP から取り出して照合表と比べる。撮影をやり直す場合は、別保管の大型モデルや他の版の撮影データも必要になる。復元 ZIP の `catalog/` と `code/` は3版の制作後にまとめた [9fae1f9](https://github.com/yakitama5/mars-terraforming/tree/9fae1f9aacfaa2d3439096748942b86a0178053a) の統合台帳とコード。現行の OP 台帳とは収録範囲が異なる。

再出力する場合は3本の ZIP を同じフォルダに置く。例は V4。他の版では数字を置き換える。1行目は11件そろえた場合の照合。3本だけなら照合表の `.zip` の行だけを照合する。Python 3.9 以降、libx264 対応の FFmpeg、作業用の空き10 GB以上を推奨する。復元先には新しいファイル名を使う。

```sh
shasum -a 256 -c V4_SHA256SUMS.txt
python3 -m zipfile -e Dear_Mars_v4_recovery.zip .
python3 Dear_Mars_v4_recovery/restore.py
python3 Dear_Mars_v4_recovery/restore.py --output rebuilt_v4.mp4 --strict
```

制作機で3版とも復元 ZIP を展開し、全原画の照合と本編の再出力で採用 MP4 との全バイト一致を確認した。V6 は同じ環境でも1回目は再圧縮した映像105コマに微差があり、2回目で一致した。原画と音声は両方で一致。採用版の完全な複製が必要なら、保存した本編を使う。

## v6 発射台の油圧配管

2026-12-29、v6 撮影後に発射台の弁と配管を [非共有の Drive 原本](https://drive.google.com/file/d/12d5149fwp6KZepGY5ANFqJLvMt8vxBdb/view) へ保管し、[共通の SHA 一覧](tripo_blender.sha256) と [OP 用台帳](../assets/op/models.yaml) に追加した。撮影時の [v6 ローカル照合表](render-inputs-v6.sha256) も残す。バイナリは Git に含めない。リポジトリ直下で `shasum -a 256 -c docs/opening-previs/render-inputs-v6.sha256` を実行する。

| FBX | 8K テクスチャ | 書き出し（task / export） |
| --- | --- | --- |
| `s05_hydraulic_manifold_8k_v6.fbx`（11,874,428 バイト、内蔵色画像 8192×8192） | task `01a2b9f9-9faa-77b4-ba12-d2addc8b4528`、model `01a2b9fb-7655-70b7-9956-c4fcc36f30d7` | `01a2b9fd-f74b-727b-82d7-153db89d2bcd` / `01a2b9fe-1970-778b-8621-77a173acb191` |

Tripo の直近4件と制作機の `assets/v6_retake_assets/tripo26` の撮影記録を照合した。形状の初案 `01a2b9ef-b321-79c7-903b-0ce2ad815279` を経て、直管の形状 `01a2b9f2-6eb4-7804-9684-ee9fbabd81ce` から2種類の塗装を作成。先の塗装 `01a2b9f5-5dab-7e67-b1f8-e9a684057ce7` は比較に使い、黒鉛色の取付板と鋳鉄ブロックに仕上げた後の版を上表のFBXに書き出した。共通台帳は実ファイルごとに登録し、この4件に対応する撮影原本は1件。

復元時は上の Drive 原本を優先し、再取得が必要な場合に Tripo で書き出し結果を確認する。原本を `tools/previs_onecut/assets/tripo_blender/` に置く。期限付き URL は記録しない。再書き出しでバイト列が変われば同一ファイルと扱わず、形状・画像・配置を検査する。Tripo の追加 PBR 処理は3回とも失敗したため、金属度、塗装、摩耗、粗さは [Blender の組み立て処理](../../tools/previs_onecut/retake_v6/ignition26/service.py) で制御する。

## 素材を復元するときの参照先

| 対象 | 入口 |
| --- | --- |
| 絵コンテ v5 の制作候補 | [Tripo v2 の分割画像・流用先・復元手順](tripo-refs/README.md) ／ [OP 用モデル一覧](../assets/op/models.md) |
| 共通の Tripo / Blender 素材 | [不足分だけ復元](../assets/README.md#制作機での復元) ／ [Drive からの取得・配置](#tripo--blender-用モデル一式google-drive-の写し最優先の取得元) ／ [SHA-256 台帳](tripo_blender.sha256) |
| Scene 1〜3 の共通・追加素材 ZIP | [v4 のモデル ZIP を復元する](#v4-のモデル-zip-を復元する) ／ [両 ZIP の展開後の SHA-256 台帳](render-inputs-v4.sha256) |
| Scene 4 の採用動画・Scene 5 への接続 | [Scene 4 採用版と Scene 5 の引継ぎ](#scene-4-採用版と-scene-5-の引継ぎ2026-12-11) |
| Scene 5 の r100 用素材 | [Step A 追加素材](#scene-5-step-a-追加素材tripo-max-8k-fbx--衛星地球画像2026-12-16) ／ [r100 検証](v4-qa/s05_step_a/review.md) |
| Scene 6 の機体 | [Tripo Max の FBX と生成履歴](#scene-6-の機体-v01) |
| Scene 6 Step A r04（r03 は比較用） | [機体と静止画の再現](v4-qa/s06_step_a/review.md#ローカルでの再現) ／ [F24 の月面色と標高](#scene-6-f24-の月面色と標高) |

旧絵コンテ v4 では [Scene 1 の完成動画](v4-qa/s01_space_aurora_mars/dear_mars_scene1_1080p_24fps_clean.mp4)を Scene 2 と Scene 8 の接続基準に使った。以下の改訂日付きの記録は各時点の構成と照合結果。復元後は使用する作業版の台帳をリポジトリのルートで照合する。

## 通し映像 v5 の出典と復元

[撮影手順と原画の範囲](../../tools/previs_onecut/retake_v5/README.md) ／ [独立審査の項目](../../tools/previs_onecut/retake_v5/reviews/README.md) ／ [効果音の取得](../../tools/previs_onecut/retake_v5/audio/README.md)

2026-12-26。基準は v4 通し完成版（V4 `Dear_Mars_720p30_mb_v4.mp4`）（SHA-256 `c9c28de843094a201fbfd63b26c7ab87af62233629882a4865b814898576f89f`）とその各章原画、カメラ記録、制作時のシーン。下記 v4 のモデル・走行データ・星図・照明を引き継ぐ。今回の撮影は新規モデルを必要としない。制作機の v4 原画や作業用 blend がない環境では、配布 MP4 だけから同じ踏み込みやカメラの検査を復元できない。

新規の動画・原画・シミュレーション・審査用画像は `tools/previs_onecut/assets/v5_retake_assets/`。効果音は [sfx-pipeline](../../.agents/skills/sfx-pipeline/SKILL.md) を使い、音源と加工履歴は [台帳](../../tools/previs_onecut/retake_v5/audio/sfx_cache/sfx_manifest.json) で識別する。WAV は同じディレクトリのローカルキャッシュ。復元時に取得元とハッシュを照合し、取得できない素材は識別子と失敗理由を記録する。制作物と音声バイナリは Git の管理外。

音響を復元する際は [原音のID](../../tools/previs_onecut/retake_v5/audio/sources.txt)、[録音者・ライセンス・各キューの根拠](../../tools/previs_onecut/retake_v5/audio/cues.md)、[30fpsの開始コマ](../../tools/previs_onecut/retake_v5/audio/audio_cues_v5.json) を使う。制作時はFreesound APIの鍵がなかったため、[公開検索と個別ページの照合](../../tools/previs_onecut/retake_v5/audio/public_cc0.py)で CC0 表示を双方で確認し、公式の高音質MP3プレビューをスキルの取得処理に渡した。検索順位、公開状態、ファイルの差し替えにより再取得できなくなる可能性がある。音源の保管には加工前のWAVも含める。CC0に限定したのは効果音で、映像に引き継いだ素材の別条件は下記と配布用クレジットを参照。

## 通し映像 v4 の出典と復元

ローカル作業用キャッシュは `tools/previs_onecut/assets/v4_retake_assets/` に置く。モデルの置き換えや Drive への追加は行わない。配布するときは映像に添える説明やクレジットに出典、変更点、ライセンスを明記する。

- 星空は ESO/S. Brunier の [The Milky Way panorama](https://www.eso.org/public/images/eso0932a/) の公開版。回転、色、輝度を調整。[ESO の利用条件](https://www.eso.org/public/outreach/copyright/) に従う。v3 と同じ `assets/cosmos/eso0932a_milky_way.jpg` の SHA-256 は `60400c92c54b7c1bd12299c69e83b16e5b6256e7dabacc478c021758ecd28179`。
- Scene 3〜4 の満月は NASA / Johnson Space Center の [Apollo 11 – View of the Moon](https://science.nasa.gov/3d-resources/apollo-11-view-of-the-moon/)（AS11-44-6665、1969年7月21日）。[公開JPEG](https://assets.science.nasa.gov/content/dam/science/cds/3d/resources/image/apollo-11---view-of-the-moon/Apollo%2011%20-%20View%20of%20the%20Moon.jpg) と既存の `assets/planets/moon.jpg` の SHA-256 が `1318334a5089fb186d39996f60677b5f5b42cde74158ceff97b3e2283bfd41d4` で一致した。球への投影と色、明るさを調整した。月面の地面を作る際に参照した足跡写真とは別の素材。
- 火星の Viking カラーと MOLA 法線、地球の昼・夜・雲は [天体の原典・提供元・加工方法](../game/title/title-assets.md#天体) を参照。`assets/planets/` にある5件の画像を同資料の SHA-256 と照合した。採用した画像の範囲は各シーンの原板に従う。
- Scene 2 では、[AnimalAnimator.com](https://animalanimator.com/) の [African Elephant Bull 3D model v3.0](https://github.com/animalanimator/african-elephant-rig-blender/releases/tag/v3.0)（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）の走行クリップ `03_Run` を調査した。[原本 GLB](https://github.com/animalanimator/african-elephant-rig-blender/releases/download/v3.0/african-elephant-bull-rigged-animated.glb) はキャッシュの `scene02/references/` に同名で保存。12,350,976 バイト、SHA-256 `6737c6504a6e3bde75410981f3309e8af42da0fe06fef55a1ccc2fe5ce0c8f60`。配布元のリリース情報と照合。ほかに [Sketchfab の Elephant Anim](https://sketchfab.com/3d-models/elephant-anim-766f267ff6bd4a87a45e3d26286b9d27)（24fpsのFK走行）と [BlendSwap のリグ例](https://blendswap.com/blend/6124) も調べた。体重移動や接地の説明があり、30fpsで直接測定できる[107関節のリグ](https://animalanimator.github.io/african-elephant-rig-blender/)を優先した。
- ゾウの実写は Hutchinson ほか [Are fast-moving elephants really running?](https://www.nature.com/articles/422493a) の Supplementary Movie 1・2（AVI）をローカル検証専用に使用。本編や配布物へ収録しない。キャッシュの `scene02/references/study_only/` に順に `movie1.avi`（SHA-256 `f8cc82e4a22c258bab8857d43d938bc1e244ea4745d9188073e13c492194fe88`）、`movie2.avi`（`1c071be4934a305950a49f3331c2469e5b30347a1d0a002e365c5941fd644543`）。足順、支持時間、後肢の圧縮について[実測研究](https://pubmed.ncbi.nlm.nih.gov/16985198/)も参照する。

- 走行の移植では[原動作の抽出](../../tools/previs_onecut/retake_v4/scene02/donor.py)と[マンモス側の制御](../../tools/previs_onecut/retake_v4/scene02/mammoth.py)で、足運びと体幹、耳、尾、頭と鼻の関節運動を別の骨格に対応づけ、支持時間、足場、振幅と遅れを調整した。ゾウの外形やテクスチャは転用していない。配布時の表示例は「African Elephant Bull 3D model v3.0 by [AnimalAnimator.com](https://animalanimator.com/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [03_Run](https://github.com/animalanimator/african-elephant-rig-blender/releases/tag/v3.0) をマンモスへ移植し、位相・接地・二次動作を変更」。前肢と後肢の荷重差は [Hutchinson ほかの図2](https://spot.colorado.edu/~kram/elephants.pdf) にも照らした。

### Scene 6 の照明・動作の参照

- NASA / Edwin E. Aldrin Jr. [Apollo 11 Bootprint, AS11-40-5878](https://science.nasa.gov/resource/apollo-11-bootprint/) の接写では明るい粉の面に細かな凝集と小石、くぼみ、押し固めた縁が混じり、小さな凹凸にも方向の揃った鋭い影がある。[Lunar soil grain size distribution](https://ntrs.nasa.gov/citations/19740027286) で報告された安定状態の土の粒径中央値は40〜130µm。個々の遊離粒と目で追える塊、フィルムの粒子を区別して扱う。
- 旗の支持棒と打ち込みの資料は [Apollo 11 Lunar Surface Journal](https://www.nasa.gov/wp-content/uploads/static/history/alsj/a11/a11.step.html) の110時間09分35秒付近、[16mm記録の索引](https://www.nasa.gov/wp-content/uploads/static/history/alsj/a11/video11.html)。旗、人物と所作は今回の指示に従い、一人で青と金の国際探査旗を立てる。
- [Apollo 16 の車輪が跳ね上げた砂の軌道解析](https://doi.org/10.1119/1.3699957) と [NASAの月塵に関する技術報告](https://ntrs.nasa.gov/citations/20070021819) を参照。初速度は旗の衝撃に合わせて設計し、飛行中の粒子には重力のみを作用させる。いずれも観察・設計の参考資料で、原写真、映像、音声は本編へ収録しない。

## Scene 6 の機体 v01

2026-12-18、[承認済みの参照画像](v4-qa/s06_step_a/review.md#再制作用の参照画像) から Tripo Max で制作（Tripo 利用規約に準拠）。Blender 向けにテクスチャを埋め込んだ FBX を原本のまま保管。[モデル一覧](../assets/op/models.md) から個別に取得し、`tools/previs_onecut/assets/tripo_blender/` へ置いて [SHA-256](tripo_blender.sha256) を照合する。台帳の task と model は FBX 書き出し元の PBR 工程を指す。

Step A の組み込み用には同じ保管先の [CSM 調整版](https://drive.google.com/file/d/1lQFDVgWk47URZDXPNT6nkj4LSxHuwYQL/view?usp=drivesdk)（`ship_s06_csm_8k_connected.blend`）と [LM 調整版](https://drive.google.com/file/d/1IqbBJtkdgLxAyLUl5OWOhCxJQldNuiTb/view?usp=drivesdk)（`ship_s06_lm_8k_connected.blend`）を使う。各ファイルは4種類のテクスチャを内蔵。変更したのは本体から離れていた小部品の位置のみ。[形状の確認事項](v4-qa/s06_step_a/review.md#tripo-max-v01-のモデル確認)

| FBX | PBR | 書き出し（task / export） |
| --- | --- | --- |
| `ship_s06_csm_8k.fbx`（21,376,748 バイト） | task `01a2874f-a310-768e-ae93-ef666118ca15`、model `01a28750-f0b6-7863-b08e-fe11d6e0b4f6` | `01a28751-f9af-7bbd-840c-1f75c76b980c` / `01a28752-2b26-7a5e-90a0-8ed16917c395` |
| `ship_s06_lm_8k.fbx`（20,542,764 バイト） | task `01a28758-f7bb-7d45-a050-8f912f694218`、model `01a28759-d359-704d-b6e5-cd7404726feb` | `01a2875a-b50b-7d94-940c-953b31c68a7f` / `01a2875a-f499-7381-a6dc-0b8e72b936c9` |

| 機体 | HD v3.5 形状（task / model） | 8K テクスチャ（task / model） |
| --- | --- | --- |
| CSM | `01a28749-d2cb-7673-945f-e6e542c07ed9` / `01a2874a-b8bc-73bc-a47e-fd0984b8fe7d` | `01a2874b-e709-7807-a15e-f675eb28b242` / `01a2874e-4a85-7760-ae8b-4a3ea68ec647` |
| LM | `01a28753-6a85-7296-a69e-899e338fe75e` / `01a28754-f26c-7f34-a6bc-6b9465921b21` | `01a28755-c925-7df0-8ff3-19ae427c708e` / `01a28757-f8ac-7be4-a56f-dd88fbdfd1b3` |

## Scene 6 F24 の月面色と標高

2026-12-18 の Step A は [NASA SVS「CGI Moon Kit」#4720](https://science.nasa.gov/svs/cgi-moon-kit/)（Ernie Wright / USRA、LRO の LROC・LOLA データ）を使用。色は Scene 3・4 と共通の 4096 × 2048、標高は近景用の 5760 × 2880（浮動小数点、1度あたり16画素）。[月面の生成処理](../../tools/previs_onecut/v4/s06_moon.py) で一部を投影し、[絵コンテ F24](storyboard-v4/part3_frames/frame_24_zoomout_rocket_moon.png) に合わせて起伏を強調し、大型クレーター、月の海、月縁の暖色を加えた。地形は演出用。NASA の素材は米国では原則として著作権保護の対象外。[NASA の利用条件](https://www.nasa.gov/nasa-brand-center/images-and-media/) に従って提供元を明記し、NASA の推奨・公認を示唆しない。第三者の権利表示がある素材は別途確認する。

リポジトリのルートから次を実行し、SHA-256 が2件とも一致してから描画する。既存ファイルは上書きしない。月面用の実行環境は Forma CLI 0.4.2、bpy 4.5.18、NumPy 1.26.4、SciPy 1.17.1、Pillow 13.0.0 でローカル描画を確認した。Forma は PATH 上に置く。

```bash
export V4_ENV_CACHE="${V4_ENV_CACHE:-$PWD/.previs_colab_dist/s06_step_a}"
(
  set -e
  mkdir -p "$V4_ENV_CACHE/nasa"
  cd "$V4_ENV_CACHE/nasa"
  base="https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720"
  for file in lroc_color_poles_4k.tif ldem_16.tif; do
    test -f "$file" || curl -fLSs "$base/$file" -o "$file"
  done
  shasum -a 256 -c - <<'SHA256'
918649a7f8ed2f1329b2cd95bb0d25483befdcb60ae1a66db681a637cc21344f  lroc_color_poles_4k.tif
1ea42bf44f7e9d694f79c3afa7145f97fbf06cc67372067d9fe73dce43bad796  ldem_16.tif
SHA256
)
```

## Scene 4 採用版と Scene 5 の引継ぎ（2026-12-11）

ユーザー採用版の [1080p・24fps 全尺](https://drive.google.com/file/d/1P2fOhLVkyocQwPBIyE2fBTJasq2HtR-M/view?usp=drivesdk) は SHA-256 `29fa130459145785a592e84db9b068e90d58c2dca88343ede3c3b2b76e58a0b2`。採用版の終端原画・MP4デコード終端・endpoint・manifest は [Scene 5 引継ZIP](https://drive.google.com/file/d/117_TFBcOpDp2O10BWD8X2cZc-PgEKDBH/view?usp=drivesdk)、SHA-256 `b02911606e260e8917087eec27fc3f0f9dd577866b842ec621eed04be86af6eb`。中身のSHAとDriveメタデータを照合済み。[Scene 5 制作ガイド](scenes/scene5.md)。

Scene 5 用の女性・男性・F-1 4K GLB は、検索で旧個体を列挙できなかったため、台帳 SHA と一致する3点を正規フォルダへ追加保存した。取得先は [Drive正本](https://drive.google.com/drive/folders/12Mm3NQE0_ubIbOD3INj_l_15t8KwwpC7)。旧 pass10full ではこの3点を使用した。r22 は男女のみを継続使用し、F20 は下記の5基一体型へ変更した。Colab の実読込で BaseColor・ORM は各4096×4096、Normal は各2048×2048、飛行士は各78ボーンと確認した。Scene 7・8 は従来の素材キーを使用する。 [Scene 5 検証記録](https://github.com/yakitama5/mars-terraforming/blob/1c67431/docs/opening-previs/v4-qa/s05_launch_multicut/review.md)

## Scene 4 修正後の試写（2026-12-11）

左腕と製図動作を修正した 720p・12fps 試写は [Dear Mars/OP制作/Scene 04 内の動画](https://drive.google.com/file/d/1YWPrMb5Ll2TRpj7FcDULTdeoORIO5uST/view?usp=drivesdk) に保存。SHA-256 `835fee5b67b554b586b1c47d11d804f86ebb28c740c837296f018ee6482b9e97` を Drive から読み戻して照合済み。既存の 1080p マスターは履歴として保持し、今回新規素材はない。詳細は [検証記録 §16-3](v4-qa/s04_workshop_to_pad/review.md#16-3-720p12fps-全尺試写の検品と保管)。

## Tripo / Blender 用モデル一式（Google Drive の写し・最優先の取得元）

`tools/previs_onecut/assets/tripo_blender/` は容量が大きいため Git 管理外にしている（[除外設定](../../.gitignore)）。共通の加工済みモデルを Drive から復元する。Tripo v2 の制作表で `done` の FBX は別の `tripo_v2/` で管理する。

- **Drive の場所**: `Dear Mars/Assets/3Dモデル/tripo_blender/` → [tripo_blender フォルダ](https://drive.google.com/drive/folders/12Mm3NQE0_ubIbOD3INj_l_15t8KwwpC7)（フォルダ ID `12Mm3NQE0_ubIbOD3INj_l_15t8KwwpC7`）
- **ローカルの配置先**　リポジトリのルートから `tools/previs_onecut/assets/tripo_blender/`。Drive フォルダの中身を、サブフォルダ `char_von_braun_v40/`（FBX と `.fbm/` テクスチャ）も含めてそのまま置く。
- Scene 2 のマンモスは [s02_mammoth](https://drive.google.com/drive/folders/1Qc_biysD12PB_bX_kcRP1cnK3OuQwwiQ) から取得し、`tools/previs_onecut/assets/s02_mammoth/` に置く。アカシア2点と砂岩は上記の `tripo_blender/` に含まれる。
- **照合**: `shasum -a 256 -c docs/opening-previs/tripo_blender.sha256`。[現行台帳](tripo_blender.sha256) は Git を正本とし、背景・地面5点は Git の `s05_earth_sat/` で照合する。Drive の `tripo_blender_SHA256SUMS.txt` は旧版。鉛筆 v3・発射塔 v2・発射塔 v2 open の 3 点は 2026-12-10 に Drive へ保存し、Drive 上で SHA-256 一致を確認済み。机の小物 8 点（下の表の `prop_drafting_compass_4k.glb` ほか）も 2026-12-10 に Drive へ保存し、Drive 上で SHA-256 一致を確認、小物を追加した時点では 63 件。`qa_v40_5` の付属品図面 3 点を加え、当時の Drive 台帳は 66 件で一致した。
- **取得方法**　モデル単位で [YAML 台帳](../assets/op/models.yaml) の `drive_id` と `path` を確認する。ブラウザで取得するか、gdrive CLI v3 の `gdrive files list --parent 12Mm3NQE0_ubIbOD3INj_l_15t8KwwpC7 --max 200 --full-name` と `gdrive files download <FILE_ID> --destination <一時フォルダ>` を使う。同名の別 ID もあるので、配置前に SHA-256 を照合する。
- **再利用**　手元の素材を再利用する場合も、配置後に現行の照合表と比較する。異なる版は保全する。
- **採用後**　撮影用の原本と付属画像を本人用 Drive に保存し、[台帳を更新](../assets/README.md#台帳の更新)する。参照画像と Tripo の model / task ID は再生成に備えて残す。

### Scene 4 の付属品図面（`qa_v40_5`）

通信アンテナ取付台、点検カバー、計器取付枠を題材にした架空の製図を制作した。各 `1920 × 1080` の RGB PNG。線画を Blender の紙の色と経年むらに重ね、F14〜F16 の主図面の下から一部が見えるよう配置する。自作の線画で、出典素材はない。3 点は同じ Drive フォルダに保存し、Drive の SHA-256 をローカルと照合した。以前のローカル写しから復元した後は、この 3 点も同じローカルフォルダに置く。

| ローカル名 | 題材 | SHA-256 | Drive |
| --- | --- | --- | --- |
| `s04_accessory_antenna.png` | 通信アンテナ取付台 | `97e97b3ec3dda1b7c4a9f560076cc33235fdf3dcc079545976f57b8fcc5de3c8` | [原画を開く](https://drive.google.com/file/d/1OK9oJ4itnLgzM_MD4SStUnY9izgpOnb9/view) |
| `s04_accessory_fairing.png` | 点検カバー | `c74c89f9404ca627f1c35f7d783a44966e56d1c9131c5da2d9b912922e54814a` | [原画を開く](https://drive.google.com/file/d/1Qkzl5XAEhIkjao0wg_QfWaTaj9eMPNUq/view) |
| `s04_accessory_instrument_mount.png` | 計器取付枠 | `68a31a44fea13f6c11b995818d8f52aad83f8d42eecf5d173007ac7cd35b6520` | [原画を開く](https://drive.google.com/file/d/1GwOYoV3k4jKuUQPeZaFTqIWZVFTrjOYr/view) |

<a id="scene-4-で現在使用準備中の主な素材"></a>

### 旧 Scene 4 で検討した主な素材

| ファイル | 内容・状態 |
| --- | --- |
| `char_von_braun_v40/`（FBX＋`.fbm/`） | **研究者の現行版（`S04_CHARACTER=v40`・既定）**。ユーザーが Tripo で作成し、Blender で扱いやすいよう FBX 化してリグ（65 ボーン）を付けたもの。8K RGB と 4K Normal / Roughness / Metallic。FBX の SHA-256 は `6abaa6385fec4377d93622713c288c3a957b3c79c94350a830a52313fd5c8075`。ユーザーがアップロードした元データは [char_von_braun_v40（ユーザー提供）](https://drive.google.com/drive/folders/1ZUwUcHhsfcce2ugRGmSERkrG45wSk8lp) にもある。 |
| `prop_drafting_pencil_v2_4k.glb` | Tripo HD v3.5 で作った鉛筆 v2（model `01a25940-aaa7-7e44-a280-27740c9ded2b`）。**軸の下側に金色の小さな突起が 4 つある不具合**があるため、刻印の指定を外して再生成し、下の v3 に差し替え済み（`qa_v40_2` 以降は使わない）。 |
| `prop_saturn_v_lut_4k.glb` | Tripo HD v3.5 で作った F18 の赤い発射塔（LUT）（task `01a2593f-7df4-71e3-b307-56cb8e572a0d` / model `01a25942-4f2c-7a33-b128-ddee8ff0962e`、26.9 MiB、SHA-256 `4bed317f9e339c31034399b03075d6b04843a128dd5f54df7a7073af0d595757`）。赤い鉄骨・3 本のスイングアーム・質感は良好だが、実物より**ずんぐりした縦横比**。再生成した下の v2（open 版）に差し替え済み（`qa_v40_2` 以降は使わない）。 |
| `prop_drafting_pencil_v3_4k.glb` | **鉛筆 v3（2026-12-09・採用済み。`qa_v40_2` の F15 / F16 で使用）**。Tripo HD v3.5 の text-to-model（task `01a25a87-eac4-778f-80dc-7c6e9c6ce55a` / model `01a25a89-2aee-79e9-81b6-bbe36e765e81`、10.9 MiB、SHA-256 `8106bcf693281bed2c40c3935f0a020e411bcfbb94c707ce7feeff04c66d9377`）。刻印・文字の指定を外して再生成し、連結成分 1・突起 0・軸は直線。シーンでは外形基準（2×p95 半径）で直径 8.0 mm・全長 185.0 mm に正規化した（実測。最大半径の 2 倍は 8.66 mm で突起なし）。 |
| `prop_saturn_v_lut_v2_4k.glb` | 赤い発射塔 v2 の生成そのまま（task `01a25a88-33b1-796b-b9a1-3b5e76988af1` / model `01a25a8a-722b-737b-8e43-b2d2d8faa19d`、F18 絵コンテの切り抜きを入力にした image-to-model、32.2 MiB、SHA-256 `5e39e72c26698bd4a903d94c3ac068079f59a1131b6863ead3965c1584878481`）。細長い比率（全高/軸幅 約 8）・3 本のスイングアーム・裾広がり。格子の内側に暗灰色の内部コアがあるため、シーンでは下の open 版を使う。 |
| `prop_saturn_v_lut_v2_open_4k.glb` | **赤い発射塔 v2 open（採用済み。`qa_v40_2` の F18 で使用）**。上の v2 から暗灰色の内部コアの三角形だけを色判定で除いた派生版（三角形 54% 削減、テクスチャ・UV は無改変、19.5 MiB、SHA-256 `239cd978e3bed5e4fcc43f8da84e859e2cd4fc5d5e2f7a6a59205f62459ddb2d`）。F18 のように格子越しに空が透ける。シーンでは全高 120.0 m に正規化し、アームの高さ比 `0.3688 / 0.5549 / 0.7397`（絵コンテ `0.369 / 0.553 / 0.741`）でロケット側（+X）へ向け、金属度は `0.22`（Tripo の元は定数 1.0 前後）に下げている。 |
| `prop_drafting_compass_4k.glb` | **製図用コンパス（2026-12-10・小物班。`qa_v40_3` で組み込み済み）**。Tripo HD v3.5 の text-to-model（task `01a25db8-56e8-7c3d-8fd5-372dfc91f0db` / model `01a25db9-cfde-75d1-a525-82ac2ed4e151`、ライセンスは Tripo 利用規約準拠）。12.0 MiB、SHA-256 `dbe355e0a5c862cf48c33c408f6a8021c5f11c0cd5e1369d1f4c5dc9610b19d1`。実寸 **150.0 × 82.4 × 25.9 mm**（長さ × 開き幅 × 高さ）。机に横たえた姿勢で、蝶番が −X・針先が +X（接地面の傾き 0.96°）。連結成分 2（本体と 7.5 mm のナット）、238,574 三角形。`s04_workshop.py` の Forma 製簡易コンパス（`(-0.64, 0.28)`）を**置き換えた**（`S04_FORMA_ASSETS` から外し、Tripo 版を `(-0.635, 0.235)`・yaw `18°` に置く。`s04_drafting_compass.glb` のファイルは残してある）。 |
| `prop_set_squares_4k.glb` | **三角定規 2 枚（大小重ね・同上）**。Tripo HD v3.5（task `01a25db8-53da-77d1-b484-0d4904f83ecc` / model `01a25dbb-237a-7b67-858b-8f3ecc1b431d`）。11.3 MiB、SHA-256 `0781821bdb51037b66d7a1bc246fb49d1750302c42ec03ade675c76420549be6`。実寸 **250.0 × 130.4 × 6.2 mm**（大 250.0 × 128.5 mm の上に小 92.8 × 68.8 mm が重なる。板厚は各 3 mm）。派生: 元の厚み 12.1 mm を 3 mm に潰して水平に寝かせた。連結成分 2、240,624 三角形（退化三角形 4 を除去）。**質感は合板・OSB 風で、透明なプラスチックの定規には見えない**。シーンでは 0.88 倍（長辺 220 mm）で使い、薄い着色アクリルの専用マテリアル（粗さ `0.04`・IOR `1.49`・透過 `1.0`、大はわずかに緑・小はわずかに琥珀）に差し替えている（`qa_v40_3`）。 |
| `prop_protractor_4k.glb` | **真鍮の分度器（同上）**。Tripo HD v3.5（task `01a25db8-50e2-71d8-91de-c35ff4933cd1` / model `01a25db9-d64b-7d76-ab33-2afb4e38c7f4`）。13.0 MiB、SHA-256 `11e8a3c3bb2192ddcb03cf2b10998671a7cf985be09ce78db1675b5d674aa05a`。実寸 **150.0 × 127.0 × 3.5 mm**（半円の弧が +Z、底辺が −Z、水平に置く）。派生: 元の厚み 12.6 mm を 3.5 mm に潰した（×0.278）。連結成分 1、239,626 三角形。表面は金箔を貼ったように細かく波打つ（中景・遠景なら問題ない）。 |
| `prop_technical_pen_4k.glb` | **製図ペン（同上）**。Tripo HD v3.5（task `01a25db8-4570-7587-9c0d-5401798228e3` / model `01a25db9-865c-7621-ab93-72cf73d5ecf9`）。9.7 MiB、SHA-256 `277865e27793ec11704aad756310fda97c19399ca1f29b10c0f1e16d0e6241ce`。実寸 **140.0 × 14.1 × 13.6 mm**（横倒し、ペン先が +X、クリップが +Z）。連結成分 1、199,290 三角形。「クリップなし」の指定に反してクリップが付いたが、採用に支障はない。 |
| `prop_ink_bottle_4k.glb` | **インク瓶（同上）**。Tripo HD v3.5（task `01a25db8-3f3e-70ad-adbd-5aecf3c5c680` / model `01a25dba-c50d-782b-b0fb-d64511968823`）。9.6 MiB、SHA-256 `5578a0b082da78a635ca4da11a64273ab054409663add986755007f449c59e77`。実寸 **37.7 × 44.5 × 62.0 mm**（立てて置く）。連結成分 1、198,598 三角形。黒い光沢の瓶で、寄ると表面が皺のあるフォイル状に見える（中景・遠景なら問題ない）。 |
| `prop_round_spectacles_4k.glb` | **丸眼鏡（同上）**。Poly Haven `round_spectacles`（Sean Buckley、**CC0 1.0**、<https://polyhaven.com/a/round_spectacles>、4K glTF）の派生版。19.7 MiB、SHA-256 `9432cadb24f84f21a1609a25de2b36ec8b73be62f7b9d96d8030d085b29bc3bc`。実寸 **157.8 × 149.0 × 46.3 mm**（幅 × 奥行き（つる込み）× 高さ。yaw 0 でレンズ面が +Z、つるが +Y 側へ延びる）。派生: 元のレンズは煙色で黒く潰れるため、レンズの BaseColor テクスチャの複製を外し、無色透明（`KHR_materials_transmission` = 1、粗さ 0.03、金属度 0）にして、接地・中心合わせした。連結成分 15、11,810 三角形。 |
| `prop_magnifying_glass_4k.glb` | **虫眼鏡（同上）**。Poly Haven `magnifying_glass_01`（Nazar Borodavka、**CC0 1.0**、<https://polyhaven.com/a/magnifying_glass_01>、4K glTF）の派生版。4.0 MiB、SHA-256 `7263a56b88c017774990b8772961d9e7d202d6a3a5e156e0aad693fb6f226d9f`。実寸 **271.6 × 132.1 × 26.7 mm**（柄が −X、レンズが +X、水平に寝かせた）。派生: 机に寝かせて接地・中心合わせした。連結成分 3、7,240 三角形、レンズは `KHR_materials_transmission`。 |
| `prop_pencil_cup_2k.glb` | **ペン立て（ペン・鉛筆 4 本入り）と消しゴム（同上）**。Poly Haven `stationery_supplies`（Mateusz Sadek、**CC0 1.0**、<https://polyhaven.com/a/stationery_supplies>、**2K** glTF のため `_2k`）から、カップ 1 点・ペンと鉛筆 4 本（傾けて挿す）・消しゴム 1 個だけを取り出して再構成した派生版。6.9 MiB、SHA-256 `d0ba3d40c8e3d7bf4d8a4a6c9f68656d42b0a0f26f14628e571aa373510b27bd`。実寸 **147.4 × 96.2 × 201.6 mm**（高さはペンの先まで）。**カップの軸は外形の中心から −31.9 mm（X）・−6.3 mm（Z）ずれている**（消しゴムが +X・+Z 側）。連結成分 14、2,881 三角形。 |
| `prop_drafting_pencil_4k.glb` / `prop_vintage_mug_4k.glb` / `prop_shelf_books_row_4k.glb` / `prop_vab_complex_4k.glb` | Scene 4 の小物と VAB の 4K 版（`qa_v40_1` で使用。`qa_v40_2` 以降、鉛筆は上の v3 に替わり、マグ・本・VAB は引き続き使う）。 |
| `char_von_braun_4k.glb` / `char_von_braun_v35_4k.glb` | 研究者の旧版。参照用に残している。 |

**机の小物 8 点（上の表の `prop_drafting_compass_4k.glb` から `prop_pencil_cup_2k.glb` まで・2026-12-10・小物班）の共通事項**

- **共通の姿勢と寸法**: glTF の Y-up・メートル単位で実寸を焼き込み済み。原点は外形（バウンディングボックス）の XZ の中心で、底面が `y = 0`（机の面に置けばそのまま接地する）。長辺は +X、yaw 0 の正面（カメラ側）は +Z で、Blender へ読み込むと −Y を向く。ファイル名の `_4k` / `_2k` はテクスチャ解像度。`qa_v40_3` で `spec.py` の `TRIPO_ASSETS` に 8 キー（`desk_compass_4k`・`desk_set_squares_4k`・`desk_protractor_4k`・`desk_technical_pen_4k`・`desk_ink_bottle_4k`・`desk_round_spectacles_4k`・`desk_magnifying_glass_4k`・`desk_pencil_cup_2k`）を登録し、Colab 用のファイル一覧（`run_s04_stills_colab.sh`・`run_scene_colab_cli.sh`）にも追加して組み込み済み。配置は `s04_workshop.py` の `DESK_PROPS`。配置案と組み込みの結果は [Scene 4 再開ガイド](scene4_handoff.md#机の小物-8-点の素材と配置案2026-12-10小物班-qa_v40_3-で組み込み済み) と [検証記録 §11-2 (4)](v4-qa/s04_workshop_to_pad/review.md#4-机の小物-8-点の組み込み) にある。
- **Tripo 5 点の作り方**: HD v3.5 の text-to-model（texture / PBR / delight、detailed 4K）。MCP が `model_url` を返さなくなったため、`tripo_export_model`（glb・4096）→ `tripo_get_model_task` → `tripo_get_model_export` で取得した。書き出しは meshopt 圧縮なので `npx -y @gltf-transform/cli dequantize` で展開し、実寸化・接地・中心合わせ・テクスチャ名の整理（`<ファイル名>_basecolor / _normal / _rm`）を行った。書き出し直後（meshopt 圧縮のまま）の SHA-256: コンパス `8a6e12b1…`、三角定規 `772b5ea5…`、分度器 `3415d466…`、製図ペン `9449876b…`、インク瓶 `31f16a88…`（完全な値は `.previs_colab_dist/s04-asset-previews/props_manifest.json`）。書き出しのダウンロード URL は 24 時間で失効する。Tripo の消費クレジットは MCP から取得できず不明（text-to-model 6 回＋書き出し 6 回）。
- **改変の記録**: 三角定規・分度器は厚みを実物相当まで潰した（派生）。Poly Haven の 3 点は CC0 で表示義務はないが、出典と改変（眼鏡のレンズ無色化、虫眼鏡の寝かせ、ペン立ての再構成）を [Scene 4 検証記録 §6](v4-qa/s04_workshop_to_pad/review.md#6-外部素材の出典ライセンス改変内容クリーン版クレジット集約用) にも記した。派生の手順は `.previs_colab_dist/s04-asset-previews/props_tools/derive_props.mjs`（Node と `@gltf-transform`）、元データ（Tripo の書き出しと Poly Haven の glTF 一式、約 65 MB）は同 `props_src/` にある（いずれも Git 管理外）。
- **不採用**: Tripo の雲形定規（task `01a25db8-4241-7978-8f53-06e41a828a52` / model `01a25db9-ade1-70c2-9450-150a47f54fc5`）は、穴あきの U 字の平らな象牙色の板で雲形定規に見えないため採用しなかった。Poly Haven の `seadogs_compass`（CC0）は、Forma 製の真鍮コンパス箱の置き換え候補として未作成。
- **検証**: gltf-validator でエラー 0（警告は Tripo 原本と同じ `MESH_PRIMITIVE_GENERATED_TANGENT_SPACE` のみ）、`shasum -a 256 -c docs/opening-previs/tripo_blender.sha256` で 63 件すべて OK。プレビュー画像は `.previs_colab_dist/s04-asset-previews/props_*.png`（8 点の 4 面図、実寸比較、F14 / F15 / F16 への配置合成、上面の配置図）。Blender（Cycles）への読み込みと描画は `qa_v40_3` で実施済み（Colab L4。結果は検証記録 §11。この項の検証自体は three.js での確認まで）。

## 動画とモデルの保管先

この表は絵コンテ v4 の制作時に保存した個別映像とモデル。現行の試写の修正は[現行版からの編集と再撮影](#現行版からの編集と再撮影)を参照する。

| 内容 | 保管状況と用途 |
| --- | --- |
| Scene 2 完成動画（92.7 MiB） | Google Drive に保管済み。1080p・24fps・26.5 秒・636 コマ。[Drive で再生](https://drive.google.com/file/d/13xR13_L9vwor8ep1e_d2rKfKjqlPPGL5/view?usp=drivesdk) |
| 共通モデル ZIP（155.2 MiB） | Google Drive に保管済み。AURORA、狩人、アポロ系、Scene 3 以降の土台を含む 32 ファイル。[tripo_v4_assets.zip](https://drive.google.com/file/d/1EamOCoephe8_kqovzyJ7HRkCkylBawxf/view?usp=drivesdk) |
| Scene 2 追加モデル ZIP（60.0 MiB） | [dear_mars_op_v4_scene2_models.zip](https://drive.google.com/file/d/1c8NECgK_4BAnsWi1aKWppLESGirUgbFF/view)。採用マンモス、アカシア2種、砂岩地形の4ファイル。2026-12-18 に ZIP と各 GLB の SHA-256 を照合済み。 |
| Scene 3 完成動画（21.4 MiB） | Google Drive に保管済み。1080p・24fps・14.0 秒・固有 336 コマ・クリーン版（SHA-256: `df7b3d83166c261ad562e04549fbc525b9540f5981d0e95463f711a890fb203f`）。[Drive で再生](https://drive.google.com/file/d/1mSGffK7YmDaDrYrTg6KGWJx4MOvWy1H9/view?usp=drivesdk) |
| Scene 4 研究者 4K PBR モデル（19.9 MiB） | `char_von_braun_4k.glb`。従来 2K 版のジオメトリ・UV・78 ボーン・法線を無改変保持し BaseColor/ORM を 4K 化（SHA-256: `4925f26b7bacda640a5f93bcc15ec5c00f5c78053a593a56c288fe484f6ce4c4`）。ローカル `tools/previs_onecut/assets/tripo_blender/` で作成・Scene 4 試写採用・Opus 5.5 `PASS` 済み。[Drive の保存先](https://drive.google.com/file/d/10j0MnQbSSIWEmPgjA_z39u89559hygfe/view) |
| **旧 v40_6 Scene 4 完成動画（履歴・91.2 MiB）** | `1920×1080`・24fps・18 秒・固有 432 コマ。SHA-256 `c2c5d7f29135c62a36324ec0011867117f3d7abf542a8d2f25a6c2613a1aff90`。 [Drive で再生](https://drive.google.com/file/d/1eF4XwE_jQJi-xPr9r1bjD2KeKiUpxivl/view?usp=drivesdk) ／ [マスターの検証記録](v4-qa/s04_workshop_to_pad/review.md#15-7-採用マスターの検品と保管) |
| **Scene 4 の承認済み試写（`qa_v40_6`）** | `1280×720`・`12fps`・`18.00 秒`・`216` 固有コマ。SHA-256 `2bbc42dd07d75f7fdb86ef8e65d86e34c95da653b71f5a59a06e87bce42d1243`。 [Drive で再生](https://drive.google.com/file/d/1rMJXBI-mMSxJiNkmFaKoGDWIwX0tSwLP/view?usp=drivesdk) |
| **Scene 4 の検証資料（`qa_v40_6`）** | 静止画 15 枚・補助ボード 13 点・計測 JSON 4 点。SHA-256 `1a6d2652318fca0336be9aa7a053acbb58a5a2c873c76fe9b79d12479359ce2e`。 [Drive の ZIP](https://drive.google.com/file/d/1-wencDA-DulRyvZvjGqHi5CYwtVQ_mvj/view?usp=drivesdk) ／ [検証記録](v4-qa/s04_workshop_to_pad/review.md) |
| **旧 v40_6 マスター制作コード（履歴）** | `35385c3` の制作コード ZIP（77 件）。SHA-256 `b391b460542cc517e38e11c8ce510f1e9701f0b13a1d376a7a68770f0572a05d`。 [Drive の ZIP](https://drive.google.com/file/d/1gPkkJ1T4PjFGXeJ5Ib0j9bdofkgIG1mw/view?usp=drivesdk) |
| **旧 v40_6 マスター検証・再制作資料（履歴）** | 1080p の代表コマ・比較ボード・計測・終端カメラ、差分パッチを収録。SHA-256 `bc8a1965543239d0bb09b3bbb5ef71016ba0814e3b8fd3e2523da7ce00e40115`。 [Drive の ZIP](https://drive.google.com/file/d/113AqeP5YJTJEOmFqpxqkukU-V4uU-XVE/view?usp=drivesdk) |
| Scene 4 の過去の試写（5.5 MiB） | `dear_mars_scene4_720p_12fps_previs.mp4`。720p・12fps・18.0 秒・固有 216 コマ・クリーン版（SHA-256: `3b2dd6823f5adbdd5d66e9acb7c117d0b11aa8054a3c248318e3ae0db4a6629d`）。ローカル `.previs_colab_dist/worktrees/dear-mars-scene4/.previs_colab_dist/s04-previs/` に保管。 |
| Scene 5 先行 4K PBR モデル 3 体（計 72.7 MiB） | `prop_f1_engine_bell_4k.glb`（25.0 MiB / SHA-256: `4959139d...`）、`char_astronaut_apollo_female_4k.glb`（24.8 MiB / SHA-256: `3eb83949...`）、`char_astronaut_apollo_male_4k.glb`（22.9 MiB / SHA-256: `8b2b643c...`）。従来 2K 版のジオメトリ・UV・法線・78 ボーンを無改変保持し 4K BaseColor/ORM へ差し替え済み（ローカル `tools/previs_onecut/assets/tripo_blender/`）。正規フォルダに同一SHAの復元用個体を保存済み（上の Scene 5 再開ガイド参照）。 |

### Scene 2 追加モデルの復元（2026-12-18）

Scene 3 制作時の `s03_mammoth.zip` と `s03_glbs_b.zip` から採用 GLB を回収した。元の更新日時を保持し、パス順に DEFLATE レベル6で再梱包した。個別の取得先と SHA-256 は [OP 用台帳](../assets/op/models.yaml) を参照。

| Tripo の素材 | task_id | model_id |
| --- | --- | --- |
| アカシア A | `01a2356f-ba61-7850-b23c-f14573bdbeab` | `01a23572-0e9a-7b0e-b7ce-5a405d5c5842` |
| アカシア B | `01a23572-3ebe-77e9-a06a-0549088d27b7` | `01a23574-7a4f-754d-9c90-d7862162e1c7` |
| 砂岩 | `01a23c58-06e8-715e-871a-7dd8b3661d0e` | `01a23c5b-7723-7712-9f56-4ce4c2e0f58a` |
| マンモス原型 | `01a23f2f-b718-7af4-9061-08e04722e51b` | `01a23f33-c4dd-7569-9559-383a28f9a080` |
| マンモス四足リグ | `01a23f36-7ba5-7ee3-a87f-73d88106784c` | `01a23f38-4477-77b1-9a0e-e93ef088a578` |

Tripo Studio で5件の成功履歴を確認した。既存エクスポートは0件。アカシアは原型を glTF-Transform と Meshoptimizer で簡略化し、A・B とも採用版のハッシュを再現した。砂岩の簡略化、マンモスの四足リグに対する簡略化と足裏・牙の加工は再実行していない。映像制作には復元済みの GLB を使う。

Scene 2 の追加モデル ZIP の SHA-256 は `c1f300f94a36d7562ba65b7470987f800e784144a8cb8af18c4b291df8b4b5e4`。採用マンモスのファイルは `tools/previs_onecut/assets/s02_mammoth/char_mammoth_s02_anatomical.glb` に展開する。モーションクリップは同じ場所に Git で収録済み。

Scene 2 の最終フレーム、キーフレームと絵コンテ比較は [検品資料](v4-qa/s02_mars_sun_savanna/) に掲載。素材の利用条件と改変は [クレジット資料](v4-qa/s02_mars_sun_savanna/stills-review-relight/scene2_stills_sources.md) を参照。

Scene 3 の最終フレーム、キーフレーム、絵コンテ比較、Opus 5.5 検証結果、外部素材クレジット、および Scene 4 研究者 4K PBR の比較資料は [Scene 3 検証記録](v4-qa/s03_hunt_moon_sea/review.md) に掲載。Scene 3 のコード ZIP 生成は `python3 tools/previs_onecut/v4/colab_bundle_v4.py code --scene s03_hunt_moon_sea` を使用する。

## v4 のモデル ZIP を復元する

リポジトリのルートで実行する。以下は両 ZIP の保存先が `~/Downloads` の場合。共通 ZIP の中は `tripo_blender/`、追加 ZIP の中はリポジトリからの相対パスで始まる。

```bash
unzip -n ~/Downloads/tripo_v4_assets.zip -d tools/previs_onecut/assets
echo 'c1f300f94a36d7562ba65b7470987f800e784144a8cb8af18c4b291df8b4b5e4  dear_mars_op_v4_scene2_models.zip' | (cd ~/Downloads && shasum -a 256 -c -) &&
  unzip -n ~/Downloads/dear_mars_op_v4_scene2_models.zip -d .
shasum -a 256 -c docs/opening-previs/render-inputs-v4.sha256
```

Scene 1 や Scene 3 の現行コードで着手する場合は共通モデル ZIP で始められる。Scene 3 の冒頭で Scene 2 の採用モデルを引き継ぐときは追加 ZIP も復元する。既存ファイルのチェックサムが異なる場合は、その作業版を保全してから採用版に揃える。

レンダー用のコード ZIP は対象版の制作コードから作り直す。Scene 2 のコード ZIP には追加モデルのうち採用マンモスと Git 管理の対応クリップが入り、残りのモデルはシーン別ハーネスが梱包する。

```bash
python3 tools/previs_onecut/v4/colab_bundle_v4.py code --scene s02_mars_sun_savanna
```

全資産が揃った状態を確認する場合は `python3 tools/previs_onecut/v4/colab_bundle_v4.py preflight`。通し付きの引き渡し用 ZIP やバイナリパッチは、その版の記録または Git の差分から作成できる。レンダー途中の出力、試作動画、Colab の作業ファイルとキャッシュは生成物として扱う。

## Scene 4 人物（MPFB 2.0.18 + MakeHuman CC0）※ 不採用

> 2026-12-09 時点で MPFB 版は**ユーザーが不採用と判断**しており、既定は `S04_CHARACTER=v40`（上の表）。以下は記録として残している。

`S04_CHARACTER=mpfb` では、Tripo の人物ではなく MPFB 2.0.18 を Blender 4.5 ヘッドレスで使って人物を生成する。
`tools/previs_onecut/colab/bootstrap_mpfb.sh` が MPFB 本体、MakeHuman の CC0 アセット、skins02 を SHA-256 固定で
`/content/v4_env_cache/mpfb` に取得する（URL と SHA-256 は同スクリプト冒頭にある）。`run_scene_colab_cli.sh` が自動実行する。
クレジット: MPFB (MakeHuman Community)、MakeHuman system assets (CC0)。`S04_CHARACTER=tripo` で従来の Tripo 人物に戻せる。

## 2026-12-15 Scene 5 追加素材

**原本の配置**　Drive の「原本 / Scene 05 - FBX」はモデル名から始まる。制作機では [復元コマンド](../assets/README.md#制作機での復元) の `--scene5` で、`tools/previs_onecut/assets/apollo/` の下に船内の `interior/` と発射場の `launch/` を分ける。FBX と同じ階層の `.fbm/` 内に画像を置く。[旧版の同期処理](../../tools/previs_onecut/v4/s05_step_a.py)にはこの2フォルダが入る親を渡し、Colab では `/content/assets/apollo/` に展開する。

[受け渡し](https://drive.google.com/drive/folders/1QwgO4eC8scMuy2W-7K_Vi0v8d6uuo5Yt) の FBX 21点と JPEG 103点（計482,783,222 bytes）を保持。[原本一覧](s05-tripo/sources.tsv) にパス・ID・容量・画素数・SHA-256、[変換一覧](s05-tripo/models.json) に Blender 座標での境界・寸法・原点・回転・面数・UV層・カスタム法線・材質・画像接続と GLB の容量・SHA-256 を記録した。
[モデル比較ボード](https://drive.google.com/file/d/1AISyujf-EN-LPLdNNcN_mnE3tn0E3yO5/view) は各素材を斜め前後から撮影。旧版の男女・ベルも比較用に収録。

Blender 5.0.1 の FBX インポート後、外部画像の解決を確認し、glTF 2.0 GLB に出力。色・法線・金属度と粗さの合成画像を内蔵し、全メッシュの NORMAL と TEXCOORD_0 を検査した。寸法は正規化単位。正本は [Drive](https://drive.google.com/drive/folders/12Mm3NQE0_ubIbOD3INj_l_15t8KwwpC7) と tools/previs_onecut/assets/tripo_blender/ の s05_*.glb。既存66件を維持。追加男女は単一メッシュの立像。rocket_engines_f1 は下端の頂点を投影して5開口を確認した一体型で、配置は1個とする。

Drive 正本の新規21件を再取得して SHA-256 一致。既存分を含む87件で shasum -a 256 -c docs/opening-previs/tripo_blender.sha256 に成功。Drive の相対パス版台帳と確認ボードも読み戻し一致。この旧試写の時点では未承認。現行 Step A の構図承認は [r100 検証](v4-qa/s05_step_a/review.md) を参照。

### Scene 5 Step A 追加素材（Tripo Max 8K FBX & 衛星地球画像・2026-12-16）

|素材|パス|作者・原典URL|ライセンス・変更|SHA-256|
|---|---|---|---|---|
|サターンV本体（HD v3.5 25万ポリゴン・8K PBR・4工程レビュー済）|`tools/previs_onecut/assets/tripo_blender/s05_saturn_v_full_8k.fbx`|Tripo Max HD v3.5 (`model_id: 01a27d58-0efc-7b4d-8683-affa3df0adc1`)|自家生成・8K内蔵FBX（`fbx_preset=blender`）|`d283c9c89b630e2941b299c24e53ec10cb27bc5ec46591581326c21179fe6ae6`|
|サターンV 第1段分離（30万ポリゴン・8K PBR）|`tools/previs_onecut/assets/tripo_blender/s05_saturn_v_stage1_spent_8k.fbx`|Tripo Max HD v3.5 (`model_id: 01a27bd6-0629-7ee7-b118-2c4246cd9916`)|自家生成・8K内蔵FBX（`fbx_preset=blender`）|`bfbd9fb0568061851c6d38b4b78b8be3eddedd06919a23a2474714145bc8dbb8`|
|ケープカナベラル衛星写真（2176×3416）|`tools/previs_onecut/assets/s05_earth_sat/cape_canaveral_sat.jpg`|NASA/GSFC/METI/ERSDAC/JAROS & U.S./Japan ASTER Science Team (`https://commons.wikimedia.org/wiki/File:John_F._Kennedy_Space_Center.jpg`)|Public Domain（無改変）|`6251e6c570563e83d63cb8fc415b2e77847317a64e2082ef7845a94de0e0bbfd`|
|地球 8K 地表マップ（8192×4096）|`tools/previs_onecut/assets/s05_earth_sat/earth_day_8k.jpg`|Solar System Scope / NASA Blue Marble (`https://commons.wikimedia.org/wiki/File:Solarsystemscope_texture_8k_earth_daymap.jpg`)|CC BY 4.0（無改変）|`88ab060b6e7d241cfc590c69f528fab2b3247b738d40124cb590999a6fe44abc`|
|地球 8K 雲マップ（8192×4096）|`tools/previs_onecut/assets/s05_earth_sat/earth_clouds_8k.jpg`|Solar System Scope / NASA (`https://commons.wikimedia.org/wiki/File:Solarsystemscope_texture_8k_earth_clouds.jpg`)|CC BY 4.0（無改変）|`c792eca228989d36ebb45d3ea6ff1198be5e21a25d70d2fbcb2124ffd14ba7f5`|
|発射場 瓦礫・砂利バンク（30万ポリゴン・8K PBR・4工程レビュー済）|`tools/previs_onecut/assets/tripo_blender/s05_pad_rubble_gravel_8k.fbx`|Tripo Max HD v3.5|自家生成・8K内蔵FBX（`fbx_preset=blender`）|`fd237cdbc62d3dfd61c78e30567582a94d087703c9b13ebc2e5e2311eb6b4b13`|
|発射場 ケーブル付きコンクリート障壁（30万ポリゴン・8K PBR・4工程レビュー済）|`tools/previs_onecut/assets/tripo_blender/s05_pad_barrier_cables_8k.fbx`|Tripo Max HD v3.5|自家生成・8K内蔵FBX（`fbx_preset=blender`）|`cbfd19c2feeac308a874109e389ce3f3d39de2a4d30accb052a3e7582b6821a6`|
|発射場 極低温配管・タンクスキッド（30万ポリゴン・8K PBR・4工程レビュー済）|`tools/previs_onecut/assets/tripo_blender/s05_pad_equipment_pipes_8k.fbx`|Tripo Max HD v3.5|自家生成・8K内蔵FBX（`fbx_preset=blender`）|`0b43b3d03a1400083a036803a3cdea213f6039190d9673cb9a4afc176728f668`|
|発射場 コンクリートエプロン 4K PBR アルベド|`tools/previs_onecut/assets/s05_earth_sat/launchpad_concrete_apron_4k.jpg`|Nano Banana (`image-generator`)|自家生成（シームレス4K）|`0de9fecbf9af42a5c70959b66d713859deeee473a354383a0facfb27aa20897e`|
|発射場 砂利路肩 4K PBR アルベド|`tools/previs_onecut/assets/s05_earth_sat/launchpad_gravel_shoulder_4k.jpg`|Nano Banana (`image-generator`)|自家生成（シームレス4K）|`fb2e80291a29b818af6380000f3142705573448f61641cb4cfc663a93aa17911`|
