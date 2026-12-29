"""実変位地表。遠景と脚皿の地形を残し、接地点の礫岩を細粉の集まりに交換する。"""
from stunt06 import *
import mare
from mare import field,smooth,patch,rows
DIR=HOME/'terrain02'
def grid():
    a=np.r_[np.arange(1,273)*.00048,.13056+np.arange(1,212)*.0012]
    b=np.r_[a,a[-1]+np.cumsum(.00121*1.018**np.arange(510))]
    return np.r_[-b[::-1],0,b].astype('f')
def press(t):
    # 2つの時刻で初撃の縁と圧入による二次の盛り上がりを分ける。
    return step(t,94,100)*.49+step(t,123,144)*.51
def sun(alt=27.8):
    axis=np.array([sin(rad(48.5)),cos(rad(48.5))]);axis/=np.linalg.norm(axis)
    return np.r_[axis*cos(rad(alt)),-sin(rad(alt))]
class Floor:
    sample=mare.Field.sample
    def __init__(self):
        with np.load(DIR/'floor.npz')as a:
            self.a,self.z,self.albedo,self.delta=[a[k]for k in ['a','z','color','delta']]
        self.cut=rows(self.a,-.076,.076)
        self.settled=self.z.copy();self.settled[self.cut,self.cut]+=self.delta
    def height(self,x,y,t):
        a=self.sample(x,y)
        return a+(self.sample(x,y,True)-a)*press(t)
def build():
    DIR.mkdir(exist_ok=True)
    original=mare.axis;sole=mare.SOLES
    mare.axis=grid;mare.SOLES=()
    stage=mare.Field()
    mare.axis=original;mare.SOLES=sole
    a=stage.a
    print('STEP grid',len(a),flush=True)
    ridge=rows(a,-6.1,6.1)
    X,Y=a[None,ridge],a[ridge,None]
    u,v=sun()[:2];l=np.hypot(u,v);u/=l;v/=l
    # 光線を受ける小さなすり鉢。水平を掠める視線に対し遠い斜面を少し起こす。
    along=u*X+v*Y;cross=v*X-u*Y
    mask=smooth((along-.67)/1.04)*(1.-smooth((along-3.49)/1.27))*(1.-smooth((abs(cross)-.82)/1.08))
    grade=.176*np.tanh((along-3.05)/.49)-.023
    dim=stage.z[ridge,ridge]
    dim[:]=dim*(1.-.815*mask)+grade*mask
    sl=rows(a,-1.3,1.3)
    x,y=a[None,sl],a[sl,None]
    r=np.hypot(x,y)
    z=stage.z[sl,sl];tone=stage.albedo[sl,sl]
    # 軟らかく押された部分と崩れたやや高い場所を混ぜる。
    w=1-smooth((r-.52)/.53)
    zone=smooth((field(881,x,y,.038)+.68*field(890,x,y,.108)+.72)*.73)
    n=np.zeros_like(z)
    for k,(wave,atten)in enumerate([(.206,.0053),(.094,.00262),(.048,.0018),(.023,.00096),(.013,.00060),
                                  (.0068,.00048),(.0034,.00024),(.00161,.000164),(.00085,.000081)]):
        q=field(81950+k,x,y,wave)
        k1=atten if k<4 else atten*(.42+1.17*zone)
        n+=q*k1*(.50 if k<3 else .104)
    n-=n[len(n)//2,len(n)//2]
    z[:]=z*(1-w)+w*n
    tone[:]=tone*(1-w)+w*(.14*zone+.041*field(778,x,y,.013)-.048)
    rng=np.random.default_rng(196907201329)
    for count,lim,bounds,amp in [(350,.51,(.003,.016),.00146),(810,.29,(.00095,.0041),.00142),(1930,.215,(.00058,.002),.00087)]:
        for i in range(count):
            u,v=rng.uniform(-lim,lim,2)
            q=bounds[0]+(bounds[1]-bounds[0])*rng.random()**2
            if np.hypot(u,v)<max(.005,q*.74):continue
            iy,ix=patch(a,u,v,q*1.75)
            rad0=np.hypot((a[None,ix]-u)/q,(a[iy,None]-v)/q*rng.uniform(.81,1.55))
            radial=rad0*(1.+.115*np.sin((a[iy,None]-v)/q*5.1+i)+.09*np.cos(3.3*(a[None,ix]-u)/q-i))
            h=rng.uniform(.19,1.)*amp
            if rng.random()<.54:
                delta=h*(-1.45*(1.-smooth((radial-.31)/.65))+.22*np.exp(-((radial-1.03)/.214)**2))
            else:delta=h*(1.-smooth((radial-.132)/.96))
            stage.z[iy,ix]+=delta
            stage.albedo[iy,ix]+=delta/amp*.154
    for s in SIDES:
        u,v,yaw=feet[s]
        rot=rad(yaw+90)
        mare.footprint(a,stage.z,u,v,rot,True)
        iy,ix=patch(a,u,v,.27);dx=a[None,ix]-u;dy=a[iy,None]-v
        b=dx*cos(rot)+dy*sin(rot);c=dx*sin(rot)-dy*cos(rot)
        rim=((b/.090)**6+(c/.186)**6)**(1./6)
        m=1.-smooth((rim-1.04)/.27)
        h=stage.z[iy,ix]
        h[:]=h*(1.-m)-.00171*m
        stage.albedo[iy,ix]+=.119*m
    sl=rows(a,-.076,.076)
    x,y=a[None,sl],a[sl,None]
    noise=field(3105,x,y,.004)+.3*field(672,x,y,.00164)
    d=np.hypot(x,y)*(1.+noise*.089)
    delta=(.0082*np.exp(-((d-.028)/.0107)**2)*(1+.54*noise)-.0067*(1-smooth((d-.008)/.01)))*(1.-smooth((d-.048)/.016))
    path=DIR/'floor.npz'
    np.savez(path,a=a,z=stage.z,color=stage.albedo,delta=delta.astype('f'))
    floor=Floor();flag=np.load(HOME/'survey01/flag.npy')
    below=flag[flag[:,2]<.24]
    h=floor.sample(*below[:,:2].T)-below[:,2]
    peak=h.argmax()
    contact=below[peak]
    # 各点の楕円外形のクラスターを疎密に分ける。半径はメートル。
    batches=[]
    for count,near,far,amin,amax in [(44300,.008,.44,.00009,.00038),(3200,.021,.45,.00042,.00115),(485,.028,.4,.00084,.00257),(11400,.32,2.8,.00055,.00382)]:
        x,y=rng.uniform(-far,far,(2,count*3))
        broad=field(610,x,y,.025);mass=field(523,x,y,.094)
        q=np.hypot(x,y)
        ok=(q>near)&(q<far)&(rng.random(len(x))<.56+.35*broad+.29*mass)
        for u,v,yaw in feet.values():ok&=(np.hypot(x-u,y-v)>.21)
        x=x[ok][:count];y=y[ok][:count]
        size=amin+(amax-amin)*rng.random(len(x))**2.69
        batches.append(np.stack([x,y,size],axis=1))
    cloud=np.vstack(batches)
    np.save(DIR/'clumps.npy',cloud.astype('f'))
    z0=floor.z[sl,sl]
    rec=dict(terrain=sha(path),clumps=sha(DIR/'clumps.npy'),grains=len(cloud),pitch_m=float(a[len(a)//2+1]),span=len(a),contact_vertex=contact.tolist(),
       z=float(h.max()),depth=np.percentile(z0,[0,5,50,95,100]).tolist(),sun=sun().tolist(),source=sha(Path(__file__)))
    dump(DIR/'geometry.json',rec)
    print('VERIFIED soil',rec,flush=True)
if __name__=='__main__':build()
