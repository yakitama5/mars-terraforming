"""前脚の支持と解放の位相を、同一シーンの補正前後で実測する。"""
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
from huntqa import ground
from footing import get_xyz
from stride import marker
graph=c.bpy.context.evaluated_depsgraph_get()
records=[]
for k in range(657*4,708*4+1):
    f=k/4;t=source(f)
    sc.frame_set(int(t),subframe=t%1)
    ob=body.evaluated_get(graph)
    mat=np.asarray(ob.matrix_world)
    xyz=get_xyz(ob.data.vertices)@mat[:3,:3].T+mat[:3,3]
    pt=xyz[xyz[:,2].argmin()]
    records.append(dict(frame=f,sole_gap_mm=ground(pt)*1000,low=pt.tolist(),L=list(marker(a,'L')),R=list(marker(a,'R')),root=list(a.parent.matrix_world.translation)))
c.write(out/'base.json',records)
