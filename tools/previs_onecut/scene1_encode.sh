#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/assets/v2_gallery_models/_pipeline_runs/scene01"
n="${1:?iteration}"
ffmpeg="${FFMPEG:-ffmpeg}"
video="scene01_480p12_iter_${n}.mp4"
"$ffmpeg" -loglevel error -y -framerate 12 -start_number 1 -i "preview_$n/frame_%04d.png" -frames:v 132 -vf 'scale=out_color_matrix=bt709,format=yuv420p' -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -crf 14 -movflags +faststart "$video"
"$ffmpeg" -loglevel error -y -i "$video" -vf "select='not(mod(n,9))',scale=426:240,tile=3x5" -frames:v 1 "motion_sheet_iter_${n}.png"
"$ffmpeg" -loglevel error -y -i "$video" -f framemd5 "decode_${n}.txt"
python3 - "$n" <<'PY'
import sys
from pathlib import Path
data = Path(f"decode_{sys.argv[1]}.txt").read_text()
rows = [line.split(",") for line in data.splitlines() if not line.startswith("#")]
assert "854x480" in data and "1/12" in data
assert [int(r[2]) for r in rows] == list(range(132))
print("132 frames, unique:",len(set(r[-1] for r in rows)))
PY
