# 監督再試写　115.2秒の効果音

[V4〜V6 の保管先と閲覧手順](../../../../docs/opening-previs/render-inputs.md#v4v6-の試写版の復元)

[PCM](../../assets/v6_retake_assets/rescore/master.wav) ／ [試聴AAC](../../assets/v6_retake_assets/rescore/preview.m4a) ／ [キューと原音](cues.md) ／ [配置](audio_cues_v6.json) ／ [監査](../../assets/v6_retake_assets/rescore/audit.json)

2026-12-29（日本時間）。映像と合成した完成音声（V6 `Dear_Mars_720p30_mb_v6_sfx.mp4`）。[D01の独立審査](../reviews/D01.md) と [E01の通し判定](../reviews/E01.md) は合格。旧120秒版の試聴結果と撮影素材は変更していない。音楽・外部生成なし。

## どこを聴くか

- [24〜32秒](../../assets/v6_retake_assets/rescore/approach.wav)。草原の6歩を維持。115 Hz近似の直前・直後4コマの実効値差は順に1.5、2.0、2.7、3.4、4.2、10.4 dB。[再生条件別の測定](../../assets/v6_retake_assets/rescore/monitor.json)
- [61〜75秒](../../assets/v6_retake_assets/rescore/ignition.wav)。第一点火から逆算した5拍を起立中のG1858から1秒間隔で入れた。旧準備信号に重ねていた金属音3件は外した。F51散水、F75中央点火、F81とF87で対角2組。遠く低い排気から左右の破裂音を開き、F144で推力確立。左右への振り分けは聴感上の演出。[時刻と前後5コマの測定](../../assets/v6_retake_assets/rescore/motion.json)
- [71〜87秒](../../assets/v6_retake_assets/rescore/ascent.wav)。F192のレンジゼロからF201のホールド解除、F211のアンビリカル離脱を通り、噴流の層と高い反射音を加える。F508から広い帯域の噴流を強める。最大振幅はG2490、400 ms最大はG2493終端。
- [81〜93秒](../../assets/v6_retake_assets/rescore/vacuum.wav)。G2492〜2536、F559〜603は連続可変ローパス2段で高域から落とす。125 ms窓の最初と1秒後で、2.5〜10 kHzは−23.3 → −103.7、20〜100 Hzは−24.6 → −40.8 dBFS。G2537から服内の呼吸と維持装置の気流が残る。[帯域別測定](../../assets/v6_retake_assets/rescore/smoke_fade.json)

## 映像に合わせた音と出典

[監督時計](../../assets/v6_retake_assets/director/times.json) と [音声時計](../../assets/v6_retake_assets/rescore/clock.json)。30 fps、3,456枚、48 kHzステレオ、5,529,600サンプル。GとFは1始まり、開始サンプルは (G−1)×1600。監督時計の章長と主要イベント、cut.pyとtrackclock.pyのSHAを照合した。[原盤と権利](../../assets/v6_retake_assets/rescore/rights.json) は保存済みのFreesound CC0原音23件。外部サイトへの再照会はしていない。加工音135件を含む158件をハッシュとCLIで検査。[203キュー・130開始位置の照合](../../assets/v6_retake_assets/rescore/coverage.json) ／ [開始サンプルと実フィルター](../../assets/v6_retake_assets/rescore/placements.json)。

[復号検査](../../assets/v6_retake_assets/rescore/audio.json) はAACとPCMの143地点で遅延0、復号余白0、クリップ0、4倍補間ピーク−1.987 dBFS、−20.769 LUFS。G1〜1857とG2537以降は旧monitor03の対応区間とPCM全標本一致。監督修正後のミックスとMP4で復号後の全標本が一致。

[合成](../director/dub.py)は両ストリームをコピー。映像3,456パケット、音声5,401パケットのハッシュとPTS・DTS・継続時間を[合成の前後で照合](../../assets/v6_retake_assets/D/01/packet_check.json)。不一致0。両ストリームの再生開始時刻は0。音声の先頭1パケットはエンコーダーの準備用でPTSが−1,024標本、復号時に除かれる。完成版の[再監査](../../assets/v6_retake_assets/D/01/audit.json)で指摘0件。

[モノラルへの合算](mono_check.py)は48kHzの復号波形から左右の平均電力と合算後の電力を比較した。各衝撃の3コマ前から12コマ間と、点火・離床・上昇・煙幕の[計10区間](../../assets/v6_retake_assets/D/01/mono.json)における20Hz以上110Hz未満の低下は最大0.162dB。6歩目は約0.00035dB、離床は約0.00020dB。[nanolizeの検出結果と確認](../reviews/final-qc.md)は月面の通信音も含む。

[WebKitの再生試験](../../assets/v6_retake_assets/master_tests/webkit/D01/tested.json)は消音で3,456コマの提示と終端を確認。聴音は別に完成MP4を復号し、区間を重ねて全尺を聴いた。音響測定は48kHzステレオ、主担当の試聴は24kHzモノラル。室内スピーカーの周波数応答、iOS実機や映画館の音量は未検証。

## 再生成

tools/previs_onecut から実行。既存のPython環境・NumPy・ffmpegとffprobe、旧版のaudio処理、monitor03の台帳・キュー・PCM、sound/sfx_cache、v5原音台帳が必要。再生成はrescore内の試聴物と台帳を更新する。検査のみでも測定記録と抜粋は更新される。

```sh
bash retake_v6/py.sh retake_v6/rescore/mix.py
bash retake_v6/py.sh retake_v6/rescore/mix.py --verify
python3 -B ../../.agents/skills/sfx-pipeline/scripts/sfx_cli.py audit --cache-dir assets/v6_retake_assets/rescore/sfx_cache
(cd assets/v6_retake_assets/rescore && shasum -a 256 -c first_run.sha256)
```

制作環境で再生成し、初回のPCMとAACのSHA-256一致を確認。
