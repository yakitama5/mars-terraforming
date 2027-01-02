"""新08〜11。観測者、右眼の位置、雲台と二つの握りを同一の尺度で解く。"""
from math import radians, pi, sin, cos, atan2, degrees
from mathutils import Matrix, Quaternion, Vector
import numpy as np
import stage as s
from people.actor import Actor, swing, X, Y, Z
from bench.contacts import vertices
from bench.cuff import Sleeves
from window import stitch
from people.elder import Elder
from clock9 import smooth,ease,blend
from window import lookout, detail, raking
from window.mount import aim,AZIMUTH,angles,SHIFT,stroke
from window.grasp import Grip, survey as grip_survey

HEIGHT=1.73
T=Matrix.Translation
Q=Quaternion
TURN=Q(Z,pi-AZIMUTH)
VIEW=Q(Z,-AZIMUTH)
AIR=.02258


def effort(g):
    """最初は金具を確かめてから空を見る。片眼を閉じるのは覗き込む直前。"""
    near=ease(2067.,2135.,g)
    recoil=.351*ease(2208.,2223.,g)+.243*ease(2223.,2239.,g)+.406*ease(2236.,2252.,g)
    align=near*(1.-recoil)
    lift=ease(2047.,2083.,g)
    breath=sin(.0583*(g-2113.))*(1.-align)
    focus=.757*smooth(2146.,2171.,g)-.302*smooth(2191.,2207.,g)+.545*smooth(2208.,2220.,g)
    return near,recoil,align,lift,breath,focus


def performance(g,optic):
    near,away,align,lift,breath,focus=effort(g)
    az,el=angles(g)
    axis=optic.to_3x3()@Z
    # 手と天体を交互に見て、鏡筒の延長線上へ入る。離れる時は金具へ視線を戻す。
    aim_late=ease(2090.,2117.,g)
    look=optic@Vector((-.008,.001,.007))
    sky=optic.translation+lookout.DIRECTION*74.
    lower=.033*(1.-lift)+.019*near
    first=SHIFT+Vector((1.628,-.041,1.552-lower+.0038*breath))
    first+=VIEW@Vector((-.013*lift,.019*lift,.006*lift))
    eye=first.lerp(optic.translation-AIR*axis,near)
    eye+=VIEW@Vector((-.083*away,-.081*away,.022*away))
    # 目を寄せながら首を正面へ向け切るまで、眉尻と真鍮の間に少し余裕を残す。
    eye-=axis*.0047*smooth(2107.,2119.,g)*smooth(2135.,2124.,g)
    # 金具と天体は距離が大きく違う。注視する向きと、二眼の輻輳距離を別々に移す。
    def look_at(a,b,t):
        x,y=a-eye,b-eye
        v=x.normalized().lerp(y.normalized(),t).normalized()
        return eye+v/((1.-t)/x.length+t/y.length)
    gaze=look_at(look,sky,ease(2030.,2045.,g)*(1.-ease(2072.,2088.,g)))
    gaze=look_at(gaze,optic.translation+axis*8.,aim_late)
    # 息をのんで少し離れ、指先より先へ視線を残してから接眼の縁を見直す。
    gaze=look_at(gaze,optic.translation+axis*.68,ease(2212.,2226.,g))
    # 顔を離すと目の前へ戻ってくる近い側の口金を見直す。指先より先に視線が移る。
    gaze=look_at(gaze,optic@Vector((-.0196,.0051,.017)),ease(2221.,2235.,g))
    # 膝と腰にも荷重を分担させ、頭だけを窓側へ突き出さない。
    dip=.133+.299*near-.181*away+.0081*breath
    pivot=ease(2072.,2122.,g)
    # 顔が軸から離れても左肩は雲台へ残す。
    turn=.979-.748*pivot+.032*align+.153*ease(2224.,2247.,g)
    chest=Q(Z,-turn)@Q(X,dip)@Q(Y,.015+.042*align)
    rise=ease(2032.,2047.,g)
    up=radians(-10.9+30.06*rise-15.38*near+2.33*focus+3.94*ease(2211.,2231.,g)-1.72*ease(2232.,2244.,g))
    inspect=1.314-.843*ease(2029.,2045.,g)+.318*ease(2073.,2092.,g)
    inspect*=1.-ease(2093.,2125.,g)
    up-=radians(11.67*ease(2075.,2092.,g)*(1.-ease(2097.,2120.,g)))
    # 接眼に手を添えた直後は顎を引き切らず、縁を確かめる動作で顔を少し下げる。
    up+=radians(7.8*(1.-ease(2021.,2033.,g)))
    up+=radians(2.1*(1.-ease(2031.,2046.,g)))
    neck=Q(Z,AZIMUTH-az-inspect-.637*away+.039*align)@Q(X,-up)@Q(Y,.119*align)
    # 接眼へ向けた角膜中心を合わせる。素体の正面視の目印と眼球の回転中心は別。
    eye-=.0133*(TURN@neck@Y+axis)*align
    head=chest.inverted()@neck
    def bat(t):
        return smooth(t-2.8,t,g)*smooth(t+4.6,t+.9,g)
    # 細部を探して一度細め、目を離す前に驚きが来る。頭を振らずに瞼の張りを変える。
    seek=ease(2164.,2179.,g)-ease(2179.,2191.,g)
    # 行き過ぎた間は片眼を少し細め直す。指を止めてから眉を開き、顔より先に瞳を見せる。
    seek+=.682*(ease(2188.,2197.,g)-ease(2197.,2206.,g))
    notice=ease(2201.,2211.,g)-ease(2214.,2222.,g)
    focus=focus*(1.-.632*seek)
    focus+=(.978-focus)*notice
    both=max(bat(2035),bat(2102),.038*bat(2196))
    # 目標が近くなるときは、瞳の動きを先に見せ、下瞼に少し力を入れる。
    settle=.18*(ease(2064.,2075.,g)-ease(2097.,2109.,g))
    both=max(both,settle)
    blink={'R':max(both,(.014+.632*ease(2106.,2137.,g)*(1.-(.779+.187*notice)*focus))*(1.-away)),
           'L':max(both,ease(2107.,2136.,g)*(1.-ease(2210.,2223.,g)))}
    wonder=min(1.,focus*(1.-.26*ease(2239.,2249.,g))+.908*rise*(1.-ease(2091.,2138.,g))-.294*(ease(2065.,2077.,g)-ease(2098.,2113.,g)))
    return eye,chest,head,gaze,blink,wonder


def spine(actor,chest,head):
    r=actor.initial
    m=Matrix.Identity(4)
    for bone,q,f in [('Spine',chest,.24),('Spine1',chest,.43),('Spine2',chest,.33),
                     ('Neck',head,.46),('Head',head,.54)]:
        m=m@swing(r[bone],Q().slerp(q,f))
    return m@actor.sides["R"]


def points(matrix,v):
    return v@np.asarray(matrix.to_3x3(),dtype="f").T+np.asarray(matrix.translation,dtype="f")


def camera_distance(sc,body,optic,extension):
    """カメラ〜人体、接眼金具〜人体の各距離を評価後のメッシュで調べる。"""
    v=vertices(body)
    local=optic.inverted()@body.matrix_world
    p=points(local,v)
    w=sc.camera.matrix_world.translation
    xyz=(optic.inverted()@w)
    d=p-np.asarray(xyz,dtype='f')
    camera=float(np.sqrt((d*d).sum(axis=1).min()))
    eye=np.maximum(np.hypot(p[:,0],p[:,1])-.02395,np.maximum(-p[:,2]-.00082+extension,p[:,2]-.067))
    lip=np.maximum(.0262,.02524+.0128*(p[:,2]-.069))
    scope=np.maximum(np.hypot(p[:,0],p[:,1])-lip,np.maximum(.067-p[:,2],p[:,2]-.883))
    nearest=np.argmin(np.minimum(eye,scope))
    return dict(camera_mm=round(camera*1000.,3),closest=list(map(float,p[nearest])),
                tube_mm=round(float(np.minimum(eye,scope).min())*1000.,3))


class Observation:
    def __init__(self,room,scope,draft):
        self.actor=a=Actor('astronomer',HEIGHT,room.root,trim=('L','R'))
        self.scope=scope
        detail.crease_robe(a)
        self.cuffs=Sleeves(a)
        # 先の閉じた小襞の上に折り返す。袖口の山が口金の手前で細く立たないようにする。
        self.cuffs.cuffs['L'].scale=(1.012,1.012,.987)
        self.cuffs.cuffs['R'].scale=(1.031,1.031,1.045)
        self.elder=Elder(a)
        self.glints=detail.Glints(a)
        raking.lights_and_linen(a,self.cuffs)
        self.inhale=raking.silver(a,self.elder,draft)
        self.right=Grip('R',room.root,draft,None)
        self.left=Grip('L',room.root,draft,None)
        self.hands={'L':self.left,'R':self.right}
        self.hems=stitch.bind(self.cuffs,self.hands)
        eye,chest,head,*_=performance(2164,aim(2164)[0])
        a.root.rotation_mode='QUATERNION'
        a.root.rotation_quaternion=TURN
        self.base=eye-TURN@spine(a,chest,head)
        self.base.z=.0
        self.base+=TURN@Vector((.264,-.116,.0))
        a.root.location=self.base
        self.transform=T(self.base)@TURN.to_matrix().to_4x4()
        self.inv=self.transform.inverted()
        self.contact=None

    def pose(self,g):
        a=self.actor
        optic,pivot=aim(g)
        eye,chest,head,gaze,blink,wonder=performance(g,optic)
        shift=self.inv@eye-spine(a,chest,head)
        wr=self.inv@self.right.pose(g,pivot,optic)
        wl=self.inv@self.left.pose(g,pivot,optic)
        stats=a.pose(g,shift=shift,chest=chest,head=head,
            right=(wr,None,(-.418,-.273,.923-.22*(1.-ease(2078.,2124.,g)))),left=(wl,None,(.862-.273*ease(2096.,2138.,g),-.318,1.235-.417*ease(2096.,2138.,g))),
            gaze=self.inv@gaze,blink=blink,wonder=wonder)
        if g>2225:
            # 接眼部から離れた後は、既に求めた手首を動かさず前腕の向きへ戻す。
            hand=self.right.root
            pivot=self.transform@a.landmark('wrist.R')
            arm=pivot-self.transform@a.landmark('elbow.R')
            across=hand.rotation_quaternion@(Vector((.043,-.008,-.017))-self.right.wrist)
            turn=Q().slerp(across.rotation_difference(arm),.792*ease(2225.,2241.,g))
            hand.rotation_quaternion=turn@hand.rotation_quaternion
            hand.location=pivot-hand.rotation_quaternion@self.right.wrist
            s.key(hand,g,'location','rotation_quaternion')
        self.cuffs.pose(g)
        stitch.pose(self.hems,self.cuffs,self.hands,TURN,g)
        self.glints.key(g,blink,wonder)
        # 瞼の動きに眉が三コマ遅れ、手の力が抜けるころ息を吸う。
        brow=wonder*(1.-.673*(ease(2115.,2152.,g)-ease(2185.,2201.,g)))
        brow+=.189*ease(2219.,2226.,g)*(1.-ease(2237.,2253.,g))
        brow=min(1.,brow)
        self.elder.play(g,(.258+.742*ease(2074.,2131.,g))*(1.-brow),brow)
        for key,grin in self.inhale:
            key.value=.221*smooth(2143.,2166.,g)*smooth(2208.,2184.,g)
            key.value+=.247*smooth(2047.,2064.,g)*smooth(2118.,2086.,g)
            key.value+=(.487*smooth(2185.,2198.,g)+.513*smooth(2213.,2228.,g))*smooth(2256.,2235.,g)
            s.key(key,g,'value')
            grin.value=(.243*smooth(2191.,2204.,g)+.685*smooth(2213.,2226.,g))*smooth(2262.,2238.,g)
            grin.value+=.256*smooth(2049.,2078.,g)*smooth(2120.,2092.,g)
            # 眉を寄せる時だけ頬骨の上側に少し力を残す。
            grin.value+=.227*ease(2163.,2179.,g)*(1.-ease(2184.,2198.,g))
            s.key(grin,g,'value')
        markers={k:list(self.transform@a.landmark(k))
                 for k in ['eye.R','eye.L','elbow.R','elbow.L','wrist.R','wrist.L','head','chest']}
        vec=optic.inverted()@Vector(markers['eye.R'])
        globe=Vector(markers['eye.R'])+.0133*(self.transform.to_3x3()@a.frame['Head'].to_3x3()@Y)
        actual=self.transform.to_3x3()@a.frame['Head'].to_3x3()
        ir=next(i for i in a.face.eyes if i.side=='R')
        ray=actual@(ir.pupil.rotation_quaternion@Y)
        stats['look_error_deg']=round(ray.angle(gaze-globe)*180./pi,5)
        pupil=globe+.0133*ray
        line=optic.inverted()@pupil
        line.z-=stroke(g)
        stats.update(pupil_mm=[round(x*1000.,4) for x in line],world=markers,eye_mm=[round(x*1000.,4) for x in vec],shift=list(shift),
                     blink=blink,wonder=wonder,focus=list(gaze))
        return stats

    def measure(self,sc,g):
        if not self.contact:self.contact=grip_survey('L',self.left.hand,parts=self.left.parts)
        optic=self.scope.glass.matrix_world
        contact=dict(drawtube=grip_survey('R',self.right.hand,optic,self.right.parts),lever=self.contact)
        d=camera_distance(sc,self.actor.body,optic,stroke(g))
        for side,cuff in self.cuffs.cuffs.items():
            obj=next(o for o in cuff.children if o.name.startswith('Sleeve • pleated inset'))
            d[side+'_cuff_mm']=camera_distance(sc,obj,optic,stroke(g))['tube_mm']
        d['wrist_deg']={}
        for side,grip,across in [('L',self.left,(-.032,-.016,.004)),('R',self.right,(.043,-.008,-.017))]:
            cuff=self.cuffs.cuffs[side].matrix_world
            joint=cuff.translation
            forearm=-(cuff.to_quaternion()@Z)
            palm=grip.hand.matrix_world@Vector(across)-joint
            d['wrist_deg'][side]=round(180./pi*forearm.angle(palm),3)
        # 調節環の指示値と独立に、掌に固定した軸を実際の鏡筒座標で測る。
        radial=(optic.inverted()@self.right.root.matrix_world).to_3x3()@X
        d.update(grip=contact,eye_piece=s.follow(sc,self.scope.draw.matrix_world.translation),
                 travel_mm=round(self.scope.draw.location.z*1000.,4),
                 grip_angle=round(degrees(atan2(radial.y,radial.x)),5),
                 drive_deg=round(self.scope.drive.rotation_euler.z*180./pi,4),
                 right=s.follow(sc,self.right.root.matrix_world.translation),
                 left=s.follow(sc,self.left.root.matrix_world.translation))
        return d


def build(sc,draft,picks):
    return lookout.stage(sc,draft,picks,Observation)
