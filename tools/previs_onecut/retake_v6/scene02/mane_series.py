"""変更した頂点と接する三角形を、元の全身三角形と照合する。"""
import sys,pathlib,ctypes
sys.dont_write_bytecode=True
ctypes.CDLL(None).pthread_set_qos_class_self_np(0x09,0)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_verify import *

def normal(p,tri):
    a,b,c=p[tri].transpose(1,0,2)
    n=np.cross(b-a,c-a)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-14)

def run_series():
    b,ref=prepare()
    for o in sc.objects:
        if o.type=='MESH' and o not in (b,ref):o.hide_viewport=True
    raw=get_xyz(ref.data.vertices)
    post=get_xyz(b.data.vertices)
    changed=(raw!=post).any(1)
    t=faces(ref)
    tri=t[changed[t].any(1)]
    _,link=np.unique(raw,axis=0,return_inverse=True)
    link=link.ravel()
    _,j,k=np.unique(raw[changed],axis=0,return_index=True,return_inverse=True)
    j=j[k.ravel()]
    # 未変更の面との交差判定も漏らさないよう、全身の辺長の上界で広げる。
    def collisions(p):
        ids=np.flatnonzero(changed[t].any(1))
        s=p[t[ids]].reshape(-1,3)
        inside=np.ones(len(t),bool)
        for axis in range(3):
            v=p[:,axis][t]
            inside &= (v.max(1)>=s[:,axis].min()) & (v.min(1)<=s[:,axis].max())
        ids2=np.flatnonzero(inside)
        def tree_for(index):
            idx,tt=np.unique(t[index].ravel(),return_inverse=True)
            return BVHTree.FromPolygons(p[idx].tolist(),tt.reshape(-1,3).tolist(),all_triangles=True)
        pairs=np.array(tree_for(ids).overlap(tree_for(ids2)))
        if len(pairs)==0:return set()
        a,b=ids[pairs[:,0]],ids2[pairs[:,1]]
        keep=~(link[t[a]][:,:,None]==link[t[b]][:,None,:]).any((1,2))
        return set(tuple(sorted(pair)) for pair in zip(a[keep].tolist(),b[keep].tolist()))
    fs=np.unique(np.r_[np.arange(580,708),np.arange(623.75,624.375,.125),np.arange(638.75,639.375,.125),np.arange(653.5,656.625,.125),np.arange(656.1875,656.421875,1/64)])
    rows=[]
    samples=[]
    for f in fs:
        settime(f)
        p=evaluated(b)
        q=evaluated(ref)
        i,h=collisions(q),collisions(p)
        gap=np.linalg.norm(p[changed]-p[changed][j],axis=1).max()
        dot=(normal(p,tri)*normal(q,tri)).sum(1)
        r=dict(f=f,old=len(i),new=len(h),added=sorted(h-i),lost=sorted(i-h),minimum_cos=dot.min(),flips=(dot<=0).sum(),
               gap_mm=gap*1000,mm=np.linalg.norm(p-q,axis=1).max()*1000,unchanged_max=np.abs(p[~changed]-q[~changed]).max())
        rows.append(r)
        samples.append((p[changed],q[changed]))
        if len(rows)%10==1 or len(h-i)>0:
            print(f,len(i),len(h),len(h-i),r['flips'],gap*1000,flush=True)
            c.write(OUT/'series.json',rows)
    np.savez(OUT/'motion',fs=fs,p=np.array(samples),idx=np.flatnonzero(changed),xyz=raw[changed])
    c.write(OUT/'series.json',rows)

if __name__=='__main__':run_series()
