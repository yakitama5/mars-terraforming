"""実メッシュの独立した前腕の開端が袖から露出するかをレンズからの線分で検査。"""
from basis04 import *
import ctypes as ct,numpy as np
from collections import Counter
P=ct.c_void_p;I=ct.c_int
lib=ct.CDLL(str(HAND/'cover.dylib'))
for name,restype,types in [('init',P,[I]),('release',None,[P]),('refit',None,[P,P,P]),('visible',None,[P,I,P,P,P]),
  ('containment',None,[P,I,P,P])]:
    f=getattr(lib,name);f.argtypes=types;f.restype=restype

def islands(tri,n):
    idx=np.arange(n)
    while True:
        old=idx.copy()
        low=np.min(idx[tri],axis=1)
        for k in range(3):np.minimum.at(idx,tri[:,k],low)
        idx=idx[idx]
        if np.array_equal(idx,old):return idx
def seams(tri):
    e=np.concatenate([tri[:,[i,(i+1)%3]]for i in range(3)])
    edges,counts=np.unique(np.sort(e,axis=1),axis=0,return_counts=True)
    return edges[counts==1]
def addr(a):return a.ctypes.data
class Mesh:
    def __init__(self,n):self.p=lib.init(n)
    def refresh(self,coords,faces):
        t=np.ascontiguousarray(faces,'i')
        lib.refit(self.p,addr(coords),addr(t))
    def occlusion(self,cam,pos):
        p=np.ascontiguousarray(pos,'d')
        out=np.empty(len(p))
        lib.visible(self.p,len(p),addr(cam),addr(p),addr(out))
        return out
    def inside(self,points):
        p=np.ascontiguousarray(points,'d')
        out=np.empty(len(p),'i')
        lib.containment(self.p,len(p),addr(p),addr(out))
        return out
def check():
    poses={x['frame']:x for x in read(CACHE/'survey01/trace.json')['rows']}
    map= np.load(HAND/'topology.npz')
    labels=map['labels']
    tri=np.load(HAND/'mesh/0000000.npz')['tri']
    idx=islands(tri,len(labels))
    body=Mesh(len(tri))
    arms={}
    for s in 'LR':
        part=idx[np.flatnonzero(labels==s+'_Index2')[0]]
        pieces=np.flatnonzero(idx[tri[:,0]]==part)
        edge=seams(tri[pieces])
        assert len(edge)>0 and len(edge)<100
        arms[s]=(part,edge,Mesh(len(pieces)))
    rows=[]
    for path in sorted((HAND/'mesh').glob('*.npz')):
        t=int(path.stem)/32
        if t<34:continue
        data=np.load(path)
        xyz=np.ascontiguousarray(data['xyz'],'d')
        tri=data['tri']
        body.refresh(xyz,tri)
        cam=np.asarray(poses[t]['room_m'],'d')
        row=dict(frame=t)
        for s,(part,edge,surface)in arms.items():
            parts=tri[idx[tri[:,0]]==part]
            surface.refresh(xyz,parts)
            line=xyz[edge]
            sample=np.concatenate([line[:,0]*(1-u)+line[:,1]*u for u in np.arange(0.,1.,.125)])
            hidden=body.occlusion(cam,sample)
            counts=[surface.inside(data[k])for k in ('pen','rule')]
            row[s]=dict(edges=len(edge),samples=len(sample),min_cover_mm=float(1000*hidden.min()),
                        open_samples=int(np.count_nonzero(hidden<1.e-5)),tool_votes=[int(y.max()) for y in counts],
                        closest=sample[hidden.argmin()].tolist())
        rows.append(row)
    dump(HAND/'seams.json',dict(rows=rows,source=sha(Path(__file__)),core=sha(HAND/'cover.dylib')))
    for s in 'LR':
        print(s,len(rows),sum(r[s]['open_samples']>0 for r in rows),min(rows,key=lambda r:r[s]['min_cover_mm']))
if __name__=='__main__':check()
