#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
run() { python3 -B launch03.py still03 "$1" "$2"; }
seqspec() { python3 -B -c 'import sys;print("zero:0;frames:"+",".join(map(str,range(1,int(sys.argv[1])+1))))' "$1"; }
case "${1:-qa}" in
  prepare) python3 -B receipt03.py reuse ;;
  shoot)
    run final01 "$(seqspec 31)"
    python3 -B receipt03.py 31
    run final01 "$(seqspec 300)"
    python3 -B receipt03.py 300
    run final01_test 'frames:300,296,240,196,124,98,55,22,3,0'
    ;;
  transfer) python3 -B launch03.py transfer03 final01_tests ;;
  qa)
    export PYTHONPATH="${PREVIS_PYTHONPATH:-$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv}"
    "${PREVIS_PYTHON:-/opt/homebrew/bin/python3.14}" -B final03.py
    ;;
  *) echo 'prepare | shoot | transfer | qa'; exit 2 ;;
esac
