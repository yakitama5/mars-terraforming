"""V8 Quartz01 の往路と帰路を、元の撮影機で各1枚ずつ撮る。

python3 -B retake_v6/serial.py python3 -B current/orbit.py 1 1920 出力先 --samples 8
上記は launch04 で Metal と OIDN の実行ログも検査。直接開く場合も serial.py を使用。
往路は scene01.blend、帰路は scene06.blend を開く。
Blender の -P current/orbit.py -- 1 1920 出力先 [--samples 8] --cycles-device METAL
出力は未現像の原画。第7章の署名は tools/previs_onecut 配下の出力先を使う。
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
SCRIPT = Path(__file__).resolve()
BASE = SCRIPT.parents[1]
ASSETS = BASE / "assets"
FRAMES = {1: 105, 7: 246}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def arguments(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chapter", type=int, choices=FRAMES)
    parser.add_argument("width", type=int)
    parser.add_argument("output", type=Path)
    parser.add_argument("--samples", type=int)
    parser.add_argument("--frame", type=int, help="Quartz01内の章F")
    parser.add_argument("--cycles-device", choices=["METAL"], default="METAL")
    args = parser.parse_args(argv)
    if args.frame is None:
        args.frame = FRAMES[args.chapter]
    first, last = (61, 213) if args.chapter == 1 else (185, 419)
    if not first <= args.frame <= last:
        parser.error(f"Quartz01はF{first}〜{last}")
    if not __debug__:
        parser.error("既存の撮影検査が必要です。最適化なしで実行してください")
    args.output = args.output.resolve()
    if not args.output.is_dir() or (args.chapter == 7 and BASE not in args.output.parents):
        parser.error("既存の出力先を指定。第7章は tools/previs_onecut 配下に限る")
    if args.width < 1280 or args.width % 16:
        parser.error("幅は1280以上の16の倍数")
    if args.samples is not None and args.samples < 1:
        parser.error("標本数は正の整数")
    return args


def resize(scene, width):
    rd = scene.render
    assert (rd.fps, rd.fps_base, rd.pixel_aspect_x, rd.pixel_aspect_y) == (30, 1, 1, 1)
    assert (rd.resolution_x, rd.resolution_y, rd.resolution_percentage) == (1280, 720, 100)
    assert rd.use_motion_blur and rd.motion_blur_shutter == .5 and rd.motion_blur_position == "CENTER"
    rd.resolution_x, rd.resolution_y = width, width * 9 // 16


def samples(scene, request, expected):
    cy = scene.cycles
    assert cy.samples == expected and cy.device == "GPU" and scene.render.engine == "CYCLES"
    assert cy.use_denoising and cy.denoising_use_gpu and cy.denoiser == "OPENIMAGEDENOISE"
    if request is not None:
        cy.adaptive_min_samples = min(cy.adaptive_min_samples, request)
        cy.samples = request
        assert cy.samples == request


def outbound(args, expected):
    # 元の prepare が銀箔、船体、天球、全カメラと終端のSHAを検査してから変更。
    sys.path.insert(0, str(BASE / "retake_v6/cladding32"))
    import silver
    prepare = silver.prepare

    def sized(scene, folder):
        ship, _, receipt = prepare(scene, folder)
        resize(scene, args.width)
        samples(scene, args.samples, expected)
        return ship, silver.original.look.optics(scene), receipt

    silver.prepare = sized


def detector(shot, args, expected):
    prepare, profile = shot.prepare, shot.profile

    def sized(stage):
        receipt = prepare(stage)
        # 月面→機内の257点の照合は旧画寸のまま。3枚の光学画像も新寸法で再生成。
        resize(stage.sc, args.width)
        stage.sensor = shot.lunar.gate06.Sensor(stage.sc, shot.HOME / "atmosphere01")
        stage.adjust = shot.optics(stage.sc, stage.sensor, stage.layers)
        return receipt

    def sampling(stage, f, mode):
        setting = profile(stage, f, mode)
        samples(stage.sc, args.samples, expected)
        setting.update(samples=stage.sc.cycles.samples, minimum=stage.sc.cycles.adaptive_min_samples)
        return setting

    shot.prepare, shot.profile = sized, sampling


def inbound(args, expected, coatings):
    # returning.py が旧版を読み込んだ後、transit.py がレールを付ける前に接続。
    install = coatings.install

    def surface(items, shuttle, chapter):
        result = install(items, shuttle, chapter)
        assert chapter == 7
        import shoot07_local as shot
        detector(shot, args, expected)
        return result

    coatings.install = surface


def photograph(args, dest, unit, f, expected):
    import transit
    transit.takes.STORE = args.output
    sys.path.append(str(BASE / "v3"))
    import coatings
    scripts = coatings.scripts
    coatings.scripts = lambda: (*scripts(), SCRIPT)
    assert transit.SPAN[unit][0] <= f <= transit.SPAN[unit][1]
    if args.chapter == 1:
        outbound(args, expected)
        spec = [str(f)]
    else:
        inbound(args, expected, coatings)
        spec = ["native", f"frames:{f}"]
    # 旧スクリプトが解釈する引数と、実行中に切り替える旧版のロック名を復帰する。
    argv, lock = sys.argv, os.environ["MARS_SERIAL_LOCK"]
    try:
        sys.argv = [str(transit.HERE / "transit.py"), "--", str(dest), *spec,
                    "--cycles-device", args.cycles_device]
        transit.expose(dest)
    finally:
        sys.argv = argv
        os.environ["MARS_SERIAL_LOCK"] = lock


def offset(rows, f, reference):
    """レールを外れた時刻は台車移動ゼロ。焦点と絞りは元のカメラで照合する。"""
    if rows[0][0] <= f <= rows[-1][0]:
        point, = [point for point in rows if point[0] == f]
        return point
    edge = rows[-1] if f > rows[-1][0] else rows[0]
    assert max(abs(d) for d in edge[1:4]) < .000001
    assert all(abs(edge[i]-edge[i+2]) < .00025 for i in (4,5))
    assert reference["frame"] == f
    lens = [reference["focus_m"],reference["fstop"]]
    return [f,0.,0.,0.,*lens,*lens]


def camera(args, folder, origin, f, row, previous):
    import bpy
    sys.path.insert(0, str(BASE / "retake_v4"))
    import camera_trace
    assert sha(folder / "rail.json") == sha(origin / "rail.json")
    rows = read(folder / "rail.json")["records"]
    if args.chapter == 1:
        assert read(folder / "recipe.json")["silver"] == read(origin / "recipe.json")["silver"]
        ref, = [r for r in read(origin / "camera.json")["rows"] if r["frame"] == f]
        rail = offset(rows, f, ref)
        pose = camera_trace.sample(bpy.context.scene, f, 0)
        # camera.json はレール適用前。delta_location はワールド座標。
        for i in range(3):
            ref["camera_world"][i][3] += rail[i+1]
        assert row["motion_blur"] and row["settings"] == sha(folder / "settings.json")
        assert row["recipe"] == sha(folder / "recipe.json")
    else:
        assert row["source"] == sha(folder / "source.json") and row["mode"] == "main"
        assert row["state"]["view"] == row["after"]
        assert row["exposure"] == previous["exposure"] == [f-.25, f+.25]
        for key in ("weight", "fade", "sun", "sources", "navigation", "body", "mask"):
            assert row["state"][key] == previous["state"][key], key
        ref = previous["state"]["view"]["camera"]
        rail = offset(rows, f, ref)
        pose = row["after"]["camera"]
    error = max(abs(a-b) for u, v in zip(ref["camera_world"], pose["camera_world"], strict=True)
                for a, b in zip(u, v, strict=True))
    assert error < .00025 and pose["lens_mm"] == ref["lens_mm"]
    assert abs(pose["focus_m"] - rail[4]) < .00025 and abs(pose["fstop"] - rail[5]) < .00025
    assert pose["exposure_ev"] == ref["exposure_ev"] and pose["frame"] == f
    return dict(pose=pose, rail=rail, matrix_delta_max=error)


def main(argv):
    direct = "--" in argv
    tail = argv[argv.index("--")+1:] if direct else argv[1:]
    supervised = direct and tail[1:2] == ["--via-launch04"]
    if supervised:
        tail = [*tail[2:4], tail[0], *tail[4:]]
    args = arguments(tail)
    for key, version in (("MARS_SERIAL_LOCK", 6), ("MARS_LEGACY_LOCK", 5)):
        if os.environ.get(key) != str(ASSETS / f"v{version}_retake_assets/cycles.lock"):
            raise RuntimeError("retake_v6/serial.py 経由で起動してください")
    chapter, f = args.chapter, args.frame
    scene = "scene01" if chapter == 1 else "scene06"
    blend = ASSETS / f"v2_gallery_models/_pipeline_runs/{scene}/colab_bundle/{scene}.blend"
    if not direct:
        sys.path.insert(0, str(BASE / "retake_v4/scene04"))
        import launch04
        launch04.LOCAL = SCRIPT.parent
        command = ["--via-launch04", str(chapter), str(args.width), "--frame", str(f)]
        if args.samples is not None:
            command += ["--samples", str(args.samples)]
        return launch04.work("orbit", blend, args.output, command)

    import bpy
    sys.path[:0] = [str(BASE / "retake_v8/orbit"), str(BASE / "retake_v8"), str(BASE)]
    import clock8
    from retake_v9 import clock9
    assert Path(bpy.data.filepath).resolve() == blend.resolve() and bpy.app.background
    g = clock8.HEAD[chapter-1] + f
    g9 = clock9.from_v8(g)
    chosen = read(clock8.OUT / "prints/RunE/order.json")[g-1]
    assert (chosen["scene"], chosen["F"], chosen["G"]) == (chapter, f, g)
    capture = chosen["capture"]
    unit = "outbound" if chapter == 1 else "orbital" if f <= 270 else "aurora30D"
    # 両端は旧船体と重ねる。ここで検査するのはQuartz01の原撮のみ。
    assert capture["take"] == f"orbit/Quartz01/{unit}" and 0 < capture["take_fraction"] <= 1.
    origin = clock8.OUT / capture["take"]
    frame = Path(f"frames/{f:04}.png")
    assert sha(origin / frame) == capture["sha"]
    assert sha((origin / frame).with_suffix(".json")) == capture["record"]
    previous = read((origin / frame).with_suffix(".json"))
    count = args.samples or capture["samples"]
    width, height = args.width, args.width * 9 // 16
    dest = args.output / f"S{chapter:02}_F{f:04}_{width}x{height}_s{count}" / unit
    dest.mkdir(parents=True, exist_ok=False)
    photograph(args, dest, unit, f, capture["samples"])
    png = dest / frame
    row = read(png.with_suffix(".json"))
    assert (row["frame"], row["G"], row["samples"]) == (f, previous["G"], count)
    assert sha(png) == row["sha256"]
    with png.open("rb") as image:
        header = image.read(24)
    assert header[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", header[16:]) == (width, height)
    report = dict(chapter=chapter, F=f, G_v8=g, G_v9=g9, G_camera=row["G"], fps=clock8.FPS,
                  launch04=supervised, timebase=clock8.TICKS, pts_v9=(g9-1)*(clock8.TICKS//clock8.FPS),
                  pts=chosen["PTS"], sample=chosen["sample"], sample_v9=clock9.sample(g9),
                  source=str(blend.relative_to(BASE)), capture=capture, adapter_sha256=sha(SCRIPT),
                  frame=str(frame), sha256=row["sha256"], resolution=[width, height], samples=count,
                  camera=camera(args, dest, origin, f, row, previous))
    with (dest / "current.json").open("x", encoding="utf-8") as out:
        json.dump(report, out, ensure_ascii=False, allow_nan=False, indent=2)
    print("VERIFIED ORBIT", g, g9, png, flush=True)


if __name__ == "__main__":
    main(sys.argv)
