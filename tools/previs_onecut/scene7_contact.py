"""船体固定時の取付部と座面の接触を測る。"""
from pathlib import Path
import sys, json
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from scene7_geometry import D,it,o,body,ship,meshes,tree,pair,verts,wings,V,T
p=verts(body)
links={}
for k in ('cabin_seat','cabin_console','Arm support 0','Arm support 1'):
 obs=[o[k]] if o[k].type=='MESH' else meshes(o[k])
 t=tree(obs)
 a=np.concatenate([verts(x) for x in obs])
 q=p[np.logical_and((p>=a.min(0)).all(1),(p<=a.max(0)).all(1))]
 def inside(pt,d):
    count=0
    pt=V(pt)
    for i in range(60):
        hit=t.ray_cast(pt,d)[0]
        if hit is None:break
        count+=1
        pt=hit+d*.00002
    return count%2
 dirs=[V(x).normalized() for x in ((.7,.1,.25),(.25,.92,-.15),(-.18,.37,.81))]
 depth=[(t.find_nearest(v)[3],v.tolist()) for v in q if sum(inside(v,d) for d in dirs)>=2]
 links[k]=dict(candidates=len(q),interior=len(depth),max_mm=round(max(depth,default=(0,None))[0]*1000,3),where=max(depth,default=(0,None))[1])
 print(k,links[k],flush=True)
parts={}
for x in meshes(ship):
 if x.name.startswith('Ion jet'):continue
 b=np.array([T@x.matrix_world@V(u) for u in x.bound_box])
 parts[x]=b.min(0),b.max(0)
mount={}
for w in wings:
 obs=meshes(w)
 t=tree(obs)
 a=np.concatenate([verts(x) for x in obs])
 hits={}
 for x,(lo,hi) in parts.items():
    if x in obs or (lo>a.max(0)+.19).any() or (hi<a.min(0)-.19).any():continue
    hits[x.name]=pair(t,[x])
 mount[w.name]=dict(bounds=[a.min(0).tolist(),a.max(0).tolist()],nearest=hits)
 print(w.name,mount[w.name],flush=True)
(D/f'contact_{it}.json').write_text(json.dumps(dict(frame=68,mount=mount,links=links),indent=2))
suits=tree([body])
hardware={}
for ob in ship.children:
 if ob.name.startswith(('Arm ','Seat ','Cabin floor','AUR_console_screen','Root mount','Root band','Instrument ','Deck socket')):
    entry=hardware[ob.name]={'body':pair(suits,[ob]),'hull':pair(tree(meshes(o['cockpit_hull'])),[ob])}
    if ob.name.startswith('Root mount'):
        k=ob.name.split()[-1]
        t=tree([ob])
        entry.update(wing=pair(t,meshes(o['wing_'+k])),shaft=pair(t,meshes(o['hab_B']) if 'fwd' in k else [o['AUR_silver_MLI']]))
for name in ('cabin_seat','cabin_console'):
 hardware[name]=dict(body=pair(suits,meshes(o[name])),hull=pair(tree(meshes(o['cockpit_hull'])),meshes(o[name])))
(D/f'hardware_{it}.json').write_text(json.dumps(hardware,indent=2))
def objs(n):return meshes(o[n]) or [o[n]]
checks=[]
for names in [['Deck socket 0','Cabin floor','Seat pedestal','cabin_seat'],['Deck socket 1','Cabin floor','Instrument beam','Instrument support','cabin_console','Instrument pad'],*[['Seat pedestal',f'Arm tie {j}',f'Arm rail {j}',f'Arm joint {j}',f'Arm support {j}'] for j in (0,1)]]:
 for l,r in zip(names,names[1:]):checks.append([l,r,pair(tree(objs(l)),objs(r))])
(D/f'connections_{it}.json').write_text(json.dumps(checks,indent=2))
