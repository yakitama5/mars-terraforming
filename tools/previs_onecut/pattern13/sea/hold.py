"""航海士の把持。輪の正面を +Z、上を +Y とする mm 座標。"""
import math
from mathutils import Matrix, Vector
import bpy
import numpy as np

from bench.hand import build_hand, skin_material
import brass
import craft as c
import stage as s

DIAMETER = .192
SCALE = DIAMETER/(2.*brass.RADIUS)
RING = brass.SUSPENSION*SCALE
INNER = .01355
WIRE = .00241
R_WRIST = (-44.,-79.,-95.)
L_WRIST = (106.,-135.,44.)

# 吊り環の上端に右人差し指の末節を掛け、親指の側腹で横振れを抑える。
HOOK = {
    'index': ((.26,-1.,19.4,7.51),(.0,5.45,1.5,7.65),(-9.6,7.5,-21.6,8.56),(-32.,-8.,-41.,10.91)),
    'middle': ((-42.,-17.,-1.,7.8),(-41.,-2.,7.,8.07),(-45.,7.,-15.,9.53),(-47.,-24.,-43.,10.49)),
    'ring': ((-59.,-28.,-5.,7.19),(-56.,-15.,3.,7.35),(-61.,-9.,-16.,8.42),(-61.,-30.,-44.,9.95)),
    'little': ((-71.,-44.,-13.,6.66),(-69.,-33.,-6.,6.65),(-74.,-28.,-22.,7.34),(-75.,-42.,-45.,8.58)),
    'thumb': ((-22.2,3.,14.,9.65),(-31.2,12.,-5.,10.2),(-19.,-8.,-31.,11.44),(-21.,-35.,-58.,15.7)),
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
TOP_NAILS = {'index': (.0,1.,.34), 'middle':(.0,.32,1.),'ring': (.07,.55,1.),
             'little':(-.07,.31,1.),'thumb':(1.,.54,.18)}

# 左手の指腹で下端を挟む。親指だけを観察者から見える面へ出す。
CRADLE = {
    'index': ((-1.3,-80.21,-12.24,7.96), (6.2,-102.3,-11.45,8.05), (27.,-114.,-8.,8.8), (60.,-113.,2.,10.4)),
    'middle': ((19.8,-82.6,-12.55,8.23), (29.,-101.,-11.92,8.24), (46.,-118.,-19.,9.64), (78.,-117.,-6.,10.83)),
    'ring': ((42.,-77.,-11.98,7.65), (51.,-94.,-13.,7.76), (66.,-108.,-26.,8.67), (88.,-110.,-11.,10.21)),
    'little': ((58.,-66.,-11.19,6.46), (69.,-79.,-12.,6.59), (79.,-89.,-22.,7.17), (100.,-97.,-6.,9.31)),
    'thumb': ((31.,-83.8,13.79,9.58),(49.,-94.,17.,10.32),(69.,-112.,26.,11.36),(93.,-122.,36.,15.72)),
}
LOW_PALM = (
    ((60.,-113.,2.,10.4),(75.,-131.,17.,13.),(88.,-147.,38.,16.)),
    ((78.,-117.,-6.,10.83),(88.,-130.,14.,15.),(102.,-140.,42.,17.)),
    ((88.,-110.,-11.,10.21),(101.,-121.,12.,14.),(115.,-135.,38.,15.)),
    ((100.,-97.,-6.,9.31),(116.,-104.,13.,13.5),(128.,-118.,37.,14.)),
    ((69.,-112.,26.,11.36),(80.,-116.,35.,15.65),(93.,-122.,36.,15.7)),
    ((74.,-126.,17.,13.),(89.,-126.,31.,15.)),
    ((86.,-147.,39.,16.),(104.,-135.,43.,22.),(126.,-118.,39.,16.5)),
    ((105.,-135.,44.,23.),(110.,-137.,46.,25.4)),
)
LOW_NAILS = {'index':(-.4,.0,-1.), 'middle': (-.42,.0,-1.), 'ring':(-.19,.21,-1.),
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
    # 目盛りの肩と同じ面に刻む。数字は天頂から水平へ10度刻み。
    # 吊って見る正面の二孔と同じ軸で、裏面の指針が同じ高度を示す。
    # 傾けて読み戻すときにも、環の向きと吊り手は持ち替えない。
    rear = s.obj("Altitude • reverse",parent=wheel)
    rear.rotation_euler.y = math.pi
    rear.location.z = .00060
    brass.engrave(rear,ink,alloy)
    for j in range(72):
        angle = j*math.pi/36.
        u = Vector((math.cos(angle),math.sin(angle),0.))
        for node in (wheel,rear):
            a = u*(.131 if j%2==0 else .136)+Vector((0.,0.,.00677))
            b = u*.1442+Vector((0.,0.,.00677))
            c.thread("Niello • five degrees",[a,b],.00079 if j%2==0 else .000521,ink,node,1)
    for r in (.1235,.12986,.13037,.13946,.14445):
        brass.circle(rear,ink,r,.00669,.000115)
    index = s.obj("Reverse index",parent=alidade)
    index.rotation_euler.x = math.pi
    for child in list(alidade.children):
        if child.name.startswith(("Alidade","Rule border","Rule scale","Scribed axis","Collar","Domed pin")):
            other = child.copy()
            bpy.context.collection.objects.link(other)
            other.parent = index
    # 裏面には細い研磨面を残す。照準板と同じ回転軸の上で先端を目盛りまで延ばす。
    # 読む側は −X の先。小口も作り、光が横から入るときの反射を受ける。
    for sign in (1.,-1.):
        outline = [(.022,-.00105),(.123,-.00105),(.123,-.00561),(.1434,0.),
                   (.123,.00561),(.123,.00105),(.022,.00105)]
        n = len(outline)
        v = [(sign*x,sign*y,z) for z in (.01502,.01573) for x,y in outline]
        faces = [tuple(range(n))[::-1],tuple(range(n,2*n))]
        for j in range(n):
            k = (j+1)%n
            faces.append((j,k,k+n,j+n))
        c.mesh("Reverse • burnished arrow",v,faces,alloy,index,.00013)
        c.thread("Reverse • sight line",[(sign*.024,0.,.01574),(sign*.1398,0.,.01574)],
                 .000318,ink,index,2)
    for i in range(36):
        theta = i*math.pi/18.
        text = bpy.data.curves.new("Altitude • graduation","FONT")
        text.body = str(abs(i%18-9)*10)
        text.align_x = 'CENTER'
        text.align_y = 'CENTER'
        text.size = .0037
        text.materials.append(ink)
        digit = s.obj("Altitude • figure",text,root)
        digit.location = (.0882*math.sin(theta),.0882*math.cos(theta),.00443)
        digit.rotation_euler.z = -theta
        other = digit.copy()
        bpy.context.collection.objects.link(other)
        other.parent = rear
        other.location = digit.location/SCALE
        other.scale = (1./SCALE,)*3
    return alidade,loop


class Grip:
    def __init__(self,parent,draft):
        self.root = s.obj("Navigator • observation",parent=parent)
        self.root.rotation_mode='QUATERNION'
        self.rule,self.loop = instrument(self.root)
        self.upper = s.obj("Navigator • right grip",parent=self.root)
        self.upper.location.y = RING
        self.lower = s.obj("Navigator • left grip",parent=self.root)
        skin = skin_material()
        self.right = build_hand(self.upper,draft,HOOK,TOP_PALM,TOP_NAILS,skin)
        self.left = build_hand(self.lower,draft,CRADLE,LOW_PALM,LOW_NAILS,skin)

        # 橈骨側を袖口の内側へ。指先とは別に、前腕の軸に追従させる。
        self.links = {}
        for side in ("R","L"):
            self.links[side] = c.lathe("Cuff • wrist "+side,
                [(-.007,.004),(-.004,.023),(.003,.0265),(.018,.0273),
                 (.033,.02892),(.039,.024),(.04,.0001)],skin,parent,32,False)

    def cuffs(self,actor,g):
        for side,link in self.links.items():
            p = actor.landmark('wrist.'+side)
            q = actor.landmark('elbow.'+side)
            before = link.rotation_quaternion.copy()
            c.align(link,p,q)
            if link.rotation_quaternion.dot(before)<0.:
                link.rotation_quaternion.negate()
            s.key(link,g,'location','rotation_quaternion')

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
    for cuff in grip.links.values():
        cuff.hide_render = True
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
