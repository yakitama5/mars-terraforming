"""Drive をマウント後、Colab GPU セルで本ファイルを実行。"""
from pathlib import Path
import subprocess
import sys
import hashlib
import shutil
import datetime

ARCHIVE = "blender-5.3.1-linux-x64.tar.xz"
ARCHIVE_SHA = "32949925325bb85ee4273ea4c05841aa7abad81c5549c1543409f6824bc182fe"
ROOT = Path("/content")
WORK = ROOT / "drive/MyDrive/21.App/Dear Mars/RenderWork"
SCENE = WORK / "scene01"
FRAMES = SCENE / "frames"
BLEND_SHA = "a5f08ad2c070d053f8300ac9a1448dc709032179591c58fb6a431c61b48f532c"
COUNT = 264


def log(message):
    with (FRAMES / "progress.log").open("a") as stream:
        print(datetime.datetime.now(datetime.timezone.utc).isoformat(), message, file=stream)


def digest(path):
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024**2), b""):
            sha.update(block)
    return sha.hexdigest()


def cache(source, expected):
    dest = ROOT / source.name
    if not dest.exists() or digest(dest) != expected:
        shutil.copyfile(source, dest)
        if digest(dest) != expected:
            raise ValueError(source)
    return dest


def valid(path):
    if not path.is_file() or path.stat().st_size < 64:
        return False
    with path.open("rb") as stream:
        header = stream.read(24)
        stream.seek(-12, 2)
        return (header.startswith(b"\x89PNG\r\n\x1a\n") and
                header[16:] == bytes.fromhex("00000500000002d0") and
                stream.read() == bytes.fromhex("0000000049454e44ae426082"))


def render():
    import bpy
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
        except TypeError:
            continue
        devices = [d for d in prefs.devices if d.type == backend]
        if devices:
            for device in prefs.devices:
                device.use = device.type == backend
            print(backend, [d.name for d in devices], flush=True)
            break
    else:
        raise RuntimeError("Cycles GPU が見つかりません")
    scene = bpy.context.scene
    assert scene.render.engine == "CYCLES" and scene.render.fps == 24 and scene.frame_end == COUNT
    scene.cycles.device = "GPU"
    scene.render.use_persistent_data = True
    log(f"{backend} {devices[0].name}")
    for f in range(1, COUNT+1):
        dest = FRAMES / f"frame_{f:04d}.png"
        if valid(dest):
            continue
        scene.frame_set(f)
        temp = ROOT / "pending.png"
        scene.render.filepath = str(temp)
        bpy.ops.render.render(write_still=True)
        if not valid(temp):
            raise RuntimeError(temp)
        pending = FRAMES / "pending.png"
        shutil.copyfile(temp, pending)
        if digest(temp) != digest(pending):
            raise IOError(pending)
        pending.replace(dest)
        log(f"{dest.name} {digest(temp)}")


def run(*cmd):
    subprocess.run(cmd, cwd=ROOT, check=True)


def main():
    run("nvidia-smi", "--query-gpu=name,memory.total", "--format=csv")
    if not FRAMES.is_dir():
        raise RuntimeError("RenderWork/scene01/frames が未マウントです")
    marker = FRAMES / "source.sha256"
    if marker.exists() and marker.read_text().strip() != BLEND_SHA:
        raise ValueError("別版のフレームが存在します")
    marker.write_text(BLEND_SHA)
    log(f"開始 {BLEND_SHA}")
    blend = cache(SCENE/"scene01.blend", BLEND_SHA)
    archive = cache(WORK/ARCHIVE, ARCHIVE_SHA)
    blender = ROOT / ARCHIVE.removesuffix(".tar.xz") / "blender"
    if not blender.exists():
        run("tar", "-xf", archive)
    run(blender, "-b", blend, "--python-exit-code", "1", "-P", ROOT/"scene1_colab.py")
    if not all(valid(FRAMES / f"frame_{f:04d}.png") for f in range(1, COUNT+1)):
        raise RuntimeError("連番未完成")
    run("ffmpeg", "-v", "error", "-xerror", "-y", "-framerate", "24", "-start_number", "1",
        "-i", FRAMES/"frame_%04d.png", "-frames:v", str(COUNT), "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p", "-colorspace", "bt709", "-color_trc", "bt709",
        "-color_primaries", "bt709", "-c:v", "libx264", "-crf", "15", "-movflags", "+faststart",
        "scene01_720p24_final.mp4")


    movie = ROOT / "scene01_720p24_final.mp4"
    shutil.copyfile(movie, SCENE/movie.name)
    if digest(movie) != digest(SCENE/movie.name):
        raise IOError(movie)
    log(f"完了 {movie.name} {digest(movie)}")


if __name__ == "__main__":
    if "--python-exit-code" in sys.argv:
        render()
    else:
        try:
            main()
        except Exception as exc:
            if FRAMES.is_dir():
                log(f"停止 {exc!r}")
            raise
