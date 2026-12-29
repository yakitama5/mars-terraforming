#!/bin/bash
set -eu
cd "$(dirname "$0")/../.."
export PYTHONDONTWRITEBYTECODE=1 VECLIB_MAXIMUM_THREADS=2 OPENBLAS_NUM_THREADS=2
dest=assets/v6_retake_assets/elbow33
mkdir -p "$dest"
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec \
  -b assets/v6_retake_assets/scene02/inside23qa/test.blend -t 2 --python-exit-code 1 \
  -P retake_v6/elbow33/audit.py > "$dest/audit.log" 2>&1
