"""脚と体幹の骨位置を補正前後で比較。"""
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
import brace,block
block.plant(sc,a)
follow.recover(sc,a)
def sample():
    rows=[]
    for k in range(-80,145):
        f=688+k/16;t=source(f)
        sc.frame_set(int(t),subframe=t%1)
        r={n:list(world(a,n))for n in ('Hip','Waist','Spine01','Spine02','R_Upperarm','R_Forearm','Head','L_Thigh','L_Calf','L_Foot','R_Thigh','R_Calf','R_Foot')}
        rows.append(dict(frame=f,left=list(marker(a,'L')),right=list(marker(a,'R')),**r))
    return rows
c.write(out/'before.json',sample())
c.write(out/'brace.json',brace.install(sc))
c.write(out/'after.json',sample())
