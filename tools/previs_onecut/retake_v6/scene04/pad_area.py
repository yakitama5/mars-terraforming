"""筆圧の代理量。紙を引く手の示指の鉛筆からの等距離面積を測る。"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sections import ROOT,OLD,np,json
from mathutils.bvhtree import BVHTree

def measure(take):
    source=ROOT/take
    topology=np.load(OLD/'topology.npz')
    mask=np.char.startswith(topology['labels'],'R_Index')
    n=16
    x,y=(np.indices((n,n)).reshape(2,-1)+1./3)/n
    flip=x+y>1.
    x[flip],y[flip]=1.-x[flip],1.-y[flip]
    sample=np.column_stack([x,y,1.-x-y])
    result={}
    for frame in (190,230,270,290,307,325,350):
        state=np.load(source/f'{frame*32:07}.npz')
        t=state['tri']
        p=state['xyz'].astype(float)*1000.
        pen=state['pen'].astype(float)*1000.
        tree=BVHTree.FromPolygons(pen.tolist(),topology['pencil'].tolist(),all_triangles=True)
        tri=p[t[mask[t].any(1)]]
        total=np.zeros(4)
        for a in tri:
            center=a.mean(0)
            if tree.find_nearest(center,float(np.linalg.norm(a-center,axis=1).max()+1.1))[0]is None:continue
            distances=np.array([tree.find_nearest(pos)[3]for pos in sample@a])
            area=.5*np.linalg.norm(np.cross(a[1]-a[0],a[2]-a[0]))
            total+=area*(distances[:,None]<=[.25,.50,.75,1.]).mean(0)
        result[frame]=total.tolist()
        print(take,frame,np.round(total,2),flush=True)
    return result
if __name__=='__main__':
    dest=sys.argv[-1]
    data={take:measure(take)for take in ('motion03',dest)}
    (ROOT/dest/'pad_area.json').write_text(json.dumps(data,indent=2))
