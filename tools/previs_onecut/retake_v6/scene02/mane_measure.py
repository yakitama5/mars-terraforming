"""撮影を伴わない実メッシュ検査。"""
import sys,pathlib,ctypes
sys.dont_write_bytecode=True
ctypes.CDLL(None).pthread_set_qos_class_self_np(0x09,0)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_check import *
import mane
from mathutils.bvhtree import BVHTree
import bpy
from underfur import scalar

def pair():
    b=bodies[0]
    ref=b.copy()
    ref.data=b.data.copy()
    sc.collection.objects.link(ref)
    return b,ref

def evaluated(b):
    obj=b.evaluated_get(graph)
    return world(get_xyz(obj.data.vertices),obj)

def intersections(p,t,changed,link):
    # 革を動かす三角形を含む全組を検査。形状がUV展開用に複製された頂点を隣接扱いにする。
    ids=np.flatnonzero(changed[t].any(1))
    s=p[changed]
    valid=((p>s.min(0)-.045)&(p<s.max(0)+.045)).all(1)
    ids2=np.flatnonzero(valid[t].any(1))
    idx,tt=np.unique(t[ids2].ravel(),return_inverse=True)
    tree=BVHTree.FromPolygons(p[idx].tolist(),tt.reshape(-1,3).tolist(),all_triangles=True)
    pairs=np.asarray(tree.overlap(tree),int)
    if len(pairs)==0:return set()
    a,b=ids2[pairs[pairs[:,0]<pairs[:,1]]].T
    keep=np.isin(a,ids)|np.isin(b,ids)
    a,b=a[keep],b[keep]
    keep=~(link[t[a]][:,:,None]==link[t[b]][:,None,:]).any((1,2))
    return set(zip(a[keep].tolist(),b[keep].tolist()))

def run(b,ref,fs,name):
    raw=get_xyz(ref.data.vertices)
    old=get_xyz(b.data.vertices)
    changed=(raw!=old).any(1)
    t=faces(ref)
    _,link=np.unique(raw,axis=0,return_inverse=True)
    link=link.ravel()
    print('probe',changed.sum(),len(t),len(np.unique(link[changed])),flush=True)
    rows=[]
    for f in fs:
        settime(f)
        p=evaluated(b)
        q=evaluated(ref)
        i,j=(intersections(pts,t,changed,link) for pts in (q,p))
        r=dict(f=f,old=len(i),original=sorted(i),new=len(j),added=sorted(j-i),lost=sorted(i-j))
        rows.append(r)
        print(f,len(i),len(j),len(j-i),len(i-j),flush=True)
        c.write(OUT/(name+'.json'),rows)
        np.savez(OUT/f'{name}-{f}',idx=np.flatnonzero(changed),p=p[changed],q=q[changed],xyz=raw[changed])
    return rows

if __name__=='__main__':
    b,ref=pair()
    print(mane.hem(b))
    run(b,ref,[624,639,654,655,656,612,685],'cut03')
