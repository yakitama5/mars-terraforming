"""顔と指の距離0.5mm以内にある指の面積を、各小三角形256点で積分する。"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sections import OLD,ROOT,np,json
from mathutils.bvhtree import BVHTree

def sample(take):
    folder=ROOT/take
    labels=np.load(OLD/'topology.npz')['labels']
    result={}
    n=16
    x,y=(np.indices((n,n)).reshape(2,-1)+1./3)/n
    flip=x+y>1.
    x[flip],y[flip]=1-x[flip],1-y[flip]
    uv=np.column_stack([x,y,1.-x-y])
    assert uv.min()>0.
    for f in [110,115,120,130]:
        data=np.load(folder/f'{f*32:07}.npz')
        tri=data['tri']
        p=data['xyz'].astype(float)*1000.
        head=tri[np.isin(labels,('Head','Neck'))[tri].any(1)]
        tree=BVHTree.FromPolygons(p.tolist(),head.tolist(),all_triangles=True)
        row=result[f]={}
        for key in ('L_Index','L_Thumb','L_Mid'):
            t=tri[np.char.startswith(labels,key)[tri].any(1)]
            q=p[t]
            area=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)*.5
            total=np.zeros(3)
            for xy,weight in zip(q,area):
                c=xy.mean(0)
                bound=np.linalg.norm(xy-c,axis=1).max()
                if tree.find_nearest(c,float(bound+1.))[0]is None:continue
                g=np.array([tree.find_nearest(v)[3]for v in uv@xy])
                total+=weight*np.mean(g[:,None]<=[.25,.5,1.],axis=0)
            row[key]=total.tolist()
        print(take,f,np.round([v[1]for v in row.values()],2),flush=True)
    (folder/'pressure.json').write_text(json.dumps(dict(sample_count=n*n,gap_mm=[.25,.5,1.],area_mm2=result),indent=2))
if __name__=='__main__':
    for key in sys.argv[sys.argv.index('--')+1:]:sample(key)
