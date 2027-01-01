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
    before=points[:,2].copy()
    pitted(points)
    # 改訂1で日の出を受けた中央峰は斜面の根を保ち、極端に高い頂部だけを丸める。
    crown=np.flatnonzero((np.abs(points[:,0])<29.)&(np.abs(points[:,1])<29.))
    tx,ty,tz=points[crown].T
    excess=tz-R-1.16
    soft=.5*(excess+np.hypot(.616,excess))
    points[crown,2]-=.673*soft*fade(27.,8.,np.hypot(tx,ty*1.14))
    idx=np.flatnonzero((points[:,0]>33.) & (points[:,0]<197.) &
                       (points[:,1]>-132.) & (points[:,1]<44.))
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
    for n,(cx,cy,r,age,phase) in enumerate(BASINS):
        u,v=(x-cx)/r,(y-cy)/r
        bearing=np.arctan2(v,u)+phase
        radial=np.hypot(u,v)
        split=np.sin(5.*bearing+.9)+.46*np.cos(9.*bearing+phase)
        shore=1.+.015*split+.0157*np.sin(3.*bearing)+.0061*broken+.0053*shear
        # 折れた内壁と溶岩の流入で輪郭と段差の年代を分ける。
        warp=(.015,.038,.024,.031,.026,.046)[n]
        shore+=warp*(np.cos(2.*bearing+.542)+.536*np.sin(7.*bearing+.375*split))
        d=radial*shore
        fan=np.cos(bearing*21.+phase-radial*1.4+1.3*broken)+.47*np.sin(43.*bearing-radial*3.+broken)
        flutes=fan+.26*np.cos(108.*bearing+3.4*broken)
        # 斜面の崩落を3つの高さに分け、頂から平原へ非対称に拡げる。
        dip=.0166*np.sin(6.*bearing+phase)+.00954*sheet
        slump=fade(.26,1.4,shear+.59*split)*.042
        t=d+.0071*np.sin(13.*bearing)+.00173*fan+.0042*broken
        # 斜交する断層ごとに斜面が別の高さに滑落する。火口の中心から伸びる筋と分ける。
        ledge=x*.693-y*.721+.174*sheet+.065*broken
        scarp=fade(-.29,.24,np.sin(ledge*1.876+.71*shear+.416*sheet))
        scarp*=fade(-.31,.31,shear+.29*broken+.118*shingle)
        slump+=.0183*scarp
        below=t+dip+slump
        mid=t-.66*dip+slump*.83
        upper=t-.007*broken+.0084*sheet+.28*slump
        pit=-.043*(1.-fade(.46,.994,t))-.039*(1.-fade(.578,.638,below))
        pit-=.048*(1.-fade(.719,.762,mid))+.036*(1.-fade(.872,.923,upper))
        # 主孔は片側が崩落。古い孔の内側は砕屑物に埋まり、隅にだけ露岩を残す。
        fault=np.sin(3.*bearing+.658*sheet)+.56*np.sin(8.*bearing+.349*shear)
        slide=fade(-.218,1.19,fault+.43*split)
        talus=fade(-.22,1.57,.63*split+.885*sheet+.34*broken)
        groove=.047*slide+.021*talus
        small=t+groove+.026*split-.0093*sheet
        if n==0:
            rel=.114+.583*slide+.064*talus
            loose=-.114*fade(1.,.521,small)-.05*fade(.91,.805,mid+groove)
        elif n==1:
            rel=.667+.309*slide
            loose=-.081*fade(1.018,.642,t+.016*shear)-.035*fade(.91,.82,small)
            loose+=.014*talus*fade(.896,.477,d)
        else:
            rel=.97 if n in (2,3,5) else .64+.337*slide
            loose=-.169*np.maximum(0.,1.-np.square(t+.011*split))**1.43
            if n==4:
                rel=.271+.431*slide
                loose=.66*loose-.059*fade(.869,.591,small)
        pit+=rel*(loose-pit)
        # 極座標の崩落量を中心まで持ち込むと、同じ頂点に方位ごとの高さが集まる。
        # いずれの孔も床では直交座標で標高を決め、方位成分を内壁の裾で消す。
        low=(-.164,-.122,-.169,-.169,-.168,-.169)[n]
        spread=(.39,.463,.17,.14,.26,.18)[n]
        floor=low+.00142*sheet+.00089*shear+.00117*broken
        floor+=.00287*u-.00093*v+.0134*radial**2
        pit=floor+fade(spread-.129,spread+.132,radial)*(pit-floor)
        wall=fade(.4,.73,d)*fade(1.073,.938,d)
        slopes=np.maximum(slopes,wall)
        # 上縁の一部から内壁へ落ちた土砂。流れ始めの窪みと末端の舌状堆積。
        gully=1.51*np.sin(9.*bearing+phase+.84*t)+.46*np.sin(17.*bearing+t)+.36*sheet
        debris=fade(.21,1.84,gully+.16*flutes)
        pit+=debris*(.023*np.exp(-np.square((d-.632)/.132))
                    -.0137*np.exp(-np.square((d-.973)/.114)))
        trough=np.sin(bearing*53.+.683*broken+1.2*sheet+.16*shingle)
        striae=.46*flutes+.276*trough+.21*np.sin(113.*bearing+1.6*broken+.74*shear)
        pit+=.00172*striae*wall+.0136*wall*(talus-.5)
        # 古い岩棚は一部を残して崩す。残った段と新しい切断面の間に不連続な影を作る。
        thrown=fade(.16,.784,broken-.33*sheet+.136*wings)
        bench=.792+.042*shear+.018*sheet+.029*scarp-.016*thrown
        face=fade(bench-.027,bench+.013,t)*fade(bench+.101,bench+.021,t)
        pit+=.0238*face*fade(-.018,.453,scarp+.58*thrown)*wall
        pit-=.00534*fade(.281,.712,shingle+.21*gravel)*wall*thrown
        pit+=.00576*fade(.723,.836,small)*wall*(.336+.84*slide)
        pit-=.0174*slide*np.exp(-np.square((t-1.02)/.18))
        crown=np.exp(-np.square((t-.995)/.074))
        apron=np.exp(-np.square((t-1.015)/.319))*fade(.89,1.,t)
        rim=.0287*crown+.0246*apron
        rim*=1.+.229*np.cos(4.*bearing)+.094*broken+.0198*flutes+.0223*wings+.115*sheet
        peak=np.exp(-((u+.133)**2/.023+(v-.01)**2/.057))
        peak+=.68*np.exp(-((u-.054)**2/.036+(v+.089)**2/.016))
        peak*=.069+.0098*broken+.0019*shingle
        peak-=.014*fade(-.24,.74,shear)*np.exp(-np.square((v+.07+.42*u)/.037)-np.square(u/.24))
        # 盆地ごとに反跳峰を変える。手前だけ鋭い複峰と、そこから伸びる岩稜。
        if n==0:
            peak*=1.216
            peak+=.049*np.exp(-np.square((v+.049+.314*u+.018*broken)/.043)-np.square((u-.124)/.21))
            peak+=.032*np.exp(-np.square((v+.223+.5*u)/.069)-np.square((u+.206)/.053))
        else:
            peak*=.538 if n==1 else .398 if n==4 else .04
            if n==1:
                peak+=.0191*np.exp(-np.square((u-.151+.52*v)/.087)-np.square((v-.018)/.127))
                peak+=.0061*sheet*fade(.36,.18,radial)
        w=fade(.3,.92,d)
        grit=(.00512*shingle+.0192*broken+.00193*gravel)*(.273+.84*w)
        grit+=.0118*(np.abs(sheet+.341*shear)-.51)*w
        flake=fade(.09,1.4,np.abs(flutes))*(.008*broken-.00213*gravel)
        grit+=flake*fade(.71,.9,d)*fade(1.59,1.03,d)
        scars=np.maximum(scars,fade(.94,1.,d)*fade(2.,1.19,d))
        fracture=.002*flutes*np.exp(-np.square((d-1.17)/.68))*fade(1.1,1.4,d)
        skirt=fade(.94,1.08,d)*fade(1.72,1.16,d)
        shards=fade(1.016,2.13,fan+.811*shear+.219*shingle)*fade(-.178,.97,sheet)
        stone=np.maximum(.0,broken+.17*shingle-.63)
        rim+=skirt*(.0023*shards+.0053*stone)
        rim*=1.+.28*slide-.431*talus
        rim*=fade(.21,.79,radial)
        depth=(r**.892)*age*(pit+rim+peak+fracture)+grit
        bed=fade(.14,.72,radial)
        worn=rock*(.067+.22*bed+.36*w)+depth+.071*(.33+w)*background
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
    pocks(.684,.18+.218*scars+.096*rays,.497)
    pocks(.513,.148+.111*scars,.429)
    # 地平線へ向いたときの足元と東側の丘。平原に重なる小孔も立体で刻む。
    apron=fade(-76.,-94.,y)+fade(127.,159.,x)
    pocks(6.97,np.minimum(.61,.052+.512*apron),.804)
    pocks(2.04,np.minimum(.48,.07+.387*apron),.811)
    # 成層した斜面・外縁の砕けた岩塊。各セルで回転と縦横比を変えた角礫を置き、
    # 照明の向きに応じた短い接地影を本当の起伏で作る。格子より小さい粒は法線で表す。
    def blocks(size,seed,scale):
        apron=fade(.122,.53,broken+.14*shingle)
        use=np.flatnonzero((slopes+.672*scars+.251*rays+.32*apron+.237*fade(-78.,-93.,y))>.143)
        if not len(use):
            return
        u=(.876*x[use]+.482*y[use]+.043*broken[use])/size+seed
        v=(.876*y[use]-.482*x[use]+.03*shingle[use])/size+.41*seed
        i,j=np.floor(u).astype("i"),np.floor(v).astype("i")
        field=np.random.default_rng(seed).random((8,256,256),dtype='f')
        a,b,c,p,q,r,m,f=field[:,i%256,j%256]
        w=.428+.23*sheet[use]+.153*broken[use]+.218*shingle[use]
        u,v=u-i-.24-.52*a,v-j-.24-.52*b
        az=q*3.14159
        dx=(u*np.cos(az)-v*np.sin(az))/(.096+.123*r)
        dy=(u*np.sin(az)+v*np.cos(az))/(.132+.123*p)
        rho=np.power(np.abs(dx)**3.6+np.abs(dy)**3.6,1./3.6)
        chip=fade(1.12,.62,rho+.176*gravel[use])*fade(1.33,.47,dx*.7+dy*.71)
        slab=.52+np.minimum(.4,.266*dx-.169*dy+.131*gravel[use])
        mass=fade(.143,.51,w-c+.181)*(.29+.711*f)*scale*size
        weight=.037+.087*slopes[use]+.043*scars[use]+.019*apron[use]+.027*fade(-76.,-99.,y[use])
        rock[use]+=chip*slab*weight*mass*(.65+.593*m)
    blocks(.944,5087,.976)
    blocks(.488,2767,.818)
    extent=fade(34.,61.,x)*fade(196.,173.,x)*fade(-131.,-104.,y)*fade(43.,14.,y)
    points[idx,2]+=extent*(rock-background)
    retreat(obj,points[:,2]-before)


def retreat(obj,height):
    """距離に応じた起伏。既存の標高を基底にして近景の変位だけを立体で反映。"""
    import bpy
    attr=obj.data.attributes.new("Highland detail (km)",'FLOAT','POINT')
    attr.data.foreach_set('value',np.ascontiguousarray(height))
    graph=bpy.data.node_groups.new("Approach • highland detail","GeometryNodeTree")
    for direction in ('INPUT','OUTPUT'):
        graph.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
    data=graph.nodes.new('GeometryNodeInputNamedAttribute')
    data.data_type='FLOAT'
    data.inputs['Name'].default_value=attr.name
    scale=graph.nodes.new('ShaderNodeMath')
    scale.operation='MULTIPLY'
    axis=graph.nodes.new('ShaderNodeCombineXYZ')
    move=graph.nodes.new('GeometryNodeSetPosition')
    source=graph.nodes.new('NodeGroupInput')
    out=graph.nodes.new('NodeGroupOutput')
    for node,xy in zip((data,scale,axis,source,move,out),
                       ((-630,-205),(-425,-211),(-186,-164),(-186,106),(89,76),(340,75))):
        node.location=xy
    connect=graph.links.new
    connect(source.outputs[0],move.inputs['Geometry'])
    connect(data.outputs['Attribute'],scale.inputs[0])
    connect(scale.outputs[0],axis.inputs['Z'])
    connect(axis.outputs[0],move.inputs['Offset'])
    connect(move.outputs['Geometry'],out.inputs[0])
    obj.modifiers.new("Optical resolution",'NODES').node_group=graph
    # 近景の彫りを引きと共に基底に戻す。昼夜境界線・クレーター位置・視差は同じ。
    strength=scale.inputs[1]
    for g in range(2346,2373):
        strength.default_value=float(fade(2369.,2349.,g))
        strength.keyframe_insert(data_path='default_value',frame=g)
    obj.data.update()
