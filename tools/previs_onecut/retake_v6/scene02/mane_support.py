"""アニメーション済みの面で法線が不定になる根を除くための適地検査。"""
import sys,pathlib,ctypes
sys.dont_write_bytecode=True
ctypes.CDLL(None).pthread_set_qos_class_self_np(0x09,0)
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from mane_verify import *

def survey():
    body=bodies[3]
    for o in sc.objects:
        if o.type=='MESH' and o!=body:o.hide_viewport=True
    # GN の補助点と同じ位置を切り出す。
    root,rows=mane.sites(body,get_xyz(body.data.vertices))
    def normals(p):
        a,b,c,d=p[rows]
        n=np.cross(a-b,c-d)
        size=np.linalg.norm(n,axis=1)
        return n/np.maximum(size[:,None],1.e-12),size
    _,rest=normals(get_xyz(body.data.vertices))
    prev=None
    agree=np.ones(len(root))
    area=np.ones(len(root))
    rate=np.zeros(len(root))
    times=np.unique(np.r_[np.arange(550.,709.),612+np.arange(-4,5)/16,639+np.arange(-4,5)/16,655+np.arange(-4,5)/16])
    for f in times:
        settime(f)
        obj=body.evaluated_get(graph)
        mesh=obj.data
        pts=get_xyz(mesh.vertices)
        v=np.empty_like(pts)
        mesh.vertices.foreach_get('normal',v.ravel())
        n,size=normals(pts)
        agree=np.minimum(agree,(n*v[root]).sum(1))
        area=np.minimum(area,size/rest)
        if prev is not None:
            rate=np.maximum(rate,np.linalg.norm(n-prev,axis=1)/(f-last))
        prev=n
        last=f
        if f%25==0:print(f,len(root),sum((agree>.22)&(area>.33)&(rate<.32)),flush=True)
    np.savez(OUT/'support',root=root,agree=agree,area=area,rate=rate,rows=rows)
    keep=(agree>.22)&(area>.33)&(rate<.32)
    c.write(OUT/'roots.json',dict(reject=root[~keep].tolist(),accepted=int(keep.sum()),frames=times.tolist()))

if __name__=='__main__':survey()
