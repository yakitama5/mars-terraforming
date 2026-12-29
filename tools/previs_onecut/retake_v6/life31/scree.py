"""左の第6歩。谷側へ崩れた縁を実際の高さ場に反映する別試行。"""
import json
from pathlib import Path
import numpy as np

OUT=Path(__file__).resolve().parents[2]/'assets/v6_retake_assets'
BED=OUT/'scene06/bed10'
ROW=json.loads((BED/'sightlines.json').read_text())['tangent'][8]
CENTRES=np.array(ROW['centres_m'])
C=CENTRES.mean(0)
BASIS=np.array(ROW['basis'])


def smooth(x):
    t=np.clip(x,0,1)
    return t*t*(3-2*t)


def collapse(field):
    a=field.a
    ix=slice(*np.searchsorted(a,C[0]+np.array([-.31,.31])))
    iy=slice(*np.searchsorted(a,C[1]+np.array([-.31,.31])))
    x=a[None,ix].astype(float)-C[0]
    y=a[iy,None].astype(float)-C[1]
    z=field.z[iy,ix]
    albedo=field.albedo[iy,ix]
    inv=np.linalg.inv(BASIS[:,:2])
    u=x*inv[0,0]+y*inv[1,0]
    v=x*inv[0,1]+y*inv[1,1]
    plane=C[2]+u*BASIS[0,2]+v*BASIS[1,2]
    # 靴底中央の24mm幅と8本の型は維持する。土手の片側にだけ、崩れた粉を戻す。
    chips=.42*np.sin(112*u+37*v+1.4*np.cos(23*v))+.55*np.sin(61*u-151*v+np.cos(31*u))+.46*np.cos(43*u+55*v)
    fall=-u+.00051*chips
    mask=smooth((fall-.031)/.032)*smooth((.255-fall)/.05)*smooth((.188-abs(v))/.065)
    slope=.392+.00143*chips+.012*np.sin(27*v)
    target=(fall-.032)*slope+.004
    d=target+plane-z
    soft=(d-np.hypot(d,.009))*.5
    delta=mask*(soft+(d-soft)*smooth((.087-fall)/.018))
    z+=delta
    albedo+=mask*(.04*chips-.026-albedo)*smooth((fall-.045)/.03)*smooth((.147-fall)/.053)
    assert np.all(delta[abs(u)<.014]==0)
    return dict(points=int(np.count_nonzero(delta)),size=[float(delta.min()),float(delta.max())])


def prepare(field):
    import hashlib
    from pathlib import Path
    before=field.sample(*CENTRES[:,:2].T)
    stats=collapse(field)
    protected=field.cut
    core=field.settled[protected,protected].copy()
    field.settled[:]=field.z
    field.settled[protected,protected]=core
    assert np.array_equal(before,field.sample(*CENTRES[:,:2].T))
    assert np.array_equal(before,field.sample(*CENTRES[:,:2].T,True))
    def digest(data):return hashlib.sha256(data).hexdigest()
    return dict(stats=stats,centres=before.tolist(),source=digest(Path(__file__).read_bytes()),
                surface=digest(field.z),albedo=digest(field.albedo),settled=digest(field.settled),
                parent=digest((BED/'floor.npz').read_bytes()))


def install(scope):
    # v6 の支持点と飛翔解析は bed10 参照を維持。三角化と散乱前に試行の高低差を足す。
    import deposit
    from base06 import seal,read
    surface=scope['surface06']
    folder=scope['folder']
    assert deposit.ground.DIR==BED

    class Weathered(surface.Floor):
        def __init__(self):
            super().__init__()
            receipt=prepare(self)
            seal(folder/'scree.json',receipt)
            peer=folder.parents[1]/('scene06'if folder.parent.name=='scene07' else 'scene07')/folder.name/'scree.json'
            if peer.exists():assert read(peer)==receipt

    surface.Floor=Weathered
