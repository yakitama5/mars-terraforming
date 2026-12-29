"""旧原画のカメラを固定して両輪郭の三角形の投影間隔を測る。"""
from motion12Check import *
from fitting import Patches
known=[130,132,134,136,137,138,140,144,146,150,156,165]
def camera(f):
 base=eye(f,'../../v4_retake_assets/scene04/final01')
 if f in known:
    actual=eye(f,'gesture08')
    assert all(np.array_equal(a,b)for a,b in zip(base,actual))
    return actual
 return base
def evaluate(k):
 data={}
 mask=np.char.startswith(tags,'L_')
 mask&=np.isin(tags,[f'L_{n}{i}'for n in ['Thumb','Index','Mid','Ring','Pinky'] for i in [1,2,3]])
 face=np.isin(tags,['Head','Neck'])
 for f in range(130,166):
    path=ROOT/k/f'{f*32:07}.npz'
    if not path.exists():continue
    obj=np.load(path)
    p=obj['xyz'].astype(float)
    tri=obj['tri']
    loc,axis,focus=camera(f)
    xyz=(p-loc)@axis
    xy=xyz[:,:2]/xyz[:,2:]*[-focus,focus]
    a=Patches(tri,face[tri].any(1));b=Patches(tri,mask[tri].any(1))
    pts=np.column_stack([xy/4000,np.zeros(len(xy))])
    a.update(pts);b.update(pts)
    gap=a.gap(b)*4
    p*=.1
    a.update(p);b.update(p)
    real=a.gap(b)*10
    data[f]=dict(gap_px=gap,real_mm=real,camera='gesture08' if f in known else 'final01',highest_y=360+xy[mask,1].min())
    print(k,f,round(gap,2),round(real,2),round(data[f]['highest_y'],2))
 return data
if __name__=='__main__':
 data={k:evaluate(k)for k in sys.argv[1:]}
 (ROOT/sys.argv[-1]/'projection.json').write_text(json.dumps(data,indent=2))
