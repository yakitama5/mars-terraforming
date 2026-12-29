#!/bin/bash
# リポジトリ直下から bash tools/previs_onecut/retake_v4/scene02/final02.sh [shoot|review|verify|all]
set -euo pipefail
cd "$(dirname "$0")/../.."
here=retake_v4/scene02
root=assets/v4_retake_assets/scene02
take=final02
mode=${1:-all}
case "$mode" in
  shoot|review|verify|all) ;;
  *) exit 2 ;;
esac
py=${PREVIS_PYTHON:-/opt/homebrew/bin/python3.14}
qa_python() {
  PYTHONPATH="${PREVIS_PYTHONPATH:-$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv}" "$py" -B "$here/$1.py" "${@:2}"
}
if [[ $mode == shoot || $mode == all ]]; then
  if [[ ! -f "$root/$take/test.json" ]]; then
    python3 -B "$here/patch_run.py" final02 check
    mv "$root/$take/cycles.log" "$root/$take/registration.log"
  fi
  if [[ ! -f "$root/$take/frames/0756.json" ]]; then python3 -B "$here/patch_run.py" final02 shoot; fi
fi
if [[ $mode == review || $mode == all ]]; then
  if [[ ! -f "$root/$take/movie.json" ]]; then qa_python patch_movie; fi
  qa_python replay "$take" shared06
  qa_python rushes "$take" 1 756
  qa_python rushes "$take" 1 756 decoded
  qa_python comparison "$take"
  qa_python phase_screen "$take"
  qa_python light_motion "$take"
  qa_python patch_quality
fi
if [[ $mode != shoot ]]; then qa_python patch_delivery; fi
