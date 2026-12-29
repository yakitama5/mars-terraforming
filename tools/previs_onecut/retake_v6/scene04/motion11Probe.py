import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motion10Inspect import *
from motion10Act import apply
from candidate import revise,radians
sc=bpy.context.scene
tracks=apply(sc)
from guide04 import seat
from guide_blade import bevel
from repose08 import amend
seat(sc)
bevel(sc)
amend(sc)
b=sc.objects[qa.RIG].pose.bones
for finger in ('Index','Mid','Thumb'):
    for i in range(3):
        def test(f,q):
            if f==271+i:
                a=q.to_euler('XYZ')
                a.x+=radians(1)
                return a.to_quaternion()
        k='L_'+finger+str(i+1)
        revise(b[k],k,test)
for k in ('Neck','Head','L_Clavicle','L_Upperarm'):
    print('bone',k,b[k].bone.use_connect,b[k].bone.length,[c.data_path for c in curves(b[k].id_data.animation_data.action)if k in c.data_path])
labels=np.load(HAND/'topology.npz')['labels']
audit=qa.Inspect(sc)
for f in range(270,274):
    row=audit.inspect(f)
    for key in ['Index','Mid','Thumb']:
        h,d=audit.zone['L'+key].pair(audit.zone['ruler'],.04)
        p=audit.xyz[labels=='L_'+key+'3']
        print(f,key,h,d[0]*1000,p[p[:,2].argmin()]*1000)
for f in [130,134,138]:
    sc.frame_set(f)
    print(f,'neck',b['Neck'].matrix.to_3x3(),b['Neck'].location)
o=sc.objects[qa.BODY]
tree=o.active_material.node_tree
for k,c in tracks.items():print(k,len(c.keyframe_points),[p.co.x for p in c.keyframe_points if 131<=p.co.x<136])
for t in tree.nodes:
    if t.type=='TEX_IMAGE' and t.image:print(t.name,t.image.name,t.image.size[:],t.image.filepath)
m=o.evaluated_get(audit.dg).data
m.calc_loop_triangles()
print('top',len(m.vertices),len(m.loop_triangles),m.uv_layers.active)
uv=np.array([v.uv[:]for v in m.uv_layers.active.data])
ids=np.array([v.vertex_index for v in m.loops])
np.savez(ROOT/'scene04/motion11logs/eye.npz',uv=uv,ids=ids)
