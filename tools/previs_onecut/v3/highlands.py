"""新しい衝突の明暗、岩の欠片、踏み跡の圧密を同じ地表に刻む。"""
import numpy as np
from mare import patch,smooth,field

# 掃く画角を横切る新しい衝突と、噴き出した土が作る不連続な輪郭。
BOWLS=((.783,-.582,.194),(.669,-.347,.062),(.469,-.421,.079),(.391,-.622,.157),
       (.281,-.141,.146),(.133,-.098,.023),(.148,.053,.032),
       (-1.776,-.596,.436),(2.738,.379,.456),(-2.363,2.54,.885),(.721,3.628,.421))


def facets(a,z):
    x,y=a[None,:],a[:,None]
    patchmap=np.zeros_like(z)
    for j,(cx,cy,radius) in enumerate(BOWLS):
        iy,ix=patch(a,cx,cy,2.34*radius)
        u,v=(x[:,ix]-cx)/radius,(y[iy,:]-cy)/radius
        theta=np.arctan2(v,u)
        t=np.hypot(u,v)
        rubble=field(617+j,u,v,.151)
        f=1.+.078*np.sin(theta*3.+j)+.091*np.cos(5.*theta-.727*j)+.039*rubble
        ring=t*f
        talus=(.084+.021*np.cos(theta*5.+j)+.026*rubble)*np.exp(-((ring-1.02)/.27)**2)
        low=-.392*(1.-smooth((ring-.182)/.816))
        debris=np.exp(-((ring-1.25)/.414)**2)*rubble*.056
        z[iy,ix]+=radius*(talus+low+debris)
        patchmap[iy,ix]+=.28*np.exp(-((ring-1.045)/.341)**2)-.223*(1.-smooth(ring))
    # 浅い衝突盆地の向こう側の斜面で旗と腕の影を受ける。直近は小礫の起伏を残す。
    iy,ix=patch(a,1.82,1.38,2.52)
    u,v=x[:,ix],y[iy,:]
    mid=u-v*.765
    m=smooth((mid+.981)/.654)*(1.-smooth((mid-1.38)/.578))
    m*=smooth((v-.04)/.319)*(1.-smooth((v-2.07)/1.07))
    slope=.195*(v-1.733)
    z0=-.114*v
    rise=smooth((v-.817)/.51)
    floor=z0*(1.-rise)+slope*rise+.0084*field(8171,u,v,.345)+.0024*field(8172,u,v,.057)
    z[iy,ix]+=.949*m*(floor-z[iy,ix])
    patchmap[iy,ix]*=1.-m*.745
    # 稜線だけに岩体を重ね、広域の滑らかな丘の反復を崩す。
    rim=smooth((y-43.)/31.)
    for i,step in enumerate((38.4,18.7,7.9)):
        v=field(3167+i,x,y,step)
        z+=rim*(.5-np.abs(v))*step*.17
    return patchmap


def trail(a,z,mask):
    for i in range(24):
        sign=1.-2*(i%2)
        py=.597+.53*i
        # 体軸が旗へ向き直る前、左奥の着陸船から緩く蛇行した経路。
        px=-.681-.316*py-.843*np.sin(py*.332)+.181*sign+.048*np.cos(i*.48)
        phi=.31+.268*np.cos(py*.332)+sign*.112
        iy,ix=patch(a,px,py,.313)
        x,y=a[None,ix]-px,a[iy,None]-py
        u=x*np.cos(phi)+y*np.sin(phi)
        v=x*np.sin(phi)-y*np.cos(phi)
        r=((u/.095)**4+(v/.192)**4)**.25
        tread=.5+.5*np.cos((v+.073*np.abs(u))*215.)
        base=1.-smooth((r-.768)/.304)
        fringe=np.exp(-((r-1.06)/.144)**2)
        z[iy,ix]+=.0074*fringe-(.013+.008*tread)*base
        mask[iy,ix]+=.268*fringe-(.51+.251*tread)*base
    return np.clip(mask,-.79,.54)


def flakes():
    """各衝突の疎な斑点に多めに礫を残す。圧密中心を避ける。"""
    rng=np.random.default_rng(9663)
    stones={}
    for i in range(140):
        px,py,w=BOWLS[i%len(BOWLS)]
        theta=rng.uniform(0.,6.28)
        r=w*(.95+1.18*rng.beta(1.12,2.97))
        size=w*(.023+.231*rng.random()**2.86)
        x=px+np.cos(theta)*r
        y=py+np.sin(theta)*r
        stones[i]=(x,y,size)
    return stones
