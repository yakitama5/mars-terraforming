---
name: sfx-pipeline
description: 効果音（SE）を Freesound の CC0 素材から調達、ElevenLabs または Apple Silicon の Stable Audio Open で生成し、Blender のイベント JSON に合わせて無音動画へ合成する。音源キャッシュの欠損やライセンス確認にも使う。
---

# 効果音の調達と合成

Python 3.9 以上と ffmpeg を使う。ffmpeg が PATH にない場合は環境変数 `FFMPEG` に実行ファイルの絶対パスを設定する。以下はリポジトリ直下からの実行例。作業用ディレクトリにイベント JSON と動画を置く。

```sh
skill=.agents/skills/sfx-pipeline
cli="$skill/scripts/sfx_cli.py"
cp "$skill/references/audio_cues_example.json" ./audio_cues.json
```

## 素材を登録する

イベントの cue_id ごとに調達方法を選ぶ。キーは使用するサービスのものだけをシェルに設定し、ファイルやログに残さない。外部生成にはプロンプト送信とクレジット消費が伴うため、依頼の範囲内で使う。

- [Freesound API v2](https://freesound.org/docs/api/resources_apiv2.html) では検索結果から ID を選ぶ。下記の 12345 は置換する。検索フィルタと応答のライセンスを確認し、詳細でも CC0 が確認できた場合のみ高音質 MP3 プレビューを取得する。元音源の品質が必要な場合はこの制約を伝える。
- [ElevenLabs](https://elevenlabs.io/docs/api-reference/sound-generation/convert) は生成時の有料契約を確認できた場合だけ `export ELEVENLABS_PLAN=paid` を設定する。それ以外は商用利用要確認として記録する。

```sh
export FREESOUND_API_KEY='取得したキー'
python3 "$cli" freesound-search 'desert wind'
python3 "$cli" freesound-fetch --sound-id 12345 --cue-id wind

export ELEVENLABS_API_KEY='取得したキー'
python3 "$cli" generate-elevenlabs --cue-id impact --seconds 1 --prompt 'single metallic impact, dry'
```

ローカル生成を選ぶ場合は Apple Silicon の MPS と専用の Python 環境を使う。[モデルページ](https://huggingface.co/stabilityai/stable-audio-open-1.0) で利用条件とアクセス権を確認し、初回ダウンロードには必要に応じて読み取り用の `HF_TOKEN` を設定する。

```sh
python3 -m pip install torch diffusers transformers accelerate sentencepiece protobuf
python3 "$cli" generate-local --cue-id impact --seconds 2 --prompt 'single metallic impact, dry'
```

## 監査して映像に合わせる

```sh
python3 "$cli" audit
python3 "$cli" mix audio_cues.json
```

[イベント例](references/audio_cues_example.json) の video_path と output_path は JSON 所在地基準。出力には未使用の MP4 パスを指定する。映像はコピーし、音声は新しい AAC トラックのみを収録する。

- frame は先頭を 1 として `(frame - 1) / fps` 秒で開始する。開始フレームが異なる場合は動画先頭からの start_sec を指定する。両方の指定は不可。
- duration_sec は既定で素材長。loop が true の場合は指定長まで反復する。短い単発音は素材末尾で終わる。fade_in と fade_out は秒、volume_db は dB、pan は左 −1 から右 1。lowpass_hz と highpass_hz は省略可能。合成後は開始位置、反復境界、フェードと動画末尾を確認する。
- 保存先は実行場所の ./sfx_cache。変更する場合は各コマンドで同じ `--cache-dir PATH` を使う。台帳 sfx_manifest.json は cue_id をキーとし、音声は cache_key.wav（48 kHz、ステレオ、16 bit PCM）。同じ生成条件や素材 ID は共有する。同じ台帳への書き込みは順に行う。`--force` は同じキャッシュを参照する全 ID の音声と記録を更新する。
- audit の空配列は指摘なし。missing、sha256_mismatch、invalid_license は合成前に解消する。review_license は有料契約を含む非 CC0 素材の一覧。null は未確認を表す。公開前に生成時の契約、商用利用、帰属表示の条件を確認し、未確認事項を報告する。
