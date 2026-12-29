#!/bin/bash
# 全工程を直列で行う。検査済み映像があるときは撮影ログを追加しない。
set -euo pipefail
cd "$(dirname "$0")"
take=preview01
cache="../../assets/v4_retake_assets/scene04/$take"
case "${1:-qa}" in
  shoot|restart)
    if [[ -e "$cache/movie.json" ]]; then
        echo '検査済み映像の台帳を保全します。照合は qa で実行してください。'
        exit 0
    fi
    if [[ "$1" == shoot ]]; then
        spec='frames:0..636'
    else
        spec='frames:1,57,636;restart:636,115,196,270,585,1,24,34,56,0'
    fi
    python3 -B fixed_launch04.py "$take" "$spec" ;;
  qa)
    export PYTHONPATH="${PREVIS_PYTHONPATH:-$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv}"
    for task in project04 join04 screen04 boards04 verify_film04; do
        "${PREVIS_PYTHON:-/opt/homebrew/bin/python3.14}" -B "$task.py" "$take"
    done ;;
  *) echo 'shoot | restart | qa'; exit 2 ;;
esac
