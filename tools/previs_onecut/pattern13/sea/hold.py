"""航海士の把持。輪の正面を +Z、上を +Y とする mm 座標。"""
import math
from mathutils import Matrix, Vector
import bpy
import numpy as np

from bench.hand import build_hand, skin_material
import brass
from sea import pointer
import craft as c
import stage as s

DIAMETER = .192
SCALE = DIAMETER/(2.*brass.RADIUS)
RING = brass.SUSPENSION*SCALE
INNER = .01355
WIRE = .00241
FOREARM={'R':(4.,-55.,-56.),'L':(24.,-39.,43.)}
R_WRIST = (-44.,-79.,-95.)
L_WRIST = (93.,-146.,36.)
# 裏面の読取指針は表の照準定規と同じ心棒に直角に固定。単位は原器のm。
POINTER = Vector((.0,.1426,-.01573))

# 吊り環の上端に右人差し指の末節を掛け、親指の側腹で横振れを抑える。
HOOK = {
    'index': ((3.818,-3.321,15.7502,7.63),(1.0465,5.8123,.1124,7.65),(-9.6,7.5,-21.6,8.56),(-32.,-8.,-41.,10.91)),
    'middle': ((-42.,-17.,-1.,7.8),(-41.,-2.,7.,8.07),(-45.,7.,-15.,9.53),(-47.,-24.,-43.,10.49)),
    'ring': ((-59.,-28.,-5.,7.19),(-56.,-15.,3.,7.35),(-61.,-9.,-16.,8.42),(-61.,-30.,-44.,9.95)),
    'little': ((-71.,-44.,-13.,6.66),(-69.,-33.,-6.,6.65),(-74.,-28.,-22.,7.34),(-75.,-42.,-45.,8.58)),
    'thumb': ((-18.3036,12.4164,14.278,9.65),(-31.0832,11.6377,-4.6713,10.2),(-19.,-8.,-31.,11.44),(-21.,-35.,-58.,15.7)),
}
TOP_PALM = (
    ((-32.,-8.,-41.,11.5),(-37.,-40.,-66.,17.),(-38.,-63.,-91.,17.)),
    ((-47.,-24.,-43.,11.),(-49.,-43.,-68.,17.),(-49.,-77.,-94.,18.)),
    ((-61.,-30.,-44.,10.3),(-61.,-52.,-68.,15.3),(-58.,-84.,-99.,17.)),
    ((-75.,-42.,-45.,9.),(-71.,-67.,-62.,13.),(-70.,-82.,-89.,13.)),
    ((-21.,-35.,-58.,15.7),(-25.,-48.,-68.,18.),(-34.,-72.,-94.,18.)),
    ((-19.,-8.,-31.,11.44),(-23.,-29.,-51.,14.),(-43.,-34.,-50.,12.)),
    ((-27.,-62.,-87.,17.),(-43.,-81.,-94.,22.),(-66.,-92.,-89.,17.)),
    ((-43.,-80.,-94.,23.),(-44.,-84.,-101.,25.4)),
)
TOP_NAILS = {'index': (-.179,1.,.564), 'middle':(.0,.32,1.),'ring': (.07,.55,1.),
             'little':(-.07,.31,1.),'thumb':(1.,.54,.18)}

# 左手は親指と中指から小指までで盤の縁を押さえ、人差し指で目盛りをたどる。
CRADLE = {
    'index': ((-1.3,-89.91,-11.79,7.96),(9.6,-111.05,-14.14,8.05),(23.4,-122.7,-14.04,8.8),(60.,-113.,2.,10.4)),
    'middle': ((31.95883,-88.40029,-12.08,8.23),(35.897,-102.68838,-26.35857,8.24),
               (54.81856,-116.43285,-31.88169,9.64),(78,-117,-6,10.83)),
    'ring': ((52.35499,-69.15155,-11.509,7.65),(60.93922,-82.48307,-22.44618,7.76),
               (73.81339,-100.88316,-31.70322,8.67),(88,-110,-11,10.21)),
    'little': ((71.58887,-55.4436,-10.319,6.46),(76.274,-68.36253,-20.40895,6.59),
               (85.68783,-82.32531,-24.46118,7.17),(100,-97,-6,9.31)),
    'thumb': ((38.37519,-72.63892,13.79,9.58),(52.09461,-86.22854,21.87975,10.32),
               (72.27423,-104.22607,30.47462,11.36),(93,-122,36,15.72)),
}
LOW_PALM = (
    ((60.,-113.,2.,10.4),(68.,-136.,14.,13.),(75.,-158.,30.,16.)),
    ((78.,-117.,-6.,10.83),(82.,-136.,10.,15.),(89.,-151.,34.,17.)),
    ((88.,-110.,-11.,10.21),(95.,-126.,8.,14.),(102.,-146.,30.,15.)),
    ((100.,-97.,-6.,9.31),(109.,-109.,9.,13.5),(115.,-129.,29.,14.)),
    ((72.27423,-104.22607,30.47462,11.36),(80.,-116.,35.,15.65),(93.,-122.,36.,15.7)),
    ((67.,-132.,13.,13.),(83.,-132.,27.,15.)),
    ((73.,-158.,31.,16.),(91.,-146.,35.,22.),(113.,-129.,31.,16.5)),
    ((92.,-146.,36.,23.),(97.,-148.,38.,25.4)),
)
LOW_NAILS = {'index':(-.17,.0,-1.), 'middle': (-.42,.0,-1.), 'ring':(-.19,.21,-1.),
             'little':(-.23,.11,-1.), 'thumb':(-.09,.04,1.)}


def worn_casting():
    # 鋳肌には塩の斑、旋盤でさらった外周には細い光沢を残す。
    mat = bpy.data.materials['Cast brass']
    bs = next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    p = s.node(mat,'TexCoord').outputs['Object']
    radial = s.channel(mat,'VectorMath',s.vec(mat,'MULTIPLY',p,(1.,1.,0.)),port=1,operation='LENGTH')
    flank = s.ramp(mat,radial,[(.0,(.76,)*3),(.029,(.83,)*3),(.045,(.54,)*3),
        (.116,(.71,)*3),(.122,(1.14,)*3),(.126,(.85,)*3),(.142,(.94,)*3),(.146,(1.379,)*3)])
    salt = s.noise(mat,p,37.,4.9,.68,.416)
    tone = s.ramp(mat,salt,[(.204,(.159,.265,.234)),(.381,(.57,.636,.721)),
                             (.561,(.941,.974,1.)),(.72,(1.08,1.04,1.03))])
    cast = bs.inputs['Base Color'].links[0].from_socket
    s.feed(mat,bs,'Base Color',s.vec(mat,'MULTIPLY',s.vec(mat,'MULTIPLY',cast,tone),flank))
    score = s.noise(mat,s.vec(mat,'MULTIPLY',p,(.411,4.91,1.24)),492.,3.,.66,.43)
    rough = bs.inputs['Roughness'].links[0].from_socket
    s.feed(mat,bs,'Roughness',s.mathnode(mat,'MULTIPLY_ADD',score,.141,
                                         s.mathnode(mat,'SUBTRACT',rough,.079)))
    relief=s.node(mat,'Bump')
    s.feed(mat,relief,'Normal',bs.inputs['Normal'].links[0].from_socket)
    s.feed(mat,relief,'Height',score)
    s.feed(mat,relief,'Distance',.000075)
    s.feed(mat,relief,'Strength',.38)
    s.feed(mat,bs,'Normal',relief.outputs[0])


def instrument(root):
    wheel = s.obj("Navigator • wheel",parent=root)
    wheel.scale = (SCALE,)*3
    alidade = s.obj("Navigator • rule",parent=wheel)
    before = set(bpy.context.scene.objects)
    brass.astrolabe(wheel,alidade)
    worn_casting()
    # 照準尺の下地は油焼き。環を擦った部分と光の返る方向を分ける。
    mat = bpy.data.materials["Alidade • hand polished"]
    bs = next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    ground = bs.inputs["Base Color"].links[0].from_socket
    s.feed(mat,bs,"Base Color",s.vec(mat,"MULTIPLY",ground,(.224,.215,.208)))
    for item in alidade.children:
        if item.name.startswith("Rule border"):
            item.data.bevel_depth = .00069
    # R1 の画面外へ伸びていた革の紐を解く。吊り輪は人差し指が通る寸法で鋳直す。
    for obj in set(bpy.context.scene.objects)-before:
        if obj.name.startswith(("Leather loop","Suspension ring")):
            bpy.data.objects.remove(obj,do_unlink=True)
    alloy = bpy.data.materials.get("Burnished brass")
    # 覗く面の黒染めは残す。縁は研ぎ出し、右へ回り込んだ時に長孔の形が分かるようにする。
    oxide,bs,point=s.pigment("Pinnule • blackened bronze",(.159,.094,.039),.535,.469)
    s.bump(oxide,bs,s.noise(oxide,point,1471.,2.3,.59,.26),.000028,.227)
    for item in alidade.children:
        if item.name.startswith(("Pinnule • open sight","Vane foot")):
            item.data.materials[0]=oxide
    # 照準板の左右を支えるリブ。長孔の縁から外へ1.8 mm離し、孔を塞がない。
    wide = Vector((0.,brass.SLOT_RISE.z,-brass.SLOT_RISE.y))
    for side in (-1.,1.):
        for x in (brass.NEAR,brass.FAR):
            edge = brass.SLOT_ORIGIN + Vector((x,0.,0.)) + wide*(side*.00736)
            # 細い照準孔の縁に月光が返る。中央の光路には触れない。
            lip=edge+Vector((math.copysign(brass.THICKNESS*.5,x),0.,0.))-wide*(side*.00136)
            c.rod("Pinnule • burnish",lip+brass.SLOT_RISE*.0112,lip+brass.SLOT_RISE*.0353,
                  .000417,alloy,alidade,sides=10)
            for face in (-1.,1.):
                fillet=edge+Vector((face*brass.THICKNESS*.511,0.,0.))+wide*(side*.00108)
                c.rod("Pinnule • bright selvage",fillet+brass.SLOT_RISE*.005,
                      fillet+brass.SLOT_RISE*.034,.000769,alloy,alidade,sides=12)
                top=brass.SLOT_ORIGIN+Vector((x+face*brass.THICKNESS*.513,.0,.0))+brass.SLOT_RISE*.034
                arc=[top+(.00741*(wide*(side*math.cos(a))+brass.SLOT_RISE*math.sin(a)))
                     for a in np.linspace(.0,.5*math.pi,19)]
                c.thread("Pinnule • rounded lip",arc,.000827,alloy,alidade,2)
            heel = Vector((x-math.copysign(.0092,x),side*.00628,.01502))
            apex = edge+brass.SLOT_RISE*.032
            c.rod("Pinnule • brace",heel,apex,.00171,oxide,alidade,.00106,12)
            c.rod("Pinnule • shoulder",edge+brass.SLOT_RISE*.001,apex,.00151,oxide,alidade,.00126,12)
    profile = [(WIRE*math.sin(a),INNER+WIRE+WIRE*math.cos(a))
               for a in np.linspace(0.,math.tau,27,endpoint=False)]
    loop = c.lathe("Hanging ring",profile,alloy,root,96)
    loop.location.y = RING
    # 下方の錘。四本のスポークと一体に見えるよう円弧を重ねて縁を丸める。
    arc = [(math.sin(a)*.082,-math.cos(a)*.082) for a in np.linspace(-.77,.77,72)]
    n = len(arc)
    vertices = [(x,y,z) for z in (-.00366,.00366) for x,y in arc]
    faces = [list(range(n))[::-1],list(range(n,2*n))]
    for j in range(n):
        k = (j+1)%n
        faces.append((j,k,k+n,j+n))
    c.mesh("Counterpoise",vertices,faces,bpy.data.materials["Cast brass"],root,.00053)
    ink = bpy.data.materials["Niello"]
    # 表裏とも吊軸を零とする。5度と10度の主線を長く、1度の刻みを浅く彫る。
    # 傾けて読み戻すときにも、環の向きと吊り手は持ち替えない。
    rear = s.obj("Altitude • reverse",parent=wheel)
    rear.rotation_euler.y = math.pi
    rear.location.z = .00060
    brass.engrave(rear,ink,alloy)
    # 古い同心円と短い補助刻みを取り、両面とも内周に数字のための空きを作る。
    for obj in list(wheel.children):
        if obj.name.startswith("Incision") and .128<abs(obj.data.splines[0].points[0].co.x)<.131:
            bpy.data.objects.remove(obj,do_unlink=True)
    for face in (wheel,rear):
        for obj in face.children:
            if not obj.name.startswith("Degree marks"):
                continue
            mesh=obj.data
            for vert in mesh.vertices:
                r=vert.co.xy.length
                if r<.136:
                    vert.co.xy=vert.co.xy*((.13567+.19*(r-.130))/r)
            mesh.update()
    for j in range(72):
        angle = j*math.pi/36.
        u = Vector((math.cos(angle),math.sin(angle),0.))
        for node in (wheel,rear):
            a = u*(.13456 if j%2==0 else .136)+Vector((0.,0.,.00677))
            b = u*.1442+Vector((0.,0.,.00677))
            c.thread("Niello • five degrees",[a,b],.00079 if j%2==0 else .000521,ink,node,1)
    for r in (.1235,.1345,.13946,.14445):
        brass.circle(rear,ink,r,.00669,.000115)
    index = s.obj("Reverse index",parent=alidade)
    index.rotation_euler.x = math.pi
    index.rotation_euler.z = -.5*math.pi
    for child in list(alidade.children):
        if child.name.startswith(("Alidade","Rule border","Rule scale","Scribed axis","Collar","Domed pin")):
            other = child.copy()
            bpy.context.collection.objects.link(other)
            other.parent = index
    pointer.calibrate(wheel,rear,ink)
    obverse=pointer.install(alidade,index,mat,ink)
    return alidade,loop,obverse,index


class Carpus:
    """掌の曲面を袖の中まで引き、肘の向きに合わせて手根を曲げる。"""
    def __init__(self,skin,pivot,axis):
        from bench.linen import bend_keys
        self.axis=Vector(axis).normalized()
        v=np.empty((len(skin.data.vertices),3),'f')
        skin.data.vertices.foreach_get('co',v.ravel())
        d=v-np.asarray(pivot,'f')*.001
        up=np.asarray(self.axis,'f')
        h=d@up
        # 手根の掌側から、袖の中に隠れる位置までを丸く曲げる。新しい
        # 境界を作らないので、吊環を伏せたときにも皮膚の境目が出ない。
        def arc(a,b):
            u=np.clip((h-a)/(b-a),0.,1.)
            return u*u*(3.-2.*u)
        spread=d-h[:,None]*up
        # 中手の幅を手根へ向けて滑らかに絞る。亜麻の内側で
        # 半径を急に切ると同じ位置に複数の面が重なるので約2割の勾配を残す。
        radius=np.maximum(1.e-6,np.linalg.norm(spread,axis=1))
        pinch=.0041*np.logaddexp(.0,(radius-.023)/.005)
        skin_shift=spread*(arc(-.022,.002)*pinch/radius)[:,None]
        d-=skin_shift
        sleeve=(.047*arc(.0,.026))[:,None]*up
        sleeve+=(.026*arc(.005,.027))[:,None]*(spread-skin_shift)
        rest=v-skin_shift+sleeve
        skin.data.vertices.foreach_set('co',rest.ravel())
        skin.data.update()
        movable=d*arc(-.022,.026)[:,None]+sleeve
        self.keys=bend_keys(skin,rest,movable,1.)

    def pose(self,g,direction):
        from bench.linen import activate
        activate(self.keys,g,self.axis.rotation_difference(direction.normalized()))


class Grip:
    def __init__(self,parent,draft):
        self.root = s.obj("Navigator • observation",parent=parent)
        self.root.rotation_mode='QUATERNION'
        self.rule,self.loop,self.front_index,self.back_index = instrument(self.root)
        self.upper = s.obj("Navigator • right grip",parent=self.root)
        self.upper.location.y = RING
        self.lower = s.obj("Navigator • left grip",parent=self.root)
        skin = skin_material()
        # 年長の研磨工との肌の差。船乗りは日焼けした地色で、甲の斑を弱める。
        bs=next(n for n in skin.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        old=bs.inputs['Base Color'].links[0].from_socket
        flax=s.vec(skin,'MULTIPLY',old,(.751,.733,.694))
        s.feed(skin,bs,'Base Color',s.vec(skin,'ADD',flax,(.081,.037,.019)))
        self.right = build_hand(self.upper,draft,HOOK,TOP_PALM,TOP_NAILS,skin)
        self.left = build_hand(self.lower,draft,CRADLE,LOW_PALM,LOW_NAILS,skin.copy())

        self.bends={
            'R':Carpus(self.right,R_WRIST,FOREARM['R']),
            'L':Carpus(self.left,L_WRIST,FOREARM['L']),
        }
        # 甲を曲げたときも日焼け、節の皺、爪の白い自由縁を同じ場所に置く。
        from bench.detail import fingers
        fingers(self.right,HOOK)
        fingers(self.left,CRADLE)
        from sea import reach
        reach.fit(self.left,CRADLE,LOW_PALM)

    def cuffs(self,actor,g):
        for side,hand in (('R',self.upper),('L',self.lower)):
            wrist=actor.landmark('wrist.'+side)
            forearm=actor.landmark('elbow.'+side)-wrist
            orientation=self.root.rotation_quaternion@hand.rotation_euler.to_quaternion()
            self.bends[side].pose(g,orientation.inverted()@forearm)

    def wrist(self,side):
        return (Vector(R_WRIST)*.001 + Vector((0.,RING,0.)) if side=="R"
                else Vector(L_WRIST)*.001)

    def aperture(self,d):
        return self.rule.matrix_world @ (brass.HOLE+Vector((d,0.,0.)))


def contacts(grip):
    # ローカルmmで、平滑化後の皮膚と旋削面の隙間を測る。爪と腕の干渉は別画で見る。
    result = {}
    deps = bpy.context.evaluated_depsgraph_get()
    for name,hand in (('R',grip.right),('L',grip.left)):
        eval_mesh = hand.evaluated_get(deps).data
        positions = np.empty((len(eval_mesh.vertices),3),'f')
        eval_mesh.vertices.foreach_get("co",positions.ravel())
        pose = (grip.upper if name=='R' else grip.lower).matrix_local
        u,v,w = ((positions@np.array(pose.to_3x3()).T+np.array(pose.translation))*1000.).T
        h = np.hypot(u,v-RING*1000.)
        ring = np.hypot(h-1000.*(INNER+WIRE),w)-WIRE*1000.
        radial = np.hypot(u,v)
        rho = np.abs(radial-87.6)-8.4
        depth = np.abs(w-.18)-4.21
        rim = np.hypot(np.maximum(0.,rho),np.maximum(0.,depth))+np.minimum(0.,np.maximum(rho,depth))
        result[name] = dict(ring_mm=float(ring.min()),rim_mm=float(rim.min()),
                            rim_back_mm=float(rim[w<0.].min()),rim_front_mm=float(rim[w>0.].min()))
    return result


def build(sc,draft,picks):
    """二面と斜め、吊環と下端を測るための手元用スタジオ。"""
    grip = Grip(None,draft)
    grip.rule.rotation_euler.z = math.radians(162.)
    s.world((.27,.363,.449),.66)
    s.light("Key","AREA",(.917,.94,1.),5.6,(.24,.41,.37),(0.,0.,0.),(.16,.46))
    s.light("Sea","AREA",(.518,.702,1.),2.5,(-.33,-.16,.35),(0.,0.,0.),(.28,.47))
    s.light("Edge","AREA",(.6,.734,1.),6.8,(-.23,.44,-.34),(0.,0.,0.),(.34,.22))
    sc.render.film_transparent = False
    cam = sc.camera
    cam.data.lens = 58.
    def setup(g):
        eye,look = {
            1450:((.0,.0,.985),(.012,.0,.0)),1451:((-.59,.09,.832),(.012,.0,.0)),
            1452:((.63,.18,-.81),(.012,.0,.0)),1453:((.0,.18,.265),(-.03,.097,.0)),
            1454:((.11,-.21,.295),(.052,-.096,.0)),1455:((-.935,.0,-.269),(.012,.0,.0))
        }[g]
        cam.location = eye
        cam.rotation_mode='QUATERNION'
        ray = (Vector(look)-Vector(eye)).normalized()
        lateral = ray.cross(Vector((0.,1.,0.))).normalized()
        cam.rotation_quaternion = Matrix((lateral,lateral.cross(ray),-ray)).transposed().to_quaternion()
    def card(sc,g):
        return dict(diameter=DIAMETER,suspension=RING,contact=contacts(grip),near=list(grip.aperture(brass.NEAR)),
                    far=list(grip.aperture(brass.FAR)),right=list(grip.wrist('R')),left=list(grip.wrist('L')))
    return setup,card
