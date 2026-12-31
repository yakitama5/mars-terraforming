"""持ち出し用のセットを再読込し、紙から見た針先の実形状と蝶番を半コマごとに検査。"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
import stage
from clock9 import OUT, START, check, load, save, sha

LEFT = "Brass leg • contact"
RIGHT = "Brass leg • fixed"
PIN = "Dividers • single hinge"


def cast(paper,x,y):
    z,_,_,_ = paper.ray_cast(Vector((x,y,.1)),Vector((0.,0.,-1.)),.11)
    check(z is not None,"紙面の縁")
    return z.z


def raster(sc, dg, obj, vertex):
    """カメラの投影行列から、実メッシュの頂点を1280幅換算で求める。"""
    camera = sc.camera.evaluated_get(dg)
    clip = camera.calc_matrix_camera(dg,x=1280,y=720)
    p = clip @ camera.matrix_world.inverted() @ obj.matrix_world @ Vector((*vertex,1.))
    check(p.w>0, "針先がカメラの手前")
    return [round((1+p.x/p.w)*640,4),round((1-p.y/p.w)*360,4)]


def measure(sc,dg,paper,leg,hinge,local):
    # 原点は軸の先。実メッシュには先端の丸みがあるので最下点と分ける。
    obj = sc.objects[leg].evaluated_get(dg)
    world = local @ obj.matrix_world
    verts = obj.data.vertices
    xyz = np.empty(3*len(verts),dtype="f")
    verts.foreach_get('co',xyz)
    xyz = xyz.reshape(-1,3)
    point = world.translation
    height = point.z-cast(paper,point.x,point.y)
    projected = stage.follow(sc,obj.matrix_world.translation)
    axis = world.to_3x3()@Vector((0.,0.,1.))
    gauge = xyz@np.asarray(world[2][:3],dtype="f")
    lowest = xyz[gauge.argmin()]
    bottom = world@Vector(lowest)
    # 研いだ円錐の最初の輪。撮影票の軸（オブジェクト原点）と混同しない。
    rim = xyz[xyz[:,2]==xyz[:,2].min()]
    check(len(rim)>2 and np.linalg.norm(rim.mean(0))<1e-8,"先端の中心")
    center = raster(sc,dg,obj,rim.mean(0))
    check(np.linalg.norm(np.subtract(center,projected[:2]))<.01,"針先の投影")
    gap = bottom.z-cast(paper,bottom.x,bottom.y)
    top = point+float(np.max(xyz[:,2]))*axis
    return dict(origin_m=list(point),axis=list(axis),screen=projected[:2],rim_px=center,
                lowest_px=raster(sc,dg,obj,lowest),
                center_mm=round(height*1.e3,6),edge_mm=round(gap*1.e3,6),
                hinge_mm=round((top-hinge).length*1.e3,6) if hinge is not None else None)


def trial(folder,cut,take):
    file = folder/f"cut{cut:02}.blend"
    bpy.ops.wm.open_mainfile(filepath=str(file),load_ui=False,use_scripts=False)
    sc = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    sheet = sc.objects["Deckle edge"]
    # 05では紙ごと窓辺に移す。角度と高さは常に紙の座標で、投影だけを世界座標で測る。
    transform=sheet.evaluated_get(dg).matrix_world.copy()
    check(max(abs(v-1.) for v in transform.to_scale())<1e-6,"紙の縮尺")
    local=transform.inverted()
    paper = BVHTree.FromObject(sheet,dg)
    rows = []
    for step in range(sc.frame_end*2-1):
        f = 1+step*.5
        sc.frame_set(int(f),subframe=f%1.)
        bpy.context.view_layer.update()
        g = START[cut-1]+f-1.
        check(sheet.evaluated_get(dg).matrix_world==transform,'紙の移動')
        pin = local @ sc.objects[PIN].evaluated_get(dg).matrix_world.translation if cut==4 else None
        item = dict(G=g,F=f,left=measure(sc,dg,paper,LEFT,pin,local))
        if cut==4:
            item["right"] = measure(sc,dg,paper,RIGHT,pin,local)
        rows.append(item)
        if step%2==0:
            card = load(take/f"camera/{int(g)}.json")["camera"]
            for leg,key in [("left","tip"),("right","fixed")]:
                if leg in item:
                    check(np.linalg.norm(np.subtract(card[key][:2],item[leg]['screen']))<.01,g)
    return dict(file=file.name,sha256=sha(file),local=[list(v) for v in local],rows=rows)


def verify(folder,take,report):
    chart = trial(folder,4,take)
    study = trial(folder,5,take)
    down,up = chart["rows"],study["rows"]
    legs = [r[k] for r in down+up for k in ("left","right") if k in r]
    ref = down[0]["right"]["origin_m"]
    def endpoint(row):
        return row["left"]["center_mm"]<.0001
    data = dict(points=len(down)+len(up),min_edge_mm=min(r["edge_mm"] for r in legs),
                max_hinge_mm=max(r["hinge_mm"] or 0 for r in legs),
                fixed_drift_mm=1000.*max((Vector(ref)-Vector(r["right"]["origin_m"])).length for r in down),
                first_edge=next(r["G"] for r in down if r["left"]["edge_mm"]<=0),
                contact=next(r["G"] for r in down if endpoint(r)),
                release=next(r["G"] for r in up if not endpoint(r)),
                angle_change_deg=np.degrees(Vector(down[-1]["left"]["axis"]).angle(Vector(up[0]["left"]["axis"]))))
    print("CONTACT",data,flush=True)
    # 紙の厚さは海図0.52 mm、素描0.24 mm。先端の面取り・紙への食い込みが0.03 mm以下か。
    check(data["min_edge_mm"]>=-.03 and data["fixed_drift_mm"]<.001,"針・固定点")
    check(data["max_hinge_mm"]<.02 and data["angle_change_deg"]<.1,"蝶番・針の姿勢")
    check(data["contact"]==1713 and data["release"]>1751 and
          all(endpoint(r)==(r["G"]>=1713) for r in down) and
          all(endpoint(r)==(r["G"]<data["release"]) for r in up),"離着の逆転")
    save(report,dict(summary=data,chart=chart,study=study))
    focus = [r for r in down+up if 1711.5<=r["G"]<=1713.5 or 1751.5<=r["G"]<=1753.
             or 1765.5<=r["G"]<=1766.5]
    save(report.with_name("needle_summary.json"),dict(summary=data,frames=focus,sets={
        item["file"]:item["sha256"] for item in (chart,study)},report=sha(report)))


if __name__=="__main__":
    sets,take,target = sys.argv[sys.argv.index("--")+1:]
    verify(OUT/sets,OUT/take,OUT/target/"review/needle_geometry.json")
