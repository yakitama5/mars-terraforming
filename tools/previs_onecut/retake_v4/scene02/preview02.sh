#!/bin/bash
# リポジトリ直下から bash tools/previs_onecut/retake_v4/scene02/preview02.sh [shoot|actors|review|all]
set -euo pipefail
cd "$(dirname "$0")/../.."
here=retake_v4/scene02
root=assets/v4_retake_assets/scene02
take=preview02
mode=${1:-all}
case "$mode" in
  shoot|actors|review|all) ;;
  *) exit 2 ;;
esac
if [[ $mode == shoot || $mode == all ]]; then
  python3 -B "$here/sequence_run.py" "$take" all
fi
if [[ $mode == actors || $mode == all ]]; then
  mkdir -p "$root/$take/qa"
  /Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b "$root/motion01/stage.blend" \
    --python-exit-code 1 -P "$here/actors_check.py" -- "$take" --cycles-device METAL >"$root/$take/actors.log" 2>&1
fi
if [[ $mode == review || $mode == all ]]; then
  export PYTHONPATH="${PREVIS_PYTHONPATH:-$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv}"
  py=${PREVIS_PYTHON:-/opt/homebrew/bin/python3.14}
  execute_review() { "$py" -B "$here/$1.py" "$take" "${@:2}"; }
  if [[ ! -f "$root/$take/movie.json" ]]; then
    "$py" -B retake_v4/movie.py scene02 "$take" 756
  fi
  execute_review replay shared06
  execute_review rushes 1 756
  execute_review rushes 1 756 decoded
  execute_review comparison
  execute_review phase_screen
  execute_review light_motion
  execute_review preview_checks
  execute_review verify_preview shared06
fi
