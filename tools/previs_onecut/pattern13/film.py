"""パターン13。上映番号をそのまま Blender のフレームとする。"""
import argparse
import importlib
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT / "retake_v9")]
import clock9 as clock

OUT = clock.OUT / "Pattern13"


def identity(source):
    """動き、材質、撮影側で読み込んだ制作コードをすべて記録する。"""
    modules = set()
    for module in list(sys.modules.values()):
        name = getattr(module, "__file__", None)
        if name and name.endswith(".py"):
            path = Path(name).resolve()
            if path.is_relative_to(ROOT):
                modules.add(path)
    clock.check(source in modules, "撮影モジュールの識別")
    return {str(p.relative_to(ROOT)): clock.sha(p) for p in sorted(modules)}


def arguments(argv):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("unit", help="担当または区間")
    cli.add_argument("take", help="テイク。内容を改訂するときは別名")
    cli.add_argument("scene", help="セットを組むPythonモジュール")
    cli.add_argument("frames", help="上映G。カンマおよび両端を含む .. 指定")
    cli.add_argument("--width", type=int, default=640)
    cli.add_argument("--samples", type=int, default=16)
    cli.add_argument("--cpu", action="store_true")
    cli.add_argument("--full-mesh", action="store_true")
    cli.add_argument("--blend", action="store_true")
    cli.add_argument("--no-blur", action="store_true")
    cli.add_argument("--only-set", action="store_true")
    args = cli.parse_args(argv)
    for name in (args.unit, args.take):
        clock.check(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*",name), name)
    clock.check(re.fullmatch(r"(sea|bench|optics|people|window)\.[a-zA-Z0-9_]+",args.scene), args.scene)
    clock.check(args.width >= 320 and args.width%32 == 0 and 1 <= args.samples <= 4096,"画寸・標本数")
    clock.check(args.frames != "all","連番の両端を指定")
    return args


def shoot(args):
    import bpy
    import stage
    folder = OUT / args.unit / args.take
    folder.mkdir(parents=True,exist_ok=True)
    picks = clock.frames(args.frames, 1213, 2704)
    draft = args.width <= 640 and not args.full_mesh
    scene = importlib.import_module(args.scene)
    source = Path(scene.__file__).resolve()
    sc = stage.reset(args.width, args.samples, cpu=args.cpu)
    sc.frame_start, sc.frame_end = 1213,2704
    setup, report = scene.build(sc, draft, picks)
    if args.no_blur:
        sc.render.use_motion_blur = False
    use_gpu = not args.cpu
    devices = bpy.context.preferences.addons["cycles"].preferences.devices
    gpu = [d.name for d in devices if d.use and d.type == "METAL"] if use_gpu else []
    clock.check(not use_gpu or (gpu and sc.cycles.device == "GPU"),"Metalの選択")
    clock.check((sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage,
                 sc.render.fps, sc.render.fps_base) == (args.width, args.width*9//16,100,30,1.),"画寸と時刻")
    stamp = dict(scene=args.scene, width=args.width, samples=sc.cycles.samples, engine=sc.render.engine,
                 version=bpy.app.version_string, build=bpy.app.build_hash.decode(), gpu=gpu, draft=draft,
                 shutter=sc.render.motion_blur_shutter if sc.render.use_motion_blur else 0.,
                 exposure=sc.view_settings.exposure, transform=sc.view_settings.view_transform,
                 look=sc.view_settings.look, recipe=identity(source))
    label = folder / "take.json"
    if label.exists():
        clock.check(clock.load(label) == stamp, f"{folder.name} の条件が変更済み。別テイクを指定")
    else:
        clock.save(label, stamp)
    if args.blend or args.only_set:
        path = folder / "set.blend"
        if not path.exists():
            sc.frame_set(picks[0])
            setup(picks[0])
            bpy.context.view_layer.update()
            bpy.ops.file.pack_all()
            bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, copy=True)
            clock.save(folder/"set.json", {"sha256":clock.sha(path),"G":picks[0],
                       "objects":len(sc.objects),"images":[im.name for im in bpy.data.images if im.packed_file]})
        else:
            clock.check(clock.load(folder/"set.json")["sha256"] == clock.sha(path), "保存セット")
    if args.only_set:
        return

    def card(sc, g):
        values = report(sc, g)
        result = dict(values) if values is not None else {}
        cam = sc.camera.evaluated_get(bpy.context.evaluated_depsgraph_get())
        result["exposure"] = dict(matrix=[list(v) for v in cam.matrix_world],
                                  focal=cam.data.lens, shift=[cam.data.shift_x,cam.data.shift_y],
                                  sensor=cam.data.sensor_width, type=cam.data.type,
                                  shutter=sc.render.motion_blur_shutter if sc.render.use_motion_blur else 0.,
                                  focus=cam.data.dof.focus_distance if cam.data.dof.use_dof else None,
                                  stop=cam.data.dof.aperture_fstop if cam.data.dof.use_dof else None)
        return result

    for g in picks:
        stage.capture(sc, folder, g, g, setup, card, stamp)
    for rel, digest in stamp["recipe"].items():
        clock.check(clock.sha(ROOT/rel) == digest, f"撮影中に変更 {rel}")


if __name__ == "__main__":
    shoot(arguments(sys.argv[sys.argv.index("--")+1:]))
