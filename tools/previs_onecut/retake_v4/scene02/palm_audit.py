"""修復後の掌と前腕について内部辺の面接続、接写暗部へのレイ、関節角を照合する。"""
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
from contact import prune,absolute,tree
from throw import world
from mathutils.bvhtree import BVHTree
from collections import Counter
take=OUT/sys.argv[sys.argv.index('--')+1]
sc.frame_set(694)
a,s,b,w=list(grip.actors(sc))[1]
prune(sc,{b,w})
sc.frame_set(722)
graph=bpy.context.evaluated_depsgraph_get()
ev=b.evaluated_get(graph)
xyz=absolute(ev)
tri=grip.faces(ev)
hand=world(a,'R_Hand')
radius=np.linalg.norm(xyz-np.array(hand),axis=1)
groups=b.vertex_groups
labels={groups['R_Hand'].index,groups['R_Forearm'].index}
mask=np.array([any(g.group in labels and g.weight>.02 for g in v.groups)for v in ev.data.vertices])&(radius<.23)
selected=tri[mask[tri].any(axis=1)]
# 端点の両方が手首・掌・指の中にある辺には必ず2面が、逆向きに接続する。
pairs=np.concatenate([selected[:,[0,1]],selected[:,[1,2]],selected[:,[2,0]]])
pairs=pairs[mask[pairs].all(axis=1)]
edge_id=np.sort(pairs,axis=1)
edges,which,count=np.unique(edge_id,axis=0,return_inverse=True,return_counts=True)
direction=np.bincount(which.ravel(),weights=np.sign(pairs[:,1]-pairs[:,0]))
bad=edges[(count!=2)|(direction!=0)]
records=dict(vertices=int(mask.sum()),faces=len(selected),edges=len(edges),non_manifold=len(bad),open=int(sum(count<2)),
             bad=bad.tolist(),bad_coordinates=xyz[bad].tolist(),rays=[],wrist=[])
print('TOPO',records['vertices'],len(selected),len(edges),len(bad),flush=True)
camera=Matrix(json.loads((OUT/'wrist06/angle1/0722.json').read_text())['camera'])
verts,faces=np.unique(selected,return_inverse=True)
handtree=tree(xyz[verts],faces.reshape(-1,3))
for cx,cy in [(604,227),(614,253),(606,298),(603,300),(618,232)]:
    hits=[]
    for dy in range(-4,5):
        for dx in range(-4,5):
            d=camera.to_3x3()@Vector(((cx+dx+.5-480)*36/960/62,(270-cy-dy-.5)*36/960/62,-1))
            pt,n,face,distance=handtree.ray_cast(camera.translation,d.normalized())
            if pt is not None:
                ids=selected[face]
                hits.append([dx,dy,face,distance,float(-d.normalized().dot(n)),list(pt),list(n),ids.tolist()])
    records['rays'].append(dict(pixel=[cx,cy],samples=81,hit_count=len(hits),hits=hits))
    print('RAY',cx,cy,len(hits),flush=True)
for tick in [694*8,*range(716*8,725*8)]:
    f=tick/8
    sc.frame_set(int(f),subframe=f%1)
    ev=b.evaluated_get(graph)
    xyz=absolute(ev)
    upper,fore,palm=[world(a,'R_'+name)for name in ('Upperarm','Forearm','Hand')]
    length=np.linalg.norm(xyz[edges[:,1]]-xyz[edges[:,0]],axis=1)
    near=np.linalg.norm(xyz[edges[:,0]]-np.array(palm),axis=1)<.13
    aa=a.pose.bones['R_Hand']
    forearm=a.pose.bones['R_Forearm']
    rest=forearm.bone.matrix_local.to_quaternion().inverted()@aa.bone.matrix_local.to_quaternion()
    q=(forearm.matrix.to_quaternion()@rest).rotation_difference(aa.matrix.to_quaternion())
    fold=math.degrees((palm-fore).angle(upper-fore))
    records['wrist'].append(dict(f=f,edge_max_mm=float(length[near].max()*1000),edge_p99_mm=float(np.percentile(length[near],99)*1000),
        rotation_from_rest_deg=math.degrees(2*math.atan2(hypot(*q[1:]),abs(q.w))),elbow_deg=fold))
save(take/'palm.json',records)
