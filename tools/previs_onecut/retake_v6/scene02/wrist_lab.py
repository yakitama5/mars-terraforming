"""原板の肘、前腕軸、掌、親指の世界姿勢を保管し、候補の関節角と写りを描画前に検証。"""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from plate import c
from runners import actors,R,D,U
from throw import world
from mathutils import Vector
from timing import source
from settle import BASE

sc=c.bpy.context.scene
folder=BASE/'wrist01'
folder.mkdir(exist_ok=True)
for obj in sc.objects:
    if obj.type in ('MESH','VOLUME','CURVE'):obj.hide_viewport=True
a,staff,arms=actors(sc)[2]
socket,(upper,fore,palm),g=arms['R']
rest=fore.bone.matrix_local.to_quaternion().inverted()@palm.bone.matrix_local.to_quaternion()
records=dict(R=list(R),D=list(D),rest=list(rest),offset=staff['holds']['R'],socket=[list(v)for v in socket],rows=[])
for f in [*range(586,674),*(k/4 for k in range(674*4,689*4))]:
    t=source(f)
    sc.frame_set(int(t),subframe=t%1)
    sh,e,h=[world(a,'R_'+j)for j in ('Upperarm','Forearm','Hand')]
    records['rows'].append(dict(frame=f,source=t,s=list(sh),e=list(e),h=list(h),fore=list(g[1].rotation_quaternion),staff=[list(v)for v in staff.matrix_world]))
c.write(folder/'basis.json',records)
