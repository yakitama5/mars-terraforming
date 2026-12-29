"""掌と槍の変換を固定し、示指と母指の動きだけを入れ替える試算。"""
from pathlib import Path
import sys
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from pinch_shape import weights,trajectory
base=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets/scene02'
src=base/'pinch01'
g=np.load(src/'rest.npz')
p=g['points']
raw=g['raw']
faces=g['faces']
x,y,z=p.T
near=(abs(x)<78)&(abs(y)<72)&(z>=-49)&(z<80)
f=faces[near[faces].all(1)]
a,b=weights(p,raw[-1])
active=(a+b)>.0001
f=f[active[f].any(1)|(p[f,0].mean(1)>5)]
ids,local=np.unique(f,return_inverse=True)
tri=local.reshape(-1,3)
poly=tri.tolist()
p=p[ids]
raw=raw[:,ids].astype(float)
last=raw[-1].copy()
a,b=weights(p,last)
raw*=1.-(a+b)[None,:,None]
t=np.arange(687.25,688.813,.0625)
poses=np.array([trajectory(p,last,n) for n in t])
s=g['shaft']
sh=BVHTree.FromPolygons(s.tolist(),g['tri'].tolist(),all_triangles=True)
def evaluate(keys,k):
    i=int(np.floor(k))
    u=k-i
    a,b,c,d=keys[np.clip(np.arange(i-1,i+3),0,len(keys)-1)]
    return ((1-u)**3*a+(4-6*u*u+3*u**3)*b+(1+3*u+3*u*u-3*u**3)*c+u**3*d)/6
m=np.load(src/'motion.npz')
bad=[]
tip=np.argmin(np.linalg.norm(p-[48,30,-11],axis=1))
thumb=np.argmin(np.linalg.norm(p-[61,43,15],axis=1))
trace=[]
x,y,z=p[tri].mean(1).T
zones=[(abs(x-48)<12)&(y>-12)&(z<-.8)&(np.hypot(y,z)<17.5),(abs(x-47)<10)&(z>3)&(y>6)&(np.hypot(y,z)<16)]
for n,w in zip(m['frames'],m['transforms']):
    if n<687.25 or n>688.95:continue
    d=evaluate(poses,(n-t[0])*16)+evaluate(raw,(n-685.875)*8)
    actual=(p+d)@w[:3,:3].T+w[:3,3]*1000.
    trace.append([n,*actual[tip],*actual[thumb]])
    if n*64%int(sys.argv[-1]):continue
    tree=BVHTree.FromPolygons(actual.tolist(),poly,all_triangles=True)
    overlap=np.array(tree.overlap(tree),int).reshape(-1,2)
    i,j=overlap[overlap[:,0]<overlap[:,1]].T
    mask=~(tri[i,:,None]==tri[j,None,:]).any((1,2))
    hit=tree.overlap(sh)
    if n>=687.5 and n<=688.125 and (n*8%1==0 or n>=687.90625):
        desc=[]
        for zone in zones:
            xyz=actual[tri[zone]]
            area=.5*np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)
            centers=xyz.mean(1)
            gaps=np.array([sh.find_nearest(Vector(q))[3] for q in centers])
            desc.append((round(float(gaps.min()),3),round(float(area[gaps<.5].sum()),1),centers[gaps.argmin()].round(1).tolist()))
        print(n,desc)
    if mask.sum()or hit:
        q=tri[i[mask]] if mask.sum()else tri[[k for k,l in hit]]
        bad.append((float(n),int(mask.sum()),len(hit),p[q].mean((0,1)).round(1).tolist()))
print('BAD',len(bad),bad[:3],bad[-3:])
track=np.array(trace)
if len(track)>2:print('MAX',np.linalg.norm(np.diff(track[:,1:4],2,axis=0)*1.92,axis=1).max())
