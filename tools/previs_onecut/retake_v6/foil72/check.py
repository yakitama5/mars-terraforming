"""撮影済みの行列で銀箔の円筒に戻す。"""
from pathlib import Path
import sys
import json
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from tucks69.relief import atlas as prior, W, H, CIRC
V = HERE.parents[1]/'assets/v6_retake_assets'
rows = {r['frame']:r for r in json.loads((V/'tucks69/probe/camera.json').read_text())['rows']}


def sample(g, x, y):
    row = rows[g]
    camera = np.linalg.solve(row['ship_world'],row['camera_world'])
    focal = 1280*row['lens_mm']/row['sensor_mm']
    d = np.stack(((x+.5-640)/focal,(360-y-.5)/focal,-np.ones_like(x)),axis=-1) @ camera[:3,:3].T
    origin = camera[:3,3]
    a = (d[...,::2]**2).sum(axis=-1)
    b = d[...,::2] @ origin[::2]
    c = origin[::2] @ origin[::2]-4
    disc = b*b-a*c
    t = (-b-np.sqrt(disc))/a
    p = origin+t[...,None]*d
    return 2*(np.pi+np.arctan2(p[...,2],p[...,0])),2.5-5.30-p[...,1]


def check():
    import hashlib
    import os
    from unittest.mock import patch
    from blanket60.relief import atlas as earlier
    from foil72.relief import atlas
    from foil72 import run

    for take,spec,expected in [('cladding32F','90,99,106,115,140,180',[90,99,106,115,140,180]),
                               ('cladding32F2','80..254',list(range(80,255)))]:
        with patch.dict(os.environ,MARS_SERIAL_LOCK=str(V/'cycles.lock')), patch.object(run.launch04,'work') as work:
            run.main(take,spec,'final')
            script, source, folder, argv = work.call_args.args
            assert run.launch04.LOCAL==HERE and (HERE/(script+'.py')).is_file()
            assert source.is_file() and folder==V/'cladding32'/take
            assert argv==[','.join(map(str,expected))]
    old, new = prior(), atlas()
    reference = json.loads((V/'tucks69/probe/sweep.json').read_text())
    assert hashlib.sha256(old.tobytes()).hexdigest()==reference['silver']['relief']
    assert np.array_equal(new,atlas()) and np.isfinite(new).all()
    assert np.array_equal(old[...,3],new[...,3]) and 0<=new.min()<=new.max()<=1
    # 第5稿の全変更点を再投影し、船体座標系で推定した銀箔の位置を照合。
    j,i = np.where((old!=earlier()).any(2))
    angle = (i+.5)*CIRC/W/2-np.pi
    points = np.stack([2*np.cos(angle),-5.30+2.5-(j+.5)*5/H,2*np.sin(angle),np.ones_like(angle)],axis=1)
    errors = []
    for g in (90,99,106,115,140):
        r = rows[g]
        view = points@np.linalg.solve(r['camera_world'],r['ship_world']).T
        f = 1280*r['lens_mm']/r['sensor_mm']
        q = [640,360]+view[:,:2]/view[:,2:3]*[-f,f]
        q = q[(q[:,1]<720)]
        errors.append(float(np.max(np.abs(np.r_[q.min(0),q.max(0)]-reference['sweep'][g-80]['box']))))
    assert max(errors)<.5,errors
    j,i = np.where((old!=new).any(2))
    u,z = (i+.5)*CIRC/W,(j+.5)*5/H
    assert 8.03<u.min()<u.max()<8.84 and 1.81<z.min()<z.max()<2.41
    info = dict(relief=hashlib.sha256(new.tobytes()).hexdigest(), changed=len(j),
                extent=[u.min(),z.min(),u.max(),z.max()], bounds_error_px=errors, regions=[])
    for g,x,y,w,h in [(90,416,682,27,9),(90,407,700,42,20),(99,605,531,32,24),
                      (106,658,452,64,54),(115,704,404,49,42),(140,610,407,30,27)]:
        j,i = np.mgrid[y:y+h,x:x+w]
        u,z = sample(g,i,j)
        assert (z>0).all() and (z<5).all()
        k = np.rint(z*(H-1)/5).astype(int),np.floor(u*W/CIRC).astype(int)
        changed = int((old[k]!=new[k]).any(2).sum())
        tilted = [int((np.linalg.norm(2*a[k][...,:2]-1,axis=-1)>.35).sum()) for a in (old,new)]
        if g==99 or y==700:
            assert changed==0
        if y==682:
            assert tilted[1]>w*h*.55
        info['regions'].append(dict(frame=g,box=[x,y,w,h],changed=changed,tilted=tilted))
    dest = V/'foil72'
    dest.mkdir(exist_ok=True)
    (dest/'check.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info)


if __name__=='__main__':
    check()
