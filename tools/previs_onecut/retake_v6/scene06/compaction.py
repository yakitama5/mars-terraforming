"""乾いた荷重面、連続する堆積稜線。I09e 以降の独立原板。"""
import sys
from pathlib import Path
import numpy as np
import deposit
from ground import rows,smooth,field,read,dump,sha,topo,HOME,eject06

def contact(x,y):
    x,y=x-.355,y-.077
    u=x*np.cos(-1.64)+y*np.sin(-1.64)
    v=y*np.cos(-1.64)-x*np.sin(-1.64)
    outline=((abs(u)/(.074+.006*np.tanh(22*v)))**3.1+(abs(v)/.153)**3.1)**(1/3.1)
    return 1.-smooth((outline-.716)/.205)

def sole(a,z,tone):
    iy,ix=rows(a,-.055,.195),rows(a,.157,.536)
    x,y=a[None,ix],a[iy,None]
    weight=contact(x,y)
    x,y=x-.355,y-.077
    u=x*np.cos(-1.64)+y*np.sin(-1.64)
    v=y*np.cos(-1.64)-x*np.sin(-1.64)
    slip=field(174,x,y,.017)+.34*field(175,x,y,.005)
    ribs=np.cos((v+.00178*slip+.046*abs(u))*271.)
    # 平らな接地部を復元し、日向側に幅のある斜面を残す。前稿の縁には入らない。
    old=smooth((ribs+.26)/.485)
    chips=field(455,x,y,.0033)
    old*=np.clip(.93+.122*slip+.23*chips+.14*np.sin(115.*v+.45),.51,1.)
    base=z[iy,ix]+.00541*old
    plane=deposit.pillow(base,5.6)
    flank=np.where(np.sin((v+.00178*slip+.046*abs(u))*271.)>0.,.968,.497)
    groove=smooth(ribs/flank+.52)*np.clip(.98+.064*slip+.042*chips,.84,1.)
    z[iy,ix]+=weight*(plane+.11*(base-plane)-.00621*groove-z[iy,ix])
    tone[iy,ix]+=weight*(-.037-.202*groove+.009*slip-tone[iy,ix])

def wedge(a,source):
    # 微小な押し出しを連続する線分上へ配り、各点から左右異なる斜率で流す。
    v=a[rows(a,-.076,.076)].astype(float)
    x,y=v[None,:],v[:,None]
    s=.73*x-.683*y
    h=.683*x+.73*y
    r=np.hypot(x,y)
    drift=field(5601,x,y,.0087)
    grit=field(5602,x,y,.00253)
    ridge=np.zeros_like(s)
    for d in np.linspace(.009,.059,107):
        offset=h+.009*np.sin(46*d)-.0019*drift-.00048*grit
        height=.011+.016*np.exp(-((d-.043)/.018)**2)
        fall=np.hypot((s-d)*1.09,offset*np.where(offset>0.,1.42,.86))
        ridge=np.maximum(ridge,height-fall)
    # 稜線の折れをならし、肩から裾へ同じ断面で押し出す。
    bank=deposit.pillow(ridge,3.5)*(.985+.054*drift+.022*grit)
    bank+=.0049*np.exp(-((x+.017+.3*y)/.017)**2-((y+.013)/.024)**2)
    bank*=smooth((r-.007)/.008)*(1.-smooth((r-.058)/.017))
    def bulk(d):return float(1e6*np.trapezoid(np.trapezoid(d,x=v),x=v))
    bank=(bank*(bulk(source)/bulk(bank))).astype('f')
    j,i=np.unravel_index(bank.argmax(),bank.shape)
    crest=[float(1e3*t) for t in (v[i],v[j],bank[j,i])]
    idx=np.linspace(.016,.048,41)
    span=bank[np.searchsorted(v,-.683*idx-.73*.008),np.searchsorted(v,.73*idx-.683*.008)]
    info=dict(bulk_cc=bulk(bank),prior_cc=bulk(source),crest_mm=crest,min_shoulder_mm=1000*float(span.min()))
    print(info,flush=True)
    return bank,info

def build():
    import cast_bed
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import nanokit
    pins=nanokit.enable()
    deposit.choose(5)
    old=deposit.OUT/'bed04'
    bed=deposit.ground.DIR
    rec=read(old/'geometry.json')
    assert sha(old/'floor.npz')==rec['terrain'] and sha(old/'clumps.npy')==rec['clumps']
    with np.load(old/'floor.npz')as prior:
        a,z,tint,source=(prior[k] for k in ('a','z','color','delta'))
    sole(a,z,tint)
    delta,bank=wedge(a,source)
    assert abs(bank['bulk_cc']-bank['prior_cc'])<1.e-4 and bank['crest_mm'][1]<-28 and bank['min_shoulder_mm']>5
    tests=cast_bed.views(a,z,deposit.OUT/'sand04/frames/0094.json')
    print(tests,flush=True)
    assert tests['camera']['obscured']<.55
    cloud=np.load(old/'clumps.npy')
    w=contact(*cloud[:,:2].T)
    # 全域で乱数列を維持し、締まった面の粒だけを押し砕く。
    cloud[:,2]*=1.-.918*w
    bed.mkdir()
    np.savez(bed/'floor.npz',a=a,z=z,color=tint,delta=delta)
    np.save(bed/'clumps.npy',cloud)
    sample=topo.Floor()
    p=np.load(HOME/'survey01/flag.npy')
    below=p[p[:,2]<.24]
    gap=sample.sample(*below[:,:2].T)-below[:,2]
    assert float(gap.max())==rec['z']
    dump(bed/'sightlines.json',dict(bank=bank,views=tests,compressed=int((w>.95).sum()),craft=pins['craft.py']))
    rec.update(source=sha(Path(__file__)),substrate=rec['terrain'],terrain=sha(bed/'floor.npz'),
               clumps=sha(bed/'clumps.npy'),sightlines=sha(bed/'sightlines.json'),pile_mm=float(delta.max()*1000),
               diameter_mm=np.percentile(2e3*cloud[:,2],[1,50,90,99]).tolist(),after=deposit.depth_metrics(a,z))
    dump(bed/'geometry.json',rec)
    eject06.generate()

if __name__=='__main__':build()
