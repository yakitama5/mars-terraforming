#!/usr/bin/env bash
# Scene 4 still-frame QA loop on a persistent Colab GPU session (Blender 4.5 LTS).
#
# Unlike run_scene_colab_cli.sh (one shot: bundle -> upload -> bootstrap -> 5 storyboard keyframes) this driver keeps the
# session and the extracted workspace alive, so look-dev iterations only re-upload the small python delta
# (tools/previs_onecut/v4/**/*.py). The separate preview command is explicitly opt-in after still approval.
#
#   bash tools/previs_onecut/v4/run_s04_stills_colab.sh setup  [L4|T4]
#   bash tools/previs_onecut/v4/run_s04_stills_colab.sh sync
#   bash tools/previs_onecut/v4/run_s04_stills_colab.sh render <run_name> [s04_stills_qa.py args...]
#   bash tools/previs_onecut/v4/run_s04_stills_colab.sh preview <run_name>   # Scene 4 gated 720p / 12fps preview
#   bash tools/previs_onecut/v4/run_s04_stills_colab.sh master <run_name>    # Scene 4 gated 1080p / 24fps clean master
#   bash tools/previs_onecut/v4/run_s04_stills_colab.sh basesync <git ref>    # code of another ref in /content/mars_v4_base (A/B of pre-existing looks)
#   bash tools/previs_onecut/v4/run_s04_stills_colab.sh stop      # also prints the session list (expect "No active sessions")
#
# Environment:
#   SESSION            Colab session name           (default dear-mars-s04-stills)
#   S04_OUT_ROOT       local download root          (default <repo>/.previs_colab_dist/s04-stills)
#   S04_ENV            space separated KEY=VALUE pairs exported to the remote Blender process (e.g. "S04_V40_DEBUG_MASKS=1")
#   S04_REMOTE_ROOT    code root on the VM          (default /content/mars_v4; /content/mars_v4_base after basesync)
#   S04_CHARACTER      v40 (default) - the user-supplied char_von_braun_v40; never mpfb / tripo for the adopted stills
set -euo pipefail

CMD="${1:-}"
shift || true
SESSION="${SESSION:-dear-mars-s04-stills}"
AUTH_MODE="${COLAB_AUTH_MODE:-oauth2}"
REPO_ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
DIST_DIR="${REPO_ROOT}/.previs_colab_dist"
OUT_ROOT="${S04_OUT_ROOT:-${DIST_DIR}/s04-stills}"
CHARACTER="${S04_CHARACTER:-v40}"
mkdir -p "${DIST_DIR}" "${OUT_ROOT}"

run_limited() {
  # run_limited <seconds> <command...>: macOS has no timeout(1). A dropped notebook websocket can leave the colab client hanging for
  # good after printing "Connection was lost." (seen on a render wait step): kill it after the wall-clock limit and report rc=124.
  # RUN_LIMITED_WATCH=<file>: also abort at once when that file (the client's captured output) shows "Connection was lost."
  local limit="$1" pid waited=0 lost=0
  shift
  "$@" &
  pid=$!
  while kill -0 "${pid}" 2>/dev/null; do
    sleep 2
    waited=$((waited + 2))
    lost=0
    if [[ -n "${RUN_LIMITED_WATCH:-}" ]] && grep -q "Connection was lost" "${RUN_LIMITED_WATCH}" 2>/dev/null; then lost=1; fi
    if (( waited >= limit || lost )); then
      echo "[WARN] command aborted after ${waited}s (limit ${limit}s, connection lost: ${lost}): killing the local client" >&2
      pkill -P "${pid}" 2>/dev/null || true
      kill "${pid}" 2>/dev/null || true
      sleep 1
      kill -9 "${pid}" 2>/dev/null || true
      wait "${pid}" 2>/dev/null || true
      return 124
    fi
  done
  wait "${pid}"
}

colab_capture() { colab --auth="${AUTH_MODE}" "$@" 2>&1 | tee -a "${DIST_DIR}/_colab_call.out"; return "${PIPESTATUS[0]}"; }

colab_() {
  # The notebook websocket drops now and then ("Connection was lost."): retry transient failures of exec / upload / download.
  local attempt rc=0
  for attempt in 1 2 3 4; do
    rc=0
    : > "${DIST_DIR}/_colab_call.out"
    RUN_LIMITED_WATCH="${DIST_DIR}/_colab_call.out" run_limited "${COLAB_CALL_LIMIT:-900}" colab_capture "$@" || rc=$?
    if [[ ${rc} -eq 0 ]]; then return 0; fi
    case "${1:-}" in exec|upload|download) echo "[RETRY ${attempt}/4] colab $1 failed (rc=${rc})" >&2; sleep 6 ;; *) return ${rc} ;; esac
  done
  return ${rc}
}

upload_chunked() {
  local local_file="$1" remote_path="$2" fsize
  fsize=$(stat -f%z "${local_file}" 2>/dev/null || stat -c%s "${local_file}")
  if (( fsize <= 30000000 )); then
    colab_ upload -s "${SESSION}" "${local_file}" "${remote_path}"
    return 0
  fi
  echo "[CHUNKED UPLOAD] $(basename "${local_file}") ($(( fsize / 1048576 )) MB) -> 28 MB parts"
  local tmpdir="${DIST_DIR}/_chunks_$(basename "${local_file}")"
  rm -rf "${tmpdir}" && mkdir -p "${tmpdir}"
  split -b 28m -d "${local_file}" "${tmpdir}/part_"
  for p in "${tmpdir}"/part_*; do
    colab_ upload -s "${SESSION}" "${p}" "${remote_path}.$(basename "${p}")"
  done
  cat > "${tmpdir}/join.py" <<JEOF
import glob, os, shutil
parts = sorted(glob.glob('${remote_path}.part_*'))
with open('${remote_path}', 'wb') as out:
    for p in parts:
        with open(p, 'rb') as inp:
            shutil.copyfileobj(inp, out, 1024 * 1024)
        os.remove(p)
print('[REASSEMBLED]', '${remote_path}', os.path.getsize('${remote_path}'))
JEOF
  colab_ exec -s "${SESSION}" --timeout 180 -f "${tmpdir}/join.py"
  rm -rf "${tmpdir}"
}

case "${CMD}" in
setup)
  GPU_TYPE="${1:-L4}"
  echo "=== [1/4] bundle code + scene GLBs (S04_CHARACTER=${CHARACTER}) ==="
  python3 "${REPO_ROOT}/tools/previs_onecut/v4/colab_bundle_v4.py" code --scene s04_workshop_to_pad
  python3 - "${DIST_DIR}/tripo_s04_workshop_to_pad.zip" "${REPO_ROOT}" "${CHARACTER}" <<'PYEOF'
import sys, zipfile
from pathlib import Path
out_zip, repo_root, character = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
tripo = repo_root / "tools/previs_onecut/assets/tripo_blender"
files = [
    "prop_bankers_lamp.glb", "prop_model_rocket_1.glb", "prop_model_rocket_2.glb", "prop_model_rocket_3_saturn_v.glb",
    "prop_workshop_chair.glb", "prop_workshop_books.glb", "prop_holddown_clamp.glb",
    "prop_drafting_pencil_v3_4k.glb", "prop_shelf_books_row_4k.glb", "prop_vintage_mug_4k.glb", "prop_vab_complex_4k.glb",
    "prop_saturn_v_lut_v2_open_4k.glb",
    "prop_drafting_compass_4k.glb", "prop_set_squares_4k.glb", "prop_protractor_4k.glb", "prop_technical_pen_4k.glb",
    "prop_ink_bottle_4k.glb", "prop_round_spectacles_4k.glb", "prop_magnifying_glass_4k.glb", "prop_pencil_cup_2k.glb",
    "s04_accessory_antenna.png", "s04_accessory_instrument_mount.png", "s04_accessory_fairing.png",
]
if character == "tripo":
    files += ["char_von_braun_4k.glb", "char_von_braun_v35_4k.glb"]
dirs = ["char_von_braun_v40"] if character == "v40" else []
missing = [f for f in files if not (tripo / f).is_file()] + [d for d in dirs if not (tripo / d).is_dir()]
if missing:
    raise SystemExit(f"missing scene assets under {tripo}: {missing}")
n = 0
with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
    for f in files:
        zf.write(tripo / f, arcname=f"tripo_blender/{f}")
    for d in dirs:
        for p in sorted((tripo / d).rglob("*")):
            if p.is_file():
                zf.write(p, arcname=f"tripo_blender/{p.relative_to(tripo).as_posix()}")
                n += 1
print(f"[PACK] {out_zip.name}: {len(files)} scene files + {n} asset-dir files ({out_zip.stat().st_size / 1e6:.1f} MB)")
PYEOF
  echo "=== [2/4] Colab session (${SESSION}, ${GPU_TYPE}) ==="
  if ! colab_ sessions 2>&1 | grep -qw "${SESSION}"; then
    colab_ new -s "${SESSION}" --gpu "${GPU_TYPE}"
  fi
  echo "=== [3/4] upload ==="
  upload_chunked "${DIST_DIR}/previs_v4_code.zip" "/content/previs_v4_code.zip"
  upload_chunked "${DIST_DIR}/tripo_s04_workshop_to_pad.zip" "/content/tripo_scene.zip"
  echo "=== [4/4] extract + bootstrap Blender 4.5 / fonts / env assets ==="
  cat > "${DIST_DIR}/_remote_setup_s04.py" <<'PYEOF'
import shutil, subprocess, sys, zipfile
from pathlib import Path

def run_live(cmd):
    print(">>>", " ".join(cmd), flush=True)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    for line in proc.stdout:
        sys.stdout.write(line); sys.stdout.flush()
    rc = proc.wait()
    if rc != 0:
        raise subprocess.CalledProcessError(rc, cmd)

WORKSPACE = Path("/content/mars_v4")
if WORKSPACE.exists():
    shutil.rmtree(WORKSPACE)
WORKSPACE.mkdir(parents=True)
with zipfile.ZipFile("/content/previs_v4_code.zip") as zf:
    zf.extractall(WORKSPACE)
with zipfile.ZipFile("/content/tripo_scene.zip") as zf:
    zf.extractall("/content")
if not Path("/opt/blender-4.5/blender").exists():
    run_live(["bash", str(WORKSPACE / "tools/previs_onecut/colab/bootstrap_blender.sh"), "latest-4.5", "/opt/blender-4.5", "/tmp/blender_cache"])
if not Path("/content/.fonts_ready").exists():
    run_live(["bash", "-lc", "DEBIAN_FRONTEND=noninteractive apt-get update -qq && apt-get install -y -qq --no-install-recommends fonts-ebgaramond fonts-liberation fonts-dejavu-core"])
    Path("/content/.fonts_ready").write_text("ok")
if not Path("/content/v4_env_cache/.ready").exists():
    env_script = WORKSPACE / "tools/previs_onecut/colab/bootstrap_v4_env_assets.sh"
    if env_script.exists():
        run_live(["bash", str(env_script), "/content/v4_env_cache"])
        Path("/content/v4_env_cache/.ready").write_text("ok")
run_live(["/opt/blender-4.5/blender", "--version"])
print("SETUP_DONE", flush=True)
PYEOF
  colab_ exec -s "${SESSION}" --timeout 900 -f "${DIST_DIR}/_remote_setup_s04.py"
  ;;

sync)
  python3 - "${DIST_DIR}/previs_v4_delta.zip" "${REPO_ROOT}" <<'PYEOF'
import py_compile, sys, zipfile
from pathlib import Path
out_zip, repo = Path(sys.argv[1]), Path(sys.argv[2])
v4 = repo / "tools/previs_onecut/v4"
files = sorted(v4.rglob("*.py"))
for f in files:
    py_compile.compile(str(f), doraise=True)
with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for f in files:
        zf.write(f, arcname=f.relative_to(repo).as_posix())
print(f"[DELTA] {len(files)} python files -> {out_zip.name} ({out_zip.stat().st_size / 1024:.0f} KiB)")
PYEOF
  colab_ upload -s "${SESSION}" "${DIST_DIR}/previs_v4_delta.zip" /content/previs_v4_delta.zip
  cat > "${DIST_DIR}/_remote_sync_s04.py" <<'PYEOF'
import zipfile
with zipfile.ZipFile("/content/previs_v4_delta.zip") as zf:
    zf.extractall("/content/mars_v4")
    print("[SYNC] extracted", len(zf.namelist()), "files", flush=True)
PYEOF
  colab_ exec -s "${SESSION}" --timeout 120 -f "${DIST_DIR}/_remote_sync_s04.py"
  ;;

basesync)
  # Copy the working tree on the VM to /content/mars_v4_base and overlay every python file that is tracked at <ref> with its <ref> version
  # (untracked files such as the QA renderer stay as they are). Used to measure the pre-existing look of the seam frames:
  #   bash run_s04_stills_colab.sh basesync deca40a ; S04_REMOTE_ROOT=/content/mars_v4_base bash run_s04_stills_colab.sh render base --shots f001
  REF="${1:-deca40a}"
  python3 - "${DIST_DIR}/previs_v4_base.zip" "${REPO_ROOT}" "${REF}" <<'PYEOF'
import subprocess, sys, zipfile
from pathlib import Path
out_zip, repo, ref = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
v4 = repo / "tools/previs_onecut/v4"
tracked = set(subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", ref, "tools/previs_onecut/v4"],
                             capture_output=True, text=True, check=True).stdout.split())
n_ref = n_wt = 0
with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for f in sorted(v4.rglob("*.py")):
        rel = f.relative_to(repo).as_posix()
        if rel in tracked:
            zf.writestr(rel, subprocess.run(["git", "-C", str(repo), "show", f"{ref}:{rel}"], capture_output=True, check=True).stdout)
            n_ref += 1
        else:
            zf.write(f, arcname=rel)
            n_wt += 1
print(f"[BASE] {n_ref} files from {ref}, {n_wt} untracked files from the working tree -> {out_zip.name}")
PYEOF
  colab_ upload -s "${SESSION}" "${DIST_DIR}/previs_v4_base.zip" /content/previs_v4_base.zip
  cat > "${DIST_DIR}/_remote_basesync_s04.py" <<'PYEOF'
import shutil, zipfile
shutil.rmtree("/content/mars_v4_base", ignore_errors=True)
shutil.copytree("/content/mars_v4", "/content/mars_v4_base", symlinks=True)
with zipfile.ZipFile("/content/previs_v4_base.zip") as zf:
    zf.extractall("/content/mars_v4_base")
    print("[BASESYNC] overlaid", len(zf.namelist()), "files", flush=True)
PYEOF
  colab_ exec -s "${SESSION}" --timeout 300 -f "${DIST_DIR}/_remote_basesync_s04.py"
  ;;

render|preview|master)
  RUN="${1:?run name required}"
  shift
  mkdir -p "${OUT_ROOT}/${RUN}"
  : > "${OUT_ROOT}/${RUN}/render.log"
  # Detached worker on the VM + streaming wait loop: a dropped notebook websocket never kills the Blender process.
  python3 - "${DIST_DIR}" "${RUN}" "${CHARACTER}" "${S04_ENV:-}" "${S04_REMOTE_ROOT:-/content/mars_v4}" "${CMD}" "$@" <<'PYEOF'
import json, sys
from pathlib import Path

dist, run, character, env_kv, code_root, mode, *args = sys.argv[1:]
env = {"S04_CHARACTER": character}
for kv in env_kv.split():
    if "=" in kv:
        key, value = kv.split("=", 1)
        env[key] = value

START = r"""
import json, shutil, subprocess, sys
from pathlib import Path

# Idempotent start: a retried exec must never launch a second Blender next to a running worker.
RUN = __RUN__
CFG = {"run": RUN, "env": __ENV__, "args": __ARGS__, "code_root": __CODE_ROOT__, "mode": __MODE__}
root = Path("/content/s04_stills")
root.mkdir(parents=True, exist_ok=True)
out = root / RUN
cfg_path = root / (RUN + ".cfg.json")
def same_master_config():
    try:
        saved = json.loads(cfg_path.read_text())
        return all(saved.get(key) == CFG[key] for key in ("mode", "run", "env", "args", "code_root"))
    except (OSError, ValueError, AttributeError):
        return False
alive = subprocess.run(["pgrep", "-f", "s04_worker.py"], capture_output=True, text=True).stdout.split()
if alive:
    commands = [subprocess.run(["ps", "-o", "args=", "-p", pid], capture_output=True, text=True).stdout.strip() for pid in alive]
    expected = str(root / (RUN + ".cfg.json"))
    if all(expected in command for command in commands):
        if CFG["mode"] == "master" and not same_master_config():
            raise RuntimeError("The running worker configuration does not identify this master")
        print("ALREADY RUNNING", alive, flush=True)
        raise SystemExit(0)
    raise RuntimeError("A different Scene 4 worker is running; refusing to wait on or replace it")

if CFG["mode"] == "master":
    if out.exists() or (root / (RUN + ".status")).exists() or (root / (RUN + ".zip")).exists() or cfg_path.exists():
        if same_master_config() and (root / (RUN + ".status")).is_file() and (root / (RUN + ".zip")).is_file():
            print("ALREADY FINISHED", RUN, flush=True)
            raise SystemExit(0)
        raise RuntimeError("Existing or mismatched master output; preserving it for recovery")
elif out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
for suffix in (".log", ".status", ".zip"):
    (root / (RUN + suffix)).unlink(missing_ok=True)
CFG["out"] = str(out)
cfg_path.write_text(json.dumps(CFG))
worker = root / "s04_worker.py"
worker.write_text('''
import json, os, subprocess, sys, zipfile
from pathlib import Path
cfg = json.load(open(sys.argv[1]))
out = Path(cfg["out"]); root = out.parent; run = cfg["run"]
env = dict(os.environ); env.update(cfg["env"])
entry = {"preview": "s04_preview_12fps.py", "master": "s04_master_1080p.py", "render": "s04_stills_qa.py"}[cfg["mode"]]
cmd = ["/opt/blender-4.5/blender", "--background", "--factory-startup", "--python-exit-code", "1",
       "--python", cfg["code_root"] + "/tools/previs_onecut/v4/" + entry, "--",
       "--tripo-dir", "/content/tripo_blender", "--out", str(out)] + cfg["args"]
print(">>>", " ".join(cmd), flush=True)
rc = subprocess.call(cmd, env=env)
with zipfile.ZipFile(root / (run + ".zip"), "w", compression=zipfile.ZIP_STORED) as zf:
    for p in sorted(out.rglob("*")):
        if p.is_file() and not (cfg["mode"] in ("preview", "master") and "frames" in p.relative_to(out).parts):
            zf.write(p, arcname=p.name)
tmp = root / (run + ".status.tmp")
tmp.write_text(str(rc))
tmp.replace(root / (run + ".status"))
print("WORKER_DONE rc=%d" % rc, flush=True)
''')
logf = (root / (RUN + ".log")).open("w")
subprocess.Popen([sys.executable, "-u", str(worker), str(cfg_path)], stdin=subprocess.DEVNULL,
                 stdout=logf, stderr=subprocess.STDOUT, start_new_session=True)
print("STARTED", RUN, flush=True)
"""
WAIT = r"""
import time
from pathlib import Path
RUN = __RUN__
OFFSET = __OFFSET__
root = Path("/content/s04_stills")
log, st = root / (RUN + ".log"), root / (RUN + ".status")
deadline = time.time() + 100   # short slices: a hung websocket is then detected (and the client killed) within ~3 minutes
seen = OFFSET
while time.time() < deadline:
    lines = log.read_text(errors="replace").splitlines() if log.exists() else []
    for line in lines[seen:]:
        print(line, flush=True)
    seen = len(lines)
    if st.exists():
        break
    time.sleep(4)
print("@@LINES", seen)
print("@@STATUS", st.read_text().strip() if st.exists() else "running")
"""
dist_p = Path(dist)
(dist_p / "_remote_start_s04.py").write_text(
    START.replace("__RUN__", json.dumps(run)).replace("__ENV__", json.dumps(env)).replace("__ARGS__", json.dumps(args)).replace("__CODE_ROOT__", json.dumps(code_root)).replace("__MODE__", json.dumps(mode)))
(dist_p / "_remote_wait_s04.tpl").write_text(WAIT.replace("__RUN__", json.dumps(run)))
PYEOF
  colab_ exec -s "${SESSION}" --timeout 120 -f "${DIST_DIR}/_remote_start_s04.py"
  OFFSET=0
  STATUS=running
  while [[ "${STATUS}" == running ]]; do
    sed "s/__OFFSET__/${OFFSET}/" "${DIST_DIR}/_remote_wait_s04.tpl" > "${DIST_DIR}/_remote_wait_s04.py"
    : > "${DIST_DIR}/_wait_out.txt"
    wait_exec() { colab --auth="${AUTH_MODE}" exec -s "${SESSION}" --timeout 300 -f "${DIST_DIR}/_remote_wait_s04.py" 2>&1 | tee "${DIST_DIR}/_wait_out.txt" >> "${OUT_ROOT}/${RUN}/render.log"; }
    set +e
    RUN_LIMITED_WATCH="${DIST_DIR}/_wait_out.txt" run_limited 200 wait_exec
    set -e
    if grep -q '^@@LINES' "${DIST_DIR}/_wait_out.txt"; then
      OFFSET=$(grep '^@@LINES' "${DIST_DIR}/_wait_out.txt" | tail -1 | awk '{print $2}')
      STATUS=$(grep '^@@STATUS' "${DIST_DIR}/_wait_out.txt" | tail -1 | awk '{print $2}')
    else
      echo "[WARN] wait step lost the connection; retrying"
      sleep 5
    fi
  done
  echo "[WORKER EXIT CODE] ${STATUS}"
  colab_ download -s "${SESSION}" "/content/s04_stills/${RUN}.zip" "${OUT_ROOT}/${RUN}.zip"
  unzip -oq "${OUT_ROOT}/${RUN}.zip" -d "${OUT_ROOT}/${RUN}"
  echo "READY: ${OUT_ROOT}/${RUN}"
  [[ "${STATUS}" == 0 ]]
  ;;

stop)
  colab_ stop -s "${SESSION}" || true
  colab_ sessions
  ;;

*)
  sed -n '2,19p' "$0"
  exit 2
  ;;
esac
