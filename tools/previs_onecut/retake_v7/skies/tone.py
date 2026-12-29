"""薄明中の水平線、雲の縁と月。光の向きと時間はカメラ座標に依存しない。"""
from pathlib import Path
import argparse
import sys
import time

import cv2
import numpy as np

from air import (W,H,TAKE,RANGE,START,END,EVENING,NIGHT,view,directions,tl,OLD,
                 ROOT,anchor,files,get)
from stock import LIGHT
from skyplate import smoothstep as ramp
import clouds

U=np.arange(W,dtype='f')[None,:]+.5
V=np.arange(H,dtype='f')[:,None]+.5
ease=anchor.ease
blur=anchor.blur
SAMPLES=(1151,1051,1020,980,1000,1063,1110,1119,1130,1141,1160,1171,1183,1190)


def weight(g):
    if g<1085:
        return ease(START,1001,g)*(1.-ease(1064,END,g))
    return ease(EVENING,1112,g)*(1.-ease(1164,NIGHT,g))


def lit(rgb):
    x=np.clip(rgb,0.,255.)*(1./255.)
    return np.where(x<=.04045,x/12.92,((x+.055)*(1./1.055))**2.4).astype('f')


def rgb(*c):
    return np.array(c,'f')


def mix(a,b,q):
    return a+(b-a)*q[...,None]


def sight(g):
    origin,first,dx,dy=directions(g,W).reshape(4,3)
    x,y,z=(first[:,None,None]+dx[:,None,None]*(U-.5)+dy[:,None,None]*(V-.5))
    scale=1./np.sqrt(x*x+y*y+z*z)
    # 夕陽は西の暗い谷に沈む。上空の南西寄りに色のピークを残す。
    return z*scale, (-.875*x-.484*y)*scale


def cover(g,terrain):
    # 加速度込みの0.5フレーム中央露光で稜線を積分する。
    before,now,future=terrain
    speed=.5*(future-before)
    accel=before+future-2*now
    m=np.zeros((H,W),'f')
    for t in np.linspace(-.225,.225,10):
        y=now+speed*float(t)+.5*float(t*t)*accel
        m+=.1*ramp(-.76,1.41,y[None,:]-V)
    return blur(m,.46+min(.57,abs(g-1151)*.011))


def shelter(bgr):
    # 草原の稜線より手前にいる獣、人、槍先、木。逆光の縁と被写体ブレを含めて保護。
    b,g,r=cv2.split(bgr.astype('f'))
    sky=ramp(13.,63.,b-r)*ramp(3.,24.,b-g)*ramp(93.,157.,b)
    interior=cv2.erode(sky,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5)))
    return np.minimum(sky,blur(interior,1.55))


def old_clouds(f):
    # V6の谷に立つ3D雲も同一の視線で積分する。古い夕空を雲ごと再利用しない。
    h,w=360,640
    raw,alt,_=clouds.integrate(3,f,w,h,True)
    cam,_,*_=anchor.source(3,f)
    eye=cam[:3,3]
    rays=directions(f+1084,w)[3:].reshape(3,3).T
    inv=np.linalg.inv(anchor.data(3,f)['sky']['matrices'][1])
    origin=inv[:3,:3]@eye+inv[:3,3]
    dirs=inv[:3,:3]@rays
    ray=np.r_[origin,dirs.T.ravel(),-17.+2100*.003,1./(.044*2100),3.22/3.06,
              rays.T.ravel(),eye[2]].astype('f')
    valley=np.zeros((h,w,4),'f')
    clouds.tracer()(w,h,anchor.valley_grid(),ray,valley)
    # 近い雲から順に多重散乱による放射輝度と通過光を別々に積算する。
    trans=np.ones((h,w),'f')
    energy=np.zeros_like(trans)
    for p,k in zip((raw[0],valley,alt[1],raw[3],raw[4]),(.18,.24,.102,.17,.168)):
        energy+=trans*p[:,:,1]*k
        trans*=np.exp(-p[:,:,0])
    size=max(.81,anchor.source(3,f)[6]/133.)
    opacity=blur(cv2.resize(1.-trans,(W,H)),1.12*size)
    lamp=blur(cv2.resize(energy,(W,H)),1.19*size)
    lamp+=.19*(lamp-blur(lamp,5.74*size))
    return opacity,np.maximum(lamp,0.)


def moon_mask(f):
    # 非対称な離軸投影。カメラから月の球体に接する光線の内積で求める。
    sky=anchor.data(3,f)['sky']
    eye,rot,lens,_=view(f+1084)
    delta=np.array(sky['center'])-eye
    distance=np.linalg.norm(delta)
    axis=(rot.T@delta/distance).astype('f')
    x,y=(U-W/2)/float(lens),(H/2-V)/float(lens)
    cos=(x*axis[0]+y*axis[1]-axis[2])/np.sqrt(1.+x*x+y*y)
    angle=np.arccos(np.clip(cos,-1.,1.))
    border=(angle-float(np.arcsin(sky['radius']/distance)))*float(lens)
    return 1.-ramp(.18,2.61,border),np.exp(-np.square(border/13.))



def chase(image,clouds,alt,sun,g):
    density,scatter,veil,level=clouds
    low=np.exp(-np.maximum(alt,0)*6.2)
    facing=ramp(.17,1.,sun)
    # 同じ西空の下を走る。昼の青に対し、遠くの霞から先に暖色が回る。
    target=image*rgb(.96,.963,.90)
    dust=low*(.045+.188*facing)
    target=mix(target,rgb(.82,.564,.35),dust)
    rim=ramp(.29,.98,scatter+.32*level)*(.53+.47*facing)
    cloud=mix(rgb(.173,.242,.338),rgb(.895,.834,.738),rim)
    result=mix(target,rgb(.78,.776,.743),veil*(.086+.047*low))
    return mix(result,cloud,density*(.308+.096*low))


def night(image,clouds,alt,sun,g):
    f=g-1084
    density,scatter,veil,level=clouds
    day=1.-ease(29,77,f)
    embers=1.-ease(43,100,f)
    twilight=1.-ease(26,104,f)
    facing=ramp(.34,1.01,sun)
    a=np.maximum(-.016,alt)
    # 太陽の下方移動に従い、青・赤・金の層が異なる高さで薄くなる。
    high=rgb(2.,14.,31.)+day*rgb(24.,32.,53.)
    low=rgb(24.,43.,68.)+day*rgb(128.,119.,95.)
    violet=np.exp(-np.maximum(0.,a)*6.34)
    sky=mix(high,low,violet)
    width=.055+.066*day+.029*facing+.046*twilight
    rim=np.exp(-1.14*(np.maximum(0.,a-.007)/width)**1.42)
    pink=rgb(212.,85.,81.)+day*rgb(38.,56.,39.)
    warm=mix(pink,rgb(258.,145.,88.)+day*rgb(2.,42.,38.),facing)
    sky=mix(sky,warm,rim*embers**.66)
    far=np.exp(-np.maximum(0.,a)*24.)
    sky=mix(sky,rgb(254.,193.,121.)+day*rgb(3.,26.,53.),far*embers*facing*.82)
    bands=np.exp(-((a-width*.8)*8.7)**2)*twilight
    sky+=bands[...,None]*rgb(18.,2.,12.)
    base=lit(sky)
    # 雲底の散乱光と低い光源が抜ける縁。雲は空の光源と視点の間にある。
    ledge=np.clip(.78*scatter+.34*level,0.,1.)
    rim_light=(.28+.72*facing)*np.exp(-np.abs(a-.11)*3.2)
    silver=rgb(53.,72.,96.)+day*rgb(116.,89.,93.)
    blazing=rgb(253.,157.,91.)+day*rgb(0.,39.,64.)
    fire=mix(silver,blazing,rim_light*embers)
    shadow=rgb(10.,24.,43.)+day*rgb(83.,59.,65.)
    bank=mix(lit(shadow),lit(fire),ledge**2.3)
    pencil=veil*(.112+.135*facing)*(.65+.35*twilight)
    layer=mix(base,lit(fire),pencil)
    lower=ramp(.012,.072,a)
    extinction=(.29+.28*lower)*(.43+.57*twilight)
    new=mix(layer,bank,density*extinction)
    # 既存の雲から輪郭と陰影を引き継ぐ。地平線の赤い帯が透ける部分だけ新しい空に置き換える。
    cloud,lamp=old_clouds(f)
    tint=mix(rgb(.624,.821,1.12),rgb(1.52,.727,.402),
             np.clip((rim_light*1.06+.34*day+.14)*embers,0.,1.))
    result=new*(1.-.862*cloud)[...,None]
    result+=(lamp*(.842+.18*day)+(.006+.023*day)*cloud)[...,None]*tint
    protected,halo=moon_mask(f)
    peak=np.maximum(0.,image-blur(image,2.04))
    stars=ramp(.14,.31,a)*(1-day)*(1.-cloud)
    result+=peak*(stars*(1.-halo))[...,None]
    result+=halo[...,None]*rgb(.008,.011,.013)
    return result,protected


def develop(bgr,g):
    atmosphere,terrain=get(TAKE,g)
    raw=cv2.resize(atmosphere,(W,H),interpolation=cv2.INTER_CUBIC).clip(0.,1.)
    sky=cover(g,terrain)
    alt,sun=sight(g)
    linear=LIGHT[bgr[:,:,::-1]]
    layers=cv2.split(raw)
    if g<1085:
        sky*=shelter(bgr)
        color=chase(linear,layers,alt,sun,g)
        keep=np.zeros_like(sky)
    else:
        color,keep=night(linear,layers,alt,sun,g)
        red=bgr[:,:,2].astype('f')
        crest=ramp(36.,127.,red)
        adjust=ramp(-4.6,-1.1,terrain[1][None,:]-V)
        edge=blur(adjust*crest,.8)
        sky=np.maximum(sky,edge*(1.-ease(1157,1171,g)))
    opacity=sky*weight(g)*(1.-keep)
    result=mix(linear,color,opacity)
    if g>=1085:
        # 山の手前の湿った空気にも薄い残照が回り込む。日没で青い環境光へ収束。
        ember=1.-ease(1138,1178,g)
        halo=ramp(-.083,.044,alt)*np.exp(-np.maximum(0.,alt-.04)*10.)
        scattering=.011*weight(g)*halo*(1.-sky)*(1.-keep)
        lighting=mix(rgb(.152,.228,.351),rgb(.726,.325,.163),ramp(-.32,1.,sun)*ember)
        result=mix(result,lighting,scattering)
        opacity=np.maximum(opacity,scattering)
    noise=np.random.default_rng([g,11011]).standard_normal((H,W),dtype='f')
    exposed=255*np.where(result>.0031308,1.055*np.maximum(0,result)**(1/2.4)-.055,12.92*result)
    result=np.rint(exposed+(.61*noise*opacity)[...,None]).clip(0,255).astype('u1')[:,:,::-1].copy()
    outside=opacity<1.e-7
    if np.any(outside):
        assert np.array_equal(bgr[outside],result[outside])
    delta=cv2.absdiff(bgr,result)
    return result,dict(weight=weight(g),maximum=int(delta.max()),mean=float(delta.mean()),
                       modified=int(np.count_nonzero(delta.max(axis=-1))),
                       horizon=float(terrain[1].mean()),clear=int(np.count_nonzero(outside)))


def run(name,selection):
    assert name.isidentifier()
    folder=ROOT/name
    (folder/'plates').mkdir(parents=True,exist_ok=True)
    info={k.name:tl.sha(k) for k in [Path(__file__),Path(anchor.__file__),Path(clouds.__file__)]}
    chosen=RANGE if selection=='all' else SAMPLES if not selection else list(map(int,selection.split(',')))
    receipts=[]
    for i,g in enumerate(chosen):
        tic=time.monotonic()
        src=OLD/f'C/01/show/plates/{g:04}.png'
        dst=folder/f'plates/{g:04}.png'
        path=dst.with_suffix('.json')
        if path.exists():
            row=tl.read(path)
            assert row['recipe']==info and row['input_sha']==tl.sha(src)
            assert tl.sha(dst)==row['sha256']
        else:
            result,row=develop(tl.get(src),g)
            assert cv2.imwrite(str(dst),result,[cv2.IMWRITE_PNG_COMPRESSION,2])
            row.update(G=g,sha256=tl.sha(dst),input=src,input_sha=tl.sha(src),
                       recipe=info,projection=tl.sha(files(TAKE,g).with_suffix('.json')))
            tl.dump(path,row)
            if i%10==0 or selection!='all':
                print('TWILIGHT',g,round(time.monotonic()-tic,2),round(row['mean'],3),row['maximum'],flush=True)
        receipts.append(row)
    if selection=='all':
        tl.dump(folder/'index.json',receipts)


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('name')
    args.add_argument('--selection')
    run(**vars(args.parse_args()))
