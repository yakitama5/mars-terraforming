#!/bin/bash
# 撮影と再開対照は同一ロック内で順番に起動する。qaは空間的な原画照合と全コマ復号を行う。
set -euo pipefail
cd "$(dirname "$0")"
host=${PREVIS_PYTHON:-/opt/homebrew/bin/python3.14}
export PYTHONDONTWRITEBYTECODE=1
case "${1:-qa}" in
    shoot)
        "$host" -B approve05.py preview01
        "$host" -B reel05.py entry launch restart_a restart_b ;;
    qa)
        export PYTHONPATH="${PREVIS_PYTHONPATH:-$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv}"
        for task in projection05 edge05 screen05;do
            "$host" -B "$task.py" preview01
        done ;;
    *) exit 2 ;;
esac
