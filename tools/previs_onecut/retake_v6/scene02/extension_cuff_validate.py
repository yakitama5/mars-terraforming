"""左手首の微細な交差を、同一シーンの補正前後で実測する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from settle import BASE
import grip,contact_check,casting,follow,press,transfer,nip,biceps,coil
from timing import source
from throw import world
import numpy as np
from mathutils import Vector
import daylight,pelage,underfur

sc=c.bpy.context.scene
a,s,body,wood=list(grip.actors(sc))[1]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o not in (body,wood):o.hide_viewport=True
out=BASE/sys.argv[-1]
out.mkdir(exist_ok=True)
import brace_visibility
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
from footing import get_xyz
camera={r['frame']:r for r in c.read(BASE/'cast07/trajectory.json')['rows']}
def norm(v):return np.linalg.norm(v,axis=-1)
def cut(u,v):
    m,p=brace_visibility.cuts(u[None],v[None])
    n,q=brace_visibility.cuts(v[None],u[None])
    return np.vstack([p[m],q[n]])
orig=underfur.prepare(sc)
daylight.install(sc)
pelage.install(sc)
underfur.install(sc,orig)
import mane,pinch,brace_visibility
mane.install(sc)
press.polish(sc)
pinch.install(sc)
casting.solve(sc,True,True,True)
follow.install(sc)
transfer.install(sc)
import whip
from runners import actors
coil.install(sc)
import extension,crease
from mathutils.bvhtree import BVHTree
from footing import get_xyz
whip.install(sc)
import extension_push,brace,crook_sleeve,crook
extension_push.install(sc)
brace.install(sc)
crease.settle(body)
biceps.attach(body,a,sc)
crook_sleeve.settle(body)
crook.attach(body,sc)
import extension_cuff_fix
from underfur import scalar
weight=scalar(body.data,'After flexion')
c.write(out/'fix.json',extension_cuff_fix.settle(body))
# 処置対象の全頂点を含む各面から全身への検査。接触し得ない面のみ座標の範囲で事前除外する。
after=scalar(body.data,'After flexion')
indices=np.flatnonzero(weight!=after)
faces=grip.faces(body)
touch=np.isin(faces,indices).any(1)
patch=faces[touch]
pidx=np.unique(patch)
pl=np.searchsorted(pidx,patch).tolist()
graph=c.bpy.context.evaluated_depsgraph_get()
def posed():
    o=body.evaluated_get(graph)
    m=np.asarray(o.matrix_world,dtype=float)
    return get_xyz(o.data.vertices)@(1000.*m[:3,:3].T)
def test(xyz):
    local=xyz[pidx]
    l,h=local.min(0)-.005,local.max(0)+.005
    keep=np.ones(len(faces),bool)
    for k in range(3):
        keep&=~(xyz[:,k][faces]<l[k]).all(1)&~(xyz[:,k][faces]>h[k]).all(1)
    region=faces[keep]
    ridx=np.unique(region)
    hits=BVHTree.FromPolygons(local.tolist(),pl,all_triangles=True).overlap(
        BVHTree.FromPolygons(xyz[ridx].tolist(),np.searchsorted(ridx,region).tolist(),all_triangles=True))
    results=[]
    for i,j in hits:
        u,v=patch[i],region[j]
        if (u[:,None]==v).any():continue
        if norm(xyz[u,None]-xyz[v]).min()<.002:continue
        crossing=cut(xyz[u],xyz[v])
        if len(crossing)==2:
            results.append(dict(faces=[u.tolist(),v.tolist()],length_mm=float(norm(crossing[1]-crossing[0]))))
    return results
rows=[]
for k in sorted(set(range(650*32,725*32+1,8))|set(range(682*32,688*32+1))):
    f=k/32
    t=source(f)
    sc.frame_set(int(t),subframe=t%1)
    xyz=posed()
    r=dict(frame=f,pairs=test(xyz))
    if k%32==0 or (683<=f<=686 and k%4==0):
        scalar(body.data,'After flexion',weight)
        body.data.update()
        graph.update()
        old=posed()
        r['before']=test(old)
        dist=norm(old-xyz)
        r['max_mm']=float(dist.max())
        r['changed']=np.flatnonzero(dist>.001).tolist()
        scalar(body.data,'After flexion',after)
        body.data.update()
        graph.update()
    rows.append(r)
    if f%5==0:
        print('WRIST',f,len(rows),sum(len(d['pairs']) for d in rows),flush=True)
        c.write(out/'test.json',rows)
c.write(out/'test.json',rows)
