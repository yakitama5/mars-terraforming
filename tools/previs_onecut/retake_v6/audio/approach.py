"""接近場面の近接する4コマずつを全帯域と小型再生の近似で比べる。"""
from studio import STEPS,R,U,OUT,write,ff,cli
import sys
from pathlib import Path
import numpy as np
from compact import compact_playback


def compare(path):
    x=np.frombuffer(ff('-i',path,'-vn','-ar',R,'-ac',2,'-t','32','-f','f32le','-'),'<f4').reshape(-1,2)
    assert len(x)==32*R and np.isfinite(x).all()
    x=x[24*R:].copy()
    def db(z):
        return round(float(10*np.log10(max(1e-15,np.mean(np.square(z,dtype=np.float64))))),3)
    result={}
    for cutoff in (0,115,180):
        y=x if not cutoff else compact_playback(x,cutoff)
        samples=[]
        for f in STEPS:
            a=(360+f-1)*U-24*R
            pre,hit=db(y[a-4*U:a]),db(y[a:a+4*U])
            samples.append(dict(F=f,before=pre,hit=hit,rise=round(hit-pre,3)))
        result[str(cutoff)]=samples
        print(path.stem,cutoff,'hit/rise',[(round(p['hit'],1),round(p['rise'],1))for p in samples])
    return dict(source=path.name,sha=cli.digest(path),measurements=result)


if __name__=='__main__':
    previous=OUT.parents[1]/'v5_retake_assets/master/Dear_Mars_720p30_mb_v5_sfx.mp4'
    movie=Path(sys.argv[1])if len(sys.argv)>1 else OUT/'preview.m4a'
    target=Path(sys.argv[2])if len(sys.argv)>2 else OUT/'monitor.json'
    write(target,dict(before=compare(previous),after=compare(movie)))
