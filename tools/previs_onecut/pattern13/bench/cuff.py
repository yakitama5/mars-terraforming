"""長衣の袖底に寄せたシャツの袖口。腕の二節解に追従し、手の角度とは独立。"""
from math import cos,sin,tau

from mathutils import Vector,Matrix

import craft as c
import stage as s


def weave():
    mat,bs,p=s.pigment("Cuffs • gathered flax",rough=.82)
    warp=s.noise(mat,s.vec(mat,'MULTIPLY',p,(.83,1.,.14)),1249.,2.3,.591,.1)
    weft=s.noise(mat,s.vec(mat,'MULTIPLY',p,(.13,.13,1.)),1127.,2.,.533,.0)
    grain=s.mathnode(mat,'MULTIPLY_ADD',warp,.65,s.mathnode(mat,'MULTIPLY',weft,.511))
    fold=s.noise(mat,p,103.,4.,.519,.154)
    base=s.ramp(mat,fold,[(.18,(.171,.112,.068)),(.447,(.342,.244,.162)),
                           (.58,(.426,.324,.207)),(.793,(.614,.509,.346))])
    s.feed(mat,bs,"Base Color",s.vec(mat,'MULTIPLY',base,s.mathnode(mat,'MULTIPLY_ADD',grain,.37,.824)))
    s.feed(mat,bs,"Sheen Weight",.216)
    s.feed(mat,bs,"Sheen Roughness",.477)
    s.bump(mat,bs,grain,.000234,.413)
    return mat


def shirt(root,side,mat,thread,horn):
    scale=1. if side=='L' else .967
    phase=.17 if side=='L' else .621
    def fold(z,r,a,w):
        flute=cos(16.*a+phase+53.*z)+.48*cos(8.*a-.63-12.*z)+.26*sin(21.*a+.69+28.*z)
        t=r+.00248*w*flute+.00119*sin(3.*a+phase-24.*z)
        t*=scale
        rise=.0015*cos(2.*a+phase)+.000867*cos(5.*a)+.00107*w*cos(11.*a+.7)
        return (t*cos(a),t*.916*sin(a),z+rise)
    profile=[(-.009,.020,.13),(-.026,.0206,.114),(-.0333,.0218,.097),
             (-.0348,.0229,.102),(-.0352,.0282,.138),(-.034,.0294,.137),
             (-.0331,.03,.158),(-.03,.0302,.16),(-.023,.0308,.217),
             (-.0221,.0302,.236),(-.0214,.0293,.246),(-.0207,.0296,.39),
             (-.0195,.0318,.618),(-.0184,.0331,.857),(-.0169,.0343,.98),
             (-.0156,.0358,1.063),(-.0144,.0382,.984),(-.0122,.0409,.867),
             (-.0097,.0436,.771),(-.0082,.0458,.462),(-.0064,.0472,.381),
             (-.0041,.0492,.294),(-.0023,.0517,.213),(.001,.054,.186),
             (.0036,.053,.132),(.0054,.045,.118),(.003,.023,.103)]
    shape,faces=[],[]
    n=128
    for j,(z,r,w) in enumerate(profile):
        for k in range(n):
            shape.append(fold(z,r,k*tau/n,w))
            if j:
                a,b=j*n+k,j*n+(k+1)%n
                faces.append((a-n,b-n,b,a))
    c.mesh("Sleeve • pleated inset",shape,faces,mat,root,smooth=True)
    for z,r,w in ((-.0326,.03014,.159),(-.0239,.0309,.214),(-.0062,.0476,.326)):
        c.thread("Cuff • oversewn hem",[fold(z,r,k*tau/n,w) for k in range(n)],.00044,thread,root,closed=True)
    # 折り返しを濃い糸でかがり、端に明るい亜麻の一針ずつを残す。
    pale,_,_=s.pigment("Hem • flax",(.713,.535,.338),rough=.837)
    for t in range(42):
        line=[]
        for i in range(6):
            q=(t+i*.149)*tau/42.
            z=-.02958-.0011*sin((i*.2-.5)*1.98)
            line.append(fold(z,.03061,q,.163))
        c.thread("Cuff • catch stitch",line,.000347,pale,root,1)
    top=Vector(fold(-.028,.0304,1.537,.168))
    c.rod("Horn button",top,top+Vector((.0,.0023,.0)),.00316,thread,root,.00274,24)
    for shift in (-.0007,.0007):
        d=top+Vector((shift,.00225,.0))
        c.rod("Stitch",d,d+Vector((.0,.00055,.0)),.000353,thread,root,.000334,8)


class Sleeves:
    """actor.pose の直後に同じGで pose。左右とも人物ローカルで処理する。"""
    def __init__(self,actor,sides=('L','R')):
        self.actor=actor
        self.cuffs={}
        self.last={}
        cloth=weave()
        thread,_,_=s.pigment("Cuff • thread",(.086,.053,.031),rough=.81)
        horn,_,_=s.pigment("Button • horn",(.044,.024,.013),rough=.326)
        for side in sides:
            o=s.obj("Cuff • "+side,parent=actor.root)
            o.rotation_mode='QUATERNION'
            shirt(o,side,cloth,thread,horn)
            self.cuffs[side]=o

    def pose(self,g):
        for side,o in self.cuffs.items():
            wrist=self.actor.landmark('wrist.'+side)
            elbow=self.actor.landmark('elbow.'+side)
            z=(elbow-wrist).normalized()
            if side in self.last:
                last=self.last[side]
                q=(last@Vector((0.,0.,1.))).rotation_difference(z)@last
                if q.dot(last)<0.:
                    q.negate()
            else:
                up=Vector((0.,0.,1.)) if abs(z.z)<.99 else Vector((0.,1.,0.))
                x=up.cross(z).normalized()
                q=Matrix((x,z.cross(x),z)).transposed().to_quaternion()
            o.location=wrist
            o.rotation_quaternion=q
            self.last[side]=q.copy()
            if g is not None:
                s.key(o,g,'location','rotation_quaternion')
