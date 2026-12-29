set -e
cd "$(dirname "$0")"/../..
P=assets/v6_retake_assets/scene02/inside23qa
A=$P/test.blend
if [ "$1" = cache ];then A=assets/v4_retake_assets/scene02/motion01/stage.blend;fi
export OPENBLAS_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2
/Applications/Blender.app/Contents/MacOS/Blender --factory-startup --disable-autoexec -b "$A" -t 2 --python-exit-code 1 -P retake_v6/inside23/"$1".py -- "${@:2}" >$P/"$1".log 2>&1
