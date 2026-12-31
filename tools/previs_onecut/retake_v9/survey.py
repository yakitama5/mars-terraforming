"""02の艤装検査。風で動く帆面と索の交点、舷側金物の到達を調べる。"""
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
import ship
import stage as s
import nau
from clock9 import OUT,check,save


def triple(v):
    return [round(x,3) for x in v]


def paths(root):
    for obj in root.children:
        if obj.name.startswith(("Standing rig","Sheet")):
            yield obj.name,[Vector(p.co[:3]) for p in obj.data.splines[0].points]
        if obj.name.startswith(("Spar","Yard")):
            m=obj.matrix_world
            yield obj.name,[m@Vector((0.,0.,p)) for p in [0.,max(t[2] for t in obj.bound_box)]]


def trial(sc,root,f):
    sc.frame_set(int(f),subframe=f%1)
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    sails={o.name:BVHTree.FromObject(o,dg) for o in root.children if o.name.startswith(("Mizzen","Course","Topsail"))}
    # 各帆の上縁に縫い付けた自分の帆桁は必ず触れる。それ以外の帆桁は判定する。
    sewn={"Yard":"Course","Yard.001":"Course","Yard.002":"Topsail","Yard.003":"Topsail",
          "Yard.004":"Course.001","Yard.005":"Course.001","Yard.006":"Topsail.001","Yard.007":"Topsail.001",
          "Yard • lateen":"Mizzen • lateen"}
    broad=[]
    for k,v in sails.items():
        for name,t in sails.items():
            if k<name and v.overlap(t):
                broad.append([k,name])
    lines=[]
    for name,path in paths(root):
        for cloth,surface in sails.items():
            if cloth==sewn.get(name):
                continue
            for a,b in zip(path,path[1:]):
                chord=b-a
                hit=surface.ray_cast(a,chord.normalized(),chord.length)[0]
                if hit and min((hit-path[0]).length,(hit-path[-1]).length)>.075:
                    lines.append([name,cloth,triple(path[0]),triple(path[-1]),triple(hit)])
                    break
    return dict(frame=f,near=broad,hits=lines)


def fit(sc):
    """四方からの検査用。レンダー形状を囲む直方体を直交カメラに収める。"""
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    cam = sc.camera
    axis = cam.matrix_world.inverted()
    vertices = []
    # 船殻はコレクションのインスタンス。シーン直下だけを数えると竜骨が切れる。
    for item in graph.object_instances:
        obj = item.object
        if obj.type not in ("MESH", "CURVE", "SURFACE") or obj.hide_render:
            continue
        transform = axis @ item.matrix_world
        vertices.extend(transform @ Vector(v) for v in obj.bound_box)
    check(vertices and min(-p.z for p in vertices) > cam.data.clip_start and
          max(-p.z for p in vertices) < cam.data.clip_end, "船体のクリップ")
    left, right = min(p.x for p in vertices), max(p.x for p in vertices)
    bottom, top = min(p.y for p in vertices), max(p.y for p in vertices)
    ratio = sc.render.resolution_x/sc.render.resolution_y
    cam.location += cam.matrix_world.to_quaternion() @ Vector(((right+left)/2, (top+bottom)/2, 0.))
    cam.data.ortho_scale = max(right-left, (top-bottom)*ratio)*1.08
    bpy.context.view_layer.update()


def main():
    sc=s.reset(1280,16,cpu=True) if '--views' in sys.argv else s.reset(640,8,cpu=True)
    sc.frame_end=180
    root,_,_=ship.vessel()
    rig=nau.Loft(root,sc)
    rig.rig()
    sequence=[1,46,90,134,180]
    if "--views" in sys.argv:
        sc.frame_set(85)
        sc.render.film_transparent=False
        sc.render.use_motion_blur=False
        sc.camera.data.type='ORTHO'
        sc.camera.data.dof.use_dof=False
        s.world((.66,.78,.9),.48)
        s.light("Dry dock","SUN",(1.,.92,.79),3.21,(-16.,-20.,48.),(0.,0.,6.),8.)
        for index,view in enumerate([(0.,-56.,13.),(2.,68.,41.),(-15.,-24.,57.),(51.,-8.,17.)]):
            s.place(sc.camera,view,(1.,0.,11.6))
            fit(sc)
            sc.render.filepath=str(OUT/"DrydockR2/raw"/f"{index+1:04}.png")
            bpy.ops.render.render(write_still=True)
        return
    if "--full" in sys.argv:
        sequence=[x/2 for x in range(1,362)]
    frames=[trial(sc,root,f) for f in sequence]
    fails={(n[0],n[1]):n for frame in frames for n in frame['hits']}
    for item in fails.values():
        print("RAY",item)
    print("PAIRS", {tuple(v) for frame in frames for v in frame["near"]})
    print("CHECKED",len(frames),"CLASHES",len(fails))
    save(OUT/"evidenceR1/rig.json",dict(frames=frames,anchors=getattr(rig,'anchors',[])))
    if "--full" in sys.argv:
        check(not fails and not any(t['near'] for t in frames),"帆がほかの帆または索と交差")


if __name__=="__main__":
    main()
