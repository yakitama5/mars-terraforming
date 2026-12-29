#!/bin/bash
# S4本番01の直列再現。別時計は検査専用で本編とは別ディレクトリ。
set -euo pipefail
cd "$(dirname "$0")"
take=final01
cache="../../assets/v4_retake_assets/scene04/$take"
transfer="${2:-transfer02}"
export PYTHONPATH="${PREVIS_PYTHONPATH:-$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv}"
host="${PREVIS_PYTHON:-/opt/homebrew/bin/python3.14}"
case "${1:-qa}" in
  prepare)
    "$host" -B cache04.py ;;
  shoot|restart)
    if [[ -e "$cache/movie.json" ]]; then
      echo '本番と撮影ログを保全します。照合は qa で実行してください。'
      exit 0
    fi
    if [[ "$1" == shoot ]]; then
      spec='frames:0..636'
    else
      spec='frames:0,59,115,295,511,636;restart:636,59,115,165,196,270,308,450,585,632,1,24,34,56,0'
    fi
    unset PYTHONPATH
    python3 -B fixed_launch04.py "$take" "$spec" ;;
  transfer)
    if [[ -e "$cache/$transfer/probe/0000.json" ]]; then
      echo '既存の転写原画を保全します。照合は qa で実行してください。'
      exit 0
    fi
    unset PYTHONPATH
    python3 -B transfer_launch04.py "$transfer" ;;
  qa)
    for task in project04 match04 screen04 boards04 verify_film04 release04; do
      "$host" -B "$task.py" "$take"
    done
    "$host" -B outgoing04.py "$transfer" ;;
  *) echo 'prepare | shoot | restart | transfer | qa'; exit 2 ;;
esac
