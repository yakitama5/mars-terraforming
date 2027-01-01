"""雲台の調整棒と接眼筒を握る、異なる二つの握り方。形状設計はmm、配置はm。"""
from math import radians
from mathutils import Vector, Quaternion
import numpy as np
import stage as s
from bench.hand import build_hand
from bench.contacts import vertices
from window.mount import HANDLE, Y, trim
from clock9 import ease

# 親指が近位の下面、示指と中指の腹が接眼筒上面をなぞる。革の巻き終わりを少し越える。
CENTER=.1248
RIGHT={
    "index":((-20.4,-38.6,22.26,7.68),(-8.9,-41.7,32.79,8.29),(14.41,-38.58,37.13,9.63),(39.8,-28.1,7.52,10.1)),
    "middle":((-26.8,-17.8,15.86,8.28),(-16.73,-17.71,29.44,8.62),(10.41,-13.43,37.47,9.57),(39.8,-9.,7.72,10.4)),
    "ring":((-19.61,3.31,23.74,7.76),(-3.13,6.82,32.87,8.17),(23.17,10.01,29.26,9.16),(39.,10.8,7.6,9.93)),
    "little":((10.73,25.82,28.75,6.73),(24.8,29.72,25.04,6.92),(34.92,30.11,15.62,7.65),(38.4,27.8,4.51,8.61)),
    "thumb":((-16.09,-40.16,-30.18,9.34),(6.72,-42.8,-34.27,10.46),(31.,-50.,-35.,11.17),(50.,-40.,-42.,16.4))
}
R_PALM=(
   ((39.,-27.,8.,10.1),(43.2,-29.,-25.,14.),(51.,-45.,-58.,17.67)),
   ((39.,-9.,6.,10.8),(44.,-12.,-26.,15.),(51.,-33.,-64.,18.51)),
   ((39.,11.,7.,10.2),(43.,5.,-24.,14.3),(51.,-21.,-64.,17.94)),
   ((39.,28.,5.,8.6),(42.4,19.,-21.,13.),(52.,-9.,-64.,14.)),
   ((25.,-46.,-36.,10.),(41.,-41.,-33.,14.3),(50.,-39.,-46.,18.)),
   ((41.,-30.,-4.,11.),(39.,-36.,-20.,12.9),(41.,-41.,-31.,13.)),
   ((48.,-41.,-53.,17.),(56.,-51.,-79.,17.),(65.,-69.,-107.,18.)),
   ((49.,-24.,-57.,19.),(59.,-36.,-81.,20.),(68.,-51.,-109.,20.)),
   ((50.,-9.,-56.,15.),(57.,-22.,-82.,15.),(67.,-30.,-112.,16.))
)
R_NAILS={k:(-.55,-.165,1.) for k in RIGHT}
R_NAILS['middle']=(-.828,-.158,.645)
R_NAILS['index']=(-.711,-.162,.784)
R_NAILS['thumb']=(-.2,-.71,-.97)
R_WRIST=Vector((.058,-.031,-.081))

# 左手の指先は垂直な棒のカメラ側まで回り、親指と向き合う。
LEFT={
    "index":((21.,-6.,29.,7.7),(23.,10.,30.7,7.97),(3.,26.6,31.,8.92),(-27.6,14.5,30.1,10.4)),
    "middle":((19.4,-11.6,9.,8.),(25.46,6.3,10.,8.33),(5.3,26.5,11.6,9.7),(-28.15,15.8,10.8,10.86)),
    "ring":((18.8,-11.4,-10.5,7.62),(24.1,5.2,-10.,7.89),(5.,25.6,-8.,8.66),(-27.9,13.8,-8.7,10.31)),
    "little":((20.38,1.8,-26.1,6.66),(15.9,15.37,-25.4,6.93),(-1.19,23.,-24.8,7.44),(-26.9,10.4,-26.6,9.157)),
    "thumb":((9.48,-21.37,21.,9.38),(-11.9,-23.46,28.2,10.1),(-29.,-40.32,22.,11.24),(-37.,-54.4,12.,15.92))
}
L_PALM=(
   ((-29.,15.,30.,10.),(-32.,-18.,27.,13.),(-44.,-56.,13.,18.)),
   ((-27.,16.,11.,10.),(-32.,-19.,9.,16.),(-43.,-63.,3.,18.)),
   ((-27.,14.,-9.,10.),(-32.,-18.,-9.,16.),(-43.,-59.,-13.,18.)),
   ((-27.,12.,-27.,9.),(-34.,-18.,-25.,14.1),(-43.,-56.,-25.2,13.)),
   ((-18.,-31.,27.,11.3),(-33.,-47.,20.,15.),(-41.,-54.,6.,18.)),
   ((-24.,-18.,22.,10.),(-28.,-21.,31.,9.9),(-28.,1.,30.,9.7)),
   ((-42.,-50.,12.,17.),(-49.,-73.,9.,17.3),(-60.,-96.,-6.,17.)),
   ((-42.,-57.,-6.,19.),(-48.,-78.,-6.,20.),(-62.,-101.,-20.,19.)),
   ((-43.,-52.,-22.,15.),(-51.,-75.,-22.,15.),(-64.,-99.,-34.,16.5))
)
L_NAILS={k:(1.,.166,.0) for k in LEFT}
L_NAILS['thumb']=(.2,-.87,.58)
L_WRIST=Vector((-.047,-.07,-.007))


def clearance(side,xyz):
    """手の各頂点から革巻き・留め金・調整棒の実効断面までの符号付き距離。"""
    x,y,z=xyz.T
    if side=='R':
        h=y+CENTER
        r=np.hypot(x,z)
        w=.0239+.0128*(h-.069)
        leather=np.maximum(w*.0+.0189,np.where(h<.067,.0189,w))
        profile=np.maximum.reduce([leather,
            np.where((.03<h)&(h<=.067),.02248,.0),
            np.where((.067<h)&(h<.09),.0261,.0),
            np.where((.085<h)&(h<.145),w+.00118,.0)])
    else:
        r=np.hypot(x,y)
        profile=np.where((z<-.051)|(z>.045),.0154,.014)
    return r,profile


def press(side,mesh):
    """使い込んだ木と革の硬さに合わせて指腹の接触部だけを平らにする。"""
    xyz=np.empty((len(mesh.vertices),3),dtype='f')
    mesh.vertices.foreach_get("co",xyz.ravel())
    r,b=clearance(side,xyz)
    # 後続の平滑化で指腹が沈む分を先に残す。
    h=r-b-(.000232 if side=='R' else .0)
    amount=.00048*np.logaddexp(h/.00048,-.34)-h
    for axis in ((0,2) if side=="R" else (0,1)):
        xyz[:,axis]*=1.+amount/np.maximum(r,.001)
    mesh.vertices.foreach_set("co",xyz.ravel())
    mesh.update()


def pads(side,hand):
    """指腹を基準形から同定し、変形後に接触した部分の頂点番号を追う。"""
    data=hand.data
    coords=np.empty((len(data.vertices),3),'f')
    anchor=data.shape_keys.key_blocks[0].data if data.shape_keys else data.vertices
    anchor.foreach_get("co",coords.ravel())
    coords*=1000.
    fingers=RIGHT if side=='R' else LEFT
    result={}
    for label,chain in fingers.items():
        a,b=np.asarray(chain[:2],dtype='f')
        direction=b[:3]-a[:3]
        length=direction@direction
        foot=coords-a[:3]
        axial=np.sum(foot*direction,axis=1)/length
        amount=np.clip(axial,.0,1.)
        radius=a[3]+(b[3]-a[3])*amount
        gap=foot-amount[:,None]*direction
        result[label]=np.flatnonzero((np.sum(gap*gap,axis=1)<(radius+1.461)**2)&(axial<.974))
    return result


def survey(side,hand,optic=None,parts=None):
    v=vertices(hand)
    if optic is not None:
        # 右手を離す間も、指腹から筒の固定座標への距離を保つ。
        local=optic.inverted()@hand.matrix_world
        v=v@np.asarray(local.to_3x3(),dtype='f').T+np.asarray(local.translation,dtype='f')
        v=v[:,(0,2,1)].copy()
        v[:,1]-=CENTER
    r,b=clearance(side,v)
    h=1000.*(r-b)
    result=dict(min_mm=round(float(h.min()),4),under_1mm=int((h<1.).sum()),sample=len(h))
    if parts:
        result['pad_mm']={key:round(float(h[k].min()),3) for key,k in parts.items()}
    return result


def tendons(hand):
    """接眼筒を回す右手の甲。握りの内側には変位を与えない。"""
    from people.elder import smooth_vec
    mesh=hand.data
    v=np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',v.ravel())
    x,y,z=(v*1000.).T
    dorsal=smooth_vec(39.,48.,x)*smooth_vec(-71.,-43.,z)*smooth_vec(26.,3.,z)
    knots=np.zeros(len(v),'f')
    tracks=knots.copy()
    relief=knots.copy()
    for i,(name,chain) in enumerate(list(RIGHT.items())[:4]):
        _,_,joint,base=chain
        along=smooth_vec(6.,-69.,z)
        lane=base[1]*(1.-.318*along)-21.*along+1.35*np.sin(.074*z+.35*i)
        tendon=dorsal*np.exp(-np.square((y-lane)/(3.52-.21*i)))
        tracks+=tendon
        relief+=tendon*(1.57-.185*i)
        k=dorsal*np.exp(-np.square((y-base[1])/7.8)-np.square((z-base[2])/9.7))
        relief+=k*(1.36+.492*np.cos(1.47*z+i))
        knots+=k
        # 中節の外側に皮膚が寄る。節ごとに皺の向きと赤みの範囲を変える。
        axis=np.array((.76,.0,.65))
        d=v*1000.-np.asarray(joint[:3])
        press=d@axis
        edge=smooth_vec(3.,8.,press)
        l=.65*d[:,0]-.76*d[:,2]+(.21-.092*i)*d[:,1]
        crown=edge*np.exp(-np.square(d[:,1]/6.46)-np.square(l/7.24))
        wrinkles=.5-.5*np.cos(2.39*l+i+.64*np.sin(.377*y+.41*z))
        knots+=crown*(.63+.59*wrinkles)
        relief+=crown*(1.14-.79*wrinkles)
    v[:,0]+=.001*relief
    mesh.vertices.foreach_set('co',v.ravel())
    mesh.update()
    m=mesh.materials[0]
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    def color(field,amount,tint):
        a=mesh.attributes.new(field,'FLOAT','POINT')
        a.data.foreach_set('value',np.minimum(1.,amount).astype('f'))
        strength=s.channel(m,'Attribute',attribute_name=field,port=2)
        shift=s.vec(m,'ADD',(1.,1.,1.),s.vec(m,'MULTIPLY',strength,tint))
        skin=bs.inputs['Base Color'].links[0].from_socket
        s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',skin,shift))
    color('Bending',knots,(-.067,-.278,-.316))
    color('Tendon',tracks,(.102,.075,.047))


def touch_mesh(mesh):
    """親指と中指を支え、示指と側二指を異なる間で起こす。爪床も同じ変位場に置く。"""
    from people.elder import smooth_vec
    xyz=np.empty((len(mesh.data.vertices),3),'f')
    mesh.data.vertices.foreach_get("co",xyz.ravel())
    x,y,z=xyz.T
    mesh.shape_key_add(name="Pressure")
    result=[]
    for tag,w,q,r in [
        ("Explore",smooth_vec(-.023,-.033,y),.00622,-.201),
        ("Uncurl",smooth_vec(-.005,.029,y),.0093,-.292)]:
        strength=w*smooth_vec(.014,.032,z)*smooth_vec(.045,.009,x)
        # 指腹に触れているところは周方向へ滑らせてから離す。
        a=r*strength
        vertices=xyz.copy()
        vertices[:,0]=x*np.cos(a)-z*np.sin(a)
        vertices[:,2]=x*np.sin(a)+z*np.cos(a)+strength*q
        vertices[:,1]+=strength*(.00474 if r<-.25 else -.00264)
        key=mesh.shape_key_add(name=tag)
        key.data.foreach_set("co",vertices.ravel())
        result.append(key)
    # 親指を下げ、次に小指と薬指、最後に支えていた中指を上げて嵌合を外す。
    gate=smooth_vec(-.007,.021,z)
    along=smooth_vec(-.01,-.0021,y)
    for tag,w,q,x0,z0 in [
        ('Lift thumb',smooth_vec(.001,-.019,z)*smooth_vec(-.094,-.058,z)*smooth_vec(.046,.021,x),-.235,.039,-.033),
        ('Lift last',gate*along,.361,.043,.009),
        ('Lift first',gate*(1.-along),.364,.042,.009)]:
        if tag=='Lift last':
            w=w*(.852+.317*smooth_vec(.011,.026,y))
        if tag=='Lift first':
            w=w*(.939+.163*smooth_vec(-.023,-.039,y))
        a=q*w
        xx,zz=x,z
        if q>0.:
            # 離すと同時に基節を起こし、遅れて中節と末節を開く。各関節より先を一体で回す。
            px=.0258-.0083*np.exp(-np.square((y+.016)/.011))
            pz=.0365+.0026*smooth_vec(-.017,-.033,y)
            b=.339*w*smooth_vec(px+.009,px-.011,x)
            xx=px+(x-px)*np.cos(b)+(z-pz)*np.sin(b)
            zz=pz-(x-px)*np.sin(b)+(z-pz)*np.cos(b)
        data=xyz.copy()
        data[:,0]=x0+(xx-x0)*np.cos(a)+(zz-z0)*np.sin(a)
        data[:,2]=z0-(xx-x0)*np.sin(a)+(zz-z0)*np.cos(a)
        key=mesh.shape_key_add(name=tag)
        key.data.foreach_set("co",data.ravel())
        result.append(key)
    return result


class Grip:
    def __init__(self,side,parent,draft,shade):
        from bench.complexion import weather
        self.side=side
        self.root=s.obj("Hand • drawtube" if side=='R' else "Hand • slow motion",parent=parent)
        self.root.rotation_mode='QUATERNION'
        fingers,palm,nails=(RIGHT,R_PALM,R_NAILS) if side=='R' else (LEFT,L_PALM,L_NAILS)
        self.hand=build_hand(self.root,draft,fingers,palm,nails,skin=shade)
        press(side,self.hand.data)
        self.hand.modifiers[0].iterations=5
        weather(self.hand)
        from bench.detail import fingers as creases
        creases(self.hand,fingers)
        if side=='R':
            tendons(self.hand)
            self.keys=[touch_mesh(m) for m in self.root.children if m.type=='MESH']
        self.parts=pads(side,self.hand)
        self.wrist=R_WRIST if side=='R' else L_WRIST

    def pose(self,g,pivot,optic):
        if self.side=='R':
            self.root.location=optic@Vector((0.,0.,CENTER))
            f=ease(2106.,2145.,g)-.548*ease(2146.,2167.,g)
            # 鏡筒を軸にして掌を上へ巻く。焦点の微調整が終わってから人差し指を戻す。
            roll=-7.4-13.2*(ease(2072.,2094.,g)-ease(2094.,2127.,g))+10.3*ease(2102.,2154.,g)+12.1*f-24.3*trim(g)-7.9724*ease(2210.,2227.,g)
            roll+=8.6*(ease(2135.,2156.,g)-ease(2158.,2178.,g))
            roll+=19.6*(ease(2139.,2178.,g)-ease(2208.,2224.,g))
            self.root.rotation_quaternion=pivot.to_quaternion()@Quaternion(Y,radians(roll))
            probe=.13+.73*ease(2079.,2099.,g)-.86*ease(2099.,2122.,g)
            probe+=.212*ease(2136.,2148.,g)-.289*ease(2149.,2159.,g)+.792*ease(2169.,2180.,g)-.658*ease(2180.,2195.,g)+.399*ease(2196.,2204.,g)-.44*ease(2204.,2212.,g)
            loose=.43+.41*ease(2033.,2082.,g)-.812*ease(2101.,2127.,g)+.329*ease(2151.,2178.,g)-.152*ease(2178.,2197.,g)+.265*ease(2197.,2210.,g)
            release=ease(2212.,2225.,g)
            drop=ease(2222.,2243.,g)
            slide=ease(2217.25,2236.07,g)
            clear=ease(2224.,2234.,g)
            self.root.location+=self.root.rotation_quaternion@Vector((.119*slide+.014*clear,-.041*slide-.006*clear,-.121*drop))
            fan=ease(2227.,2251.,g)
            self.root.rotation_quaternion=self.root.rotation_quaternion@Quaternion(Y,-.24*fan)
            values=[probe*(1.-release),loose*(1.-release),ease(2209.,2221.,g)*(1.-.78*fan),
                    ease(2210.,2222.,g)*(1.-.82*fan),ease(2214.,2227.,g)*(1.-.866*fan)]
            for keys in self.keys:
                for key,value in zip(keys,values):
                    key.value=value
                    s.key(key,g,'value')
        else:
            self.root.location=pivot@HANDLE
            # 棒の高さは一定。手を置く間に体を寄せ、握りを少しずつ送りながら手首を伸ばす。
            roll=radians(-74.+25.2*ease(2081.,2137.,g)-5.61*ease(2220.,2246.,g))
            self.root.rotation_quaternion=pivot.to_quaternion()@Quaternion((0.,0.,1.),roll)
        s.key(self.root,g,"location","rotation_quaternion")
        return self.root.location+self.root.rotation_quaternion@self.wrist
