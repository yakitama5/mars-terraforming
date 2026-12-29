"""Blender不要。全露光の床と流向、旧・新カメラでの短径を再計測する。"""
import sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from torrent39 import jet
from spray21 import flow,clearance

root=jet.OUT.parent/'scene05'
read=lambda p:json.loads(p.read_text())
dolly=read(root/'launch26A/dolly.json')
controls=dolly['controls']


def camera(f,new):
    data=read(root/f'masterV6_01/frames/{f:04}.json')
    c=data['camera']
    pad=np.array(data['vfx']['placement_check']['origin'])
    m=np.array(c['camera_world'])
    lens=c['lens_mm']
    if new and f<=dolly['end']:
        def at(key):
            tick,v=controls[key][(f-dolly['start'])*8]
            assert tick==f
            return v
        m[:3,3]=[at(f'location[{i}]') for i in range(3)]
        q=np.array([at(f'rotation_quaternion[{i}]') for i in range(4)])
        w,x,y,z=q/np.linalg.norm(q)
        a=np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
        m[:3,:3]=np.eye(3)+2*(w*a+a@a)
        lens=at('lens[0]')
    return np.linalg.solve(m,pad),1280*lens/c['sensor_mm']


def projection(f,new,d):
    m,scale=camera(f,new)
    hit=(d['r']>0)&d['hit']&(d['port']==6)
    p=d['p'][hit]@m[:3,:3].T+m[:3,3]
    z=-p[:,2]
    uv=p[:,:2]*scale/z[:,None]
    screen=(z>0)&(abs(uv[:,0])<640)&(abs(uv[:,1])<360)
    w=2*d['r'][hit]*scale/z
    return dict(total=len(p),on_screen=int(screen.sum()),
                distance_m=float(np.median(np.linalg.norm(p,axis=1))) if len(p) else None,
                diameter_px=float(np.median(w[screen])) if screen.any() else None,
                above_one=int(((w>=1)&screen).sum()))


if __name__=='__main__':
    report={}
    checked=0
    cosine=1.
    gap=100.
    for f in range(jet.START+1,jet.END):
        d,key=jet.sample(f)
        active=d['r']>0
        if not active.any(): continue
        v=d['v'][active]
        a,b=[jet.drops(f+dt)['p'][active] for dt in (-.25,.25)]
        dp=(b-a)*60.
        cos=(dp*v).sum(1)/np.linalg.norm(dp,axis=1)/np.linalg.norm(v,axis=1)
        cosine=min(cosine,float(cos.min()))
        gap=min(gap,float((d['p'][active,2]-abs(v[:,2])/120.-(d['r']*d['ratio'])[active]).min()))
        checked+=len(dp)
        row=report[f]=dict(count=len(dp))
        if f>=195:row['revised']=projection(f,True,d)
        if (root/f'stockSpray03/frames/{f:04}.json').exists() or f==195:
            old=flow.drops(f)
            old['r']=clearance.radii(f,old)
            row.update(I21c=projection(f,False,old),I21d=projection(f,False,d))
    summary=dict(count=checked,cos_min=cosine,min_floor_gap_m=gap)
    print(summary)
    for f in [136,156,195,207,258,275,286,300,320,365,410]:
        print(f,report[f])
    assert checked==read(jet.OUT/'result.json')['audited']
    assert gap>.002 and cosine>.999
    (jet.OUT/'projection.json').write_text(json.dumps(dict(summary=summary,frames=report),indent=1))
