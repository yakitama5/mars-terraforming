"""Scene03 24fps の投影、原点移動を除く運動、手と槍および足裏の検査。"""
from pathlib import Path
import json
import sys
import math

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from previs_metrics import scene02,coverage,stats
from v4 import s02_terrain as tr


def relative_grip(root,graph):
    grip=next(o for o in root.children_recursive if o.name.startswith("Spear grip"))
    arm=grip.parent.evaluated_get(graph)
    hand=arm.matrix_world@arm.pose.bones[grip.parent_bone].matrix
    return np.array(hand.inverted()@grip.evaluated_get(graph).matrix_world)


def sole(objs,graph,cache,key):
    # 最低部の頂点近傍を追跡する。支持脚の切替時は同じ頂点を追えないため判定外。
    lowest=None
    for obj in objs:
        if obj.hide_render or "hair" in obj.name:
            continue
        evaluated=obj.evaluated_get(graph)
        verts=evaluated.data.vertices
        if not len(verts):
            continue
        mat=np.asarray(evaluated.matrix_world)
        v=np.empty((len(verts),3),np.float32)
        verts.foreach_get("co",v.ravel())
        z=v@mat[2,:3]+mat[2,3]
        if lowest is None or z.min()<lowest[0]:
            lowest=(z.min(),obj.name,v,mat,z)
    if lowest is None:
        return {}
    floor,name,v,mat,z=lowest
    indices=np.flatnonzero(z<floor+.025)
    pts=v[indices]@mat[:3,:3].T+mat[:3,3]
    mid=np.median(pts,axis=0)
    indices=indices[np.linalg.norm(pts-mid,axis=1)<.17]
    if not len(indices):
        indices=np.array([np.argmin(z)])
    world=v[indices]@mat[:3,:3].T+mat[:3,3]
    loc=tr.STAGE_ROTATION.inverted()@(Vector(np.median(world,axis=0))-tr.ORIGIN)
    report={"bottom_gap_m":round(float(floor-tr.ORIGIN.z-tr.height(loc.x,loc.y)),5)}
    if key in cache:
        last,idx,prior=cache[key]
        if name==last:
            common,a,b=np.intersect1d(idx,indices,return_indices=True)
            if len(common)>=3:
                report["contact_motion_xy_m"]=round(float(np.median(np.linalg.norm((world[b]-prior[a])[:,:2],axis=1))),5)
    cache[key]=(name,indices,world)
    return report


def report(sc,path,iteration):
    previous=json.loads((path.parent/"scene02/end_state.json").read_text())
    cam=sc.camera
    ocean=sc.objects["S03_Ocean_Hero"]
    moon=sc.objects["S03_Full_Moon"]
    groups=scene02(sc)
    groups.pop("glint",None)
    groups["Moon"]=[moon]
    groups["Ocean"]=[ocean]
    groups["Veil"]=[sc.objects["S03_Moon_CirrusVeil"]]
    reference={}
    cache={}
    join={}
    rows=[]
    last=None
    fps=sc.render.fps
    for f in range(0,sc.frame_end+1):
        sc.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        matrix=cam.matrix_world.copy()
        inv=matrix.inverted()
        q=matrix.to_quaternion()
        if last is not None:
            q.make_compatible(last)
        last=q
        if f<=1:
            expected=previous if f else previous["previous"]
            join[f]=dict(camera_max=float(np.max(np.abs(np.array(matrix)-expected["camera_world"]))),
                         lens_delta=cam.data.lens-expected["lens_mm"],
                         actors={key:float(np.max(np.abs(np.asarray(sc.objects[key].matrix_world)-item["world"])))
                                 for key,item in expected["actors"].items()})
        if not f:
            before=np.array(matrix.translation)
            continue
        subjects={key:coverage(objs,graph,inv,cam.data) for key,objs in groups.items()}
        for name in ("Woolly Mammoth","Hunter A","Hunter B","Hunter C"):
            if not subjects[name]["out"]:
                subjects[name].update(sole(groups[name],graph,cache,name))
            if name.startswith("Hunter") and f<148:
                grip=relative_grip(sc.objects[name],graph)
                subjects["Spear "+name[-1]]["hand_matrix_delta"]=float(np.max(np.abs(grip-reference.setdefault(name,grip))))
        roll=math.degrees(math.atan2(matrix[2][0],matrix[2][1]))
        # 海面の基準位置 Z240m。演出上の原点移動を実際の海面変位から差し引く。
        offset=ocean.matrix_world.translation.z+24.
        rows.append(dict(frame=f,preview=(f+1)//2 if f%2 else None,pos=list(matrix.translation-Vector((0,0,offset))),
                         world_pos=list(matrix.translation),stage_offset_z=offset,wave=ocean.modifiers["Ocean"].time,
                         aim=list(-matrix.col[2].xyz),quat=list(q),roll=roll,lens=cam.data.lens,
                         focus=cam.data.dof.focus_distance,subjects=subjects))
        if f%60==0:
            print("METRICS",f,flush=True)
    flags=stats(rows,fps)
    world=np.array([r["world_pos"] for r in rows])
    velocity=np.gradient(world,axis=0)*fps
    acceleration=np.gradient(velocity,axis=0)*fps
    entry=np.diff(np.vstack([before,world[:3]]),axis=0)
    join["step_xyz_m"]=entry.tolist()
    lens_rate=np.gradient([r["lens"] for r in rows])*fps
    for i,r in enumerate(rows):
        r.update(world_speed=float(np.linalg.norm(velocity[i])),world_acceleration=float(np.linalg.norm(acceleration[i])),lens_rate=float(lens_rate[i]))
        for name,box in r["subjects"].items():
            visible=(name.startswith(("Woolly","Hunter","Spear")) and i<76 or name=="Moon" and i>=75)
            if visible and (box["out"] or box["clipped"]):
                flags.append(dict(frame=r["frame"],reasons=["edge:"+name]))
    result=dict(fps=fps,preview_fps=fps/2,frames=rows,flags=flags,join=join,
                note="左上原点。pos・速度・加速度は海と共通の移動を相殺、world_は実座標。単位m、秒、度、mm。被写体面積は評価後各メッシュ約1.8万点の投影外接矩形で遮蔽や薄雲の透明度を含めない。海は視野外に続く。1秒間変動1%未満かつ0.05超の等速、加速度20、角加速度300、ロール速度45超、カメラ4cm以内、追走76までと月76以降の切れを記録。支持候補の最低2.5cmの同一頂点3点以上で1コマ当たり水平移動中央値。地形高は解析面からの概算で根や足裏の伸縮を含む。握りは手ボーンからの槍相対行列の変化。")
    (path/f"motion_metrics_iter_{iteration}.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    print("CHECK",join,"FLAGGED",len(flags),flush=True)


if __name__=="__main__":
    report(bpy.context.scene,Path(bpy.data.filepath).parent,int(sys.argv[-1]))
