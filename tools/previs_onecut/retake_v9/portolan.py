"""04用の海図。測点から航程を引く。架空の海岸線で実用図の転用はしない。"""
import math
from math import cos, sin, pi
import cv2 as cv
import numpy as np

from clock9 import INPUT,save,check,sha

W,H=10368,6912
WIDTH,HEIGHT=.414,.276
PPM=W/WIDTH
FIRST=np.array([-.104,-.032])
AIM=np.array([.077,.031,.092])
ARM=.122
VECTOR=AIM/np.linalg.norm(AIM)*ARM
SECOND=FIRST+2.*VECTOR[:2]
BEARING=math.atan2(VECTOR[1],VECTOR[0])


def point(p):
    return np.rint(np.array([W,H])*.5+np.asarray(p)*[PPM,-PPM]).astype('i')


def field(rng,n,linear=False):
    a=rng.standard_normal((max(1,int(H/n)),max(1,int(W/n))),dtype="f")
    if a.shape==(H,W):
        return a
    return cv.resize(a,(W,H),interpolation=cv.INTER_LINEAR if linear else cv.INTER_CUBIC)


def parchment(rng):
    x=np.linspace(-1.,1.,W,dtype="f")[None,:]
    y=np.linspace(-1.,1.,H,dtype="f")[:,None]
    value=177.+4.*field(rng,382)+4.2*field(rng,81)+4.3*field(rng,19)
    value+=3.5*field(rng,6)+4.2*field(rng,2)+6.8*field(rng,1)
    edge=np.maximum(np.abs(x),np.abs(y))
    value-=30.*edge**14+31.*edge**80
    # 吸水跡と折り跡。折り目に沿って顔料が少し落ちている。
    for xc,yc,r in [(-.86,.25,.145),(-.71,-.48,.197),(.66,-.39,.31),(.52,.48,.24),(.99,.95,.19)]:
        d=np.hypot(x-xc,.73*(y-yc))/r+.056*field(rng,54)+.019*field(rng,13)
        value-=np.clip(2.-2.*d,0.,1.)*7.+8.*np.exp(-((d-.83)/.093)**2)
    dx=x-.017*y+.014+.00063*field(rng,32)
    value+=8.*np.exp(-((dx-.00085)/.0021)**2)-9.*np.exp(-((dx+.003)/.0067)**2)
    # 灯りと真鍮の黄を分けるため、生成りの地を灰白色に寄せる。
    return np.stack((value*.745-3.,value*.891-1.,value*.987),axis=-1).astype("f")


def rough(rng,coords,sigma=.0018,n=5):
    line=np.array(coords,dtype=float)
    for i in range(n):
        d=np.diff(line,axis=0)
        m=np.linalg.norm(d,axis=1)
        mid=line[:-1]+d*rng.uniform(.29,.71,(len(d),1))
        off=rng.standard_normal(len(d))*np.minimum(sigma*.569**i,.48*m)
        mid+=off[:,None]*np.stack((-d[:,1],d[:,0]),-1)/np.maximum(m,.000001)[:,None]
        extra=np.zeros((len(line)*2-1,2))
        extra[::2]=line
        extra[1::2]=mid
        line=extra
    return line


def coast_pen(coords,closed):
    """曲がり角の手前で筆を返す。短い区間だけを滑らかにして岬と湾は保つ。"""
    ds=np.linalg.norm(np.diff(coords,axis=0),axis=1)
    u=np.r_[0.,np.cumsum(ds)]
    t=np.linspace(0.,u[-1],max(48,round(u[-1]*PPM/3.26)))
    pen=np.stack([np.interp(t,u,q) for q in coords.T],axis=1)
    if closed:
        pen=pen[:-1]
    mode="wrap" if closed else "edge"
    x=np.pad(pen,((4,4),(0,0)),mode=mode)
    k=np.arange(-4.,5.)
    w=np.exp(-.5*(k/1.43)**2)
    pen=np.stack([np.convolve(q,w/w.sum(),mode="valid") for q in x.T],axis=1)
    return np.vstack((pen,pen[:1])) if closed else pen


def draw(rng):
    ink=np.zeros((H,W,3),'uint8')
    def path(coords,weight=3,color=(189,191,188),closed=False):
        cv.polylines(ink,[point(coords)],closed,color,weight,cv.LINE_AA)
    def tracer(a,b,w,k):
        path(rough(rng,[a,b],.00011,6),w,k)

    def nib(coords,heavy):
        # 鉄没食子インクの濃淡と筆圧。海岸線の長さを追い、岬で一度羽根を起こす。
        pts=point(coords)
        d=np.diff(pts.astype('f'),axis=0)
        s=np.r_[0.,np.cumsum(np.linalg.norm(d,axis=1))]
        hand=np.random.default_rng(7176+int(abs(pts[0,0]*17+pts[0,1])))
        knots=np.arange(0.,s[-1]+57.,56.)
        pressure=np.interp(s,knots,hand.uniform(.11,1.04,len(knots)))
        width=(2.81 if heavy else 1.75)+(7.9 if heavy else 5.13)*pressure
        for i,(a,b) in enumerate(zip(pts,pts[1:])):
            if np.array_equal(a,b):
                continue
            dy,dx=np.abs(b-a)[::-1]
            slant=(.27*dy+.89*dx)/max(1.,math.hypot(dy,dx))
            k=round(max(1.,width[i]*(.863+.631*slant)))
            wet=int(np.clip(99.+pressure[i]*109.+hand.normal(0.,6.),88.,204.))
            cv.line(ink,a,b,(wet+8,wet,wet-8),k,cv.LINE_AA)

    # 圏の16方位。舵を取る方角が異なる線は顔料も替える。
    origin=np.array([.001,-.037])
    rose=np.array([-.056,.064])
    nodes=[origin+.116*np.array([cos(i*pi/8+BEARING),sin(i*pi/8+BEARING)]) for i in range(16)]
    nodes.append(origin)
    for j,n in enumerate(nodes):
        for i in range(8):
            theta=i*pi/8+BEARING
            vec=np.array([cos(theta),sin(theta)])
            # 廻りの方位と重なる経路は片方だけにする。
            if j<16 and min((abs((2*i-j-k)%16) for k in range(j)),default=1)==0:
                continue
            p=n-.44*vec
            q=n+.44*vec
            alpha=50 if j==16 else 41
            if i%4==0:
                color=(alpha+19,alpha+22,alpha+28)
            elif i%2:
                color=(alpha+26,alpha+23,alpha-5)
            else:
                color=(alpha-4,alpha-6,alpha+8)
            # 航程に近接する平行線は下描きの淡い墨にとどめる。
            gap=abs((FIRST[0]-n[0])*vec[1]-(FIRST[1]-n[1])*vec[0])
            if i==0 and gap<.001:
                color=tuple(round(k*.302) for k in color)
            tracer(p,q,2 if i%2 else 3,color)
        cv.circle(ink,point(n),10,(128,142,153),3,cv.LINE_AA)
    for i in range(16):
        a=i*pi/8+BEARING
        vec=np.array([cos(a),sin(a)])
        tracer(rose,rose+.154*vec,2,(72,84,91))
    for r in (.0178,.0185,.0218):
        cv.circle(ink,point(rose),int(PPM*r),(161,152,129),3,cv.LINE_AA)
    for i in range(16):
        a=i*pi/8+BEARING
        x,y=np.array([cos(a),sin(a)]),np.array([-sin(a),cos(a)])
        length=(.024 if i%4==0 else .0177) if i%2==0 else .012
        l,r=rose+.0015*y+.0036*x,rose-.0015*y+.0036*x
        p=rose+x*length
        cv.fillConvexPoly(ink,point([rose,p,l]),(169,154,111) if i%4 else (121,131,164),cv.LINE_AA)
        path([l,p,r,rose,l],3,(173,175,184))
    cv.circle(ink,point(rose),37,(185,138,101),cv.FILLED,cv.LINE_AA)
    cv.circle(ink,point(rose),20,(35,67,102),cv.FILLED,cv.LINE_AA)
    coast=[(-.183,-.151),(-.18,-.081),(-.168,-.062),(-.166,-.049),(-.154,-.035),
           (-.16,-.02),(-.15,-.008),(-.154,.006),(-.143,.009),(-.133,.026),(-.137,.037),
           (-.115,.046),(-.105,.058),(-.117,.075),(-.111,.094),(-.084,.109),(-.049,.125),
           (-.011,.139),(-.013,.154)]
    banks=[(coast,.0041,[(-.24,.155),(-.24,-.155)]),
           ([(.035,-.15),(.079,-.105),(.106,-.109),(.125,-.067),(.142,-.072),(.156,-.045),
              (.176,-.036),(.173,-.025),(.24,.014)],.0051,[(.24,-.15)]),
           ([(.088,.149),(.092,.103),(.103,.090),(.112,.094),(.121,.065),(.129,.069),
              (.132,.045),(.156,.035),(.158,.015),(.188,.021),(.229,.005)],.0037,[(.235,.159)])]
    for p in [(-.139,-.019),(-.137,-.030),(-.127,.004),(-.101,.037),(-.119,.014),(.106,-.069),(.138,.017)]:
        length=rng.uniform(.0025,.0048)
        def islet(t):
            # 小島の列で岸の向きと波食の強さが少しずつ変わる。
            slant=sin(183.*p[1]+24.*p[0])
            width=.62+.154*cos(66.*p[0]+84.*p[1])
            r=length*(.987+.159*sin(3.*t+93.*p[1])+.086*cos(5.*t+48.*p[0]))
            return p+r*np.array((width*sin(t)+.327*slant*cos(t),cos(t)))
        coords=[islet(i*pi/6) for i in range(13)]
        banks.append((coords,length*.172,[]))
    sand=np.zeros((H,W),np.uint8)
    for coords,variance,edges in banks:
        coast=coast_pen(rough(rng,coords,variance*.79,6 if edges else 3),not edges)
        p=point(coast)
        full=np.vstack((p,point(edges))) if edges else p
        cv.fillPoly(sand,[full],1)
        nib(coast,bool(edges))
        if edges:
            path(rough(rng,coast,.000063,1),1,(141,143,139))
            for i in range(17,len(p),20):
                pt=p[i]
                n=p[i+12 if i+12<len(p) else -1]-p[i-12]
                norm=np.array([-n[1],n[0]],float)/max(1.,np.linalg.norm(n))
                hit=pt+np.rint(norm*21).astype('i')
                if 0<=hit[0]<W and 0<=hit[1]<H:
                    norm*=1 if sand[hit[1],hit[0]] else -1
                    length=rng.uniform(7.,29.)
                    cv.line(ink,pt,pt+np.rint(norm*length).astype('i'),(134,117,89),2,cv.LINE_AA)
                    if i%5==0:
                        dot=pt-np.rint(norm*rng.uniform(32.,69.)).astype('i')
                        cv.circle(ink,dot,3,(129,117,86),2,cv.LINE_AA)
    for u in [.011,.0124,.0183]:
        a,b=WIDTH*.5-u,HEIGHT*.5-u
        path([(-a,-b),(a,-b),(a,b),(-a,b)],4,(135,148,158),True)
    # 航程は二つの測点を動かさず、羽根ペンを送りながら濃さと太さを変える。
    route=coast_pen(rough(rng,[FIRST,SECOND],.000052,8),False)
    for i,(a,b) in enumerate(zip(route,route[1:])):
        pressure=.54+.175*sin(.017*i)+.11*sin(.089*i+.181)+.085*sin(.052*i+.78)
        k=int(95.+111.*pressure+rng.normal(0.,4.1))
        path([a,b],round(2.12+4.6*pressure),(k-21,k,k+21))
    for v in [FIRST,SECOND]:
        radius=np.array([.00161,.00159])
        rim=rough(rng,[v+radius*[sin(i*pi/8),cos(i*pi/8)] for i in range(17)],.000087,3)
        cv.fillPoly(ink,[point(coast_pen(rim,True))],(175,186,193),cv.LINE_AA)
        cv.circle(ink,point(v),8,(218,224,231),cv.FILLED,cv.LINE_AA)
    return ink,sand


def main():
    check(not any((INPUT/("sailing"+e)).exists() for e in (".json",".png")),"現行海図を保全")
    INPUT.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(649)
    art=parchment(rng)
    ink,land=draw(rng)
    pigment=np.clip(.927+.056*field(rng,69)+.109*field(rng,5)+.091*field(rng,2),.481,1.14)
    art-=np.array([16.,17.,6.],'f')*land[...,None]
    # 紙目に沿う細いにじみ。測点二つの中心と軸は変えない。
    bleed=cv.GaussianBlur(ink,(17,13),3.12,sigmaY=2.04)
    line=.742*cv.GaussianBlur(ink,(5,5),.868).astype("f")+.318*bleed.astype("f")
    art*=np.clip(1.-pigment[...,None]*line/255.,.029,1.)
    dest=INPUT/'sailing.png'
    check(cv.imwrite(str(dest),np.clip(art,0.,255.).astype('uint8')),dest.name)
    save(dest.with_suffix('.json'),dict(width=WIDTH,height=HEIGHT,first=FIRST.tolist(),
             second=SECOND.tolist(),bearing=BEARING,arm=ARM,direction=VECTOR.tolist(),sha256=sha(dest)))
    print(sha(dest),flush=True)


if __name__=="__main__":
    main()
