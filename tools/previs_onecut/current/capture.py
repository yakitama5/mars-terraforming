"""採用セットと上映時計を保ち、指定コマまたは各章の代表コマを新しい画寸で再撮影する。"""
import argparse
from functools import lru_cache
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import adoption
from cues import SECONDARY, bed_required, select
from kit import require, sha

BASE = Path(__file__).resolve().parents[1]
ASSETS = BASE / "assets"
BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
SCENES = (
    "v2_gallery_models/_pipeline_runs/scene01/colab_bundle/scene01.blend",
    "v4_retake_assets/scene02/motion01/stage.blend",
    "v4_retake_assets/scene03/motion01/land.blend",
    "v4_retake_assets/scene03/motion01/land.blend",
    "v4_retake_assets/scene03/motion01/land.blend",
    "v2_gallery_models/_pipeline_runs/scene06/colab_bundle/scene06.blend",
    "v2_gallery_models/_pipeline_runs/scene06/colab_bundle/scene06.blend",
)
CLOCK = (105, 820, 1288, 1634, 2232, 2476, 2870)
UNIT = ("orbit", "land", "land", "land", "flight", "flight", "orbit")


def local_tools():
    # 複数章の旧モジュールは読み込み時点でこれを参照する。実行機で解決する。
    location = ASSETS / "v2_gallery_models/_pipeline_runs/scene01/ffmpeg.path"
    require(location.resolve() == location and location.parent.is_dir(), location)
    # 書庫には端末固有のパスを入れない。作業途中で別の端末へ移した場合も、
    # ここで生成した設定だけを対象にする。既存の手動設定は自動変更しない。
    local = ASSETS / "current" / "runtime"
    require(local.resolve() == local, local)
    previous = None
    if location.exists():
        require(location.is_file(), location)
        if shutil.which(location.read_text().strip()):
            return
        previous = sha(location)
        copy = local/(previous+".path")
        require(copy.is_file() and copy.resolve()==copy and sha(copy)==previous,
                f"手動で指定した FFmpeg の場所を確認 {location}")
    ff = shutil.which("ffmpeg")
    require(ff and Path(ff).is_absolute(), "PATH に ffmpeg を用意する")
    local.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=local) as tmp:
        path = Path(tmp)/"ffmpeg.path"
        path.write_text(ff+"\n")
        digest = sha(path)
        saved = local/(digest+".path")
        if not saved.exists():
            path.rename(saved)
        require(saved.resolve()==saved and sha(saved)==digest, saved)
        shutil.copyfile(saved, path)
        if previous is None:
            try:
                os.link(path,location)
            except FileExistsError:
                require(location.resolve()==location and sha(location)==digest, location)
        else:
            require(location.resolve()==location and sha(location)==previous, location)
            path.replace(location)
    require(location.is_file() and shutil.which(location.read_text().strip()), location)


def locks():
    # 旧撮影器は空のロックも読取で開く。別の端末の実行ログを移さない。
    for n in (5, 6):
        f = ASSETS / f"v{n}_retake_assets/cycles.lock"
        require(f.parent.is_dir() and not f.is_symlink(), f)
        try:
            f.open("xb").close()
        except FileExistsError:
            require(f.is_file(), f)


def driver(chapter, frame, layer=None):
    unit = UNIT[chapter-1]
    if chapter == 1 and (layer or not 61 <= frame <= 213):
        unit = "outbound"
    if chapter == 7 and (layer or not 185 <= frame <= 419):
        unit = "returning"
    if (chapter == 2 and (layer or not 371 <= frame <= 556)) or (chapter == 3 and frame < 103 and not layer):
        unit = "prairie"
    if layer == "Bed01":
        unit = "bed"
    return f"current/{unit}.py"


def command(chapter, width, samples, folder, frame, layer=None):
    script = driver(chapter, frame, layer)
    args = [str(chapter), str(width), str(folder), "--samples", str(samples), "--frame", str(frame)]
    if layer:
        if layer == "ClearMoon":
            args[-2:] = ["--clear-moon"]
        else:
            args.extend(["--layer", layer])
    # 旧launch04にある制作機固有の実行パスとGPU名を引き継がず、実機のMetalとOIDNを検査する。
    blender = shutil.which("blender") or BLENDER
    require(Path(blender).is_file(), "Blender 5.3.1をPATHに追加")
    if chapter not in (5, 6):
        args.extend(["--cycles-device", "METAL"])
    return [sys.executable, "-B", "retake_v6/serial.py", blender, "--factory-startup",
            "--disable-autoexec", "-b", str(ASSETS / SCENES[chapter-1]), "--debug-cycles",
            "--python-exit-code", "1", "-P", "current/hardware.py", "-P", script, "--", *args]


def request(g, layer):
    if layer == "ClearMoon":
        require(g == 1208, "雲を外した月面は第3章F124、上映G1208のみ")
        return 3, 124, layer
    if layer == "Bed01":
        require(bed_required(g), "旧土煙の差分を必要とするG902〜1166のみ")
        return select(g)[0], g, layer
    return select(g, layer)


@lru_cache(maxsize=8)
def digest(path, version):
    """1GBを超すセットを毎コマ読み直さず、更新された場合は改めて全体を調べる。"""
    return sha(path)


def checked_set(scene, settings):
    name = SCENES[scene-1]
    path = ASSETS/name
    require(path.resolve() == path and path.is_file(), path)
    info = path.stat()
    value = digest(path, (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns))
    require(settings.get(name) == value, f"撮影原板に変更があります {name}。原板と作業用の別名を確認")
    return value


def shot(current, width, samples, folder, layer, software, originals):
    source_stamp = adoption.reference(current, layer)
    chapter, frame, take = request(current, layer)
    g = current if current < 1231 else current-1320
    signature = checked_set(chapter, originals)
    folder.mkdir(exist_ok=False)
    print(f"第{chapter}章 G{current} {width} × {width*9//16}", flush=True)
    args = command(chapter, width, samples, folder, frame, layer)
    log = folder / "capture.log"
    with log.open("x") as out:
        status = subprocess.run(args, cwd=BASE, stdout=out, stderr=subprocess.STDOUT)
    require(status.returncode == 0, f"撮影失敗 {log}")
    source = log
    messages = source.read_text(errors="replace").splitlines()
    banner = f"Blender {software['version']} (hash {software['build']} "
    require(any(banner in line for line in messages), f"Blender の実行版が異なります {source}")
    require(adoption.reference(current, layer) == source_stamp and checked_set(chapter, originals) == signature,
            f"撮影中に原撮またはセットが変更されました G{current}")
    devices = [json.loads(line.removeprefix("CURRENT_METAL ")) for line in messages
               if line.startswith("CURRENT_METAL ")]
    require(len(devices)==1 and isinstance(devices[0],str) and devices[0], f"実機の選択 {log}")
    for key in ("Path tracing on:", "Denoising on:"):
        lines = [x for x in messages if key in x]
        require(lines and all("(Metal)" in x for x in lines), f"{key} {source}")
    require(any("Type: OpenImageDenoise" in x for x in messages), source)
    require(not any(("Image file" in x and "does not exist" in x)
                    or "ERROR Failed to load" in x for x in messages), source)
    images = []
    support = {}
    if layer == "Bed01":
        proof = json.loads((folder/f"{current:04}.json").read_text())
        for key, file in (("blades",f"{current:04}.npz"), ("before","before.png")):
            if key == "before" and current < 1082:
                require(proof[key] is None, key)
                continue
            support[file] = sha(folder/file)
            require(support[file] == proof[key], file)
    for p in sorted(folder.rglob("*.png")):
        if p.name in support:
            continue
        with p.open("rb") as f:
            b = f.read(24)
        if b[:8] == b"\x89PNG\r\n\x1a\n" and (int.from_bytes(b[16:20], "big"),
                int.from_bytes(b[20:24], "big")) == (width, width*9//16):
            images.append(dict(file=p.relative_to(folder).as_posix(), sha256=sha(p)))
    require(images, f"指定画寸の原画がありません {folder}")
    row = dict(chapter=chapter, G=current, before=g, take=take, secondary=bool(layer), exposure=frame, fps=30, sample=(current-1)*1600,
               frame_pts=(current-1)*512, resolution=[width, width*9//16], samples=samples,
               blend=SCENES[chapter-1], sha256=signature, frames=images, metal=True, oidn=True,
               reference=source_stamp, software=software, hardware=devices[0])
    if support:
        row["support"] = support
    (folder/"check.json").write_text(json.dumps(row, ensure_ascii=False, indent=2) + "\n")
    print(f"第{chapter}章 原画 {len(images)}枚、Metal・OIDN確認", flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("take", help="assets/current 配下に作る新しいフォルダ名")
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--samples", type=int, default=8)
    picks = p.add_mutually_exclusive_group()
    picks.add_argument("--chapter", type=int, choices=range(1, 8), nargs="+", help="指定した章の代表コマ")
    picks.add_argument("--spec", help="連続・複数範囲の現行G。例 2608..2610,2749")
    picks.add_argument("--frames", type=int, nargs="+", help="再撮影する現行上映Gのリスト")
    p.add_argument("--layer", choices=sorted({row[-1] for row in SECONDARY} | {"ClearMoon", "Bed01"}),
                   help="主露光と同じ上映Gに重ねる別テイク。--frames か --spec と併用")
    p.add_argument("--resume", action="store_true", help="同じ撮影指示で完了済みのコマを照合し、続きから再開")
    p.add_argument("--plan", action="store_true", help="撮影するテイクと露光時刻の確認のみ")
    args = p.parse_args()
    require(__debug__ and args.width >= 1280 and args.width % 32 == 0 and args.samples > 0,
            "幅は1280以上32単位、標本数は1以上。検査を有効にする")
    require(args.take.isascii() and args.take.isidentifier() and not args.take.startswith("_"),
            "新規名は英字から始まる半角英数字と下線")
    if args.spec is not None:
        sys.path.insert(0, str(BASE/"retake_v9"))
        import clock9
        args.frames = clock9.frames(args.spec, 1, clock9.N)
    numbers = args.frames or [g if g <= 1230 else g+1320
                              for g in (CLOCK[c-1] for c in args.chapter or range(1, 8))]
    require(args.frames or not args.layer, "--layer には --frames か --spec が必要")
    require(len(set(numbers)) == len(numbers), "上映Gの重複")
    for g in numbers:
        chapter, frame, name = request(g, args.layer)
        print(f"G{g}　{chapter}章 {name} {'p' if chapter == 5 and frame >= 195 else 'F'}{frame}　{SCENES[chapter-1]}")
    if args.plan:
        return
    dest = ASSETS / "current" / args.take
    require(dest.resolve() == dest, "出力先がリンク")
    locks()
    local_tools()
    import progress
    settings = dict(width=args.width, samples=args.samples, layer=args.layer, frames=numbers,
                    individual=bool(args.frames), code=progress.scripts(), software=progress.blender(),
                    tools=progress.development(), edition=progress.edition())
    originals = json.loads((ASSETS/"current/edit.json").read_text())["originals"]
    with progress.session(dest, settings, args.resume):
        for g in numbers:
            require(progress.edition()==settings["edition"],"原撮中に編集表が変わりました")
            chapter, _, _ = request(g, args.layer)
            name = f"G{g:04}" if args.frames else f"scene{chapter:02}"
            folder = dest/name
            if folder.exists():
                require(args.resume,folder)
                progress.intact(folder,g,args.width,args.samples,checked_set(chapter, originals),
                                adoption.reference(g,args.layer),settings['software'])
                print(f"G{g} 完了分の一致を確認",flush=True)
                continue
            with progress.pending(folder) as stage:
                shot(g,args.width,args.samples,stage,args.layer,settings['software'],originals)
                require(progress.edition()==settings["edition"],"原撮中に編集表が変わりました")
                progress.seal(stage)


if __name__ == "__main__":
    main()
