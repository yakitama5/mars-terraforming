#!/usr/bin/env python3
"""効果音の調達・生成、ライセンス監査、映像への合成。"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
import wave

FS = "https://freesound.org/apiv2/"
EL = "https://api.elevenlabs.io/v1/sound-generation"
MODEL = "stabilityai/stable-audio-open-1.0"
RATE = 48000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def secret(name):
    value = os.getenv(name)
    require(value, f"{name} を設定してください")
    return value


def ffmpeg(*args):
    subprocess.run([os.getenv("FFMPEG") or "ffmpeg", "-nostdin", "-v", "error",
                    "-n", *args], check=True)


def request(url, headers=None, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers or {})
    with urllib.request.urlopen(req, timeout=180) as response:
        return response.read()


def cc0(value):
    return isinstance(value, str) and re.fullmatch(
        r"Creative Commons 0|CC0|https?://creativecommons\.org/publicdomain/zero/1\.0/?",
        value.strip(), re.I) is not None


def freesound(path, **params):
    url = FS + path + "?" + urllib.parse.urlencode(params)
    return json.loads(request(url, {"Authorization": "Token " + secret("FREESOUND_API_KEY")}))


def check_license(sound):
    require(cc0(sound.get("license")), f"CC0 未確認のため拒否: {sound.get('id')}")


def search(query, sound_id=None):
    filters = 'license:"Creative Commons 0"'
    if sound_id is not None:
        filters += f" id:{sound_id}"
    results = freesound("search/", query=query, filter=filters,
                        fields="id,name,url,license,duration")["results"]
    for sound in results:
        check_license(sound)
    return results


def fetch(sound_id, target):
    require(any(s["id"] == sound_id for s in search("", sound_id)),
            "指定 ID は CC0 検索に該当しません")
    sound = freesound(f"sounds/{sound_id}/", fields="id,url,license,previews")
    check_license(sound)
    require(sound["id"] == sound_id, "ID 不一致")
    preview = sound["previews"]["preview-hq-mp3"]
    parsed = urllib.parse.urlsplit(preview)
    require(parsed.scheme == "https" and parsed.hostname in
            ("cdn.freesound.org", "freesound.org"), "プレビュー URL 不正")
    target.write_bytes(request(preview))
    return sound["url"], sound["license"], True, False


def local(prompt, seconds, target):
    dependencies = ("torch", "diffusers", "transformers", "accelerate", "sentencepiece", "google.protobuf")
    def installed(name):
        try:
            return importlib.util.find_spec(name) is not None
        except ModuleNotFoundError:
            return False

    if not all(map(installed, dependencies)):
        raise ValueError("ローカル生成の依存を導入してください: python3 -m pip install "
                         "torch diffusers transformers accelerate sentencepiece protobuf")
    import torch
    from diffusers import StableAudioPipeline

    require(torch.backends.mps.is_available(), "Apple Silicon の MPS が必要です")
    pipe = StableAudioPipeline.from_pretrained(MODEL, torch_dtype=torch.float32).to("mps")
    audio = pipe(prompt=prompt, audio_end_in_s=seconds, num_inference_steps=100,
                 output_type="pt").audios[0]
    pcm = (audio.detach().cpu().clamp(-1, 1) * 32767).short().T.contiguous()
    with wave.open(str(target), "wb") as out:
        out.setparams((pcm.shape[1], 2, pipe.vae.sampling_rate, 0, "NONE", ""))
        out.writeframes(pcm.numpy().tobytes())
    return "https://huggingface.co/" + MODEL, "Stability AI Community License", None, None


def produce(args, target):
    if args.command == "freesound-fetch":
        return fetch(args.sound_id, target)
    if args.command == "generate-local":
        return local(args.prompt, args.seconds, target)
    headers = {"xi-api-key": secret("ELEVENLABS_API_KEY"), "Content-Type": "application/json"}
    target.write_bytes(request(EL, headers, {"text": args.prompt, "duration_seconds": args.seconds}))
    paid = os.getenv("ELEVENLABS_PLAN") == "paid"
    return EL, "ElevenLabs terms", True if paid else None, None


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1048576), b""):
            sha.update(chunk)
    return sha.hexdigest()


def wav_path(root, row):
    key = row["cache_key"]
    require(re.fullmatch("[0-9a-f]{64}", key), "cache_key 不正")
    return root / (key + ".wav")


def problem(root, row):
    path = wav_path(root, row)
    if not path.is_file():
        return "missing"
    if digest(path) != row["sha256"]:
        return "sha256_mismatch"
    if row["provider"] == "freesound" and not cc0(row["license"]):
        return "invalid_license"
    return None


def acquire(args, manifest, rows):
    root = manifest.parent
    if args.command == "freesound-fetch":
        require(args.sound_id > 0, "sound-id は正の整数です")
        provider, query, seconds = "freesound", f"id:{args.sound_id}", None
    else:
        provider, query, seconds = args.command[9:], args.prompt, args.seconds
        require(0 < seconds <= 47 if provider == "local" else 0.5 <= seconds <= 30,
                "生成秒数が範囲外です")
    cue = args.cue_id
    require(cue.strip() and query.strip(), "空の ID またはプロンプトです")
    spec = [provider, query, seconds, MODEL if provider == "local" else None]
    key = hashlib.sha256(json.dumps(spec).encode()).hexdigest()
    path = root / (key + ".wav")
    root.mkdir(parents=True, exist_ok=True)
    if cue in rows and not args.force:
        require(rows[cue]["cache_key"] == key, "既存 cue_id の変更には --force が必要です")
    cached = next((r for r in rows.values() if r["cache_key"] == key), None)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        work = Path(tmp)
        if path.exists() and not args.force:
            require(cached and not problem(root, cached), "キャッシュ不整合。--force で再作成してください")
            row = dict(cached, cue_id=cue)
        else:
            raw, wav = work / "source", work / "audio.wav"
            source, license_name, commercial, attribution = produce(args, raw)
            ffmpeg("-i", raw, "-vn", "-ar", str(RATE), "-ac", "2", "-c:a", "pcm_s16le", wav)
            with wave.open(str(wav), "rb") as f:
                duration = f.getnframes() / RATE
            require(duration > 0, "空の音声です")
            row = dict(cue_id=cue, cache_key=key, sha256=digest(wav), duration_sec=duration,
                       provider=provider, query_or_prompt=query, source_url=source,
                       license=license_name, commercial_ok=commercial,
                       commercial_review_required=commercial is not True,
                       attribution_required=attribution)
            for alias, old in rows.items():
                if old["cache_key"] == key:
                    rows[alias] = dict(row, cue_id=alias)
            wav.replace(path)
        rows[cue] = row
        staging = work / "manifest.json"
        staging.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
        staging.replace(manifest)
    print(path)


def audit(root, rows):
    issues = []
    for cue, row in rows.items():
        error = problem(root, row)
        if error:
            issues.append(dict(cue_id=cue, issue=error))
        if not cc0(row.get("license")):
            issues.append(dict(cue_id=cue, issue="review_license", license=row.get("license"),
                               commercial_ok=row.get("commercial_ok")))
    print(json.dumps(issues, ensure_ascii=False, indent=2))


def number(data, key, default=None):
    value = data.get(key, default)
    require(type(value) in (float, int) and math.isfinite(value), f"{key} の数値が不正です")
    return value


def filters(cue, fps, row):
    require(("frame" in cue) != ("start_sec" in cue), "frame と start_sec の一方を指定してください")
    start = ((number(cue, "frame") - 1) / fps if "frame" in cue
             else number(cue, "start_sec"))
    duration = number(cue, "duration_sec", row["duration_sec"])
    fade_in = number(cue, "fade_in", 0)
    fade_out = number(cue, "fade_out", 0)
    pan = number(cue, "pan", 0)
    gain = number(cue, "volume_db", 0)
    require(start >= 0 and duration > 0 and -1 <= pan <= 1, "時刻・長さ・パンの範囲が不正です")
    require(min(fade_in, fade_out) >= 0 and fade_in + fade_out <= duration, "フェード長が不正です")
    chain = [f"atrim=duration={duration:.9f}", "asetpts=PTS-STARTPTS"]
    for name in ("lowpass", "highpass"):
        key = name + "_hz"
        if cue.get(key) is not None:
            hz = number(cue, key)
            require(0 < hz < RATE / 2, f"{key} が範囲外です")
            chain.append(f"{name}=f={hz}")
    chain.extend([f"volume={gain}dB", f"pan=stereo|c0={min(1,1-pan)}*c0|c1={min(1,1+pan)}*c1"])
    if fade_in:
        chain.append(f"afade=t=in:d={fade_in:.9f}")
    if fade_out:
        chain.append(f"afade=t=out:st={duration-fade_out:.9f}:d={fade_out:.9f}")
    chain.append(f"adelay={round(start * RATE)}S:all=1")
    return ",".join(chain)


def mix(root, rows, config):
    data = json.loads(config.read_text(encoding="utf8"))
    fps = number(data, "fps")
    require(fps > 0 and data["cues"], "正の fps と cues が必要です")
    video = (config.parent / data["video_path"]).resolve()
    output = (config.parent / data["output_path"]).resolve()
    require(video != output, "入出力が同じです")
    inputs = ["-i", video]
    graph, labels = [], []
    for i, cue in enumerate(data["cues"], 1):
        name = cue["cue_id"]
        require(name in rows, f"未登録: {name}")
        row = rows[name]
        error = problem(root, row)
        require(not error, f"{name}: {error}")
        require(isinstance(cue.get("loop", False), bool), "loop は真偽値です")
        if cue.get("loop"):
            inputs.extend(["-stream_loop", "-1"])
        inputs.extend(["-i", wav_path(root, row)])
        labels.append(f"[s{i}]")
        graph.append(f"[{i}:a]{filters(cue, fps, row)}[s{i}]")
    graph.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,"
                 "alimiter=limit=0.95:level=false:latency=true,apad[out]")
    output.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg(*inputs, "-filter_complex", ";".join(graph), "-map", "0:v:0", "-map", "[out]",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(RATE),
           "-shortest", output)
    print(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    def cache_option(p, default=argparse.SUPPRESS):
        p.add_argument("--cache-dir", type=Path, default=default, help="保存先（既定 ./sfx_cache）")

    cache_option(parser, Path("sfx_cache"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("freesound-search", help="CC0 検索").add_argument("query")
    for name, desc in [("freesound-fetch", "CC0 高音質プレビュー取得"),
                       ("generate-elevenlabs", "ElevenLabs 生成"),
                       ("generate-local", "MPS 生成")]:
        cmd = commands.add_parser(name, help=desc)
        cache_option(cmd)
        cmd.add_argument("--cue-id", required=True)
        cmd.add_argument("--force", action="store_true", help="共有キャッシュを含め再作成")
        if name == "freesound-fetch":
            cmd.add_argument("--sound-id", type=int, required=True)
        else:
            cmd.add_argument("--prompt", required=True)
            cmd.add_argument("--seconds", type=float, default=3.0, help="生成秒数（既定 3）")
    cmd = commands.add_parser("mix", help="動画に合成")
    cache_option(cmd)
    cmd.add_argument("config", type=Path, help="イベント JSON")
    cache_option(commands.add_parser("audit", help="欠損・改変・要確認ライセンス一覧"))
    args = parser.parse_args()
    if args.command == "freesound-search":
        print(json.dumps(search(args.query), ensure_ascii=False, indent=2))
        return
    root = args.cache_dir.resolve()
    manifest = root / "sfx_manifest.json"
    rows = {}
    if manifest.exists() or args.command in ("audit", "mix"):
        rows = json.loads(manifest.read_text(encoding="utf8"))
    if args.command == "audit":
        audit(root, rows)
    elif args.command == "mix":
        mix(root, rows, args.config)
    else:
        acquire(args, manifest, rows)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError:
        sys.exit("エラー: ffmpeg の処理に失敗しました")
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, wave.Error) as exc:
        sys.exit(f"エラー: {exc}")
