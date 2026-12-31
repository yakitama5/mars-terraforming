"""別テイクの撮影と現像。仮撮影は撮影票・現像票と無音の2本を残す。"""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from clock9 import HERE, INPUT, LAST, OUT, START, check, load, save, sha


def expose(take, cut, spec, samples, width, log, *options):
    blender = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
    check(Path(blender).is_file(), "Blender 5.3.1をPATHに追加")
    cmd = ["python3", "-B", "retake_v6/serial.py", blender, "--background",
           "--factory-startup", "--python-exit-code", "1", "--python",
           "retake_v9/shoot.py", "--", take.name, str(cut), spec, "--samples",
           str(samples), "--width", str(width), *options]
    print(f"撮影 {cut:02} {spec} {samples} spp", flush=True)
    with log.open("x") as dest:
        subprocess.run(cmd, cwd=HERE.parent, stdout=dest, stderr=subprocess.STDOUT, check=True)


def verify(take, g, width):
    path = take/f"camera/{g}.json"
    card = load(path)
    stamp = card["stamp"]
    check(card["G"]==g and stamp["width"]==width and card["raw"]==sha(take/f"raw/{g}.png"),
          f"原撮 G{g}")
    check(all(sha(HERE/file)==v for file,v in stamp["recipe"].items()),f"セット G{g}")
    check(all(sha(INPUT/(name+".json"))==v for name,v in stamp["inputs"].items()),f"入力 G{g}")
    return sha(path)


def process(take, source, dest, picks, jobs):
    import develop
    develop.run(take.name, take.name, picks, jobs)
    file = f"{picks[0]}_{picks[-1]}.json"
    data = load(take/file)
    check(all(sha(take/f"plates/{g}.png")==entry["sha256"] and
              entry["rgb"]==load(take/f"camera/{g}.json")["raw"]
              for g,entry in zip(picks,data["frames"],strict=True)),file)
    data["input"] = source.name
    save(dest/file,data)


def proof(tag):
    from screen import make_proof
    source, dest = OUT/("Proof"+tag), OUT/("Rush"+tag)
    check(not source.exists() and not dest.exists(), "出力済み。テイク名を変更")
    check(shutil.disk_usage(OUT).free>1_000_000_000, "仮撮影の空き領域")
    source.mkdir()
    dest.mkdir()
    picks = list(range(START[4],LAST+1))
    with tempfile.TemporaryDirectory(prefix="Exposure",dir=OUT) as folder:
        take = Path(folder)
        for cut in (5,6,7):
            expose(take,cut,"all",36,640,source/f"{cut:02}.log","--full-mesh")
        # 接眼ガラスの内側も本番用の地形で撮影。編集点を挟んだ11コマ分の控え。
        receipts = {g:verify(take,g,640) for g in picks}
        extension = {g:verify(take/"objective",g,640) for g in range(2000,2011)}
        process(take,source,dest,picks,3)
        make_proof(take.name)
        (take/"camera").rename(source/"camera")
        (source/"objective").mkdir()
        (take/"objective/camera").rename(source/"objective/camera")
        movies = {}
        for name in ("Discovery.mp4","Return.mp4"):
            (take/name).rename(dest/name)
            movies[name] = sha(dest/name)
        save(source/"receipts.json",dict(camera=receipts,objective=extension,movies=movies))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["proof"])
    parser.add_argument("tag")
    args = parser.parse_args()
    check(re.fullmatch(r"[a-zA-Z][a-zA-Z0-9_-]*",args.tag), "テイク名")
    if args.action == "proof":
        proof(args.tag)


if __name__ == "__main__":
    main()
