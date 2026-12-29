"""接地と槍の貫入を評価済みメッシュで比較する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rail03 import *
import contact,load_check,throw
from v4.s02_terrain import STAGE_ROTATION,ORIGIN

def floor(pts):
    if np.max(np.linalg.norm(pts[:,:2],axis=1))<=42.99:return load_check.surface(pts)
    return np.asarray([ground(v) for v in pts])

def assess(sc,take):
    metal(sc)
    clock(sc,0)
    people=list(grip.actors(sc))
    mammoth=sc.objects['Armature']
    skin=sc.objects[FUR].parent
    fur=sc.objects[FUR].data.shape_keys
    names=list(RECEIVE['fur'])
    tracks=read(BANK/'target.json')
    cast=read(BANK/'cast.json')
    original=read(PAST.parent/'motion01/cast.json')
    assert [cast[k]for k in ('initial','v')]==[original[k]for k in ('initial','v')]
    impact=read(BANK/'impact.json')
    contact.prune(sc,{skin,*[v for a,s,b,w in people for v in (b,w)]})
    clock(sc,0)
    graph=bpy.context.evaluated_depsgraph_get()
    rows=[]
    detail=[]
    geometry=[]
    for i,(a,s,b,w) in enumerate(people):
        shaft=grip.xyz(w,s)
        ev=b.evaluated_get(graph)
        xyz=grip.xyz(ev,s)
        groups={b.vertex_groups[side+'_Hand'].index for side in s['holds']}
        fixed=[v.index for v in ev.data.vertices if any(g.group in groups and g.weight>.999999 for g in v.groups)]
        ids=np.asarray(fixed)[np.linalg.norm(xyz[fixed,1:],axis=1)<.028]
        geometry.append((shaft,contact.tree(shaft,grip.faces(w)),grip.faces(ev),ids,xyz[ids]))
    a,s,b,w=people[1]
    def ballistic(t,s=s,w=w):
        f=t-OFFSET
        clock(sc,f)
        pt=contact.absolute(w.evaluated_get(graph)).astype(float)
        assert len(pt)==24233
        floor_m=load_check.surface(pt)
        j=int(floor_m.argmin())
        below=np.where(floor_m<-.00001)[0]
        local=geometry[1][0]
        shaft=local[:,0]<.9
        p=s.matrix_world.translation
        delta=pt[impact['vertex']]-impact['point']
        axis=s.matrix_world.to_quaternion()@throw.X
        return dict(f=f,tip=pt[impact['vertex']].tolist(),butt=list(s.matrix_world@Vector((s['extent'][0],0,0))),
                center=list(p),axis=list(axis),lowest=j,clearance_m=floor_m[j],shaft_min_m=floor_m[shaft].min(),
                embedded_m=(local[:,0].max()-local[below,0].min()) if len(below) else 0.,
                advance_m=np.linalg.norm(delta),buried=len(below),mesh_points=len(pt))
    lo,hi=758.75,759.
    for _ in range(16):
        mid=(lo+hi)/2
        if ballistic(mid)['clearance_m']>0:lo=mid
        else:hi=mid
    print('VERIFIED impact',lo,hi,ballistic(impact['time']),flush=True)
    assert abs(lo-impact['time'])<.001
    detail=[ballistic(t)for t in sorted(set([i/64 for i in range(758*64,761*64+1)]+[impact['time']]))]
    save(take/'impact_scan.json',dict(ground_f=[lo,hi],key=impact,detail=detail))
    body_tri=grip.faces(skin.evaluated_get(graph))
    # 牙、鼻、尾、脚を含む全身の三角形。軸の斜め距離は実頂点の下限検査にも使う。
    feet=load_check.pads(type('Actor',(),{'body':skin})())
    binds=[mammoth.data.bones[n+'2'].matrix_local.inverted()for n in LEGS]
    def legs(f):
        track=tracks[round((f-FIRST)*8)]
        out=[]
        for i,n in enumerate(LEGS):
            m=np.array(mammoth.matrix_world@mammoth.pose.bones[n+'2'].matrix@binds[i])
            xyz=feet[i][1]@m[:3,:3].T+m[:3,3]
            l=track['limbs'][i]
            height=floor(xyz)
            out.append(dict(support=l['support'],sole_center=xyz.mean(axis=0).tolist(),height_m=height.min()))
        return out
    times=sorted(set([i/8 for i in range(-128,121*8+1)]+[i/32 for i in range(2*32,4*32+1)]))
    for f in times:
        t=f+OFFSET
        row=ballistic(t)
        pts=contact.absolute(skin.evaluated_get(graph))
        crew=[]
        surfaces=[(pts,body_tri)]
        for i,(a,s,b,w) in enumerate(people):
            ev=b.evaluated_get(graph)
            world=contact.absolute(ev)
            marker=world[np.argmin(world[:,2])]
            stamp=np.asarray(a['plant_contacts'])
            j=int(np.argmin(abs(stamp-t)))
            side=stride.SIDES[(j+int(a['first_right']))%2]
            toe=stride.marker(a,side)
            xyz=grip.xyz(ev,s)
            wood,shaft,tris,ids,baseline=geometry[i]
            co=world[world[:,2]<marker[2]+.004]
            poses={}
            for hand in s['holds']:
                b0=a.pose.bones[hand+'_Hand']
                goal=next(c.target for c in b0.constraints if c.type=='COPY_ROTATION')
                poses[hand]=(a.matrix_world@b0.matrix).translation-goal.matrix_world.translation
            crew.append(dict(wrist_mm={k:v.length*1000 for k,v in poses.items()},held=i!=1,
                locked_shift_mm=np.linalg.norm(xyz[ids]-baseline,axis=1).max()*1000 if i!=1 else None,
                bound_vertices=len(ids),ground_m=floor(co).min(),toe=list(toe),leg=side,support=t-stamp[j],support_frame=stamp[j],
                hand=list(a.matrix_world@a.pose.bones['R_Hand'].head),head=list(a.matrix_world@a.pose.bones['Head'].head)))
            surfaces.append((world,tris))
        prey=legs(t)
        for i,(a,s,b,w) in enumerate(people):
            wood,shaft,tris,ids,baseline=geometry[i]
            rot=np.asarray(s.matrix_world)[:3,:3]
            pos=np.asarray(s.matrix_world.translation)
            def local(p):return (p-pos)@rot
            hits=[]
            for v,tri in surfaces:
                if np.linalg.norm(pos-v[0])>20:
                    hits.append(0)
                    continue
                vv=local(v)
                hits.append(contact.narrow(vv,tri,shaft))
            if i==1:
                def gap(p):
                    v=local(np.asarray(p))
                    v[0]-=np.clip(v[0],*s['extent'])
                    return np.linalg.norm(v)
                row['feet_to_axis_m']=[gap(p['sole_center'])for p in prey]+[gap(q['toe'])for q in crew]
                local_skin=local(pts)
                local_skin[:,0]-=np.clip(local_skin[:,0],*s['extent'])
                row['body_to_axis_m']=np.linalg.norm(local_skin,axis=1).min()
            crew[i]['intersections']=hits
        row.update(crew=crew,legs=prey,phase=phase(t),fur=[fur.key_blocks[key].value for key in names])
        rows.append(row)
        if f%10==0:print('PROGRESS contacts',f,row['clearance_m'],row['body_to_axis_m'],[q['intersections']for q in crew],flush=True)
    save(take/'contacts.json',dict(rows=rows,fur=names))
    print('VERIFIED contacts',len(rows),max(r['embedded_m']for r in rows),min(r['shaft_min_m']for r in rows),flush=True)
if __name__=='__main__':assess(bpy.context.scene,Path(sys.argv[sys.argv.index('--')+1]))
