#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
host=${PREVIS_PYTHON:-/opt/homebrew/bin/python3.14}
export PYTHONDONTWRITEBYTECODE=1
case "${1:-qa}" in
    shoot) "$host" -B window05.py ;;
    qa)
        export PYTHONPATH="${PREVIS_PYTHONPATH:-$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv}"
        for task in projection05 edge05 screen05;do "$host" -B "$task.py" preview02;done ;;
    *) exit 2 ;;
esac
