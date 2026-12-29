"""旧・新の発生群を同じレンズと旧露光に通し、視錐台内の中心数を報告。"""
import sys
from pathlib import Path
import json
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from clock7 import BASE, OLD, OUT, OFFSET, HEAD, DELAY
sys.path[:0]=[str(BASE/'retake_v6'),str(BASE/'retake_v6/scene05')]
from ignition26 import brine
from frost import Shards
import ascent


def project(points,r,record):
    view=np.linalg.solve(record['camera']['camera_world'],record['vfx']['placement_check']['origin'])
    pts=points@view[:3,:3].T+view[:3,3]
    focal=record['camera']['projection'][0][0]*640.
    pixels=focal/np.maximum(-pts[:,2],.0001)
    xy=pts[:,:2]*pixels[:,None]*[1.,-1.]+[640.,360.]
    visible=(r[:,0]>0)&(pts[:,2]<-.035)&(xy[:,0]>0)&(xy[:,1]>0)&(xy[:,0]<1280)&(xy[:,1]<720)
    radius=r[:,0]*pixels
    return dict(alive=int((r[:,0]>0).sum()),frustum=int(visible.sum()),
                over_1_5px=int((visible&(radius>=1.5)).sum()),over_3px=int((visible&(radius>=3.)).sum()))


def inspect():
    data={}
    legacy=brine.Ice()
    shards=Shards()
    assert ascent.FULL<min(shards.on)<ascent.RELEASE and min(shards.local)>16.
    checks=[]
    distance=100.
    for i in range(319*4,447*4):
        p=i/4.
        xyz,v,r,t=shards.flight(p)
        shown=r[:,0]>0
        rel=xyz[:,2]-ascent.height(p)
        sep=np.linalg.norm(xyz[:,:2],axis=1)-1.15*r[:,0]
        for lo,hi,radius in [(16,42,6.54),(13,16,7.4),(10,13,9.01),(3.89,10,9.58),(0,3.89,7.62)]:
            ids=shown&(rel>=lo)&(rel<hi)
            if ids.any():distance=min(distance,float(min(sep[ids])-radius))
        if i%4==0 and p>=365:
            file=OLD/f'scene05/launch26WYZB/frames/{int(p):04}.json'
            row=json.loads(file.read_text())
            old,_,radius,_=legacy.flight(p)
            checks.append(dict(physical=int(p),v7=int(p)-OFFSET,v6=int(p)-144,
                 previous=project(old,radius,row),new=project(xyz,r,row)))
    assert distance>0, distance
    report=dict(min_clearance_m=distance,seed=56742026,first=float(min(shards.on)),checks=checks)
    (OUT/'pad/frost.json').write_text(json.dumps(report,indent=2)+'\n')
    for k in checks:
        if k['v7'] in (270,278,287,288,300,315,330,333,346):
            print(k)
    print('min gap',distance)


if __name__=='__main__':
    inspect()
