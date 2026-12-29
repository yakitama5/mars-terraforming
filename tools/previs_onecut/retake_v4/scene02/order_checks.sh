#!/bin/bash
# 比較対照は各起動ごとに新規保存。既存PNGを使う中途再開を禁止。
set -eu
cd "$(dirname "$0")/../.."
here=retake_v4/scene02
out=assets/v4_retake_assets/scene02/rebuild
python="${PYTHON:-python3}"
test -d "$out"
for tag in a b c d e edges; do
    test ! -e "$out/chosen_$tag" || { echo "既存 $tag は保護" >&2; exit 1; }
done
for tag in a b c d e edges; do
    case "$tag" in
        a|b) keys=341,694,341,694 ;;
        c) keys=694,341,694,341 ;;
        d) keys=341 ;;
        e) keys=694 ;;
        edges) keys=756,735,732,722,721,720,719,718,705,665,660,620,590,554,551,541,490,354,347,306,292,249,214 ;;
    esac
    "$python" -B "$here/balance.py" "chosen_$tag" "$keys"
done
