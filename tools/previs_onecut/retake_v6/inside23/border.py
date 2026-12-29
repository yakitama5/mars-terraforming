"""衣装・体幹と入出画、末尾の上映位置差を実際のカメラで測る。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from base import *
import recoil as r
directory=out/'finish_border'
directory.mkdir(exist_ok=True)
frames=list(range(577,722))
a=np.isin(np.load(out/'rest.npz')['g'],[56,60])
f=grip.faces(b)
f1=f[a[f].all(1)]
f2=f[~a[f].all(1)]
graph=c.bpy.context.evaluated_depsgraph_get()
def sample(n):
    frame(n)
    obj=b.evaluated_get(graph)
    q=grip.xyz(obj,s)
    cam=c.read(BASE/f'masterV6_01/frames/{n:04d}.json')['camera']
    mat=np.array(cam['projection'])@np.linalg.inv(cam['camera_world'])@np.array(s.matrix_world)
    proj=q@mat[:,:3].T+mat[:,3]
    uv=proj[:,:2]/proj[:,3:]*[640,-360]+[640,360]
    return q,uv
old={}
for n in frames:
    q,uv=sample(n)
    old[n]=uv[a].astype('f')
r.fit(arm,s,b,w)
rows=[]
for n in frames:
    q,uv=sample(n)
    p0,p1=q[a].min(0),q[a].max(0)
    t=q[f2]
    other=f2[((t.min(1)<p1)&(t.max(1)>p0)).all(1)]
    touch=[]
    if len(other):
        x,y=contact_check.tree(q,f1),contact_check.tree(q,other)
        for i,j in x.overlap(y):
            if not (f1[i,None,:]==other[j,:,None]).any():touch.append(i)
    peak=float(np.linalg.norm(uv[a]-old[n],axis=1).max())
    if touch:
        area=p[f1[touch]].mean(1)
        print('hit',n,len(touch),area.min(0),area.max(0),flush=True)
    print('edge',n,round(peak,2),flush=True)
    rows.append(dict(frame=n,hits=len(touch),peak=peak))
c.write(directory/'edge.json',rows)
