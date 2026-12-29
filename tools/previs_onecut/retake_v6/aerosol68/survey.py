"""実カメラから見える水柱を全口で計測する。"""
import sys,json
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from waterline49.geometry import setup,filter26,triangles,flecks
from depth26 import solids
from surf59 import jet as seven
OUT=solids.OUT=seven.OUT.parent/'aerosol68'
sheet=setup()[0].sheet
old=(110,125,135,136,137,145,155,156,157,161,165,183,184,185,189,194,195,196,198,199,200,207,220,235,258,286,295,365)
new=tuple(sorted(int(p.stem) for p in (OUT.parent/'scene05/launch26WA/frames').glob('*.json') if int(p.stem)<460))
def capture(f,revised):
    name='launch26WA' if revised else 'masterV6_01'
    row=json.loads((OUT.parent/f'scene05/{name}/frames/{f:04}.json').read_text())
    c=row['camera']
    m=np.linalg.solve(c['camera_world'],row['vfx']['placement_check']['origin'])
    scale=1280*c['lens_mm']/c['sensor_mm']
    key=OUT/f'{name}{f}.npy'
    if not key.exists():
        more=np.load(OUT.parent/'tripo26/manifolds.npy').reshape(-1,3,3) if revised else None
        np.save(key,solids.depth(row,additional=more))
    return m,scale,np.load(key)
def scan(f,revised,jet=None):
    m,scale,depth=capture(f,revised)
    p=sheet.mesh(f+97.)
    if revised:p,_=filter26.trim(f,p,p)
    p,_=seven.trim(p,p)
    if jet:p,_=jet.trim(p,p)
    a=p.reshape(10,32,53,7,3)@m[:3,:3].T+m[:3,3]
    z=-a[...,2]
    uv=a[...,:2]*[scale,-scale]/z[...,None]+[640,360]
    x,y=np.moveaxis(uv.astype(int),-1,0)
    seen=((x>=0)&(x<1280)&(y>=0)&(y<720)&(z>0)&(z<depth[y.clip(0,719),x.clip(0,1279)])).any(-1)
    center=uv.mean(3)
    rad=np.linalg.norm(uv-center[:,:,:,None],axis=-1).max(-1)
    visible=(rad>=.5)&seen
    visible[6,:,2:]=False
    delta=np.diff(center,axis=2)
    ang=np.arctan2(delta[...,1],delta[...,0])
    bend=np.degrees(np.arccos(np.cos(np.diff(ang,axis=2))))
    length=np.linalg.norm(delta,axis=-1)
    ok=visible[:,:,:-2]&visible[:,:,1:-1]&visible[:,:,2:]&(length[:,:,:-1]>2)&(length[:,:,1:]>2)
    return [[int(v.sum()),int((k&(b>=25)).sum()),round(float(b[k].max(initial=0)),1)] for v,k,b in zip(visible[:,:,5:],ok,bend)]
if __name__=='__main__':
    out={}
    for revised,frames in [(False,old),(True,new)]:
        for f in frames:
            data=out[f'{int(revised)}-{f}']=scan(f,revised)
            print(revised,f,[a[1] for a in data],flush=True)
    (OUT/'survey.json').write_text(json.dumps(out))
