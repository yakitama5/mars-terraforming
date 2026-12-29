"""F515〜517 の現行シャッター。原板のない区間は旧版の実測視点と機構で検証。"""
import launch as l
from launch import np,cv2
s=l.OUT/'scene05/launch26WYZ'
more=np.load(s/'manifolds.npy',mmap_mode='r')
dst=l.OUT/'aperture73'
obs=[]
for f in [515,516,517]:
    row=l.read(l.ANCHOR/f'frames/{f:04}.json')
    (rays,_,_),_,n=l.shutter.shoot(row,1280,720,f-l.cut.SHIFT,more,threads=4)
    v=rays[:,:,3]
    obs.append(dict(frame=f,exposures=n,trans=float(v.mean()),delta=float(cv2.absdiff(prev,v).mean()) if obs else None))
    prev=v
    print(obs[-1],flush=True)
l.dump(dst/'continuity.json',obs)
