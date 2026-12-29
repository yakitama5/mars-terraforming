#!/bin/bash
# 1つの作業コピーから照明・表示・順序の診断を再生成する。失敗した中間候補は比較履歴として保存。
set -eu
cd "$(dirname "$0")/../.."
here=retake_v4/scene02
out=assets/v4_retake_assets/scene02
python="${PYTHON:-python3}"
test -e "$out/rebuild/inventory.json"
test ! -e "$out/rebuild/base_a"
"$python" -B "$here/statelog.py"
for tag in base all old flat stable stbase; do
    frames='341,694'
    if [ "$tag" = base ] || [ "$tag" = stable ]; then frames='341,694,341,694'; fi
    "$python" -B "$here/balance.py" "${tag}_a" "$frames"
    "$python" -B "$here/balance.py" "${tag}_c" 694,341
done
"$python" -B "$here/balance.py" group_b 341,421,541,554,590,694,720,756
"$python" -B "$here/contribution.py" group_b > "$out/rebuild/group_b/table.log"
"$python" -B "$here/balance.py" proof_a 341,248,278,421,554,694,541,590,720,756
"$python" -B "$here/contribution.py" proof_a > "$out/rebuild/proof_a/table.log"
"$python" -B "$here/show_light.py" archive
bash "$here/order_checks.sh"
