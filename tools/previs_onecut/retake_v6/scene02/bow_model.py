"""I01k 断面間の長さ、2つの支持高さ、上部稈の接線を拘束して曲げを分配する。"""
import numpy as np
from gust_model import BASE,OUT as SOURCE,ROOT,REF,SCALE,gust,ease,unit,clearance,SIDE
OUT=BASE/'branch08'

def fair(v,first,grounded,limit=36):
    # 35節の向きは上の稈から、根側の向きは元の稈から受ける。
    end=limit if grounded else 35
    n=end-first
    sub=v[first-2:end+2]
    length=np.linalg.norm(sub,axis=1)
    u=unit(sub)
    eye=np.eye(n+4)
    a=np.diff(eye,axis=0)
    b=np.diff(a,axis=0)
    penalty=a.T@a+4*b.T@b
    weight=.65 if grounded else .23
    m=penalty[2:-2,2:-2]+weight*np.eye(n)
    h=np.linalg.solve(m,-(penalty@u)[2:-2])
    q=unit(u[2:-2]+h)
    if grounded:
        # 区間の鉛直方向の積算を保存する。横成分を解き直して各節の長さを保つ。
        delta=length[2:-2]
        bands=np.arange(first,end)[None,:]<np.array([20,29,end])[:,None]
        c=delta*bands
        tangent=np.zeros((2,n))
        for j,k in enumerate([20,29]):
            tangent[j,k-first-1:k-first+1]=.5
        peak=delta*(np.arange(first,end)<24)
        c=np.vstack([c,tangent,peak])
        target=c@u[2:-2,2]
        target[3:5]=target[3:5]*.08-.011
        target[5]=.56*target[5]+.44*(target[0]*5+target[1]*4)/9
        lift=np.linalg.solve(m,c.T)
        z=q[:,2]+lift@np.linalg.solve(c@lift,target-c@q[:,2])
        assert np.max(abs(z))<.95
        q=unit(q[:,:2])*np.sqrt(1-z*z)[:,None]
        q=np.column_stack([q,z])
    out=v.copy()
    out[first:end]=q*length[2:-2,None]
    return out

def wind(t):
    weight=(REF[:216,2]/(.62*SCALE[2]))**2
    return np.minimum(1.,1-ease(t-541))*np.r_[gust(t),0]*np.r_[weight[:210],np.full(78,weight[210:].mean())][:,None]

def smooth(t,p):
    bias=wind(t)
    arm=(p[:288]+bias).reshape(-1,6,3)
    center=arm.mean(1)
    v=np.diff(center,axis=0)
    change=ease((t-542.32)/.47)
    new=fair(v,30,False)
    if change>0:
        full=.6*fair(v,10,True)+.4*fair(v,10,True,37)
        new=unit((1-change)*new+change*full)*np.linalg.norm(v,axis=1,keepdims=True)
    shift=np.vstack([np.zeros(3),np.cumsum(new-v,axis=0)])
    fixed=p.copy()
    fixed[:288]+=np.repeat(shift,6,axis=0)
    from gust_model import NODE,PART
    move=shift[35+NODE]*(1-PART[:,None])+shift[36+NODE]*PART[:,None]
    fixed[288:9255]+=np.repeat(move,183,axis=0)
    fixed[9255:]+=np.repeat(move,75,axis=0)
    # 断面半径を保ったまま接線に直交させる。
    before=unit(np.gradient(center,axis=0))
    after=unit(np.gradient(center+shift,axis=0))
    k=np.cross(before,after)[:,None]
    r=arm-center[:,None]
    cross=np.cross(k,r)
    rot=cross+np.cross(k,cross)/(1+(before*after).sum(1))[:,None,None]
    fixed[:288]+=rot.reshape(-1,3)
    return fixed

def produce():
    OUT.mkdir(exist_ok=True)
    old=np.load(SOURCE/'grains.npz')
    frames=old['frames']
    targets=np.stack([smooth(t,p) for t,p in zip(frames,old['targets'])])
    return dict(initial=targets[0],targets=targets,frames=frames,root=ROOT,xyz=REF)

if __name__=='__main__':
    import sys
    data=produce()
    if '--verify' in sys.argv:
        old=np.load(OUT/'grains.npz')
        for k,x in data.items():assert np.array_equal(old[k],x)
    else:
        np.savez(OUT/'grains.npz',**data)
        (OUT/'locations.json').write_bytes((SOURCE/'locations.json').read_bytes())
