"""I09f。圧密面の型抜きと、竿の右裾から滑り落ちた小さな堆積扇。"""
import numpy as np
import deposit,compaction,cast_bed,sys
from pathlib import Path
from ground import rows,field,smooth,sha,topo,read,dump,HOME

def fragments(u,v):
    breaks=np.zeros(np.broadcast(u,v).shape)
    for i,(a,b) in enumerate([(-.047,-.087),(.044,-.048),(-.045,.001),(.052,.035),(-.039,.083),(.031,.111)]):
        p=(u-a)/(.009+.003*(i%3))
        q=(v-b-.18*(u-a))/.0065
        breaks+=np.clip(1.38-np.maximum(abs(p),abs(q)+.27*p),0,1)
    return breaks

def sole(a,z,tint):
    iy,ix=rows(a,-.055,.195),rows(a,.157,.536)
    x,y=a[None,ix],a[iy,None]
    mask=compaction.contact(x,y)
    x,y=x-.355,y-.077
    u=x*np.cos(-1.64)+y*np.sin(-1.64)
    v=y*np.cos(-1.64)-x*np.sin(-1.64)
    slip=field(174,x,y,.017)+.34*field(175,x,y,.005)
    phase=(v+.00178*slip+.046*abs(u))*271.
    old=smooth(np.cos(phase)/np.where(np.sin(phase)>0.,.968,.497)+.52)
    old*=np.clip(.98+.064*slip+.042*field(455,x,y,.0033),.84,1.)
    plane=deposit.pillow(z[iy,ix]+.00621*mask*old,4.6)
    # 片側を3.9mmの平斜面に、逆側に1.2mmの折れを作る。
    p=(v+.00064*slip+.051*abs(u)+np.pi/271.)%(2*np.pi/271.)-np.pi/271.
    trench=np.clip(np.minimum((p+.0071)/.0039,(.0056-p)/.0012),0,1)
    chips=fragments(u,v)*np.clip(.87+.38*field(6659,x,y,.0034),0,1.25)
    height=.00572*trench*(1.-.74*chips)+.00223*chips*(1.-trench)
    z[iy,ix]+=mask*(plane-height-z[iy,ix])
    tint[iy,ix]+=mask*(-.011-.325*trench+.073*chips+.008*slip-tint[iy,ix])
    return int((chips>.4).sum())

def ridge(a,src):
    v=a[rows(a,-.076,.076)].astype(float)
    x,y=v[None,:],v[:,None]
    r=np.hypot(x,y)
    # 太陽から遠い裾だけを押し広げ、肩を残して一続きの急斜面をばらす。
    along=.73*x-.683*y
    down=.683*x+.73*y
    rough=field(6661,x,y,.0047)
    edge=field(6662,x,y,.0022)
    slip=.0027*rough+.00083*edge
    receiver=np.zeros_like(src,dtype=float)
    for mid,width,length in [(.019,.012,.023),(.034,.013,.031),(.049,.009,.025),(.056,.008,.016)]:
        p=(along-mid-slip)/width
        q=(down+.005+.27*(along-mid))/length
        receiver=np.maximum(receiver,.017*np.clip(1.-np.hypot(p,q),0,1))
    scale=smooth((down+.019)/.019)*smooth((along-.004)/.016)
    d=src*(1.-.51*scale)+deposit.pillow(receiver,2.3)*scale
    d*=1.-smooth((r-.067)/.008)
    def volume(b):return float(1.e6*np.trapezoid(np.trapezoid(b,x=v),x=v))
    d=(d*(volume(src)/volume(d))).astype('f')
    j,i=np.unravel_index(d.argmax(),d.shape)
    info=dict(bulk_cc=volume(d),prior_cc=volume(src),crest_mm=[float(1.e3*t)for t in (v[i],v[j],d[j,i])])
    assert abs(info['bulk_cc']-info['prior_cc'])<1e-4 and np.all(d>=0)
    return d,info

def build():
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import nanokit
    pins=nanokit.enable()
    deposit.choose(6)
    old=deposit.OUT/'bed05'
    bed=deposit.ground.DIR
    rec=read(old/'geometry.json')
    assert sha(old/'floor.npz')==rec['terrain'] and sha(old/'clumps.npy')==rec['clumps']
    with np.load(old/'floor.npz')as prior:
        a,z,tint,source=(prior[k]for k in ('a','z','color','delta'))
    count=sole(a,z,tint)
    delta,bank=ridge(a,source)
    tests=cast_bed.views(a,z,deposit.OUT/'sand05/frames/0094.json')
    print(count,bank,tests,flush=True)
    assert tests['camera']['obscured']<.52 and 23.<bank['crest_mm'][2]<42.
    cloud=np.load(old/'clumps.npy')
    x,y=cloud[:,0]-.355,cloud[:,1]-.077
    u=x*np.cos(-1.64)+y*np.sin(-1.64)
    v=y*np.cos(-1.64)-x*np.sin(-1.64)
    chip=fragments(u,v)
    cloud[:,2]*=1.+7.1*chip
    bed.mkdir()
    np.savez(bed/'floor.npz',a=a,z=z,color=tint,delta=delta)
    np.save(bed/'clumps.npy',cloud)
    sample=topo.Floor()
    p=np.load(HOME/'survey01/flag.npy')
    below=p[p[:,2]<.24]
    gap=sample.sample(*below[:,:2].T)-below[:,2]
    assert float(gap.max())==rec['z']
    dump(bed/'sightlines.json',dict(bank=bank,views=tests,chip_sites=count,chip_grains=int((chip>.4).sum()),craft=pins['craft.py']))
    rec.update(source=sha(Path(__file__)),substrate=rec['terrain'],terrain=sha(bed/'floor.npz'),
               clumps=sha(bed/'clumps.npy'),sightlines=sha(bed/'sightlines.json'),pile_mm=float(delta.max()*1000),
               diameter_mm=np.percentile(2e3*cloud[:,2],[1,50,90,99]).tolist(),after=deposit.depth_metrics(a,z))
    dump(bed/'geometry.json',rec)

if __name__=='__main__':build()
