"""S5の近い逆光。原板の光学寄与を変更し、その他の光源・散乱は保持する。"""
import json,hashlib
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
V=HERE.parents[1]/'assets/v6_retake_assets'
OUT=V/'veiled47'
MASTER=V/'scene05/masterV6_01/frames'
W,H=1280,720


def smooth(x):
    u=min(1.,max(0.,x))
    return u*u*u*(10.+u*(-15.+u*6.))


def power(row,path):
    src=row['vfx']['front']
    old=src['flare']['power']
    wet=src['lamps'][0]/(1374.*src['fire'])
    direct=wet*path['transmission']
    irradiance=src['lamps'][0]*path['transmission']/(4.*np.pi*path['distance']**2)
    # 散乱光の実灯はそのまま。レンズの強い反射は入射光量に対して遅れて立ち上げる。
    threshold=smooth((irradiance-1.12)/1.84)
    handoff=smooth((row['frame']-730.)/10.)
    scale=direct*threshold
    return dict(old=old,irradiance=irradiance,wet=wet,threshold=threshold,handoff=handoff,
                power=old*(scale+(1.-scale)*handoff))


def apply(image,f,row):
    if f<724 or f>=740:
        return image,dict(frame=f,active=False)
    assert row['frame']==f and image.shape==(H,W,3) and image.dtype==np.uint8
    info=json.loads((OUT/f'{f:04}.json').read_text())
    assert info['frame']==f and info['negative']==row['sha256']
    assert info['original']==hashlib.sha256(image.tobytes()).hexdigest()
    import cv2
    b=cv2.imread(str(OUT/f'{f:04}.png'))
    assert info['result']==hashlib.sha256(b.tobytes()).hexdigest()
    return b,info


def relight(shot,f,state):
    """再撮影用。blast.site 返却後、撮影前に近い逆光のレンズ像だけを置換。"""
    if not 724<=f<740:
        return
    front=state['front']
    paths=json.loads((OUT/'paths.json').read_text())
    path=paths[str(f)]
    assert path['lamp']==front['lamps'][0]
    np.testing.assert_allclose(front['flare']['source_xy'],path['uv'],atol=1.e-5)
    settings=power(dict(frame=f,vfx=state),path)
    ash=shot.eclipse.ash
    front['flare']=ash.glass.update(ash.sun,settings['power'])
    front['veiled47']=dict(path=path,**settings)
