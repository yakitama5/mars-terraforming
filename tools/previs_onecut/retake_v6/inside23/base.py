"""I03h　握りを解く間の肌と柄、非隣接の自己交差、同じ肌の遷移を追う。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
R=HERE.parent/"scene02"
sys.path.insert(0,str(R))
from plate import c
from settle import BASE
import grip,contact_check,casting,follow,transfer
import daylight,pelage,underfur,press
from timing import source
from pad_check import millimeters
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

out=BASE/"inside23qa"
out.mkdir(exist_ok=True)
from throw import world
import biceps,coil,nip
sc=c.bpy.context.scene
arm,s,b,w=list(grip.actors(sc))[1]
for obj in sc.objects:
    if obj.type in ('MESH','VOLUME','CURVE') and obj not in (b,w):obj.hide_viewport=True
from mathutils import Matrix
from footing import get_xyz
socket=Matrix(s['socket_R'])
g=Matrix.Translation((s['holds']['R']+.18,0,0))@Matrix.Rotation(3.46,4,'X')
inv=b.matrix_world.inverted()@arm.matrix_world@arm.data.bones['R_Hand'].matrix_local@socket.inverted()@g
m=np.array(inv.inverted())
q=get_xyz(b.data.vertices)
p=(q@m[:3,:3].T+m[:3,3]+[.18,0,0])*1000
x,y,z=p.T
from underfur import scalar
from mathutils import Quaternion
def frame(t):
    f=source(float(t))
    sc.frame_set(int(f),subframe=f%1)
def data():
    vi=np.array([max(v.groups,key=lambda g:g.weight).group if v.groups else -1 for v in b.data.vertices])
    print([(i.name,i.index) for i in b.vertex_groups if 'R_'in i.name and ('arm' in i.name or 'Hand' in i.name)])
    print('joints',*[np.round((np.array(m@[*list(b.matrix_world.inverted()@arm.matrix_world@arm.data.bones['R_'+v].head_local),1])[:3]+[.18,0,0])*1000,2) for v in ['Upperarm','Forearm','Hand']])
    print('mods',[(d.name,d.type,getattr(d,'use_deform_preserve_volume',None)) for d in b.modifiers])
    print('keys',[(k.name,k.relative_key.name,k.value)for k in b.data.shape_keys.key_blocks][:5])
    np.savez(out/'rest.npz',p=p,g=vi,f=grip.faces(b),n=scalar(b.data,'nails'))
if __name__=='__main__':data()
