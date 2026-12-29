#!/bin/bash
# リポジトリ直下から bash tools/previs_onecut/retake_v4/scene02/final01.sh [shoot|measure|review|all]
set -euo pipefail
cd "$(dirname "$0")/../.."
here=retake_v4/scene02
root=assets/v4_retake_assets/scene02
take=final01
mode=${1:-all}
case "$mode" in
  shoot|measure|review|all) ;;
  *) exit 2 ;;
esac
py=${PREVIS_PYTHON:-/opt/homebrew/bin/python3.14}
qa_python() {
  PYTHONPATH="${PREVIS_PYTHONPATH:-$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv}" "$py" -B "$here/$1.py" "${@:2}"
}
if [[ $mode == shoot || $mode == all ]]; then
  if [[ ! -f "$root/$take/spot/keys/0756.json" ]]; then
    python3 -B "$here/run.py" "$take/spot" 1,214,341,421,541,554,694,720,756
  fi
  qa_python cache_guard
  if [[ ! -f "$root/$take/frames/0017.json" ]]; then
    python3 -B "$here/final_run.py" "$take" 17
  fi
  if [[ ! -f "$root/$take/frames/0756.json" ]]; then
    python3 -B "$here/final_run.py" "$take" 756
  fi
fi
if [[ $mode == measure || $mode == all ]]; then
  test -f "$root/$take/frames/0756.json"
  mkdir -p "$root/$take/qa"
  run_measurement() {
    /Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b "$root/motion01/stage.blend" \
        --python-exit-code 1 -P "$here/$1.py" -- "$take" --cycles-device METAL >"$root/$take/$2.log" 2>&1
  }
  run_measurement actors_check actors
  run_measurement continuity continuity
fi
if [[ $mode == review || $mode == all ]]; then
  if [[ ! -f "$root/$take/movie.json" ]]; then qa_python final_movie; fi
  qa_python replay "$take" shared06
  qa_python rushes "$take" 1 756
  qa_python rushes "$take" 1 756 decoded
  qa_python comparison "$take"
  qa_python phase_screen "$take"
  qa_python light_motion "$take"
  qa_python final_quality
  qa_python delivery
fi
