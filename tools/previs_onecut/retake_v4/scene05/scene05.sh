#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
host=${PREVIS_PYTHON:-/opt/homebrew/bin/python3.14}
blpy=/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13
export PYTHONDONTWRITEBYTECODE=1
launch(){
    "$host" -B launch05.py "$@"
}
checks(){
    PYTHONPATH="${PREVIS_PYTHONPATH:-$HOME/.cache/uv/archive-v0/rBtfWas7npB2J-tS:$HOME/.cache/uv/archive-v0/oiCQ2KGXNEIfc6Mv}" "$host" -B "$@"
}
case "$1" in
    input) "$blpy" -B inspect05.py ;;
    motion) launch meter05 motion02 ;;
    entry) launch shoot05 still01 entry 'frames:0..16;sun:17,20,24,30,33,39,45' ;;
    reverse_entry) launch shoot05 still01 entry 'reverse:16,0' ;;
    repeat_entry) launch shoot05 still01 entry 'repeat:0,16' ;;
    motion_qa) checks travel05.py ;;
    launch) launch inspect_fx05 still01 'frames:17,20,24..26,30,33,39,45..49,54,65,66,81,84,90,93,103,114,123,132..135,142..155,163,173,183,193,199,203,208,213,218,221,223,226,228,230,232..248,251,255,257,260..263' ;;
    reverse) launch shoot05 still01 launch 'reverse:263,261,235,148,147,144,143,123,84,45' ;;
    repeat) launch shoot05 still01 launch 'repeat:45,84,123,143,144,147,148,235,261,263' ;;
    accents) launch macro05 still01 'frames:21..23,27,29,31,44,51..53,55..57,68,77,79,82,83,85..87,91,92,94,104,106,111..113,115..117,124,141,156,157,224,225,227,229,231;macro_weld:17,24,25,30,33,47;macro_underside:30,47;macro_tower:44,47,54;macro_v3:24,68,77,79,84,134,157,227,233,240;macro_top:123,124,142,147,151,153;macro_toe:147,151..153' ;;
    diagnostics) launch macro05 still01 'frames_control:dry:84,123;clean:243,250,260,262,263;masked:261,262,263;sparks:263;no_sea:93,123,203' ;;
    lunar) launch plate05 layer01 ;;
    opacity) launch layer05 layer01 survey '-16..16:bwg;29:bwg' ;;
    primary) launch layer05 layer01 primary '0:bwga' ;;
    flux) launch macro05 layer01 'flux:survey' '-16..16:w;29:w' && launch macro05 layer01 'flux:primary' '0:w' ;;
    transmission) checks transmission05.py layer01 && checks optical05.py layer01 ;;
    beer) "$host" -B beer05.py primary '0:w' && "$host" -B beer05.py survey '-16..16:w;29:w' ;;
    beam) checks beam05.py ;;
    inspection) "$host" -B underside05.py ;;
    bore) "$host" -B port_view05.py ;;
    pack) checks pack05.py ;;
    *) exit 2 ;;
esac
