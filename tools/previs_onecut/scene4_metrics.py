"""Scene04 原画の画角・接地・手指・支持腕・透過図投影を時系列で検査。"""
from pathlib import Path
import json,sys,math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from previs_metrics import stats
from v4.scenes import s04_workshop_to_pad as old

def meshes(obj):
    return [o for o in [obj,*obj.children_recursive] if o.type=="MESH"]

def points(obj,graph):
    ev=obj.evaluated_get(graph)
    v=np.empty((len(ev.data.vertices),3),np.float32)
    ev.data.vertices.foreach_get("co",v.ravel())
    return v

def apply(mat,xyz):
    m=np.array(mat)
    return xyz@m[:3,:3].T+m[:3,3]

def screen(cam,p):
    return np.array([.5-cam.shift_x,.5+cam.shift_y/.5625])+p[:,:2]/(-p[:,2:])*[cam.lens/36.,-cam.lens/20.25]

def box(cam,parts):
    if not parts:
        return dict(hidden=True,area=0.,out=True,clipped=False)
    p=np.concatenate(parts)
    close=float(np.linalg.norm(p,axis=1).min())
    valid=(-p[:,2]>cam.clip_start)&(-p[:,2]<cam.clip_end)
    if not valid.any():return dict(out=True,clipped=True,area=0.,closest_sample_m=close)
    xy=screen(cam,p[valid])
    bounds=np.stack([xy.min(axis=0),xy.max(axis=0)])
    low,high=np.clip(bounds,0,1)
    return dict(bounds=bounds.round(5).tolist(),area=round(float(np.prod(high-low)),7),out=bool(min(high-low)<=0),
                clipped=bool(not valid.all() or bounds.min()<0 or bounds.max()>1),closest_sample_m=round(close,5))

def rig_data(body,graph):
    fingers={}
    me=body.evaluated_get(graph).data
    for key in ("R_Index3","R_Mid3","R_Thumb3","L_Index3","L_Mid3","L_Ring3","L_Thumb3","L_Pinky3","R_Pinky3","R_Ring3"):
        group=body.vertex_groups[key].index
        ids=[v.index for v in me.vertices if any(g.group==group and g.weight>.24 for g in v.groups)]
        remap={v:i for i,v in enumerate(ids)}
        tris=[tuple(remap[j] for j in t.vertices) for t in me.loop_triangles if all(j in remap for j in t.vertices)]
        fingers[key]=(ids,tris)
    groups={}
    names=[g.name for g in body.vertex_groups]
    for v in me.vertices:
        if not v.groups:continue
        key=names[max(v.groups,key=lambda g:g.weight).group]
        for label,parts in {"head":("Head",),"right":("R_Hand","R_Thumb","R_Index","R_Mid","R_Ring","R_Pinky"),
                            "left":("L_Hand","L_Thumb","L_Index","L_Mid","L_Ring","L_Pinky")}.items():
            if key.startswith(parts):groups.setdefault(label,[]).append(v.index)
    return fingers,groups

def scan_contact(f,xyz,fingers,pen,rule,tip,pencil_bvh,rule_bvh,proj,cam,rule_normal):
    report={}
    tip_ws=apply(pen.matrix_local,tip)
    entry=tip_ws[tip_ws[:,2].argmin()]
    report["lowest_m"]=entry.tolist()
    report["paper_gap_mm"]=round(float((entry[2]-.7825)*1000),4)
    report["tip_xy"]=screen(cam,apply(proj,entry[None]))[0].tolist()
    report["rule_edge_offset_mm"]=float(1000*((Vector(entry)-rule.location).dot(rule_normal)+.02546))
    report["fingers"]={}
    for k,(idx,tri) in fingers.items():
        right=k.startswith("R")
        obj=pen if right else rule
        pts=apply(obj.matrix_local.inverted(),xyz[idx])
        bvh=BVHTree.FromPolygons(pts,tri)
        prop=pencil_bvh if right else rule_bvh
        gap=min(prop.find_nearest(p)[3] for p in pts)
        hit=bvh.overlap(prop)
        item=dict(triangle_overlaps=len(hit),vertex_gap_mm=round(1000*gap*obj.scale.x,4))
        if right:
            axis=min([bvh.find_nearest(Vector((0.,0.,j*.0005))) for j in range(32,158)],key=lambda hit:hit[3])
            item.update(axis_mm=round(axis[3]*1000,4),along_mm=round(axis[0].z*1000,4))
        report["fingers"][k]=item
    return report

def bvh(obj,graph,mat):
    ev=obj.evaluated_get(graph)
    p=apply(mat@ev.matrix_world,points(obj,graph))
    return p,BVHTree.FromPolygons(p,[list(t.vertices) for t in ev.data.polygons])

def sleeve(sc,graph,cam,body):
    rays=[]
    # 第4回f172、960×540原寸で左脇の白い隆起を横切る画素。
    for x in range(861,889,2):
        for y in range(421,467,2):
            ray=cam.matrix_world.to_quaternion()@Vector(((x-480)/960,(270-y)/960,-cam.data.lens/36.))
            ok,pos,n,i,o,mat=sc.ray_cast(graph,cam.location,ray)
            if not ok or o.type!="MESH":continue
            ev=o.evaluated_get(graph).data
            if i<0 or i>=len(ev.polygons):continue
            face=ev.polygons[i]
            material=ev.materials[face.material_index].name if ev.materials else ""
            if o==body and material in ("Ivory oxford","Cuff"):
                rays.append([x,y,material,i,list(face.vertices)])
    return rays
def report(sc,folder,it):
    ob=sc.objects
    cam=sc.camera
    root=ob["Workshop_Root"]
    designer=ob["Harbor designer"]
    arm=next(o for o in designer.children_recursive if o.type=="ARMATURE")
    body=max(meshes(designer),key=lambda obj:len(obj.data.vertices))
    pen,rule=ob["WS_Tripo_Pencil4K"],ob["WS_Forma_BrassRuler"]
    tip=meshes(pen)[0]
    ruler=meshes(rule)[0]
    sheet=ob["WS_Blueprint_Sheet"]
    ov=ob["S04_Blueprint_MaterializeOverlay"]
    ocean=ob["S03_Ocean_Hero"]
    moon=ob["S03_Full_Moon"]
    groups=dict(Moon=[moon],sea=[ocean],paper=[sheet],pencil=[tip],ruler=[ruler],lamp=meshes(ob["WS_Bankers_Lamp"]),
                designer=meshes(designer),sleeve=[ob["L_Rolled sleeve"]],overlay=[ov])
    stages=[ob["Saturn stage "+str(i)] for i in (1,2,3)]
    for i,o in enumerate(stages):
        groups["stage"+str(i+1)]=meshes(o)
    groups["rocket"]=sum((meshes(o) for o in stages),[])
    groups["tower"]=meshes(ob["Tower mirror"])
    arms=[o for o in ob if o.name.startswith("Swing arm ")]
    groups["arms"]=sum((meshes(o) for o in arms),[])
    prev=json.loads((folder.parent/"scene03/end_state.json").read_text())
    rows=[]
    join={}
    sc.frame_set(1)
    graph=bpy.context.evaluated_depsgraph_get()
    fingers,bone_groups=rig_data(body,graph)
    tip_xyz,pen_tree=bvh(tip,graph,pen.matrix_world.inverted())
    _,rule_tree=bvh(ruler,graph,rule.matrix_world.inverted())
    qlast=None
    prior_right=None
    transported=0.
    frames={}
    for f in range(0,sc.frame_end+1):
        sc.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        world=cam.matrix_world.copy()
        inv=world.inverted()
        q=world.to_quaternion()
        if qlast:q.make_compatible(qlast)
        qlast=q.copy()
        wave=ocean.modifiers["Ocean"].time
        if f<2:
            old_frame=prev if f else prev["previous"]
            join[f]=dict(camera_max=float(np.max(np.abs(np.array(world)-old_frame["camera_world"]))),
                         lens_delta=cam.data.lens-old_frame["lens_mm"],
                         moon_delta=(moon.matrix_world.translation-Vector(old_frame["moon"]["position"])).length,
                         wave_delta=wave-old_frame["ocean"]["wave_time"])
            if not f:
                before=world.translation.copy()
                continue
        # 直下視では世界鉛直に対する角の定義が発散するため、視線に沿った回転を別途積算。
        right=world.col[0].xyz
        view=-world.col[2].xyz
        if f==332:transported=0.
        elif prior_right is not None:
            old_right=prior_view.rotation_difference(view)@prior_right
            transported+=math.degrees(math.atan2(old_right.cross(right).dot(-view),old_right.dot(right)))
        prior_right=right.copy()
        prior_view=view.copy()
        roll=math.degrees(math.atan2(world[2][0],world[2][1])) if abs(view.z)<.99999999 else None
        cache={}
        def coords(o):
            if o.name not in cache:
                if o.hide_render:return None
                data=points(o,graph)
                if not len(data):return None
                if o!=body:data=data[::max(1,len(data)//14000)]
                cache[o.name]=apply(inv@o.matrix_world,data)
            return cache[o.name]
        subjects={}
        for name,objs in groups.items():
            subjects[name]=box(cam.data,[x for o in objs if (x:=coords(o)) is not None])
        row=dict(frame=f,preview=(f+1)//2 if f%2 else None,pos=list(world.translation),quat=list(q),aim=list(view),roll=transported,
                 roll_horizon=roll,lens=cam.data.lens,focus=cam.data.dof.focus_distance,shift=[cam.data.shift_x,cam.data.shift_y],
                 subjects=subjects,wave=wave)
        if f<=331:
            p=coords(body)
            for name,ids in bone_groups.items():
                subjects[name]=box(cam.data,[p[ids]])
            local=apply(root.matrix_world.inverted()@world,p)
            row["pose"]={}
            for name in ("Head","R_Hand","L_Hand","R_Forearm","L_Forearm"):
                pose=root.matrix_world.inverted()@arm.matrix_world@arm.pose.bones[name].matrix
                row["pose"][name]=dict(xyz=list(pose.translation),q=list(pose.to_quaternion()))
                if name.endswith("Hand"):
                    tool=pen if name.startswith("R") else rule
                    row["pose"][name]["relative"]=np.array(tool.matrix_local.inverted()@pose).round(6).tolist()
            row["hand_min_z"]={k:float(local[bone_groups[k],2].min()) for k in ("left","right")}
            row["sleeve_desk"]={}
            for side in ("L_","R_"):
                cuff=ob[side+"Rolled sleeve"]
                v=apply(root.matrix_world.inverted()@cuff.matrix_world,points(cuff,graph))
                overlap=v[(v[:,0]<.52)&(v[:,0]>-1.38)&(v[:,1]>0.)&(v[:,1]<1.24)]
                if len(overlap):
                    row["sleeve_desk"][side]=round(float(overlap[:,2].min()-.78),6)
            if f<=331:
                normal=rule.matrix_local.to_quaternion()@Vector((1.,0.,0.))
                row["contact"]=scan_contact(f,local,fingers,pen,rule,tip_xyz,pen_tree,rule_tree,inv@root.matrix_world,cam.data,normal)
            if f==172:
                frames["sleeve"]=sleeve(sc,graph,cam,body)
            if f>=324:
                p=np.array([inv@sheet.matrix_world@Vector((old.BP_ROCKET_AXIS_X_NORM-.5,(.5-y)*.5625,0.)) for y in (old.BP_ROCKET_TIP_Y_NORM,old.BP_ROCKET_BOT_Y_NORM)])
                row["axis_px"]=(screen(cam.data,p)*[1920,1080]).tolist()
        else:
            p=np.array([inv@ov.matrix_world@Vector((1.2*(old.BP_ROCKET_AXIS_X_NORM-.5),.675*(.5-y),0.)) for y in (old.BP_ROCKET_TIP_Y_NORM,old.BP_ROCKET_BOT_Y_NORM)])
            projected=screen(cam.data,p)*[1920,1080]
            tipz=130.54+stages[2].location.z
            pts=np.array([inv@Vector((800.,0.,z)) for z in (tipz,20.)])
            actual=screen(cam.data,pts)*[1920,1080]
            row.update(axis_px=actual.tolist(),paper_px=projected.tolist(),stage_z=[o.location.z for o in stages],
                       axis_error=np.linalg.norm(actual-projected,axis=1).tolist(),arms_angle=[o.rotation_euler.z for o in arms])
            # 比較のため、離れていく上段の変位を除いた組立完了時の基準先端も記録。
            fixed=screen(cam.data,np.array([inv@Vector((800.,0.,130.54))]))[0]*[1920,1080]
            row["nominal_tip_error"]=float(np.linalg.norm(fixed-projected[0]))
            if f>=332:
                row["support"]=clearance(graph,groups,arms)
        rows.append(row)
        if f%36==0:print("METRICS",f,flush=True)
    flags=stats(rows[:331],sc.render.fps)+stats(rows[331:],sc.render.fps)
    for segment in (rows[:331],rows[331:]):
        for field in ("shift","lens","focus"):
            deriv=np.gradient(np.asarray([r[field] for r in segment]),axis=0)*24
            for r,d in zip(segment,deriv):
                r[field+"_rate"]=np.asarray(d).tolist()
    for previous,row in zip(rows[:330],rows[1:331]):
        for name,pose in row["pose"].items():
            prior=previous["pose"][name]
            pose["speed_mps"]=math.dist(pose["xyz"],prior["xyz"])*24
            pose["delta_deg"]=2*math.degrees(math.acos(min(1.,abs(float(np.dot(pose["q"],prior["q"]))))))
    join["velocity_mps"]=[list((Vector(rows[0]["pos"])-before)*24),list((Vector(rows[1]["pos"])-Vector(rows[0]["pos"]))*24)]
    join["paper_delta_px"]=np.linalg.norm(np.subtract(rows[331]["axis_px"],rows[330]["axis_px"]),axis=1).tolist()
    join["stage_switch_m"]=float(np.linalg.norm(np.subtract(rows[331]["pos"],rows[330]["pos"])))
    summary=dict(fps=24,preview_fps=12,frames=rows,flags=flags,join=join,extra=frames,
                 note="投影は左上原点。面積は評価済みメッシュの標本の外接矩形と画面の共通部分。遮蔽・透明度は含めない。速度m/s、加速度m/s²、角度は度。視線とともに移動する基準からのロールを積算し、水平基準角は直下視を除き別記。f331→332は全面の紙を挟んだ座標切替として別測定。毎秒0.05を超え1秒間の速度変動が1%未満を等速候補、20m/s²、300度/s²、ロール45度/sを超えた場合を要確認。指先は末節骨の重み0.24超の面と実際の道具の三角形を比較。紙軸は1920幅換算。")
    (folder/f"motion_metrics_iter_{it}.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2,allow_nan=False))
    print("JOIN",join,"FLAGS",len(flags),flush=True)
def clearance(graph,groups,arms):
    # 支持腕と機体について相手機体と矩形が交差する場合のみ三角形交差を検査。
    craft=[]
    for o in groups["rocket"]:
        xyz=apply(o.matrix_world,points(o,graph))
        if not len(xyz):continue
        craft.append((o,xyz,xyz.min(axis=0),xyz.max(axis=0)))
    results={}
    for arm in arms:
        hits=[]
        gap=1.e5
        for ob in meshes(arm):
            xyz=apply(ob.matrix_world,points(ob,graph))
            lo,hi=xyz.min(axis=0),xyz.max(axis=0)
            arm_tree=None
            for o,pts,a,b in craft:
                distance=np.linalg.norm(np.maximum(0.,np.maximum(lo-b,a-hi)))
                gap=min(gap,distance)
                if distance>0:continue
                if arm_tree is None:
                    arm_tree=BVHTree.FromPolygons(xyz,[t.vertices[:] for t in ob.data.polygons])
                tree=BVHTree.FromPolygons(pts,[t.vertices[:] for t in o.data.polygons])
                overlap=tree.overlap(arm_tree)
                if overlap:hits.append([o.name,len(overlap)])
        results[arm.name]=dict(aabb_min_m=round(float(gap),5),intersections=hits)
    return results

if __name__=="__main__":
    report(bpy.context.scene,Path(bpy.data.filepath).parent,int(sys.argv[-1]))
