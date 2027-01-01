"""手磨き面の小さな光源反射を安定させる。反射方向、気流、距離は全て3D空間で扱う。"""
import bpy
from mathutils import Vector
import craft as c

import stage as s
from clock9 import ease
from bench.candle import CANDLE, HEIGHT, LIGHT
from bench.catchlight import transom


def skylight(mat,power):
    """欄間の不均一な厚みと上空の冷たい明かり。室内側の格子を透かす。"""
    bulb=next(n for n in mat.node_tree.nodes if n.type=='EMISSION')
    uv=s.node(mat,'TexCoord').outputs['Generated']
    h=s.channel(mat,'SeparateXYZ',uv,port=2)
    sky=s.ramp(mat,h,[(.0,(.193,.169,.117)),(.14,(.412,.411,.351)),
                       (.391,(.661,.732,.911)),(.793,(.893,1.133,1.496)),(1.,(.553,.688,.959))])
    haze=s.noise(mat,s.vec(mat,'MULTIPLY',uv,(1.38,1.,.74)),2.72,4.2,.632,.31)
    weather=s.ramp(mat,haze,[(.284,(.341,)*3),(.414,(.644,)*3),
                          (.548,(.866,)*3),(.67,(1.088,)*3),(.791,(1.183,)*3)])
    s.feed(mat,bulb,'Color',s.vec(mat,'MULTIPLY',sky,weather))
    bulb.inputs['Strength'].default_value=power


def under_glass(dish):
    """ガラス越しの砥粉。二面を抜ける屈折像に、粒で散った集光を近似して足す。"""
    grit=next(o for o in dish.children if o.name.startswith('Stirred pumice'))
    m=grit.data.materials[0]
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    # 細粉が水を含むと暗く滑らかになり、皿の縁には乾いた粉を残す。
    v=s.channel(m,'TexCoord',port='Object')
    cloud=s.noise(m,v,138.7,2.87,.493,.351)
    damp=s.noise(m,v,36.24,4.11,.53,.141)
    powder=s.noise(m,v,1461.,1.96,.653,.267)
    spread=s.mathnode(m,'MULTIPLY_ADD',damp,.579,s.mathnode(m,'MULTIPLY',cloud,.421))
    tone=s.mathnode(m,'MULTIPLY_ADD',spread,.762,s.mathnode(m,'MULTIPLY',powder,.238))
    seed=s.ramp(m,tone,[(.24,(.174,.133,.086)),(.381,(.35,.299,.214)),
                        (.543,(.642,.578,.464)),(.724,(.843,.796,.686))])
    s.feed(m,bs,'Roughness',s.mathnode(m,'MULTIPLY_ADD',damp,.703,.104))
    s.feed(m,bs,'Coat Weight',s.mathnode(m,'MULTIPLY_ADD',damp,-.612,.627))
    s.bump(m,bs,powder,.000057,.236)
    # 濡れた粉を円弧に掻いた跡がガラスの縁をまたぐ。筋も粒も皿の座標に残す。
    shift=s.vec(m,'ADD',v,(-.013,.011,0.))
    flat=s.vec(m,'MULTIPLY',shift,(1.,1.,0.))
    radius=s.channel(m,'VectorMath',flat,port=1,operation='LENGTH')
    groove=s.mathnode(m,'MULTIPLY_ADD',radius,376.,s.mathnode(m,'MULTIPLY',cloud,3.32))
    valley=s.mathnode(m,'SINE',groove)
    dust=s.mathnode(m,'MULTIPLY_ADD',valley,.039,.955)
    colour=s.vec(m,'MULTIPLY',seed,dust)
    s.feed(m,bs,'Base Color',colour)
    path=s.node(m,'LightPath')
    crossed=s.mathnode(m,'GREATER_THAN',path.outputs['Transmission Depth'],1.5)
    soft=s.ramp(m,cloud,[(k,(v,)*3) for k,v in ((.17,.127),(.455,.657),(.597,1.),(.741,.545))])
    focus=s.mathnode(m,'MULTIPLY_ADD',valley,.038,.169)
    beam=s.mathnode(m,'MULTIPLY',crossed,s.mathnode(m,'MULTIPLY',soft,focus))
    s.feed(m,bs,'Emission Color',s.vec(m,'MULTIPLY',colour,(1.,.958,.913)))
    s.feed(m,bs,'Emission Strength',beam)
    m.cycles.emission_sampling='NONE'


class Updraft:
    """炎の上で立ちのぼる微粒子。芯の揺れを引き継いで渦を上へ流す。"""
    def __init__(self,candle):
        m=bpy.data.materials.new("Beeswax • convection")
        m.use_nodes=True
        m.cycles.emission_sampling='NONE'
        m.cycles.volume_step_rate=.61
        m.node_tree.nodes.clear()
        def f(op,*args):
            return s.mathnode(m,op,*args)
        def ramp(src,points):
            return s.ramp(m,src,[(u,(v,)*3) for u,v in points])
        p=s.node(m,'TexCoord').outputs['Generated']
        h=s.channel(m,'SeparateXYZ',p,port=2)
        self.drift=s.node(m,'CombineXYZ')
        flow=s.vec(m,'ADD',p,self.drift.outputs[0])
        n=s.node(m,'TexNoise')
        s.feed(m,n,'Vector',s.vec(m,'MULTIPLY',flow,(1.,1.,1.39)))
        for key,value in [('Scale',2.11),('Detail',2.36),('Roughness',.483),('Distortion',.328)]:
            s.feed(m,n,key,value)
        warp=s.vec(m,'SUBTRACT',n.outputs[1],(.5,.5,.5))
        warp=s.vec(m,'MULTIPLY',warp,f('MULTIPLY_ADD',h,.95,.27))
        self.origin=s.node(m,'CombineXYZ')
        xy=s.vec(m,'SUBTRACT',p,self.origin.outputs[0])
        xy=s.vec(m,'MULTIPLY',s.vec(m,'ADD',xy,warp),(1.,1.16,.0))
        radius=s.channel(m,'VectorMath',xy,operation='LENGTH',port=1)
        radial=f('DIVIDE',radius,f('MULTIPLY_ADD',h,.166,.061))
        density=ramp(radial,[(.0,1.),(.341,.759),(.687,.297),(.874,.073),(1.,.0)])
        density=f('MULTIPLY',density,ramp(h,[(.0,.0),(.091,.673),(.207,.86),(.444,.613),(.88,.067),(1.,.0)]))
        density=f('MULTIPLY',density,ramp(n.outputs[0],[(.231,.174),(.594,.971),(.829,.44)]))
        # 薄い煙の一回散乱を近似し、下部は灯、上部は明かり取りの色へつなぐ。
        color=s.ramp(m,h,[(.0,(1.,.761,.491)),(.416,(.769,.816,.933)),(.962,(.501,.644,.967))])
        self.intensity=s.node(m,'Value').outputs[0]
        scatter=s.channel(m,'Emission',color,f('MULTIPLY',density,self.intensity))
        loss=s.channel(m,'VolumeAbsorption',(.489,.452,.39,1.),f('MULTIPLY',density,.881))
        s.feed(m,s.node(m,'OutputMaterial'),'Volume',s.channel(m,'AddShader',scatter,loss))
        wisp=c.box("Wax • rising eddies",(.0,.0,HEIGHT+.083),(.046,.046,.094),m,candle.root,.0)
        wisp.visible_shadow=False
        self.pose(1711,candle)

    def pose(self,g,candle):
        self.drift.inputs[2].default_value=-.0291*(g-1761.)
        lean=candle.base.rotation_euler
        self.origin.inputs[0].default_value=.5+lean.y
        self.origin.inputs[1].default_value=.5-lean.x
        self.intensity.default_value=.972*candle.light.data.energy/.239


class Spark:
    """数pxになる炎について、鏡面反射した光線と芯上の発光域との距離を解析的にも解く。"""
    def __init__(self,lens,candle):
        self.candle=candle
        self.edge=bevel(lens)
        self.plume=Updraft(candle)
        m=lens.data.materials[0]
        geom=s.node(m,"NewGeometry").outputs
        # 閉じたレンズ。光線の反射は球面の実法線、裏面では拡散補助を発生させない。
        P=geom["Position"]
        N=geom["Normal"]
        def vec(op,a,b):
            return s.vec(m,op,a,b)
        def dot(a,b):
            return s.channel(m,'VectorMath',a,b,operation='DOT_PRODUCT',port=1)
        def f(op,*arg):
            return s.mathnode(m,op,*arg)
        def ramp(value,table):
            return s.ramp(m,value,[(k,(v,v,v)) for k,v in table])
        def component(q,i):
            return s.channel(m,'SeparateXYZ',q,port=i)
        def flat(q):
            return vec('MULTIPLY',q,(1.,1.,0.))
        incoming=vec('MULTIPLY',geom['Incoming'],(-1.,-1.,-1.))
        ray=vec('REFLECT',incoming,N)
        origin=tuple(CANDLE+Vector((0.,0.,HEIGHT)))
        horizontal=flat(ray)
        denom=f('MAXIMUM',.00001,dot(horizontal,horizontal))
        depth=f('DIVIDE',dot(vec('SUBTRACT',origin,P),horizontal),denom)
        hit=vec('SUBTRACT',vec('ADD',P,vec('MULTIPLY',ray,depth)),origin)
        self.rise=s.node(m,"Value").outputs[0]
        self.tilt=s.node(m,"CombineXYZ")
        self.heat=s.node(m,"Value").outputs[0]
        z=component(hit,2)
        h=f("DIVIDE",z,self.rise)
        delta=vec('SUBTRACT',flat(hit),vec('MULTIPLY',self.tilt.outputs[0],z))
        radius=s.channel(m,'VectorMath',delta,operation='LENGTH',port=1)
        width=ramp(h,[(0.,.00056),(.063,.0077),(.25,.0104),(.53,.0081),
                      (.812,.0042),(.967,.0008),(1.,.0001)])
        off_axis=f('DIVIDE',radius,width)
        profile=ramp(off_axis,[(0.,.96),(.47,1.),(.77,.779),(.973,.369),(1.,.0)])
        hot=ramp(h,[(.0,.0),(.059,.771),(.141,.956),(.61,.963),(.93,.679),(1.,.0)])
        fire=s.ramp(m,h,[(.009,(.038,.112,.682)),(.081,(.069,.226,.768)),
                          (.152,(.661,.159,.015)),(.215,(1.,.47,.098)),
                          (.43,(1.,.638,.171)),(.752,(1.,.434,.014)),(1.,(.951,.162,.006))])
        fringe=s.ramp(m,off_axis,[(.0,(1.,1.,1.)),(.658,(1.,.947,.811)),(1.,(.917,.321,.164))])
        wick=ramp(f('MULTIPLY',radius,529.),[(.07,.038),(.67,.133),(1.,1.)])
        core=f('MAXIMUM',wick,ramp(h,[(.0,.0),(.163,.091),(.209,1.)]))
        gas=vec('MULTIPLY',vec('MULTIPLY',fire,fringe),
                f('MULTIPLY',core,f('MULTIPLY',profile,hot)))
        # 同じ反射光線のうち炎より下の部分には、溶けかけの蝋の円柱が映る。
        rho2=dot(flat(hit),flat(hit))
        side=f('MAXIMUM',.0,f('SUBTRACT',.01417**2,rho2))
        side=f('SQRT',f('DIVIDE',side,denom))
        point=f('SUBTRACT',z,f('MULTIPLY',component(ray,2),side))
        size=f('DIVIDE',f('SQRT',rho2),.01417)
        wax=ramp(size,[(.0,.81),(.68,1.),(.931,.752),(1.,.0)])
        hem=f('MULTIPLY_ADD',point,-21.,.037)
        shade=ramp(hem,[(.0,.0),(.022,.342),(.064,.215),(.177,.046),(.338,.0),(1.,.0)])
        body=vec('MULTIPLY',(.841,.512,.255),f('MULTIPLY',wax,shade))
        signal=f('MULTIPLY',f('GREATER_THAN',depth,.0),f('SUBTRACT',1.,geom['Backfacing']))
        signal=f('MULTIPLY',signal,s.node(m,'LightPath').outputs['Is Camera Ray'])
        shine=s.channel(m,"Emission",vec('ADD',gas,body),f('MULTIPLY',self.heat,signal))

        # 研磨中の薄い水と砂。縁の背後に布が通る様子を残し、不透明な円板にはしない。
        self.damp=s.node(m,"Value").outputs[0]
        uv=s.node(m,"TexCoord").outputs["Object"]
        grit=s.noise(m,uv,117.,3.,.527,.149)
        film=s.ramp(m,grit,[(.117,(.237,.19,.116)),(.411,(.469,.419,.288)),
                            (.661,(.647,.624,.446)),(.883,(.768,.749,.621))])
        haze=s.channel(m,'BsdfDiffuse',film,.479)
        out=next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
        clear=out.inputs['Surface'].links[0].from_socket
        glass=s.channel(m,'MixShader',self.damp,clear,haze)
        s.feed(m,out,'Surface',s.channel(m,'AddShader',glass,shine))

        # 直射を不透明な影で潰すと、皿の白い砥粉がガラスの下で黒くなる。
        # 影の光線には透過損失を与え、カメラや反射からの光線は二面で屈折させる。
        self.shadow=s.node(m,"Value").outputs[0]
        for key,mat in enumerate(lens.data.materials):
            dst=next(n for n in mat.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
            before=dst.inputs['Surface'].links[0].from_socket
            through=s.node(mat,'LightPath').outputs['Is Shadow Ray']
            control=self.shadow if key==0 else s.node(mat,'Value').outputs[0]
            if key:self.shadow_edge=control
            k=s.mathnode(mat,'MULTIPLY',control,through)
            colour=(.881,.939,.913,1.) if not key else (.781,.813,.757,1.)
            passage=s.channel(mat,'BsdfTransparent',colour)
            s.feed(mat,dst,'Surface',s.channel(mat,'MixShader',k,before,passage))

        # 反対側の明かり取り。ガラス越しに室内が残るよう反射光線にだけ見せる。
        panel=transom()
        panel.name="Glazing • western return"
        panel.location=(-.57,-1.41,1.256)
        panel.rotation_euler.z=-.326
        panel.scale=(.912,1.,.793)
        for part in panel.children:
            if part.name.startswith("High arched"):
                m2=part.data.materials[0]
                skylight(m2,1.86)
            elif part.name.startswith("Window • honeyed wood") or (
                    part.name.startswith("Window • bar") and abs(part.location.x)>.12):
                part.hide_render=True
        # 巻紙の左にある細長い明かり取り。磨いた面を返した時に格子が斜めに流れる。
        light=transom()
        light.name="Glazing • lateral light"
        light.location=(-1.219,-.34,1.155)
        light.rotation_euler.z=-1.457
        light.scale=(.563,1.,1.18)
        for part in light.children:
            if part.name.startswith("High arched"):
                mat=part.data.materials[0]
                skylight(mat,.203)
            elif part.name.startswith("Window • honeyed wood"):
                part.hide_render=True
        # 側窓の開いた鎧戸と横桟。頬を横切るときに白い返りの間から
        # 頬と髪の境が見える。目の前を過ぎた後も硝子の実法線で像を運ぶ。
        from bench.catchlight import _luminous, _reflection
        cool=_luminous("Slatted window • moon",(.764,.87,1.),2.617)
        dim=_luminous("Slatted window • haze",(.743,.857,1.),1.332)
        for y,w,mat in ((-.399,.063,dim),(-.307,.049,cool),(-.16,.098,cool),(.036,.061,dim)):
            for z,h in ((1.202,.283),(.927,.207)):
                _reflection(c.box("Shutter • casement",(-1.104,y,z),(.004,w,h),mat,bevel=0.))
        # 照明の届く机の紙縁と、木皿を挟む手前の真鍮。
        brass=_luminous("Burnish • rim",(1.,.691,.311),.88)
        for x,y,w,h,t in ((-.079,.069,.019,.145,.247),(-.157,.014,.012,.197,-.516),
                          (.129,.123,.134,.009,.19)):
            _reflection(c.box("Desk • bright return",(x,y,.806), (w,h,.001),brass,bevel=.00023,roll=t))
        # 光沢のある胡桃の皿の縁。ガラスを寝かせると、濡れた木の返りが弧を描く。
        from math import cos, sin
        from bench.instruments import DISH
        gleam=_luminous("Grinding dish • lip",(1.,.673,.317),3.93)
        for a,b in ((-2.52,-1.84),(-1.77,-.92),(-.73,.38),(.48,1.25)):
            azimuth=[a+(b-a)*j/33. for j in range(34)]
            pts=[DISH+Vector((.103*cos(t),.103*sin(t),.0383)) for t in azimuth]
            _reflection(c.thread("Grinding dish • wet return",pts,.00174,gleam,None,2))
        # 作業台の奥の欄間。持ち上げたガラスの表面を細い桟の影が横切る。
        panel=transom()
        panel.name="High light • east"
        panel.location=(.468,1.132,1.943)
        panel.rotation_euler.z=-.313
        panel.scale=(.462,1.,.783)
        for part in panel.children:
            if part.name.startswith("Window • honeyed wood"):
                part.hide_render=True
            elif part.name.startswith("High arched"):
                mat=part.data.materials[0]
                lamp=next(n for n in mat.node_tree.nodes if n.type=='EMISSION')
                lamp.inputs['Strength'].default_value=2.49
        self.pose(1711)

    def pose(self,g):
        flame=self.candle
        self.plume.pose(g,flame)
        self.rise.default_value=flame.base.scale.z
        r=flame.base.rotation_euler
        self.tilt.inputs[0].default_value=r.y
        self.tilt.inputs[1].default_value=-r.x
        visible=ease(1785.,1793.,g)-ease(1857.,1872.,g)
        reflection=ease(1951.,1962.,g)-ease(1981.,1992.,g)
        self.heat.default_value=(.319*visible+.227*reflection+.302*(ease(1786.,1791.,g)-ease(1795.,1802.,g)))*flame.light.data.energy/.239
        descending=ease(1852.,1864.,g)-ease(1873.,1890.,g)
        offering=ease(1948.,1972.,g)-ease(1992.,2001.,g)
        on_dish=ease(1879.,1895.,g)-ease(1952.,1967.,g)
        # 着座時の縁の後ろにも透過した蝋燭の光が回る。
        contact=ease(1953.,1975.,g)-ease(1997.,2002.,g)
        self.shadow.default_value=min(1.,on_dish+.932*contact)
        self.shadow_edge.default_value=min(1.,on_dish+.803*contact)
        # 炎の傍で磨いた小口に一条の照りを返す。真鍮の受けに載った後は紙の反射に負けないよう残す。
        alongside=ease(1717.,1729.,g)-ease(1771.,1793.,g)
        self.edge.default_value=.103+.391*alongside+.629*(ease(1778.,1787.,g)-ease(1791.,1799.,g))+.297*visible+.379*descending+.251*(ease(1833.,1846.,g)-ease(1856.,1865.,g))+.418*offering-.318*(ease(1975.,1985.,g)-ease(1993.,1999.,g))+.267*on_dish+.118*(ease(1946.,1958.,g)-ease(1963.,1973.,g))
        self.damp.default_value=.064*(ease(1885.,1901.,g)-ease(1952.,1966.,g))



def bevel(lens):
    """研削面の法線が明かり取りを向く瞬間、半透明の縁に細い照りが走る。"""
    m=lens.data.materials[1]
    geom=s.node(m,'NewGeometry').outputs
    normal=geom['Normal']
    bright=s.node(m,'Value').outputs[0]
    def angular(beacon):
        k=s.channel(m,'VectorMath',normal,beacon,operation='DOT_PRODUCT',port=1)
        return s.mathnode(m,'POWER',s.mathnode(m,'MAXIMUM',.0,k),3.82)
    warm=angular((-.64,-.558,.529))
    cool=angular((.547,-.581,.602))
    strength=s.mathnode(m,'MULTIPLY_ADD',cool,.547,s.mathnode(m,'MULTIPLY_ADD',warm,.947,.169))
    # 面取りに映る細い欄間。法線が正対する小区間だけ、隣り合う二条の光を引く。
    bar=angular((.697,-.316,.644))
    fan=s.ramp(m,bar,[(u,(v,)*3)for u,v in ((.27,.0),(.37,.0),(.438,.77),(.485,.10),(.579,2.87),(.82,1.003),(.987,.113))])
    strength=s.mathnode(m,'ADD',strength,fan)
    strength=s.mathnode(m,'MULTIPLY',strength,s.node(m,'LightPath').outputs['Is Camera Ray'])
    strength=s.mathnode(m,'MULTIPLY',strength,bright)
    tint=s.ramp(m,cool,[(.073,(1.,.764,.497)),(.529,(.567,.818,.984))])
    # 緑味のある硝子の厚い断面では、面全体を光らせず頂点に反射を残す。
    mat_glass=next(n for n in m.node_tree.nodes if n.type=='BSDF_GLASS')
    s.feed(m,mat_glass,"Color",(.741,.938,.859,1.))
    glow=s.channel(m,'Emission',tint,strength)
    out=next(n for n in m.node_tree.nodes if n.type=='OUTPUT_MATERIAL')
    base=out.inputs['Surface'].links[0].from_socket
    s.feed(m,out,'Surface',s.channel(m,'AddShader',base,glow))
    return bright


class Eyes:
    """蝋燭と撮影機の中間に法線の向いた角膜だけに反射を返す。"""
    def __init__(self,player):
        self.player=player
        self.slots={}
        root=player.actor.face.root
        for eye in player.actor.face.eyes:
            for part in root.children:
                if not part.name.startswith('Sclera'):
                    continue
                mat=part.data.materials[0]
                if any(n.bl_idname=='ShaderNodeTexCoord' and n.object==eye.pupil for n in mat.node_tree.nodes):
                    self.slots[eye.side]=self.catchlight(mat,eye)
                    break
        if len(self.slots)!=2:
            raise ValueError("角膜の取付先")

    def catchlight(self,m,eye):
        geom=s.node(m,'NewGeometry').outputs
        centre=s.channel(m,'VectorTransform',tuple(eye.origin+Vector((.00147,.0,.00193))),
                         vector_type='POINT',convert_from='OBJECT',convert_to='WORLD')
        point=geom['Position']
        normal=s.vec(m,'NORMALIZE',s.vec(m,'SUBTRACT',point,centre))
        source=s.vec(m,'NORMALIZE',s.vec(m,'SUBTRACT',tuple(LIGHT),point))
        midway=s.vec(m,'NORMALIZE',s.vec(m,'ADD',source,geom['Incoming']))
        angle=s.channel(m,'VectorMath',normal,midway,operation='DISTANCE',port=1)
        glint=s.ramp(m,angle,[(.0,(1.,)*3),(.026,(.863,)*3),(.046,(.173,)*3),
                              (.071,(.033,)*3),(.133,(.0,)*3)])
        knob=s.node(m,'Value').outputs[0]
        bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        color=bs.inputs['Base Color'].links[0].from_socket
        s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',color,(1.381,1.339,1.288)))
        s.feed(m,bs,'Emission Color',(1.,.594,.206,1.))
        s.feed(m,bs,'Emission Strength',s.mathnode(m,'MULTIPLY',glint,knob))
        return knob

    def pose(self,g,candle):
        glow=candle.light.data.energy/.239
        blink=self.player.notes(g)['blink']
        for side,socket in self.slots.items():
            dial=1.761 if side=='R' else .792
            socket.default_value=dial*glow*(1.-blink[side])*(ease(1753.,1778.,g)-ease(1852.,1875.,g))
