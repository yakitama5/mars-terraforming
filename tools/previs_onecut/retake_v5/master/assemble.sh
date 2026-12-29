#!/bin/bash
# tools/previs_onecut を起点に試写用または本番用の一回分だけを組む。判定は作らない。
set -euo pipefail
stage="${1:?B または C}"
number="${2:?回数は二桁}"
case "$stage" in B|C) ;; *) exit 2 ;; esac
function run_previs_v5_check {
  local step="$1"
  shift
  bash retake_v5/py.sh "retake_v5/master/$step.py" "$stage" "$number" "$@"
}
run_previs_v5_check printing
run_previs_v5_check sampling
if [[ "$stage" == "C" ]]; then
  run_previs_v5_check exposure
fi
run_previs_v5_check encoder
run_previs_v5_check readout timed &
projection=$!
run_previs_v5_check readout
if [[ "$stage" == "C" ]]; then
  run_previs_v5_check legacy
fi
run_previs_v5_check continuity
run_previs_v5_check starquality
run_previs_v5_check rejoins
run_previs_v5_check story
wait "$projection"
run_previs_v5_check register
