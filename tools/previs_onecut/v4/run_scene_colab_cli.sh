#!/usr/bin/env bash
# Fast 1-scene Colab CLI render & Top/Bottom Storyboard comparison loop for Dear Mars OP v4.
#
# Usage:
#   bash tools/previs_onecut/v4/run_scene_colab_cli.sh <scene_id> [L4|T4] [profile] [session_name]
# Example:
#   bash tools/previs_onecut/v4/run_scene_colab_cli.sh s01_space_aurora_mars L4 previs_24fps dear-mars
set -euo pipefail

SCENE_ID="${1:-s01_space_aurora_mars}"
GPU_TYPE="${2:-L4}"
PROFILE="${3:-previs_24fps}"
SESSION="${4:-dear-mars}"
AUTH_MODE="${COLAB_AUTH_MODE:-oauth2}"

REPO_ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
DIST_DIR="${REPO_ROOT}/.previs_colab_dist"
OUT_LOCAL="${COLAB_SCENE_OUTPUT_DIR:-${REPO_ROOT}/docs/opening-previs/v4-qa/${SCENE_ID}}"
mkdir -p "${DIST_DIR}" "${OUT_LOCAL}"

echo "=== [1/5] Build minimal scene upload pack (${SCENE_ID}) ==="
python3 "${REPO_ROOT}/tools/previs_onecut/v4/colab_bundle_v4.py" code --scene "${SCENE_ID}"

# Upload only the selected scene’s GLBs, including its higher detail variants.
SCENE_GLB_ZIP="${DIST_DIR}/tripo_${SCENE_ID}.zip"
python3 - "${SCENE_ID}" "${SCENE_GLB_ZIP}" "${REPO_ROOT}" "${S04_CHARACTER:-v40}" <<'PYEOF'
import sys, zipfile
from pathlib import Path

scene_id, out_zip, repo_root, s04_character = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
tripo_dir = repo_root / "tools/previs_onecut/assets/tripo_blender"

sys.path.insert(0, str(repo_root / "tools/previs_onecut"))
from v4.spec import S05_DETAIL
SCENE_GLBS = {
    "s01_space_aurora_mars": ["ship_aurora_36m.glb"],
    "s02_mars_sun_savanna": [
        "ship_aurora_36m.glb",  # Reuse the exact Scene 1 endpoint
        # Scene 2's matching mammoth mesh and run clip travel with the code bundle.
        "char_hunter_a.glb", "anim_hunter_a_run.glb",
        "char_hunter_b.glb", "anim_hunter_b_run.glb",
        "char_hunter_c.glb", "anim_hunter_c_run.glb",
        "prop_prehistoric_spear.glb", "env_savanna_acacia_a_hero.glb", "env_savanna_acacia_b_hero.glb",
        "env_s02_sandstone_shelves.glb",
    ],
    "s03_hunt_moon_sea": [
        "ship_aurora_36m.glb",
        "char_hunter_a.glb", "anim_hunter_a_run.glb",
        "char_hunter_b.glb", "anim_hunter_b_run.glb",
        "char_hunter_c.glb", "anim_hunter_c_run.glb",
        "prop_prehistoric_spear.glb",
        "env_savanna_acacia_a_hero.glb", "env_savanna_acacia_b_hero.glb",
        "env_s02_sandstone_shelves.glb",
    ],
    "s04_workshop_to_pad": [
        "prop_bankers_lamp.glb",
        "prop_model_rocket_1.glb", "prop_model_rocket_2.glb", "prop_model_rocket_3_saturn_v.glb",
        "prop_workshop_chair.glb", "prop_workshop_books.glb", "prop_holddown_clamp.glb",
        "prop_drafting_pencil_v3_4k.glb", "prop_shelf_books_row_4k.glb",
        "prop_vintage_mug_4k.glb", "prop_vab_complex_4k.glb",
        "prop_saturn_v_lut_v2_open_4k.glb",
        "prop_drafting_compass_4k.glb", "prop_set_squares_4k.glb", "prop_protractor_4k.glb", "prop_technical_pen_4k.glb",
        "prop_ink_bottle_4k.glb", "prop_round_spectacles_4k.glb", "prop_magnifying_glass_4k.glb", "prop_pencil_cup_2k.glb",
        "s04_accessory_antenna.png", "s04_accessory_instrument_mount.png", "s04_accessory_fairing.png",
    ],
    "s05_launch_multicut": [
        *S05_DETAIL, "char_astronaut_apollo_female_4k.glb", "char_astronaut_apollo_male_4k.glb",
        "prop_holddown_clamp.glb",  # F21 only
        "prop_saturn_v_lut_v2_open_4k.glb",
        "ship_apollo_csm.glb", "ship_apollo_lm.glb", "prop_sivb_spent_stage.glb",
    ],
    "s06_csm_to_moon": ["ship_apollo_csm.glb", "ship_apollo_lm.glb"],
    "s07_lunar_landing_visor": [
        "ship_apollo_lm.glb", "char_astronaut_apollo_female.glb", "char_astronaut_apollo_male.glb",
        "env_lunar_boulder_a.glb", "env_lunar_boulder_b.glb", "env_lunar_boulder_c.glb",
    ],
    "s08_aurora_mars_finale": [
        "ship_aurora_36m.glb", "ship_aurora_cockpit_detail.glb",
        "char_astronaut_apollo_male.glb", "char_astronaut_mars_future.glb",
    ],
}

files = list(SCENE_GLBS[scene_id])
extra_dirs: list[str] = []
if scene_id == "s04_workshop_to_pad":
    # Hero engineer: user-supplied Tripo Studio FBX v40 (default). The old 4K GLBs stay packaged only for the
    # S04_CHARACTER=tripo fallback; MPFB (=mpfb) is bootstrapped on Colab instead.
    if s04_character == "v40":
        extra_dirs.append("char_von_braun_v40")
    elif s04_character == "tripo":
        files += ["char_von_braun_4k.glb", "char_von_braun_v35_4k.glb"]
missing = [name for name in files if not (tripo_dir / name).is_file()]
missing += [name for name in extra_dirs if not (tripo_dir / name).is_dir()]
if missing:
    raise SystemExit(f"Missing scene assets in {tripo_dir}: {', '.join(missing)}. See docs/opening-previs/render-inputs.md.")
n_dir_files = 0
with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zf:
    for fname in files:
        zf.write(tripo_dir / fname, arcname=f"tripo_blender/{fname}")
    for dname in extra_dirs:
        for path in sorted((tripo_dir / dname).rglob("*")):
            if path.is_file():
                zf.write(path, arcname=f"tripo_blender/{path.relative_to(tripo_dir).as_posix()}")
                n_dir_files += 1
print(f"[PACK] {out_zip.name}: {len(files)} scene files + {n_dir_files} asset-dir files ({out_zip.stat().st_size / 1e6:.1f} MB)")
PYEOF

echo "=== [2/5] Ensure Colab GPU session (${SESSION}, ${GPU_TYPE}) ==="
if ! colab --auth="${AUTH_MODE}" sessions 2>&1 | grep -qw "${SESSION}"; then
  colab --auth="${AUTH_MODE}" new -s "${SESSION}" --gpu "${GPU_TYPE}"
fi

echo "=== [3/5] Upload code & scene GLBs to /content ==="
upload_chunked() {
  local local_file="$1"
  local remote_path="$2"
  local fsize
  fsize=$(stat -f%z "${local_file}" 2>/dev/null || stat -c%s "${local_file}")
  if (( fsize <= 30000000 )); then
    colab --auth="${AUTH_MODE}" upload -s "${SESSION}" "${local_file}" "${remote_path}"
    return 0
  fi
  echo "[CHUNKED UPLOAD] $(basename "${local_file}") ($(( fsize / 1048576 )) MB) -> 28 MB parts"
  local tmpdir="${DIST_DIR}/_chunks_$(basename "${local_file}")"
  rm -rf "${tmpdir}" && mkdir -p "${tmpdir}"
  split -b 28m -d "${local_file}" "${tmpdir}/part_"
  local parts=()
  for p in "${tmpdir}"/part_*; do
    local bn
    bn=$(basename "${p}")
    colab --auth="${AUTH_MODE}" upload -s "${SESSION}" "${p}" "${remote_path}.${bn}"
    parts+=("${remote_path}.${bn}")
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
upload_chunked "${DIST_DIR}/previs_v4_code.zip" "/content/previs_v4_code.zip"
if [[ "${SKIP_GLB_UPLOAD:-0}" != "1" ]]; then
  upload_chunked "${SCENE_GLB_ZIP}" "/content/tripo_scene.zip"
else
  echo "[SKIP] Reusing cached /content/tripo_scene.zip"
fi

echo "=== [4/5] Bootstrap Blender 4.5 + fonts/env assets & Render ${SCENE_ID} (${PROFILE}) ==="
REMOTE_SCRIPT="${DIST_DIR}/_remote_run_${SCENE_ID}.py"
cat > "${REMOTE_SCRIPT}" <<PYEOF
import shutil, subprocess, sys, zipfile
from pathlib import Path

if len(sys.argv) == 2 and sys.argv[1] in ("--start", "--watch", "--status"):
    worker = Path(__file__)
    status = worker.with_suffix(".status")
    mode = sys.argv[1]
    if mode == "--start":
        status.unlink(missing_ok=True)
        with worker.with_suffix(".log").open("w") as log:
            subprocess.Popen(
                [sys.executable, "-u", str(worker), "--watch"],
                stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                start_new_session=True,
            )
    elif mode == "--watch":
        # Publish the exit code only after the actual render has returned.
        result = subprocess.call([sys.executable, "-u", str(worker)])
        temp = status.with_suffix(".tmp")
        temp.write_text(str(result))
        temp.replace(status)
    else:
        print(status.read_text() if status.exists() else "running")
    raise SystemExit()

def run_live(cmd):
    print(">>>", " ".join(cmd), flush=True)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    assert proc.stdout is not None
    for line in proc.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
    rc = proc.wait()
    if rc != 0:
        raise subprocess.CalledProcessError(rc, cmd)

import os
os.environ["S04_CHARACTER"] = "${S04_CHARACTER:-v40}"
WORKSPACE = Path("/content/mars_v4")
OUT_DIR = Path("/content/out_scene")
OUT_DIR.mkdir(parents=True, exist_ok=True)

if WORKSPACE.exists():
    shutil.rmtree(WORKSPACE)
WORKSPACE.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile("/content/previs_v4_code.zip", "r") as zf:
    zf.extractall(WORKSPACE)

with zipfile.ZipFile("/content/tripo_scene.zip", "r") as zf:
    zf.extractall("/content")

if not Path("/opt/blender-4.5/blender").exists():
    run_live(["bash", str(WORKSPACE / "tools/previs_onecut/colab/bootstrap_blender.sh"), "latest-4.5", "/opt/blender-4.5", "/tmp/blender_cache"])

# Install classical serif fonts fast (always), and fetch heavy NASA/PolyHaven packs for Scenes 2-8
if not Path("/content/.fonts_ready").exists():
    run_live(["bash", "-lc", "DEBIAN_FRONTEND=noninteractive apt-get update -qq && apt-get install -y -qq --no-install-recommends fonts-ebgaramond fonts-liberation fonts-dejavu-core"])
    Path("/content/.fonts_ready").write_text("ok")

if "${SCENE_ID}" not in ("s01_space_aurora_mars", "s02_mars_sun_savanna") and not Path("/content/v4_env_cache/.ready").exists():
    env_script = WORKSPACE / "tools/previs_onecut/colab/bootstrap_v4_env_assets.sh"
    if env_script.exists():
        run_live(["bash", str(env_script), "/content/v4_env_cache"])
        Path("/content/v4_env_cache/.ready").write_text("ok")

# Scene 4 fallback character: MPFB 2.0.18 + MakeHuman CC0 assets (SHA-256 pinned; only when S04_CHARACTER=mpfb)
if "${SCENE_ID}" == "s04_workshop_to_pad" and "${S04_CHARACTER:-v40}" == "mpfb" and not Path("/content/v4_env_cache/mpfb/.ready").exists():
    run_live(["bash", str(WORKSPACE / "tools/previs_onecut/colab/bootstrap_mpfb.sh"), "/content/v4_env_cache/mpfb"])

if "${S05_SETUP_ONLY:-0}" != "1":
    run_live([
        "/opt/blender-4.5/blender", "--background", "--factory-startup", "--python-exit-code", "1",
        "--python", str(WORKSPACE / "tools/previs_onecut/v4/run_v4.py"), "--",
        "--mode", "keyframes", "--profile", "${PROFILE}", "--scenes", "${SCENE_ID}",
        "--tripo-dir", "/content/tripo_blender", "--output-dir", str(OUT_DIR),
    ])

    out_zip = Path("/content/${SCENE_ID}_keyframes.zip")
    kf_dir = OUT_DIR / "keyframes_32"
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(kf_dir.glob("kf_*_${SCENE_ID}.png")):
            zf.write(p, arcname=p.name)
        rep = OUT_DIR / "keyframes_report.json"
        if rep.exists():
            zf.write(rep, arcname=rep.name)
    print("REMOTE_DONE:", out_zip, out_zip.stat().st_size, flush=True)
PYEOF

# A notebook websocket can disconnect before the Blender process returns.
# Set COLAB_SSH_IDENTITY to keep the same harness running independently of it.
if [[ -n "${COLAB_SSH_IDENTITY:-}" ]]; then
  SSH=(colab --auth="${AUTH_MODE}" ssh -s "${SESSION}" -i "${COLAB_SSH_IDENTITY}" --)
  REMOTE_RUN="/content/_run_${SCENE_ID}_qa"
  colab --auth="${AUTH_MODE}" upload -s "${SESSION}" "${REMOTE_SCRIPT}" "${REMOTE_RUN}.py"
  "${SSH[@]}" python3 "${REMOTE_RUN}.py" --start
  deadline=$((SECONDS + 1800))
  while true; do
    state=$("${SSH[@]}" python3 "${REMOTE_RUN}.py" --status)
    if [[ "${state}" != running ]]; then
      "${SSH[@]}" tail -24 "${REMOTE_RUN}.log"
      [[ "${state}" == 0 ]]
      break
    fi
    if (( SECONDS >= deadline )); then
      echo "Render is still running at ${REMOTE_RUN}.log" >&2
      exit 1
    fi
    sleep 12
  done
else
  colab --auth="${AUTH_MODE}" exec -s "${SESSION}" --timeout 600 -f "${REMOTE_SCRIPT}"
fi

if [[ "${S05_SETUP_ONLY:-0}" == 1 ]]; then exit 0; fi
echo "=== [5/5] Download PNGs & build Top=Storyboard / Bottom=Blender comparison board ==="
colab --auth="${AUTH_MODE}" download -s "${SESSION}" "/content/${SCENE_ID}_keyframes.zip" "${OUT_LOCAL}/${SCENE_ID}_keyframes.zip"
unzip -oq "${OUT_LOCAL}/${SCENE_ID}_keyframes.zip" -d "${OUT_LOCAL}"
python3 "${REPO_ROOT}/tools/previs_onecut/v4/make_compare_board.py" \
  --scene "${SCENE_ID}" \
  --renders-dir "${OUT_LOCAL}" \
  --out "${OUT_LOCAL}/compare_${SCENE_ID}.jpg"
echo "READY FOR VISUAL QA: ${OUT_LOCAL}/compare_${SCENE_ID}.jpg"
