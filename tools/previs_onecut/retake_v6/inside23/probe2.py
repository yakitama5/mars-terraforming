"""撮影入口フックのみを保存済みリグで試験し、撮影 API を呼ばない。"""
import sys, runpy
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).parent
state=runpy.run_path(str(here/'finish/plate.py'),run_name='trial')
from settle import BASE
import grip,extension_cuff_fix
folder=BASE/'inside23qa'/'probe2'
folder.mkdir(exist_ok=True)
state['prepare'](folder)
sc=state['c'].bpy.context.scene
arm,s,b,w=list(grip.actors(sc))[1]
print(extension_cuff_fix.settle(b))
from timing import source
c=state["c"]
from mathutils import Vector
import numpy as np
from underfur import scalar
from footing import get_xyz
rows=[]
for n in [575,576,577,578,579,580,600,639,655,675,685,688,691,695,700,705,706,707,710,715,721]:
    t=source(float(n))
    sc.frame_set(int(t),subframe=t%1)
    cam=c.read(BASE/f'masterV6_01/frames/{n:04d}.json')['camera']
    entry={'frame':n}
    for ob in [b,w]:
        ev=ob.evaluated_get(c.bpy.context.evaluated_depsgraph_get())
        q=get_xyz(ev.data.vertices)
        if ob==b:
            q=q[(scalar(ev.data,'Pelt only')+scalar(ev.data,'Sweat and earth'))>0]
        q=q@np.array(ev.matrix_world)[:3,:3].T+np.array(ev.matrix_world)[:3,3]
        pv=np.array(cam['projection'])@np.linalg.inv(cam['camera_world'])
        clip=q@pv[:,:3].T+pv[:,3]
        uv=clip[:,:2]/clip[:,3:]
        included=(clip[:,3]>0)&np.all(abs(uv)<1,axis=1)
        entry["skin" if ob==b else "spear"]=dict(count=int(included.sum()),minimum=float(np.linalg.norm(q-np.array(cam['position_m']),axis=1).min()))
    print(entry)
    rows.append(entry)
c.write(folder/'lod.json',rows)
