# Dear Mars v6　効果音

[試聴用 AAC](../../assets/v6_retake_assets/sound/preview.m4a) ／ [PCM](../../assets/v6_retake_assets/sound/master.wav) ／ [効果音と出典](cues.md) ／ [キュー](audio_cues_v6.json) ／ [検査結果](../../assets/v6_retake_assets/sound/audio.json)

全7章、30 fps、120秒。F は各章内、G は全編での1始まり。音声は 48 kHz ステレオ。各効果音の開始は (G−1)×1600 サンプル。[v5 D02](../../retake_v5/audio/README.md) の Freesound CC0 原音と加工キャッシュを使用。音楽・外部生成なし。ライセンスは保存済みの取得時情報・ハッシュを照合し、外部サイトへの再照会はしていない。

## 変更した音

- Scene 2 の F397・437・470・498・522・541 に低域の踏圧、土と草が潰れる音を重ねた。低域は草地に重量物が落ちる実録を減速。遠くでは草の高域を抑え、接近するにつれ開き、最後に砂利を押し出す音を重ねる。F541 の旧2音は外した。F546以降は後脚や走者の接地を継承。
- Scene 5 は F144 の第一点火を5拍の基準に維持。地響き、散水、外周エンジンと圧縮された蒸気を順に強める。F288 推力確立、F336 レンジゼロ、F345 ホールド解除・初動、F355 アンビリカル離脱。近接噴射の短い破裂を切り出し、音程の変化が規則的に繰り返されないように重ねた。塔を通過する頃に水流由来の広帯域成分を強める。
- 煙幕 F703〜747 は45コマ。1サンプルずつカットオフを20,500 Hzから55 Hzまで下げる一次ローパス2段と、余弦の3乗の振幅包絡を併用。最後の10コマからマスク内の吸気へ重ね、G2681 で服内音だけにする。Scene 7 は G3041 開始。

## 再生成

リポジトリ内の既存 Python 環境、NumPy、ffmpeg、ffprobe、v5音源キャッシュを使用。このディレクトリから次のいずれかを実行。試聴と合成で共通の PCM・台帳・検査記録を更新する。動画出力には未使用のパスを指定する。

```sh
bash ../../retake_v5/py.sh studio.py
bash ../../retake_v5/py.sh studio.py --video /path/to/silent.mp4 --output /path/to/with_sfx.mp4
python3 ../../../../.agents/skills/sfx-pipeline/scripts/sfx_cli.py audit --cache-dir ../../assets/v6_retake_assets/sound/sfx_cache
```

[合成](studio.py) は sfx-pipeline のフィルターを各音に適用し、浮動小数点で加算。動画指定時は映像をコピーし音声だけを AAC 320 kbps にする。[検査](check.py) は AAC を復号して4倍補間ピーク、クリップ、EBU R128、各足音の瞬間ピークと前後4コマの実効値、煙幕の5コマごとの帯域、各音の開始位置における PCM との正規化相互相関を記録する。動画指定時は全映像パケットの SHA-256、PTS、DTS、継続時間、サイズも照合する。

[配置とフィルター](../../assets/v6_retake_assets/sound/placements.json) ／ [原音と利用条件](../../assets/v6_retake_assets/sound/rights.json) ／ [監査](../../assets/v6_retake_assets/sound/audit.json) ／ [章時計](../../assets/v6_retake_assets/sound/clock.json)

## 2026-12-26　映像確定前の試聴

[草原の抜粋](../../assets/v6_retake_assets/sound/steps.wav) ／ [点火から月面の抜粋](../../assets/v6_retake_assets/sound/launch.wav)

- 206件の配置、23原音、加工音138件。CLI 監査は空配列。AAC 5,760,000サンプル、余白・クリップ0、4倍補間ピーク−2.201 dBFS、−20.528 LUFS。重複を除く開始・切替等146地点で前方10コマの正規化相互相関による遅延は全て0サンプル。
- 接地直後4コマの実効値は−28.79、−26.90、−25.95、−23.07、−20.17、−15.81 dBFS。全て該当コマでピーク。F541の主成分37.5 Hz、ピーク位置23.46 ms。
- 第一点火と初動の前後を含めて試聴。初回に聞こえた規則的な噴射音の反復を解消。振幅最大はG2631、400 msの音量最大はG2637終端。G2636からG2651の5コマ窓で2〜16 kHzが29.86 dB下がり、20〜80 Hzの低下は7.41 dB。月面F6〜85は−56.75 dBFS。
- 試聴は主要部分のみ。TPS追走の再調整、採用画との同期、映像無再圧縮の本合成とパケット照合、実機・劇場での試聴、独立審査は未実施。

## 2026-12-26　試聴2回目　排気の金属音と音のつなぎ

[初稿 AAC](../../assets/v6_retake_assets/sound/compare/before/preview.m4a) ／ [初稿 PCM](../../assets/v6_retake_assets/sound/compare/before/master.wav) ／ [修正版 AAC](../../assets/v6_retake_assets/sound/preview.m4a) ／ 81〜90秒の同一ゲイン抜粋 [前](../../assets/v6_retake_assets/sound/compare/before.wav)・[後](../../assets/v6_retake_assets/sound/compare/after.wav) ／ [同一目盛のスペクトログラム](../../assets/v6_retake_assets/sound/compare/spectrum.png) ／ [相関](../../assets/v6_retake_assets/sound/compare/correlation.json)

初稿の82〜88秒を再生し、ジェットと左右の破裂音も単独で聴いた。ジェット原音の31秒から0.68倍速で使用した区間に、金属的な高音が繰り返し入っていた。離床の層を滝の連続した水流の別区間（12秒から0.57倍速）に差し替えた。両側の小型ロケット実録は切片を38〜133 msから8〜29 msに縮め、別々の乱数系列で切り出しと重なりを変えた。聴き直すと、初稿のうねりを伴う反復が目立たず、煙幕直前まで排気の細かい破裂が続く。

- 82〜88秒の復号モノラル実効値は−13.15 → −13.06 dBFS。1.3〜4 kHz における旧ジェット層との相関は0.545 → −0.007。70 ms平均した同帯域の音量から約1秒の移動平均を差し引くと変動の標準偏差が0.77 → 0.46 dB、250〜2,000 msの自己相関最大は0.258（540 ms）→ 0.153（550 ms）。完全な周期反復を示す値ではない。500〜6,500 Hz の最大ビンと中央値の差の95百分位は17.31 → 18.41 dBで、全周波数の突出が減ったとは言えない。
- 修正版全編は−20.512 LUFS、4倍補間ピーク−1.96 dBFS、振幅最大G2634、400 msの最大G2637終端。G2636からG2651で高域30.66 dBと低域7.06 dBの低下。206件、146地点で遅延0、クリップ0、CLI監査指摘0。映像同期と本合成は未実施。

### v5 音響の検出5点

[元の指摘](../../assets/v6_retake_assets/baseline/qc/qc.md) と [再測定](../../assets/v6_retake_assets/sound/compare/qc.json)。各区間をv5・v6で聴き、月面は484コマずらして比較した。数値は復号モノラルによる独自の固定窓測定。検出器の再実行はしていない。

|項目|v5 → v6の時刻（秒）|確認と対応|
|---|---|---|
|Q011|62.67 → 同時刻|起立の音を固定後まで0.39秒延ばす。前後150 ms中の30 ms窓の最小実効値−60.21 → −36.72 dBFS。|
|Q012|66.49 → 同時刻|射場の空調を散水へ0.64秒延ばして重ねる。最小実効値−47.59 → −36.17 dBFS。|
|Q014|73.20 → 89.333|旧遮断を45コマのLPFと吸気の重なりに変更。境界前後各100 msの差63.38 → 0.69 dB。|
|Q016|75.70 → 91.833|服内吸気の立ち上がり。旗の振動はその0.6秒後。連続録音中の自然な呼吸なので維持。|
|Q018|80.23 → 96.363|胸元の通信ビープとノイズ。操作を聞き取る意図があり維持。|

比較の再生成は `bash ../../retake_v5/py.sh compare.py`。初稿固有の加工音、台帳、コードは sound/compare/before、共通キャッシュは sound/sfx_cache に保存。

## 2026-12-27　IFX2　遠い三歩の聞き比べ

[直前版の保存と照合](../../assets/v6_retake_assets/sound/trials/monitor01/sha256.json) ／ [PCMとAACの測定差](../../assets/v6_retake_assets/sound/trials/monitor02/delta.json) ／ [v5との比較](../../assets/v6_retake_assets/sound/trials/monitor02/monitor.json)

**試聴2回目にこの変更を加えた版の採用を提案。** 最初の3歩だけ、土の中域に異なる落下音を使い、遠くから順に草の高域を開いた。試作では3歩目の草が遅れて二度鳴るように聞こえたので、頭に破砕音のある区間へ変更。接地時刻、風と低い地響きは維持した。

24〜32秒のAAC復号抜粋。音量補正なし。各値は順にF397・437・470の前後4コマの実効値差（dB）。

|再生|直前版|変更版|
|---|---|---|
|全帯域|[3.5、6.7、9.8](../../assets/v6_retake_assets/sound/trials/monitor02/before_0.wav)|[4.2、7.3、10.2](../../assets/v6_retake_assets/sound/trials/monitor02/after_0.wav)|
|115 Hz 近似|[−0.4、0.5、0.6](../../assets/v6_retake_assets/sound/trials/monitor02/before_115.wav)|[1.5、2.0、2.7](../../assets/v6_retake_assets/sound/trials/monitor02/after_115.wav)|
|180 Hz 近似|[−0.2、0.1、0.2](../../assets/v6_retake_assets/sound/trials/monitor02/before_180.wav)|[1.4、2.0、2.5](../../assets/v6_retake_assets/sound/trials/monitor02/after_180.wav)|

3条件の変更前後を試聴。小型再生の近似でも風の中に3拍が残る。1歩目はかすかで、3歩目には草の擦れが明瞭になる。全帯域の直後4コマは−28.0、−26.4、−25.5、−23.1、−20.2、−15.8 dBFSと増加。近似では風の変動があり、直後の絶対値は毎歩増えるとは限らない。実機試聴と映像同期は未実施。

PCMは1歩目より前と4歩目から終端まで全サンプル一致。復号AACも4歩目以降一致。1歩目前はAACで微差（差分実効値−99.49 dBFS）。全編−20.51 LUFS、4倍補間ピーク−1.96 dBFS、クリップ0。全6歩のピークは指定コマ内、146地点のAAC遅延0、CLI監査指摘0。実映像の合成なし。

## 2026-12-27　IFX2差し戻し後の試聴　monitor03

[審査対象の保存と照合](../../assets/v6_retake_assets/sound/trials/monitor02/sha256.json) ／ [3・4歩目を変更前、後の順で比較](../../assets/v6_retake_assets/sound/trials/monitor03/pair_115.wav) ／ [測定差](../../assets/v6_retake_assets/sound/trials/monitor03/delta.json) ／ [帯域と相関](../../assets/v6_retake_assets/sound/trials/monitor03/bands.json)

前節の提案は[独立審査](../reviews/IFX2.md)で差し戻し。再試聴には **monitor03** を提案する。206件中G830（F470）「潰れる草」だけを変更。7区間を測定し、うち4案を比較試聴。録音の5.72秒から0.58倍速、190〜740 Hz、0.19秒に短縮。4歩目は同じ録音の0.988秒から0.60倍速、0.42秒を維持。

- 全帯域 [変更前](../../assets/v6_retake_assets/sound/trials/monitor03/before_0.wav)・[後](../../assets/v6_retake_assets/sound/trials/monitor03/after_0.wav)、115 Hz近似 [変更前](../../assets/v6_retake_assets/sound/trials/monitor03/before_115.wav)・[後](../../assets/v6_retake_assets/sound/trials/monitor03/after_115.wav)、180 Hz近似 [変更前](../../assets/v6_retake_assets/sound/trials/monitor03/before_180.wav)・[後](../../assets/v6_retake_assets/sound/trials/monitor03/after_180.wav)。各抜粋は24〜32秒。25〜31秒を等速で比較した。3歩目は短く鈍い破砕、4歩目は手前で空気の抜ける擦れとして聞き分けられた。
- 3歩目の前後4コマ差は115 Hz近似で＋2.7 dB、180 Hzで＋2.4 dB。全帯域の直後4コマは順に−28.0、−26.4、−25.5、−23.1、−20.2、−15.8 dBFS。115 Hz近似の接地後150 msをFFTで1.2〜4 kHzに絞り、先頭100 msで測定。3歩目の帯域実効値は−39.13 → −41.17 dBFS。4歩目との正規化相互相関の最大値（±10 ms）は等速0.224 → 0.145、速度差補正後0.503 → 0.177。制作側での再測定。
- PCMは27.633秒から旧素材の0.42秒間以外で全標本一致。再圧縮AACの復号差は27.605〜36.075秒内、旧素材終了以降から終端の差分実効値は−75.75 dBFS。点火以降は完全一致。全6歩のピークは指定コマ内、146地点の同期ずれ0、クリップ0、4倍補間ピーク−1.96 dBFS、CLI監査指摘0。実機、映像同期、本合成、独立再審査は未実施。

### 配置と音源の二重確認

[実際の配置の照合](coverage_check.py)では同じ音を何度使ったかも含めて、206件の予定と開始サンプルが一致することを検査する。開始時刻は133種類で、同じ時刻に複数の音を重ねている。原盤23件、加工音138件の全WAVと台帳のSHA-256、各音から元の素材への参照、投稿者・URL・CC0の記載も照合する。ライセンス監査は sfx_cli.py audit の結果と分けて保存する。

```sh
bash retake_v6/py.sh retake_v6/audio/coverage_check.py production
```

### 煙から月面への帯域ごとの移り変わり

[復号後の帯域](fade_audit.py) では、第5章F703の頭、通しG2636、4,216,000番目の標本（0始まり）から2.0秒を測る。1.5秒のフェードと、その後0.5秒に当たる。窓は125msの周期Hann、左右のパワーを平均し、周波数ごとに窓のエネルギーで校正。20〜100、100〜500、500〜2,500、2,500〜10,000、10,000〜24,000Hzと全帯域。無音下限は−180dBFS。実効値なので、フィルタの遮断周波数やフェード係数とは別の量。

[試写用AACとPCMの測定値](../../assets/v6_retake_assets/master_tests/smoke_fade.json)。AACの最初の窓と1秒後の窓で2.5〜10kHzは−23.3→−103.7dBFS、20〜100Hzは−24.6→−40.8dBFS。最後の窓では低域が−88.9dBFSまで下がる。全帯域は呼吸が入るので最後まで単調に下がる必要はない。

```sh
bash retake_v6/py.sh retake_v6/audio/bands.py
bash retake_v6/py.sh retake_v6/audio/fade_audit.py
# Gate Dの通しMP4を復号する時だけ末尾に審査番号を渡す
bash retake_v6/py.sh retake_v6/audio/fade_audit.py 01
```
