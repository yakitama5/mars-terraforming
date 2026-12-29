#!/bin/bash
# リポジトリの別作業コピーで初期原板を再構築する。承認済みの原画や旧診断は更新しない。
set -euo pipefail
cd "$(dirname "$0")/../.."
src=retake_v4/scene04
cache=assets/v4_retake_assets/scene04
path=$cache/hand02
blender=/Applications/Blender.app/Contents/MacOS/Blender
orig=assets/v2_gallery_models/_pipeline_runs/scene04/colab_bundle/scene04.blend
writing=assets/motion_cache_v3/designer/writing.blend
if test -d "$path" || test -d "$cache/survey01" || test -d "$cache/stage01"; then
    echo '既存の原板を保持します。Scene 4 の出力がない別作業コピーで実行してください。' >&2
    exit 1
fi
mkdir -p "$path"
evaluate_blend() {
    local source=$1 name=$2
    shift 2
    "$blender" --factory-startup --disable-autoexec -b "$source" --python-exit-code 1 -P "$src/$name.py" -- "$@" >"$path/$name.log" 2>&1
}
for module in surfaces cover; do
    clang++ -O3 -std=c++17 -dynamiclib "$src/${module}04.cpp" -o "$path/$module.dylib"
done
python3 -B "$src/launch04.py" stage
python3 -B "$src/launch04.py" survey
evaluate_blend "$orig" source04
evaluate_blend "$writing" weights04
evaluate_blend "$writing" stabilize04 24
evaluate_blend "$writing" fingers04
for module in labels04 support04 restage04 digit_pose04 separate04; do
    evaluate_blend "$path/probe.blend" "$module"
done
evaluate_blend "$path/original.blend" bake04
evaluate_blend "$path/animated.blend" audit04 complete
evaluate_blend "$path/animated.blend" drawing04
tail -5 "$path/audit04.log"
tail -8 "$path/drawing04.log"
