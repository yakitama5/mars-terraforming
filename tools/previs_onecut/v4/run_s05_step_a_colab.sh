#!/usr/bin/env bash
# Render Scene 5 Step A (6 cuts, 1 process per cut) on Colab L4 Cycles GPU (OptiX, 48 samples, 720p).
# Follows previs-colab-render: separate upload and exec, verify SHA, build comparison board.
set -euo pipefail

RUN="${1:?usage: run_s05_step_a_colab.sh RUN [CUTS_CSV] [SESSION]}"
CUTS_CSV="${2:-1,2,3,4,5,6}"
SESSION="${3:-dear-mars-s05-stepa}"
GPU_TYPE="${COLAB_GPU_TYPE:-L4}"
AUTH_MODE="${COLAB_AUTH_MODE:-oauth2}"

REPO_ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
DIST_DIR="${REPO_ROOT}/.previs_colab_dist"
OUT_LOCAL="${REPO_ROOT}/docs/opening-previs/v4-qa/s05_step_a/${RUN}"
mkdir -p "${DIST_DIR}" "${OUT_LOCAL}"

echo "=== [1/5] Verify SHA-256 & package Step A code + GLB bundle ==="
(cd "${REPO_ROOT}" && shasum -a 256 -c docs/opening-previs/tripo_blender.sha256 >/dev/null)
echo "[OK] All tripo_blender.sha256 entries verified."

CODE_ZIP="${DIST_DIR}/s05_step_a_code.zip"
GLB_ZIP="${DIST_DIR}/s05_step_a_glbs.zip"

python3 - "${REPO_ROOT}" "${CODE_ZIP}" "${GLB_ZIP}" <<'PYEOF'
import sys, zipfile
from pathlib import Path

repo, code_zip, glb_zip = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])

code_files = [
    "docs/opening-previs/tripo_blender.sha256",
    "tools/previs_onecut/colab/bootstrap_blender.sh",
    "tools/previs_onecut/v4/__init__.py",
    "tools/previs_onecut/v4/spec.py",
    "tools/previs_onecut/v4/s02_timing.py",
    "tools/previs_onecut/v4/s02_skies.py",
    "tools/previs_onecut/v4/s02_terrain.py",
    "tools/previs_onecut/v4/s04_launchpad.py",
    "tools/previs_onecut/v4/blender_common.py",
    "tools/previs_onecut/v4/s05_step_a.py",
    "tools/previs_onecut/v4/s05_step_a_cuts.py",
]
with zipfile.ZipFile(code_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for rel in code_files:
        zf.write(repo / rel, arcname=rel)

tripo_dir = repo / "tools/previs_onecut/assets/tripo_blender"
sat_dir = repo / "tools/previs_onecut/assets/s05_earth_sat"
glbs = sorted(p.name for p in tripo_dir.glob("s05_*.glb")) + sorted(p.name for p in tripo_dir.glob("s05_*.fbx")) + [
    "char_astronaut_apollo_female_4k.glb",
    "char_astronaut_apollo_male_4k.glb",
    "prop_saturn_v_lut_v2_open_4k.glb",
    "ship_apollo_csm.glb",
    "prop_sivb_spent_stage.glb",
]
sat_files = sorted(p.name for p in sat_dir.glob("*.jpg")) if sat_dir.is_dir() else []
night_img = repo / "tools/previs_onecut/assets/planets/earth_black_marble_night_2k.jpg"
with zipfile.ZipFile(glb_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
    for name in glbs:
        zf.write(tripo_dir / name, arcname=f"tripo_blender/{name}")
    for name in sat_files:
        zf.write(sat_dir / name, arcname=f"s05_earth_sat/{name}")
    if night_img.is_file():
        zf.write(night_img, arcname="s05_earth_sat/earth_black_marble_night_2k.jpg")
print(f"[PACK] code={code_zip.stat().st_size/1e3:.1f}KB glbs={len(glbs)} sat={len(sat_files)} ({glb_zip.stat().st_size/1e6:.1f}MB)")
PYEOF

echo "=== [2/5] Ensure Colab L4 session (${SESSION}) ==="
if ! colab --auth="${AUTH_MODE}" sessions 2>&1 | grep -qw "${SESSION}"; then
  colab --auth="${AUTH_MODE}" new -s "${SESSION}" --gpu "${GPU_TYPE}"
fi

upload_chunked() {
  local local_file="$1"
  local remote_path="$2"
  local fsize
  fsize=$(stat -f%z "${local_file}" 2>/dev/null || stat -c%s "${local_file}")
  if (( fsize <= 28000000 )); then
    colab --auth="${AUTH_MODE}" upload -s "${SESSION}" "${local_file}" "${remote_path}"
    return 0
  fi
  echo "[CHUNKED UPLOAD] $(basename "${local_file}") ($(( fsize / 1048576 )) MB)"
  local tmpdir="${DIST_DIR}/_chunks_$(basename "${local_file}")"
  rm -rf "${tmpdir}" && mkdir -p "${tmpdir}"
  split -b 26m -d "${local_file}" "${tmpdir}/part_"
  for p in "${tmpdir}"/part_*; do
    local bn
    bn=$(basename "${p}")
    colab --auth="${AUTH_MODE}" upload -s "${SESSION}" "${p}" "${remote_path}.${bn}"
  done
  local join_py="${tmpdir}/join.py"
  cat > "${join_py}" <<JEOF
import glob, os, shutil
parts = sorted(glob.glob('${remote_path}.part_*'))
with open('${remote_path}', 'wb') as out:
    for p in parts:
        with open(p, 'rb') as inp:
            shutil.copyfileobj(inp, out, 1024 * 1024)
        os.remove(p)
print('[REASSEMBLED]', '${remote_path}', os.path.getsize('${remote_path}'))
JEOF
  colab --auth="${AUTH_MODE}" exec -s "${SESSION}" --timeout 180 -f "${join_py}"
  rm -rf "${tmpdir}"
}

echo "=== [3/5] Upload code (and GLBs if needed) ==="
upload_chunked "${CODE_ZIP}" "/content/s05_step_a_code.zip"
if [[ "${SKIP_GLB_UPLOAD:-0}" != "1" ]]; then
  upload_chunked "${GLB_ZIP}" "/content/s05_step_a_glbs.zip"
else
  echo "[SKIP] Reusing cached /content/s05_step_a_glbs.zip"
fi

echo "=== [4/5] Execute Blender 4.5 Step A render (${CUTS_CSV}) ==="
REMOTE_SCRIPT="${DIST_DIR}/_remote_s05_step_a_${RUN}.py"
cat > "${REMOTE_SCRIPT}" <<PYEOF
import shutil, subprocess, sys, zipfile
from pathlib import Path

WORKSPACE = Path("/content/mars_s05_stepa")
OUT_DIR = Path("/content/out_s05_step_a_${RUN}")
OUT_DIR.mkdir(parents=True, exist_ok=True)

if WORKSPACE.exists():
    shutil.rmtree(WORKSPACE)
WORKSPACE.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile("/content/s05_step_a_code.zip", "r") as zf:
    zf.extractall(WORKSPACE)

if not Path("/content/tripo_blender/s05_pad_rubble_gravel_8k.fbx").exists() or not Path("/content/s05_earth_sat/launchpad_concrete_apron_4k.jpg").exists():
    with zipfile.ZipFile("/content/s05_step_a_glbs.zip", "r") as zf:
        zf.extractall("/content")

if not Path("/opt/blender-4.5/blender").exists():
    subprocess.run(["bash", str(WORKSPACE / "tools/previs_onecut/colab/bootstrap_blender.sh"), "latest-4.5", "/opt/blender-4.5", "/tmp/blender_cache"], check=True)

cuts = [int(x) for x in "${CUTS_CSV}".split(",") if x.strip()]
for c in cuts:
    print(f"=== RENDERING CUT {c:02d} ===", flush=True)
    cmd = [
        "/opt/blender-4.5/blender", "--background", "--factory-startup", "--python-exit-code", "1",
        "--python", str(WORKSPACE / "tools/previs_onecut/v4/s05_step_a_cuts.py"), "--",
        "--cut", str(c),
        "--profile", "standard",
        "--tripo-dir", "/content/tripo_blender",
        "--sha-file", str(WORKSPACE / "docs/opening-previs/tripo_blender.sha256"),
        "--out", str(OUT_DIR),
    ]
    subprocess.run(cmd, check=True)

out_zip = Path("/content/s05_step_a_${RUN}.zip")
with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for p in sorted(OUT_DIR.glob("cut*")):
        zf.write(p, arcname=p.name)
print("STEP_A_ZIP_READY:", out_zip, out_zip.stat().st_size, flush=True)
PYEOF

colab --auth="${AUTH_MODE}" exec -s "${SESSION}" --timeout 900 -f "${REMOTE_SCRIPT}"

echo "=== [5/5] Download stills & build comparison board ==="
colab --auth="${AUTH_MODE}" download -s "${SESSION}" "/content/s05_step_a_${RUN}.zip" "${OUT_LOCAL}/s05_step_a_${RUN}.zip"
unzip -oq "${OUT_LOCAL}/s05_step_a_${RUN}.zip" -d "${OUT_LOCAL}"

if [[ "${CUTS_CSV}" == "1,2,3,4,5,6" ]] || [[ -f "${OUT_LOCAL}/cut01_f045.png" && -f "${OUT_LOCAL}/cut06_f385.png" ]]; then
  python3 "${REPO_ROOT}/tools/previs_onecut/v4/s05_step_a_board.py" \
    "${HOME}/Downloads" \
    "${OUT_LOCAL}/compare_board.png" \
    --renders "${OUT_LOCAL}"
  echo "BOARD READY: ${OUT_LOCAL}/compare_board.png"
fi
