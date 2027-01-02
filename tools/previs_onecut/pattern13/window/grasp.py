"""雲台の調整棒と接眼筒を握る、異なる二つの握り方。形状設計はmm、配置はm。"""
from math import radians
from mathutils import Vector, Quaternion
import numpy as np
import stage as s
from bench.hand import build_hand
from bench.contacts import vertices
from window.mount import HANDLE, Y, trim, TURN_DEG
from clock9 import ease

from window.knuckles import RIGHT, R_PALM, R_NAILS, R_CARPUS, LEFT, L_PALM, L_NAILS, L_CARPUS

CENTER=.1248
R_WRIST=Vector(R_CARPUS)
L_WRIST=Vector(L_CARPUS)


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


def order_edges(mesh):
    """平滑化で各頂点に足し込む隣接点を、Blenderの処理スレッド数によらず同順にする。"""
    import bmesh
    bm=bmesh.new()
    try:
        bm.from_mesh(mesh)
        bm.verts.index_update()
        def label(edge):
            a,b=(v.index for v in edge.verts)
            return (a,b) if a<b else (b,a)
        # BMesh の数値キーに二つの頂点番号を詰めず、整数の順位だけを渡す。
        for i,edge in enumerate(sorted(bm.edges,key=label)):
            edge.index=i
        bm.edges.sort(key=lambda edge:edge.index)
        bm.edges.index_update()
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()


def press(side,mesh):
    """使い込んだ木と革の硬さに合わせて指腹の接触部だけを平らにする。"""
    xyz=np.empty((len(mesh.vertices),3),dtype='f')
    mesh.vertices.foreach_get("co",xyz.ravel())
    r,b=clearance(side,xyz)
    if side=='R':
        # 指腹の幅を考慮し、手前の真鍮環の段差をまたぐ部分を丸く保つ。
        h=xyz[:,1]+CENTER
        lip=.0261-.63*np.maximum(0.,np.maximum(.062-h,h-.09))
        b=np.where(xyz[:,2]<0.,np.maximum(b,lip)-.000095,b-.000128)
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
        # メートル単位の撮影座標を指先の 0.1 µm 単位へ移す。
        # 逆行列から距離の丸めまで倍精度を保ち、複数の内積の評価順も固定する。
        local=np.linalg.solve(np.asarray(optic,dtype='d'),np.asarray(hand.matrix_world,dtype='d'))
        v=np.einsum('ij,kj->ik',v,local[:3,:3],dtype='d')+local[:3,3]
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
    dorsal=smooth_vec(40.,49.,x)*smooth_vec(-71.,-43.,z)*smooth_vec(32.,6.,z)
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
    """手首を引く前に、同じ関節のまわりで皮膚と爪の屈曲を解く。"""
    from people.elder import smooth_vec
    xyz=np.empty((len(mesh.data.vertices),3),'f')
    mesh.data.vertices.foreach_get("co",xyz.ravel())
    xyz*=1000.
    joints={k:np.asarray(row[::-1],dtype='f') for k,row in RIGHT.items()}

    def closest(chain):
        gap=np.full(len(xyz),1.e6,'f')
        phase=np.zeros_like(gap)
        for j,(a,b) in enumerate(zip(chain,chain[1:])):
            ray=b[:3]-a[:3]
            u=np.einsum('ij,j->i',xyz-a[:3],ray)/(ray@ray)
            t=np.clip(u,0.,1.)
            d=np.linalg.norm(xyz-a[:3]-t[:,None]*ray,axis=1)
            h=d-a[3]-(b[3]-a[3])*t
            mask=h<gap
            gap[mask]=h[mask]
            phase[mask]=j+np.clip(u[mask],-.42 if j==0 else .0,1.23 if j==2 else 1.)
        return gap,phase

    atlas={k:closest(chain) for k,chain in joints.items()}
    field=np.array([gap for gap,_ in atlas.values()])
    influence=np.exp(-.628*(field-np.min(field,axis=0)))
    influence/=influence.sum(axis=0)
    weights=dict(zip(joints,influence))

    def extend(k,turns,spread):
        chain=joints[k]
        gap,f=atlas[k]
        moved=xyz.copy()
        # 末節から順に回す。節の付け根だけ、掌の肉へ滑らかに戻す。
        for j in (2,1,0):
            a=turns[j]*smooth_vec(j-.18,j+.3,f)
            px,_,pz=chain[j,:3]
            dx=moved[:,0]-px
            dz=moved[:,2]-pz
            moved[:,0]=px+dx*np.cos(a)+dz*np.sin(a)
            moved[:,2]=pz-dx*np.sin(a)+dz*np.cos(a)
        moved[:,1]+=spread*smooth_vec(.1,2.81,f)
        w=weights[k]*smooth_vec(10.,3.,gap)
        return (moved-xyz)*w[:,None]

    mesh.shape_key_add(name="Pressure")
    result=[]
    for tag,delta in (
        ("Explore",extend("index",(.003,-.005,.0009),-.045)),
        ("Uncurl",extend("ring",(.058,.081,.017),1.)+extend("little",(.089,.117,.032),2.48)),
        ("Lift thumb",extend("thumb",(-.198,-.166,-.129),-4.1)),
        ("Release little",extend("little",(.416,.492,.196),8.16)),
        ("Release ring",extend("ring",(.39,.502,.184),4.43)),
        ("Release index",extend("index",(.421,.558,.301),-6.91)),
        ("Release middle",extend("middle",(.281,.376,.142),-.16))):
        key=mesh.shape_key_add(name=tag,from_mix=False)
        key.data.foreach_set("co",((xyz+delta)*.001).ravel())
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
        order_edges(self.hand.data)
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
            roll=-7.4-13.2*(ease(2072.,2094.,g)-ease(2094.,2127.,g))+10.3*ease(2102.,2154.,g)+12.1*f-TURN_DEG*trim(g)-7.9724*ease(2210.,2227.,g)
            roll+=8.6*(ease(2135.,2156.,g)-ease(2158.,2178.,g))
            roll+=11.3*(ease(2139.,2178.,g)-ease(2208.,2224.,g))
            self.root.rotation_quaternion=pivot.to_quaternion()@Quaternion(Y,radians(roll))
            probe=.13+.73*ease(2079.,2099.,g)-.86*ease(2099.,2122.,g)
            probe+=.212*ease(2136.,2148.,g)-.289*ease(2149.,2159.,g)+.792*ease(2169.,2180.,g)-.658*ease(2180.,2195.,g)+.399*ease(2196.,2204.,g)-.44*ease(2204.,2212.,g)
            loose=.43+.41*ease(2033.,2082.,g)-.812*ease(2101.,2127.,g)+.329*ease(2151.,2178.,g)-.152*ease(2178.,2197.,g)+.265*ease(2197.,2210.,g)
            # 止めに入るときだけ小指の力を抜く。薬指、中指と一斉に離さない。
            loose+=.286*(ease(2185.,2196.,g)-ease(2196.,2206.,g))
            release=ease(2210.,2224.,g)
            drop=ease(2224.3,2244.,g)
            slide=ease(2217.25,2234.9,g)
            clear=ease(2222.,2231.,g)
            self.root.location+=self.root.rotation_quaternion@Vector((.119*slide+.014*clear,-.041*slide-.006*clear,-.121*drop))
            fan=ease(2227.,2251.,g)
            self.root.rotation_quaternion=self.root.rotation_quaternion@Quaternion(Y,-.24*fan)
            values=[probe*(1.-release),loose*(1.-release),ease(2209.,2221.,g)*(1.-.78*fan),
                    ease(2208.4,2217.5,g)*(1.-.82*fan),ease(2210.,2221.,g)*(1.-.78*fan),
                    ease(2212.87,2221.17,g)*(1.-.924*fan),ease(2215.,2228.5,g)*(1.-.822*fan)]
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
