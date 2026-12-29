"""天空の同一点を再投影。輝点そのものと7px窓の総光量を分け、山の替わりを検査。"""
from detail07 import *
def stars(a,b,ta,tb,rect):
    h,w=a.shape
    l,t,r,z=np.rint(np.array(rect)*[w,h,w,h]/[1280,720,1280,720]).astype(int)
    crop=a[t:z,l:r]
    # 地平・船体の縁を候補にしない。局所背景より明るい極大の面積を見る。
    points=np.ones_like(crop,bool)
    for i,j in [(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]:
        points&=crop>np.roll(crop,(i,j),(0,1))
    points&=(crop>=8)&(crop<180)
    rows,cols=np.where(points)
    x=cols+l;y0=rows+t
    good=(x>=6)&(y0>=6)&(x<w-7)&(y0<h-7)
    x,y0=x[good],y0[good]
    if not len(x):return dict(n=0)
    xy=np.c_[x+.5,y0+.5]
    ray=np.c_[(x+.5-w*.5)*36/w,(h*.5-y0-.5)*36/w,np.full(len(x),-ta['lens_mm'])]
    p=ray@np.array(ta['camera_world'])[:3,:3].T@np.array(tb['camera_world'])[:3,:3]
    nxt=p[:,:2]/(-p[:,2:])*tb['lens_mm']*w/36*[1,-1]+[w*.5,h*.5]
    ok=(nxt[:,0]>=7)&(nxt[:,1]>=7)&(nxt[:,0]<w-7)&(nxt[:,1]<h-7)
    if not ok.any():return dict(n=0)
    xy,nxt=xy[ok],nxt[ok]
    def psf(img,c):
        u,v=c.astype(int).T
        j,i=np.mgrid[-4:5,-4:5];ring=(np.maximum(abs(i),abs(j))>=4)
        spots=img[v[:,None,None]+j,u[:,None,None]+i]
        base=np.median(spots[:,ring],axis=1)
        core=spots[:,~ring]
        peak=core.max(1)
        excess=np.maximum(0.,core-base[:,None]-1.)
        pts=np.c_[v,u]
        return base,peak,excess.sum(1),np.std(spots[:,ring],axis=1)
    base,peak,flux,sd=psf(a,xy)
    base2,peak2,flux2,sd2=psf(b,nxt)
    good=(base<30)&(base2<30)&(sd<5)&(sd2<5)&(peak-base>9)&(abs(base-base2)<4)
    if not good.any():return dict(n=0)
    n=np.flatnonzero(good)
    idx=n[np.argmax(abs(peak2[n]-peak[n]))]
    def quant(x):return np.percentile(abs(x[good]),[50,95,100]).tolist()
    return dict(n=len(n),peak_abs=quant(peak2-peak),background_abs=quant(base2-base),aperture_abs=quant((flux2-flux)/49),
          max_pixel=dict(xy=xy[idx].tolist(),target=nxt[idx].tolist(),peak=[peak[idx],peak2[idx]],sum=[flux[idx],flux2[idx]]))
def run(folder,group='main'):
    trace={r['frame']:r for r in read(MOTION/'trace.json')['samples']}
    data=[]
    for start,end,roi in [(0,17,(36,5,488,76)),(188,194,(873,6,1257,75)),(197,206,(941,6,1263,61)),
       (248,254,(782,8,1254,98)),(280,302,(46,12,1152,108)),(307,328,(49,25,874,168)),
       (350,352,(28,11,687,239)),(429,461,(41,24,305,448)),(494,533,(62,25,245,441))]:
        keys=[f for f in range(start,end+1)if (folder/group/f'{f-(group=="decoded"):04}.png').exists()]
        for s,t in zip(keys,keys[1:]):
            if t!=s+1:continue
            a,b=[y(get(folder,f,group))for f in [s,t]]
            rec=stars(a,b,trace[s],trace[t],roi)
            data.append(dict(a=s,b=t,roi=roi,**rec))
    dump(folder/f'qa/stars_{group}.json',data)
    print('sky',len(data),sum(p['n']for p in data),max((p['aperture_abs'][1],p['a'])for p in data if p['n']>5))
if __name__=='__main__':run(CACHE/sys.argv[1],sys.argv[2]if len(sys.argv)>2 else 'main')

