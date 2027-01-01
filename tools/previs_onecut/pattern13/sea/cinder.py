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
                        ((.14,.029),(.354,.07),(.451,.12),(.536,1.076),(.604,2.24),(.743,3.33))])
    s.feed(fabric,yarn,'Emission Strength',s.mathnode(fabric,'MULTIPLY',existing,coal))
    s.feed(fabric,yarn,'Emission Color',(1.,.065,.001,1.))
    # 芯の厚みごとに二方向の糸を交互に前へ出す。熱で炭化した毛先は丸まって落ちる。
    from math import cos,pi
    for i,fibre in enumerate(sorted((f for f in lamp.root.children if f.name.startswith("Oil-soaked plait")),key=lambda f:f.name)):
        for j,pt in enumerate(fibre.data.splines[0].points):
            t=j/24.
            radius=1.+.052*cos(4.325*pi*t+(i//43)*pi+1.01)
            pt.co.x*=radius
            pt.co.y*=radius
        fibre.data.bevel_depth=.000608
        fibre.data.bevel_resolution=2
    for hair in lamp.root.children:
        if hair.name.startswith("Char • staple"):
            line=hair.data.splines[0].points
            base=line[0].co.z
            for pt in line:
                pt.co.z=base+.367*(pt.co.z-base)
                pt.co.x*=.986
                pt.co.y*=.986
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
        glints.append((bar,.0438))
    return glints


def sheet(lamp):
    collar(lamp)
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
            haze=s.mathnode(mat,'MULTIPLY_ADD',inner,.114,.0197)
            s.feed(mat,sh,'Roughness',s.mathnode(mat,'MAXIMUM',rough,haze))
            layer=sh.inputs['Base Color'].links[0].from_socket
            s.feed(mat,sh,'Base Color',s.vec(mat,'MULTIPLY',layer,layer))
    if len(receivers.objects)!=1:
        raise RuntimeError("ほやの反射先が一つでない")
    cells(lamp.root,receivers)
    facets=guards(lamp)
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
            (1.,(.082,-.25,.144),.0042,.047,.00194)):
        # 磨いた留め具の軟らかな返りと芯の細い照り。火屋を透過する光はぼかさない。
        for w,h,power in ((2.5,1.97,.581),(1.2,1.48,.455),(.434,1.215,.268)):
            name="Streak • brass return "+str(len(facets))
            lamp_glow=s.light(name,'AREA',(1.,.444,.157),energy,source,
                              (.029*side,-.095,.162),(width*w,high*h))
            lamp_glow.data.shape='ELLIPSE'
            lamp_glow.parent=lamp.root
            lamp_glow.light_linking.receiver_collection=receivers
            lamp_glow.visible_transmission=False
            lamp_glow.visible_diffuse=False
            facets.append((lamp_glow,(2.947 if abs(source[0])<.174 else 2.611)*energy*power))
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
    # 油火から蝋へ渡す共通の光に触れず、横風でちぎれた低温の縁だけを銅色にする。
    edge=hue.node.inputs[1].links[0].from_node.inputs[0].links[0].from_socket
    flow=lamp.drift.node.outputs[0]
    # 奥行きにも連続させ、ほやの曲面を透かして見る薄い発光層を作る。
    n=s.node(m,'TexNoise')
    s.feed(m,n,"Vector",s.vec(m,"MULTIPLY",flow,(1.37,.67,1.21)))
    for port,v in [('Scale',2.39),('Roughness',.49),('Detail',2.3),('Distortion',.281)]:
        s.feed(m,n,port,v)
    fold=s.vec(m,'SUBTRACT',n.outputs[1],(.5,.5,.5))
    folded=s.vec(m,'ADD',flow,s.vec(m,'MULTIPLY',fold,(.247,.048,.161)))
    field=s.noise(m,s.vec(m,'MULTIPLY',folded,(3.171,.217,1.117)),1.659,1.85,.472,.225)
    profile=[(.04,.132),(.312,.228),(.392,1.492),(.417,2.016),(.448,.562),
             (.489,.161),(.553,.392),(.613,1.747),(.687,2.113),(.773,.491),(.94,.261)]
    density=s.ramp(m,field,[(u,(v,)*3) for u,v in profile])
    tint=s.ramp(m,field,[(.17,(1.08,.493,.272)),(.4,(1.071,.935,.978)),
                  (.471,(1.027,.769,.481)),(.527,(1.019,.521,.363)),
                  (.621,(1.063,.837,.704)),(.684,(1.,.949,.835)),(.857,(1.06,.703,.526))])
    height=s.channel(m,'SeparateXYZ',s.node(m,'TexCoord').outputs['Generated'],port=2)
    layer=s.ramp(m,height,[(u,(v,)*3)for u,v in
                          ((0.,0.),(.124,.0),(.212,.367),(.329,1.),(.772,1.),(.963,.548))])
    press=s.node(m,'Value').outputs[0]
    alpha=s.mathnode(m,'MULTIPLY',layer,press)
    energy=s.mathnode(m,'MULTIPLY_ADD',alpha,s.mathnode(m,'SUBTRACT',density,1.),1.)
    # 平芯の上端には薄い気化層を残す。上昇流の明暗を保ちつつ芯の輝度を維持する。
    root=s.ramp(m,height,[(u,(v,)*3)for u,v in
                       ((.0,.0),(.034,.88),(.12,.738),(.218,.152),(.709,.049),(.843,.0))])
    base=s.mathnode(m,'MULTIPLY_ADD',press,root,1.)
    xy=s.vec(m,'SUBTRACT',s.node(m,'TexCoord').outputs['Generated'],(.5,.5,.0))
    xy=s.vec(m,'MULTIPLY',xy,(1.,1.,.0))
    radius=s.channel(m,'VectorMath',xy,operation='LENGTH',port=1)
    # 平芯の縁を包んで立ち上がる薄い青色の気化層。芯の幅は約26 mm。
    mouth=s.ramp(m,radius,[(u,(v,)*3)for u,v in
                        ((.0,.018),(.059,.024),(.083,.058),(.117,.152),(.14,.046),(.161,.0))])
    ground=s.ramp(m,height,[(u,(v,)*3)for u,v in
                        ((.0,.0),(.051,.0),(.086,.352),(.114,.74),(.149,.993),(.195,.621),(.259,.0))])
    hem=s.mathnode(m,'MULTIPLY',mouth,s.mathnode(m,'MULTIPLY',ground,press))
    # 編み芯の外周で気化する油。炎の横幅を広げた分を戻し、11 mmの周縁に沿わせる。
    annulus=s.vec(m,'MULTIPLY',xy,(1.381,1.,.0))
    wick=s.channel(m,'VectorMath',annulus,operation='LENGTH',port=1)
    ripple=s.mathnode(m,'MULTIPLY_ADD',field,.068,-.0326)
    circumference=s.mathnode(m,'ADD',wick,ripple)
    vapour=s.ramp(m,circumference,[(u,(v,)*3)for u,v in
                    ((.023,.0),(.077,.078),(.106,.26),(.133,1.39),(.156,.641),(.175,.0))])
    hot=s.ramp(m,height,[(u,(v,)*3)for u,v in
               ((.052,.0),(.094,.37),(.136,1.04),(.172,.826),(.24,.479),(.314,.0))])
    rim=s.mathnode(m,'MULTIPLY',vapour,s.mathnode(m,'MULTIPLY',hot,press))
    plume_root=s.ramp(m,field,[(u,(v,)*3)for u,v in
                       ((.15,.08),(.387,.759),(.48,1.652),(.545,.227),(.615,.216),(.7,1.489),(.84,.279))])
    hem=s.mathnode(m,'MULTIPLY_ADD',rim,plume_root,hem)
    # 炎から離れる端で気体が冷え、横風に広がった流れの末端から消える。
    fray=s.mathnode(m,'MULTIPLY_ADD',field,.083,radius)
    tail=s.ramp(m,fray,[(u,(v,)*3)for u,v in
                       ((.04,.0),(.177,.0),(.224,.419),(.269,1.52),(.37,1.592))])
    loft=s.mathnode(m,'MULTIPLY_ADD',tail,s.mathnode(m,'MULTIPLY',press,-1.),1.)
    # 端の舌は内側の気化層とは速度が異なる。横に溜まらず小さく裂けて先に昇る。
    wind=s.node(m,'CombineXYZ')
    outfall=s.vec(m,'ADD',folded,wind.outputs[0])
    wavering=s.noise(m,s.vec(m,'MULTIPLY',outfall,(3.051,1.71,.988)),2.19,2.29,.526,1.12)
    diffusion=s.ramp(m,wavering,[(k,(v,)*3)for k,v in
                            ((.12,.138),(.354,.06),(.467,.848),(.514,1.),(.61,.096),(.792,.803))])
    high=s.ramp(m,height,[(k,(v,)*3)for k,v in
                            ((.11,.0),(.317,.0),(.534,.859),(.69,.966),(.843,.852),(.987,.047))])
    fringe=s.ramp(m,fray,[(.089,(.0,)*3),(.167,(.443,)*3),(.211,(.87,)*3),(.281,(1.,)*3)])
    cut=s.mathnode(m,'MULTIPLY',s.mathnode(m,'MULTIPLY',high,fringe),press)
    gust=s.mathnode(m,'MULTIPLY_ADD',diffusion,1.613,-1.588)
    duct=s.mathnode(m,'MULTIPLY_ADD',cut,gust,1.)
    core=s.mathnode(m,'MULTIPLY',mass,s.mathnode(m,'MULTIPLY',energy,base))
    # 芯を画面外へ送る間は、上昇する油の内炎と外炎の境を分離する。
    inside=s.node(m,'Value').outputs[0]
    plume=s.noise(m,s.vec(m,'MULTIPLY',outfall,(4.1,.963,1.58)),2.11,2.63,.544,.458)
    tongues=s.ramp(m,plume,[(u,(v,)*3) for u,v in
                      ((.241,.041),(.389,.19),(.473,1.392),(.516,1.811),
                       (.559,.378),(.604,.101),(.648,1.716),(.72,1.419))])
    wall=s.mathnode(m,'MULTIPLY_ADD',inside,s.mathnode(m,'SUBTRACT',tongues,1.),1.)
    # 油の蒸発面は芯の内側に収める。上がった蒸気だけが外側へ回り込む。
    spread=s.ramp(m,height,[(u,(v,)*3)for u,v in
                            ((.0,.047),(.089,.059),(.142,.069),(.232,.112),(.355,.189),(.51,.436))])
    margin=s.mathnode(m,'SUBTRACT',radius,spread)
    taper=s.ramp(m,margin,[(.0,(.0,)*3),(.009,(.646,)*3),(.029,(1.,)*3)])
    gather=s.mathnode(m,'MULTIPLY_ADD',taper,s.mathnode(m,'MULTIPLY',press,-1.594),1.)
    core=s.mathnode(m,'MULTIPLY',core,s.mathnode(m,'MULTIPLY',wall,gather))
    s.feed(m,flicker,0,s.mathnode(m,'MULTIPLY_ADD',s.mathnode(m,'MULTIPLY',loft,duct),core,hem))
    shift=s.vec(m,'MULTIPLY',s.vec(m,'SUBTRACT',tint,(1.,1.,1.)),alpha)
    ember=s.vec(m,'MULTIPLY',(2.46,-1.897,.163),s.mathnode(m,'MULTIPLY',edge,press))
    copper=s.vec(m,'ADD',hue,ember)
    # 根元では赤熱した綿が気化層に透ける。その上は炎の青へ連続してつなぐ。
    foot=s.ramp(m,height,[(.042,(.041,.014,.319)),(.111,(.011,.025,.159)),(.143,(.019,.006,.083)),(.167,(.0,)*3)])
    low=s.channel(m,'SeparateXYZ',foot,port=0)
    copper=s.vec(m,'ADD',copper,s.vec(m,'MULTIPLY',foot,press))
    mask=s.mathnode(m,'MULTIPLY',low,press)
    copper=s.vec(m,'MULTIPLY',copper,s.vec(m,'ADD',(1.,1.,1.),s.vec(m,'MULTIPLY',(.0,.0,-1.919),mask)))
    # 気化する綿の周縁だけに濃い青を残し、油蒸気が立ち上がる筋に赤熱を重ねる。
    ignite=s.ramp(m,height,[(.083,(.038,.012,.0)),(.134,(.436,.089,.0)),
                            (.169,(.788,.196,.003)),(.214,(.176,.002,.0)),(.267,(.0,)*3)])
    rimlight=s.mathnode(m,'MULTIPLY',s.mathnode(m,'MULTIPLY',vapour,plume_root),press)
    copper=s.vec(m,'ADD',copper,s.vec(m,'MULTIPLY',ignite,rimlight))
    s.feed(m,gas,0,s.vec(m,'MULTIPLY',copper,s.vec(m,'ADD',(1.,1.,1.),shift)))

    def expose(g):
        # 転換の途中で油膜の発光を消し、工房側と同じ気流に戻す。
        press.default_value=(.532+.083*smooth(1635.,1656.,g)*smooth(1694.,1683.,g))*smooth(1598.,1631.,g)*smooth(1703.,1690.,g)
        # 編んだ芯の毛羽の間から気化する。芯を離れる前に元の高さへ戻す。
        insert=smooth(1616.,1651.,g)*smooth(1697.,1682.,g)
        lamp.base.location.z-=.00547*insert
        lamp.light.location.z-=.00547*insert
        # 平たい灯芯の左右に滲み出た燃料が燃える。灯心の上の幅を増やす。
        lamp.base.scale.x*=1.+(.314+.073*smooth(1627.,1645.,g)*smooth(1679.,1661.,g))*insert
        lamp.base.scale.z*=1.+.144*insert
        lamp.bounce.data.energy*=1.+1.29*smooth(1602.,1638.,g)*smooth(1695.,1679.,g)
        lamp.bounce.data.energy*=1.-.747*insert
        lamp.heat.default_value*=1.-(.265+.194*smooth(1669.,1682.,g))*insert
        inside.default_value=(.196+.746*smooth(1640.,1672.,g))*smooth(1610.,1641.,g)*smooth(1705.,1695.,g)
        wind.inputs[2].default_value=-.0176*(g-1652.)
        for light,energy in facets:
            light.data.energy=3.23*energy*lamp.light.data.energy/2.73*smooth(1561.,1628.,g)*smooth(1698.,1681.,g)
    return expose
