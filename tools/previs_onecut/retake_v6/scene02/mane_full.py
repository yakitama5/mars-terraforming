"""右腿の補間と裾の両方を変える露光内外で、影響を受ける全頂点を他の全身と照合。"""
import sys,pathlib,ctypes
sys.dont_write_bytecode=True
ctypes.CDLL(None).pthread_set_qos_class_self_np(0x09,0)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_verify import *

def test():
    original=underfur.prepare(sc)
    daylight.install(sc)
    pelage.install(sc)
    underfur.install(sc,original)
    arm,_,b,_=next(actors(sc))
    for o in sc.objects:
        if o.type=='MESH' and o!=b:o.hide_viewport=True
    raw=get_xyz(b.data.vertices)
    t=faces(b)
    _,link=np.unique(raw,axis=0,return_inverse=True)
    link=link.ravel()
    fs=[656.2080078125,656.21875,656.25,656.3125,656.375,656.390625]
    pts=[]
    for f in fs:
        settime(f)
        pts.append(evaluated(b))
    mane.hem(b)
    mane.thigh(arm)
    rows=[]
    for f,q in zip(fs,pts):
        settime(f)
        p=evaluated(b)
        changed=(p!=q).any(1)
        ids=np.flatnonzero(changed[t].any(1))
        def hits(x):
            whole=BVHTree.FromPolygons(x.tolist(),t.tolist(),all_triangles=True)
            patch=BVHTree.FromPolygons(x.tolist(),t[ids].tolist(),all_triangles=True)
            a,b=np.array(patch.overlap(whole)).T
            a=ids[a]
            keep=~(link[t[a]][:,:,None]==link[t[b]][:,None,:]).any((1,2))
            return set(zip(np.minimum(a,b)[keep].tolist(),np.maximum(a,b)[keep].tolist()))
        old=hits(q)
        new=hits(p)
        r=dict(f=f,affected=changed.sum(),old=len(old),new=len(new),added=sorted(new-old),lost=sorted(old-new))
        rows.append(r)
        print(f,r['affected'],r['old'],r['new'],len(r['added']),flush=True)
        c.write(OUT/'combined.json',rows)
if __name__=='__main__':test()
