"""地表を新しく敷き直す。支持点と既存の踏面を保存し、段差を斜面に、飛砂の着地を再計算。"""
from pathlib import Path
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'retake_v5/scene06'))
import ground
from ground import feet,rad,topo,field,smooth,rows,eject06,sha,read,dump,HOME
OUT=ROOT/'assets/v6_retake_assets/scene06'
PREVIOUS=ground.OUT/'bed02'

def choose(index=1):
    ground.DIR=OUT/f'bed{index:02}'
    ground.DST=OUT/f'flights{index:02}'
    ground.use()

def pillow(h,r):
    import cv2
    return cv2.GaussianBlur(h,(0,0),r)

def depth_metrics(a,z):
    cut=rows(a,-.117,.117)
    c=z[cut,cut]
    w=a[cut]
    slopes=np.hypot(*np.gradient(c,w,w))
    return dict(height_rms_um=float(1e6*(c-pillow(c,3.7)).std()),
                slope_deg=np.percentile(np.rad2deg(np.arctan(slopes)),[50,90,99]).tolist())

def sieve(a,h,color,delta):
    zone=rows(a,-1.73,1.73)
    x,y=a[None,zone],a[zone,None]
    top=h[zone,zone]
    tint=color[zone,zone]
    radius=np.hypot(x,y)
    mask=(1.-smooth((radius-.51)/.83))*smooth((radius-.004)/.013)
    # 靴底の支持面を傷めず、縁の外側を崩す。
    cuff=np.zeros_like(radius)
    for cx,cy,yaw in feet.values():
        dx,dy=x-cx,y-cy
        theta=rad(yaw+90)
        u,v=dx*np.cos(theta)+dy*np.sin(theta),dx*np.sin(theta)-dy*np.cos(theta)
        step=((u/.090)**6+(v/.186)**6)**(1./6)
        mask*=smooth((step-1.035)/.16)
        cuff+=np.exp(-((step-1.09)/.146)**2)*smooth((step-1.035)/.085)
    # 踏み跡は粗い地表変位を除いた上で、谷に粉が落ち込み稜線の片側に薄く残る。
    # 初動前にある模様は歩行で流れた場所。月面に風は仮定しない。
    wide=field(8921,x,y,.086)
    mottle=field(8922,x,y,.0195)
    seed=field(8923,x,y,.0055)
    repose=field(8924,x,y,.054)
    apron=np.zeros_like(radius)
    worn=np.zeros_like(radius)
    preserve=np.zeros_like(radius)
    for cx,cy,angle in [(.355,.077,-1.64),(.747,-.16,-1.755),(1.182,-.085,-1.64)]:
        u=(x-cx)*np.cos(angle)+(y-cy)*np.sin(angle)
        v=(y-cy)*np.cos(angle)-(x-cx)*np.sin(angle)
        tread=((abs(u)/(.074+.006*np.tanh(22*v)))**3.1+(abs(v)/.153)**3.1)**(1/3.1)
        centre=tread+.041*mottle+.023*seed
        lip=np.exp(-((centre-1.136)/.18)**2)*(.56+.29*mottle+.39*repose)
        apron+=lip
        worn+=(1.-smooth((centre-.93)/.18))
        # 溝の荷重側は立ったまま、反対側へだけ稜線を崩す。
        bank=np.sin((v+.043*abs(u))*271.+.42)
        preserve+=(1.-smooth((centre-.85)/.315))*np.clip(.65+.245*bank+.155*mottle,.41,.891)
    # 可変格子での斜面を滑らかにする。光を遮る実変位は細粒・落ちた粉と分離。
    coarse=pillow(top,3.15)
    veil=pillow(top,1.43)
    rounding=np.clip(.73+.31*mottle+.21*repose,.19,.91)
    t=veil+(coarse-veil)*rounding
    alley=(.36+.26*repose+.23*seed)
    irregular=.00111*wide+.00053*mottle+.000136*seed
    slope=.71*x+.53*y+.0076*mottle+.014*wide
    slide=.00048*alley*np.sin(198.*slope+3.1*repose)
    flow=.000072*field(8925,x,y,.00232)+.000037*field(8926,x,y,.00086)
    spill=.0051*apron-.00173*worn*(.68+.26*mottle)
    target=t+preserve*(top-t)+irregular+slide+flow+spill
    top+=mask*(target-top)
    top+=cuff*(.0039+.0016*repose+.00069*seed)
    # 中間スケールの塗り斑を地形由来の陰影に還元する。
    tint+=mask*(.041*wide+.019*mottle-.174*worn+.012*apron-.78*tint)-.106*cuff
    core=rows(a,-.076,.076)
    x,y=a[None,core],a[core,None]
    r=np.hypot(x,y)
    theta=np.arctan2(y,x)
    side=field(8951,x,y,.0094)
    texture=field(8952,x,y,.0027)
    skirt=.024+.0037*side+.0017*texture+.0019*np.cos(3*theta-.45)
    pile=np.exp(-((r-skirt)/(.0107+.0029*side))**2)
    slump=(.61+.24*np.cos(2*theta-1.1)+.27*side+.13*texture)
    talus=np.exp(-((r-.041-.007*side)/.017)**2)*slump
    fan=np.exp(-((r-.029-.0061*side)/.014)**2)*(.5+.5*np.cos(theta+1.44))**4
    pushed=.54*pillow(delta,1.82)+(.0034+.0021*slump)*pile+.00307*talus
    pushed+=.00623*fan*(.77+.26*texture+.27*side)
    pushed*=1.-smooth((r-.059)/.015)
    return pushed.astype('f')

def granular():
    rng=np.random.default_rng(1207196902)
    packs=[]
    # 45〜100µm級の粒は拡散・法線へ。解像できる凝集体に別の粒径分布と影を与える。
    for count,centre,area,diameter_mm in [
      (104000,(.044,-.036),(.205,.183),(.134,.465)),
      (48000,(.002,-.035),(.194,.186),(.319,.949)),
      (12000,(.0,-.012),(.068,.062),(.193,.662)),
      (43000,(.060,.022),(.373,.306),(.224,.733)),
      (34000,(.354,.077),(.269,.146),(.251,.648)),
      (7400,(.0,.0),(2.21,2.21),(.34,1.69))]:
        x,y=rng.uniform(-1.,1.,(2,count*3))*np.array(area)[:,None]+np.array(centre)[:,None]
        density=.65+.19*field(8938,x,y,.057)+.18*field(8942,x,y,.0094)
        keep=(np.hypot(x,y)>.0065)&(rng.random(len(x))<density)
        for cx,cy,yaw in feet.values():
            keep &= np.hypot(x-cx,y-cy)>.202
        assert np.sum(keep)>=count
        lo,hi=diameter_mm
        r=(lo+(hi-lo)*rng.random(count)**1.64)*.0005
        packs.append(np.stack([x[keep][:count],y[keep][:count],r],axis=1))
    return np.vstack(packs).astype('f')

def generate(index):
    choose(index)
    bed=ground.DIR
    bed.mkdir(parents=True,exist_ok=True)
    base=read(PREVIOUS/'geometry.json')
    assert base['terrain']==sha(PREVIOUS/'floor.npz')
    with np.load(PREVIOUS/'floor.npz')as d:
        a,h,tint,delta=(d[k]for k in ['a','z','color','delta'])
    start=depth_metrics(a,h)
    response=sieve(a,h,tint,delta)
    if index>=3:
        import relief
        response=relief.collapse(a,h,tint,response)
    if index>=4:
        import cast_bed
        with np.load(PREVIOUS/'floor.npz')as prior:
            sole=cast_bed.cast(a,h,tint,prior)
        response,bank=cast_bed.ridge(a,h)
        angle=OUT/'sand03/frames/0094.json'
        tests={}
        for name,src in [('v5',PREVIOUS),('sand03',OUT/'bed03')]:
            with np.load(src/'floor.npz')as prior:
                tests[name]=cast_bed.views(a,prior['z'],angle)
        tests['current']=cast_bed.views(a,h,angle)
        print('VERIFIED sightlines',sole,bank,tests,flush=True)
        dump(bed/'sightlines.json',dict(sole=sole,bank=bank,views=tests))
        assert tests['current']['camera']['obscured']<tests['v5']['camera']['obscured']
    finish=depth_metrics(a,h)
    assert finish['height_rms_um']<.6*start['height_rms_um'],(start,finish)
    np.savez(bed/'floor.npz',a=a,z=h,color=tint,delta=response)
    cloud=granular()
    if index>=3:cloud=relief.lobes(cloud)
    np.save(bed/'clumps.npy',cloud)
    sample=topo.Floor()
    p=np.load(HOME/'survey01/flag.npy')
    below=p[p[:,2]<.24]
    plane=sample.sample(*below[:,:2].T)-below[:,2]
    assert abs(float(plane.max())-base['z'])<1.e-10
    rec=dict(source=sha(Path(__file__)),substrate=base['terrain'],terrain=sha(bed/'floor.npz'),
             clumps=sha(bed/'clumps.npy'),grains=len(cloud),z=float(plane.max()),
             contact_vertex=below[plane.argmax()].tolist(),before=start,after=finish,
             diameter_mm=np.percentile(2e3*cloud[:,2],[1,50,90,99]).tolist(),
             pitch_m=float(a[len(a)//2+1]),sun=topo.sun().tolist(),pile_mm=1e3*float(response.max()))
    if index>=3:rec['relief']=sha(Path(relief.__file__))
    if index>=4:rec.update(cast=sha(Path(cast_bed.__file__)),sightlines=sha(bed/'sightlines.json'))
    dump(bed/'geometry.json',rec)
    print('VERIFIED terrain',rec,flush=True)
    eject06.generate()

if __name__=='__main__':generate(int(sys.argv[1]))
