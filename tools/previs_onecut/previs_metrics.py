"""24fpsの原画を評価し、画面上の矩形とカメラ移動を記録する。"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from v4.s02_skies import SUN_DIRECTION
from v4.s02_timing import scene_frame


def project(points, lens, near):
    front=points[:,2] > near
    if not front.any():
        return dict(out=True,clipped=True,area=0.)
    p=points[front]
    xy=.5+p[:,:2]/p[:,2:]*[lens/36.,-lens/20.25]
    bounds=np.stack([xy.min(axis=0),xy.max(axis=0)])
    x,y=np.clip(bounds,0,1)
    extent=y-x
    return dict(out=bool(min(extent)<=0),clipped=bool(not front.all() or bounds.min()<0 or bounds.max()>1),
                bounds=bounds.round(5).tolist(),area=round(float(np.prod(extent)),7))


def sphere(center, angle, lens):
    d=Vector(center).normalized()
    x=d.orthogonal().normalized()
    y=d.cross(x)
    t=np.arange(180)[:,None]*math.tau/180
    points=np.array(d)*math.cos(angle)+math.sin(angle)*(np.cos(t)*np.array(x)+np.sin(t)*np.array(y))
    return project(points,lens,0.00001)


def coverage(objs, graph, camera, cam):
    parts=[]
    for obj in objs:
        if obj.hide_render:
            continue
        evaluated=obj.evaluated_get(graph)
        vertices=evaluated.data.vertices
        if not len(vertices):
            continue
        raw=np.empty((len(vertices),3),np.float32)
        vertices.foreach_get("co",raw.ravel())
        matrix=np.array(camera@evaluated.matrix_world)
        xyz=raw[::max(1,len(vertices)//18000)]@matrix[:3,:3].T+matrix[:3,3]
        parts.append(xyz)
    if not parts:
        return {"hidden":True,"area":0.,"out":True,"clipped":False}
    xyz=np.concatenate(parts)
    xyz[:,2]*=-1
    box=project(xyz,cam.lens,cam.clip_start)
    box["closest_sample_m"]=round(float(np.linalg.norm(xyz,axis=1).min()),5)
    return box


def scene02(sc):
    groups={}
    # GLBの骨表示用Icosphereはレンダーに含まれない。
    shapes={bone.custom_shape for o in sc.objects if o.type=="ARMATURE" for bone in o.pose.bones}
    for key in ("Woolly Mammoth","Hunter A","Hunter B","Hunter C"):
        root=sc.objects[key]
        grip=next((o for o in root.children_recursive if o.name.startswith("Spear grip")),None)
        spear=[] if grip is None else [o for o in grip.children_recursive if o.type=="MESH"]
        groups[key]=[o for o in root.children_recursive if o.type=="MESH" and o not in spear and o not in shapes and not o.name.startswith("Icosphere")]
        if grip is not None:
            groups["Spear "+key[-1]]=spear
    if "ship_glint" in sc.objects:
        groups["glint"]=[sc.objects["ship_glint"]]
    return groups


def inspect(sc,groups):
    sun=next(n for n in sc.world.node_tree.nodes if n.label=="Fixed world bearing of the Sun")
    rows=[]
    previous=None
    cam=sc.camera
    for frame in range(sc.frame_start,sc.frame_end+1):
        sc.frame_set(frame)
        graph=bpy.context.evaluated_depsgraph_get()
        matrix=cam.matrix_world.copy()
        inv=matrix.inverted()
        q=matrix.to_quaternion()
        if previous is not None:
            q.make_compatible(previous)
        previous=q
        # 世界の鉛直に対するカメラ右軸の傾き。
        roll=math.degrees(math.atan2(matrix[2][0],matrix[2][1]))
        subjects={key:coverage(objs,graph,inv,cam.data) for key,objs in groups.items()}
        if "Mars" in sc.objects:
            body=sc.objects["Mars"]
            if not body.hide_render:
                center=inv@body.matrix_world.translation
                center.z*=-1
                subjects["Mars"]=sphere(center,math.asin(body.dimensions.x*.5/center.length),cam.data.lens)
        if frame<=45 and "title" in sc.objects:
            o=sc.objects["title"]
            points=np.array([inv@o.matrix_world@Vector(p) for p in o.bound_box])
            points[:,2]*=-1
            subjects["title"]=project(points,cam.data.lens,cam.data.clip_start)
        if frame>scene_frame(50):
            ray=q.inverted()@Vector(tuple(s.default_value for s in sun.inputs))
            if 117<=frame<=141:
                delta=center.xy/center.z + ray.xy/ray.z
                subjects["Mars"]["sun_distance_px"]=float(delta.length*cam.data.lens*854/36)
            ray.z*=-1
            subjects["Sun"]=sphere(ray,math.radians(.57),cam.data.lens)
        rows.append(dict(frame=frame,preview=(frame+1)//2 if frame%2 else None,
                         pos=list(matrix.translation),aim=list(-matrix.col[2].xyz),quat=list(q),roll=roll,
                         lens=cam.data.lens,subjects=subjects))
        if frame%100==0:
            print("METRICS",frame,flush=True)
    return rows


def stats(rows,fps):
    def column(key):
        return np.array([row[key] for row in rows])
    velocity=np.gradient(column("pos"),axis=0)*fps
    speed=np.linalg.norm(velocity,axis=1)
    accel=np.linalg.norm(np.gradient(velocity,axis=0)*fps,axis=1)
    q=column("quat")
    q/=np.linalg.norm(q,axis=1)[:,None]
    omega=np.degrees(2*np.arccos(np.clip((q[1:]*q[:-1]).sum(axis=1),-1.,1.)))*fps
    omega=np.r_[0,omega]
    alpha=np.gradient(omega)*fps
    roll_rate=np.degrees(np.gradient(np.unwrap(np.radians(column("roll")))))*fps
    flags=[]
    for i,row in enumerate(rows):
        row.update(speed=float(speed[i]),acceleration=float(accel[i]),angular_speed=float(omega[i]),
                   angular_acceleration=float(alpha[i]),roll_rate=float(roll_rate[i]))
        reasons=[]
        for k,arr,limit in [("acceleration",accel,20),("angular_acceleration",alpha,300),("roll_rate",roll_rate,45)]:
            if abs(arr[i])>limit:
                reasons.append(k)
        for name,arr in [("speed",speed),("angular_speed",omega)]:
            window=arr[max(0,i-fps+1):i+1]
            if len(window)==fps and min(window)>.05 and np.ptp(window)<.01*np.mean(window):
                reasons.append("constant_"+name)
        for key,coverage in row["subjects"].items():
            if coverage.get("closest_sample_m",1.)<.04:
                reasons.append("contact:"+key)
            if row["frame"]>=585 and key.startswith(("Woolly","Hunter","Spear")) and (coverage["clipped"] or coverage["out"]):
                reasons.append("edge:"+key)
        if reasons:
            flags.append(dict(frame=row["frame"],reasons=reasons))
    return flags


def report(sc,path,iteration):
    rows=inspect(sc,scene02(sc))
    flags=stats(rows,sc.render.fps)
    previous=json.loads((path.parent/"scene01/handoff.json").read_text())
    sc.frame_set(1)
    error=np.abs(np.array(previous["camera_world"])-np.asarray(sc.camera.matrix_world))
    join=dict(camera_matrix_max_abs=float(error.max()),
              lens_delta_mm=sc.camera.data.lens-previous["lens_mm"],
              mars_delta_m=float(np.linalg.norm(np.asarray(sc.objects["Mars"].location)-previous["mars_center"])),
              glint_delta_m=float(np.linalg.norm(np.asarray(sc.objects["ship_glint"].location)-previous["ship_world"])),
              title=sc.objects["title"].data.body)
    result=dict(fps=sc.render.fps,preview_fps=sc.render.fps/2,frames=rows,flags=flags,join=join,
                note="左上原点。速度m/s、加速度m/s²、角度は度。被写体は評価済み各メッシュ約1.8万点、火星と太陽は球の接線、題字は境界箱の投影矩形。遮蔽と透明度は面積に含めない。太陽は光芒を除く。速度0.05超、1秒間変動1%未満を等速候補とする。加速度20m/s²・角加速度300度/s²・ロール速度45度/s超過、レンズから4cm未満、585f以降の追走画面切れを要確認とする。")
    (path/f"motion_metrics_iter_{iteration}.json").write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
    print("CHECK",join,"FLAGGED",len(flags),flush=True)


if __name__=="__main__":
    report(bpy.context.scene,Path(bpy.data.filepath).parent,int(sys.argv[-1]))
