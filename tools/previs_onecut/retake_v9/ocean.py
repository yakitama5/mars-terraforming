"""海面は船首から立つ波と横切る外洋の波を別に計算する。"""
import math
import bpy
import numpy as np
from mathutils import Vector
import stage as s
from clock9 import ease
from tide import modes,track,time,SPEED,level,half_beam
from rigging import deformation

FORWARD=Vector((.485,math.sqrt(1.-.485**2),0.))
RIGHT=Vector((FORWARD.y,-FORWARD.x,0.))
DISTANCE=47.


def surface(sc,close):
    m,bs,p=s.pigment("Atlantic • reflection",(.006,.016,.029),.21,.115)
    moving=s.node(m,"VectorMath",operation="ADD")
    s.feed(m,moving,0,p)
    for f in range(0,sc.frame_end+2):
        t=time(f)
        moving.inputs[1].default_value=(SPEED*t,0.,0.)
        s.key(moving.inputs[1],f,'default_value')
    world=moving.outputs[0]
    # 移動座標での波は後方へ。反射の微細な筋は船体に追随させない。
    def mad(x,a,b):
        return s.mathnode(m,'MULTIPLY_ADD',x,a,b)
    def mul(a,b):
        return s.mathnode(m,'MULTIPLY',a,b)
    def clip(v):
        return s.mathnode(m,"MINIMUM",1.,s.mathnode(m,"MAXIMUM",0.,v))
    gust=s.noise(m,s.vec(m,"MULTIPLY",world,(.75,1.19,1.)),.94,5.,.64,.28)
    ripple=s.noise(m,s.vec(m,"MULTIPLY",world,(1.2,3.2,1.)),4.43,4.,.6,.27)
    froth=s.noise(m,world,13.2,4.,.63)
    height=mad(ripple,.58,gust)
    # 斜めの反射にだけ残る風の筋。遠い波と同じ斜面に細波を重ねる。
    distance=s.node(m,'CameraData').outputs['View Distance']
    weight=clip(mad(distance,-.309,1.602)) if close else 0.
    if close:
        twist=s.noise(m,world,3.85,2.,.63,.32)
        slip=s.vec(m,"ADD",world,s.vec(m,'MULTIPLY',twist,(.066,.041,.023)))
        split=s.node(m,"SeparateXYZ")
        s.feed(m,split,0,slip)
        x,y,z=split.outputs
        u=mad(x,.875,mul(y,-.485))
        v=mad(x,.485,mul(y,.875))
        along=s.channel(m,"CombineXYZ",u,v,z)
        capillary=s.noise(m,s.vec(m,"MULTIPLY",along,(.68,2.94,1.87)),11.9,2.,.49,.27)
        short=s.noise(m,s.vec(m,"MULTIPLY",slip,(1.25,.76,1.35)),31.4,1.8,.48,.37)
        crest=mad(capillary,.265,mad(short,.092,-.1785))
        texture=clip(mad(distance,-.0125,1.56))
        far=mad(texture,.21,mul(weight,.59))
        height=mad(far,crest,height)
    s.bump(m,bs,height,.031,.78)
    s.feed(m,bs,"Specular IOR Level",.593)
    s.feed(m,bs,"IOR",1.334)
    s.feed(m,bs,"Metallic",.035)
    s.feed(m,bs,"Coat Weight",.081)
    s.feed(m,bs,"Coat Roughness",mad(weight,.017,.131))
    if close:
        s.feed(m,bs,"Coat Normal",bs.inputs["Normal"].links[0].from_socket)
    field=s.node(m,"Attribute",attribute_name="Foam").outputs['Fac']
    # 泡は波頭と船の通過跡にだけ集まり、静かな水の上に発光する斑点は残らない。
    comb=s.noise(m,s.vec(m,'MULTIPLY',world,(.47,2.83,1.86)),3.1,4.,.54,.76)
    body=mad(field,.746,mad(comb,.886,mad(froth,.97,mad(gust,.71,-1.462))))
    bubbles=clip(mul(field,2.64))
    patch=s.ramp(m,body,[(.056,(0.,)*3),(.23,(.092,)*3),(.37,(.68,)*3),(.64,(1.,)*3)])
    scum=mul(bubbles,patch)
    if close:
        # 船の近くでは泡が密な場所にも海面が小さく覗く。陰の色は周囲の光に任せる。
        current = s.vec(m,'MULTIPLY',world,(1.82, 1.01, 1.47))
        salt = s.noise(m,current,2.56,4.,.61,.68)
        bubble = s.noise(m,slip,6.11,4.,.562,.28)
        fluff = mad(salt,1.48,mad(comb,1.62,mad(bubble,.946,mad(gust,.414,-2.19))))
        membrane = s.ramp(m,fluff,[(.011,(.011,)*3),(.146,(.113,)*3),(.32,(.57,)*3),
                          (.42,(.913,)*3),(.625,(1.,)*3)])
        haze = mad(mul(bubbles,patch),.096,.011)
        seawater = mul(bubbles,mad(membrane,patch,haze))
        scum = mad(weight,s.mathnode(m,"SUBTRACT",scum,seawater),seawater)
        # 波面を滑る泡膜と、その縁でつぶれる小さな気泡。
        rim=s.grain_cell(m,slip,97.)
        lace=clip(mad(rim,-6.8,.88))
        fleck=s.noise(m,slip,86.,2.,.59,.21)
        veins=mad(lace,.33,mad(fleck,.69,.36))
        scum=mul(scum,mad(weight,mad(veins,1.,-1.),1.))
    water=s.ramp(m,gust,[(.23,(.002,.007,.015)),(.55,(.006,.016,.028)),(.76,(.016,.044,.072))])
    white=s.vec(m,"MULTIPLY",(.839,.779,.681),mad(froth,1.367,.282))
    # 浅い波頭は散乱した青が透け、基部では冷たい黒へ落ちる。
    ambient=s.vec(m,"MULTIPLY",water,mul(weight,mad(gust,1.314,.22)))
    if close:
        # 砕ける縁の水膜にも空を映す。滴の間には水の色を残す。
        drift=s.noise(m,s.vec(m,'MULTIPLY',slip,(1.14,2.1,1.17)),5.62,3.2,.64,.61)
        wind=clip(mad(drift,1.29,mad(ripple,1.44,-.66)))
        scum=mul(scum,mad(weight,mad(wind,.738,-.583),1.))
    s.feed(m,bs,"Base Color",s.channel(m,"MixRGB",scum,water,white))
    foam_light=s.vec(m,"MULTIPLY",white,mul(scum,.0031))
    s.feed(m,bs,'Emission Color',s.vec(m,"ADD",ambient,foam_light))
    s.feed(m,bs,'Emission Strength',1.)
    s.feed(m,bs,'Roughness',mad(scum,.58,mad(weight,.014,.151)))
    # 海と空の境は塩霧を通して見る。近くの波や船を混ぜず、水面からの距離で減衰。
    factor=clip(mad(distance,.00675,-.29))
    air=mul(mul(factor,factor),mad(factor,-2.,3.))
    seen=s.node(m,"LightPath").outputs["Is Camera Ray"]
    fog=s.channel(m,'Emission',(.021,.039,.075,1.) if close else (.031,.054,.092,1.),1.)
    shader=s.channel(m,'MixShader',mul(seen,air),bs.outputs[0],fog)
    output=next(n for n in m.node_tree.nodes if n.type=="OUTPUT_MATERIAL")
    s.feed(m,output,'Surface',shader)
    return m


def mesh(sc,draft,deck=False):
    # 甲板から下の近景の方が細かい。外周は水平線まで延ばす。
    n=542 if draft else 947
    def axis(a,b,count,lo,hi):
        ramp = np.linspace(0.,1.,129,dtype="f")[1:]
        extra = ramp*(b-a)/count*128
        return np.r_[(a-extra-ramp**4*lo)[::-1],np.linspace(a,b,count),b+extra+ramp**4*hi].astype("f")
    xx = axis(-55.,56.,n,178.,920.)
    yy = axis(-57.,20.,int(n*.81),45.,980.)
    if not deck:
        # レンズの鼻先を横切る数 m だけ間隔を約1.5 cmにする。
        # 境界の左右で同じ頂点を使い、水面に継ぎ目を作らない。
        def local(samples,left,right):
            weight=np.clip(np.minimum(samples-left,right-samples),0.,1.)
            k=1+np.rint(weight[:-1]*(6 if not draft else 4)).astype(int)
            index=np.r_[0,np.cumsum(k)]
            return np.interp(np.arange(index[-1]+1),index,samples).astype('f')
        xx=local(xx,-11.98,-3.68)
        yy=local(yy,-51.8,-43.4)
    x,y=np.meshgrid(xx,yy)
    z,foam=track(x,y)
    # レンズ直前を通過するうねりの背。水面上に眼を残す。
    across=RIGHT.x*x+RIGHT.y*y
    crest=FORWARD.x*x+FORWARD.y*y+DISTANCE-1.946+.178*np.sin(2.58*across)
    approach = np.exp(-np.square(crest/.884)-np.square((across-17.)/8.8))
    if not deck:
        # 岩壁のように画面を覆わず、風に押された小さな波頭を重ねる。
        cap = crest+.067*np.sin(4.71*across-.28)+.035*np.sin(11.1*across+crest*4.7)
        band = np.exp(-((cap+.236)/.112)**2)+.763*np.exp(-((cap+.611)/.062)**2)
        torn = .61+.32*np.sin(2.17*across+cap*5.61)+.15*np.sin(16.34*across-9.12*cap)
        # 砕け始める水の唇。風に直交する短い波と同じ幅で途切れさせる。
        filaments=.41*np.sin(14.35*across-9.21*cap)+.26*np.cos(7.22*across+4.1*cap)
        filaments+=.12*np.cos(37.8*across-18.53*cap+.84*np.sin(across*16.41))
        leading=cap+.052+.057*filaments
        lump=np.exp(-np.square(leading/.181))*(.31+.6*torn+.32*filaments)
        foam+=approach*(.547*band*torn+.445*lump)
        whitecap=.061*lump+.018*filaments*np.exp(-np.square(cap/.39))
    else:
        z,foam=z*0.,foam*0.
    sea=s.grid("Swell • ship frame",np.stack((x,y,z),-1),surface(sc,not deck))
    a=sea.data.attributes.new("Foam",'FLOAT','POINT')
    a.data.foreach_set('value',np.ascontiguousarray(foam,"f").ravel())
    if not deck:
        # 水平にも張り出した波頭。前面を急にし、眼の前へ崩れ落ちる。
        displacement=-.84*approach*whitecap
        height=approach*(.943+.035*band+whitecap)
        delta=np.stack((FORWARD.x*displacement,FORWARD.y*displacement,height),-1)
        deformation(sea,"Plunge",delta,lambda n:1.-ease(-9.,49.,n),sc.frame_end)
    for i,(k,h,w,a,phase) in enumerate(modes()):
        for q in [0,1]:
            az=k*x+h*y+phase+q*math.pi*.5
            orbit=.45*a*np.cos(az)/math.hypot(k,h)
            delta=np.stack((-k*orbit,-h*orbit,a*np.sin(az)),axis=-1)
            deformation(sea,f"Swell {i:02}",delta,
                        lambda n: math.cos(w*time(n+1)-q*math.pi*.5), sc.frame_end)
    if not deck:
        # 小さな風波の重なりも形状で作る。波頭の長い反射を複数の方向に散らす。
        weight=np.exp(-np.square(crest/1.69)-np.square((across-16.3)/4.7))
        for lam,a,az,offset in [(.291,.0061,-89.,.114),(.186,.00384,-49.,2.18),(.129,.00236,26.,1.67)]:
            k=math.tau/lam
            u,v=math.cos(math.radians(az)),math.sin(math.radians(az))
            phase=k*(u*x+v*y)+offset+1.25*np.sin(4.41*x-4.91*y+offset)+.76*np.sin(9.18*y+3.15*x-offset)
            w=k*u*SPEED-math.sqrt(9.81*k+.000073*k**3)
            envelope=weight*a*(1.+.51*np.sin(8.81*x+3.83*y+offset))
            for q in [0,1]:
                theta=phase+q*math.pi*.5
                orbit=.49*envelope*np.cos(theta)
                delta=np.stack((-u*orbit,-v*orbit,envelope*np.sin(theta)),axis=-1)
                deformation(sea,"Wind ripple",delta,
                            lambda n: math.cos(w*time(n+1)-q*math.pi*.5),sc.frame_end)
    return sea


def spray():
    # 飛沫は船首と舷側から湧き、後方へ飛んで水面へ戻る。
    mat,bs,_=s.pigment("Spindrift",(.76,.725,.651),0.,.34)
    s.feed(mat,bs,"Specular IOR Level",.48)
    s.feed(mat,bs,'Emission Color',(.72,.661,.606,1.))
    s.feed(mat,bs,'Emission Strength',.0038)
    rng=np.random.default_rng(927)
    n=20400
    sample=rng.uniform(size=n)
    bow=sample<.51
    aft=sample>.745
    start=np.where(bow,rng.uniform(8.52,11.81,n),
                   np.where(aft,rng.uniform(-14.31,-11.71,n),rng.uniform(-11.72,9.5,n)))
    sign=np.where(rng.uniform(size=n)<.75,-1.,1.)
    vy=rng.uniform(.2,2.59,n)
    vx=rng.uniform(.87,4.45,n)
    vz=rng.uniform(.32,5.13,n)*(bow*.519+aft*.169+.324)
    tau=2.*vz/9.81
    phase=rng.uniform(size=n)
    radius=.0026+.0271*rng.random(n)**2.44
    unit=np.array([[1.,0,0],[-.5,.87,0],[-.5,-.87,0],[0,0,1.58],[0,0,-1.58]],'f')
    base=np.array([(0,1,3),(1,2,3),(2,0,3),(1,0,4),(2,1,4),(0,2,4)],'i')
    faces=(base[None,:,:]+5*np.arange(n,dtype='i')[:,None,None]).reshape(-1,3)
    points=np.zeros((n*5,3),'f')
    mesh=bpy.data.meshes.new("Breakers")
    mesh.from_pydata(points.tolist(),[],faces.tolist())
    mesh.materials.append(mat)
    mesh.shade_smooth()
    obj=s.obj("Spray • drops",mesh)
    def setup(f):
        t=time(f)
        age=(phase+t/tau)%1.
        dt=age*tau
        kick=.79+.32*np.sin(6.2*t+start*.54)+.16*np.sin(12.42*t+2.*start)
        # 舷側に沿って後退する水膜。飛沫の寿命は鉛直速度ごとに異なる。
        x=start-dt*vx
        spread=np.maximum(half_beam(x)+.29,np.where(aft,1.43,.0))
        y=(spread+dt*vy)*sign
        crest,_=track(x,y)
        z=level(x,y,t)+crest-.076+kick*dt*(vz-4.905*dt)
        parcel=np.stack((x,y,z),-1)
        # 波頭の近くは水塊、空中では細かい粒に分かれる。シャッター中の軌道を伸ばす。
        seal=np.minimum(1.,np.sin(math.pi*age)*4.)
        size=radius*seal*kick*np.clip(1.08-.26*dt*(vz-4.905*dt),.32,1.)
        centers=parcel[:,None,:]+size[:,None,None]*unit[None,:,:]
        motion=np.stack((-vx,sign*vy,kick*(vz-9.81*dt)),-1)
        motion*=seal[:,None]*(.5/60.)
        centers[:,3,:]+=motion*np.sign(motion[:,2:3])
        centers[:,4,:]-=motion*np.sign(motion[:,2:3])
        mesh.vertices.foreach_set('co',np.ascontiguousarray(centers,'f').ravel())
        mesh.update()
    return setup


def lighting():
    s.world((.188,.345,.571),.248)
    for name,energy,elevation,angle in [('Glitter',.291,.095,3.92),('Halo',.139,.147,14.17)]:
        pos=FORWARD*60.+Vector((0.,0.,60.*elevation))
        s.light(name,'SUN',(.701,.829,1.),energy,pos,(0.,0.,0.),angle)
    s.light('Sail light','SUN',(.614,.789,1.),1.14,(31.,6.,20.),(0.,0.,6.),5.1)
    s.light('Top light','SUN',(.693,.819,1.),.37,(-4.,24.,36.),(0.,0.,6.),4.75)
    s.light("Gunwale • reflected sky","AREA",(.411,.668,.984),1420.,(-18.,-14.,6.1),
            (-8.,-2.,3.8),(16.,4.2))
    # 舷側に低い海面の返り。甲板と帆は風上の雲で一段暗い。
    s.light("Trough • rail","AREA",(.474,.665,.923),399.,(2.,-11.,1.7),
            (-1.,-4.,2.9),(13.,1.15))
    s.light('Silver edge','AREA',(.587,.746,1.),1728.,(5.,-17.,33.),(-4.,-3.,15.),(12.,14.))
    # 風上に開いた雲間から、帆と桁へ細い銀の照り返しを当てる。
    edge=s.light("Raking moon", "AREA", (.677,.813,1.), 3584.,
            (17.9,4.3,19.3),(-3.,0.,15.),(5.82,10.7))
    # 月光で縁が透ける分だけを帆に足す。海に二本目の月の道を作らない。
    canvas=bpy.data.collections.new("Canvas • moon through the cloth")
    for obj in bpy.context.scene.objects:
        if obj.name.startswith(("Course","Topsail","Mizzen • lateen","Leech","Yard","Sheet")):
            canvas.objects.link(obj)
    edge.light_linking.receiver_collection=canvas
    # 月の反射が返る側の雲の切れ目。水平線より上に細長く広がる。
    sea=bpy.context.scene.objects.get("Swell • ship frame")
    if sea is not None:
        receiver=bpy.data.collections.new("Swell • sky reflection")
        receiver.objects.link(sea)
        for name,offset,span,flux in [
                ("Crest • scattered light",(-10.,-52.2,7.2),(6.4,.69),72.),
                ("Crest • broken glint",(-5.6,-47.6,8.4),(3.7,.263),97.),
                ("Crest • windward",(-4.,-43.,6.3),(4.74,.53),195.)]:
            sky=s.light(name,"AREA",(.712,.821,1.),flux,offset,(-6.,-49.,.42),span)
            sky.data.diffuse_factor=.0
            sky.visible_diffuse=False
            sky.light_linking.receiver_collection=receiver
