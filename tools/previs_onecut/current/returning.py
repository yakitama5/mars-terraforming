"""第7章。月面から機内へ入り船体を見送る各テイクを、採用票と照合して露光する。"""
import importlib.util
import json
import os
from pathlib import Path
import runpy
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import require, sha
import cues
# 第6章の旧カメラも orbit という名前なので、再撮影器はパッケージ名で識別する。
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from current.orbit import ASSETS, BASE, read, detector, inbound

V6 = BASE/"retake_v6"
V7 = BASE/"retake_v7"
V8 = BASE/"retake_v8"
TAKES = {
    "suit54B": "6/scene07/suit54B",
    "Shield01": "7/helmet/scene07/Shield01",
    "Signal01": "8/orbit/scene07/Signal01",
    "Hull01": "7/hull/Hull01/aurora30D",
    "masterV6_01": "6/scene07/masterV6_01",
}


def selection(frame, layer=None):
    chapter, n, name = cues.select(3944+frame)
    require((chapter, n) == (7, frame), frame)
    if layer:
        require((layer == "Shield01" and 73 <= frame <= 79) or
                (layer == "Hull01" and 391 <= frame <= 419), layer)
        name = layer
    version, folder = TAKES[name].split("/", 1)
    origin = ASSETS/f"v{version}_retake_assets"/folder
    image = origin/f"frames/{frame:04}.png"
    row = read(image.with_suffix(".json"))
    require((row["G"], row["frame"], row["mode"]) == (3040+frame, frame, "main"), image)
    require(sha(image) == row["sha256"] and sha(origin/"source.json") == row["source"], image)
    return name, origin, row


def load_signal():
    script = V8/"orbit/signal8.py"
    spec = importlib.util.spec_from_file_location("current_signal", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def photograph(args, dest, take, expected):
    sys.path[:0] = [str(V7/"helmet"), str(V6/"life31"), str(V6)]
    import seam31
    original = seam31.setup

    def setup(path, entry):
        scope = original(path, entry)
        shot = scope[entry]
        fire = shot.run

        def resize(*positional):
            # 撮影セット固有の調整を済ませた後の露光機を使う。元の姿勢と光学検査を保つ。
            detector(shot, args, expected)
            return fire(*positional)

        shot.run = resize
        return scope

    seam31.setup = setup
    argv, lock = sys.argv, os.environ["MARS_SERIAL_LOCK"]
    sys.argv = [str(__file__), "--", str(dest), "native", f"frames:{args.frame}", "--cycles-device", "METAL"]
    try:
        if take == "suit54B":
            runpy.run_path(str(V6/"union54/bed.py"))
        elif take == "Shield01":
            runpy.run_path(str(V7/"helmet/port.py"))
        elif take == "Signal01":
            signal = load_signal()
            signal.OUT = args.output
            signal.expose(dest)
        elif take == "Hull01":
            sys.path.insert(0, str(V7/"hull"))
            sys.path.append(str(BASE/"v3"))
            import takes
            import coatings
            takes.STORE = args.output
            inbound(args, expected, coatings)
            runpy.run_path(str(V7/"hull/returning.py"), run_name="__main__")
        else:
            assert take == "masterV6_01" and args.frame == 560
            scope = setup(V6/"scene07/approach.py", "shot")
            scope["shot"].run(scope["folder"], *scope["args"])
    finally:
        seam31.setup = original
        os.environ["MARS_SERIAL_LOCK"] = lock
        sys.argv = argv


def main():
    import bpy
    import argparse
    from projection_check import pose_equal
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("chapter", type=int, choices=(7,))
    p.add_argument("width", type=int)
    p.add_argument("output", type=Path)
    p.add_argument("--frame", type=int, required=True)
    p.add_argument("--samples", type=int, required=True)
    p.add_argument("--cycles-device", choices=["METAL"], required=True)
    p.add_argument("--layer", choices=["Shield01", "Hull01"])
    args = p.parse_args(sys.argv[sys.argv.index("--")+1:])
    require(__debug__ and args.width >= 1280 and args.width % 32 == 0 and args.samples > 0, "画寸・標本数")
    require(os.environ.get("MARS_SERIAL_LOCK") == str(ASSETS/"v6_retake_assets/cycles.lock") and
            os.environ.get("MARS_LEGACY_LOCK") == str(ASSETS/"v5_retake_assets/cycles.lock"), "retake_v6/serial.py を使用")
    assert Path(bpy.data.filepath).resolve() == ASSETS/"v2_gallery_models/_pipeline_runs/scene06/colab_bundle/scene06.blend"
    args.output = args.output.resolve(strict=True)
    f = args.frame
    take, source, raw = selection(f, args.layer)
    target = {"Signal01": "orbit/scene07", "Hull01": "Hull01"}.get(take, "scene07")
    dest = args.output/target/source.name
    dest.mkdir(parents=True, exist_ok=False)
    photograph(args, dest, take, raw["samples"])
    image = dest/f"frames/{f:04}.png"
    row = read(image.with_suffix(".json"))
    assert sha(image) == row["sha256"] and row["source"] == sha(dest/"source.json")
    assert row["after"] == row["state"]["view"] and row["samples"] == args.samples
    assert (row["frame"], row["G"], row["exposure"]) == (f, 3040+f, [f-.25, f+.25])
    delta = pose_equal(raw["after"]["camera"], row["after"]["camera"])
    for key in ("weight", "fade", "sun", "sources", "navigation", "body", "mask", "title", "signal"):
        if key in raw["state"]:
            assert row["state"][key] == raw["state"][key], key
    report = dict(G_v9=f+3944, fps=30, sample=(3943+f)*1600, pts=(3943+f)*512, stage=f,
                  original=source.relative_to(BASE).as_posix(), original_frame=raw["sha256"],
                  sha256=row["sha256"], exposure=row["exposure"], camera_error=delta)
    with (dest/"current.json").open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2, ensure_ascii=False, allow_nan=False)


if __name__ == "__main__":
    main()
