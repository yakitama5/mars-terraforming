"""PYTHONPATH=retake_v6/director python -B retake_v6/aperture73/measure.py run 442 503 527"""
from pathlib import Path
import time,sys
import launch as l
from launch import cv2,np

s=l.OUT/'scene05/launch26WYZ'
frames=l.warm(s)
more=np.load(s/'manifolds.npy',mmap_mode='r')
dst=l.OUT/'aperture73'/sys.argv[1]
dst.mkdir(exist_ok=True,parents=True)

for f in map(int,sys.argv[2:]):
    t=time.monotonic()
    _,b,v,stamp,stats=l.process(s,frames,f-l.cut.SHIFT,True,False,more)
    dt=time.monotonic()-t
    old=l.get(l.OUT/f'director/plume04/after/{stamp["G"]:04}.png')
    assert np.array_equal(b,l.get(l.OUT/f'director/plume04/before/{stamp["G"]:04}.png'))
    l.write(dst/f'{f}.png',v)
    obs=dict(seconds=dt,stats=stats,mean=float(cv2.absdiff(old,v).mean()))
    if f in (442,503,527,419):
        x,y={442:(726,607),503:(209,434),527:(270,637),419:(90,430)}[f]
        trio=[b,old,v]
        obs['luma']=[np.rint(i[y,x-4:x+6]@[.0722,.7152,.2126]).astype(int).tolist() for i in trio]
        patch=np.hstack([i[y-80:y+80,x-80:x+80]for i in trio])
        assert cv2.imwrite(str(dst/f'edge{f}.png'),cv2.resize(patch,None,fx=3,fy=3,interpolation=cv2.INTER_NEAREST))
    print(f,round(dt,2),round(obs['mean'],3),obs.get('luma'),flush=True)
    l.dump(dst/f'{f}.json',obs)
