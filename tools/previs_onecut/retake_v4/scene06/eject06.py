"""真空の二段の噴出。微粉は微粒子集合の光学的な凝集径、距離と秒は局所実寸。"""
from topography06 import *
from mare import flight
G=1.62
DST=HOME/'grains03'
def compression(t):
    def ramp(a,b):
        u=np.clip((t-a)/(b-a),0,1)
        return u**3*(10.+u*(-15.+6.*u))
    return .49*ramp(94,100)+.51*ramp(123,144)
class Ground:
    def __init__(self):
        self.f=Floor()
        a=self.f.a
        self.cx=len(a)//2
        # 中央の等間隔格子だけ逆関数を高速化。遠方は同じ三角形の内挿。
        self.dist=a[self.cx+1:self.cx+273]
        self.flat=self.f.z.ravel()
        self.delta=(self.f.settled-self.f.z).ravel()
    def height(self,x,y,t):
        f=self.f;a=f.a
        ij=[]
        for q in (x,y):
            i=np.floor(q/.00048).astype('i')+self.cx
            far=np.abs(q)>=.13055
            if np.any(far):i[far]=np.searchsorted(a,q[far],side='right')-1
            ij.append((i,(q-a[i])/(a[i+1]-a[i])))
        (i,u),(j,v)=ij
        n=len(a)
        k=j*n+i
        w=np.minimum(u,v);q=1-np.maximum(u,v);r=abs(u-v)
        m=k+np.where(u>v,1,n)
        def sample(z):return z[k]*q+z[k+1+n]*w+z[m]*r
        return sample(self.flat)+compression(t)*sample(self.delta)
    def clearance(self,p,v,begin,t,edge):
        x=p[:,0]+v[:,0]*t
        y=p[:,1]+v[:,1]*t
        h=p[:,2]+t*(v[:,2]-.81*t)
        return h-edge-self.height(x,y,begin+30*t)
    def hit(self,p,v,begin,edge):
        # 傾斜での素通りを防ぐため絶対フレームの1/32f格子ごとに判定する。
        hit=np.full(len(p),np.inf)
        low=np.zeros_like(hit);idx=np.arange(len(p))
        phase=np.floor(begin*32)/32
        for i in range(1,1921):
            if not len(idx):break
            t=(phase[idx]+i/32-begin[idx])/30
            clearance=self.clearance(p[idx],v[idx],begin[idx],t,edge[idx])
            air=clearance>0
            hit[idx[~air]]=t[~air]
            idx=idx[air]
            low[idx]=t[air]
        assert np.isfinite(hit).all()
        for _ in range(18):
            m=.5*(low+hit)
            air=self.clearance(p,v,begin,m,edge)>0
            low=np.where(air,m,low)
            hit=np.where(air,hit,m)
        return hit
def describe(q):
    return {k:float(v)for k,v in zip(('min','median','p95','max'),np.percentile(q,[0,50,95,100]))}
def generate():
    DST.mkdir(exist_ok=True)
    ground=Ground()
    rng=np.random.default_rng(20130720)
    primary,secondary=138240,101100
    n=primary+secondary
    phase=np.arange(n)>=primary
    born=np.r_[94.003+6.89*rng.beta(1.23,2.61,primary),125.06+17.79*rng.beta(1.56,2.17,secondary)]
    late=(rng.random(primary)<.25)
    born[np.flatnonzero(late)]=96.68+4.25*rng.beta(1.7,2.85,late.sum())
    level=np.searchsorted([.252,.981],rng.random(n)).astype('i')
    size=np.choose(level,[.00003+.0000195*rng.random(n),.00005+.0003*rng.random(n)**1.4,.0005+.001*rng.random(n)**2.6])
    size[phase&(level==1)]=rng.uniform(.000123,.00035,(phase&(level==1)).sum())
    edge=size*rng.uniform(.54,.84,n)
    jets=np.array([.07,.30,.39,1.03,1.79,2.24,2.86,3.35,3.80,4.47,5.54,5.69])
    stream=rng.integers(0,len(jets),n)
    angle=jets[stream]+rng.normal(0.,.116,n)
    angle[::5]=rng.uniform(0.,2*pi,len(angle[::5]))
    # 土手の二箇所が遅れて崩れ左右に扇を作る。
    k=np.flatnonzero(phase)[::2]
    angle[k]=np.where(rng.random(len(k))<.64,.46,2.94)+rng.normal(0.,.165,len(k))
    radius=np.where(phase,.020,.012)+.011*compression(born)+rng.uniform(0.,.007,n)
    x=radius*np.cos(angle);y=radius*np.sin(angle)
    p=np.column_stack((x,y,ground.height(x,y,born)+edge))
    phi=angle+rng.normal(0.,.183,n)
    strength=np.array([.84,.97,.66,1.,.73,.69,.92,.8,.54,.68,.93,1.])[stream]
    speed=strength*rng.uniform(.191,.716,n)*np.where(phase,.74,1.)
    elev=(.22+.461*rng.beta(2.05,2.31,n))*strength
    elev[phase]=.28+.492*rng.beta(2.36,1.34,secondary)
    fast=(rng.random(n)<.048)&~phase
    elev[fast]=rng.uniform(.66,.849,fast.sum())
    elev[level==2]*=.861
    v=np.column_stack((np.cos(phi)*speed,np.sin(phi)*speed,elev))
    # 石の斜面に向かう粒は速度を上げず水平成分を抑え、初めの接線を確保。
    for dt in [.000004,.0001,.00031,.00068,.0012,.002,.003,.005,.008]:
        clear=ground.clearance(p,v,born,dt,edge)
        v[clear<.017*dt,:2]*=.63
    print('STEP ejecta',n,flush=True)
    first=ground.hit(p,v,born,edge)
    q,landing=flight(p,v,first)
    print('STEP hit',describe(first),flush=True)
    impulse=landing*rng.uniform(.135,.48,(n,1))
    impulse[:,2]=np.maximum(-landing[:,2],0)*rng.uniform(.047,.266,n)
    second=ground.hit(q,impulse,born+30*first,edge)
    second[second<.0003]=0.
    rest,_=flight(q,impulse,second)
    stop=born+30*(first+second)
    rest[:,2]=ground.f.sample(*rest[:,:2].T,True)+edge
    spin=rng.uniform(-11.,11.,n)
    yaw=rng.uniform(0,2*pi,n)
    targets=dict(born=born,phase=phase,size=size,level=level,edge=edge,p=p,v=v,first=first,q=q,rebound=impulse,second=second,rest=rest,stop=stop,spin=spin,yaw=yaw)
    np.savez(DST/'paths.npz',**targets)
    info=[]
    touch=ground.clearance(p,v,born,first,edge)
    tap=ground.clearance(q,impulse,born+30*first,second,edge)
    for i in (0,1):
        for j in (0,1,2):
            mask=(level==j)&(phase==i)
            t=first[mask]*.5
            delta=np.minimum(t*.75,1/30)
            a,b,c=[flight(p[mask],v[mask],t+k*delta)[0]for k in [-1,0,1]]
            g=(a-b+c-b)/delta[:,None]**2
            info.append(dict(pulse=i,grade=j,n=int(mask.sum()),born=describe(born[mask]),diameter_mm=describe(size[mask]*2000),
                 loft_m_s=describe(v[mask,2]),speed_m_s=describe(np.linalg.norm(v[mask,:2],axis=1)),height_mm=describe(1000*v[mask,2]**2/(2*G)),
                 distance_m=describe(np.linalg.norm((rest-p)[mask,:2],axis=1)),hit=describe(born[mask]+first[mask]*30),land=describe(stop[mask]),
                 gravity_error=float(np.max(np.abs(g[delta==1/30]+[0,0,G]))),full_frame_count=int((delta==1/30).sum()),
                 first_error_mm=float(np.max(np.abs(touch[mask]))*1000),second_error_mm=float(np.max(np.abs(tap[mask]))*1000)))
    dump(DST/'evidence.json',dict(classes=info,n=n,gravity=G,source=sha(Path(__file__)),paths=sha(DST/'paths.npz'),ground=sha(DIR/'floor.npz')))
    print('VERIFIED ballistic',stop.max(),np.max(np.abs(touch)),np.max(np.abs(tap)),flush=True)
class Cloud:
    def __init__(self,ground):
        self.floor=ground
        with np.load(DST/'paths.npz')as f:
            for k in f:self.__dict__[k]=f[k]
    def count(self,t):
        return [[int(a.sum())for a in [mask&(self.born<=t)&(self.stop>t),mask&(self.stop<=t)]]for mask in [self.level==0,self.level==1,self.level==2]]
    def state(self,t):
        dt=np.maximum(0.,(t-self.born)/30.)
        v=np.minimum(dt,self.first)
        g=np.clip(dt-v,0.,self.second)
        x=self.p+v[:,None]*self.v+g[:,None]*self.rebound
        x[:,2]-=.81*(v*v+g*g)
        final=t>=self.stop
        if t>=144:x[final]=self.rest[final]
        elif final.any():x[final,2]=self.floor.height(*x[final,:2].T,t)+self.edge[final]
        return x,self.yaw+self.spin*(v+.4*g),t>=self.born
if __name__=='__main__':generate()
