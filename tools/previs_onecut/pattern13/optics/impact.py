"""月の高地。既存の標高格子に、大小の衝突孔とその風化を局所的に施す。"""
import numpy as np
from math import cos, sin, pi
from optics.path import R
from optics.plateau import pitted

BASINS = ((90.,-54.,14.1,.956,2.58), (131.,-17.,20.9,.58,-.6),
          (67.,-38.,5.3,.91,.23), (71.,-71.,3.6,.69,4.4),
          (118.,-79.,14.3,.693,-1.24), (81.,4.,9.1,.72,.22))


def fade(a,b,v):
    t=np.clip((v-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)


def erode(obj):
    """縁の内側の段丘、斜面を下る細い筋、中心の跳ね返った峰と二次衝突。単位km。"""
    verts=obj.data.vertices
    points=np.empty((len(verts),3),'f')
    verts.foreach_get('co',points.ravel())
    pitted(points)
    # 改訂1で日の出を受けた中央峰は斜面の根を保ち、極端に高い頂部だけを丸める。
    crown=np.flatnonzero((np.abs(points[:,0])<29.)&(np.abs(points[:,1])<29.))
    tx,ty,tz=points[crown].T
    excess=tz-R-1.16
    soft=.5*(excess+np.hypot(.616,excess))
    points[crown,2]-=.673*soft*fade(27.,8.,np.hypot(tx,ty*1.14))
    idx=np.flatnonzero((points[:,0]>33.) & (points[:,0]<175.) &
                       (points[:,1]>-103.) & (points[:,1]<44.))
    x,y,z=points[idx].T
    rock=z-np.sqrt(R*R-x*x-y*y)
    background=rock.copy()
    rng=np.random.default_rng(35531)
    field=rng.normal(size=(512,512)).astype('f')

    def ridges(x,y,f):
        a,b=(.851*x+.525*y)/f,(.851*y-.525*x)/f
        ax,by=np.floor(a).astype('i'),np.floor(b).astype('i')
        p,q=fade(0,1,a-ax),fade(0,1,b-by)
        s=field[ax%512,by%512]*(1.-p)+field[(ax+1)%512,by%512]*p
        t=field[ax%512,(by+1)%512]*(1.-p)+field[(ax+1)%512,(by+1)%512]*p
        return s*(1.-q)+t*q

    broken=.54*ridges(x,y,1.82)+.29*ridges(x,y,.75)+.17*ridges(x,y,.31)
    shingle=ridges(x,y,.24)
    gravel=ridges(x,y,.112)
    wings=ridges(.863*x-.5*y,(.5*x+.863*y)*.467,.36)
    fault=np.abs(wings+.31*broken)
    rock+=.00331*shingle+.00172*gravel+.0187*ridges(x,y,1.04)
    # 沿面へ走るスパッタの帯。薄い尾の向きだけを主衝突点にそろえる。
    dx,dy=x-90.,y+54.
    r=np.hypot(dx,dy)/14.1
    theta=np.arctan2(dy,dx)
    ray=np.sin(31.*theta+.24*broken+.36*r)+np.cos(21.*theta+.15*shingle)
    rays=fade(.8,1.23,r)*fade(3.71,1.47,r)*fade(.21,1.81,ray+.171*wings)
    rock+=rays*(.058+.0314*broken+.009*wings+.0051*shingle)
    rock-=.0088*np.exp(-np.square(fault/.201))*fade(-.13,.75,broken)
    # 落ち着いた床の反射と、外に延びる二次衝突の列。
    scars=np.zeros_like(x)
    slopes=np.zeros_like(x)
    sheet=ridges(x,y,2.9)
    shear=ridges(x*.63+.77*y,y*.63-.77*x,3.33)
    for cx,cy,r,age,phase in BASINS:
        u,v=(x-cx)/r,(y-cy)/r
        bearing=np.arctan2(v,u)+phase
        radial=np.hypot(u,v)
        split=np.sin(5.*bearing+.9)+.46*np.cos(9.*bearing+phase)
        shore=1.+.015*split+.0157*np.sin(3.*bearing)+.0061*broken+.0053*shear
        d=radial*shore
        fan=np.cos(bearing*21.+phase-radial*1.4+1.3*broken)+.47*np.sin(43.*bearing-radial*3.+broken)
        flutes=fan+.26*np.cos(108.*bearing+3.4*broken)
        # 斜面の崩落を3つの高さに分け、頂から平原へ非対称に拡げる。
        dip=.0166*np.sin(6.*bearing+phase)+.00954*sheet
        slump=fade(.26,1.4,shear+.59*split)*.042
        t=d+.011*np.sin(13.*bearing)+.0029*fan+.0037*broken
        below=t+dip+slump
        mid=t-.66*dip+slump*.83
        upper=t-.007*broken+.0084*sheet+.28*slump
        pit=-.054*(1.-fade(.46,.994,t))-.035*(1.-fade(.585,.684,below))
        pit-=.044*(1.-fade(.743,.814,mid))+.033*(1.-fade(.886,.951,upper))
        wall=fade(.4,.73,d)*fade(1.073,.938,d)
        slopes=np.maximum(slopes,wall)
        # 上縁の一部から内壁へ落ちた土砂。流れ始めの窪みと末端の舌状堆積。
        gully=1.51*np.sin(9.*bearing+phase+.84*t)+.46*np.sin(17.*bearing+t)+.36*sheet
        debris=fade(.21,1.84,gully+.16*flutes)
        pit+=debris*(.023*np.exp(-np.square((d-.632)/.132))
                    -.0137*np.exp(-np.square((d-.973)/.114)))
        trough=np.sin(bearing*53.+.683*broken+1.2*sheet+.16*shingle)
        striae=.46*flutes+.276*trough+.21*np.sin(113.*bearing+1.6*broken+.74*shear)
        pit+=.00317*striae*wall
        crown=np.exp(-np.square((t-.995)/.074))
        apron=np.exp(-np.square((t-1.015)/.319))*fade(.89,1.,t)
        rim=.0287*crown+.0246*apron
        rim*=1.+.229*np.cos(4.*bearing)+.094*broken+.0331*flutes+.018*wings+.115*sheet
        peak=np.exp(-((u+.133)**2/.023+(v-.01)**2/.057))
        peak+=.68*np.exp(-((u-.054)**2/.036+(v+.089)**2/.016))
        peak*=.069+.0098*broken+.0019*shingle
        peak-=.014*fade(-.24,.74,shear)*np.exp(-np.square((v+.07+.42*u)/.037)-np.square(u/.24))
        w=fade(.3,.92,d)
        grit=(.00512*shingle+.0192*broken+.00193*gravel)*(.273+.84*w)
        grit+=.0118*(np.abs(sheet+.341*shear)-.51)*w
        flake=fade(.09,1.4,np.abs(flutes))*(.008*broken-.00213*gravel)
        grit+=flake*fade(.71,.9,d)*fade(1.59,1.03,d)
        scars=np.maximum(scars,fade(.94,1.,d)*fade(2.,1.19,d))
        fracture=.002*flutes*np.exp(-np.square((d-1.17)/.68))*fade(1.1,1.4,d)
        depth=(r**.892)*age*(pit+rim+peak+fracture)+grit
        worn=rock*(.287+.36*w)+depth+.071*(.33+w)*background
        rock+=fade(1.92,1.,d)*(worn-rock)

    # 沿面の礫を間欠的に飛ばす。大きな窪みの底にも小さく新しい孔を置く。
    for _ in range(297):
        cx,cy=rng.uniform(51.,162.),rng.uniform(-89.,24.)
        r=.41+2.3*rng.random()**4
        block=np.flatnonzero((abs(x-cx)<r*1.65)&(abs(y-cy)<r*1.65))
        if not len(block):continue
        d=np.hypot(x[block]-cx,y[block]-cy)/r
        d*=1.+.035*broken[block]
        rock[block]+=r*rng.uniform(.183,.674)*(1.-.71*slopes[block])*(.065*np.exp(-np.square((d-1.)/.19))
                                                -.29*np.maximum(0.,1.-d*d)**1.42)
    # 小さな衝突痕は格子を走査し直さず、各地点に重なるセルの孔を求める。
    def pocks(size,active,band):
        sx=x/size+35.698
        sy=y/size+183.758
        ix,iy=np.floor(sx).astype('i'),np.floor(sy).astype('i')
        tx,ty=sx-ix,sy-iy
        sky=rng.random((5,512,512),dtype='f')
        r0,a,b,c,amplitude=sky[:,ix%512,iy%512]
        r=.09+.246*r0*r0
        u=tx-(r+(1.-2.*r)*a)
        v=ty-(r+(1.-2.*r)*b)
        rho=np.hypot(u,v)/r*(1.+.057*broken)
        active=c<active
        basin=np.maximum(0.,1.-rho**2)**1.58
        lip=np.exp(-np.square((rho-1.)/.211))
        relief=r*size*(.043*lip-.263*basin)*(.37+.65*amplitude)
        rock[active]+=relief[active]*band*(1.-.71*slopes[active])
    pocks(2.94,.214+.151*scars,.728)
    pocks(1.32,.127+.143*scars,.533)
    pocks(.684,.15+.218*scars+.096*rays,.479)
    extent=fade(34.,61.,x)*fade(174.,152.,x)*fade(-102.,-78.,y)*fade(43.,14.,y)
    points[idx,2]+=extent*(rock-background)
    verts.foreach_set('co',points.ravel())
    obj.data.update()
