"""星影・草原の降下と追走、夕景を採用済みの時刻から直接露光する。"""
import argparse
import os
from pathlib import Path
import runpy
import shutil
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from land import ASSETS, BASE, V6, at_shutter, expose, read, sha, sky_map
from kit import require
import cues

V4 = ASSETS/"v4_retake_assets"
V5 = ASSETS/"v5_retake_assets"
RECIPES = {
    "final02": (V4/"scene02/final02", "4/scene02/final_frames", "settings", "settings_hash"),
    "final01": (V5/"scene02/final01", "5/scene02/capture", "settings", "settings"),
    "masterV6_01": (V6/"scene02/masterV6_01", "6/scene02/plate", "settings", "settings"),
    "stars01": (V5/"scene01/stars01", "5/scene01/stars", "settings", "settings"),
    "Terrace04": (ASSETS/"v7_retake_assets/basin/Terrace04", "7/basin/valley", "settings", "setup"),
    "sward37D": (V6/"scene02/sward37D", "6/sward37/plate", "settings", "settings"),
    "orchard38F": (V6/"heritage38/orchard38F", "6/heritage38/capture", "heritage", "heritage_sha256"),
}


def selection(chapter, frame, layer=None):
    g = frame+(1084 if chapter == 3 else 328 if frame >= 754 or layer == "orchard38F" else 360)
    check_chapter, number, take = cues.select(g, layer)
    require((chapter, frame) == (check_chapter, number) and take in RECIPES, (g, frame))
    source, script, config, key = RECIPES[take]
    if take == "orchard38F":
        source /= f"S{chapter}"
    page = source/f"frames/{frame:04}.json"
    raw = read(page)
    require(raw.get("F", raw.get("frame")) == frame and sha(page.with_suffix(".png")) == raw["sha256"], page)
    if take == "final02":
        correction = read(source/"settings.json")
        require(correction["changed_exposures"] == [756] and frame < 756 and
                correction["parent_settings"] == raw[key] == sha(source.parent/"final01/settings.json"), source)
    else:
        require(sha(source/(config+".json")) == raw[key], source)
    clock = raw.get("actual_frame", raw["camera"].get("stage", frame))
    require(abs(clock-raw["camera"].get("stage", raw["camera"]["frame"])) < .0001, page)
    return g, take, source, BASE/f"retake_v{script}.py", config, key, raw, clock


def duplicate(src, out):
    out.parent.mkdir(parents=True, exist_ok=True)
    require(src.is_file() and not out.exists(), out)
    shutil.copyfile(src, out)
    require(sha(src) == sha(out), out)


def rails(source, dest):
    for name in ("start01/inputs.json", "return01/inputs.json"):
        duplicate(source.parent/name, dest.parent/name)
    if source.name == "stars01":
        for name in ("in01/rail.json", *(f"in01/frames/{f:04}.json" for f in range(1, 13))):
            duplicate(source.parent/name, dest.parent/name)


def second_unit(source, dest, n):
    """カメラの修正はF756のみに適用。F186〜239の演技は final_frames.sequence に準じる。"""
    import bpy
    import json
    sys.path.insert(0, str(BASE/"retake_v4/scene02"))
    import final_frames as original
    settings = read(source.parent/"final01/settings.json")
    for file, digest in settings["scripts"].items():
        require(sha(BASE/file) == digest, file)
    sc = bpy.context.scene
    original.metal(sc)
    r, c = sc.render, sc.cycles
    r.fps, r.fps_base = 30, 1
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1280, 720, 100
    r.pixel_aspect_x, r.pixel_aspect_y = 1, 1
    r.use_motion_blur, r.motion_blur_shutter, r.motion_blur_position = True, .5, "CENTER"
    r.use_persistent_data = False
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = "PNG", "RGB", "8"
    r.image_settings.compression = 15
    sc.view_settings.view_transform = "AgX"
    original.make(sc)
    original.rims(sc)
    original.relight.configure(sc, "chosen")
    assert original.settings_valid(r, c) and c.seed == settings["seed"]
    field = original.fields.Fields(sc)
    grain = original.look.optics(sc)
    sc.frame_set(n)
    field.update(sc, n)
    original.hunt.cull(sc, n)
    c.samples, c.adaptive_min_samples, c.adaptive_threshold = original.SAMPLES, 8, .031
    grain(n+360)
    pose = original.camera_trace.sample(sc, n, original.END, 360)
    lighting = original.relight.state(sc)
    image = dest/f"frames/{n:04}.png"
    image.parent.mkdir()
    r.filepath = str(image)
    require("FINISHED" in bpy.ops.render.render(write_still=True), image)
    row = dict(frame=n, camera=pose, sha256=sha(image), lighting=lighting, field_block=field.block,
               layer_counts=[len(layer[0].data.vertices) for layer in field.layers],
               settings_hash=sha(source.parent/"final01/settings.json"))
    image.with_suffix(".json").write_text(json.dumps(row, indent=2, allow_nan=False))


def capture(take, source, script, dest, frame):
    args = [str(dest), str(frame)]
    if take == "final02":
        return second_unit(source, dest, frame)
    if take == "final01":
        args.append("final")
    elif take == "stars01":
        rails(source, dest)
        args = [str(dest), "native", f"frames:{frame}", "entry"]
    elif take in ("sward37D", "masterV6_01"):
        duplicate(V6/"scene02/oat05/rail.json", dest.parent/"oat05/rail.json")
        args += ["final", "1234"]
    elif take == "orchard38F":
        args.append("final")
    argv, lock = sys.argv, os.environ["MARS_SERIAL_LOCK"]
    try:
        if take == "stars01":
            os.environ["MARS_SERIAL_LOCK"] = os.environ["MARS_LEGACY_LOCK"]
        sys.argv = [str(script), "--", *args, "--cycles-device", "METAL"]
        runpy.run_path(str(script), run_name="__main__")
    finally:
        sys.argv = argv
        os.environ["MARS_SERIAL_LOCK"] = lock


def verify_setup(take, source, dest, name):
    old = read(source/(name+".json"))
    new = read(dest/(name+".json"))
    if take in ("stars01", "out03"):
        # レール入力の2パスだけが作業先に従って変わる。照合値は採用時と一致する。
        here = str(dest.parent.relative_to(BASE)) + "/"
        there = str(source.parent.relative_to(BASE)) + "/"
        changes = [k for k in new["scripts"] if k.startswith(here)]
        require(sorted(k[len(here):] for k in changes) == ["return01/inputs.json", "start01/inputs.json"],
                "接続レール")
        for key in changes:
            new["scripts"][there+key[len(here):]] = new["scripts"].pop(key)
    require(old == new, f"仕込みが変化 {dest}")


def main():
    import bpy
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("chapter", type=int, choices=(2, 3))
    p.add_argument("width", type=int)
    p.add_argument("output", type=Path)
    p.add_argument("--samples", type=int, required=True)
    p.add_argument("--frame", type=int, required=True)
    p.add_argument("--cycles-device", choices=["METAL"], required=True)
    p.add_argument("--layer", choices=["final02", "final01", "masterV6_01", "orchard38F"])
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    require(__debug__ and args.width >= 1280 and args.width % 32 == 0 and args.samples > 0, "画寸・標本数")
    require(os.environ.get("MARS_SERIAL_LOCK") == str(V6/"cycles.lock") and
            os.environ.get("MARS_LEGACY_LOCK") == str(V5/"cycles.lock"), "retake_v6/serial.py を使用")
    c, f = args.chapter, args.frame
    g, name, source, script, config, key, raw, clock = selection(c, f, args.layer)
    setting = V4/("scene02/final02" if c == 2 else "scene03/final01")/"settings.json"
    assert sha(Path(bpy.data.filepath)) == read(setting)["source"]
    sky_map()
    folder = args.output.resolve(strict=True)/source.name
    folder.mkdir()
    image = folder/f"frames/{f:04}.png"
    seed = raw.get("grain", f+360)
    calls = []

    def change(scene, kwargs):
        assert not calls and kwargs.get("write_still") and Path(scene.render.filepath) == image
        calls.append(expose(scene, raw["camera"], clock, seed, args.width, args.samples))

    with at_shutter(change):
        capture(name, source, script, folder, f)
    exposure, = calls
    # heritage は親プロセスが Metal の実行ログを照合するまで撮影票を仮名で置く。
    page = image.with_suffix(".pending" if name == "orchard38F" else ".json")
    row = read(page)
    assert sha(image) == row["sha256"]
    if name == "final02":
        assert row[key] == raw[key]
    if name != "final02":
        assert row[key] == sha(folder/(config+".json"))
        verify_setup(name, source, folder, config)
    for field in ("camera", "frame", "F", "actual_frame", "source", "field_block", "layer_counts",
                  "lighting", "restored", "sea", "ground", "grain", "loam_sha256", "lamps", "grass"):
        if field in raw:
            assert row[field] == raw[field], field
    return dict(chapter=c, G_v9=g, F=f, stage=clock, fps=30, pts=(g-1)*512, sample=(g-1)*1600,
                original=source.relative_to(BASE).as_posix(), camera=raw["camera"],
                png=image.relative_to(folder.parent).as_posix(), exposure=exposure, sha256=row["sha256"])


if __name__ == "__main__":
    import json
    output = Path(sys.argv[sys.argv.index("--")+3])/"capture.json"
    with output.open("x", encoding="utf-8") as out:
        json.dump(main(), out, ensure_ascii=False, indent=2, allow_nan=False)
        out.write("\n")
