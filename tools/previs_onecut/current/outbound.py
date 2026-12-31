"""第1章の船体・題字・天球と高密度の部分露光を、新画寸の同じ撮影時刻で記録する。"""
import argparse
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import require, sha
from land import ASSETS, BASE, read, expose
from optical import collect
import cues

V4 = ASSETS/"v4_retake_assets"
V5 = ASSETS/"v5_retake_assets"
V7 = ASSETS/"v7_retake_assets"
ORIGINS = {"final01": V4/"scene01/final01", "Hull01": V7/"hull/Hull01/outbound",
           "Integral02": V7/"hull/optics/Integral02", "out03": V5/"scene01/out03"}


def selection(f, layer=None):
    chapter, number, name = cues.select(f, layer)
    require(chapter == 1 and f == number and name in ORIGINS, f)
    source = ORIGINS[name]
    image = source/f"frames/{f:04}.png"
    record = read(image.with_suffix(".json"))
    require(record["frame"] == f and sha(image) == record["sha256"], image)
    setup = read(source/"settings.json")
    for key, digest in setup.get("scripts", {}).items():
        require(sha(BASE/key) == digest, key)
    if name == "out03":
        require(sha(source/"rail.json") == record["rail"], "接続レール")
        camera = record["camera"]
    else:
        camera, = [r for r in read(source/"camera.json")["rows"] if r["frame"] == f]
    extra = record.get("area")
    if name == "Integral02":
        path = source/f"area/{f:04}.json"
        require(sha(path) == extra, path)
        extra = read(path)
        require(extra["frame"] == f and sha(path.with_suffix(".exr")) == extra["sha256"], path)
    elif extra:
        require(sha(image.with_suffix(".exr")) == extra["sha256"], f)
    require(bool(extra) == (f >= 221 and name != "Hull01"), f)
    return name, source, record, camera, extra


def equipment(name, f, folder, scene):
    if name in ("Hull01", "Integral02"):
        # V7 の銀箔・翼面、上塗りと全軌道の検査は camera_probe 側で行う。
        sys.path.insert(0, str(BASE/"retake_v7/hull/optics"))
        import camera_probe
        ship, grain = camera_probe.setup(folder, scene)
        sys.path.insert(0, str(BASE/"retake_v4"))
        import camera_trace
        return ship, grain, camera_probe.silver.visibility, camera_trace

    # 仕込みと軌道は V4 の shoot.retake を共用。G344からは V5 の接続レールを付加。
    sys.path.insert(0, str(BASE/"retake_v5/scene01"))
    argv, lock = sys.argv, os.environ["MARS_SERIAL_LOCK"]
    try:
        os.environ["MARS_SERIAL_LOCK"] = os.environ["MARS_LEGACY_LOCK"]
        sys.argv = [str(BASE/"retake_v5/scene01/bridge.py"), "--", str(folder),
                    "native", f"frames:{f}", "space", "--cycles-device", "METAL"]
        import bridge
        sc, ship, config = bridge.setup()
        assert sc == scene and config["source"] == read(ORIGINS[name]/"settings.json")["source"]
        if name == "out03":
            from dual_rail import install
            controls = [read(V5/f"scene01/{n}/inputs.json") for n in ("start01", "return01")]
            assert bridge.inspect(sc) == controls[0]
            motion = install(sc, 360, controls, read(ORIGINS["final01"]/"handoff.json")["analytic"])
            assert motion == read(ORIGINS[name]/"rail.json")
        else:
            sc.cycles.samples, sc.cycles.adaptive_min_samples = (96, 16) if f >= 255 else (32, 4)
            sc.cycles.adaptive_threshold = .016 if f >= 255 else .025
        return ship, bridge.legacy.look.optics(sc), bridge.legacy.visibility, bridge.trace
    finally:
        sys.argv = argv
        os.environ["MARS_SERIAL_LOCK"] = lock


def photograph(args):
    import bpy
    import numpy as np
    f = args.frame
    name, source, record, camera, extra = selection(f, args.layer)
    sc = bpy.context.scene
    target = args.output.resolve(strict=True)/name
    target.mkdir()
    ship, grain, visibility, trace = equipment(name, f, target, sc)
    sc.frame_set(f)
    visibility(sc, f, [sc.objects[key] for key in ("Mars", "Mars_atmosphere")])
    sc.objects["title"].hide_render = f < 257
    for part in ship.children_recursive:
        if part.type in ("MESH", "LIGHT"):
            part.hide_render = f < 56
    grain(f)
    sc.view_layers[0].update()
    assert sc.cycles.samples == record["samples"] and record["motion_blur"]
    pose = trace.sample(sc, f, 360, 0)
    for key in ("camera_world", "lens_mm", "focus_m", "fstop", "exposure_ev"):
        assert np.allclose(camera[key], pose[key], rtol=0., atol=.00015), key
    assert np.allclose(record.get("ship_world", camera.get("ship_world")),
                       trace.matrix(ship.matrix_world), rtol=0., atol=.00015)
    exposure = expose(sc, pose, f, f, args.width, args.samples)
    area = None
    if extra:
        from aperture import Aperture
        area = collect(sc, Aperture(sc), extra, target/f"{f:04}.exr", args.samples)
    image = target/f"{f:04}.png"
    sc.render.filepath = str(image)
    require("FINISHED" in bpy.ops.render.render(write_still=True), image)
    row = dict(G=f, fps=30, pts=(f-1)*512, sample=(f-1)*1600,
               original=source.relative_to(BASE).as_posix(), original_frame=record["sha256"],
               layer=area, title=sc.objects["title"].hide_render is False,
               camera=pose, exposure=exposure, sha256=sha(image))
    with image.with_suffix(".json").open("x", encoding="utf-8") as out:
        json.dump(row, out, ensure_ascii=False, indent=2, allow_nan=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("chapter", type=int, choices=(1,))
    p.add_argument("width", type=int)
    p.add_argument("output", type=Path)
    p.add_argument("--samples", type=int, required=True)
    p.add_argument("--frame", type=int, required=True)
    p.add_argument("--layer", choices=["Hull01"])
    p.add_argument("--cycles-device", choices=["METAL"], required=True)
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    require(__debug__ and args.width >= 1280 and args.width % 32 == 0 and args.samples > 0, "画寸・標本数")
    require(os.environ.get("MARS_SERIAL_LOCK") == str(ASSETS/"v6_retake_assets/cycles.lock") and
            os.environ.get("MARS_LEGACY_LOCK") == str(V5/"cycles.lock"), "retake_v6/serial.py を使用")
    photograph(args)
