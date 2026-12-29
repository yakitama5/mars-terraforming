"""独立した台形の靴型と、視点から見た天端・底・奥壁の幅。"""
import numpy as np
import sys,shutil
from pathlib import Path
import deposit,cast_bed
from ground import rows,field,smooth,sha,topo,read,dump,HOME

# 中央位置、底幅、手前と奥の面取り、深さ、折れ線の傾き。長さはmm。
BARS=[(-119,13,3.,4.,3.4,.08),(-85,16,2.,4.,3.5,.055),(-51,15,2.,5.,3.2,.026),
      (-17,17,2.,3.5,3.1,.025),(17,16,2.4,4.,3.,-.021),(51,17,2.,3.7,2.9,-.03),
      (85,16,2.5,4.,2.8,-.037),(119,14,3.,5.,2.8,-.078)]
CS,SN=np.cos(-1.64),np.sin(-1.64)

def stamp(x,y):
    u=1000.*((x-.355)*CS+(y-.077)*SN)
    v=1000.*((y-.077)*CS-(x-.355)*SN)
    outline=((abs(u)/(74+6*np.tanh(.022*v)))**3.1+(abs(v)/153)**3.1)**(1/3.1)
    # 外周だけに元の崩れを残す。十分に内側にある踏面には旧地形を一切混ぜない。
    mask=1.-smooth((outline-.747)/.183)
    # 角から崩れた砂を離れた6か所に置く。長手中央を横断させない。
    grit=field(7209,x,y,.0031)
    lump=field(7210,x,y,.0071)
    chips=np.zeros_like(u)
    for a,b,l,w in [(-42,-82,21,10),(43,-45,19,6),(-43,-21,12,7),(36,10,18,8),
                    (-39,58,21,8),(48,84,17,9),(-28,108,14,7)]:
        p=(u-a)/l
        q=(v-b-.17*(u-a))/w
        chips=np.maximum(chips,np.clip(1.28-np.hypot(p,q)+.18*grit+.23*lump,0.,1.))
    plane=-8.8+.014*v-.017*u
    height=plane.copy()
    tint=np.full_like(plane,.016)
    for centre,width,front,rear,depth,tilt in BARS:
        offset=v-centre-tilt*u
        slope=np.clip(np.minimum((offset+width*.5+front)/front,
                                  (width*.5+rear-offset)/rear),0.,1.)
        height-=depth*slope
        # 底で擦れた層と、奥壁で新しく崩れた明るい粉。
        tint-=.363*slope
        tint+=.115*np.where(offset>0.,4.*slope*(1.-slope),0.)
    height+=chips*(plane-height+.81+.44*grit+.32*lump)
    tint+=chips*(-.063+.052*grit-tint)
    return mask,height*.001,tint,chips

def projection():
    cam=read(deposit.OUT/'sand06/frames/0094.json')['camera']
    m=np.array(cam['projection'])@np.linalg.inv(cam['camera_world'])
    def at(u,v,d):
        h=-8.8+.014*v-.017*u-d
        q=m@[.355+.001*(CS*u-SN*v),.077+.001*(SN*u+CS*v),.001*h,1/14.5]
        return q[:2]/q[3]*[640,-360]+[640,360]
    result=[]
    for bar,nxt in zip(BARS,BARS[1:]):
        c,w,f,b,d,t=bar
        for u in (-17.,0.,17.):
            v=c+t*u
            along=at(u+1,v+t,0)-at(u,v,0)
            n=np.array([along[1],-along[0]])/np.linalg.norm(along)
            edge=at(u,v-w*.5-f,0)
            bottom=at(u,v+w*.5,d)
            lip=at(u,v+w*.5+b,0)
            end=at(u,nxt[0]+nxt[5]*u-nxt[1]*.5-nxt[2],0)
            result.append(dict(v=c,u=u,floor_px=float(n@(bottom-edge)),
                               wall_px=float(n@(lip-bottom)),top_px=float(n@(end-lip))))
    return result

def build():
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import nanokit
    pins=nanokit.enable()
    deposit.choose(7)
    old=deposit.OUT/'bed06'
    bed=deposit.ground.DIR
    rec=read(old/'geometry.json')
    assert sha(old/'floor.npz')==rec['terrain'] and sha(old/'clumps.npy')==rec['clumps']
    with np.load(old/'floor.npz')as prior:
        a,z,tint,delta=(prior[k] for k in ('a','z','color','delta'))
    iy,ix=rows(a,-.055,.195),rows(a,.157,.536)
    x,y=a[None,ix].astype(float),a[iy,None].astype(float)
    mask,h,shade,chips=stamp(x,y)
    z[iy,ix]=mask*h+(1.-mask)*z[iy,ix]
    tint[iy,ix]=mask*shade+(1.-mask)*tint[iy,ix]
    strict=(mask==1.)&(chips==0.)
    peak=float(np.max(abs(z[iy,ix][strict]-h[strict]))*1e3)
    assert peak<1.e-5
    sight=cast_bed.views(a,z,deposit.OUT/'sand06/frames/0094.json')
    bars=projection()
    widths=np.array([[r[k] for k in ('floor_px','wall_px','top_px')] for r in bars if abs(r['v'])<70])
    print(sight,widths.min(0),widths.max(0),peak,flush=True)
    assert sight['camera']['obscured']<.45 and widths.min()>3.
    bed.mkdir()
    np.savez(bed/'floor.npz',a=a,z=z,color=tint,delta=delta)
    for name in ('clumps.npy','flexion.json','flexion.npz'):
        shutil.copyfile(old/name,bed/name)
        assert sha(old/name)==sha(bed/name)
    sample=topo.Floor()
    p=np.load(HOME/'survey01/flag.npy')
    below=p[p[:,2]<.24]
    gap=sample.sample(*below[:,:2].T)-below[:,2]
    assert float(gap.max())==rec['z']
    dump(bed/'sightlines.json',dict(bank=read(old/'sightlines.json')['bank'],views=sight,
         bars=bars,plane_samples=int(strict.sum()),stamp_error_mm=peak,craft=pins['craft.py']))
    rec.update(source=sha(Path(__file__)),substrate=rec['terrain'],terrain=sha(bed/'floor.npz'),
               sightlines=sha(bed/'sightlines.json'))
    dump(bed/'geometry.json',rec)

if __name__=='__main__':build()
