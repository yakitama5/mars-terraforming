"""macOS の本番描画。python3 tools/previs_onecut/previs_local.py で途中再開。"""
import fcntl
import json
import os
from pathlib import Path
import subprocess
import time

from previs_colab import digest, valid

HERE = Path(__file__).resolve().parent
ROOT = HERE / "assets/v2_gallery_models/_pipeline_runs"
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
FF = os.environ.get("FFMPEG") or (ROOT / "scene01/ffmpeg.path").read_text().strip()
COUNTS = (264, 636, 336, 432, 288, 192, 264)


def ffmpeg(*args):
    return subprocess.check_output([FF, "-nostdin", "-v", "error", "-xerror", "-y", *args])


def decode(path, count):
    data = ffmpeg("-i", path, "-f", "framemd5", "-").decode()
    rows = [line.split(",") for line in data.splitlines() if line and not line.startswith("#")]
    if ("1280x720" not in data or "1/24" not in data or
            [int(r[2]) for r in rows] != list(range(count)) or any(int(r[3]) != 1 for r in rows)):
        raise ValueError(f"映像仕様またはPTS不一致 {path}")
    path.with_suffix(".framemd5").write_text(data)
    return [r[-1].strip() for r in rows]


def render(folder, count):
    frames = folder / "metal_frames"
    source = folder / "colab_bundle" / (folder.name + ".blend")
    cmd = [BLENDER, "--factory-startup", "-b", source, "--debug-cycles",
           "--python-exit-code", "1", "-P", HERE / "previs_metal.py", "--", "--cycles-device", "METAL"]
    log = folder / "metal.log"
    print("START", folder.name, time.ctime(), flush=True)
    with log.open("a") as out:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for line in proc.stdout:
            out.write(line)
            if line.startswith("METAL_FRAME"):
                out.flush()
                frame = int(line.split()[2])
                if frame % 20 == 0 or frame in (1, 2, count):
                    print(line.strip(), time.ctime(), flush=True)
        if proc.wait():
            raise RuntimeError(log)
    text = log.read_text()
    for label in ("Path tracing on:", "Denoising on:"):
        reports = [line for line in text.splitlines() if label in line]
        if not reports or any("(Metal)" not in line for line in reports):
            raise RuntimeError(f"Metal実行未確認 {log}")
    rows = {}
    for line in (frames / "progress.jsonl").read_text().splitlines():
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        rows[row["frame"]] = row
    for i in range(1, count+1):
        png = frames / f"frame_{i:04d}.png"
        if not valid(png) or digest(png) != rows[i]["sha256"]:
            raise ValueError(png)
    return sum(row["seconds"] for row in rows.values())


def encode(folder, count, temp):
    args = ["-framerate", "24", "-start_number", "1", "-i", folder / "metal_frames/frame_%04d.png"]
    convert = "scale=out_color_matrix=bt709,format=yuv420p"
    if folder.name == "scene04":
        # 月の反射だけを12コマでなじませる。空と両端の波は当該フレームを維持。
        previous = ROOT / "scene03/metal_frames" / f"frame_{COUNTS[2]:04d}.png"
        weight = "clip((0.28-abs(X/W-0.5))*10,0,1)*clip((Y/H-0.585)*70,0,1)"
        expr = f"A+(B-A)*({weight})*(1+cos(PI*N/13))/2"
        graph = ("[0:v]format=gbrp[a];[1:v]format=gbrp[b];"
                 f"[a][b]blend=all_expr='{expr}':enable='lt(n,12)',{convert}")
        args.extend(["-framerate", "24", "-i", previous, "-filter_complex", graph])
    else:
        args.extend(["-vf", convert])
    ffmpeg(*args, "-frames:v", str(count), "-colorspace", "bt709", "-color_trc", "bt709",
           "-color_primaries", "bt709", "-c:v", "libx264", "-crf", "15", "-movflags", "+faststart", temp)


def run():
    videos, hashes, report = [], [], {}
    for n, count in enumerate(COUNTS, 1):
        folder = ROOT / f"scene{n:02d}"
        video = folder / (folder.name + "_720p24_final.mp4")
        seconds = None
        if n > 1:
            seconds = render(folder, count)
            temp = folder / "encoding.mp4"
            encode(folder, count, temp)
            temp.replace(video)
        decoded = decode(video, count)
        hashes.extend(decoded)
        videos.append(video)
        info = dict(frames=count, unique=len(set(decoded)), seconds=seconds, sha256=digest(video),
                    fps=24, resolution=[1280, 720], device="Metal" if n > 1 else "OptiX")
        report[folder.name] = info
        print("VERIFIED", folder.name, info, flush=True)
        (folder / "final_check.json").write_text(json.dumps(info, indent=2))
        # 別々に描いた12枚を確認する。終端・冒頭を含む。
        ffmpeg("-i", video, "-vf", "select='" + "+".join(
            f"eq(n,{round(i*(count-1)/11)})" for i in range(12)) + "',scale=384:216,tile=3x4",
            "-frames:v", "1", folder / "master_sheet.png")
    playlist = ROOT / "metal_playlist.txt"
    playlist.write_text("".join(f"file '{p.relative_to(ROOT)}'\n" for p in videos))
    master = ROOT / "Dear_Mars_720p24_final.mp4"
    ffmpeg("-f", "concat", "-safe", "1", "-i", playlist, "-c", "copy", "-movflags", "+faststart", master)
    if decode(master, sum(COUNTS)) != hashes:
        raise RuntimeError("結合前後で復号画像に差異あり")
    report["master"] = dict(frames=sum(COUNTS), seconds=sum(COUNTS)/24, sha256=digest(master))
    (ROOT / "master_check.json").write_text(json.dumps(report, indent=2))
    print("MASTER", master, report["master"], flush=True)


if __name__ == "__main__":
    with (ROOT / "metal.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run()
