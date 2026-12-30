# Dear Mars　通し映像 V8

[試写室](../assets/v8_retake_assets/master/index.html) ／ [試写と復元](../../../docs/opening-previs/render-inputs.md#v8-試写版の復元) ／ [7章の時刻](../../../docs/opening-previs/scenes/README.md) ／ [検品記録](review/README.md) ／ [Issue #74](https://github.com/yakitama5/mars-terraforming/issues/74)

7章、1280 × 720、30 fps、1分46秒04コマ。試写室では本編に加えて「左右比較」「V7」「軽量版」を選べる。比較は左が V7、右と音声が V8。V7 単独では元の速度と音声に戻る。制作側の完了と監督の最終採否は分けて記録する。

## 同じ動作を編集の基準にする

[clock8.py](clock8.py) が新しい上映時計。G は全編、F は各章の先頭を1とする。[編集台帳](finish/cut.py) の `source` は現像したPNG、`peer` はV7で同じ動作に当たるコマ。比較映像、試写室の頭出し、検査はこの `peer` を使う。旧素材を引くための補助番号 `v7` は遮蔽区間で補間しており、比較には使わない。旧セットの撮影票にある `G` や `global_time_s` もセット当時の値で、V8 の上映位置とは異なる。

| 章 | テイク・処理 | 区間とつなぎ |
| --- | --- | --- |
| 1 | Quartz01 / outbound | F61〜213 を再撮影。火星の光路は第2章冒頭と連続して処理 |
| 2・3 | [草原、月の出、海岸](landscape/README.md) | G361〜1384 の1,024コマ。草原の土煙と指の露光、薄雲、月光を距離と時間で分ける |
| 4 | [書斎と起立](workshop/README.md) | G1385〜1933 の549コマ。窓の外は G1435 まで海側の現像を継ぐ |
| 5 | [Inshore02、Strike02、Rise01、Break06](pad/README.md) | G1934〜2264。放水と氷片の原板を継ぎ、斜め下からの上昇を30コマ追加。蒸気は第6章まで連続 |
| 6 | Regolith01 | G2265 から。F1〜5 は煙のみ。F6〜343 を撮り、F344 で既存の軌道へ戻る |
| 7 | Signal01、Quartz01 / orbital、aurora30D | F73〜184 は機内。F185〜270 と F271〜419 は船外。F420 から既存の終幕へつなぐ |

これ以外のカット、タイトル、元の演技が必要なつなぎには [V7](../retake_v7/README.md) の原画・撮影データを使う。V7 の試写版を変更せず、上映用の原画と音は `assets/v8_retake_assets/` に作る。最終映像には新旧の見出しやタイムコードを焼き込まず、比較用の映像と静止画にだけ番号を入れる。

## 探査船と火星

[撮影軌道](orbit/transit.py) は冒頭の翼が手前を通る G106 付近と、終盤の居住区から推進部が見える G2891 付近に短い横移動を加える。上から見た同じ機体でも、アンテナ、窓、手前の翼の重なりが変わる。横移動の最大は実寸換算で0.593 m と0.464 m。開口径で補間して絞りを変え、焦点をそれぞれ最大5.85 m、1.34 m 手前に置く。終盤は月面と同じ14.5倍のセットなので距離と絞りの換算を分けた。

[外板の材質](orbit/laminate.py)は翼・箔・塗膜で遮蔽の距離と強さを変える。保護ガラスには浅い角度で映る青い空間、銀箔には広い光源、白い外板の取付具には近接影を残す。[火星](finish/space.py)は実球の投影と画面上の角距離から縁と正面の差を求めた。地形の起伏は赤土の部分に限り、題字と発光する線の白を保つ。

[機内](orbit/signal8.py) は目の前の計器と奥のバイザーに同じ光が映るようにした。G2740 のスイッチ、G2792 の計器切替に合わせてパネルと反射光の強さを変える。窓の金枠を通過するときに開口を戻し、船外の同じ光軸へつなぐ。

## 旗と飛行士

[月面のレール](lunar/eva8.py) は写幅を保ちながら実寸で6.25 mm 移動する。V7 は3.5 mm。F87.5 で止まり、F94 の露光中に竿の先端が砂に触れる。圧入の瞬間は露光の中心に重みを置き、引くときに粒と足の影が入る順を保つ。[砂と装備](lunar/glint.py) の近接影は岩、旗、宇宙服で別の距離から求める。月面に共通のぼけや霞は加えない。

胸の送話ボタンに手が来る F212 の前後は手袋とヘルメットを画に残す。送話後はヘルメットの向きが最大3.2コマ先に動き、胸が追いつく。腕と手の接触を計算する時刻は保った。[位置の検査](review/flight.py) では F179〜344 の露光の始め・中央・終わりでヘルメット、地球、旗、両手を投影する。刺繍は最終MP4を復号して評価する。

## 撮影と現像

作業場所は `tools/previs_onecut`。制作機の Blender 5.3.1、Metal、Apple clang++、Python 3.14、NumPy、OpenCV、Pillow、ffmpeg と ffprobe 9.0.2 を使う。GPU は [V6 の排他](../retake_v6/serial.py)を共有する。作業を始める前に[各章の素材](../../../docs/opening-previs/render-inputs.md#撮影素材の準備と検査)、V4〜7 のリグ、原画と撮影票、V6 の効果音キャッシュ、V7 の原音、V7 RunA の復号画を用意する。ZIP から本編だけ再出力する場合は別途の[復元手順](../../../docs/opening-previs/render-inputs.md#v8-試写版の復元)でよい。

```sh
bash retake_v6/py.sh retake_v8/clock8.py
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v8/orbit/transit.py Quartz01 both all
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v8/lunar/eva8.py Regolith01 6..343
bash retake_v6/py.sh retake_v6/serial.py bash retake_v6/py.sh retake_v8/orbit/signal8.py Signal01 all
```

[草原と月の出](landscape/README.md#再現)、[工房](workshop/README.md#復元)、[発射](pad/README.md#撮影の再現)と[ミックス](sound/README.md#再現)の工程も揃えてから現像する。試し撮りは宇宙船の `both all` を `both picks` に、ほかの撮影の最終引数を `picks` に変える。新しい編集を試すときは版名を分け、採用版と同じ名前を使わない。

```sh
bash retake_v6/py.sh retake_v8/finish/cut.py RunE all
bash retake_v6/py.sh retake_v8/finish/cut.py RunE all --verify
bash retake_v6/py.sh retake_v8/room/media.py RunE main light pair clips
bash retake_v6/py.sh retake_v8/sound/meter.py assets/v8_retake_assets/prints/RunE/Dear_Mars_720p30_mb_v8_sfx.mp4
```

[全編の復号、比較表、試写室の検査](review/README.md#再検査)へ進む。監督試写用の本編、軽量版、比較版は同じ AAC のビット列。短い抜粋は映像コマに対応する音の開始・終了標本で切り、AAC を再符号化する。
