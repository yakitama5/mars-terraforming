#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
host=${PREVIS_PYTHON:-/opt/homebrew/bin/python3.14}
export PYTHONDONTWRITEBYTECODE=1
case "${1:-qa}" in
    prepare|qa|review|handoff) export PYTHONPATH="${PREVIS_PYTHONPATH:-$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv}" ;;
esac
case "${1:-qa}" in
    prepare) "$host" -B final05.py prepare ;;
    shoot) "$host" -B final05.py shoot ;;
    clamp) "$host" -B proof_clamp05.py ;;
    transfer) "$host" -B transfer_test05.py ;;
    qa)
        for task in audit_final05 edge05 screen05; do "$host" -B "$task.py" final01;done ;;
    review) "$host" -B review_final05.py ;;
    handoff) "$host" -B deliver05.py ;;
    *) exit 2 ;;
esac
