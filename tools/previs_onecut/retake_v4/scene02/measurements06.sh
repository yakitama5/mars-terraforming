#!/bin/bash
# 再現時も既存キャッシュには上書きせず、撮影と測定を直列で実行する。
set -eu
cd "$(dirname "$0")/../.."
here=retake_v4/scene02
out=assets/v4_retake_assets/scene02
cache="$out/motion01"
take=still06
blender=/Applications/Blender.app/Contents/MacOS/Blender
python="${PYTHON:-python3}"
mkdir -p "$out/$take/qa"
evaluate() {
    echo "$1"
    "$blender" --factory-startup --disable-autoexec -b "$cache/$2.blend" --python-exit-code 1 \
        -P "$here/$1.py" -- "$take" --cycles-device METAL > "$out/$take/$1.log" 2>&1
    tail -3 "$out/$take/$1.log"
}
case "${1:-start}" in
    start)
        test ! -f "$out/$take/camera.json"
        evaluate survey stage
        evaluate support cast_clean
        ;;
    close)
        test ! -e "$out/wrist06"
        "$python" -B "$here/macro_run.py" wrist06 694,716,717,718,719,720,721,722,723,724
        evaluate palm_audit cast_clean
        ;;
    angles)
        test ! -e "$out/angles06"
        "$python" -B "$here/release_angles.py" angles06 support
        ;;
    shared)
        test ! -e "$out/shared06"
        "$python" -B "$here/match_run.py" shared06 0
        ;;
    contact)
        test ! -e "$out/$take/hands.json"
        evaluate contact cast_clean
        ;;
    primary)
        "$python" -B "$here/run.py" "$take" '1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,38,68,99,120,139,175,204,211,212,213,214,215,216,217,218,219,220,226,246,247,248,249,250,251,252,253,254,255,256,257,258,259,260,278,291,292,293,300,305,306,307,310,318,326,330,334,337,338,339,340,341,342,343,344,345,346,347,350,353,354,355,360,366,372,373,374,380,420,421,422,458,489,490,491,507,525,526,527,535,537,541,544,547,549,550,551,552,553,554,555,556,557,558,559,560,561,562,563,564,565,566,567,568,569,570,571,572,573,574,575,578,581,584,585,586,589,590,591,598,608,616,619,620,621,642,648,659,660,661,664,665,666,672,694,702,705,706,707,708,709,710,711,712,713,714,715,716,717,718,719,720,721,722,723,724,725,726,727,728,729,730,731,732,733,734,735,737,741,744,745,753,755,756'
        ;;
    tunnel)
        test ! -e "$out/$take/near.json"
        evaluate tunnel stage
        evaluate clearance stage
        ;;
    *) exit 2 ;;
esac
