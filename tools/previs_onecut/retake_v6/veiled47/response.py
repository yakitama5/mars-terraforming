"""Blender同梱OCIOで元のAgXとLookを再現。"""
import PyOpenColorIO as ocio
import numpy as np
from pathlib import Path

cfg=ocio.Config.CreateFromFile('/Applications/Blender.app/Contents/Resources/5.3/datafiles/colormanagement/config.ocio')
look=ocio.LookTransform(src='Linear Rec.709',dst='Linear Rec.709',looks='AgX - Medium High Contrast')
display=ocio.DisplayViewTransform(src='Linear Rec.709',display='sRGB',view='AgX')
group=ocio.GroupTransform(transforms=[look,display])
forward=cfg.getProcessor(group).getDefaultCPUProcessor()
inverse=cfg.getProcessor(group,ocio.TRANSFORM_DIR_INVERSE).getDefaultCPUProcessor()

def process(t,a):
    b=np.array(a,dtype='f',order='C',copy=True)
    t.applyRGB(b.reshape(-1,3))
    return b

from arc import W,H,OUT,MASTER,power,json,hashlib


def glare(row):
    # v3/optical_flare.Glass の各チャンネル。上下はここで画像座標へ変換。
    src=row['vfx']['front']['flare']
    u,v=src['source_xy']
    u,v=u-.5,(.5-v)*9/16
    sx=((np.arange(W,dtype='f')+.5)-.5*W)/W
    sy=((np.arange(H,dtype='f')[::-1]+.5)-.5*H)[:,None]/W
    x,y=sx-u,sy-v
    d=np.sqrt(x*x+y*y)
    ghost=np.hypot(sx+u*.635,sy+v*.635)
    field=np.empty((H,W,3),'f')
    for k,(spread,t) in enumerate(((1.12,1.),(.942,.571),(.752,.196))):
        r=d/spread
        halo=.81/(1.+(r/.129)**2)+4.2/(1.+(r/.052)**2)
        shaft=2.78*np.exp(-np.abs(y)/.0031-np.abs(x)/(.176*spread))
        aperture=14.8*np.exp(-((x/.063)**2+(y/.051)**2))
        glint=.042*np.exp(-np.abs(ghost-.065*spread)/.007)
        field[:,:,k]=src['power']*(t*(aperture+shaft+halo)+glint)
    return field


def film(row):
    # retake_v4/scene05/smoke05.grain の実粒子も含める。
    r=row['vfx']['film']
    y,x=np.ogrid[-1:1:H*1j,-1:1:W*1j]
    z=np.random.default_rng(r['clock']).normal(0.,1.,(H,W))
    a=r.get('coefficient',0.)
    z=(z+a*sum(np.roll(z,j,axis=i)for i in (0,1)for j in (-1,1)))/np.sqrt(1+4*a*a)
    rgba=np.ones((H,W,4),'f')
    rgba[:,:,:3]=(1-.032*(x*x+.78*y*y)**2+r['sigma']*z)[:,:,None]
    assert hashlib.sha256(rgba.tobytes()).hexdigest()==r['hash']
    return rgba[::-1,:,0]


def change(rgb,row,scale):
    light=process(inverse,rgb/255.)
    glass=glare(row)*film(row)[:,:,None]*2.**row['camera']['exposure_ev']
    # 白飛びからの逆変換を信用しすぎず、明るい芯にも煙の照りと粒を残す。
    fraction=glass/np.maximum(light,.001)
    share=np.maximum(fraction.max(axis=2),.001)
    safe=np.minimum(1.,.79/share)
    after=light-glass*(safe*(1.-scale))[:,:,None]
    delta=process(forward,after)-process(forward,light)
    return np.rint(rgb+255.*delta).clip(0,255).astype('u1')


if __name__=='__main__':
    import sys
    rows=json.loads((OUT/'paths.json').read_text())
    for arg in sys.argv[1:]:
        row=json.loads((MASTER/f'{int(arg):04}.json').read_text())
        settings=power(row,rows[arg])
        file=OUT/f'raw{arg}.npy'
        rgb=np.load(file)
        np.save(OUT/f'new{arg}.npy',change(rgb,row,settings['power']/settings['old']))
        print(arg,settings,flush=True)
