"""草原の深度・照明・投槍のシャッター内の像を、評価済みメッシュから再計測する。"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
CURRENT = Path(__file__).resolve().parent
BASE = CURRENT.parent
LEGACY = BASE/"retake_v8/landscape"
sys.path[:0] = [str(CURRENT), str(LEGACY), str(BASE/"retake_v9")]
from kit import require, sha


def measure():
    """Blender側。Cycles撮影はせず、Blenderで変形した実頂点とシャッター前後の行列を受け取る。"""
    import measure as rig
    task = Path(sys.argv[sys.argv.index("--")+1])
    settings = json.loads(task.read_text())
    w = settings["width"]
    rig.W, rig.H = w, w*9//16
    rig.ROOT = task.parents[1]
    rig.OUT = rig.ROOT/"projection"
    if settings["name"] != "shutter":
        rig.main()
        return
    import shutter
    original = shutter.extent
    scale = w/1280
    if scale != 1:
        def extent(points, lens):
            # 可視域は角度、サンプル数は新しい画素での移動幅から決める。
            xy, mask = original(points, lens/scale)
            return xy*scale, mask
        shutter.extent = extent
    shutter.main()


def compare(file, source, group):
    """同じ720pの再計測を診断する。深度・物体番号・露光の面積分率は完全一致が必要。"""
    import numpy as np
    deltas = {}
    with np.load(file, allow_pickle=False) as camera, np.load(source, allow_pickle=False) as adopted:
        require(set(camera.files) == set(adopted.files), file)
        for key in camera.files:
            a, b = camera[key], adopted[key]
            require(a.shape == b.shape and a.dtype == b.dtype, file)
            if np.array_equal(a, b):
                continue
            if group == "shutter":
                require(key == "exposure" and a.shape[-1] == 2 and np.array_equal(a[...,0], b[...,0]),
                        f"投槍の被覆が変化 {file}")
                a, b = a[...,1], b[...,1]
            else:
                require(key == "light", f"地形か遮蔽が変化 {file}")
            require(a.dtype == np.uint8, file)
            diff = np.abs(a.astype(np.int16)-b)
            deltas[key] = dict(changed=int(np.count_nonzero(diff)), peak=int(diff.max()))
    return deltas


def within_limit(deltas):
    # 720pで計測された照明差だけを独立に検査。採用時の深度は置換しない。
    return all(note["changed"] <= 8 and note["peak"] <= 2 for note in deltas.values())


def take(folder, group, frames, width, lib, original):
    import plates as p
    root = folder/("shutter" if group == "shutter" else "projection")
    files = ["project.cpp", "measure.py"]
    if group in ("exit", "dusk"):
        files.append("tail.py")
    if group == "shutter":
        files.append("shutter.py")
    blend = p.V4/("scene03/motion01/land.blend" if group == "dusk" else "scene02/motion01/stage.blend")
    recipe = {s: sha(LEGACY/s) for s in files}
    config = dict(name=group, width=width, library=lib.name, source=sha(blend), rows=[], code=recipe)
    job = root/(group+".json")
    reference = {}
    for g in frames:
        path = p.record(g)
        camera = p.read(path)["camera"]
        stage = camera.get("stage", camera["frame"])
        ref = p.read(original/root.name/f"{g:04}.json")
        require(ref["G"] == g and ref["camera"] == sha(path), g)
        if group == "shutter":
            require(ref["recipe"] == recipe, group)
        else:
            require(ref["source"] == config["source"] and ref["code"] == recipe
                    and abs(ref["stage"]-stage) < .0001, g)
        reference[g] = ref
        config["rows"].append(dict(G=g, camera=camera, stage=stage, reference=ref["camera"]))
    p.save(job, config)
    blender = shutil.which("blender") or "/Applications/Blender.app/Contents/MacOS/Blender"
    cmd = [blender, "--factory-startup", "--disable-autoexec", "-b", str(blend), "-t", "3",
           "--python-exit-code", "1"]
    if "tail.py" in files:
        cmd.extend(["-P", LEGACY/"tail.py"])
    cmd.extend(["-P", Path(__file__).resolve(), "--", job])
    log = job.with_suffix(".log")
    with log.open("x") as stream:
        rc = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT).returncode
    require(rc == 0, f"計測失敗 {log}")
    key = "sha" if group == "shutter" else "pass_sha"
    checks = []
    for g in frames:
        receipt = root/f"{g:04}.json"
        row = p.read(receipt)
        ref = reference[g]
        require(row["G"] == g and row["camera"] == ref["camera"]
                and row[key] == sha(receipt.with_suffix(".npz")), g)
        if group != "shutter":
            require(row["counts"] == ref["counts"] and abs(row["replay_delta"]) < .0002, g)
        delta = {}
        if width == 1280 and row[key] != ref[key]:
            before = original/root.name/f"{g:04}.npz"
            require(sha(before) == ref[key], before)
            delta = compare(receipt.with_suffix(".npz"), before, group)
        checks.append(dict(G=g, sha256=row[key], same=row[key] == ref[key], difference=delta,
                           count=row.get("count"), error=row.get("center_error")))
    print(group, len(checks), "採用計測と一致", sum(r["same"] for r in checks), flush=True)
    return checks


def prepare(folder, frames, width, strict=False):
    import depth
    import plates as p
    require(__debug__ and width >= 1280 and not width%32, "幅は1280以上32単位")
    require(not strict or width == 1280, "--strict は1280×720の採用計測との照合専用")
    folder = folder.absolute()
    require(folder.resolve() == folder and not folder.exists(), folder)
    require(frames and all(578 <= g <= 1187 for g in frames), "G578〜1187")
    source = p.OUT
    p.OUT = folder
    try:
        engine = p.library("project.cpp")
        groups = {**depth.GROUPS, "shutter": (927, 1079, [])}
        result = {}
        for group, (start, end, _) in groups.items():
            batch = [g for g in frames if start <= g <= end]
            if batch:
                result[group] = take(folder, group, batch, width, engine, source)
        p.save(folder/"report.json", dict(width=width, height=width*9//16, fps=30,
                                         script=sha(__file__), strict=strict, checks=result))
        if width == 1280:
            changed = [a for group in result.values() for a in group if not a["same"]]
            if changed:
                print(f"採用時の計測と異なるファイル {len(changed)}件。照明差は report.json を参照")
            require(all(within_limit(a["difference"]) for a in changed), "採用時と照明の差が大きい")
            require(not strict or not changed, "原寸での深度・露光の差")
    finally:
        p.OUT = source


if __name__ == "__main__":
    if "bpy" in sys.modules:
        measure()
    else:
        import clock9
        p = argparse.ArgumentParser(description=__doc__)
        p.add_argument("output", type=Path)
        p.add_argument("frames", help="現行G578〜1187、連続範囲の指定も可能")
        p.add_argument("--width", type=int, default=1280)
        p.add_argument("--strict", action="store_true", help="照明の丸めも含め、元の計測ファイルに一致させる")
        args = p.parse_args()
        prepare(args.output, clock9.frames(args.frames, 578, 1187), args.width, args.strict)
