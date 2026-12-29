"""水平面で押し型を伸ばさず、地面に接する直交座標から実寸の靴底を投影する。"""
import trail09 as left
from trail09 import deposit,right,stamp07,read,dump,sha,topo,feet,HOME,LEFT,SHARP,rows,smooth,field,np,Path,shutil


def basis(step,grade,side):
    # 靴の長軸を元の進行方位のまま斜面に沿わせ、その直交方向を短軸にする。
    c,s=np.cos(step[2]),np.sin(step[2])
    direction=np.array([-s*side,c*side,grade[1]])
    across=np.array([c,s,grade[0]])
    direction/=np.linalg.norm(direction)
    across-=direction*(direction@across)
    across/=np.linalg.norm(across)
    pair=np.stack([across,direction])
    assert np.max(np.abs(pair@pair.T-np.eye(2)))<1.e-12
    return pair


def coordinates(x,y,step,pair):
    transform=np.linalg.inv(np.array(pair)[:,:2])
    x,y=x-step[0],y-step[1]
    return x*transform[0,0]+y*transform[1,0],x*transform[0,1]+y*transform[1,1]


def pressure(x,y):
    result=np.zeros_like(x)
    for row in read(deposit.ground.DIR/'sightlines.json')['tangent'][:3+SHARP]:
        cx,cy,_=row['step']
        mask=(abs(x-cx)<.21)&(abs(y-cy)<.21)
        if mask.any():
            u,v=coordinates(x[mask],y[mask],row['step'],row['basis'])
            result[mask]=right.contact(*right.die(u,v))
    return result


def apply(a,z,tint,index,step):
    cx,cy,angle=step
    ix,iy=rows(a,cx-.34,cx+.34),rows(a,cy-.34,cy+.34)
    x,y=a[None,ix].astype(float),a[iy,None].astype(float)
    p,q=right.local(x,y,step)
    side=1 if index<0 else -1
    q*=side
    floor=z[iy,ix]
    tone=tint[iy,ix]
    r=((abs(p)/(.074+.006*np.tanh(22*q)))**3.1+(abs(q)/.153)**3.1)**(1/3.1)
    features=np.stack((np.ones_like(p),p,q),axis=-1)
    if index<0:
        # 右の3歩は既知の沈みと傾きを再使用。靴の形からは元の傾きを引く。
        datum,grade=[(-.0088,.014),(-.0124,.044),(-.0218,-.068)][index+3]
        coeff=np.array([datum,-.017,grade])
    else:
        sample=(r<1.29)&(r>.68)
        if sample.sum()<6:sample=r<2.
        coeff=np.linalg.lstsq(features[sample],floor[sample],rcond=None)[0]
    pair=basis(step,coeff[1:],side)
    u,v=coordinates(x,y,step,pair)
    metric=((abs(u)/(.074+.006*np.tanh(22*v)))**3.1+(abs(v)/.153)**3.1)**(1/3.1)
    plane=features@coeff
    wear=field(12311+index,x,y,.017)
    chip=field(12478+index,x,y,.005)
    rim=metric+.043*wear+.023*chip
    if index<SHARP:
        if index>=0:
            if index>=2:
                plane+=min(0.,float(np.percentile((floor-plane)[metric<.94],8)))
            else:
                restore=1.-smooth((r-1.18)/.56)
                floor+=restore*(plane-floor)
                tone+=restore*(.028*wear-tone)
            lip=np.exp(-((rim-1.04)/.138)**2)*np.clip(.70+.36*wear+.21*chip,.22,1.12)
            depth=1.-smooth((rim-.785)/.218)
            floor+=.0053*lip-.0092*depth
            tone+=.134*lip-.236*depth
            plane-=.0104
        _,height,shade,chips=stamp07.stamp(*right.die(u,v))
        height-=(-.0088+.014*v-.017*u)
        weight=1.-smooth((metric-.837)/.117)
        if index>=0:
            height+=.00143*chips*wear
            shade-=.107
        floor+=weight*(plane+height-floor)
        tone+=weight*(shade-tone)
    else:
        loss=np.clip(.84+.17*wear+.1*chip,.45,1.04)
        compressed=loss*(1.-smooth((rim-.655)/.361))
        fringe=np.exp(-((rim-1.06)/.171)**2)
        floor+=.0048*loss*fringe-.0125*compressed
        tone+=.146*fringe-.384*compressed
    return dict(step=step,basis=pair.tolist(),gradient=coeff[1:].tolist())


def audit(stage,records):
    ref=deposit.OUT/'sand09/frames/0183.json'
    camera=read(ref)['camera']
    m=np.array(camera['projection'])@np.linalg.inv(camera['camera_world'])
    for k,row in enumerate(records[:3+SHARP]):
        pair=np.array(row['basis'])
        centre=np.array(row['step'][:2])
        uv=np.array([v[0]for v in stamp07.BARS])*.001
        x,y=(centre+uv[:,None]*pair[1,:2]).T
        xyz=np.c_[x,y,stage.sample(x,y)]
        spacing=1000*np.linalg.norm(np.diff(xyz,axis=0),axis=1)
        q=np.c_[xyz,np.ones(8)/14.5]@m.T
        pix=q[:,:2]/q[:,3,None]*[640,-360]+[640,360]
        u=np.linspace(-.012,.012,25)[:,None,None]
        v=np.arange(-.13,.13,.00025)[None,:,None]
        coords=centre+u*pair[0,:2]+v*pair[1,:2]
        h=stage.sample(*np.moveaxis(coords,2,0)).mean(0)
        h-=np.polyval(np.polyfit(v.ravel(),h,1),v.ravel())
        freq=np.fft.rfftfreq(65536,.00025)
        amp=abs(np.fft.rfft(h*np.hanning(len(h)),65536))
        peak=1000/freq[np.argmax(amp*((freq>20)&(freq<53)))]
        row.update(centres_m=xyz.tolist(),centres_px=pix.tolist(),spacing_mm=spacing.tolist(),
                   span_mm=float(np.linalg.norm(xyz[-1]-xyz[0])*1000),pitch_mm=float(peak))
        print(k,round(peak,3),np.round(spacing,3),row['span_mm'],flush=True)


def build():
    deposit.choose(8)
    base=topo.Floor()
    a=left.axis(base.a)
    left.substrate(base)
    z=right.resample(base,a)
    base.z=base.albedo
    tint=right.resample(base,a)
    records=[apply(a,z,tint,k,step)for k,step in enumerate((*right.TRACKS,*LEFT),-3)]
    deposit.choose(9)
    old=deposit.ground.DIR
    prior=topo.Floor()
    assert np.array_equal(a,prior.a)
    # 非接触域の旧堆積扇の端で丸め差を生まないよう支持部は旧格子で固定する。
    narrow=(a>=-.45)&(a<=.4)
    protected=(a>=-.90)&(a<=.15)
    region=np.ix_(narrow,protected)
    z[region]=prior.z[region]
    tint[region]=prior.albedo[region]
    check=topo.Floor.__new__(topo.Floor)
    check.a,check.z=a,z
    audit(check,records)
    assert all(max(abs(np.array(r['spacing_mm'])-34))<.35 and abs(r['pitch_mm']-34)<.25 for r in records[:9])
    rec=read(old/'geometry.json')
    assert sha(old/'floor.npz')==rec['terrain']
    for cx,cy,_ in feet.values():
        yy,xx=np.mgrid[cy-.22:cy+.22:.001,cx-.22:cx+.22:.001]
        assert np.array_equal(prior.sample(xx,yy),check.sample(xx,yy))
    flag=np.load(HOME/'survey01/flag.npy')
    p=flag[flag[:,2]<.24]
    assert float(np.max(check.sample(*p[:,:2].T)-p[:,2]))==rec['z']
    deposit.choose(10)
    bed=deposit.ground.DIR
    bed.mkdir()
    np.savez(bed/'floor.npz',a=a,z=z,color=tint,delta=prior.delta)
    for name in ('clumps.npy','flexion.npz','flexion.json'):
        shutil.copyfile(old/name,bed/name)
        assert sha(old/name)==sha(bed/name)
    report=read(old/'sightlines.json')
    dump(bed/'sightlines.json',dict(bank=report['bank'],tangent=records,bars_mm=stamp07.BARS))
    rec.update(source=sha(Path(__file__)),substrate=rec['terrain'],terrain=sha(bed/'floor.npz'),
               sightlines=sha(bed/'sightlines.json'))
    dump(bed/'geometry.json',rec)
    dump(bed/'audit10.json',dict(terrain=rec['terrain'],right=records[:3],left=records[3:9]))

if __name__=='__main__':build()
