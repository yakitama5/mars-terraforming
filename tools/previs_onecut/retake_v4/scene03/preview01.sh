#!/bin/bash
# Scene 3　静止01dの承認版カメラ・演技をそのまま使う。
set -euo pipefail
cd "$(dirname "$0")"
take=preview01
case "${1:-qa}" in
  shoot)
    spec=$(python3 -B -c 'print("zero:0;frames:"+",".join(map(str,range(1,301))))')
    python3 -B launch03.py still03 "$take" "$spec" ;;
  calibrate)
    python3 -B launch03.py calibration03 "${take}_tests" ;;
  qa)
    export PYTHONPATH="${PREVIS_PYTHONPATH:-$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv}"
    for job in project03 join03 screen03 optical03 cast03 local03 verify_film03; do
        "${PREVIS_PYTHON:-/opt/homebrew/bin/python3.14}" -B "$job.py" "$take"
    done ;;
  *) echo 'shoot | calibrate | qa'; exit 2 ;;
esac
