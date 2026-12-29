"""映った点の上にある凝結水・発光の積算厚と、露光のための光源の立ち上がりを再確認する。"""
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'master'),str(ROOT),str(ROOT/'director')]
from timeline import *
from plume27.volume import coordinates, depth
from steam50.column import unpack,material

def trace(row,more,positions):
    w,h=1280,720
    d,gain=material(row)
    q=row['vfx']['quench']
    fire=unpack(q['frame'],q['sha256'],'fire')
    c=coordinates(row,w,h)
    z=depth(row,w,h,more)
    out=[]
    for x,y in positions:
        eye=c[:3]
        axis=c[3:12].reshape(3,3).T@[(x+.5-c[14])/c[12],(y+.5-c[15])/c[13],1.]
        dist=min(z[y,x]*np.linalg.norm(axis),88.)
        direction=axis/np.linalg.norm(axis)
        intervals=np.arange(.001,dist,.028)
        points=eye+intervals[:,None]*direction
        idx=np.rint((points-[0,-5,12])/.224+[160,108,72]).astype(int)
        keep=((idx>=0)&(idx<[320,216,144])).all(1)
        valid=tuple(idx[keep].T[::-1])
        density=d[valid]
        glow=np.clip((fire[valid]-.025)/(.158-.025),0.,1.)
        e=.724*glow**2*(3.-2.*glow)
        coverage=density*.028*gain
        out.append(dict(x=x,y=y,span=float(dist),gain=float(gain),peak=float(glow.max(initial=0)),
                      ignition=float((coverage*e).sum()),thickness=float(coverage.sum()),
                      foreground=float(coverage[intervals[keep]<.6*dist].sum())))
    return out

if __name__=='__main__':
    checks={219:[(650,588),(683,595),(783,596),(838,580)],
            265:[(1021,430),(1021,475),(1030,441),(980,430),(980,451)],
            309:[(295,454),(340,444),(384,488),(418,475),(375,553)],
            419:[(632,506),(645,524),(705,538),(724,548)]}
    folder=OUT/'scene05'/sys.argv[1]
    more=np.load(folder/'manifolds.npy')
    result={}
    for f,points in checks.items():
        r=read(folder/f'frames/{f:04}.json')
        result[str(f)]=trace(r,more,points)
        print(f,[(p['x'],round(p['gain'],2),round(p['ignition'],3),round(p['thickness'],2))for p in result[str(f)]],flush=True)
    path=OUT/'steam50'
    path.mkdir(exist_ok=True)
    dump(path/(folder.name+'.json'),result)
