"""同じ8本の靴型を、既存の3歩の向きと地面の勾配に沿わせる。"""
from pathlib import Path
import numpy as np
import shutil
import deposit,stamp07
from ground import read,dump,sha,topo,HOME,rows,feet
from compaction import contact

TRACKS=((.355,.077,-1.64),(.747,-.16,-1.755),(1.182,-.085,-1.64))

def local(x,y,step):
    cx,cy,angle=step
    c,s=np.cos(angle),np.sin(angle)
    return (x-cx)*c+(y-cy)*s,(y-cy)*c-(x-cx)*s

def die(u,v):
    c,s=stamp07.CS,stamp07.SN
    return .355+c*u-s*v,.077+s*u+c*v

def pressure(x,y):
    w=contact(x,y)
    for step in TRACKS[1:]:
        w=np.maximum(w,contact(*die(*local(x,y,step))))
    return w

def refined(a):
    # 旧格子点を全て保持。負側では視野外に同数を加え、中央の接触・粒子計算の添字を保つ。
    extra=[]
    for left,right in zip(a,a[1:]):
        if (.56<left<.925) or (.998<left<1.36):
            count=int(np.ceil((right-left)/.0035))
            extra.extend(np.linspace(left,right,count+1)[1:-1])
    outer=a[a< -35]
    pad=np.r_[outer[:-1]*.66666667+outer[1:]*.33333333,outer[:-1]*.33333333+outer[1:]*.66666667]
    assert len(pad)>=len(extra)
    return np.sort(np.r_[a,extra,pad[:len(extra)]]).astype('f')

def resample(stage,a):
    # 同じ対角線の三角形で元の地形と明度を測り直す。
    out=np.empty((len(a),len(a)),'f')
    for i in range(0,len(a),128):
        out[i:i+128]=stage.sample(a[None,:],a[i:i+128,None])
    return out

def spectrum(stage,step):
    cx,cy,angle=step
    c,s=np.cos(angle),np.sin(angle)
    u=np.linspace(-.012,.012,25)[:,None]
    v=np.arange(-.13,.130,.00025)
    h=stage.sample(cx+c*u-s*v,cy+s*u+c*v).mean(axis=0)
    h-=np.polyval(np.polyfit(v,h,1),v)
    energy=abs(np.fft.rfft(h*np.hanning(len(h)),65536))
    hz=np.fft.rfftfreq(65536,.00025)
    peak=np.argmax(energy*((hz>20)&(hz<53)))
    return round(float(1000/hz[peak]),3)

def build():
    deposit.choose(7)
    old=deposit.ground.DIR
    prior=topo.Floor()
    before=[spectrum(prior,s) for s in TRACKS]
    rec=read(old/'geometry.json')
    assert rec['terrain']==sha(old/'floor.npz')
    a=refined(prior.a)
    assert a[len(a)//2]==0 and np.all(np.diff(a)>0)
    z=resample(prior,a)
    prior.z,prior.albedo=prior.albedo,prior.z
    tint=resample(prior,a)
    prior.z,prior.albedo=prior.albedo,prior.z
    for step,datum,grade in zip(TRACKS[1:],(-.0036,-.013),(.030,-.082)):
        cx,cy,_=step
        ix=rows(a,cx-.179,cx+.179)
        iy=rows(a,cy-.12,cy+.12)
        u,v=local(a[None,ix].astype(float),a[iy,None].astype(float),step)
        mask,base,color,chips=stamp07.stamp(*die(u,v))
        # 同一の輪郭・ピッチを維持し、荷重面の傾きと沈み量だけを足元の起伏に合わせる。
        plane=base+datum+grade*v
        z[iy,ix]+=mask*(plane-z[iy,ix])
        tint[iy,ix]+=mask*(color-tint[iy,ix])
    original=np.searchsorted(a,prior.a)
    h=z[np.ix_(original,original)]-prior.z
    x,y=prior.a[None,:],prior.a[:,None]
    assert np.all(h[(x<.565)|(x>1.36)|(y<-.29)|(y>.036)]==0)
    check=topo.Floor.__new__(topo.Floor)
    check.a,check.z=a,z
    after=[spectrum(check,s) for s in TRACKS]
    print(len(a),before,after,flush=True)
    assert max(abs(t-34.) for t in after)<1.5
    deposit.choose(8)
    bed=deposit.ground.DIR
    bed.mkdir()
    np.savez(bed/'floor.npz',a=a,z=z,color=tint,delta=prior.delta)
    for name in ('clumps.npy','flexion.npz','flexion.json'):
        shutil.copyfile(old/name,bed/name)
        assert sha(old/name)==sha(bed/name)
    floor=topo.Floor()
    flag=np.load(HOME/'survey01/flag.npy')
    p=flag[flag[:,2]<.24]
    assert float(np.max(floor.sample(*p[:,:2].T)-p[:,2]))==rec['z']
    for cx,cy,_ in feet.values():
        yy,xx=np.mgrid[cy-.22:cy+.22:.001,cx-.22:cx+.22:.001]
        assert np.array_equal(prior.sample(xx,yy),floor.sample(xx,yy))
    report=read(old/'sightlines.json')
    report.update(tracks=TRACKS,bars_mm=stamp07.BARS,before_mm=before,after_mm=after,
                  changed=int(np.count_nonzero(h)),vertices_per_axis=len(a))
    dump(bed/'sightlines.json',report)
    rec.update(source=sha(Path(__file__)),die=sha(Path(stamp07.__file__)),substrate=rec['terrain'],
               terrain=sha(bed/'floor.npz'),sightlines=sha(bed/'sightlines.json'))
    dump(bed/'geometry.json',rec)

if __name__=='__main__':build()
