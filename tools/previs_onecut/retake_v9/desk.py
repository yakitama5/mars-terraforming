"""04 針を着ける。05 同じ画面位置から針を離し、右の図から左の白点を追う。"""
import math
import bpy
from mathutils import Vector

import stage as s
import craft as c
from clock9 import ease, smooth, blend


def etched():
    """手が触れる部分は鈍く光り、溝には褐色や緑の酸化膜を残す。"""
    m,sh,p=s.pigment("Divider • brass",metal=.916)
    def mad(a,b,c):
        return s.mathnode(m,"MULTIPLY_ADD",a,b,c)
    grain=s.noise(m,p,307.,4.7,.59,.382)
    sulphur=s.noise(m,p,85.,6.,.61,.29)
    tool=s.vec(m,"MULTIPLY",p,(1.,1.,16.))
    turns=s.noise(m,tool,213.,3.,.591,.194)
    scratches=s.noise(m,s.vec(m,"MULTIPLY",p,(1.,1.,.032)),2809.,4.,.554,.241)
    patina=mad(grain,.442,mad(sulphur,.732,mad(turns,.192,-.179)))
    metal=s.ramp(m,patina,[(.21,(.236,.171,.104)),(.347,(.354,.282,.177)),
          (.465,(.479,.359,.191)),(.583,(.597,.465,.277)),
          (.723,(.726,.577,.343)),(.91,(.883,.75,.51))])
    s.feed(m,sh,"Base Color",s.vec(m,"MULTIPLY",metal,(.766,.772,.769)))
    gloss=s.ramp(m,patina,[(.218,(.564,)*3),(.383,(.391,)*3),(.51,(.262,)*3),
                       (.61,(.213,)*3),(.729,(.171,)*3)])
    s.feed(m,sh,"Roughness",mad(scratches,-.153,mad(turns,.14,gloss)))
    s.bump(m,sh,mad(turns,.136,mad(scratches,.267,grain)),.000043,.37)
    return m


def lid():
    import random
    rng=random.Random(1737)
    for k in range(-5,6):
        x=k*.092-.043
        m,bs,p=s.pigment("Chart table • salt oak")
        def mad(a,b,c):
            return s.mathnode(m,"MULTIPLY_ADD",a,b,c)
        # 板ごとに異なる年輪と導管。長手方向の湾曲は、導管の幅に比べて十分ゆるくする。
        q=s.vec(m,"ADD",p,(.161*k,.167*math.sin(k*3.641),.091*k))
        age=s.noise(m,q,6.,2.,.48,.043)
        ripple=s.noise(m,q,12.,3.,.51,.041)
        bend=mad(age,.0127,mad(ripple,.00143,.0))
        slow=s.vec(m,"ADD",q,s.vec(m,"MULTIPLY",bend,(1.,0.,.36)))
        split=s.vec(m,"MULTIPLY",slow,(1.,.0158,.84))
        fibre=s.noise(m,split,647.,3.1,.534,.024)
        grain=s.noise(m,split,124.,2.8,.562,.061)
        pores=s.noise(m,s.vec(m,"MULTIPLY",q,(1.,.063,1.)),963.,2.12,.529,.087)
        cut=mad(fibre,.451,mad(grain,.474,mad(age,.253,-.093+.048*math.sin(k*2.51))))
        rings=s.ramp(m,grain,[(.26,(.663,)*3),(.38,(.735,)*3),(.398,(.89,)*3),(.501,(1.,)*3),
                              (.633,(.75,)*3),(.666,(.418,)*3),(.698,(.869,)*3)])
        color=s.ramp(m,cut,[(.184,(.022,.008,.003)),(.348,(.057,.022,.008)),
                 (.42,(.084,.037,.014)),(.52,(.137,.064,.026)),(.63,(.184,.077,.036)),
                 (.834,(.25,.153,.088))])
        # 飛沫が繋がる水溜まりは木目と独立させ、水膜が埋めた範囲は導管の起伏を抑える。
        area=s.noise(m,s.vec(m,"MULTIPLY",q,(1.,.738,.527)),39.,4.6,.552,.21)
        tide=s.noise(m,q,114.,4.3,.551,.071)
        mask=mad(area,.822,mad(tide,.182,.037*math.sin(k*4.41)))
        film=s.ramp(m,mask,[(.292,(.011,)*3),(.398,(.086,)*3),(.487,(.219,)*3),
                           (.518,(.467,)*3),(.554,(.816,)*3),(.707,(.965,)*3)])
        s.feed(m,bs,"Specular IOR Level",mad(film,.069,.121))
        s.feed(m,bs,"Roughness",mad(film,-.245,.627))
        s.feed(m,bs,"Coat Weight",mad(film,.218,.012))
        s.feed(m,bs,"Coat Roughness",mad(film,-.197,mad(tide,.082,.269)))
        s.feed(m,bs,"Coat IOR",1.333)
        s.feed(m,bs,"Base Color",s.vec(m,"MULTIPLY",s.vec(m,"MULTIPLY",color,rings),mad(film,-.328,1.155)))
        grooves=s.mathnode(m,"MAXIMUM",mad(fibre,-2.28,.848),0.)
        texture=mad(cut,.792,mad(pores,.262,mad(grooves,-.549,-.502)))
        bump=mad(texture,mad(film,-.683,1.),mad(film,.33,mad(area,.238,0.)))
        s.bump(m,bs,bump,.000573,.692)
        c.box("Sea chest", (x,0.,-.01853), (.0901,1.,.036),m,
              bevel=.00135,roll=-.131)
    water,bs,_=s.pigment("Spindrift • beads",(.931,.887,.821),rough=.075)
    s.feed(water,bs,"Transmission Weight",.847)
    s.feed(water,bs,"IOR",1.333)
    # 小さな飛沫の群を板の継ぎ目に沿わせ、紙の端は避ける。
    shape=[(0.,.001),(.0,.89),(.064,.971),(.139,.956),(.257,.853),
           (.337,.664),(.389,.355),(.407,.004)]
    for i in range(12):
        y=rng.uniform(.141,.216)
        x=rng.choice((-.181,-.089,.003,.095))+math.tan(.131)*y+rng.choice((-.011,.009,.019))
        for j in range(rng.randint(1,4)):
            a,b=x+rng.gauss(0.,.0047),y+rng.gauss(0.,.0033)
            if b<.142 or abs(b-.1713)<.003:
                continue
            bead=c.lathe("Brine",shape,water,sides=24)
            r=rng.uniform(.000642,.00231)*(.57 if j else 1.)
            bead.scale=(r*rng.uniform(1.07,1.83),r,r*rng.uniform(.458,1.03))
            bead.rotation_euler.z=rng.gauss(0.,.21)
            bead.location=(a,b,-.000601)
    glint = s.light("Oil • window", 'AREA',(1.,.73,.443),.136,(-.149,.394,.156),
                   (-.107,.184,-.0),(.031,.0092))
    receivers=bpy.data.collections.new("Chest • reflected wick")
    for obj in bpy.context.scene.objects:
        if obj.name.startswith(("Sea chest","Brine")):
            receivers.objects.link(obj)
    # 水面の返りを木と水滴の両方に写す。縦長の白い塊にしない。
    for i,(x,h,d,power) in enumerate([(-.028,.119,.036,.063),(.134,.141,.063,.061),(-.221,.138,.037,.066)]):
        wick=s.light("Wet • sill", 'AREA',(.681,.797,1.),power*.479,(x,.378,h),
                     (x,.189,0.),(d,.009))
        wick.light_linking.receiver_collection=receivers
        wick.visible_diffuse=False
    glint.light_linking.receiver_collection=receivers
    glint.visible_diffuse=False


def cuff(fabric,parent):
    # 羊毛の袖口。筒状の折り返しと縦の襞を、灯に近い端ほど強く絞る。
    rows,sides=94,96
    points=[]
    for j in range(rows):
        t=j/(rows-1.)
        y=t*.204-.115
        fold=.013*math.sin(5.8*t)+.006*math.sin(18.1*t)
        for k in range(sides):
            a=k*math.tau/sides
            w=t+.019*math.sin(a*3.+1.6)+.012*math.sin(a*8.)
            rib=math.exp(-((w-.729)/.037)**2)+.62*math.exp(-((w-.793)/.029)**2)
            crease=.006*math.cos(a*7.+4.*t)+.0037*math.cos(a*13.-3.*t)
            r=.046+.019*(1.-t)+fold+crease+.0068*rib
            points.append((r*math.cos(a)+.009*math.sin(t*7.31),y,.288*r*math.sin(a)))
    quads=[]
    for j in range(rows-1):
        for k in range(sides):
            a,b=j*sides+k,j*sides+(k+1)%sides
            quads.append((a,a+sides,b+sides,b))
    quads.extend([list(range(sides)),list(reversed(range((rows-1)*sides,rows*sides)))])
    sleeve=c.mesh("Reaching sleeve • shade",points,quads,fabric,parent,smooth=True)
    sleeve.rotation_euler.z=-.391
    sleeve.visible_camera=False
    return sleeve


def crossing(mark,parent,ribbon):
    # 袖が油灯を遮る。主灯は固定し、場所が変わる瞬間の間接光だけ別に落とす。
    sc = bpy.context.scene
    key = sc.objects["Study • reading lamp" if parent else "Oil wick"]
    cloth=s.pigment("Wool • dark sailcloth",(.007,.004,.003),rough=.96)[0]
    sleeve=cuff(cloth,parent)
    loc=key.location.copy()
    if parent:
        loc=parent.rotation_euler.to_quaternion().inverted()@(loc-parent.location)
    secondary = [(obj.data, obj.data.energy) for obj in sc.objects
                 if obj.type=='LIGHT' and obj not in (key,ribbon)]
    sky = sc.world.node_tree.nodes['Background'].inputs[1]
    strength = sky.default_value
    def shade(f,t):
        # 袖の影が画面を覆った間に、船室の余光と軒下の余光を切り替える。
        offset=.0107*max(-34.,min(43.,t+1.39))
        # 針を引く手は背後の窓側へ上げる。真横に抜くと、敷板を照らす返りをもう一度遮る。
        lift=smooth(4.,23.,t) if parent else 0.
        travel=.0041*max(-12.,min(12.,t))
        sleeve.location=mark.lerp(loc,.463)+Vector((offset,travel+.142*lift,.213*lift))
        s.key(sleeve,f,'location')
        amount=smooth(-5.9,-1.9,t)*smooth(9.4,2.7,t)
        sky.default_value=strength*(1.+.439*amount)
        s.key(sky,f,'default_value')
        for data,power in secondary:
            data.energy=power*(1.-(.906 if parent else .958)*amount)
            s.key(data,f,'energy')
        ribbon.data.energy=.099*(1.-.969*amount)*(1. if parent else smooth(89.,109.,f))
        s.key(ribbon.data,f,'energy')
    return shade


def light():
    # 風下の窓と低いオイルランプ。画外を横切る袖が主光を短く遮る。
    s.world((.23,.285,.38), .063)
    lamp = s.light("Oil wick", 'AREA', (1.,.649,.379), 3.86, (-.342,-.201,.139),
                   (-.016,0.,.001), (.0072,.0101))
    s.light("Night return", 'AREA', (.34,.58,1.), .65,
            (.086,.39,.309),(0.,0.,0.),(.303,.175))
    s.light("Brass tracer", 'AREA', (1.,.81,.51),  .084, (-.126,-.26,.32), (.02,0.,.06), (.114,.024))
    return lamp


def observe(cam, f, leg, meta):
    t = f-1.
    first = Vector((*meta["first"],0.))
    peak = Vector((*meta["peak"],0.))
    path = ease(13.,119.,t)
    a = first.lerp(peak,path)
    # 退いたときに紙の端を見せてから、暗部の塗り残しに戻る。
    a.y += .007*math.sin(math.pi*path)
    a.x -= .006*math.sin(math.pi*path)
    out = smooth(-2.,65.,t)
    inward = smooth(72.,156.,t)
    eye = a+Vector((-.026-.036*out+.043*inward,-.128-.098*out+.089*inward,
                    .191+.136*out-.104*inward))
    c.off_axis(cam, eye, a, .4+.123*math.sin(math.pi*path), .5, 57.+13.*inward, 8.5+2.*out+5.8*inward)
    # 一晩目の明暗境界から持ち上げて次の夜へ。白い紙の右端で止めてから引く。
    rise = smooth(11.,38.,t)
    lower = ease(54.,99.,t)
    read = ease(18.,99.,t)
    retreat = ease(116.,148.,t)
    arc = math.sin(math.pi*read)
    p = first.lerp(peak,read)
    p.x += .0021*read+.005*arc+.068*retreat
    p.y += -.001*read+.012*arc+.026*retreat
    p.z += .021*(rise-lower)+.00046*lower+.074*retreat
    turn = ease(14.,91.,t)
    # 紙上の一点を中心にわずかに角度を送り、針を止めても持つ側の慣性を残す。
    settle = .00087*math.sin(.068*t)+.00051*math.sin(.047*t)
    slope = .00053*math.sin(.098*t)
    c.align(leg,p,p+Vector((.077+.021*turn-.046*retreat+settle,
                          .031+.014*turn+.01*arc+slope,.092-.031*turn+.033*retreat)))


def build(sc, draft, cut):
    study = cut == 5
    if study:
        # 06と同じ場所に同じ筒と木台を置く。紙から引く前にも架台の影を落とす。
        import tube
        asset,peak,meta,mount = tube.room(sc)
    else:
        stock, meta = c.sheet_material(study)
        c.paper(stock,meta,chart=True)
        lamp = light()
        lid()
    mat = etched()
    leg = c.needle(mat)
    # 真鍮の側面に映る細い灯。紙まで反射させると墨に灯の始点が写り込む。
    mark = Vector((*meta["first"],0.))
    ribbon = s.light("Oil lamp • brass rim", 'AREA', (1.,.758,.426), .0,
                     mark+Vector((-.199,.044,.012)),mark,(.076,.021))
    ribbon.visible_diffuse = False
    cam = sc.camera
    needles = bpy.data.collections.new("Lamplight • brass only")
    needles.objects.link(leg)
    ribbon.light_linking.receiver_collection = needles
    ribbon.data.size = .114
    ribbon.data.size_y = .061
    ribbon.data.color = (1.,.771,.545)
    if study:
        # 長い芯の映り込み。立てたときにも金属の縁をひと筋読める幅。
        sweep=s.light("Oil lamp • reflected reed",'AREA',(1.,.689,.438),.068,
                      (-.131,.013,.193),(.019,.023,.031),(.035,.118))
        sweep.light_linking.receiver_collection=needles
        sweep.visible_diffuse=False
        for obj in (cam,leg,ribbon,sweep):
            obj.parent = mount
    if not study:
        from navigation import dividers
        move, report = dividers(cam,leg,mat,lamp,meta)
        needles.objects.link(sc.objects["Brass leg • fixed"])
        # 窓の明るい縦枠を両脚の稜線に映す。暖色の油灯の反射と分ける。
        sill=s.light("Dividers • cool edge",'AREA',(.634,.809,1.),.206,
                     (.113,.012,.176),(.042,.012,.043),(.012,.179))
        sill.light_linking.receiver_collection=needles
        sill.visible_diffuse=False
        still=s.light("Compass • rail", "AREA", (.584,.751,1.), .146,
                      (.194,.196,.012),(.024,.017,.041),(.137,.044))
        still.light_linking.receiver_collection=needles
        still.visible_diffuse=False
    else:
        move = lambda f: observe(cam,f,leg,meta)
        def report(sc,f):
            axis = [s.follow(sc,leg.matrix_world@Vector((0.,0.,mm*.001))) for mm in (0,11,22,33)]
            return dict(marks=tube.fixpoints(sc),tip=axis[0],axis=axis,altitude=leg.location.z,
                        peak=s.follow(sc,peak),paper=meta['sha256'],verified_assets=[asset])
    pass_shadow = crossing(mark,mount if study else None,ribbon)
    for f in range(0, sc.frame_end+2):
        move(f)
        pass_shadow(f,f-.5 if study else f-120.5)
        s.camera_key(cam,f)
        s.key(cam.data,f,'shift_x','shift_y')
        s.key(leg,f,'location','rotation_quaternion')
        if not study:
            s.key(lamp.data,f,'energy')
    return lambda f: None, report
