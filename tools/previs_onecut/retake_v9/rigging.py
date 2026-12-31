"""帆幅に沿う帆布と縫い代、三つ打ち綱。索のねじれと帆の UV は素材に固定。"""
import math
import numpy as np
from mathutils import Vector

import stage as s
import craft as c
from clock9 import INPUT, check,sha,load


def bind_uv(o, warp, weft):
    data = o.data
    uv = data.uv_layers.new(name="Flax")
    index = np.empty(len(data.loops), dtype="i")
    data.loops.foreach_get('vertex_index',index)
    coords = np.column_stack((warp.ravel(),weft.ravel())).astype("f")
    uv.data.foreach_set('uv', np.ascontiguousarray(coords[index]).ravel())


def deformation(o, name, delta, weight, end):
    if not o.data.shape_keys:
        o.shape_key_add(name="Loft")
    sk = o.shape_key_add(name=name,from_mix=False)
    sk.slider_min,sk.slider_max = -2.,2.
    initial = np.empty(len(o.data.vertices)*3,dtype="f")
    o.data.vertices.foreach_get('co',initial)
    sk.data.foreach_set('co',initial+np.ascontiguousarray(delta,dtype="f").ravel())
    for f in range(0,end+2):
        sk.value = weight(f-1)
        s.key(sk,f,'value')
    return sk


def canvas(close=False, patch=False, tone=1., transmission=0.):
    mat,bs,_ = s.pigment("Linen • doubled hem" if patch else "Linen • amber flax")
    uv = s.node(mat,"TexCoord").outputs["UV"]
    def mul(a,b):
        return s.mathnode(mat,"MULTIPLY",a,b)
    def add(a,b):
        return s.mathnode(mat,"ADD",a,b)
    def dist(a,scale):
        return s.mathnode(mat,"ABSOLUTE",s.mathnode(mat,"PINGPONG",a,scale))
    u,v,_ = s.node(mat,"SeparateXYZ").outputs
    s.feed(mat,u.node,0,uv)
    width = .486
    wet = s.noise(mat,uv,.72,5.,.62,.175)
    long = s.noise(mat,s.vec(mat,"MULTIPLY",uv,(8.6,1.,1.)),2.7,6.,.64,.22)
    sh = add(mul(u,1.),mul(long,.003))
    side = dist(sh,width*.5)
    bolt = s.mathnode(mat,"FLOOR",mul(sh,1./width))
    odd = s.mathnode(mat,"FLOORED_MODULO",bolt,2.)
    joint = s.mathnode(mat,"LESS_THAN",side,.005 if close else .010)
    piping = s.mathnode(mat,"LESS_THAN",dist(add(side,.0031),width*.5),.0047)
    # 丈方向に連続する汚れは裾に限り、広い面では帆布の一反ごとの差を残す。
    panel = s.mathnode(mat, 'SINE', add(mul(bolt,2.81),.91))
    density = add(.503,add(mul(panel,.012),mul(odd,.012)))
    density = add(density,add(mul(add(long,-.5),.059),mul(add(wet,-.5),.253)))
    if close:
        weft=s.noise(mat,s.vec(mat,'MULTIPLY',uv,(1.,12.,1.)),2.94,4.7,.64,.36)
        density=add(density,add(mul(long,-.032),mul(weft,.038)))
    density = add(density,mul(joint,-.026 if close else -.066))
    if close:
        # 風の側から染み込んだ塩、縫い代の油染み、丈方向にくたびれた麻糸。
        # 透かした光の中でも、色と繊維の厚さに同じむらが見えるようにする。
        staple=s.noise(mat,s.vec(mat,"MULTIPLY",uv,(6.3,1.,.7)),7.64,5.32,.62,.362)
        cloud=s.noise(mat,uv,5.12,5.8,.643,.478)
        grain=s.noise(mat,uv,32.17,4.4,.668,.293)
        worn=s.ramp(mat,cloud,[(.16,(.24,)*3),(.31,(.47,)*3),(.435,(.927,)*3),
                               (.56,(1.021,)*3),(.77,(1.27,)*3)])
        wear=s.mathnode(mat,"MAXIMUM",0.,add(1.,mul(side,-17.8)))
        oil=mul(wear,add(.043,mul(staple,.39)))
        dirt=add(add(mul(add(grain,-.5),.162),mul(add(staple,-.5),.151)),mul(add(worn,-1.),.137))
        dirt=add(dirt,mul(oil,-.29))
        density=add(density,add(dirt,mul(add(wet,-.54),.144)))
        turn = s.mathnode(mat, 'LESS_THAN',side,.016)
        # 二重になった麻布と間隔の不揃いな縫糸を並べる。
        lay=s.noise(mat,uv,39.,3.56,.58,.231)
        pull=s.noise(mat,uv,118.,2.21,.634,.17)
        bias=add(mul(odd,.0059),add(mul(lay,.018),mul(long,.0071)))
        span=dist(add(v,bias),.00752)
        pinch=dist(add(side,add(-.0127,mul(lay,.0036))),width*.5)
        stitch=s.mathnode(mat,"LESS_THAN",span,add(.00231,mul(pull,.00407)))
        needle=s.mathnode(mat,"LESS_THAN",pinch,add(.000896,mul(pull,.001927)))
        seam=mul(stitch,needle)
        # 針穴に糸が沈む凹みと、周囲の引きつれは布の表裏で共有する。
        holes=s.mathnode(mat,"LESS_THAN",add(mul(span,span),mul(pinch,pinch)),.00000524)
        pucker=s.mathnode(mat,"MAXIMUM",add(1.,mul(pinch,-119.)),0.)
        tens=s.mathnode(mat,"SINE",add(mul(v,483.),mul(lay,5.4)))
        wrinkle=mul(pucker,add(mul(tens,.191),mul(holes,-.493)))
        density=add(density,add(mul(turn,-.074),mul(seam,add(.084,mul(pull,.237)))))
        density=add(density,add(mul(wrinkle,.087),mul(holes,-.138)))
    if not close:
        head = s.mathnode(mat,"LESS_THAN",v,.18)
        density = add(density,mul(head,-.097))
    if patch:
        density = add(density,-.18)
    color = s.ramp(mat,density,[(.05,(.047,.031,.018)),(.30,(.19,.137,.087)),
              (.5,(.391,.323,.234)),(.69,(.612,.542,.419)),(.89,(.72,.661,.547))])
    height = add(mul(long,.097),add(mul(joint,.158 if close else .313),mul(piping,.118 if close else .17)))
    if close:
        # 帆桁の傾斜で斜めに見える横糸を経糸の下へ一本ずつ交互に通す。
        # 布の変形に応じてテクスチャと同じ UV 位置から透過と法線を求める。
        lint = s.noise(mat,uv,1420.,2.,.57,.19)
        shift = s.noise(mat,uv,34.,3.,.57,.093)
        fuzz = s.noise(mat,uv,241.,3.,.63,.24)
        def wave(phase):
            return s.mathnode(mat,"COSINE",phase)
        a = add(mul(u,1381.),add(mul(shift,1.35),mul(fuzz,.578)))
        b = add(mul(add(v,mul(u,.593)),1285.),add(mul(long,1.84),mul(fuzz,.656)))
        knot = mul(wave(a),wave(b))
        thread = add(.5,mul(.5,knot))
        warp = add(.5,mul(wave(mul(a,2.)),.5))
        weft_curve = add(.5,mul(wave(mul(b,2.)),.5))
        crown = add(mul(thread,warp),mul(add(1.,mul(thread,-1.)),weft_curve))
        crossing = mul(add(1.,mul(warp,-1.)),add(1.,mul(weft_curve,-1.)))
        texture = add(mul(crown,.415),add(mul(fuzz,.16),mul(lint,.34)))
        height = add(add(height,texture),add(mul(weft,.053),add(mul(long,-.053),add(mul(seam,.196),wrinkle))))
        dye = add(.672,add(mul(texture,.72),mul(knot,.083)))
        color = s.vec(mat,"MULTIPLY",color,dye)
    flax = INPUT/"flax.png"
    meta = load(flax.with_suffix(".json"))
    check(sha(flax)==meta["sha256"],"帆布")
    sheet = s.image(mat,flax,s.vec(mat,'MULTIPLY',uv,(1./meta['period'],)*3),True,'REPEAT')
    if close:
        # 塩と縫い代を残し、古い荒い擦過傷は近接の織りに重ね過ぎない。
        sheet = add(.397,mul(sheet,.321))
    color = s.vec(mat,"MULTIPLY",color,mul(sheet,(1.46 if close else 1.51)*tone))
    height = add(height,mul(sheet,.59 if close else .286))
    s.feed(mat,bs,'Base Color',color)
    s.feed(mat,bs,'Roughness',.81)
    s.feed(mat,bs,'Sheen Weight',.215)
    s.feed(mat,bs,'Sheen Roughness',.74)
    s.bump(mat,bs,height,.000832 if close else .0039,.58)
    light = s.node(mat,"BsdfTranslucent")
    s.feed(mat,light,'Color',color)
    s.feed(mat,light,'Normal',bs.inputs['Normal'].links[0].from_socket)
    trans = (.53 if close else .46)+transmission
    amount = mul(trans,add(1.,mul(joint,-.13 if close else -.62)))
    if close:
        amount = mul(amount,add(.873,mul(crossing,.53)))
        amount = mul(amount,add(1.,mul(turn,-.341)))
        thickness=s.mathnode(mat,"MAXIMUM",.4,add(1.,mul(dirt,.563)))
        amount = s.mathnode(mat,"MINIMUM",.948,mul(amount,thickness))
    if patch:
        amount = .08
    combined = s.channel(mat,"MixShader", amount,bs.outputs[0],light.outputs[0])
    out = next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
    s.feed(mat,out,'Surface',combined)
    return mat


def hemp(bright=1.,coarse=False):
    mat,bs,p = s.pigment("Spun yarn • tar", rough=.72)
    warp = s.noise(mat,p,96. if coarse else 207.,5.,.65,.28)
    hairs = s.noise(mat,p,770.,3.,.69,.31)
    k = s.mathnode(mat,"MULTIPLY_ADD",warp,.59, s.mathnode(mat,"MULTIPLY",hairs,.41))
    color = s.ramp(mat,k,[(.20,(.016,.009,.006)),(.36,(.058,.035,.016)),
                  (.54,(.14,.092,.046)),(.75,(.42,.267,.123)),(.89,(.66,.49,.29))])
    s.feed(mat,bs,'Base Color',s.vec(mat,"MULTIPLY",color,(bright,)*3))
    s.feed(mat,bs,'Sheen Weight',.34)
    s.feed(mat,bs,'Sheen Roughness',.58)
    s.bump(mat,bs,hairs,.0027,.56)
    return mat


def cable(name,a,b,r,mat,parent=None,fray=False):
    a, b = Vector(a),Vector(b)
    d = (b-a).length
    group = c.align(s.obj(name,None,parent),a,b)
    pitch = r*(8.79 if fray else 10.8)
    n = math.ceil(d/pitch*(108. if fray else 26.))
    line = np.linspace(0.,d,n)
    angle = line*(math.tau/pitch)+.04*np.sin(line*13.)
    rng = np.random.default_rng(1564)
    for i in range(3):
        turns = angle+math.tau*i/3.
        x,y = r*.479*np.cos(turns),r*.479*np.sin(turns)
        pts = np.column_stack((x,y,line))
        c.thread("Strand",pts,r*.513,mat,group,3)
        if fray:
            # 細いヤーンは親綱と逆撚り。溝が綱の横断面に揃わないように
            # 繊維の太さと食い込みを変え、縁だけに短い毛羽を残す。
            for j in range(14):
                off = (-.876*angle+math.tau*j/14.+.054*np.sin(line*21.+.49*j)
                       +.089*np.sin(line*8.71+j)+rng.uniform(-.08,.073))
                curl = r*(.496+.0097*np.sin(line*16.7+j)+rng.normal(.0,.0034,len(line)))
                u = x+curl*np.cos(off)
                v = y+curl*np.sin(off)
                c.thread("Lay",np.column_stack((u,v,line)),r*rng.uniform(.021,.039),mat,group,2)
            for _ in range(round(74*d)):
                length=rng.integers(3,11)
                start = rng.integers(0,n-length)
                sl = slice(start,start+length)
                flare = rng.uniform(.041,.109)*np.sin(np.linspace(0.,math.pi,length))
                side = rng.uniform(-.69,.69)+np.linspace(0.,-.328,length)
                pos = turns[sl]+side
                u = x[sl]+r*(.479+flare)*np.cos(pos)
                v = y[sl]+r*(.479+flare)*np.sin(pos)
                c.thread("Fray",np.column_stack((u,v,line[sl])),r*.0043,mat,group,0)
    return group


def yarn(name, path, radius, mat, phase, closed=False):
    # 三つ打ちの細索。巻き数は輪の長さと径に合わせ、継ぎ目の撚り角も一致させる。
    delta=np.roll(path,-1,axis=0)-np.roll(path,1,axis=0)
    if not closed:
        delta[0],delta[-1]=path[1]-path[0],path[-1]-path[-2]
    delta /= np.linalg.norm(delta,axis=1)[:,None]
    x=np.cross(delta,(.832,0.,-.555))
    x/=np.linalg.norm(x,axis=1)[:,None]
    y=np.cross(delta,x)
    length=np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))
    total=length[-1]+(np.linalg.norm(path[0]-path[-1]) if closed else 0.)
    a=math.tau*max(1,round(total/(radius*11.6)))*np.r_[0.,length]/total+phase
    for i in range(3):
        p=a+math.tau*i/3.
        r=(.47+.057*np.sin(a*1.93+i))*radius
        line=path+x*(r*np.cos(p))[:,None]+y*(r*np.sin(p))[:,None]
        c.thread(name,line,radius*.549,mat,resolution=1,closed=closed)
