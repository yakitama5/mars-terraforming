"""肘のスキニングと凹部への補助光の距離を原画と同じカメラで測る。レンダリングなし。"""
import pathlib,sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
from settle import BASE
import numpy as np
from footing import world,get_xyz
import grip,daylight,underfur

out=BASE/sys.argv[-1]
out.mkdir(exist_ok=True)
sc=c.bpy.context.scene
a,s,body,w=list(grip.actors(sc))[1]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE') and o!=body:o.hide_viewport=True
daylight.install(sc)
print('BEFORE',[(g.name,g.index) for g in body.vertex_groups if any(k in g.name for k in ('Upperarm','Forearm','Elbow'))],flush=True)
print('SEPARATE',underfur.separate(body,1),flush=True)
graph=c.bpy.context.evaluated_depsgraph_get()
u=get_xyz(body.data.vertices)
near=(abs(u[:,2]-.62)<.12)&(u[:,1]<-.106)
weights=np.zeros((len(u),len(body.vertex_groups)),'f')
for j in np.flatnonzero(near):
    for g in body.data.vertices[int(j)].groups:
        weights[j,g.group]=g.weight
tmp=np.flatnonzero(weights.max(0)>.05)
print('INFLUENCE',[(body.vertex_groups[int(i)].name,i)for i in tmp],flush=True)
np.savez(out/'rest.npz',index=np.flatnonzero(near),base=u[near],wt=weights[near][:,tmp])
for n in [600,639,649,685]:
    m=c.read(BASE/f'sun07/frames/{n:04}.json')['camera']
    mat=np.array(m['camera_world'])
    focal=854*m['lens_mm']/36
    t=c.source(n)
    sc.frame_set(int(t),subframe=t%1)
    ev=body.evaluated_get(graph)
    pts=world(get_xyz(ev.data.vertices),ev)
    p=(pts-mat[:3,3])@mat[:3,:3]
    xy=np.array([427.,240.])+p[:,:2]/(-p[:,2:])*focal*np.array([1,-1])
    np.savez(out/f'{n}.npz',xy=xy[near],depth=p[near,2])
    print('BONES',n,[(a.matrix_world@a.pose.bones['R_'+b].head)[:]for b in ['Upperarm','Forearm','Hand']],flush=True)
    for o in sc.objects:
        if o.type=='LIGHT' and ('Hunters' in o.name or 'Actors' in o.name or 'Pursuit' in o.name):
            print('LAMP',n,o.name,o.data.type,o.data.energy,o.matrix_world.translation[:],getattr(o.data,'size',None),flush=True)
