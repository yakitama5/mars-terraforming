"""天文学者の接写。面の上を流れる銀髪、眉の動き、額と目尻の表皮。"""
from math import pi,sin,cos,sqrt,exp
import random
import bpy
import numpy as np
from mathutils import Vector
import stage as s
from people.features import sculpture
from clock9 import smooth

X,Y,Z=Vector((1.,0.,0.)),Vector((0.,1.,0.)),Vector((0.,0.,1.))


def smooth_vec(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)


def age(actor):
    """顔に追従する、目尻と額の小皺。皮膚だけに弱い斑点と血色を入れる。"""
    me=actor.body.data
    coords=np.empty((len(me.vertices),3),'f')
    me.vertices.foreach_get('co',coords.ravel())
    attr=me.attributes.new('skin_local','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',coords.ravel())
    mat=me.materials[0]
    bs=mat.node_tree.nodes.get("Principled BSDF")
    color=bs.inputs["Base Color"].links[0].from_socket
    original=bs.inputs["Normal"].links[0].from_socket
    p=s.channel(mat,'Attribute',attribute_name='skin_local',port=1)
    x,y,z=[s.channel(mat,'SeparateXYZ',p,port=i) for i in range(3)]
    def op(k,*values):
        return s.mathnode(mat,k,*values)
    def ma(a,b,c):
        return op('MULTIPLY_ADD',a,b,c)
    def mul(a,b):
        return op('MULTIPLY',a,b)
    def plus(a,b):
        return op('ADD',a,b)
    def scale(a):
        return op('MINIMUM',1.,op('MAXIMUM',a,.0))
    def ridge(u,factor):
        temp=op('ABSOLUTE',u)
        return op('POWER',scale(ma(temp,-factor,1.)),1.68)
    ax=op('ABSOLUTE',x)
    # 眉の内側は縦、額は横。瞼に沿って狭くなり外眼角から三方向に広がる。
    pore=s.noise(mat,p,1587.,3.8,.657,.407)
    freckles=s.noise(mat,p,437.,4.2,.587,.241)
    dust=s.noise(mat,p,131.,4.1,.644,.462)
    skin=mul(mul(scale(ma(z,14.,-21.03)),scale(ma(z,-61.,102.1))),scale(ma(y,-22.,-.82)))
    ripple=ma(freckles,.00041,ma(dust,.00242,-.00149))
    crow=mul(scale(ma(ax,166.,-7.31)),scale(ma(ax,-82.,5.675)))
    outer=ma(ax,1.,-.043)
    a=plus(plus(z,ripple),-1.5814)
    scars=0.
    for slope,off,weight in ((.12,.0018,.7),(.27,-.0012,.81),
                               (.53,-.0051,.48),(-.22,.0018,.76),(-.459,.0051,.43)):
        ray=plus(plus(a,off),mul(outer,slope))
        scars=ma(ridge(ray,1101.),weight,scars)
    fold=mul(crow,scars)
    forehead=scale(ma(ax,-65.,3.71))
    across=ma(mul(ax,ax),.893,plus(z,ripple))
    lines=.0
    for high,width,weight in ((1.6186,761.,.451),(1.6265,834.,.79),(1.632,932.,.466),
                              (1.6419,1352.,.54),(1.6473,961.,.293)):
        lines=ma(ridge(plus(across,-high),width),weight,lines)
    fold=ma(forehead,lines,fold)
    brow=mul(scale(ma(z,207.,-329.1)),scale(ma(z,-135.,218.86)))
    furrow=ma(plus(z,-1.6),-.233,plus(plus(ax,-.0073),ripple))
    fold=ma(brow,mul(ridge(furrow,610.),.887),fold)
    # 離れた画では色斑だけが残らないよう、影と明部双方の反射を同じく制御。
    f=mul(skin,fold)
    speck=s.ramp(mat,dust,[(.23,(.739,.669,.591)),(.397,(.946,.881,.832)),
       (.508,(1.046,.987,.964)),(.664,(1.,1.026,1.047)),(.76,(.838,.714,.612))])
    dye=s.vec(mat,'MULTIPLY',speck,ma(freckles,.238,.878))
    grain=s.vec(mat,'ADD',s.vec(mat,'MULTIPLY',s.vec(mat,'SUBTRACT',dye,(1.,1.,1.)),skin),(1.,1.,1.))
    s.feed(mat,bs,'Base Color',s.vec(mat,'MULTIPLY',color,
        s.vec(mat,'MULTIPLY',grain,ma(f,-.429,1.))))
    bump=s.node(mat,'Bump')
    s.feed(mat,bump,'Normal',original)
    s.feed(mat,bump,'Height',ma(fold,-1.14,ma(dust,.264,ma(freckles,.651,pore))))
    s.feed(mat,bump,'Strength',mul(skin,.724))
    s.feed(mat,bump,'Distance',.000464)
    s.feed(mat,bs,'Normal',bump.outputs[0])


def fibres(name,paths,root,pigments):
    """1つのメッシュにまとめた、根元から先まで先細の毛束。"""
    if not paths:return None
    radius,shades,paths=zip(*paths)
    p=np.asarray(paths,dtype='f')
    count,steps=p.shape[:2]
    t=np.linspace(0.,1.,steps,dtype="f")
    v=np.gradient(p,axis=1)
    def normal(q):
        return q/np.maximum(1.e-10,np.linalg.norm(q,axis=-1,keepdims=True))
    v=normal(v)
    u=normal(np.cross(v,np.array((.606,.117,.785),dtype='f')))
    w=np.cross(v,u)
    r=np.array(radius,'f')[:,None,None]*(1.-.971*t[None,:,None]**1.44)
    x=u*r
    y=w*r
    tri=np.stack((x,-.5*x+.8660254*y,-.5*x-.8660254*y),axis=2)+p[:,:,None,:]
    corners=np.arange(count*steps*3,dtype='i').reshape(count,steps,3)[:,:-1]
    along=np.roll(corners,-1,axis=-1)
    order=np.stack((corners,along,along+3,corners+3),axis=-1)
    me=bpy.data.meshes.new(name)
    me.vertices.add(tri.size//3)
    me.vertices.foreach_set('co',np.ascontiguousarray(tri).ravel())
    me.loops.add(order.size)
    me.loops.foreach_set('vertex_index',order.ravel())
    me.polygons.add(order.size//4)
    me.polygons.foreach_set('loop_start',np.arange(0,order.size,4,dtype='i'))
    me.polygons.foreach_set('use_smooth',np.ones(order.size//4,dtype=bool))
    for mat in pigments:me.materials.append(mat)
    me.polygons.foreach_set('material_index',np.repeat(np.asarray(shades,'i'),(steps-1)*3))
    me.update()
    return s.obj(name,me,parent=root)


def silver_coverage(actor):
    """8Kの原型の毛際から植毛の密度を作る。撮影する画像とUVはそのまま。"""
    if hasattr(actor,'temple_coverage'):
        return actor.temple_coverage
    mesh=actor.body.data
    source,=[n.image for n in mesh.materials[0].node_tree.nodes
             if n.type=='TEX_IMAGE' and n.image and list(n.image.size)==[8192,8192]]
    # 一時的に縮小した色で、毛と色ムラのある皮膚の境目を滑らかにする。
    proxy=source.copy()
    try:
        size=1024
        proxy.scale(size,size)
        pixels=np.empty((size,size,4),'f')
        proxy.pixels.foreach_get(pixels.ravel())
    finally:
        bpy.data.images.remove(proxy)
    uv=np.empty((len(mesh.loops),2),'f')
    mesh.uv_layers.active.uv.foreach_get("vector",uv.ravel())
    i,j=np.floor((uv%1.)*size).astype(int).T
    rgb=pixels[j,i,:3]
    start=np.empty(len(mesh.polygons),'i')
    mesh.polygons.foreach_get("loop_start",start)
    r,g,b=np.add.reduceat(rgb,start,axis=0).T
    actor.temple_coverage=smooth_vec(.228,.121,(r-b)/np.maximum(.001,r+b))
    return actor.temple_coverage


def locks(actor,tree,rng,materials):
    # ガイドは8Kの原型に沿わせる。耳と鼻、唇の範囲は別に切る。
    paths=[]
    grey=silver_coverage(actor)
    def item(point,elt,sign,coverage):
        x,y,z=point
        if elt=='temple':
            d=Vector((0.,1.,-.34+.16*sin(203.*z+26.*y)))
            d.z+=rng.gauss(-.13,.134)
            d.x=rng.gauss(.0,.081)-sign*.131
            length=rng.uniform(.017,.039)
        elif elt=='beard':
            d=Vector((-.114*sign,-.119+rng.gauss(.0,.18),-1.))
            d.x+=.158*sin(x*391.+y*180.)+rng.gauss(.0,.148)
            length=rng.uniform(.009,.026)
        elif elt=='moustache':
            d=Vector((sign,.24,-.353-.53*rng.random()))
            length=rng.uniform(.008,.019)
        else:
            d=Vector((-.16+rng.gauss(0.,.16),1.,.691 if y<-.023 else -.14))
            length=rng.uniform(.017,.038)
        scalp=elt in ('head','temple')
        if scalp:
            # 髪と肌が混ざる場所は毛足を短くし、根元から耳の後ろへ流す。
            length*=.23+.704*coverage
            if elt=='temple':
                d.z+=.274*smooth(1.593,1.661,z)
        d.normalize()
        angle=rng.uniform(-pi,pi)
        start=Vector(point)
        tuft=[]
        alt=rng.uniform(.0003,.00199)
        reach=rng.uniform(.0002,.00186)
        for k in range(7):
            t=k/6.
            p=start+length*t*d
            h,n,fi,distance=tree.find_nearest(p)
            if scalp and (fi is None or grey[fi]<.049):return
            if h is None or distance>.024:return
            if elt=="head" and h.y<-.1 and h.z<1.676:return
            if (h-start).length>length*1.51:return
            if k==6 and (h-start).length<.003:return
            noise=.000238*sin(t*8.4+angle)
            lift=alt*sin(pi*t)+noise+t*reach-.000383*(1.-t)**6
            if elt=='beard' and h.z<1.441:lift+=t*.0034
            if scalp:
                lift*=.39+.582*coverage
                if tuft and (h-Vector(tuft[-1])).length>.0021+length*.25:return
            tuft.append(tuple(h+lift*n))
        shade=rng.choices(range(5),weights=[.162,.253,.258,.234,.093])[0]
        if elt in ('temple','head') and shade==4 and rng.random()<.46:shade=2
        width=rng.uniform(.000064,.000133)
        if scalp:
            width*=.35+.563*coverage
            if coverage<.6:shade=min(2,shade)
        paths.append((width,shade,tuft))

    data=actor.body.data.vertices
    v=np.empty((len(data),3),'f')
    data.foreach_get('co',v.ravel())
    x,y,z=v.T
    ax=np.abs(x)
    selection=[
        ('temple',(ax>.065)&(y>-.079)&(y<.077)&
            (z>1.57+.031*(y<.004)+.013*(y<-.053))&(z<1.677),4317),
        ('head',(y>-.103)&(z>=1.677),2156),
        ('beard',(y<-.072)&(ax<.077)&(z>1.427)&(z<1.493),2892),
        ('beard',(ax>.059)&(y>-.114)&(y<-.036)&(z>1.493)&(z<1.538+.041*(y>-.068)),1333),
        ('moustache',(ax<.039)&(y<-.124)&(z>1.504)&(z<1.518),667)]
    for part,mask,count in selection:
        candidates=np.flatnonzero(mask)
        if not len(candidates):continue
        for index in rng.choices(candidates,k=count):
            origin=Vector(v[index])
            jitter=Vector((rng.gauss(0.,.0023),rng.gauss(0.,.0022),rng.gauss(0.,.0024)))
            root,_,face,_=tree.find_nearest(origin+jitter)
            coverage=float(grey[face]) if part in ('head','temple') else 1.
            if coverage>.067:item(root,part,-1. if root.x<0. else 1.,coverage)
    return fibres("Hair • silver",paths,actor.face.root,materials)


def brows(actor,tree,rng,materials):
    result=[]
    for sign in (-1.,1.):
        for _ in range(369):
            start=rng.uniform(.011,.054)
            a=(start-.034)/.023
            z=1.6021-.0051*a*a+.0031*a+rng.gauss(0.,.00199)
            vx=rng.uniform(.0045,.0126)
            vz=rng.uniform(.0012,.00431)-.00416*a
            pts=[]
            for k in range(7):
                t=k/6.
                x=sign*(start+t*vx)
                h=z+t*vz-.00279*t*t
                p=tree.ray_cast((x,-.5,h),(0.,1.,0.))[0]
                if p is None:break
                pts.append((x,p.y+.00028*(1.-t)**7-.00157*sin(t*2.25),h))
            if len(pts)==7:result.append((rng.uniform(.000068,.000162),rng.choices(
                   range(5),weights=[.512,.326,.097,.055,.01])[0],pts))
    return fibres("Brow • lashes",result,actor.face.root,materials)




def lift(mesh):
    """目尻と眉頭の高さを独立に変える。眉とその下の表皮は同じ変形。"""
    data=mesh.data
    base=np.empty((len(data.vertices),3),'f')
    data.vertices.foreach_get('co',base.ravel())
    x,y,z=base.T
    front=smooth_vec(-.071,-.111,y)
    a=np.abs(x)
    temple=smooth_vec(.073,.047,a)*front
    forehead=smooth_vec(1.587,1.598,z)*smooth_vec(1.657,1.613,z)
    pressure=np.exp(-np.square((a-.022)/.029))
    p=forehead*temple
    mesh.shape_key_add(name="Relaxed")
    keys=[]
    for k in range(2):
        frame=base.copy()
        frame[:,2]+=p*((.00232+.00347*pressure) if k else (-.00026-.00147*pressure))
        frame[:,0]+=p*np.sign(x)*((.00054*pressure) if k else (-.00171*pressure))
        frame[:,1]+=p*(-.00058 if k else -.00083)
        key=mesh.shape_key_add(name="Discovery" if k else "Inspect",from_mix=False)
        key.data.foreach_set('co',frame.ravel())
        keys.append(key)
    return keys


class Elder:
    def __init__(self,actor):
        if actor.person!='astronomer' or actor.face is None:
            raise ValueError('天文学者の顔が必要')
        tree=sculpture(actor.body)
        rng=random.Random(8382)
        age(actor)
        materials=[]
        for k,grey in enumerate((.047,.102,.179,.295,.451)):
            tint=(1.14,.894,.747) if k<2 else (1.078,.994,.913)
            mat,bs,p=s.pigment('Silver • %d'%k,tuple(grey*v for v in tint),rough=.557)
            s.feed(mat,bs,'Sheen Weight',.241)
            s.feed(mat,bs,'Specular IOR Level',.233)
            materials.append(mat)
        self.hair=locks(actor,tree,rng,materials)
        self.brows=brows(actor,tree,rng,materials)
        self.keys=[lift(actor.body),lift(self.brows)]
        self.actor=actor
        # 閉眼時の睫毛側を約1 mm手前へ出し、生成原型の白目が隙間からのぞくのを防ぐ。
        for eye in actor.face.eyes:
            for k,(blink,wide) in enumerate(eye.keys):
                for i,vertex in enumerate(blink.data):
                    v,u=divmod(i,73)
                    t=max(.0,1.-((u-36.)/36.)**2)
                    if k==0:
                        vertex.co.y+=.00096*t
                    else:
                        f=v if k==1 else 13-v
                        a=exp(-.118*f*f)*sqrt(t)
                        vertex.co.y-=a*(.001169 if k==1 else .000748)
                        vertex.co.z+=a*(-.001117 if k==1 else .000479)
        # 窓を映す点だけは共通の瞼に落ちる影に埋もれないようにする。
        eyes=bpy.data.collections.new("Catchlight • irises")
        surfaces=[ob for ob in actor.face.root.children if ob.name.startswith("Sclera")]
        for eye in surfaces:
            eyes.objects.link(eye)
            m=eye.data.materials[0]
            lobe=next(n for n in m.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
            s.feed(m,lobe,'Specular IOR Level',.262)
            s.feed(m,lobe,'Coat Weight',.21)
            s.feed(m,lobe,'Coat Roughness',.094)
        if surfaces:
            lamp=s.light("Catchlight • high casement","AREA",(.667,.809,1.),.425,
                  (-.181,-.331,1.665),(-.013,-.13,1.585),(.034,.047))
            lamp.parent=actor.face.root
            lamp.visible_diffuse=False
            lamp.visible_shadow=False
            lamp.data.use_shadow=False
            lamp.light_linking.receiver_collection=eyes
            lamp.data.shape="ELLIPSE"

    def play(self,g,concentration,wonder):
        for tense,lifted in self.keys:
            tense.value=max(0.,min(1.,concentration))
            lifted.value=max(0.,min(1.,wonder))
            if g is not None:
                s.key(tense,g,'value')
                s.key(lifted,g,'value')
