"""排煙口を縁取る熱い飛沫。持続する噴射と、短く途切れる縁の巻き上げを分ける。"""
import numpy as np

def bursts():
    rng=np.random.default_rng(20190716)
    count=114
    t=rng.uniform(.84,7.98,count)
    # ふだんは散発的。圧力が立ち上がり、上昇しはじめてからは床の左右で増える。
    angle=rng.uniform(0.,2.*np.pi,count)
    n=rng.integers(71,267,count)
    which=np.repeat(np.arange(count),n)
    pts=len(which)
    def shared(lo,hi):
        return rng.uniform(lo,hi,count)[which]
    def fuzz(amp):
        return rng.normal(0.,amp,pts)
    born=t[which]+fuzz(.038)
    az=angle[which]+fuzz(.064)
    r=shared(5.05,6.49)+fuzz(.279)
    origin=np.column_stack((r*np.cos(az),r*np.sin(az),rng.uniform(.076,.47,pts)))
    yaw=az+shared(-.294,.294)+fuzz(.207)
    speed=np.maximum(2.1,shared(7.96,26.32)+fuzz(4.2))
    vz=np.maximum(1.4,shared(5.3,19.3)+fuzz(2.7))
    velocity=np.column_stack((speed*np.cos(yaw),speed*np.sin(yaw),vz))
    tau=rng.uniform(1.074,4.74,(pts,1))
    size=rng.power(.8,pts)
    life=.105+.147*size+rng.random(pts)*.12
    heat=.53*size+.47*rng.random(pts)
    light=np.stack((1.+heat,.19+.646*heat,.034+.411*heat**3),axis=1)
    intensity=(3.4+49.32*size**2)*rng.uniform(.18,1.49,pts)
    return born,life,origin,velocity,tau,light,intensity,size

if __name__=='__main__':
    a=bursts()
    b=bursts()
    assert all(np.array_equal(p,q)and len(p)==len(a[0])and np.all(np.isfinite(p))for p,q in zip(a,b))
    born,life,origin,vel,drag,rgb,light,size=a
    g=np.array([0.,0.,-9.81])
    duration=life[:,None]
    last=origin+(vel-g/drag)*(-np.expm1(-drag*duration)/drag)+duration*g/drag
    print('追加',len(born),'最終高度',np.percentile(last[:,2],[0,50,95,100]))
    assert np.all(last[:,2]>0.) and np.all(born>0.) and np.all(light>0.)
