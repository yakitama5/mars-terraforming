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
SCENE_ID = "__SCENE__"
SCENE = WORK / SCENE_ID
FRAMES = SCENE / "frames"
BLEND_SHA = "__BLEND_SHA__"
COUNT = 0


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
    assert bpy.app.version[:3] == (5,3,1)
    paths=list(bpy.utils.blend_paths(absolute=True, packed=False))
    if SCENE_ID in ("scene03","scene04"):
        ocean=scene.objects["S03_Ocean_Hero"].modifiers["Ocean"]
        assert not ocean.is_cached and not ocean.filepath
        assert paths in ([],[""])
    else:
        assert not paths
    assert all(v.packed_file and v.grids.load() and "density" in v.grids for v in bpy.data.volumes)
    assert scene.render.resolution_x==1280 and scene.render.resolution_y==720
    assert scene.render.resolution_percentage==100 and scene.frame_start==1
    scene.cycles.use_adaptive_sampling=True
    scene.cycles.use_denoising=True
    scene.cycles.denoiser="OPTIX" if backend=="OPTIX" else "OPENIMAGEDENOISE"
    scene.cycles.device = "GPU"
    scene.render.use_persistent_data = True
    log(f"{backend} {devices[0].name}")
    known = {}
    for line in (FRAMES/"progress.log").read_text().splitlines():
        fields=line.split()
        if len(fields)==3 and fields[1].startswith("frame_") and len(fields[2])==64:
            known[fields[1]]=fields[2]
    for f in range(1, COUNT+1):
        dest = FRAMES / f"frame_{f:04d}.png"
        if valid(dest) and digest(dest)==known.get(dest.name):
            continue
        scene.frame_set(f)
        temp = ROOT / (SCENE_ID + "_pending.png")
        log(f"開始 {f}/{COUNT}")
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
        raise RuntimeError(f"{FRAMES} が未マウントです")
    marker = FRAMES / "source.sha256"
    if marker.exists() and marker.read_text().strip() != BLEND_SHA:
        raise ValueError("別版のフレームが存在します")
    if not marker.exists() and any(FRAMES.glob("frame_*.png")):
        raise ValueError("連番の入力版を確認できません")
    if not marker.exists():
        marker.write_text(BLEND_SHA)
    log(f"開始 {BLEND_SHA}")
    blend = cache(SCENE/(SCENE_ID+".blend"), BLEND_SHA)
    archive = cache(WORK/"_cache"/ARCHIVE, ARCHIVE_SHA)
    blender = ROOT / ARCHIVE.removesuffix(".tar.xz") / "blender"
    if not blender.exists():
        run("tar", "-xf", archive)
    run(blender, "-b", blend, "--python-exit-code", "1", "-P", ROOT/"previs_colab.py")
    if not all(valid(FRAMES / f"frame_{f:04d}.png") for f in range(1, COUNT+1)):
        raise RuntimeError("連番未完成")
    run("ffmpeg", "-v", "error", "-xerror", "-y", "-framerate", "24", "-start_number", "1",
        "-i", FRAMES/"frame_%04d.png", "-frames:v", str(COUNT), "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p", "-colorspace", "bt709", "-color_trc", "bt709",
        "-color_primaries", "bt709", "-c:v", "libx264", "-crf", "15", "-movflags", "+faststart",
        (SCENE_ID+"_720p24_final.mp4"))


    movie = ROOT / (SCENE_ID+"_720p24_final.mp4")
    check = subprocess.check_output(["ffmpeg","-v","error","-xerror","-i",movie,"-f","framemd5","-"],text=True)
    entries=[line.split(",") for line in check.splitlines() if line and not line.startswith("#")]
    if "1280x720" not in check or "1/24" not in check or [int(r[2]) for r in entries]!=list(range(COUNT)):
        raise ValueError("結合後の寸法または時刻が不一致")
    (SCENE/"final.md5").write_text(check)
    shutil.copyfile(movie, SCENE/movie.name)
    if digest(movie) != digest(SCENE/movie.name):
        raise IOError(movie)
    log(f"完了 {movie.name} {digest(movie)}")


if __name__ == "__main__":
    if "--python-exit-code" in sys.argv:
        try:
            render()
        except Exception as exc:
            log(f"描画失敗 {exc!r}")
            raise
    else:
        try:
            main()
        except Exception as exc:
            if FRAMES.is_dir():
                log(f"停止 {exc!r}")
            raise
