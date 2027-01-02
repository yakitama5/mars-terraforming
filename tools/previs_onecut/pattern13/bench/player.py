"""検品から研磨までの着座。注視先、両手首、肘の置き場を別々に動かす。"""
from math import sin, cos

from mathutils import Quaternion, Vector
from clock9 import smooth, ease
from people.actor import Actor,X,Y,Z
from bench.action import holding, polishing, wrists, TUBE_MOUTH
from bench.candle import LIGHT
from bench.instruments import REST
from bench.glass import RADIUS
from people.elder import Elder
from bench.linen import Cotton,tailor
from bench.fitting import armhole
from bench.scratches import location

BASE = Vector((.067,.526,.0))


def squint(g):
    def close(a,b,c):
        return smooth(a,b,g)-smooth(b,c,g)
    shut=close(1772.,1775.,1779.)+.897*close(1863.,1866.,1870.)+close(1933.,1936.,1941.)
    # 光の筋を追う側は開けておく。手前を調べ、次に遠くへ合わせて眉を上げる。
    strain=.736*(ease(1792.,1803.,g)-.794*ease(1824.,1832.,g)-.206*ease(1849.,1856.,g))
    narrow=.078*(ease(1802.,1818.,g)-ease(1821.,1828.,g))+.051*close(1820.,1823.,1827.)
    return dict(L=shut+(.021+narrow)*(1.-shut),R=shut+strain*(1.-shut))


def sightline(eye,point,normal):
    """瞳から芯の光へ向かう光線がレンズの主平面を通る位置。"""
    ray=LIGHT-eye
    d=ray.dot(normal)
    if abs(d)<.00001:
        return None
    t=(point-eye).dot(normal)/d
    lateral=(eye+ray*t-point).length
    return dict(fraction=round(t,4),radius_mm=round(lateral*1000,2),
                through=0.<t<1. and lateral<RADIUS)


def shut_lid(actor):
    """瞑る側は上瞼の丸みを残し、睫毛の根元を下瞼に寄せる。"""
    import stage as s
    from math import exp
    for eye in actor.face.eyes:
        blink=eye.keys[1][0]
        for i,point in enumerate(blink.data):
            v,u=divmod(i,73)
            along=(u-36.)/36.
            arch=max(.0,1.-along**2)**.67
            t=v/13.
            # 瞼を閉じても眉下の皮膚は下げない。開眼時の付け根まで覆って黒い眼窩の縁を隠す。
            catch=smooth(.234,.934,t)
            resting=blink.relative_key.data[i].co
            point.co=point.co.lerp(resting,catch)
            # 目尻の皮膚につなぎ、閉じた瞼にだけ浅い横皺を寄せる。
            vein=exp(-((t-.618-.043*along)/.078)**2)
            point.co.y+=arch*(.000218*vein-.00197*sin(3.14159*t)**1.33)
            point.co.z+=arch*(.00075*t-.00049)*sin(3.14159*t)
    for part in actor.face.root.children:
        if not part.name.startswith("Upper lid"):
            continue
        m=part.data.materials[0]
        blend=next(n for n in m.node_tree.nodes if n.type=='MIX_SHADER')
        shade=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        alpha=s.channel(m,'Attribute',attribute_name='margin',port=2)
        cover=s.ramp(m,alpha,[(.0,(1.,)*3),(.501,(1.,)*3),(.763,(.959,)*3),(.973,(.074,)*3)])
        s.feed(m,blend,0,cover)
        skin=shade.inputs['Base Color'].links[0].from_socket
        fold=s.ramp(m,alpha,[(.01,(.84,)*3),(.118,(.974,)*3),(.28,(1.23,)*3),
                              (.445,(1.19,)*3),(.619,(.968,)*3),(.74,(1.26,)*3)])
        s.feed(m,shade,'Base Color',s.vec(m,'MULTIPLY',skin,fold))


def lashes(actor):
    """上瞼の縁に沿わせた睫毛。瞬きと目を見開くときの根元を瞼から取る。"""
    import stage as s
    from math import pi
    from random import Random
    from people.elder import fibres
    rng=Random(7142)
    pigments=[s.pigment("Lash • %d"%i,tone,rough=.542)[0]
              for i,tone in enumerate(((.021,.013,.008),(.059,.035,.018),(.122,.086,.059)))]
    for eye in actor.face.eyes:
        flutter=[]
        for j in range(74):
            u=(j+.5+rng.uniform(-.38,.38))/74.
            k=6+u*61
            length=rng.uniform(.00356,.00677)*(.423+.577*sin(pi*u))
            sweep=(u-.5)*.873+rng.gauss(.0,.16)
            flutter.append((k,length,sweep,rng.uniform(.000088,.000149),rng.choices(range(3),(.528,.355,.117))[0]))
        close,wide=eye.keys[1]
        def paths(shape,drop):
            result=[]
            for u,length,sweep,width,shade in flutter:
                i=int(u)
                root=shape.data[i].co.lerp(shape.data[i+1].co,u-i)
                line=[]
                for j in range(6):
                    t=j/5.
                    v=Vector((sweep*t,-t*(.881-.173*drop),(.351*t-.263-.695*drop)*t))
                    line.append(tuple(root+Vector((0.,-.000071,.000017))+length*v))
                result.append((width,shade,line))
            return result
        surface=fibres("Upper lashes • "+eye.side,paths(close.relative_key,.0),actor.face.root,pigments)
        surface.visible_shadow=False
        surface.shape_key_add(name="Rest")
        keys=[]
        for source,tilt in ((close,1.),(wide,-.056)):
            block=surface.shape_key_add(name=source.name,from_mix=False)
            for j,(_,_,points) in enumerate(paths(source,tilt)):
                for k,p in enumerate(points):
                    offset=18*j+3*k
                    centre=sum((surface.data.vertices[offset+a].co for a in range(3)),Vector())/3.
                    for i in range(offset,offset+3):
                        block.data[i].co+=Vector(p)-centre
            keys.append(block)
        eye.keys.append(keys)


def fade_temples(actor):
    """8Kの地色から、分け目の下に当たる産毛だけを暗い銀髪へなじませる。"""
    import numpy as np
    import stage as s
    from people.elder import smooth_vec
    data=actor.body.data
    points=np.empty((len(data.vertices),3),'f')
    data.attributes['skin_local'].data.foreach_get('vector',points.ravel())
    x,y,z=points.T
    margin=smooth_vec(.035,.054,x)*smooth_vec(-.067,-.057,y)*smooth_vec(-.036,-.05,y)
    amount=margin*smooth_vec(1.636,1.658,z)*smooth_vec(1.703,1.686,z)
    flow=data.attributes.new('silver_down','FLOAT','POINT')
    flow.data.foreach_set('value',amount)
    m=data.materials[0]
    bs=m.node_tree.nodes.get('Principled BSDF')
    colour=bs.inputs['Base Color'].links[0].from_socket
    weight=s.channel(m,'Attribute',attribute_name='silver_down',port=2)
    p=s.channel(m,'Attribute',attribute_name='skin_local',port=1)
    grain=s.noise(m,s.vec(m,'MULTIPLY',p,(1.,.436,.553)),1438.,2.,.43,.174)
    dye=s.mathnode(m,'MULTIPLY_ADD',grain,.362,.651)
    shade=s.vec(m,'MULTIPLY',(.693,.512,.217),s.mathnode(m,'MULTIPLY',weight,dye))
    scale=s.vec(m,'SUBTRACT',(1.,1.,1.),shade)
    s.feed(m,bs,'Base Color',s.vec(m,'MULTIPLY',colour,scale))


class Scholar:
    def __init__(self,room,draft,measure=False):
        self.actor=Actor("astronomer",height=1.73,parent=room.root,trim=("L","R"),detail=True)
        self.actor.root.location=BASE
        tailor(self.actor)
        self.elder=Elder(self.actor)
        fade_temples(self.actor)
        shut_lid(self.actor)
        lashes(self.actor)
        if not draft and not measure:
            from random import Random
            from people.features import sculpture
            from people.elder import locks
            surface=sculpture(self.actor.body)
            from people.groom import anchor
            hair=[self.elder.hair]
            pigments=list(self.elder.hair.data.materials)
            for seed in (1273,9512):
                hair.append(locks(self.actor,surface,Random(seed),pigments))
            anchor(self.actor,hair)
        armhole(self.actor)
        self.cards={}
        self.cuffs=Cotton(self.actor)

    def pose(self,g):
        actor=self.actor
        a = 1.-ease(1754.,1821.,g)
        h = ease(1849.,1895.,g)
        dip = ease(1842.,1887.,g)
        beat = sin(.087*g+.94)
        s = sin((g-1902.)*.311)
        carry = ease(1953.,1987.,g)
        body_yaw = -.241-.36*a+.191*h-.517*carry
        # 手前を通すときは肩甲骨ごと前へ送る。腕を突っ張らず、肘に遊びを残す。
        forward=ease(1710.,1721.,g)-ease(1727.,1746.,g)
        spine = .074+.246*a+.281*h+.007*h*s+.077*carry+.026*forward
        pelvis = Quaternion(Z,body_yaw*.27) @ Quaternion(X,.047)
        chest = Quaternion(Z,body_yaw*.73) @ Quaternion(X,spine)
        # 皿に寄せ過ぎると視線が真下に落ちるため、僅かに腰を戻して顎を起こす。
        work=ease(1873.,1896.,g)-ease(1944.,1977.,g)
        tip = .041-.123*a+.412*dip-.154*ease(1944.,1980.,g)-.181*work
        glance = -.293+.269*a+.285*dip+.036*beat+.156*ease(1945.,1971.,g)+.433*carry
        head = Quaternion(Z,glance) @ Quaternion(X,tip) @ Quaternion(Y,.043-.082*dip+.017*beat)
        left,right=wrists(g)
        lens,r = holding(g)
        pad,_ = polishing(g)
        target = lens.lerp(REST,ease(1847.,1876.,g)).lerp(pad,ease(1894.,1906.,g))
        # 反射の端を探して一周し、目が先に皿へ降りる。
        target += Vector((.009*cos(.132*g),.0,.0064*sin(.201*g)))*(1.-dip)
        target=target.lerp(TUBE_MOUTH,ease(1942.,1960.,g))
        target=target.lerp(lens,ease(1972.,1993.,g))
        score=lens+r.to_matrix()@location()
        target=target.lerp(score,ease(1807.,1815.,g)-ease(1829.,1837.,g))
        # 瑕を確かめた目は、手前の面からその向こうの炎の方へ先に移す。
        target=target.lerp(LIGHT,ease(1827.,1835.,g)-ease(1846.,1855.,g))
        eye_target=target-BASE
        shift=(.014*a+.005*beat, -.013-.059*a-.009*h-.039*carry+.029*work-.007*forward,.014+.0026*beat)
        fold=ease(1789.,1811.,g)-ease(1850.,1871.,g)
        # 炎から引き寄せるとき、肘の下の長衣が研磨皿を越えるまで持ち上げる。
        over=.151*(ease(1785.,1797.,g)-ease(1799.,1810.,g))
        over+=.043*(ease(1850.,1864.,g)-ease(1868.,1880.,g))
        unfold=ease(1947.,1966.,g)
        over+=.329*unfold
        elbow_l=(.364+.153*h+.028*fold-.107*unfold,-.28+.106*h+.064*fold,.777+.186*h+.103*a-.148*fold+over)
        elbow_r=(-.452-.063*h,-.194+.092*h,.922+.021*h+.096*carry)
        blink=squint(g)
        feet={}
        for side,name,sign in (("L","Left",1.),("R","Right",-1.)):
            ankle=actor.initial[name+"Foot"]
            sole=(ankle.x-.027*sign,ankle.y-.522,.00524)
            feet[side]=(sole,Quaternion(),(sign*.177,-.755,.43))
        strain=.143+.517*(ease(1786.,1813.,g)-ease(1819.,1829.,g))+.203*dip
        wonder=.836*(ease(1826.,1835.,g)-ease(1839.,1854.,g))+.158*(1.-dip)+.443*work
        wonder+=.57*(ease(1817.,1823.,g)-ease(1823.,1831.,g))
        # 検品では覗き込む側だけ先に開く。傷を追う眉の動きとは分ける。
        lift=.473*(ease(1785.,1796.,g)-ease(1824.,1833.,g))
        state=actor.pose(g,shift=shift,pelvis=pelvis,chest=chest,head=head,seated=True,feet=feet,
                         right=(right-BASE,None,elbow_r),left=(left-BASE,None,elbow_l),
                         gaze=eye_target,blink=blink,breathe=beat,wonder=min(1.,wonder+lift))
        self.elder.play(g,strain,wonder)
        self.cuffs.pose(g)
        sites={k:actor.landmark(k)+BASE for k in ("eye.R","eye.L","wrist.L","wrist.R",
                                                 "elbow.R","elbow.L","shoulder.L","shoulder.R","head")}
        normal = r.to_matrix() @ Y
        self.cards[g]=dict(state=state,eyes={side:sightline(sites["eye."+side],lens,normal) for side in "RL"},
                           goal=list(target),blink=blink,wonder=wonder,lift=lift,strain=strain,points={k:list(v) for k,v in sites.items()})

    def notes(self,g):
        return self.cards[g]
