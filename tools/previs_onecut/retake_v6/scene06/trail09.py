"""左の24歩も、旗の右へ回る3歩と同じ靴型で押す。"""
from pathlib import Path
import shutil
import numpy as np
import tracks08 as right
from tracks08 import deposit,read,dump,sha,topo,HOME,feet,stamp07,rows
from ground import smooth,field
import highlands


def route(i):
    # highlands.trail の中心と角度。v は右経路と正負が逆。
    sign=1.-2*(i%2)
    y=.597+.53*i
    x=-.681-.316*y-.843*np.sin(y*.332)+.181*sign+.048*np.cos(i*.48)
    return x,y,.31+.268*np.cos(y*.332)+sign*.112

LEFT=tuple(route(i)for i in range(24))
SHARP=6


def pressure(x,y):
    w=right.pressure(x,y)
    for step in LEFT[:SHARP]:
        cx,cy,_=step
        mask=(abs(x-cx)<.21)&(abs(y-cy)<.21)
        if mask.any():
            u,v=right.local(x[mask],y[mask],step)
            w[mask]=right.contact(*right.die(u,-v))
    return w


def axis(a):
    # 対角線を保つ既存の補間を使い、支持脚と既存の3歩の範囲を細分から除く。
    spans=[(-.998,-.785,.0042),(-1.67,-1.236,.0043),(-2.294,-1.868,.0057),
           (-2.867,-2.46,.0064),(.409,.554,.0038),(.927,.994,.0043),
           (1.432,1.872,.005),(1.973,2.39,.0058),(2.494,2.923,.0064),(3.01,3.44,.0068)]
    minus,plus=[],[]
    for x,y in zip(a,a[1:]):
        for lo,hi,pitch in spans:
            if lo<x<hi:
                n=int(np.ceil((y-x)/pitch))
                (minus if x<0 else plus).extend(np.linspace(x,y,n+1)[1:-1])
    diff=len(plus)-len(minus)
    pool=a[a<-45.] if diff>0 else a[a>45.]
    pad=(pool[:-1]+pool[1:])*.5
    assert len(pad)>=abs(diff)
    out=np.sort(np.r_[a,minus,plus,pad[:abs(diff)]]).astype('f')
    assert out[len(out)//2]==0 and np.all(np.diff(out)>0)
    return out


def substrate(old):
    # 初代の格子で旧384mmの跡を取り出し、bed08と同じ順序で内挿して差し引く。
    # 手前2歩に残る後加工の差は、下の再成形時に周囲の土へなじませる。
    native=topo.grid()
    h=np.zeros((len(native),len(native)),'f')
    shade=highlands.trail(native,h,np.zeros_like(h))
    temp=topo.Floor.__new__(topo.Floor)
    temp.a=native
    temp.z=h
    old.z-=right.resample(temp,old.a)
    temp.z=shade
    old.albedo-=right.resample(temp,old.a)


def impress(a,z,tint,i,step):
    cx,cy,_=step
    ix,iy=rows(a,cx-.34,cx+.34),rows(a,cy-.34,cy+.34)
    x,y=a[None,ix].astype(float),a[iy,None].astype(float)
    u,v=right.local(x,y,step)
    v=-v
    floor=z[iy,ix]
    tone=tint[iy,ix]
    wear=field(12311+i,x,y,.017)
    chip=field(12478+i,x,y,.005)
    r=((abs(u)/(.074+.006*np.tanh(22*v)))**3.1+(abs(v)/.153)**3.1)**(1/3.1)
    rim=r+.043*wear+.023*chip
    if i<SHARP:
        # 近い足では半径約20cmの範囲から元の斜面を推定。窪みの中では平らな面を残す。
        sample=(r<1.29)&(r>.68)
        features=np.stack((np.ones_like(u),u,v),axis=-1)
        coeff=np.linalg.lstsq(features[sample],floor[sample],rcond=None)[0]
        plane=features@coeff
        if i>=2:
            # 凸凹の脇で型紙の先端が元の斜面より高くならないように沈み代を決める。
            plane+=min(0.,float(np.percentile((floor-plane)[r<.97],4)))
        if i<2:
            restore=1.-smooth((r-1.18)/.56)
            floor+=restore*(plane-floor)
            tone+=restore*(.028*wear-tone)
        weight,height,shade,chips=stamp07.stamp(*right.die(u,v))
        broken=np.clip(.70+.36*wear+.21*chip,.22,1.12)
        lip=np.exp(-((rim-1.04)/.138)**2)*broken
        depth=1.-smooth((rim-.785)/.218)
        floor+=.0053*lip-.0092*depth
        # 踏み溝の位置を維持し、型が抜けた端の崩れ方だけ変える。
        pressed=plane+height-.0016+.00143*chips*wear
        floor+=weight*(pressed-floor)
        tone+=.134*lip-.236*depth
        tone+=weight*(shade-.107-tone)
    else:
        # 遠方では一つの格子が複数の溝をまたぐ。折り返しを生じる周期成分は残さない。
        loss=np.clip(.84+.17*wear+.1*chip,.45,1.04)
        compressed=loss*(1.-smooth((rim-.655)/.361))
        fringe=np.exp(-((rim-1.06)/.171)**2)
        floor+=.0048*loss*fringe-.0125*compressed
        tone+=.146*fringe-.384*compressed


def measure(old,current):
    result=[]
    for i,step in enumerate(LEFT[:SHARP]):
        cx,cy,t=step
        v=np.arange(-.145,.145,.00025)[None,:]
        u=np.linspace(-.012,.012,25)[:,None]
        x=cx+u*np.cos(t)+v*np.sin(t)
        y=cy+u*np.sin(t)-v*np.cos(t)
        z=current.sample(x,y).mean(0)*1000
        depths=[]
        for mid,*_ in stamp07.BARS:
            d=abs(v.ravel()*1000-mid)
            depths.append(float(z[(d>13)&(d<16)].mean()-z[d<4].mean()))
        old_pitch=right.spectrum(old,step)
        new_pitch=right.spectrum(current,step)
        result.append(dict(step=i,previous_mm=old_pitch,pitch_mm=new_pitch,depth_mm=depths))
        print(i,old_pitch,new_pitch,np.round(depths,2),flush=True)
    return result


def build():
    deposit.choose(8)
    old=deposit.ground.DIR
    rec=read(old/'geometry.json')
    assert sha(old/'floor.npz')==rec['terrain']
    stage=topo.Floor()
    a=axis(stage.a)
    print('grid',len(a),flush=True)
    substrate(stage)
    z=right.resample(stage,a)
    stage.z=stage.albedo
    tint=right.resample(stage,a)
    for i,step in enumerate(LEFT):impress(a,z,tint,i,step)
    prior=topo.Floor()
    # 古い堆積扇の裾の微小値も支持脚へ持ち込まない。
    keep=np.searchsorted(a,prior.a)
    protected=(prior.a>=-.56)&(prior.a<=.45)
    narrow=(prior.a>=-.45)&(prior.a<=.4)
    z[np.ix_(keep[narrow],keep[protected])]=prior.z[np.ix_(narrow,protected)]
    tint[np.ix_(keep[narrow],keep[protected])]=prior.albedo[np.ix_(narrow,protected)]
    check=topo.Floor.__new__(topo.Floor)
    check.a,check.z=a,z
    readings=measure(prior,check)
    assert all(abs(row['pitch_mm']-34.)<.7 for row in readings)
    h=z[np.ix_(np.searchsorted(a,prior.a),np.searchsorted(a,prior.a))]-prior.z
    x,y=prior.a[None,:],prior.a[:,None]
    assert np.all(h[(x>-.48)|(x< -4.5)|(y<.26)|(y>13.12)]==0)
    for cx,cy,_ in feet.values():
        yy,xx=np.mgrid[cy-.22:cy+.22:.001,cx-.22:cx+.22:.001]
        assert np.array_equal(prior.sample(xx,yy),check.sample(xx,yy))
    flag=np.load(HOME/'survey01/flag.npy')
    p=flag[flag[:,2]<.24]
    assert float(np.max(check.sample(*p[:,:2].T)-p[:,2]))==rec['z']
    assert np.all(np.isfinite(z)) and np.all(np.isfinite(tint))
    deposit.choose(9)
    bed=deposit.ground.DIR
    bed.mkdir()
    np.savez(bed/'floor.npz',a=a,z=z,color=tint,delta=prior.delta)
    for name in ('clumps.npy','flexion.npz','flexion.json'):
        shutil.copyfile(old/name,bed/name)
        assert sha(old/name)==sha(bed/name)
    report=read(old/'sightlines.json')
    report.update(left=LEFT,measure=readings,changed_left=int(np.count_nonzero(h)),vertices_per_axis=len(a))
    dump(bed/'sightlines.json',report)
    rec.update(source=sha(Path(__file__)),substrate=rec['terrain'],terrain=sha(bed/'floor.npz'),
               sightlines=sha(bed/'sightlines.json'))
    dump(bed/'geometry.json',rec)

if __name__=='__main__':build()
