"""上腕の新軌道だけを調べる軽量計算。肌や革を含む検査は wrist_check.py。"""
import sys,pathlib
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from plate import c
from settle import BASE
import grip,casting,numpy as np
from runners import R,D,U
from timing import source
from throw import world
from stride import marker
from mathutils import Vector
sc=c.bpy.context.scene
a,s,b,w=list(grip.actors(sc))[1]
for obj in sc.objects:
    if obj.type in ('MESH','VOLUME','CURVE'):obj.hide_viewport=True
status=casting.solve(sc,True,True,True)
print('BLOCK',status['block'])
rows=[]
for frame in range(679*8,691*8+1):
    f=source(frame/8)
    sc.frame_set(int(f),subframe=f%1)
    sh,e,h=[world(a,'R_'+j) for j in ('Upperarm','Forearm','Hand')]
    p=s.matrix_world@Vector((s['holds']['R'],0,0))
    rows.append(dict(t=frame/8,sh=list(sh),e=list(e),h=list(h),p=list(p),toe=list(marker(a,'L')),angle=np.degrees((h-e).angle(sh-e))))
c.write(BASE/'wrist01/stroke.json',rows)
S=np.array([R,D,U])
t=np.array([q['t']for q in rows])
sh,e,h,p,toe=[np.array([q[k]for q in rows])@S.T for k in ['sh','e','h','p','toe']]
vel=np.array([np.linalg.norm(np.gradient(q,axis=0)*240,axis=1)for q in [e,h,p]])
for i,n in enumerate(t):
    if not n%.5 and n<=688:
        print(n,vel[:,i].round(2),np.round((e[i]-sh[i])*1000),round(1000*(e[i,1]-h[i,1])),round(rows[i]['angle']))
print('GRIP',np.diff(vel[2,(t>=684)&(t<=688)]).min(),'TOE',np.ptp(toe[(t>=684.375)&(t<=688)],axis=0)*1000)
