"""06。窓の石、木の受け台と、革を巻いた初期屈折望遠鏡。"""
import math

import bpy
from mathutils import Vector, Quaternion
import numpy as np

import stage as s
import craft as c
from clock9 import ease, smooth, blend
from marine import optical
import sleeve
import masonry

PITCH = math.radians(10.8)
AXIS = Vector((0., math.cos(PITCH), math.sin(PITCH)))
BASE = Vector((0., 0., .076))
PUPIL = BASE + AXIS*.007
FOLIO = Vector((.285, .161, .0071))
TURN = -.18
ROLL = Quaternion((0., 0., 1.), TURN)


def hide():
    mat, shader, p = s.pigment("Oxblood • Morocco leather")
    dye = s.noise(mat,p,54.,6.,.64,.18)
    wrinkles = s.noise(mat,s.vec(mat,'MULTIPLY',p,(1.,1.,3.8)),132.,5.,.62,.52)
    cell = s.grain_cell(mat,p,856.)
    patina = s.mathnode(mat,"MULTIPLY_ADD",wrinkles,.52,s.mathnode(mat,"MULTIPLY",dye,.48))
    rgb = s.ramp(mat,patina,[(.23,(.018,.006,.003)),(.41,(.054,.015,.007)),
                       (.55,(.11,.033,.012)),(.67,(.19,.077,.032)),(.82,(.33,.157,.045))])
    s.feed(mat,shader,'Base Color',rgb)
    s.feed(mat,shader,'Roughness',s.mathnode(mat,"MULTIPLY_ADD",dye,-.29,.56))
    s.feed(mat,shader,'Coat Weight',.105)
    s.feed(mat,shader,'Coat Roughness',.29)
    relief = s.mathnode(mat,"MULTIPLY_ADD",cell,.32,wrinkles)
    s.bump(mat,shader,relief,.00115,.78)
    return mat


def rim(name, parent, mat, z, thickness, radius, lumen):
    e = min((radius-lumen)*.32, thickness*.21, .00068)
    p = [(z,lumen+e),(z,radius-e),(z+.24*e,radius-e*.28),(z+e,radius),
         (z+thickness-e,radius),(z+thickness-.24*e,radius-.28*e),
         (z+thickness,radius-e),(z+thickness,lumen+e),(z+thickness-e,lumen),(z+e,lumen)]
    return c.lathe(name,p,mat,parent,320 if z < .007 else 160)


def spun_brass():
    """平らに見える真鍮の縁にも、旋盤の送りと指で磨かれた浅いふくらみがある。"""
    m,bs,p=s.pigment("Brass • thumb polish",metal=.961)
    radius=s.channel(m,"VectorMath",s.vec(m,"MULTIPLY",p,(1.,1.,0.)),operation="LENGTH",port=1)
    pre=s.noise(m,p,401.,5.,.59,.221)
    scratch=s.noise(m,p,3100.,4.,.615,.174)
    stain=s.noise(m,p,145.,5.,.615,.109)
    # 切り込みは刃の一周ごとに約0.24mm。外周へ向かうほど浅くなる。
    radial=s.mathnode(m,"MULTIPLY_ADD",radius,26611.,s.mathnode(m,"MULTIPLY",pre,1.34))
    tool=s.mathnode(m,"SINE",radial)
    fine=s.mathnode(m,"SINE",s.mathnode(m,"MULTIPLY",radial,.3861))
    grooves=s.mathnode(m,"MULTIPLY_ADD",tool,.064,s.mathnode(m,"MULTIPLY_ADD",fine,.047,.958))
    mix=s.mathnode(m,"MULTIPLY_ADD",pre,.383,s.mathnode(m,"MULTIPLY",stain,.283))
    mix=s.mathnode(m,"MULTIPLY_ADD",scratch,.334,mix)
    brass=s.ramp(m,mix,[(.162,(.087,.084,.052)),(.352,(.327,.217,.109)),
                 (.422,(.586,.392,.191)),(.516,(.692,.446,.187)),
                 (.581,(.842,.617,.211)),(.728,(.981,.768,.346))])
    s.feed(m,bs,"Base Color",s.vec(m,"MULTIPLY",grooves,brass))
    fuzz=s.mathnode(m,"MULTIPLY_ADD",grooves,-.154,.492)
    s.feed(m,bs,"Roughness",s.mathnode(m,"MULTIPLY_ADD",mix,-.31,fuzz))
    bump=s.mathnode(m,"MULTIPLY_ADD",scratch,.612,s.mathnode(m,"MULTIPLY",grooves,.236))
    s.bump(m,bs,bump,.000021,.275)
    return m


def collar(barrel,mat):
    # 内縁には光を散らさない取り付け角、外側には指が触れる丸面。
    profile=[(.000639,.0146),(.000214,.01476),(.000039,.015014)]
    for i in range(27):
        t=i/26.
        profile.append((.00002+.000251*(t*2.-1.)**2-.00027,.01527+t*.00513))
    profile.extend([(.00016,.02073),(.000413,.02094),(.000697,.021),
                    (.00331,.021),(.003863,.02083),(.004,.02042),
                    (.004,.0151),(.00376,.01474),(.00342,.0146)])
    ring=c.lathe("Ferrule",profile,mat,barrel,704)
    inside=s.pigment("Eye shade • darkened brass",(.137,.078,.028),.741,.319)[0]
    ring.data.materials.append(inside)
    for face in ring.data.polygons:
        if face.index//704 in (0,1,len(profile)-1,len(profile)-2):
            face.material_index=1
    return ring


def drawtube():
    barrel = s.obj("Occhiale • 1610")
    c.align(barrel,BASE,BASE+AXIS)
    gold = c.aging("Oxidized brass",.56,.307)
    bronze = c.aging("Bronze • knurls",.31,.41)
    lining = s.pigment("Blackened interior",(.0031,.0022,.0018),.263,.518)[0]
    shell = hide()
    record = sleeve.install(barrel)
    # 端の革を折り返し、型で押した二重の縁取りと簡素な菱紋を付けた。
    outer = sleeve.radius
    cordovan = s.pigment("Morocco • tooled leather",(.043,.013,.005),.07,.49)[0]
    tooling = c.aging("Faded gilt • leaf",.39,.445)
    lo,hi=.085,.144
    c.lathe("Cuff",[(lo,outer(lo)+.00084),(hi-.001,outer(hi)+.00084),
                     (hi,outer(hi)+.000031),(hi,outer(hi)-.001),(lo,outer(lo)-.001)],shell,barrel,144)
    for z in [.094,.099,.108,.129,.137,.14]:
        r=outer(z)+.00118
        rim("Filet",barrel,tooling if z in (.108,.129) else cordovan,z,.00082,r,r-.0014)
    for angle in np.linspace(0.,math.tau,20,endpoint=False):
        def point(delta,z,lift=.00104):
            r=outer(z)+lift
            return math.cos(angle+delta)*r,math.sin(angle+delta)*r,z
        c.thread("Lozenge", [point(0.,.1097),point(.143,.1187),point(0.,.128),point(-.143,.1187)],
                 .00024,tooling,barrel,closed=True)
        c.rod("Tool",point(0.,.1187,.00082),point(0.,.1187,.00125),.001,cordovan,barrel,sides=10)
    # 革片ごとに真鍮の環の下で止める平縫い。長手の一筋以外に継ぎ目を作らない。
    linen = s.pigment("Waxed thread",(.296,.144,.068),0.,.64)[0]
    def knot(v,move=.0,lift=.00008):
        a=2.542+.008*math.sin(4.38*v)+move/outer(v)
        return ((outer(v)+lift)*math.cos(a),(outer(v)+lift)*math.sin(a),v)
    for start,end in ((.142,.458),(.47,.852)):
        c.thread("Rebate",[knot(z) for z in np.linspace(start,end,186)],.000451,cordovan,barrel)
        rng = np.random.default_rng(int(7000*start))
        void = s.pigment("Awl marks",(.0083,.0021,.0013),.01,.78)[0]
        for z in np.arange(start+.0014,end-.00445,.00475):
            sh = rng.uniform(-.00027,.00023)
            rise = rng.uniform(.000318,.00049)
            depth = rng.uniform(.00005,.00016)
            step = .00405+rng.uniform(-.00021,.00026)
            left = -.00088+rng.uniform(-.00019,.00012)
            right = .00079+rng.uniform(-.00012,.00019)
            for ahead,side in ((.0,left),(step,right)):
                middle = z+sh+ahead
                c.rod("Awl",knot(middle,side,-.00038),knot(middle,side,depth),
                      .000571,void,barrel,end=.000524,sides=9)
            pts=[knot(z+sh+step*u,offset,lift) for u,offset,lift in
                 [(.0,left,-.00031),(.134,left+.00015,.00028),
                  (.49,.0,rise),(.84,right-.00015,.00025),(1.,right,-.00032)]]
            c.thread("Lacing",pts,.00028,linen,barrel,2)
    optics = bpy.data.collections.new("Low return • brass")
    for z,d,r,inner,mat in [(0.,.004,.021,.0146,spun_brass()),(.003,.009,.0192,.0148,gold),
                             (.011,.064,.0189,.0143,bronze),
                             (.067,.021,.0254,.0183,gold),(.085,.005,.0257,.0227,bronze),
                             (.457,.014,outer(.457)+.0015,outer(.457)-.0007,gold),
                             (.85,.025,.037,.028,gold),(.869,.009,.038,.028,bronze)]:
        part=collar(barrel,mat) if z==0. else rim("Ferrule",barrel,mat,z,d,r,inner)
        if z<.011:
            optics.objects.link(part)
    for z,r in [(.005,.0196),(.015,.0193),(.062,.0193),(.069,.0261),(.082,.0261),
                (.46,.031),(.854,.0375),(.867,.0374)]:
        rim("Chased bead",barrel,gold,z,.00094,r,r-.0013)
    # 内側に沈む鏡筒を押さえる口輪。平らな断面を残さず受けに沿って光を回す。
    lip = c.aging("Drawtube • lock ring",.64,.395)
    c.lathe("Drawtube • retaining ring",[
        (.06191,.01872),(.06245,.01938),(.06329,.01986),(.06454,.02031),
        (.06563,.02148),(.06612,.02308),(.06642,.02373),(.06687,.0241),
        (.06749,.02421),(.06842,.02409),(.06842,.01861)],lip,barrel,256)
    # 旋盤の送りで付いた二本の細い同心線。縁から内側へ焦点が移る目印にもなる。
    for r in (.01593,.01944):
        rim("Turned line",barrel,bronze,-.000286+.000251*((r-.017835)/.002565)**2,.000111,r,r-.000137)
    # 油灯の真下の低い反射。手前の真鍮にだけ窓台の縁を細く拾う。
    bevel = s.light("Lamp • sill",'AREA',(1.,.657,.378),.0056,
                    (-.069,-.154,.029),PUPIL,(.029,.065))
    bevel.visible_diffuse = False
    bevel.light_linking.receiver_collection=optics
    # ランプの芯と、室内側の白木の縁だけが狭い範囲で映る。内壁を直接照らさない。
    for tag,center,power,span,hue in [
        ("Oil • blade",(-.039,-.179,.073),.018,(.0093,.124),(1.,.839,.643)),
        ("Bounce • reed",(.109,-.237,.004),.011,(.016,.134),(.79,.853,1.))]:
        edge=s.light(tag,'AREA',hue,power,center,BASE,span)
        edge.visible_diffuse=False
        edge.light_linking.receiver_collection=optics
    rim("Eye well",barrel,lining,.004,.033,.0158,.0129)
    rim("Field stop",barrel,lining,.017,.009,.0139,.000001)
    # 凸面に窓の照り返しが流れる。瞳の光は軸に乗ったときにだけ見える。
    crystal, bs, p = s.pigment("Crown glass", (.0011,.0018,.0031),.0,.151)
    s.feed(crystal,bs,'IOR',1.52)
    s.feed(crystal,bs,'Coat Weight',.32)
    s.feed(crystal,bs,'Coat Roughness',.175)
    # ガラスと内筒が接する研磨面に、上の空からの淡い照り返しを細く残す。
    # 筒を回したときにも光の弧はレンズの縁に沿う。像の見え始めで消灯する。
    tangent = s.vec(crystal,'MULTIPLY',p,(1./.0129,1./.0129,0.))
    radius = s.channel(crystal,'VectorMath',tangent,operation='LENGTH',port=1)
    toward = s.channel(crystal,'VectorMath',tangent,(.811,.585,0.),operation='DOT_PRODUCT',port=1)
    edge = s.ramp(crystal,radius,[(.82,(0.,)*3),(.896,(.047,)*3),(.929,(.41,)*3),
                                 (.952,(1.,)*3),(.991,(.013,)*3)])
    daylight = s.ramp(crystal,toward,[(.15,(0.,)*3),(.62,(.27,.39,.51)),(.976,(.67,.81,1.))])
    s.feed(crystal,bs,'Emission Color',s.vec(crystal,'MULTIPLY',edge,daylight))
    strength = bs.inputs['Emission Strength']
    for f,bounce in ((1,.012),(61,.014),(69,.024),(78,.043),
                     (88,.043),(95,.029),(101,0.)):
        strength.default_value = bounce
        s.key(strength,f,'default_value')
    surface = [(.007+.003*(j/32.)**2, .0137*j/32.+.000001) for j in range(33)]
    lens = c.lathe("Ocular • crown",surface,crystal,barrel,160,False)
    # 薄い凸面に窓の縁からの青い反射を細く残す。焦点の白い像には重ねない。
    glass = bpy.data.collections.new("Pupil • window return")
    glass.objects.link(lens)
    arc = s.light("Pupil • side window","AREA",(.547,.704,.867),.015,
                  (-.079,-.18,.057),PUPIL,(.201,.047))
    arc.data.shape = 'ELLIPSE'
    arc.rotation_quaternion @= Quaternion((0., 0., 1.), math.radians(16.))
    arc.visible_diffuse=False
    arc.light_linking.receiver_collection=glass
    # 窓からの弱い二次反射。暗い瞳の中にも湾曲した外周を細く見せる。
    lip = s.light("Pupil • glazing","AREA",(.47,.608,.91),.0047,
                  (.059,-.156,.132),PUPIL,(.163,.019))
    lip.visible_diffuse=False
    lip.light_linking.receiver_collection=glass
    # 斜めからは空が広く映り、軸に近づくほど窓の上枠に隠れる。
    for f,span in ((1,.112),(64,.112),(78,.047)):
        arc.data.size_y=span
        s.key(arc.data,f,"size_y")
    for glint in (arc,lip):
        energy = glint.data.energy
        for f,amount in ((1,1.67),(65,1.58),(77,1.),(87,1.),(95,.72),(101,0.)):
            glint.data.energy=energy*amount
            s.key(glint.data,f,"energy")
    return record


def plank(offset=(.011, .0, .037), spacing=488., axis=1, pale=None):
    """木口の成長輪と放射方向の細い割れを、板目の導管と同じ材中の座標で振る。"""
    m, bs, p = s.pigment("Sawn oak • quarter and end grain", rough=.78)
    def mad(v,mul,add):
        return s.mathnode(m,"MULTIPLY_ADD",v,mul,add)
    def times(v,mul):
        return s.mathnode(m,"MULTIPLY",v,mul)
    def dim(v,ratio):
        return s.vec(m,"MULTIPLY",v,tuple(ratio if i == axis else 1. for i in range(3)))
    def layer(v,vals):
        return s.ramp(m,v,[(k,(x,)*3) for k,x in vals])
    loc = s.vec(m, "ADD", p, offset)
    taper = s.noise(m,dim(loc,.214),9.74,3.,.54)
    grain = s.noise(m,dim(loc,.158),68.,4.,.575)
    sway = mad(taper,.0192,mad(grain,.002216,-.01071))
    bent = s.vec(m,"ADD",loc,s.vec(m,"MULTIPLY",sway,(1.,.66,-.214)))
    trans = dim(bent,0.)
    x,y = [s.node(m,"SeparateXYZ") for _ in range(2)]
    s.feed(m,x,0,trans)
    s.feed(m,y,0,p)
    a,b = [port for i,port in enumerate(x.outputs) if i!=axis]
    phase = s.mathnode(m,'ARCTAN2',a,b)
    dist = s.channel(m, "VectorMath", trans, operation="LENGTH", port=1)
    width = s.noise(m, trans, 28., 3., .54)
    radial = s.noise(m, dim(bent,.112), 314., 3.1, .572)
    # 幹の太り方は毎年違う。半径に沿って間隔・早材の幅・色の変化を別々に与える。
    # 樹芯から離れた年輪を少し細くし、鉋目とは別に切断面の導管も出す。
    radius = mad(dist,1.,mad(width,.0081,mad(grain,.00196,-.005)))
    annual = s.noise(m,s.vec(m,"MULTIPLY",radius,(1.,0.,0.)),77.,1.8,.408)
    slow = s.mathnode(m,"SINE",times(radius,167.))
    cycle = s.mathnode(m,"SINE",mad(radius,516.,times(annual,.62)))
    annual_width = mad(slow,.74,mad(cycle,.288,mad(annual,1.21,times(radial,.264))))
    ring = mad(radius,spacing,annual_width)
    band = s.mathnode(m, "FRACT", ring)
    # 夏材から色が薄れ、次の春の導管の列で短く途切れる。
    vein = s.ramp(m,band,[(0.,(.067,.033,.015)),(.089,(.055,.026,.011)),
         (.185,(.069,.036,.016)),(.331,(.083,.045,.022)),
         (.723,(.078,.04,.017)),(.937,(.068,.035,.015)),(1.,(.067,.033,.015))])
    summer = layer(band,[(0.,1.),(.23,.73),(.39,.18),(.86,.25),(1.,1.)])
    pore = s.noise(m,dim(bent,.063),1167.,2.36,.594,.16)
    pits = layer(pore,[(.169,.94),(.319,.72),(.43,.07),(.544,0.)])
    cell = mad(times(pits,summer),-.892,1.)
    # 放射組織の筋は年輪を横切る。導管とは異なる明暗・長さを持たせる。
    ray = mad(phase,32.76,mad(grain,.187,times(pore,.042)))
    ray = s.mathnode(m,"FRACT",ray)
    beams = layer(ray,[(0.,.97),(.026,.918),(.081,.0),(.972,0.),(1.,.97)])
    warm = layer(grain,[(.21,.81),(.43,.96),(.572,1.08),(.76,1.15)])
    sheen = mad(times(beams,warm),.375,.975)
    dark = s.noise(m, dim(bent,.026),848.,2.8,.56)
    fibre = layer(dark,[(.184,.32),(.353,.638),(.416,.937),(.511,1.04),(.709,1.13)])
    weathering = s.noise(m, loc, 27., 4., .58, .18)
    wear = s.channel(m,"Attribute",attribute_name="oak_wear",port=2)
    stain = mad(wear,.512,mad(width,.52,mad(weathering,.55,-.063)))
    age = s.ramp(m, stain, [(.19,(.45,.445,.497)),(.427,(.798,.797,.869)),
                           (.64,(1.21,1.19,1.171)),(.94,(1.91,2.18,2.58))])
    deposit = s.noise(m,dim(bent,.116),219.,3.18,.55,.383)
    stain = layer(deposit,[(.178,.55),(.33,.68),(.438,.84),(.576,1.12),(.74,1.237)])
    grain_age = layer(annual,[(.16,.87),(.42,.964),(.64,1.066),(.84,1.164)])
    oak = vein
    for g in (age, cell, warm, fibre, sheen, stain, grain_age):
        oak = s.vec(m, "MULTIPLY", oak, g)
    gate = .0
    if axis==1:
        # 木口の芯から伸びる乾燥割れ。平面に描かず、長手方向と高さで不規則に閉じる。
        fine = mad(s.noise(m,bent,124.,3.,.58),.031,-.0155)
        face = layer(mad(y.outputs[1],24.,7.608),[(0.,1.),(.11,.827),(.96,0.)])
        for angle,reach in [(-.678,.0367),(.197,.0299),(.983,.0399),(-.334,.034)]:
            offset = mad(phase,1.,mad(fine,1.,-angle))
            delta = s.mathnode(m,'ABSOLUTE',offset)
            fissure = layer(delta,[(0.,1.),(.0033,.701),(.0076,.0)])
            width = layer(mad(dist,203.,-203.*reach),[(.0,1.),(.78,.23),(1.,0.)])
            gate = mad(times(fissure,face),width,gate)
        oak = s.vec(m,"MULTIPLY",oak,mad(gate,-.863,1.))
    if pale is not None:
        oak = s.vec(m,"MULTIPLY",oak,pale)
    s.feed(m, bs, "Base Color", oak)
    s.feed(m, bs, "Specular IOR Level", .21)
    s.feed(m, bs, "Roughness", mad(weathering,.348,mad(wear,-.211,.58)))
    relief = mad(vein,1.69,mad(cell,.147,mad(fibre,.17,mad(pore,.194,times(gate,-.93)))))
    s.bump(m,bs,relief,.000241,.684)
    return m


def adze(name, loc, size, mat, seed):
    # 鉋で面を取り、稜線の一部を使用で欠く。平面の接触帯は寸法を変えない。
    rng = np.random.default_rng(seed)
    axis = np.array(size)*.5
    def span(h):
        u = np.array([.0,.00022,.00047,.00082,.00124,.00178,.00245,.00342,.00461])
        return np.r_[u-h, np.linspace(.00461-h,h-.00461,max(8,round(2*h/.0015)))[1:-1], h-u[::-1]]
    grid = list(map(span, axis))
    pts, faces, mapping = [], [], {}
    def vertex(idx):
        key = tuple(idx)
        if key not in mapping:
            mapping[key] = len(pts)
            pts.append([float(a[i]) for a,i in zip(grid,idx)])
        return mapping[key]
    for a in range(3):
        b,d = (a+1)%3,(a+2)%3
        for face in (0,len(grid[a])-1):
            tiles = []
            for j in range(len(grid[d])):
                row = []
                for i in range(len(grid[b])):
                    p = [0,0,0]
                    p[a], p[b], p[d] = face, i, j
                    row.append(vertex(p))
                tiles.append(row)
            for row,below in zip(tiles,tiles[1:]):
                for i in range(len(row)-1):
                    corners = (row[i],row[i+1],below[i+1],below[i])
                    faces.append(corners if face else corners[::-1])
    p = np.array(pts)
    phase = p @ rng.standard_normal((3,7))
    fluctuation = np.sin(phase * [84.,151.,337.,652.,946.,2115.,2762.])
    worn = fluctuation @ [.32,.19,.27,.133,.155,.078,.056]
    nicks = np.zeros(len(p))
    for ax in range(3):
        for _ in range(9 if name=="Bench" else 4):
            center = axis*rng.choice([-1,1],size=3)
            center[ax] *= rng.uniform(-1.,1.)
            radius = rng.uniform(.00134,.0039,3)
            radius[ax] *= rng.uniform(1.,2.71)
            q = np.max(np.abs((p-center)/radius),axis=1)
            nicks += np.maximum(0.,1.-q)**1.27 * rng.uniform(1.2,3.97)
    r = np.clip(.00117+.00079*worn+.001*nicks, .00038, .00431)[:,None]
    corner = np.clip(p,r-axis,axis-r)
    normal = p-corner
    outer = np.linalg.norm(normal,axis=1,keepdims=True)
    worn_pts = corner+normal*(r/outer)
    mask = np.clip((outer[:,0]/r[:,0]-1.)*3.1+.235*nicks,0.,1.)
    mask = (mask*np.clip(.732+.48*worn+.219*nicks,0.,1.)).astype("f")
    obj = c.mesh(name, worn_pts.tolist(), faces, mat, smooth=True)
    obj.location = loc
    tone = obj.data.attributes.new("oak_wear","FLOAT","POINT")
    tone.data.foreach_set("value",mask)
    return obj


def cradle():
    oak, vertical = plank(), plank((.047,.037,-.018), 704., axis=2)
    adze("Bench", (0.,.424,.0125),(.111,.634,.025),oak, 347)
    for z in sleeve.SADDLES:
        y = (BASE+z*AXIS).y
        # 斜めに載る円錐台の、木口での切断線を前後別々に求める。
        # 溝の側面は円弧に内接する弦でつなぎ、数μmだけ革を押す。
        sinp, cosp = math.sin(PITCH), math.cos(PITCH)
        def face(dy):
            yc = y+dy
            top = BASE.z+yc*math.tan(PITCH)-.0045
            edge = [(-.050,.024),(.050,.024),(.05,.035),(.045,.042)]
            for h in np.linspace(0.,1.,39):
                w = .022+.022*(1.-h)**3+.020*h**3
                edge.append((w,blend(.0425,top,h)))
            edge.append((.039,top+.002))
            end = math.asin(.0045*cosp/sleeve.radius(z))
            inner = []
            for t in np.linspace(end,math.pi-end,101):
                side = math.sin(t)
                axial = (yc-sleeve.radius(0.)*sinp*side)/(cosp+sleeve.TAPER*sinp*side)
                r = sleeve.radius(axial)
                h = BASE.z+axial*sinp-r*cosp*side
                inner.append((r*math.cos(t),h))
            section = edge+inner+[(-x,h) for x,h in edge[:0:-1]]
            return [(x,yc,height) for x,height in section]
        front,back = face(-.012),face(.012)
        n = len(front)
        v = front+back
        f = [list(range(n)),list(reversed(range(n,2*n)))]
        f.extend((j,j+n,(j+1)%n+n,(j+1)%n) for j in range(n))
        c.mesh("Saddle",v,f,vertical,bevel=.00087)
        endwood = plank((-.127+.061*z,.034*y,.096-.213*z),609.+93.*z,axis=0)
        adze("Mortise", (0.,y,.0307), (.113,.061,.012), endwood, int(87+1000*z))
        peg = c.wood("End grain",axis=1,dark=.26,scale=1.8)
        # 木栓の端面と受けの丸い面取りは逆光でも見えるようにする。
        c.rod("Pin", (0.,y-.0123,.052), (0.,y+.0123,.052), .0039,peg)
        for side in (-1.,1.):
            x = .046*side
            c.rod("Pin", (x,y,.004), (x,y,.0369), .0033,peg)
    mat, meta = c.sheet_material(True)
    c.paper(mat,meta,FOLIO,TURN)
    # 右端をかすめる低い光。紙が終わる位置から薄い木口、石の窓台の順に読む。
    border = plank((.137,.015,-.042), 314., axis=1, pale=(3.93,4.37,4.89))
    masonry.tablet(FOLIO,TURN,border)
    oak = bpy.data.collections.new("Sill • desk edge")
    for o in bpy.context.scene.objects:
        if o.name in ("Writing tablet","Ledge"):
            oak.objects.link(o)
    lamp = s.light("Study • desk return",'AREA',(1.,.79,.532),.053,
                   (.552,.111,.179),(.449,.097,.006),(.076,.15))
    lamp.light_linking.receiver_collection=oak
    return FOLIO+ROLL@Vector((*meta["peak"],0.)),meta


def window():
    masonry.build()
    oak = c.wood(axis=2,dark=.51)
    c.box("Jamb",(-.535,.526,.62),(.065,.085,1.28),oak,bevel=.004)
    c.box("Fluting",(-.504,.503,.62),(.023,.034,1.28),oak,bevel=.007)
    s.light("Lamp", 'AREA',(1.,.57,.244), 2.12,(-.342,-.146,.201),(0.,.121,.07),(.058,.097))
    s.light("Wick on masonry", 'AREA', (1.,.63,.29), 1.55,(-.095,.24,.156),(-.583,.51,.23),(.083,.12))
    s.light("Glancing window", 'AREA', (.52,.72,1.), .413,(.29,.637,.24),(0.,.2,.16),(.034,.16))
    s.light("Opening", 'AREA',(.477,.66,1.), 5.32,(.187,.59,.794),(0.,.222,.1),(.439,.119))
    glint = s.light("Sill • leather return", 'AREA',(.864,.899,1.),.396,
            (-.169,.853,.478),(.0,.31,.15),(.054,.36))
    glint.visible_diffuse=False
    silk = s.light("Mullion • silk", 'AREA',(1.,.78,.46), 1.43,(.476,.243,.213),
            (0.,.19,.18),(.042,.27))
    silk.visible_diffuse = False
    s.light("Embers • fill",'AREA',(1.,.674,.418),.362,(.184,.352,.291),(.0,.338,.127),(.081,.237))
    s.light("Cold glass", 'AREA', (.66,.794,1.),.312,(.24,.589,.43),(.0,.44,.22),(.036,.239))


def shot(f,peak):
    t = f-1.
    pull = smooth(.5, 27., t)
    tilt = ease(8.,54.,t)
    swing = ease(48.,102.,t)
    # 紙の影から回り込み、最後に光軸上へ進む。
    az = math.radians(50.-50.*swing)
    el = math.radians(9.5-20.3*smooth(51.,108.,t))
    d = .525-.055*smooth(0.,64.,t)-.30*ease(42.,128.,t)-.117*smooth(55.,108.,t)-.029*smooth(91.,132.,t)
    pos = PUPIL+Vector((d*math.sin(az)*math.cos(el),-d*math.cos(az)*math.cos(el),d*math.sin(el)))
    start = (peak+ROLL@Vector((-.019,-.137,.223))).lerp(Vector((.428,-.246,.243)),pull)
    pos = start.lerp(pos,tilt)
    focus = peak.lerp(PUPIL,tilt)
    u = .4-.281*tilt+.281*smooth(46.,108.,t)
    v = .5+.153*tilt-.153*smooth(56.,103.,t)
    return pos,focus,u,v,69.9-37.9*pull+9.3*smooth(23.,56.,t)+1.7*smooth(60.,97.,t),16.3-3.8*pull+7.*smooth(67.,118.,t)


def room(sc):
    asset = drawtube()
    peak,meta = cradle()
    s.world((.23,.285,.38), .063)
    window()
    mount = s.obj("Sill • study")
    mount.location = FOLIO
    mount.rotation_euler.z = TURN
    # 机の灯と筒は05・06で固定し、桟の影が左の素描を斜めに横切るようにする。
    # 起点の接触影を残し、紙から離れる針脚には幅のある半影を投げる。
    light = s.light("Study • wick",'AREA',(1.,.665,.437),.182,
                    (.046,.269,.281),(.251,.158,.007),(.013,.019))
    light.visible_glossy = False
    # 深い窓の内側の庇で直射を絞る。窓からの青い映り込みを筒には残す。
    shade = s.pigment("Shutter • inner",(.019,.014,.011))[0]
    flag = c.box("Shutter • lower fold",(.427,.287,.232),(.672,.718,.016),shade,bevel=.008)
    flag.visible_camera = False
    flag.visible_glossy = False
    # 灯と手前の格子の距離で半影の幅を決める。架台から紙へ連続する影を追う。
    wick = Vector((.058,.135,.201))
    at = Vector((.285,.222,.0071))
    line = s.light("Study • reading lamp", 'AREA', (1.,.723,.486),.541,wick,at,(.0031,.0048))
    line.visible_glossy=False
    slat = c.box("Window • crossbar",wick.lerp(at,0.51),(.364,.0165,.0013),shade,
                 bevel=.0007,roll=.029)
    slat.visible_camera=False
    slat.visible_glossy=False
    # 大きな灯の紙面からの回り込み。右の図にも地の生成り色が残る程度にする。
    gleam = s.light("Study • paper return",'AREA',(1.,.715,.462),.053,
                    (.422,.17,.143),(.29,.16,.01),(.13,.175))
    gleam.visible_glossy = False
    # 窓からの微かな青い返りと、手前の真鍮をかすめる冷たい反射。
    s.light("Reveal",'AREA',(.49,.675,1.),.046,(.212,.186,.146),(.208,.232,.012),(.31,.37))
    edge = s.light("Sill • grazing",'AREA',(.721,.824,1.),.129,(.077,.371,.215),
            (-.014,.195,.101),(.035,.384))
    edge.visible_glossy = False
    return asset,peak,meta,mount


def fixpoints(sc):
    # 紙と石のそれぞれに四隅を測り、カメラが動いても机の同じ位置に露出計を戻せるようにする。
    def square(plane):
        return [s.follow(sc,plane(i,j))[:2] for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
    return dict(folio=square(lambda i,j: FOLIO+ROLL@Vector((.15*i,.09*j,0.))),
                ledge=square(lambda i,j: Vector((.33*i,.21+.15*j,0.))))


def build(sc,draft,cut):
    asset,peak,meta,_ = room(sc)
    cam = sc.camera
    sky = {}
    for f in range(0,sc.frame_end+2):
        # 素描から架台に視線を移す短い振りで紙の端が二重に見えないようにする。
        sc.render.motion_blur_shutter=.5-.215*smooth(3.,17.,f)*smooth(44.,32.,f)
        # 筒と受け台を同時に読む間は被写界深度を深くする。
        hold = smooth(15.,37.,f)*smooth(93.,70.,f)
        eye,aim,u,v,lens,fstop = shot(f,peak)
        # 縁を読む間は真鍮の前面に焦点を残し、反射を捉えたらガラスへ送る。
        lip = smooth(81.,95.,f)*smooth(117.,108.,f)
        swing = smooth(56.,70.,f)*smooth(92.,80.,f)
        sc.render.motion_blur_shutter-=.302*lip+.328*swing*(1.-lip)
        sc.render.motion_blur_shutter-=.068*smooth(89.,102.,f)*smooth(116.,109.,f)
        s.key(sc.render,f,'motion_blur_shutter')
        c.off_axis(cam,eye,aim,u,v,lens,fstop+33.*hold+44.*lip,.119*hold-.007135*lip)
        s.camera_key(cam,f)
        s.key(cam.data,f,'shift_x','shift_y')
        # 月は無限遠。筒と同じ仰角と方位でカメラに投影し、露光中の移動量も取る。
        if f>=50:
            axis = cam.rotation_quaternion.conjugated() @ AXIS
            focal = lens*1280./cam.data.sensor_width
            sky[f] = (u*1280.-axis.x*focal/axis.z, v*720.+axis.y*focal/axis.z,
                      -focal*math.tan(math.radians(.255))/axis.z)
    def report(sc,f):
        pupil = s.follow(sc,PUPIL)
        edge = s.follow(sc,PUPIL+Vector((.013,0.,0.)))
        moon = None
        if f>=51:
            motion = [(t-r)*sc.render.motion_blur_shutter*.5 for r,t in zip(sky[f-1][:2],sky[f+1][:2])]
            moon = dict(disk=sky[f],motion=motion)
        arc = []
        if f>=36:
            # 前面の同一円周を方位ごとに追い、照り返しと雲の影を区別する。
            tangent=Vector((1.,0.,0.))
            upward=tangent.cross(AXIS)
            for j in range(12):
                t = j*math.tau/12.
                v = tangent*math.cos(t)+upward*math.sin(t)
                arc.append(s.follow(sc,BASE-.00025*AXIS+.01784*v)[:2])
        return dict(lip=arc,marks=fixpoints(sc),moon=moon,verified_assets=[asset],view=optical(cam),shutter=sc.render.motion_blur_shutter,peak=s.follow(sc,peak),paper=meta['sha256'],pupil=pupil,
                    focus=cam.data.dof.focus_distance,fstop=cam.data.dof.aperture_fstop,
                    rim_distance=(BASE-cam.location).length,pupil_distance=(PUPIL-cam.location).length,
                    radius=math.dist(edge[:2],pupil[:2]),
                    objective=s.follow(sc,BASE+.875*AXIS),lens=cam.data.lens)
    return lambda f: None, report
