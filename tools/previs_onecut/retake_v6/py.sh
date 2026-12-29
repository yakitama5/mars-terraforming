#!/bin/bash
set -eu
here=$(cd "$(dirname "$0")" && pwd)
ff=$HOME/.local/share/mise/installs/conda-ffmpeg/9.0.2/bin
if [ -x "$ff/ffmpeg" ]; then
  export PATH="$ff:$PATH"
fi
exec bash "$here/../retake_v5/py.sh" "$@"
