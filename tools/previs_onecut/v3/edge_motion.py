"""接続の前後で、画面内の動きと明暗の偏りを補助計測する。単位は320×180上のpx。"""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view


def match(target,source,x,y,r=6,window=14):
    # 露出の緩やかな変動に耐えるようにパッチの平均値を引いてから正規化する。
    stamp=source[y-r:y+r+1,x-r:x+r+1].astype('f')
    sides=window+r
    tile=target[y-sides:y+sides+1,x-sides:x+sides+1].astype('f')
    if min(tile.shape)<2*sides+1 or stamp.std()<2.2:
        return
    patches=sliding_window_view(tile,stamp.shape)
    zero=patches-patches.mean(axis=(-2,-1),keepdims=True)
    stamp-=stamp.mean()
    den=np.sqrt(np.einsum('ijab,ijab->ij',zero,zero)*(stamp*stamp).sum())
    similarity=np.einsum('ijab,ab->ij',zero,stamp)/np.maximum(den,.0001)
    iy,ix=np.unravel_index(np.argmax(similarity),similarity.shape)
    peak=float(similarity[iy,ix])
    if peak<.7 or min(iy,ix)<=0 or max(iy,ix)>=2*window:
        return
    def offset(a,b,c):
        return float(.5*(c-a)/max(.00001,2*b-a-c))
    dx=offset(*similarity[iy,ix-1:ix+2])
    dy=offset(*similarity[iy-1:iy+2,ix])
    similarity[max(0,iy-2):iy+3,max(0,ix-2):ix+3]=-1
    if peak-float(similarity.max())<.018:
        return
    return [float(ix-window+dx),float(iy-window+dy),peak]


def field(a,b):
    samples=[]
    for y in range(31,160,29):
        for x in range(32,295,32):
            v=match(b,a,x,y)
            if v is None:
                continue
            reverse=match(a,b,x+round(v[0]),y+round(v[1]))
            if reverse is not None and np.linalg.norm(np.add(v[:2],reverse[:2]))<=1.25:
                samples.append([x,y,*v])
    if not samples:
        return dict(valid=0,median_vector=None,median_speed=None)
    arr=np.asarray(samples)
    return dict(valid=len(samples),median_vector=np.median(arr[:,2:4],axis=0).tolist(),
                median_speed=float(np.median(np.linalg.norm(arr[:,2:4],axis=1))),
                matched_centers=samples)


def measure(frames):
    a=np.asarray(frames)
    if a.shape[0]!=16 or a.ndim!=3:
        raise ValueError('接続の両側8枚ずつが必要')
    # フル画面、上1/3、下1/2を別々に測る。反射と前景は画像側の診断を併用。
    bands={}
    for name,roi in [('all',a),('sky',a[:,:a.shape[1]//3]),('foreground',a[:,a.shape[1]//2:])]:
        table=np.stack((roi.mean(axis=(1,2)),*np.percentile(roi,[95,99.5],axis=(1,2))),axis=1)
        delta=np.diff(table,axis=0)
        bands[name]=dict(values_mean_p95_p995=table.tolist(),
                         seam_change=delta[7].tolist(),
                         surrounding_abs_p90=np.percentile(np.abs(np.delete(delta,7,axis=0)),90,axis=0).tolist())
    # 輝度は原版、特徴追跡は固定寸法の対応点で比較する。
    maps=np.empty((16,180,320),dtype='f')
    for i,f in enumerate(a):
        if f.shape==(720,1280):
            maps[i]=f.reshape(180,4,320,4).mean(axis=(1,3))
        else:
            y=(np.arange(180)+.5)*f.shape[0]/180-.5
            x=(np.arange(320)+.5)*f.shape[1]/320-.5
            yy,xx=y.astype(int),x.astype(int)
            fraction=(y-yy)[:,None]
            row=f[yy]*(1-fraction)+f[np.minimum(yy+1,len(f)-1)]*fraction
            maps[i]=row[:,xx]*(1-x+xx)+row[:,np.minimum(xx+1,f.shape[1]-1)]*(x-xx)
    pairs=[field(x,y) for x,y in zip(maps,maps[1:])]
    return dict(zones=bands,tracking_size=[320,180],seam_index=7,pairs=pairs)
