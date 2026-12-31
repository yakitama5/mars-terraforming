"""retake_v6/serial.py で Blender を実行。1回に1セットを構築して指定の G を撮る。"""
import argparse
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import stage
import clock9 as clk


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("take")
    parser.add_argument("cut", type=int, choices=range(1, 9))
    parser.add_argument("spec")
    parser.add_argument("--width", type=int, default=1280, help="16:9の幅、32の倍数")
    parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--cpu", action="store_true")
    parser.add_argument("--full-mesh", action="store_true",help="仮撮影でも本番の地形密度を使用")
    parser.add_argument("--blend", action="store_true")
    parser.add_argument("--still", action="store_true",help="シャッターによる流れを分離する対照撮影")
    parser.add_argument("--pinhole", action="store_true",help="被写界深度と動体ぶれのない対照撮影")
    parser.add_argument("--no-tip-shadow",action="store_true",help="05で針だけの落ち影を比較する対照撮影")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    clk.check(re.fullmatch("[a-zA-Z][a-zA-Z0-9_-]+", args.take), args.take)
    clk.check(args.width >= 480 and args.width%32 == 0 and args.samples >= 1, "出力幅・サンプル数")
    folder = clk.OUT / args.take
    folder.mkdir(exist_ok=True, parents=True)
    cut = args.cut
    start = clk.START[cut-1]
    stop = start + clk.LENGTHS[cut-1] - 1
    if cut >= 7:
        start, stop = clk.START[6], clk.LAST
        import summit as set_module
    elif cut == 6:
        import tube as set_module
    elif cut in (4, 5):
        import desk as set_module
    elif cut == 3:
        import altitude as set_module
    elif cut == 2:
        import ship as set_module
    else:
        import canvas as set_module
    picks = clk.frames(args.spec, start, stop)
    draft = args.width <= 640 and not args.full_mesh
    sc = stage.reset(args.width, args.samples, cpu=args.cpu, clean=cut<7, shadow=cut>=7)
    sc.frame_end = stop - start + 1
    setup, card = set_module.build(sc, draft) if cut >= 7 else set_module.build(sc, draft, cut)
    modules = sorted({Path(m.__file__).resolve() for m in sys.modules.values()
                      if getattr(m, "__file__", None) and Path(m.__file__).resolve().parent == clk.HERE})
    clk.check(Path(set_module.__file__) in modules, "セットの識別")
    inputs = {1:["flax"],2:["flax"],3:[],4:["sailing"],5:["lunar_sketch"],6:["lunar_sketch"],
              7:["moon"],8:["moon"]}[cut]
    stamp = dict(width=args.width, samples=args.samples, version=bpy.app.version_string,
                 draft=draft, shutter=round(sc.render.motion_blur_shutter,4),
                 inputs={name: clk.sha(clk.INPUT/(name+".json")) for name in inputs},
                 cpu=args.cpu, recipe={p.name:clk.sha(p) for p in modules})
    if args.still or args.pinhole:
        clk.check(not (args.still and args.pinhole) and not args.no_tip_shadow and not args.blend,
                  "比較用は条件を一つだけ指定")
        sc.render.use_motion_blur = False
        if args.pinhole:
            sc.camera.data.dof.use_dof = False
        stamp["control"] = "pinhole" if args.pinhole else "still"
    if args.no_tip_shadow:
        clk.check(cut==5 and not args.blend,"05の対照撮影")
        sc.objects["Brass leg • contact"].visible_shadow=False
        stamp["control"]="no_tip_shadow"
    if args.blend:
        path = folder / f"cut{cut:02}.blend"
        if not path.exists():
            sc.frame_set(picks[0]-start+1)
            setup(sc.frame_current)
            bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True, copy=True)
    if cut>=7 and clk.START[6] in picks:
        # 06最後の11コマに映る接眼内の像を、07と同じ地形・同じ光源で別撮りする。
        for g in range(2000,clk.START[6]):
            stage.capture(sc,folder/"objective",g,g-start+1,setup,card,stamp)
    for g in picks:
        stage.capture(sc, folder, g, g-start+1, setup, card, stamp)


if __name__ == "__main__":
    main()
