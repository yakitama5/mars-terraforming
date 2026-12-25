"""砂〜数百mの陰影を一つの高さ場で計算。接地、砂の軌道、地形の描画に同じ三角面を使う。"""
import numpy as np

G=1.62
SOLES=((-.356,.145,.524),(-.746,-.032,.191))
LM=(-6.61,18.86)


def smooth(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)


def field(seed,x,y,step):
    """回転した格子をオクターブごとに別の角度で切り出す。"""
    rng=np.random.default_rng(seed)
    tile=rng.uniform(-1.,1.,size=(512,512)).astype('f')
    a=seed*.668
    u=(x*np.float32(np.cos(a))+y*np.float32(np.sin(a)))/step+78.72
    v=(y*np.float32(np.cos(a))-x*np.float32(np.sin(a)))/step+342.45
    i,j=np.floor(u).astype('i'),np.floor(v).astype('i')
    r,s=smooth(u-i.astype('f')),smooth(v-j.astype('f'))
    a,b=i%512,j%512
    c,d=(a+1)%512,(b+1)%512
    return ((tile[a,b]*(1.-r)+tile[c,b]*r)*(1.-s)+
            (tile[a,d]*(1.-r)+tile[c,d]*r)*s)


def axis():
    near=np.arange(.0012,.279,.0012)
    far=near[-1]+np.cumsum(.00121*1.0123**np.arange(655))
    a=np.r_[near,far]
    return np.r_[-a[::-1],0.,a].astype('f')


def rows(axis,lo,hi):
    return slice(max(0,np.searchsorted(axis,lo)-1),min(axis.size,np.searchsorted(axis,hi)+1))


def patch(a,x,y,d):
    return rows(a,y-d,y+d),rows(a,x-d,x+d)


def footprint(a,height,x,y,phi,lived):
    iy,ix=patch(a,x,y,.296)
    dx=a[None,ix]-x
    dy=a[iy,None]-y
    u=dx*np.cos(phi)+dy*np.sin(phi)
    v=dx*np.sin(phi)-dy*np.cos(phi)
    # 左右の角を切ったソール。踵と爪先で圧力が異なり、土が外周に隆起。
    r=((u/.084)**4+(v/.191)**4)**.25
    if lived:
        q=height[iy,ix]
        q*=smooth((r-.828)/.531)
        q+=.0026*np.exp(-((r-1.17)/.16)**2)
        q-=.00171*(1.-smooth((r-.748)/.36))
    else:
        wave=np.cos(258.*(v+.105*np.abs(u)+.006*np.sin(u*8.)))
        edge=.0053*np.exp(-((r-1.086)/.103)**2)
        band=.0066*smooth((wave+.28)*1.17)*smooth((.082-np.abs(u))/.021)
        press=(.0079+.0041*np.square(v/.191)+band)*(1.-smooth((r-.88)/.15))
        height[iy,ix]+=edge-press


def shatter(a,h,x,y,r,k):
    iy,ix=patch(a,x,y,r*1.71)
    X,Y=(a[None,ix]-x)/r,(a[iy,None]-y)/r
    theta=np.arctan2(Y,X)
    dist=np.hypot(X,Y*(1.+.086*np.sin(k)))
    # 不整形な浅い穴、崩れた縁、片側に多く残る放出物。
    dist*=1.+.060*np.sin(5.*theta+k)+.031*np.sin(8.*theta+5.4*k)+.021*np.cos(theta*13.)
    ejecta=.078*np.exp(-((dist-1.004)/.227)**2)*(1.+.28*np.cos(2.*theta+k)
                                                 +.24*np.cos(3.*theta-k)+.175*np.sin(17.*theta+k))
    bowl=-.283*(1.-smooth((dist-.047)/.921))
    h[iy,ix]+=r*(ejecta+bowl)*(.747+.333*np.cos(k))


class Field:
    def __init__(self):
        self.a=a=axis()
        x,y=a[None,:],a[:,None]
        self.z=h=np.zeros((len(a),len(a)),dtype='f')
        d=np.hypot(x,y)
        grade=np.maximum(np.gradient(a)[:,None],np.gradient(a)[None,:])
        # 低周波の稜線と二次衝突の荒れた面。遠くでは格子より小さい成分を材質側に渡す。
        for i,(wave,gain) in enumerate([(103.,5.64),(38.,2.42),(15.4,.934),(6.93,.294),
                                        (3.14,.097),(1.78,.053),(.713,.024),(.262,.012),
                                        (.123,.0053),(.055,.00348),(.023,.00171),(.009,.00091),
                                        (.0041,.000392),(.0023,.000194)]):
            sl=rows(a,-wave*96.,wave*96.)
            f=field(976+i,x[:,sl],y[sl,:],wave)
            gate=smooth(wave/grade[sl,sl]-.961)
            if i<7:
                gate*=smooth((d[sl,sl]-.147)/max(.66,wave*1.08))
            h[sl,sl]+=f*gain*gate
        ridge=np.exp(-np.square((y-119.-26.*np.sin(x*.046)+12.*np.cos(x*.14))/36.))
        h+=ridge*(3.95+3.74*np.sin(x*.036+1.19)+1.927*np.cos(x*.113)+1.65*np.sin(x*.248+1.91))
        rng=np.random.default_rng(1101969)
        for lim,rr,amount in ((168.,13.,62),(61.,4.5,53),(25.,1.63,48),(8.5,.473,52),
                              (3.7,.222,47),(1.2,.06,67),(.52,.018,69),(.26,.008,149)):
            for i in range(amount):
                px,py=rng.uniform(-lim,lim,2)
                r=rr*rng.uniform(.25,1.)
                if np.hypot(px,py)<max(.071,r*2.3):continue
                if py<-.45 and rr>.42:continue
                shatter(a,h,px,py,r,rng.uniform(0.,6.3))
        for i,c in enumerate(((.081,.126,.042),(.217,-.165,.061),(-.084,-.136,.025),
                              (.446,.21,.083),(1.8,-.68,.36),(2.34,4.3,1.161),
                              (-2.91,-.118,.745),(7.97,11.7,3.11),(-24.,62.,11.4))):
            shatter(a,h,*c,1.31+i*.493)
        from highlands import facets,trail
        self.albedo=facets(a,h)
        # 着陸脚下はサーベイ済みの同一平面。旗の刺突点も高さをゼロに合わせる。
        h*=smooth((np.hypot(x-LM[0],y-LM[1])-4.25)/2.8)
        # 左脚皿の見通し線に張り出す起伏の天端を、浅い扇状のくぼ地にする。
        t=np.clip((y+5.85)/24.7,0.,1.)
        sight=-.94+(-9.76+.94)*t
        mask=(1.-smooth((np.abs(x-sight)-1.02)/1.34))*smooth((y-3.1)/4.19)
        mask*=1.-smooth((y-15.1)/2.67)
        h-=mask*np.maximum(0.,h-(1.269*(1.-t)-.19))
        h*=smooth((d-.014)/.073)
        self.albedo=trail(a,h,self.albedo)
        for sole in SOLES:
            footprint(a,h,*sole,True)
        # 旗竿が押し退ける砂。輪状の崩れは先端が通って初めて盛り上がる。
        self.cut=sl=rows(a,-.095,.095)
        r=d[sl,sl]
        tilt=field(731,x[:,sl],y[sl,:],.009)
        dist=r*(1.+.13*tilt)
        self.delta=(.012*np.exp(-((dist-.035)/.014)**2)*(1.+.38*tilt)-
                    .014*(1.-smooth((dist-.011)/.018)))*(1.-smooth((r-.065)/.022))
        self.settled=h.copy()
        self.settled[sl,sl]+=self.delta

    def sample(self,x,y,settled=False):
        """同じ対角線で割った二枚の三角形の重心座標を使用。"""
        a=self.a
        i,j=[np.clip(np.searchsorted(a,p,side='right')-1,0,len(a)-2) for p in (x,y)]
        u,v=(x-a[i])/(a[i+1]-a[i]),(y-a[j])/(a[j+1]-a[j])
        h=self.settled if settled else self.z
        return ((1.-np.maximum(u,v))*h[j,i]+np.minimum(u,v)*h[j+1,i+1]+
                np.maximum(0.,u-v)*h[j,i+1]+np.maximum(0.,v-u)*h[j+1,i])


def flight(p,v,t):
    pos=p+t[:,None]*v
    velocity=v.copy()
    pos[:,2]-=.5*G*t*t
    velocity[:,2]-=G*t
    return pos,velocity
