"""実寸の窓辺。傾いた外筒と木の受けを、モディファイア適用後の表面で検査する。"""
import argparse
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from clock9 import OUT, HERE, INPUT, check, load, save, sha
import tube
import sleeve


def surfaces(obj, transform=None):
    # インスタンスだけは元の FBX のメッシュを親の座標へ写す。
    view = bpy.context.evaluated_depsgraph_get()
    obj = obj.evaluated_get(view)
    data = obj.to_mesh()
    mat = transform if transform is not None else obj.matrix_world
    co = [(mat@p.co)[:] for p in data.vertices]
    faces = [tuple(f.vertices) for f in data.polygons]
    obj.to_mesh_clear()
    return BVHTree.FromPolygons(co,faces)


def point_test(body,saddle,z):
    wood = surfaces(saddle)
    differences=[]
    sinp,cosp=math.sin(tube.PITCH),math.cos(tube.PITCH)
    for side in np.linspace(-.0105,.0105,13):
        for t in np.linspace(.247,math.pi-.247,119):
            az = math.sin(t)
            radial = Vector((math.cos(t),sinp*az,-cosp*az))
            h = (z*cosp+side-sleeve.radius(0.)*sinp*az)/(cosp+sleeve.TAPER*sinp*az)
            p = tube.BASE+tube.AXIS*h
            mount = wood.ray_cast(p,radial)[3]
            r = float(sleeve.radius(h)+.002)
            leather = body.ray_cast(p+r*radial,-radial)[3]
            check(mount is not None and leather is not None,'受けでの交点')
            differences.append(1000.*(mount-(r-leather)))
    q = np.array(differences)
    return dict(z=z,count=len(q),min_mm=float(q.min()),max_mm=float(q.max()),
                median_mm=float(np.median(q)),touches=int(np.count_nonzero(np.abs(q)<.01)))


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--take",help="照合する撮影票のテイク名")
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    sc.world=bpy.data.worlds.new("Earthshine")
    record=tube.room(sc)[0]
    bpy.context.view_layer.update()
    inst = sc.objects["Sleeve • binding"]
    obj = inst.instance_collection.objects[0]
    body = surfaces(obj,inst.matrix_world)
    trials = []
    chairs = sorted((o for o in sc.objects if o.name.startswith("Saddle")),key=lambda o:o.name)
    for chair,z in zip(chairs,sleeve.SADDLES,strict=True):
        trials.append(point_test(body,chair,z))
    # 巻き端・縫い目は下側の木部に潜らないことを別に確認する。
    bound = [surfaces(o) for o in sc.objects if o.name.startswith(("Leather • bound","Rebate","Lacing"))]
    stitching = [sum(len(wood.overlap(b)) for b in bound) for wood in map(surfaces,chairs)]
    # 紙の中央の平坦部は木の板で受ける。板の裏と受け台は石の上。
    def elevation(name,x,y,sign=1.):
        tree = surfaces(sc.objects[name])
        pos=tree.ray_cast(Vector((x,y,sign*.8)),Vector((0.,0.,-sign)))[0]
        check(pos is not None,'接地 '+name)
        return pos.z
    x,y=tube.FOLIO.xy
    gaps = [elevation("Deckle edge",x,y,-1.)-elevation("Writing tablet",x,y),
            elevation("Writing tablet",x,y,-1.)-elevation("Ledge",x,y),
            elevation("Bench",0.,.4,-1.)-elevation("Ledge",0.,.4)]
    result = dict(model=record,saddles=trials,lacing_crossings=stitching,gaps_mm=[g*1000 for g in gaps])
    print("CONTACT",result,flush=True)
    check(len(trials)==2 and all(a['min_mm']>-.03 and a['max_mm']<.11 and a['touches']>30
                                 for a in trials),"望遠鏡と受け")
    check(max(stitching)==0,"糸と受けの干渉")
    check(max(abs(g) for g in gaps)<.000002,"木と紙・石")
    # 撮影時と同じ造形で計ったことが後から分かるよう、コードと画材を特定する。
    source = {name:sha(HERE/name) for name in ("tube.py","sleeve.py","hull.py","masonry.py",
              "stage.py","craft.py","desk.py","clock9.py","marine.py","rigging.py","shoot.py")}
    sheet = sha(INPUT/"lunar_sketch.json")
    result.update(version=bpy.app.version_string,source=source,observations=sheet,
                  inspector=sha(Path(__file__)))
    if args.take:
        folder = OUT/args.take
        receipts = {}
        for g in (1741,1890,1891,1945,2010):
            file = folder/f"camera/{g}.json"
            card = load(file)
            stamp = card["stamp"]
            # 05 は desk から窓辺を組む。06 は tube を直接呼び、desk を読み込まない。
            expected = {name:value for name,value in source.items()
                        if name != "desk.py" or g < 1891}
            check(stamp["recipe"] == expected,
                  f"受け台の制作コード G{g}")
            check(stamp["version"]==result["version"] and stamp["inputs"]["lunar_sketch"]==sheet,
                  f"撮影機と素描 G{g}")
            check(card["G"]==g and card["camera"]["verified_assets"]==[record],f"筒身 G{g}")
            receipts[g]=sha(file)
        result.update(take=args.take,receipts=receipts)
        save(folder/"bench.json",result)
    else:
        save(OUT/"fine/bench.json",result)


if __name__=="__main__":
    main()
