"""I27d。原板を固定して三つの露光時刻の放射と透過率を記録する。"""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'director'))
from launch import OUT,shutter,volume,read,arc,ascent,mantle,get,number,cut,sha,dump
import numpy as np,cv2
root=OUT/'radiometry70'
take=OUT/'scene05/launch26WYA'
before=OUT/'director/plume03'

def render(tag,frames):
    folder=root/tag
    folder.mkdir(parents=True,exist_ok=True)
    volume.RESULT=folder
    volume.engine()
    more=np.load(take/'manifolds.npy',mmap_mode='r')
    shade=volume.shade
    def sample(*args,**kwargs):
        v,c,z=shade(*args,**kwargs)
        traces.append(v[414:428,696:711,:].copy())
        return v,c,z
    volume.shade=sample
    for f in frames:
        traces=[]
        a=f-cut.SHIFT
        row=read(take/f'frames/{f:04}.json')
        plate=get(before/f'before/{number(5,f):04}.png')
        plate,_=arc.apply(plate,f,row)
        start=time.monotonic()
        (rays,c,z),travel,count=shutter.shoot(row,1280,720,a,more,threads=4)
        elapsed=time.monotonic()-start
        rays=mantle.combine(plate,rays,ascent.height(f))
        image,stats=volume.expose(plate,rays,z,c,a,travel=travel)
        assert cv2.imwrite(str(folder/f'{f}.png'),image)
        print(f,elapsed,cv2.absdiff(image,get(before/f'after/{number(5,f):04}.png')).max(),flush=True)
        dump(folder/f'{f}.json',dict(seconds=elapsed,stats=stats,source=sha(volume.HOME/'transport.cpp'),mantle=sha(volume.HOME/'mantle.py'),traces=np.array(traces).tolist() if f==527 else []))

if __name__=='__main__':render(sys.argv[1],list(map(int,sys.argv[2:])))
