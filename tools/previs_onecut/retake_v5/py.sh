#!/bin/bash
# 制作機の既存環境。別の環境では PREVIS_PYTHON と PREVIS_PYTHONPATH で指定できる。
set -eu
archive="$HOME/.cache/uv/archive-v0"
export PYTHONPATH="${PREVIS_PYTHONPATH:-$archive/rBtfWas7npB2J-tS:$archive/oiCQ2KGXNEIfc6Mv:$archive/pBxyHs_uKh4jNEJf}"
exec "${PREVIS_PYTHON:-/opt/homebrew/bin/python3.14}" -B "$@"
