#!/usr/bin/env bash
# Run Scene 5 review stills or (after review PASS) the 12-fps preview on an
# already bootstrapped VM. The standard scene driver prepares /content/mars_v4,
# /content/tripo_blender and Blender first. Upload and execution are separate.
set -euo pipefail
mode="${1:?usage: run_s05_review_colab.sh stills|preview RUN [SESSION]}"
run="${2:?run name required}"
session="${3:-dear-mars-s05}"
[[ "$mode" == stills || "$mode" == preview ]] || { echo 'invalid mode' >&2; exit 2; }
[[ "$run" =~ ^[a-zA-Z0-9_-]+$ ]] || { echo 'invalid run name' >&2; exit 2; }
root="$(cd "$(dirname "$0")/../../.." && pwd)"
dist="$root/.previs_colab_dist"
mkdir -p "$dist"
remote_base="/content/s05-${run}-${mode}"
colab --auth=oauth2 upload -s "$session" "$root/tools/previs_onecut/v4/scenes/s05_launch_multicut.py" /content/mars_v4/tools/previs_onecut/v4/scenes/s05_launch_multicut.py
colab --auth=oauth2 upload -s "$session" "$root/tools/previs_onecut/v4/scenes/s04_workshop_to_pad.py" /content/mars_v4/tools/previs_onecut/v4/scenes/s04_workshop_to_pad.py
colab --auth=oauth2 upload -s "$session" "$root/tools/previs_onecut/v4/s04_launchpad.py" /content/mars_v4/tools/previs_onecut/v4/s04_launchpad.py
colab --auth=oauth2 upload -s "$session" "$root/tools/previs_onecut/v4/blender_common.py" /content/mars_v4/tools/previs_onecut/v4/blender_common.py
colab --auth=oauth2 upload -s "$session" "$root/tools/previs_onecut/v4/spec.py" /content/mars_v4/tools/previs_onecut/v4/spec.py
colab --auth=oauth2 upload -s "$session" "$root/tools/previs_onecut/v4/s05_review_render.py" /content/mars_v4/tools/previs_onecut/v4/s05_review_render.py
worker="$dist/s05-${run}-${mode}-worker.py"
cat > "$worker" <<PY
import pathlib, subprocess
out=pathlib.Path('${remote_base}')
log=pathlib.Path('${remote_base}.log')
status=pathlib.Path('${remote_base}.status')
if out.exists() or status.exists():
    raise RuntimeError('run name already exists')
with log.open('w') as f:
    result=subprocess.run(['/opt/blender-4.5/blender','--background','--factory-startup','--python-exit-code','1','--python','/content/mars_v4/tools/previs_onecut/v4/s05_review_render.py','--','--tripo-dir','/content/tripo_blender','--out',str(out),'--mode','${mode}'],stdout=f,stderr=subprocess.STDOUT)
status.write_text(str(result.returncode))
PY
colab --auth=oauth2 upload -s "$session" "$worker" "${remote_base}-worker.py"
start="$dist/s05-${run}-${mode}-start.py"
cat > "$start" <<PY
import subprocess
p = subprocess.Popen(['python3', '${remote_base}-worker.py'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
print('STARTED', p.pid, '${remote_base}')
PY
colab --auth=oauth2 exec -s "$session" --timeout 30 -f "$start"
printf 'Remote status: %s.status\nRemote log: %s.log\nOutput: %s\n' "$remote_base" "$remote_base" "$remote_base"
