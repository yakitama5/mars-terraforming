"""平芯の両端に立つ油の炎。光量の異なる層を同じ上昇気流に沿って巻き込む。"""
import bpy
from clock9 import smooth
import stage as s


def cells(root,receivers):
    """2.2 mmの吹きガラスの内層。中心に大きな不純物を作らず、縦に引いた気泡を散らす。"""
    from math import pi, sin, cos, tau
    from random import Random
    from mathutils import Vector
    import craft as c

    air=bpy.data.materials.new("Oil lamp • seeds")
    air.use_nodes=True
    air.node_tree.nodes.clear()
    void=s.node(air,'BsdfGlass')
    s.feed(air,void,'Color',(.986,.993,.997,1.))
    s.feed(air,void,'Roughness',.062)
    s.feed(air,void,'IOR',1./1.501)
    s.feed(air,s.node(air,'OutputMaterial'),'Surface',void.outputs[0])
    rng=Random(121206)
    p,faces=[],[]
    for i in range(627):
        a=rng.uniform(-pi,pi)
        u=rng.uniform(.031,.973)
        z=.085+.181*u
        r=.069+.034*sin(u*pi)-.001094+rng.uniform(-.000126,.000126)
        radius=.000124+.000574*rng.random()**2.37
        radius*=.286 if abs(a)<.195 else .93
        radial=Vector((sin(a),-cos(a),.0))
        across=Vector((cos(a),sin(a),.0))
        vertical=Vector((.0,.0,1.))
        length=(vertical+.59*cos(u*pi)*radial).normalized()
        length*=rng.uniform(1.09,1.93)
        centre=r*radial+z*vertical
        # 極も閉じ、内壁と外壁の間だけに空気を置く。
        stride=9
        start=len(p)
        p.append(centre+length*radius)
        for v in range(1,7):
            t=v*pi/7.
            for j in range(stride):
                b=j*tau/stride
                p.append(centre+radius*(cos(t)*length+sin(t)*(cos(b)*radial+sin(b)*across)))
                k=len(p)-1
                m=k+1 if j+1<stride else k+1-stride
                faces.append((start,k,m) if v==1 else (k-stride,k,m,m-stride))
        last=len(p)
        p.append(centre-length*radius)
        for j in range(stride):
            faces.append((last,last-stride+(j+1)%stride,last-stride+j))
    seeds=c.mesh('Stretched air • chimney',p,faces,air,root,smooth=True)
    seeds.visible_shadow=False
    receivers.objects.link(seeds)


def collar(lamp):
    """上の面は芯の光、旋盤で挽いた縁は空と手前の細い桟の返りを拾う。"""
    receivers=bpy.data.collections.new("Stern light • burner returns")
    part=next(o for o in lamp.root.children if o.name.startswith("Wick collar"))
    receivers.objects.link(part)
    m,bs,p=s.pigment("Wick collar • hammered brass",metal=.934,rough=.286)
    g=s.channel(m,'TexCoord',port='Generated')
    z=s.channel(m,'SeparateXYZ',g,port=2)
    # 油と酸化膜は上下で残り、布で拭われる中央にまだ金色が出ている。
    wear=s.ramp(m,z,[(.0,(.067,.029,.008)),(.231,(.212,.081,.021)),
                     (.536,(.632,.353,.084)),(.767,(.376,.149,.031)),
                     (.88,(.629,.29,.056)),(.946,(.26,.112,.017)),(1.,(.042,.013,.006))])
    patina=s.noise(m,p,208.,3.64,.514,.755)
    etch=s.noise(m,s.vec(m,'MULTIPLY',p,(.211,.211,1.73)),1269.,2.65,.451,.071)
    fleck=s.ramp(m,patina,[(.234,(.071,.218,.214)),(.481,(.62,.76,.814)),(.668,(1.,)*3)])
    s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',wear,fleck))
    s.feed(m,bs,'Roughness',s.mathnode(m,'MULTIPLY_ADD',etch,.227,.087))
    s.bump(m,bs,etch,.000023,.277)
    part.data.materials[0]=m
    # 綾の端で酸素に触れた繊維。編み目の中まで一色に発光させない。
    thread=next(o for o in lamp.root.children if o.name.startswith("Weft • fuel wick"))
    fabric=thread.data.materials[0]
    yarn=next(n for n in fabric.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    existing=yarn.inputs['Emission Strength'].links[0].from_socket
    # 溝の炭は黒く残し、縒り合せの崩れた外周に点々と赤熱が続く。
    surface=s.node(fabric,'TexCoord').outputs['Object']
    char=s.noise(fabric,surface,278.,3.47,.52,.561)
    coal=s.ramp(fabric,char,[(u,(v,)*3) for u,v in
                        ((.14,.029),(.412,.043),(.537,.117),(.572,1.244),(.651,2.59),(.733,4.468))])
    s.feed(fabric,yarn,'Emission Strength',s.mathnode(fabric,'MULTIPLY',existing,coal))
    s.feed(fabric,yarn,'Emission Color',(1.,.065,.001,1.))
    # 芯の厚みごとに二方向の糸を交互に前へ出す。熱で炭化した毛先は丸まって落ちる。
    from math import cos,pi,sin
    # 撚りが緩いところだけ横から毛羽がほどける。真上の火の中で灰は細くなる。
    from random import Random
    rng=Random(71309)
    import craft as c
    for i,fibre in enumerate(sorted((f for f in lamp.root.children if f.name.startswith("Oil-soaked plait")),key=lambda f:f.name)):
        for j,pt in enumerate(fibre.data.splines[0].points):
            t=j/24.
            # 対向する束の交差では表裏を１目ずつ入れ替える。上端ほど縒りがほどける。
            sign=-1 if i<43 else 1
            # 交点で横糸の太さ分だけ縦糸が浮く。焦げた先端と毛羽の位置は動かさない。
            az=-.213*(1.-t)
            angle=sign*az
            phase=43.*(.0321+.328*t+az)
            r0=(pt.co.x**2+pt.co.y**2)**.5
            height=.000597*sign*cos(phase)
            r=.01314+.000139*t+height+.000089*sin(i*1.28+t*5.23)
            k=min(1.,max(0.,(1.-t)*6.))
            radius=1.+(r/r0-1.)*k
            x,y=pt.co.x,pt.co.y
            pt.co.x=radius*(x*cos(angle)-y*sin(angle))
            pt.co.y=radius*(x*sin(angle)+y*cos(angle))
            pt.radius=1.+.148*cos(t*14.215+i*4.758)-.153*t**5
        fibre.data.bevel_depth=rng.uniform(.000167,.000232)
        # 平たい綿糸を幅方向に分ける。暗い溝、糸の返り、小さく解けた繊維は別の曲線。
        for side in (-2,-1,1,2):
            strand=[]
            for j,pt in enumerate(fibre.data.splines[0].points):
                v=pt.co.xyz.copy()
                splay=side*(.0214+.0027*sin(j*.34+i))*(1.+.196*(j/24.)**6)
                ring=1.-.0027*side*side+.0089*cos(1.12*j+.918*side+2.96*i)
                v.x,v.y=ring*(v.x*cos(splay)-v.y*sin(splay)),ring*(v.y*cos(splay)+v.x*sin(splay))
                v.z+=side*.000059*sin(.639*j+2.51*i)
                strand.append(v)
            c.thread("Thread • oil cotton",strand,.000161 if abs(side)==1 else .000113,fabric,lamp.root,1)
        for _ in range(3):
            start=rng.randint(4,16)
            stop=min(24,start+rng.randint(5,16))
            wave=rng.uniform(0.,pi*2.)
            lift=rng.uniform(.00018,.00085)
            points=[]
            for j,pt in enumerate(fibre.data.splines[0].points):
                if start<=j<=stop:
                    t=(j-start)/(stop-start)
                    v=pt.co.xyz.copy()
                    delta=.000226+lift*sin(t*pi)+.000071*sin(wave+t*16.813)
                    v.x*=1.+delta/.013
                    v.y*=1.+delta/.013
                    v.z+=.000187*sin(t*9.4+wave)
                    points.append(v)
            c.thread("Twist • unwinding",points,rng.uniform(.000056,.000123),fabric,lamp.root,1)
        fibre.data.bevel_resolution=2
    # 縁の銅から芯の横腹への返り。糸の綾と炭の溝を照らし分ける。
    twill=bpy.data.collections.new("Wick • cotton return")
    for ob in lamp.root.children:
        if ob.name.startswith(("Oil-soaked plait","Thread • oil cotton","Twist • unwinding")):
            twill.objects.link(ob)
    glow=[]
    for side,level in ((-1.,.0187),(1.,.0084)):
        point=(side*.022,-.027,.126)
        silk=s.light("Wick • sideways light",'AREA',(1.,.543,.282),.0,
                     point,(.0,-.012,.119),(.0137,.0142))
        silk.parent=lamp.root
        silk.light_linking.receiver_collection=twill
        silk.visible_transmission=False
        silk.visible_glossy=False
        glow.append((silk,level))
    for hair in lamp.root.children:
        if hair.name.startswith("Char • staple"):
            line=hair.data.splines[0].points
            base=line[0].co.z
            for pt in line:
                pt.co.z=base+.649*(pt.co.z-base)
                pt.co.x*=1.013
                pt.co.y*=1.013
                pt.radius=.965-.525*max(0.,min(1.,(pt.co.z-base)/.0016))
    # 外気に触れる桟の内縁は油を拭われ、火に近い部分が明るい。
    import craft as c
    bars=c.aging("Guard • buffed edges",.829,.293)
    for part in lamp.root.children:
        if part.name.startswith("Curved guard"):
            part.data.materials[0]=bars
            for bevel in part.modifiers:
                if bevel.type=="BEVEL":
                    bevel.width=.00127
                    bevel.segments=5
    # 炎を映す口金の縁と、油壺に残る水平な挽き筋。
    alloy=s.pigment("Wick collar • exposed edge",(.728,.418,.135),.917,.232)[0]
    for z,radius,width in ((.1034,.02292,.00041),(.1083,.02233,.00028),(.1124,.01837,.00031)):
        edge=c.lathe("Wick collar • lip",[(z-width,radius-.00014),(z-width*.85,radius+.00021),
                      (z,radius+.000331),(z+width*.63,radius+.00026),(z+width,radius-.00007),
                      (z+width,radius-.00063),(z-width,radius-.00056)],alloy,lamp.root,128)
        receivers.objects.link(edge)
    for k,(pt,width,height,power,tint) in enumerate((
            ((-.084,-.049,.151),.012,.079,.0144,(1.,.711,.429)),
            ((.04,-.122,.12),.021,.053,.0128,(.638,.772,1.)),
            ((.053,-.023,.105),.009,.08,.0071,(1.,.649,.272)))):
        d=s.light("Burner • glint "+str(k),'AREA',tint,power,pt,(0.,0.,.106),(width,height))
        d.parent=lamp.root
        d.light_linking.receiver_collection=receivers
        d.visible_transmission=False
        d.visible_diffuse=False
    return glow


def guards(lamp):
    """鉄帯の内縁に巻く半丸の折り返しと、裏から留めた鋲の頭。"""
    from math import pi, sin, cos
    import craft as c
    m,bs,p=s.pigment("Iron • polished edges",metal=.836,rough=.244)
    cast=s.noise(m,p,392.,3.,.5,.32)
    s.feed(m,bs,'Base Color',s.ramp(m,cast,[(.24,(.196,.152,.093)),
            (.44,(.432,.296,.193)),(.59,(.649,.504,.359)),(.772,(.821,.702,.539))]))
    s.bump(m,bs,cast,.000057,.416)
    line=bpy.data.collections.new("Spar • bright edge")
    for ob in lamp.root.children:
        if ob.name.startswith('Curved guard'):
            line.objects.link(ob)
    for k in range(8):
        a=(k+.5)*pi/4.
        for side in (-1.,1.):
            pts=[]
            for j in range(61):
                q=j/60.
                r=.07372+.033*sin(pi*q)
                t=a+side*.00414/r
                pts.append((r*cos(t),r*sin(t),.086+.18*q))
            ob=c.thread("Guard • turned edge",pts,.00117,m,lamp.root,3)
            line.objects.link(ob)
        for z in (.134,.179):
            r=.074+.033*sin(pi*(z-.086)/.18)
            # 帯鉄をかしめた頭の丸み。平らな刻印が映らないよう軸に沿って旋削する。
            from mathutils import Vector
            n=Vector((cos(a),sin(a),.0))
            head=c.lathe("Guard • cold peen",((-.00063,.000018),(-.00061,.00273),
                         (.00013,.00281),(.00059,.00272),(.00114,.00246),(.00176,.00171),
                         (.00212,.00113),(.00226,.000554),(.00231,.000072)),m,lamp.root,36)
            head.location=n*r+Vector((.0,.0,z))
            head.rotation_mode='QUATERNION'
            head.rotation_quaternion=Vector((.0,.0,-1.)).rotation_difference(n)
            line.objects.link(head)
    glints=[]
    for side in (-1.,1.):
        bar=s.light("Guard • reflected flame",'AREA',(1.,.462,.156),.2,
                (side*.073,.007,.156),(side*.04,.093,.159),(.0107,.091))
        bar.parent=lamp.root
        bar.light_linking.receiver_collection=line
        bar.visible_transmission=False
        bar.visible_diffuse=False
        glints.append((bar,.0217))
    return glints


def sheet(lamp):
    cotton=collar(lamp)
    # 灯具の脇にある磨いた金具の細長い返り。輝度は芯のゆらぎに同期。
    receivers=bpy.data.collections.new("Glass • spar reflections")
    for part in lamp.root.children:
        if part.name.startswith("Handblown chimney"):
            receivers.objects.link(part)
            mat=part.data.materials[0]
            sh=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
            # 上に溜まる煤と水滴に、うっすら濃度差をつける。
            # 油膜のあるガラスを二度以上通る反射像では表面の粗さが累積する。
            # 手前の透明感を保ち、奥の線状の返りだけを弱める。
            rough=sh.inputs['Roughness'].links[0].from_socket
            path=s.node(mat,'LightPath').outputs['Ray Depth']
            inner=s.mathnode(mat,'GREATER_THAN',path,1.5)
            haze=s.mathnode(mat,'MULTIPLY_ADD',inner,.075,.0117)
            s.feed(mat,sh,'Roughness',s.mathnode(mat,'MAXIMUM',rough,haze))
            layer=sh.inputs['Base Color'].links[0].from_socket
            s.feed(mat,sh,'Base Color',s.vec(mat,'MULTIPLY',layer,layer))
    if len(receivers.objects)!=1:
        raise RuntimeError("ほやの反射先が一つでない")
    cells(lamp.root,receivers)
    facets=guards(lamp)+cotton
    for side,source,width,high,energy in (
            (-1.,(-.316,-.154,.168),.0114,.159,.0121),
            (-1.,(-.291,-.126,.152),.0237,.071,.0047),
            (1.,(.268,-.187,.142),.0097,.115,.0063),
            (1.,(.308,-.171,.204),.0192,.183,.0091),
            # 炎の手前を、真鍮の留め具からの細い返りがガラスの接線に沿って流れる。
            (-1.,(-.152,-.265,.176),.0166,.131,.0041),
            (-1.,(-.171,-.286,.159),.0071,.107,.0022),
            (1.,(.122,-.253,.154),.01218,.093,.00289),
            (1.,(.149,-.294,.147),.0273,.145,.0037),
            (-1.,(-.139,-.332,.196),.0051,.063,.00157),
            (1.,(.112,-.34,.187),.0071,.041,.00117),
            # 中心軸の近くを通る時、硝子の球面で下側にある油壺の反射が上へ回り込む。
            (-1.,(-.102,-.212,.119),.0069,.134,.00214),
            (1.,(.086,-.226,.118),.01643,.077,.00308),
            # 接写の被写界に残る、芯に向いた留め具の反射。外縁より低い位置へ写す。
            (-1.,(-.086,-.287,.161),.0084,.073,.00364),
            (-1.,(-.093,-.293,.142),.0189,.094,.00276),
            (1.,(.073,-.253,.117),.0112,.069,.00495),
            (1.,(.082,-.25,.144),.0042,.047,.00194),
            # レンズが油壺の真上を通過する時に、手前の留め具の反射がかすめる。
            (-1.,(-.047,-.269,.148),.0063,.047,.00235),
            (-1.,(-.043,-.29,.152),.0149,.104,.00258),
            (1.,(.042,-.315,.171),.007,.064,.0019)):
        # 磨いた留め具の軟らかな返りと芯の細い照り。火屋を透過する光はぼかさない。
        for w,h,power in ((2.71,2.27,.879),(.677,1.99,.491),(.223,1.72,.782)):
            name="Streak • brass return "+str(len(facets))
            # 反射の外縁にだけ、月に向いている面から冷たい筋を返す。
            tint=(.674,.814,1.) if w<.5 and abs(source[0])>.106 else (1.,.516,.203)
            # 火屋正面の細い反射は奥の火を隠さず、側面に近いほど明るい月光を残す。
            edge=abs(source[0])/abs(source[1])
            mult=(.68 if edge<.21 else (1.52 if edge<.473 else (1.39 if edge<.79 else 1.84)))
            mult*=1.215 if side<0. else .814
            lamp_glow=s.light(name,'AREA',tint,mult*energy,source,
                              (.029*side,-.095,.162),(width*w,high*h))
            lamp_glow.data.shape='ELLIPSE'
            lamp_glow.parent=lamp.root
            lamp_glow.light_linking.receiver_collection=receivers
            lamp_glow.visible_transmission=False
            lamp_glow.visible_diffuse=False
            facets.append((lamp_glow,(4.921 if abs(source[0])<.174 else 5.392)*energy*power*mult))
    # 手前の鉄帯に向きの違う二本の細い返り。縁まで均一に照らさない。
    receiver=bpy.data.collections.new("Breast • silvered catches")
    for ob in lamp.root.children:
        if ob.name.startswith(('Curved guard','Guard • turned edge')):
            receiver.objects.link(ob)
    for dx,weight in ((-.128,.0067),(.118,.0037)):
        streak=s.light("Receiver • long glint",'AREA',(1.,.695,.357),.01,
                       (dx,-.211,.142),(dx*.366,-.1,.146),(.012,.129))
        streak.parent=lamp.root
        streak.light_linking.receiver_collection=receiver
        streak.visible_transmission=False
        streak.visible_diffuse=False
        facets.append((streak,weight))
    m=lamp.gas.data.materials[0]
    flicker=lamp.heat.node
    mass=flicker.inputs[0].links[0].from_socket
    gas=next(node for node in m.node_tree.nodes if node.type=="EMISSION")
    hue=gas.inputs[0].links[0].from_socket
    # 点火面の直上から一つの上昇流で炎を形作る。
    # 外気と混ざる薄い燃焼面は、流れに沿って曲がり、上へ行くほど裂ける。
    def scalar(op,*args):
        return s.mathnode(m,op,*args)
    def curve(x,stops):
        y=s.ramp(m,x,[(u,(v,)*3) for u,v in stops])
        y.node.color_ramp.interpolation='B_SPLINE'
        return y
    def scale(p,factor):
        return s.vec(m,'MULTIPLY',p,factor)
    xyz=s.node(m,'TexCoord').outputs['Generated']
    h=s.channel(m,'SeparateXYZ',xyz,port=2)
    p=s.vec(m,'SUBTRACT',xyz,(.5,.5,0.))
    drift=s.node(m,'CombineXYZ')
    flow=s.vec(m,'ADD',scale(p,(5.068,1.989,2.092)),drift.outputs[0])
    breeze=s.noise(m,flow,1.,2.01,.486,.142)
    shear=s.vec(m,'SUBTRACT',breeze.node.outputs[1],(.5,.5,.5))
    fold=s.vec(m,'ADD',flow,scale(shear,(.87,.578,.361)))
    eddy=s.noise(m,scale(fold,(1.548,1.33,1.371)),1.,1.46,.453,.191)
    curl=s.vec(m,'SUBTRACT',eddy.node.outputs[1],(.5,.5,.5))
    skew=s.vec(m,'ADD',shear,scale(curl,(.273,.268,.219)))
    # 芯の頂点は容器の高さの約14%。ここでは横流れを抑え、先端から切り離さない。
    recoil=curve(h,[(0.,.01),(.141,.044),(.257,.156),(.452,.277),(.726,.415),(.93,.491)])
    # 芯と油面で両端の上昇流を内に寄せる。端の青い裾まで糸の上に残す。
    pinch=curve(h,[(0.,1.28),(.139,1.34),(.196,1.31),(.263,1.121),(.377,1.),(1.,1.)])
    foot=scale(p,pinch)
    tilt=s.vec(m,'ADD',foot,scale(skew,recoil))
    tube=scale(tilt,(1.318,1.151,0.))
    distance=s.channel(m,'VectorMath',tube,operation='LENGTH',port=1)
    profile=curve(h,[(.029,.051),(.102,.143),(.146,.163),(.223,.127),
                     (.322,.094),(.397,.097),(.491,.101),(.674,.086),
                     (.841,.074),(.941,.027),(1.,.005)])
    r=scalar('DIVIDE',distance,profile)
    # 芯の両端を回り込む二筋も同じ流れの中で燃え、中央の強い流れに引かれる。
    # 外側ほど背が低い。乱れで幅と高さをずらし、断面が重なるところはひとつに戻す。
    x=s.channel(m,'SeparateXYZ',tilt,port=0)
    y=s.channel(m,'SeparateXYZ',tilt,port=1)
    u=scalar('MULTIPLY_ADD',breeze,.389,scalar('SUBTRACT',h,.1945))
    # 船の横揺れで風上の端が低くなる。片方が先に縮み、後から反対側が伸びる。
    puff=s.node(m,'Value').outputs[0]
    u=scalar('MULTIPLY_ADD',puff,x,u)
    broad=curve(u,[(0.,.007),(.128,.033),(.227,.051),(.347,.049),
                   (.473,.041),(.57,.024),(.66,.006),(.709,.003),(1.,.003)])
    axis=curve(u,[(.0,.061),(.114,.082),(.189,.106),(.32,.131),(.427,.146),
                  (.548,.138),(.692,.093)])
    flank=scalar('SUBTRACT',scalar('ABSOLUTE',x),axis)
    lateral=scalar('MULTIPLY',flank,flank)
    lobe=scalar('SQRT',scalar('MULTIPLY_ADD',y,y,lateral))
    ratio=scalar('DIVIDE',lobe,broad)
    short=curve(u,[(.511,0.),(.579,.021),(.658,.299),(.71,1.121),(.826,1.4)])
    r=scalar('SMOOTH_MIN',r,scalar('ADD',ratio,short),.637)
    # 火炎面を横切る渦。外縁の折り返しを根元からひと続きにする。
    curlplane=s.vec(m,'ADD',fold,scale(curl,(.481,.246,.187)))
    rush=s.noise(m,scale(curlplane,(1.921,.604,1.067)),1.553,1.71,.478,.188)
    fluctuation=scalar('MULTIPLY_ADD',rush,.736,-.368)
    flutter=curve(h,[(.06,.045),(.139,.191),(.209,.683),(.362,.873),(.71,.927)])
    r=scalar('MULTIPLY_ADD',r,scalar('MULTIPLY',fluctuation,flutter),r)
    # 断面の縁に燃焼域、中央に未燃の気体。変形後の流れから色と密度を共に決める。
    skin=curve(r,[(0.,.007),(.347,.021),(.553,.126),(.71,.408),(.805,1.424),
                  (.854,1.478),(.898,.328),(.967,.049),(.998,.0),(1.,.0)])
    active=curve(h,[(.077,0.),(.093,.016),(.128,.124),(.157,.37),
                    (.206,1.216),(.285,1.563),(.363,1.857),(.56,1.448),(.801,.676),(.938,.331),(1.,0.)])
    wind=scalar('MULTIPLY_ADD',breeze,.567,scalar('MULTIPLY',eddy,.433))
    oxygen=curve(wind,[(.163,.215),(.298,.637),(.413,2.177),(.508,1.24),(.56,.361),
                      (.642,.402),(.738,1.263),(.836,1.312)])
    # 燃焼域の外縁は速く冷える。側流が瞬間的に離れた時の輪郭の白い輪を防ぐ。
    fringe=scalar('MULTIPLY_ADD',rush,.064,scalar('ADD',scalar('ABSOLUTE',x),-.032))
    cooling=curve(fringe,[(0.,1.),(.087,1.),(.132,1.),(.164,.873),(.19,.326),(.24,.0)])
    vent=scalar('MULTIPLY',active,scalar('MULTIPLY',oxygen,cooling))
    # 燃える面の内側には、奥行きと共に色を変える細い上昇流を通す。
    # 油蒸気と上層の渦は芯の上から同時に伸び、通過後は蝋燭へ引き継ぐ。
    skin=scalar('MULTIPLY',skin,vent)
    density=curve(h,[(0.,0.),(.109,.0),(.143,.078),(.196,.564),(.26,1.293),(.357,1.67),
                     (.547,1.773),(.721,1.372),(.913,.971),(1.,0.)])
    # ガラス越しでも青い裾の奥にある芯の縁が読めるよう、上昇流を縦にほぐす。
    thread=s.noise(m,scale(curlplane,(2.418,2.051,1.018)),1.,2.05,.561,.066)
    tongues=curve(thread,[(.042,.19),(.331,.859),(.394,1.169),(.475,.532),
                        (.529,.11),(.572,.527),(.649,1.327),(.891,.437)])
    inner=scalar('MULTIPLY',mass,scalar('MULTIPLY',density,tongues))
    # 油の主流は細い。左右から巻いた外炎の間には暗い気流が上がる。
    # 中央と左右を繋ぐのは高温の根元だけとし、別々に流れる先端に熱を残す。
    boundary=curve(h,[(0.,.18),(.146,.176),(.22,.127),(.305,.076),
                      (.449,.067),(.626,.061),(.885,.046)])
    dx=scalar('DIVIDE',scalar('ABSOLUTE',x),boundary)
    channel=curve(dx,[(0.,1.),(.481,1.),(.746,.681),(.891,.059),(.996,.013),(1.,.013)])
    inner=scalar('MULTIPLY',inner,channel)
    exterior=curve(h,[(.05,.984),(.162,1.026),(.221,.972),(.4,1.061),(.65,1.324),(.967,.17)])
    # 脇の油蒸気は細い炎の中でいったん明るくなり、折り返して消える。
    # 首のくびれの手前の熱を残し、透ける外殻だけにならないようにする。
    jet=scalar('ADD',ratio,short)
    jet=scalar('MULTIPLY_ADD',jet,scalar('MULTIPLY',fluctuation,flutter),jet)
    shell=curve(jet,[(0.,.398),(.374,.722),(.601,.837),(.788,.632),(.943,.079),(.992,.0),(1.,.0)])
    licking=curve(u,[(0.,.0),(.142,.006),(.201,.114),(.268,.956),(.339,1.893),
                     (.416,1.557),(.535,1.216),(.618,.659),(.68,.0),(.76,.0)])
    plume=scalar('MULTIPLY',shell,scalar('MULTIPLY',licking,tongues))
    tails=scalar('MULTIPLY',plume,scalar('MULTIPLY',cooling,active))
    skin=scalar('MULTIPLY_ADD',tails,1.916,skin)
    burn=scalar('MULTIPLY_ADD',skin,exterior,inner)
    # 綿芯の繊維に這う青から、油蒸気の琥珀を経て、折り重なった明るい黄白色へ。
    # 炎の下部は平面で色を切らず、綿芯の端に来た気流にだけ青を残す。
    warm=curve(scalar('ABSOLUTE',x),[(0.,.032),(.041,.029),(.078,.018),(.112,.001),(.178,.0002)])
    t=scalar('MULTIPLY_ADD',wind,.126,scalar('ADD',h,-.063))
    t=scalar('ADD',t,scalar('MULTIPLY_ADD',rush,.164,scalar('ADD',warm,-.088)))
    flame=s.ramp(m,t,[(.046,(.274,.168,.366)),(.102,(.173,.314,.632)),
                      (.134,(.203,.332,.742)),(.181,(1.047,.437,.083)),
                      (.222,(1.092,.473,.022)),(.323,(1.053,.601,.065)),
                      (.442,(1.,.471,.048)),(.679,(1.,.359,.013)),(.929,(1.,.252,.008))])
    light=curve(wind,[(.225,.69),(.45,1.249),(.524,1.144),(.755,.497)])
    pigment=s.vec(m,'ADD',(1.,1.,1.),scale((.0,.68,1.41),scalar('SUBTRACT',light,1.)))
    flame=scale(flame,pigment)
    # 細い高温流の間を低温の油蒸気が抜けてゆく。ガラスのすぐ手前では、
    # 斜めに重なる二枚の明るい面を一本の白い筋に潰さず、片側の縁を温める。
    offset=scale(curl,(.473,.531,.338))
    strands=s.vec(m,'ADD',curlplane,offset)
    streaks=s.noise(m,scale(strands,(4.331,1.64,1.315)),1.24,1.924,.454,.198)
    veil=curve(streaks,[(.112,1.193),(.327,1.173),(.422,.436),(.482,.202),
                           (.558,.672),(.611,1.31),(.72,.459),(.902,.473)])
    warmth=curve(streaks,[(.19,.992),(.361,.681),(.454,.249),(.587,.969),
                         (.666,1.15),(.762,.49),(.844,.388)])
    temper=curve(h,[(.019,0.),(.139,.0),(.187,.083),(.267,.606),(.339,1.),(.922,.916)])
    core=scalar('DIVIDE',inner,scalar('ADD',burn,.0001))
    burn=scalar('MULTIPLY',burn,scalar('MULTIPLY_ADD',temper,scalar('SUBTRACT',veil,1.),1.))
    hot=scale(hue,(1.193,1.147,1.273))
    flame=s.vec(m,'ADD',flame,scale(s.vec(m,'SUBTRACT',hot,flame),core))
    cooling=scale((.071,.844,1.117),scalar('MULTIPLY',temper,scalar('SUBTRACT',warmth,1.)))
    flame=scale(flame,s.vec(m,'ADD',(1.,1.,1.),cooling))
    # 編み芯の上部。外から酸素を受ける面は琥珀のまま、内側の燃焼帯は白く熱する。
    flare=curve(h,[(.112,0.),(.144,.012),(.181,.29),(.243,1.1),(.311,1.05),
                   (.434,.754),(.563,.344),(.722,.04),(.947,0.)])
    hottest=curve(r,[(0.,.575),(.41,.792),(.614,1.),(.786,.624),(.907,.163),(.983,.0)])
    flare=scalar('MULTIPLY',flare,scalar('MULTIPLY',hottest,channel))
    flame=scale(flame,s.vec(m,'ADD',(1.,1.,1.),scale((.207,.298,.608),flare)))
    # 寄る前と通過中だけ、蝋燭側と共有する発光場へ滑らかに接続。
    close=s.node(m,'Value').outputs[0]
    s.feed(m,flicker,0,scalar('MULTIPLY_ADD',close,scalar('SUBTRACT',burn,mass),mass))
    s.feed(m,gas,0,s.vec(m,'ADD',hue,scale(s.vec(m,'SUBTRACT',flame,hue),close)))
    def expose(g):
        close.default_value=smooth(1584.,1614.,g)*smooth(1709.,1694.,g)
        insert=smooth(1601.,1634.,g)*smooth(1701.,1687.,g)
        lamp.base.location.z-=.00547*insert
        lamp.light.location.z-=.00547*insert
        # 先端の伸縮が芯の幅を変えないよう、根元の領域は実寸に近付ける。
        lamp.base.scale.x+=(.1245-lamp.base.scale.x)*insert*.917
        lamp.base.scale.y+=(.092-lamp.base.scale.y)*insert*.891
        lamp.base.scale.z+=(.098-lamp.base.scale.z)*insert*.792
        lamp.bounce.data.energy*=1.+1.29*smooth(1602.,1638.,g)*smooth(1695.,1679.,g)
        lamp.bounce.data.energy*=1.-.747*insert
        lamp.heat.default_value*=1.+(.047-.218*smooth(1669.,1689.,g))*insert
        from math import sin
        puff.default_value=.514*sin(.267*(g-1656.))-.294*sin(.466*(g-1665.))
        drift.inputs[2].default_value=-.1081*(g-1652.)
        for light,energy in facets:
            light.data.energy=3.23*energy*lamp.light.data.energy/2.73*smooth(1561.,1628.,g)*smooth(1692.,1672.,g)
    return expose
