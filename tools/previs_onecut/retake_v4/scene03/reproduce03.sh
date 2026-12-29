#!/bin/bash
# 空のキャッシュで prepare、その後 shoot。保存原画の照合には qa のみ。
set -euo pipefail
cd "$(dirname "$0")"
folder="${2:-still01d}"
[[ "$folder" =~ ^still[[:alnum:]_-]+$ ]]
out="../../assets/v4_retake_assets/scene03"
run_blender() {
    python3 -B launch03.py "$@"
}
measure() {
    "${PREVIS_PYTHON:-python3}" -B "$@"
}
case "${1:-qa}" in
    prepare)
        [[ ! -e "$out/motion01/land.blend" ]] || { echo '原板が既にあるため再構築を省略します'; exit 0; }
        run_blender extend
        run_blender test_splice
        run_blender survey03 survey01
        run_blender skyline03 survey01
        measure profile03.py survey01
        measure exposure03.py
        run_blender clouds03 motion01
        run_blender skin03 motion01
        measure limb_report03.py
        measure balance03.py
        run_blender veil03 motion01
        run_blender water03 motion01
        measure tide03.py weather
        ;;
    shoot)
        run_blender still03 "$folder" 'frames:0,3,55,70,124,240,300;no_orb:124,300;clear_moon:124,300;clear_sky:124,300'
        run_blender still03 "$folder" 'repeat:300,240,124,70,55,3,0;frames:55,70,34,85,0,3,124,240,300,92,95,97,98,99,100,101,102,110,118,119,120,161,162,163,192,193,194,195,196;no_ground:100,102,118;ground:119;no_sea:162,193,194,195,196;no_ground:95,96,97,98,99;frames:1,2,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,45,62,65,78,96,116,117,121,122,123,125,126,127,128,129,132,144,156,175,191,197,198,210,225,255,270,285,286,287,288,289,290,291,292,293,294,295,296,297,298,299;clear_moon:65,85,98,124,156,300;clear_sky:65,85,98,124,156,300;no_extra:1;no_sea:197,198;frames:110,116,117,120,121,122,123,125,126,127,128,129,132,144,156,175,191;no_orb:116,124,132,144,156,175,300;clear_moon:124,156,300;clear_sky:124,156,300'
        ;;
    qa)
        measure tide03.py weather
        for job in audit03 sheets03 detail03 rim03 passage03 tide03 retreat03 verify03; do
            measure "$job.py" "$folder"
        done
        ;;
    *) echo 'prepare | shoot | qa'; exit 2 ;;
esac
