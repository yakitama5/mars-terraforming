"""AURORA 原本から表面積に比例して画素を拾う。描画と blend の保存は行わない。"""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1]
OUT = BASE / "assets/v7_retake_assets/hull"
sys.dont_write_bytecode = True


def inventory(name):
    ob, = [o for o in bpy.context.scene.objects[name].children_recursive if o.type == "MESH"]
    mesh = ob.data
    material = ob.active_material
    mesh.calc_loop_triangles()
    triangles = mesh.loop_triangles
    uv = mesh.uv_layers.active.data
    area = np.empty(len(triangles), dtype="f")
    triangles.foreach_get("area", area)
    rng = np.random.default_rng(628)
    sample = rng.choice(len(area), size=25_000, p=area / area.sum())
    uv_coords = np.empty((len(uv), 2), dtype="f")
    uv.foreach_get("uv", uv_coords.ravel())
    indices = np.empty((len(area), 3), dtype="i")
    triangles.foreach_get("loops", indices.ravel())
    pos = np.mean(uv_coords[indices[sample]], axis=1) % 1
    maps = {}
    for n in material.node_tree.nodes:
        if n.type != "TEX_IMAGE":
            continue
        im = n.image
        x, y = np.floor(pos * np.array(im.size)).astype("i").T
        # 場所は同じで、画像ごとに解像度が違う。
        data = np.empty((im.size[1], im.size[0], 4), dtype="f")
        im.pixels.foreach_get(data.ravel())
        maps[im.name.split(".")[0]] = data[y, x, :3].copy()
        del data
    base = maps["model_basecolor"]
    lum = base @ [.2126, .7152, .0722]
    blue = base[:, 2] - .55 * base[:, 0] - .45 * base[:, 1]
    blue_share = blue / np.maximum(.001, base.sum(axis=1))
    def series(idx):
        return np.round(np.percentile(np.column_stack((
            base, lum, blue, blue_share, maps["model_metallic"][:, 0],
            maps["model_roughness"][:, 0]
        ))[idx], [5, 25, 50, 75, 95], axis=0), 5).tolist()
    cell = (blue_share > .12) & (base[:, 2] > .018)
    return dict(object=ob.name, material=material.name, n=len(pos),
                cell_share=float(cell.mean()),
                all=series(np.ones(len(sample), bool)),
                cell=series(cell) if np.any(cell) else None,
                remainder=series(~cell),
                columns=["red","green","blue","Y","blue surplus","fraction","metal","rough"])


if __name__ == "__main__":
    scene = Path(bpy.data.filepath).stem
    assert scene in ("scene01", "scene07")
    report = {part: inventory(part) for part in ("wing_aft_R", "hab_A", "hab_B")}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{scene}-maps.json").write_text(json.dumps(report, indent=2) + "\n")
    for unit, row in report.items():
        print(unit, row["cell_share"], row["all"][2], row["cell"][2] if row["cell"] else None)
