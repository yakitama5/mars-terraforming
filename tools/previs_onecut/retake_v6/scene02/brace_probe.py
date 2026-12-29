"""走者の骨構成と未補正の足運び。"""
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
from runners import actors,R,D,U
from stride import marker
sc=c.bpy.context.scene
a,s,arms=actors(sc)[2]
for o in sc.objects:
    if o.type in ('MESH','VOLUME','CURVE'):o.hide_viewport=True
out=BASE/sys.argv[-1]
bag=a.animation_data.action.layers[0].strips[0].channelbag(a.animation_data.action_slot).fcurves
sc.frame_set(720)
for b in a.pose.bones:
    if b.name.startswith(('L_','R_')) and b.name.split('_')[1] not in ('Thigh','Foot','Calf','ToeBase'):continue
    print(b.name,b.parent.name if b.parent else '-',b.bone.use_connect,b.rotation_mode,[(f.data_path.split('.')[-1],len(f.keyframe_points))for f in bag if b.name in f.data_path and not f.array_index],flush=True)
def pos(p):return [p.dot(v)for v in (R,D,U)]
seq=[]
for k in range(710*8,731*8):
    t=k/8
    sc.frame_set(int(t),subframe=t%1)
    r={b.name:pos(world(a,b.name))for b in a.pose.bones if b.name.startswith(('Waist','Spine','L_Thigh','L_Calf','R_Thigh','R_Calf','L_Foot','R_Foot','L_Toe','R_Toe','Head','R_Upperarm','Hips','Hip'))}
    seq.append(dict(t=t,marker=pos(marker(a,'L')),**r))
c.write(out/'sample.json',seq)
