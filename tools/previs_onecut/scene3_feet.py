"""走者の靴底を実測し、支持中の足の後退を脚の回転で抑える。"""
from pathlib import Path
import json
import sys
import math
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from v4.s02_terrain import STAGE_ROTATION, ORIGIN, height

END=130


def clearance(v):
    p=STAGE_ROTATION.inverted()@(Vector(v)-ORIGIN)
    return p.z-height(p.x,p.y)


def sample(sc,actors):
    samples={name+s:[] for name in actors for s in "LR"}
    for f in range(1,END+1):
        sc.frame_set(f)
        graph=bpy.context.evaluated_depsgraph_get()
        for name,(arm,body,groups) in actors.items():
            rig=arm.evaluated_get(graph)
            obj=body.evaluated_get(graph)
            data=obj.data.vertices
            pts=np.empty((len(data),3),np.float32)
            data.foreach_get("co",pts.ravel())
            mat=np.array(obj.matrix_world)
            for s,ids in groups.items():
                world=pts[ids]@mat[:3,:3].T+mat[:3,3]
                chains=[rig.matrix_world@rig.pose.bones[s+"_"+k].matrix for k in ("Thigh","Calf","Foot","ToeBase")]
                thigh,knee,ankle,ball=[m.translation for m in chains]
                low=world[world[:,2].argmin()]
                samples[name+s].append(dict(foot=world,bones=chains,gap=clearance(low),ball=clearance(ball),heel=clearance(ankle)))
    return samples


def identify(samples):
    # 各靴で足首が低く、足裏が平らな時点を選び、以降も同一頂点を追う。
    for rows in samples.values():
        row=min(rows,key=lambda r:r["heel"]+.3*abs(r["ball"]-.064))
        foot=row["foot"]
        ankle,ball=[np.array(m.translation) for m in row["bones"][2:]]
        for k,center in (("heel",ankle),("ball",ball)):
            region=np.flatnonzero(np.linalg.norm(foot[:,:2]-center[:2],axis=1)<.045)
            assert len(region)
            ids=region[foot[region,2].argsort()[:12]]
            for r in rows:
                r[k+"_xyz"]=np.mean(r["foot"][ids],axis=0)
                r[k+"_gap"]=clearance(r[k+"_xyz"])


def stances(rows):
    spans=[]
    for i,r in enumerate(rows):
        if r["gap"]>.032 or r["ball"]>.115:
            continue
        if not spans or i!=spans[-1][-1]+1:
            spans.append([])
        spans[-1].append(i)
    return [ids for ids in spans if len(ids)>=3]


def report(samples,spans):
    result={}
    for name,rows in samples.items():
        used=set(i for ids in spans[name] for i in ids[1:-1])
        frames=[]
        summary={}
        for i,row in enumerate(rows):
            part=dict(frame=i+1,central=i in used,sole_gap=round(row["gap"],5))
            for k in ("heel","ball"):
                xyz=row[k+"_xyz"]
                part[k]=dict(xyz=xyz.round(6).tolist(),gap=round(row[k+"_gap"],5),
                             xy_step=round(float(np.linalg.norm(xyz[:2]-rows[i-1][k+"_xyz"][:2])),5) if i else None)
            frames.append(part)
        for k in ("heel","ball"):
            steps=[r[k]["xy_step"] for i,r in enumerate(frames) if i in used and i-1 in used and max(r[k]["gap"],frames[i-1][k]["gap"])<.045]
            summary[k]=[len(steps),round(float(np.median(steps)),5) if steps else None,max(steps,default=None)]
        result[name]=dict(stance=[[s[0]+1,s[-1]+1] for s in spans[name]],summary=summary,frames=frames)
    return result


def targets(rows,spans):
    offsets=np.zeros((len(rows),3))
    for ids in spans:
        fixed=np.array([rows[i]["ball_xyz"] for i in ids])
        anchor=fixed[0] if not ids[0] else np.mean(fixed,axis=0)
        for i in ids:
            r=rows[i]
            delta=anchor-r["ball_xyz"]
            delta[2]=0.
            delta[2]=clearance(r["ball_xyz"])-clearance(r["ball_xyz"]+delta)
            offsets[i]=delta
        # 遊脚の間に接地の補正を滑らかにゼロへ戻す。
        for boundary,sign in [(ids[0],-1),(ids[-1],1)]:
            for j,w in enumerate((.81,.43,.11),1):
                i=boundary+j*sign
                if 0<i<len(rows):
                    offsets[i]=w*offsets[boundary]
    offsets[0]=0
    return offsets


def correct(sc,name,arm,rows,offsets):
    guides=[]
    for part in ("Thigh","Calf","Foot"):
        guide=bpy.data.objects.new("S03_support_"+name+"_"+part,None)
        sc.collection.objects.link(guide)
        guide.rotation_mode="QUATERNION"
        bone=arm.pose.bones[name[-1]+"_"+part]
        constraint=bone.constraints.new("COPY_ROTATION")
        constraint.target=guide
        constraint.owner_space=constraint.target_space="WORLD"
        guides.append(guide)
    for f,(row,offset) in enumerate(zip(rows,offsets),1):
        a,b,c,_=row["bones"]
        hip,knee,foot=[m.translation for m in [a,b,c]]
        thigh=knee-hip
        shin=foot-knee
        reach=foot+Vector(offset)-hip
        length=min(reach.length,thigh.length+shin.length-.0001)
        ray=reach.normalized()
        bend=(thigh-ray*thigh.dot(ray)).normalized()
        # 元の膝の曲がる方向を保持。
        axis=(foot-hip).normalized()
        normal=(thigh-axis*thigh.dot(axis)).normalized()
        bend=(normal-ray*normal.dot(ray)).normalized()
        along=(length**2+thigh.length_squared-shin.length_squared)/(2*length)
        upper=along*ray+math.sqrt(max(0.,thigh.length_squared-along**2))*bend
        lower=length*ray-upper
        quats=[thigh.rotation_difference(upper)@a.to_quaternion(),
               shin.rotation_difference(lower)@b.to_quaternion(),c.to_quaternion()]
        if not np.any(offset):
            quats=[m.to_quaternion() for m in [a,b,c]]
        for guide,q in zip(guides,quats):
            q.make_compatible(guide.rotation_quaternion)
            guide.rotation_quaternion=q
            guide.keyframe_insert("rotation_quaternion",frame=f)


def plant(sc,path):
    actors={}
    for letter in "ABC":
        root=sc.objects["Hunter "+letter]
        arm=next(o for o in root.children_recursive if o.type=="ARMATURE")
        body=next(o for o in root.children_recursive if o.type=="MESH" and o.name.startswith("tripo_node") and o.vertex_groups.get("L_Foot"))
        groups={}
        for side in "LR":
            bones={body.vertex_groups[side+"_"+k].index for k in ("Foot","ToeBase")}
            groups[side]=np.array([v.index for v in body.data.vertices if any(w.group in bones and w.weight>.25 for w in v.groups)])
        actors[letter]=arm,body,groups
    before=sample(sc,actors)
    identify(before)
    spans={k:stances(rows) for k,rows in before.items()}
    for k,rows in before.items():
        print("STRIDES",k,spans[k][:2],flush=True)
        correct(sc,k,actors[k[0]][0],rows,targets(rows,spans[k]))
    after=sample(sc,actors)
    # 補正前と同じ頂点、同じ支持区間で比較する。
    for name,rows in before.items():
        identify({name:rows+after[name]})
    result=dict(before=report(before,spans),after=report(after,spans),note="靴の踵と母趾球の真下半径4.5cm内で最低12頂点を追跡。地面高は解析地形。靴底3.2cm・ToeBase11.5cm以内を支持候補とし開始と終了を除外。summaryは同じ領域が連続して4.5cm以内の中央期間のサンプル数、水平移動の中央値・最大値（m）。")
    path.write_text(json.dumps(result,indent=2,ensure_ascii=False))
    for phase in ("before","after"):
        for name,r in result[phase].items():
            print(phase,name,r["summary"],flush=True)
    sc.frame_set(1)
