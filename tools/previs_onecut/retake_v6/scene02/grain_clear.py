"""147個の籾の全10731組に対し、区間両端の凸包を分離する同一軸を探索。"""
from grains import *


def segment(p,q):
    a=p[K[:,:45]]*1000
    b=q[K[:,:45]]*1000
    lo=np.minimum(a.min(1),b.min(1))
    hi=np.maximum(a.max(1),b.max(1))
    finite=np.all(np.maximum(lo[I],lo[J])<np.minimum(hi[I],hi[J])+.04,axis=1)
    i,j=I[finite],J[finite]
    if not len(i):return []
    s=(a+b)*.5
    u=unit(s[:,36:].mean(1)-s[:,:9].mean(1))
    c=s[:,18:27].mean(1)
    d=c[j]-c[i]
    def normal(v):
        return d-np.sum(d*v,axis=1)[:,None]*v
    x,y=u[i],u[j]
    axes=unit(np.stack([d,normal(x),normal(y),normal(unit(x+y)),np.cross(x,y)],axis=1))
    others=np.concatenate((a,b),axis=1)
    def clear(n):
        l=n@others[i].swapaxes(1,2)
        r=n@others[j].swapaxes(1,2)
        l,r=[m.reshape(*m.shape[:2],2,45) for m in (l,r)]
        return np.maximum((l.min(3)-r.max(3)).min(2),(r.min(3)-l.max(3)).min(2)).max(1)>.001
    fail=~clear(axes)
    i,j=i[fail],j[fail]
    if len(i):
        # 少数の端近くの接触候補は2つの凸包の差に対する最短分離ベクトルを反復。
        axis=(c[j]-c[i])
        for _ in range(80):
            d=unit(axis)
            shift=((b[i]-a[i])+(b[j]-a[j])).mean(1,keepdims=True)*.5
            x=np.concatenate((a[i],b[i]-shift),axis=1)
            y=np.concatenate((a[j],b[j]-shift),axis=1)
            ar=np.arange(len(i))
            left=x[ar,(x@d[:,:,None])[:,:,0].argmax(1)]
            right=y[ar,(y@d[:,:,None])[:,:,0].argmin(1)]
            delta=right-left
            done=np.sum(delta*d,1)>.001
            if done.all():return []
            diff=delta-axis
            axis+=np.clip(-np.sum(axis*diff,1)/np.maximum(1.e-10,np.sum(diff*diff,1)),0,1)[:,None]*diff
            i,j,axis=i[~done],j[~done],axis[~done]
    return np.column_stack((i,j)).tolist()


def certify(a,b,depth=4):
    pairs=segment(a,b)
    if not pairs or depth==0:return pairs
    m=.5*(a+b)
    return certify(a,m,depth-1)+certify(m,b,depth-1)


if __name__=='__main__':
    s=np.load(OUT/'grains.npz')
    for f,a,b in zip(s['frames'],s['targets'],s['targets'][1:]):
        fails=certify(a,b)
        if fails:print(f,len(fails),fails[:3])


def wind_box(initial,xyz):
    """風の2係数の端点4通りに共通する分離平面。間は変位の凸結合。"""
    p=initial[K[:,:45]]*1000
    s=(xyz[K[:,:45],2]/SCALE[2]/.62)**2
    # 振幅上限より大きい±1。位置差に対し各粒の移動を打ち消す。
    def test(cx,cy,r):
        v=np.array([[cx+dx*r,cy+dy*r,0.]for dx in (-1,1)for dy in (-1,1)])
        w=p[:,None]+s[:,None,:,None]*(v*[27,16,0]*SCALE)[None,:,None,:]
        moves=w-p[:,None]
        ref=moves.mean(axis=2)
        d=p[:,18:27].mean(1)
        dist=np.linalg.norm(d[I]-d[J],axis=1)
        bound=np.linalg.norm(p-d[:,None],axis=2).max(1)
        max_shift=np.linalg.norm(ref[I]-ref[J],axis=2).max(1)
        spread=np.linalg.norm(moves-ref[:,:,None],axis=3).max((1,2))
        keep=dist<bound[I]+bound[J]+max_shift+spread[I]+spread[J]+.03
        i,j=I[keep],J[keep]
        shift=(ref[i]+ref[j])*.5
        x=(w[i]-shift[:,:,None]).reshape(len(i),-1,3)
        y=(w[j]-shift[:,:,None]).reshape(len(i),-1,3)
        axis=d[j]-d[i]
        for _ in range(90):
            n=unit(axis)
            ids=np.arange(len(n))
            a=x[ids,(x@n[:,:,None])[:,:,0].argmax(1)]
            b=y[ids,(y@n[:,:,None])[:,:,0].argmin(1)]
            diff=b-a
            keep=(diff*n).sum(1)<.01
            if not keep.any():return 0
            dx=diff-axis
            axis+=np.clip(-(axis*dx).sum(1)/np.maximum(1.e-10,(dx*dx).sum(1)),0,1)[:,None]*dx
            x,y,axis=x[keep],y[keep],axis[keep]
        if r<.2:return len(x)
        return sum(test(cx+k*r/2,cy+h*r/2,r/2)for k in (-1,1)for h in (-1,1))
    return test(0,0,1)
