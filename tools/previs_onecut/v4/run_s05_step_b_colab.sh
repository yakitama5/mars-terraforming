#!/usr/bin/env bash
# Resume an allocated Scene 5 Step B VM across preparation, review, and full render.
# Run transfer and prepare once per VM, then upload, keyframes, status,
# fetch-keyframes, full, and fetch-full. Use the same scope in every stage.
# For Cut 05, fetch-frames also retrieves the original PNGs after fetch-full.
# To prepare another Cut 05 revision in the same VM, point
# S05_CUT05_ASSET_ZIP to the verified archive from the first revision.
# After user approval, S05_PROFILE=master renders every frame at 1920x1080
# and encodes 24 fps (scope all only). Preview stays 1280x720 at 12 fps.
set -euo pipefail

stage="${1:?usage: run_s05_step_b_colab.sh STAGE [RUN] [SESSION] [all|cut05]}"
run="${2:-b01}"
session="${3:-dear-mars-s05-stepb-${run}}"
scope="${4:-all}"
[[ "$run" =~ ^[a-zA-Z0-9_-]+$ ]]
repo="$(cd "$(dirname "$0")/../../.." && pwd)"
dist="$repo/.previs_colab_dist/s05_step_b/$run"
out="$dist/out"
remote="/content/s05_step_b_$run"
mkdir -p "$dist" "$out"
colab=(colab --auth=oauth2)
baseline_zip="$repo/.previs_colab_dist/s05_step_a_glbs.zip"
asset_zip="$baseline_zip"
cuts="1 2 3 4 5 6"
preview_frames=""
first_frame=1
frame_count=210
keyframe_count=18
profile="${S05_PROFILE:-standard}"
width=1280 height=720 fps=12
case "$profile" in
  standard) ;;
  master)
    [[ "$scope" == all ]] || { echo "master supports scope all only" >&2; exit 2; }
    width=1920 height=1080 fps=24 frame_count=420
    ;;
  *) printf 'Unknown profile %s\n' "$profile" >&2; exit 2 ;;
esac
case "$scope" in
  all) ;;
  cut05)
    asset_zip="${S05_CUT05_ASSET_ZIP:-$dist/cut05-assets.zip}"
    cuts=5
    preview_frames="${S05_CUT05_PREVIEW_FRAMES:-289}" # Global time 12s; output index 145 at 12 fps.
    [[ "$preview_frames" =~ ^[0-9]+(,[0-9]+)*$ ]]
    IFS=, read -r -a preview_frame_list <<< "$preview_frames"
    first_frame=133
    frame_count=36
    keyframe_count="${#preview_frame_list[@]}"
    ;;
  *) printf 'Unknown scope %s\n' "$scope" >&2; exit 2 ;;
esac

remote_python() {
  "${colab[@]}" exec -s "$session" --timeout 300 -f "$1"
}

case "$stage" in
  transfer)
    # Reuse the verified package created by the approved Step A run.
    (cd "$repo" && shasum -a 256 -c docs/opening-previs/tripo_blender.sha256) > "$out/local-assets.sha.log"
    python3 - "$repo" "$baseline_zip" "$asset_zip" <<'PY'
import hashlib, sys, zipfile
from pathlib import Path

repo, baseline, archive = map(Path, sys.argv[1:])
assets = repo / "tools/previs_onecut/assets"
if archive != baseline:
    names = (
        "tripo_blender/s05_saturn_v_full_8k.fbx",
        "tripo_blender/s05_rocket_engines_f1.glb",
        "s05_earth_sat/onboard_cape_earth_bg.jpg",
    )
    with zipfile.ZipFile(baseline) as source, zipfile.ZipFile(archive, "w") as subset:
        for name in names:
            subset.writestr(name, source.read(name))
with zipfile.ZipFile(archive) as zipped:
    for name in zipped.namelist():
        source = assets / name
        if name == "s05_earth_sat/earth_black_marble_night_2k.jpg":
            source = assets / "planets/earth_black_marble_night_2k.jpg"
        with zipped.open(name) as packed, source.open("rb") as local:
            assert hashlib.file_digest(packed, "sha256").digest() == hashlib.file_digest(local, "sha256").digest(), name
    print(f"Verified {len(zipped.namelist())} ZIP members against the local assets")
PY
    split -b 26m -d "$asset_zip" "$dist/$scope-asset-part-"
    for part in "$dist"/"$scope"-asset-part-*; do
        "${colab[@]}" upload -s "$session" "$part" "/content/${part##*/}"
    done
    ;;
  prepare)
    asset_sha="$(shasum -a 256 "$asset_zip" | cut -d' ' -f1)"
    cat > "$dist/prepare.py" <<PY
import hashlib, subprocess, zipfile
from pathlib import Path

print(subprocess.check_output(
    ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv"], text=True
), flush=True)
content = Path("/content")
archive = content / "s05_step_b_$scope-assets.zip"
parts = sorted(content.glob("$scope-asset-part-*"))
if parts:
    with archive.open("wb") as merged:
        for part in parts:
            merged.write(part.read_bytes())
with archive.open("rb") as stream:
    digest = hashlib.file_digest(stream, "sha256").hexdigest()
assert digest == "$asset_sha", digest
with zipfile.ZipFile(archive) as zipped:
    zipped.extractall(content)
for part in parts:
    part.unlink()
print("Asset ZIP SHA-256", digest, flush=True)
Path("$remote").mkdir(parents=True, exist_ok=True)
PY
    remote_python "$dist/prepare.py" | tee "$out/prepare.log"
    "${colab[@]}" upload -s "$session" "$repo/tools/previs_onecut/colab/bootstrap_blender.sh" /content/s05_step_b_bootstrap.sh
    cat > "$dist/bootstrap.py" <<'PY'
import subprocess
from pathlib import Path
blender = Path("/opt/blender-4.5/blender")
if not blender.is_file():
    subprocess.run(["bash", "/content/s05_step_b_bootstrap.sh", "4.5.18", str(blender.parent), "/tmp/blender_cache"], check=True)
version = subprocess.check_output([str(blender), "--version"], text=True)
assert version.splitlines()[0].startswith("Blender 4.5.18"), version
print(version, flush=True)
subprocess.run(["ffmpeg", "-version"], stdout=subprocess.DEVNULL, check=True)
PY
    remote_python "$dist/bootstrap.py" | tee "$out/blender.log"
    ;;
  upload)
    python3 - "$repo" "$dist/code.zip" <<'PY'
import sys, zipfile
from pathlib import Path
root, archive = map(Path, sys.argv[1:])
with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zipped:
    for file in sorted((root / "tools/previs_onecut/v4").glob("*.py")):
        zipped.write(file, file.relative_to(root))
    manifest = root / "docs/opening-previs/tripo_blender.sha256"
    zipped.write(manifest, manifest.relative_to(root))
PY
    git -C "$repo" rev-parse HEAD > "$out/source.txt"
    shasum -a 256 "$dist/code.zip" >> "$out/source.txt"
    "${colab[@]}" upload -s "$session" "$dist/code.zip" "$remote/code.zip"
    ;;
  keyframes|full)
    cat > "$dist/job.sh" <<SH
#!/usr/bin/env bash
set -euo pipefail
cd "$remote"
trap 'echo \$? > "$stage.exit"' EXIT
unzip -oq code.zip -d workspace
mkdir -p frames
export PYTHONUNBUFFERED=1
for cut in $cuts; do
    echo "Scene 5 Step B $run cut \$cut ($stage)"
    args=(--skip-existing)
    if [[ "$stage" == keyframes ]]; then
        if [[ -n "$preview_frames" ]]; then
            args+=(--frames "$preview_frames")
        else
            args+=(--keyframes)
        fi
    fi
    /opt/blender-4.5/blender --background --factory-startup --python-exit-code 1 \\
        --python workspace/tools/previs_onecut/v4/s05_step_b.py -- \\
        --cut "\$cut" --profile $profile --samples "${S05_PREVIEW_SAMPLES:-12}" \\
        --device "${S05_CYCLES_DEVICE:-CUDA}" --denoiser "${S05_DENOISER:-OPENIMAGEDENOISE}" \\
        --tripo-dir /content/tripo_blender --sha-file workspace/docs/opening-previs/tripo_blender.sha256 \\
        --out "\$PWD/frames" "\${args[@]}"
done
if [[ "$stage" == keyframes ]]; then
    (cd frames && zip -0 -q ../keyframes.zip f*.png cut*.json)
else
    test "\$(find frames -name 'f*.png' | wc -l)" -eq $frame_count
    ffmpeg -hide_banner -loglevel error -y -framerate $fps -start_number $first_frame -i frames/f%04d.png -frames:v $frame_count \\
        -vf 'scale=out_color_matrix=bt709,format=yuv420p' -c:v libx264 -preset medium -crf 17 \\
        -colorspace bt709 -color_primaries bt709 -color_trc iec61966-2-1 -color_range tv \\
        -movflags +faststart scene5_step_b_$run.mp4
    (cd frames && sha256sum f*.png) > frames.sha256
    (cd frames && zip -q ../motion.zip cut*.json)
    ffprobe -v error -count_frames -show_streams -show_format -of json scene5_step_b_$run.mp4 > ffprobe.json
    ffmpeg -y -v error -i scene5_step_b_$run.mp4 -map 0:v:0 -f framemd5 decoded.framemd5
fi
sha256sum "$([[ "$stage" == keyframes ]] && echo keyframes.zip || echo "scene5_step_b_$run.mp4")" > "$stage.sha256"
SH
    "${colab[@]}" upload -s "$session" "$dist/job.sh" "$remote/$stage.sh"
    cat > "$dist/launch.py" <<PY
import os, subprocess
from pathlib import Path
path = Path("$remote")
pid_file = path / "$stage.pid"
if pid_file.exists() and not (path / "$stage.exit").exists():
    os.kill(int(pid_file.read_text()), 0)
    raise SystemExit("Job already running; use status")
(path / "$stage.exit").unlink(missing_ok=True)
with (path / "$stage.log").open("wb") as log:
    child = subprocess.Popen(["bash", str(path / "$stage.sh")], stdin=subprocess.DEVNULL,
                             stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
pid_file.write_text(str(child.pid))
print("Started $stage PID", child.pid)
PY
    remote_python "$dist/launch.py"
    ;;
  status)
    cat > "$dist/status.py" <<PY
import collections
from pathlib import Path
path = Path("$remote")
print("PNG frames:", len(list((path / "frames").glob("f*.png"))))
for stage in ("keyframes", "full"):
    for suffix in ("pid", "exit", "sha256", "log"):
        file = path / f"{stage}.{suffix}"
        if file.exists():
            with file.open() as stream:
                print(file.name, "".join(collections.deque(stream, maxlen=12)))
PY
    remote_python "$dist/status.py"
    ;;
  fetch-keyframes|fetch-full)
    phase="${stage#fetch-}"
    product=keyframes.zip
    if [[ "$phase" == full ]]; then
        product="scene5_step_b_$run.mp4"
        for file in frames.sha256 motion.zip ffprobe.json decoded.framemd5; do
            "${colab[@]}" download -s "$session" "$remote/$file" "$out/$file"
        done
        unzip -oq "$out/motion.zip" -d "$out/motion"
    fi
    for file in "$phase.exit" "$phase.log" "$phase.sha256" "$product"; do
        "${colab[@]}" download -s "$session" "$remote/$file" "$out/$file"
    done
    test "$(cat "$out/$phase.exit")" = 0
    (cd "$out" && shasum -a 256 -c "$phase.sha256")
    if [[ "$phase" == keyframes ]]; then
        unzip -tq "$out/$product"
        unzip -oq "$out/$product" -d "$out/keyframes"
        test "$(find "$out/keyframes" -name 'f*.png' | wc -l | tr -d ' ')" -eq "$keyframe_count"
    else
        python3 - "$out" "$frame_count" "$width" "$height" "$fps" <<'PY'
import json, sys
from pathlib import Path

out = Path(sys.argv[1])
count, width, height, fps = map(int, sys.argv[2:])
probe = json.loads((out / "ffprobe.json").read_text())
video, = probe["streams"]
assert (video["width"], video["height"]) == (width, height), video
assert video["avg_frame_rate"] == f"{fps}/1" and int(video["nb_read_frames"]) == count, video
assert float(video["duration"]) == count / fps, video
assert video["color_space"] == "bt709" and video["color_range"] == "tv", video
rows = (out / "decoded.framemd5").read_text().splitlines()
assert f"#tb 0: 1/{fps}" in rows, rows[:10]
frames = [line.split(",") for line in rows if line and not line.startswith("#")]
assert [int(row[2]) for row in frames] == list(range(count)), "PTS are not contiguous"
assert all(int(row[3]) == 1 for row in frames), "Frame durations vary"
unique = len({row[-1].strip() for row in frames})
print(f"Decoded frames: {len(frames)}; unique: {unique}")
PY
    fi
    ;;
  fetch-frames)
    [[ "$scope" == cut05 ]]
    cat > "$dist/package-frames.py" <<PY
import hashlib, zipfile
from pathlib import Path

path = Path("$remote")
frames = sorted((path / "frames").glob("f*.png"))
assert [f.name for f in frames] == [f"f{n:04d}.png" for n in range($first_frame, $first_frame + $frame_count)]
hashes = []
for number, start in enumerate(range(0, len(frames), 12), 1):
    archive = path / f"frames-{number}.zip"
    with zipfile.ZipFile(archive, "w") as bundle:
        for frame in frames[start:start + 12]:
            bundle.write(frame, frame.name)
    hashes.append(f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}")
(path / "frames-zip.sha256").write_text("\n".join(hashes) + "\n")
PY
    remote_python "$dist/package-frames.py"
    for file in frames-1.zip frames-2.zip frames-3.zip frames-zip.sha256; do
        "${colab[@]}" download -s "$session" "$remote/$file" "$out/$file"
    done
    (
        cd "$out"
        shasum -a 256 -c frames-zip.sha256
        for archive in frames-{1,2,3}.zip; do
            unzip -oq "$archive" -d frames
        done
        cd frames
        shasum -a 256 -c ../frames.sha256
    )
    ;;
  *)
    printf 'Unknown stage %s\n' "$stage" >&2
    exit 2
    ;;
esac
