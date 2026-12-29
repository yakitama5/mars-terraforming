#!/bin/bash
# Scene 2 静止06。既存キャッシュの変更を避けるため、再構築は空の保存先に限定。
set -eu
cd "$(dirname "$0")/../.."
here=retake_v4/scene02
out=assets/v4_retake_assets/scene02
cache="$out/motion01"
take=still06
source_scene=assets/v2_gallery_models/_pipeline_runs/scene02/colab_bundle/scene02.blend
blender=/Applications/Blender.app/Contents/MacOS/Blender
python="${PYTHON:-python3}"
"$python" -B -c 'import numpy, PIL'
frames='1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,38,68,99,120,139,175,204,211,212,213,214,215,216,217,218,219,220,226,246,247,248,249,250,251,252,253,254,255,256,257,258,259,260,278,291,292,293,300,305,306,307,310,318,326,330,334,337,338,339,340,341,342,343,344,345,346,347,350,353,354,355,360,366,372,373,374,380,420,421,422,458,489,490,491,507,525,526,527,535,537,541,544,547,549,550,551,552,553,554,555,556,557,558,559,560,561,562,563,564,565,566,567,568,569,570,571,572,573,574,575,578,581,584,585,586,589,590,591,598,608,616,619,620,621,642,648,659,660,661,664,665,666,672,694,702,705,706,707,708,709,710,711,712,713,714,715,716,717,718,719,720,721,722,723,724,725,726,727,728,729,730,731,732,733,734,735,737,741,744,745,753,755,756'
evaluate() {
    "$blender" --factory-startup --disable-autoexec -b "$2" --python-exit-code 1 \
        -P "$here/$1.py" -- "${3:-$take}" --cycles-device METAL > "$out/$take/$1.log" 2>&1
}
case "${1:-audit}" in
    fresh)
        for folder in "$cache" "$out/$take" "$out/wrist06" "$out/angles06" "$out/rebuild" "$out/shared06"; do
            if test -e "$folder"; then
                echo "既存の $folder を保護。別の作業コピーで実行してください。" >&2
                exit 1
            fi
        done
        mkdir -p "$out/$take"
        "$python" -B "$here/references.py" > "$out/$take/references.log"
        evaluate build "$source_scene"
        evaluate rig "$cache/people.blend"
        evaluate stitch "$cache/cast.blend"
        evaluate animal "$cache/cast_clean.blend"
        evaluate stage "$cache/animal.blend"
        evaluate unlink "$cache/stage.blend"
        evaluate snapshot "$cache/unlinked.blend" 341,694
        evaluate snapshot "$cache/unlinked.blend" 694,341
        bash "$here/rebuild.sh"
        for job in start close angles shared contact tunnel primary; do
            bash "$here/measurements06.sh" "$job"
        done
        ;;
    resume)
        test -f "$out/$take/settings.json"
        "$python" -B "$here/run.py" "$take" "$frames"
        "$python" -B "$here/match_run.py" shared06 0
        ;;
    audit)
        test -f "$out/$take/settings.json"
        ;;
    *)
        echo "audit | resume | fresh" >&2
        exit 1
        ;;
esac
if test "${1:-audit}" = fresh; then
    "$python" -B "$here/lab.py" > "$cache/lab.log"
fi
mkdir -p "$out/$take/qa"
"$python" -B "$here/score.py" "$take" > "$out/$take/qa/score.log"
"$python" -B "$here/plots.py" "$take"
"$python" -B "$here/sheets.py" "$take"
"$python" -B "$here/approach.py" "$take"
"$python" -B "$here/repeat.py" "$take"
"$python" -B "$here/terrain_check.py" "$take"
"$python" -B "$here/comparison.py" "$take" trace
"$python" -B "$here/inspect_match.py" "$take" shared06
"$python" -B "$here/phase_screen.py" "$take"
"$python" -B "$here/support_sheet.py" "$take"
"$python" -B "$here/light_motion.py" "$take"
"$python" -B "$here/show_light.py" "$take"
"$python" -B "$here/evidence.py" "$take"
