"""土煙を除いた草と接地影を採用した時計で撮る。capture.py --layer Bed01 用。"""
import argparse
import json
import os
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kit import require
from land import BASE, V6, V8, expose, read, sha, sky_map
from cues import bed_required

HERE = BASE/"retake_v8/landscape"


def rig_for(work, group, evidence):
    # 旧撮影器は import だけで main を実行する。採用時のファイルを照合し、
    # リグ・旧煙の無効化・保持するZの抽出だけを同じ定義で使う。
    path = HERE/"clean_ground.py"
    require(all(sha(HERE/name) == evidence[name] for name in
                ("clean_ground.py", "measure.py", "retread.py")), "Bed01の原撮コード")
    source = path.read_text()
    pre, _, body = source.partition("ARGS = json.loads(")
    functions, stop, _ = body[body.index("def pose_race("):].partition("def record(")
    require(stop and pre.endswith("W, H = rig.W, rig.H\n"), "旧撮影器の構造")
    scope = dict(__file__=str(path), __name__="clear_bed", WORK=work, NAME=group)
    exec(compile(pre+functions, str(path), "exec"), scope)
    return scope


def shoot(args):
    folder = args.output.resolve(strict=True)
    g = args.frame
    require(bed_required(g) and args.chapter == (2 if g <= 1084 else 3), g)
    require(os.environ.get("MARS_SERIAL_LOCK") == str(V6/"cycles.lock"), "個別ロックが必要")
    require(__debug__ and args.width >= 1280 and not args.width%32 and args.samples > 0, "画寸・標本数")
    reference = V8/f"landscape/Bed01/{g:04}.json"
    old = read(reference)
    require(old["G"] == g and old["bounds"] and old["blades"]
            and old["blend"] == sha(Path(bpy.data.filepath)), reference)
    group = "oat" if g <= 916 else "run" if g <= 1081 else "exit" if g <= 1084 else "dusk"
    scope = rig_for(folder, group, old["code"])
    sky_map()
    # plates は OpenCV を使うため、Blender 側では参照先だけを解決。
    prefix = { "oat": "7/basin/Tension02", "run": "6/scene02/sward37D",
               "exit": "4/scene02/final02", "dusk": "4/scene03/final01"}[group]
    n = g-(360 if g<=1081 else 328 if g<=1084 else 1084)
    meta = BASE/f"assets/v{prefix[0]}_retake_assets/{prefix[2:]}/frames/{n:04}.json"
    require(old["camera"] == sha(meta) and old["base"] == sha(meta.with_suffix(".png")), meta)
    camera = read(meta)["camera"]
    sc = bpy.context.scene
    place = scope["pose_race" if g <= 1081 else "pose_valley"](sc)
    pose = place(g, old["stage"])
    for key in ("camera_world", "lens_mm", "focus_m", "fstop", "exposure_ev", "shutter_frames"):
        require(np.allclose(pose[key], camera[key], rtol=0, atol=.0002), key)
    # G1082で演技の時計が32コマ進む。同じレンズ粒状を出力寸法で再評価する。
    sc.cycles.samples, sc.cycles.adaptive_min_samples, sc.cycles.adaptive_threshold = 32, 8, .031
    shot = expose(sc, camera, old["stage"], g if g<=1081 else g+32, args.width, args.samples)
    w, h = shot["width"], shot["height"]
    # 旧版の部分撮影枠は再利用しない。境界を越える被写界深度や飛沫にも実画素を持たせる。
    sc.view_layers[0].use_pass_z = True
    sc.render.use_border = False
    path = folder/f"{g:04}.png"
    before_sha = None
    if g >= 1082:
        # ここから主露光は植生の異なる orchard。旧散乱量の差は同じ旧セットの前後で取る。
        before = folder/"before.png"
        sc.render.filepath = str(before)
        require("FINISHED" in bpy.ops.render.render(write_still=True), before)
        before_sha = sha(before)
    items = scope["clear"](sc)
    boxes = scope["bounds"](items, pose)
    require([r["object"] for r in old["bounds"]] == [r["object"] for r in boxes], "旧煙の投影")
    for row, ref in zip(boxes, old["bounds"]):
        require(np.allclose(row["box"], ref["box"], rtol=.00001, atol=.01), g)
    sc.render.filepath = str(path)
    require("FINISHED" in bpy.ops.render.render(write_still=True), path)
    scope.update(W=w, H=h)
    depth = scope["blades"](sc, path)
    result = dict(G=g, stage=old["stage"], camera=old["camera"], base=old["base"],
                  rect=[0, 0, w, h], boxes_720=boxes, code=old["code"], blend=old["blend"],
                  source=sha(path), before=before_sha, blades=depth, exposure=shot, adopted=sha(reference))
    path.with_suffix(".json").write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("chapter", type=int, choices=(2, 3))
    p.add_argument("width", type=int)
    p.add_argument("output", type=Path)
    p.add_argument("--frame", type=int, required=True)
    p.add_argument("--samples", type=int, required=True)
    p.add_argument("--layer", choices=("Bed01",), required=True)
    p.add_argument("--cycles-device", choices=["METAL"], required=True)
    shoot(p.parse_args(sys.argv[sys.argv.index("--")+1:]))
