#!/usr/bin/env python3
"""Google AI Studioの無料枠で収録したWAVだけをローカル処理する。APIは呼ばない。"""
import argparse
import subprocess

from pathlib import Path

# 帯域制限 → 軽い圧縮 → 飽和 → EQ → 飽和で生じた帯域外成分の再制限 → ピーク抑制
BAND = "highpass=f=300,highpass=f=300,lowpass=f=3000,lowpass=f=3000"
FILTERS = ",".join([
    "aresample=48000",
    "aformat=sample_fmts=fltp:channel_layouts=mono",
    BAND,
    "acompressor=threshold=0.125:ratio=3:attack=5:release=80:makeup=1.8",
    "asoftclip=type=tanh",
    "equalizer=f=500:t=q:w=1:g=-2",
    "equalizer=f=1800:t=q:w=1:g=4",
    BAND,
    "alimiter=limit=0.89:level=false:latency=true",
])


def process(src, dst):
    if src.resolve() == dst.resolve():
        raise ValueError("入力と出力には別のファイルを指定してください")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                    "-i", str(src), "-vn", "-af", FILTERS, "-ar", "48000", "-ac", "1",
                    "-c:a", "pcm_f32le", "-f", "wav", str(dst)], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("src", type=Path)
    parser.add_argument("dst", type=Path)
    args = parser.parse_args()
    process(args.src, args.dst)
