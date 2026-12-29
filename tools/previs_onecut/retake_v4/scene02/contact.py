"""Bの投げ、3人の握り、腕と槍の世界変換を撮影用リグに焼く。"""
import sys,bpy
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent),str(HERE.parents[1]/'v3'),str(HERE.parents[1])]
from runners import *
import render
sc=bpy.context.scene
render.metal(sc)
folder=OUT/'motion01'
import huntqa
from mathutils.bvhtree import BVHTree
from throw import world
import time


def tree(verts,faces):
    return BVHTree.FromPolygons(verts.tolist(),faces.tolist(),all_triangles=True)


def prune(sc,keep):
    # 変形メッシュ以外の負荷を外した検査用ビュー。ファイルへ保存しない。
    for o in list(sc.objects):
        if o.type in ('MESH','VOLUME','CURVE') and not o.children and o not in keep:
            bpy.data.objects.remove(o,do_unlink=True)
    for o in sc.objects:
        if o.type in ('MESH','VOLUME','CURVE') and o not in keep:o.hide_viewport=True
    for o in keep:o.hide_viewport=False


def absolute(ob):
    xyz=np.empty((len(ob.data.vertices),3),'f')
    ob.data.vertices.foreach_get('co',xyz.ravel())
    mat=np.array(ob.matrix_world,dtype='f')
    return xyz@mat[:3,:3].T+mat[:3,3]


def narrow(xyz,idx,mm):
    allowed=(np.abs(xyz[:,0])<1.128)&(np.abs(xyz[:,1:])<.052).all(axis=1)
    if not allowed.any():return 0
    t=idx[allowed[idx].any(axis=1)]
    if not len(t):return 0
    indices,lookup=np.unique(t,return_inverse=True)
    skin=tree(xyz[indices],lookup.reshape(-1,3))
    return len(skin.overlap(mm))


def bands(xyz,shaft,roll,offset):
    p=xyz[(np.abs(xyz[:,0]-offset)<.083)&(np.linalg.norm(xyz[:,1:],axis=1)<.016)]
    if not len(p):return dict(mm=None,count=0,pads=[None]*5)
    distances=np.fromiter((shaft.find_nearest(Vector(r))[3]for r in p),float)*1000
    z=p[:,2]*cos(roll)-p[:,1]*sin(roll)
    y=p[:,1]*cos(roll)+p[:,2]*sin(roll)
    digit=np.digitize(p[:,0]-offset,[-.031,-.002,.029])
    zones=[(digit==i)&(z<.002)for i in range(3,-1,-1)]+[(y>.008)&(z>=.002)]
    return dict(mm=float(distances.min()),count=int((distances<.5).sum()),
                pads=[float(distances[q].min())if q.any() else None for q in zones])


def prove(sc,take):
    sc.frame_set(700)
    people=list(grip.actors(sc))
    prune(sc,{o for _,_,b,w in people for o in [b,w]})
    sc.frame_set(701)
    graph=bpy.context.evaluated_depsgraph_get()
    cfg=[]
    for a,s,b,w in people:
        ev=b.evaluated_get(graph)
        wood=grip.xyz(w,s)
        shaft=tree(wood,grip.faces(w))
        facets=grip.faces(ev)
        # 指は手骨のみに重みを持つ。固定中の皮膚は相対位置の全点を照合する。
        locked=np.zeros(len(ev.data.vertices),bool)
        groups={b.vertex_groups[side+'_Hand'].index for side in s['holds']}
        for v in ev.data.vertices:
            if any(g.group in groups and g.weight>.999999 for g in v.groups):locked[v.index]=True
        xyz=grip.xyz(ev,s)
        fixed=np.flatnonzero(locked & (np.linalg.norm(xyz[:,1:],axis=1)<.028))
        cfg.append((shaft,facets,facets[~locked[facets].all(axis=1)],fixed,xyz[fixed],wood))
    data=[]
    contacts={}
    for k in range(573*8,757*8):
        f=k/8
        sc.frame_set(int(f),subframe=f%1)
        graph=bpy.context.evaluated_depsgraph_get()
        group=[]
        poly=[]
        for i,(a,s,b,w) in enumerate(people):
            ev=b.evaluated_get(graph)
            shaft,facets,loose,fixed,baseline,wood=cfg[i]
            xyz=grip.xyz(ev,s)
            moving=i==1 and 717.625<f<724
            flying=i==1 and f>=720
            stable=not(moving or flying)
            record=dict(actor='ABC'[i],f=f,grip={})
            if stable:record['local_shift_mm']=float(np.max(np.linalg.norm(xyz[fixed]-baseline,axis=1))*1e3)
            check_all=moving or k%8==0
            triangles=facets if check_all else loose
            record['hits']=narrow(xyz,triangles,shaft)
            if record['hits']:print('HIT',i,f,record['hits'],flush=True)
            for side,offset in s['holds'].items():
                bone=a.pose.bones[side+'_Hand']
                goal=next(c.target for c in bone.constraints if c.type=='COPY_ROTATION')
                observed=a.matrix_world@bone.matrix
                delta=observed.translation-goal.matrix_world.translation
                if check_all or (i,side)not in contacts:
                    contacts[i,side]=bands(xyz,shaft,goal['staff_roll'],offset)
                link=contacts[i,side]
                record['grip'][side]=dict(mm=delta.length*1e3,axial_mm=abs((s.matrix_world.to_quaternion().inverted()@delta).x)*1e3,
                    held=not flying,bands=link if check_all else None)
            m=np.array(s.matrix_world)
            bottom=xyz@np.array(m[2,:3])
            low=m[:3,:3]@xyz[np.argmin(bottom)]+m[:3,3]
            record['ground']=ground(low)
            record['lower_m']=low.tolist()
            group.append(record)
            poly.append((m,xyz,wood,shaft,facets))
        # 他の人と槍の検査は全長の局所AABBで候補を絞った後、三角形単位で行う。
        for i,(m,xyz,wood,shaft,facets) in enumerate(poly):
            neighbor=pair=0
            for j,(mat,body,sp,_,tri) in enumerate(poly):
                if j==i:continue
                local=np.linalg.inv(m)@mat
                if np.linalg.norm(local[:3,3])>4.1:continue
                end=sp@local[:3,:3].T+local[:3,3]
                if j<i:pair+=narrow(end,grip.faces(people[j][3]),shaft)
                if np.linalg.norm(local[1:3,3])>2.7:continue
                neighbor+=narrow(body@local[:3,:3].T+local[:3,3],tri,shaft)
            group[i]['other_hunter']=neighbor
            group[i]['other_staff']=pair
        data.append(group)
        if k%80==0:
            print('INSPECT',f,flush=True)
            save(take/'hands.json',data)
    save(take/'hands.json',data)


if __name__=='__main__':
    prove(sc,OUT/sys.argv[sys.argv.index('--')+1])
