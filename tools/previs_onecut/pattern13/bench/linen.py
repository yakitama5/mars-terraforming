"""机の近接用の袖。上腕側を縮め、シャツの袖口だけ手根の曲げに沿わせる。"""
import bpy
import numpy as np
from mathutils import Quaternion,Vector

import stage as s
from bench.cuff import Sleeves


def _ease(a,b,x):
    t=np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)


def _coordinates(mesh):
    p=np.zeros((len(mesh.vertices),3),dtype='f')
    mesh.vertices.foreach_get('co',p.ravel())
    return p


def tailor(actor):
    """既存の切り口と裏地を含めて絞る。肘を支点とする衣装のウェイトは保つ。"""
    body=actor.body.data
    v=_coordinates(body)
    for name,phase in (('Left',.26),('Right',.93)):
        wrist=actor.initial[name+'Hand']
        axis=(wrist-actor.initial[name+'ForeArm']).normalized()
        tangent=axis.orthogonal().normalized()
        d=v-np.asarray(wrist,dtype='f')
        along=d@np.asarray(axis,dtype='f')
        radial=d-along[:,None]*np.asarray(axis,dtype='f')
        r2=np.einsum('ij,ij->i',radial,radial)
        pick=(along>-.308)&(along<.042)&(r2<.128**2)
        w=_ease(-.172,-.004,along[pick])
        edge=radial[pick]
        a=np.arctan2(edge@np.asarray(axis.cross(tangent)),edge@np.asarray(tangent))
        t=w*(-.236+.046*np.sin(4.*a+phase)+.023*np.cos(7.*a-.91))
        # 上腕との境は広く、内袖へ寄るほど細く。前腕を圧迫する鋭い皺は避ける。
        gather=_ease(-.308,-.16,along[pick])*_ease(-.008,-.062,along[pick])
        gather*=_ease(.036,.068,np.sqrt(r2[pick]))*_ease(.128,.103,np.sqrt(r2[pick]))
        t+=gather*(-.153+.051*np.cos(72.*along[pick]+2.21*np.sin(3.*a+phase)))
        lift=w*(.0124+.00264*np.cos(4.*a+.817)+.00127*np.sin(11.*a+phase))
        v[pick]+=t[:,None]*edge-lift[:,None]*np.asarray(axis)
    body.vertices.foreach_set('co',v.ravel())
    body.update()
    # 袖の内側でたわむ上腕布だけに働かせ、肘と胸が重なる輪郭を柔らかくする。
    elbow=actor.initial['LeftForeArm']
    mask=(np.linalg.norm(v-np.asarray(elbow),axis=1)<.171)&(v[:,0]>.173)
    group=actor.body.vertex_groups.new(name="Robe • elbow drape")
    group.add(np.flatnonzero(mask).tolist(),1.,'REPLACE')
    soften=actor.body.modifiers.new("Left sleeve • folds",'SMOOTH')
    soften.vertex_group=group.name
    soften.factor=.634
    soften.iterations=5
    # 向かって左の手首。曲げた先の鋭い皺だけをなじませ、シャツの接触を変えない。
    cuff=actor.initial['RightHand']
    local=v-np.asarray(cuff,'f')
    mask=(np.linalg.norm(local,axis=1)<.135)&(v[:,0]<-.172)
    group=actor.body.vertex_groups.new(name="Robe • moving wrist")
    group.add(np.flatnonzero(mask).tolist(),1.,'REPLACE')
    soften=actor.body.modifiers.new("Right sleeve • folds",'SMOOTH')
    soften.vertex_group=group.name
    soften.factor=.676
    soften.iterations=7


def _keys(o,side):
    # 変形量は、当て布が手首で曲がる回転行列の9係数で十分。
    mesh=o.data
    v=_coordinates(mesh)
    x,y,z=v.T
    a=np.arctan2(y,x)
    upper=_ease(-.029,.002,z)
    turnback=_ease(-.009,-.034,z)
    factor=1.055-.11*upper+.482*turnback+.033*np.sin(4.*a+28.*z)+.019*np.cos(7.*a-42.*z)
    if side=='L':
        # 仮合わせで前腕が掌に対して立つ。親指の下にゆとりをとる。
        factor*=1.154-.039*upper
    x*=factor
    y*=factor
    # 指寄りの折り返しは厚い母指球よりも手首側へ引いておく。
    z+=upper*.0118+turnback*.0177+.00174*np.sin(3.*a-.371)+.00123*np.sin(6.*a+.72)
    mesh.vertices.foreach_set('co',v.ravel())
    seam,_,_=s.pigment("Inset • topstitch",(.115,.068,.039),rough=.83)
    mesh.materials.append(seam)
    for face in mesh.polygons:
        if face.index//128 in (5,9) and face.index%4:
            face.material_index=1
    mesh.update()
    return bend_keys(o,v,v,(.491+.177*_ease(.022,-.017,z)))


def bend_keys(o,v,d,w):
    if not o.data.shape_keys:
        o.shape_key_add(name="Rest")
    keys={}
    for i in range(3):
        for j in range(3):
            p=v.copy()
            p[:,i]+=d[:,j]*w
            key=o.shape_key_add(name=f"Bend {i}{j}",from_mix=False)
            key.slider_min=-2.
            key.slider_max=2.
            key.data.foreach_set('co',p.ravel())
            keys[i,j]=key
    return keys


def activate(keys,g,rotation):
    a=rotation.to_matrix()
    for (i,j),key in keys.items():
        key.value=a[i][j]-float(i==j)
        s.key(key,g,'value')


class Wrist:
    """手首の裏側もシャツに合わせ、カフの上から皮膚の端がのぞくのを防ぐ。"""
    def __init__(self,skin,pivot,axis,*,lens=False,grip=False):
        self.axis=Vector(axis).normalized()
        v=_coordinates(skin.data)
        d=v-np.asarray(pivot,dtype='f')
        axial=d@np.asarray(self.axis,dtype='f')
        weight=_ease(-.038,.023,axial)
        # 袖の中へ入る側をほんの少し圧迫。つまむ指と爪には影響しない。
        radial=d-axial[:,None]*np.asarray(self.axis,dtype='f')
        r=np.maximum(.0001,np.linalg.norm(radial,axis=1))
        squeeze=_ease(-.057,-.003,axial)
        if lens or grip:
            # 対物や接眼筒を挟む親指は斜めに折れ、爪の付け根と手根が
            # 腕軸上で重なる。袖の圧と曲げを手根からの実距離でも切る。
            palm=_ease(.092,.054,np.linalg.norm(d,axis=1))
            if grip:
                # 指側だけに距離の減衰を掛ける。袖の内側で手根から離れるほど
                # 回転が弱くなると、屈曲時に前腕の皮膚が逆に折れ返る。
                palm+=(1.-palm)*_ease(.0,.025,axial)
            squeeze*=palm
            weight*=palm
        d-=radial*(.077*weight + squeeze*np.maximum(.0,.947-.027/r))[:,None]
        # 指節を開閉する相対キーが既にあれば、手根だけの変位を全キーで共通にする。
        changed=d+np.asarray(pivot,dtype='f')
        if skin.data.shape_keys:
            shift=changed-v
            for key in skin.data.shape_keys.key_blocks:
                p=np.empty_like(v)
                key.data.foreach_get('co',p.ravel())
                key.data.foreach_set('co',(p+shift).ravel())
        v[:]=changed
        skin.data.vertices.foreach_set('co',v.ravel())
        skin.data.update()
        self.keys=bend_keys(skin,v,d,weight)
        self.release=[]
        self.curve=[]
        if lens:
            # 皿から持ち上げた対物を下受けへ収めてから、二つの末節を別々に緩める。
            for ob in (skin,*[o for o in skin.parent.children if o.type=='MESH' and o!=skin]):
                if ob!=skin and ' • nail' not in ob.name:
                    continue
                if not ob.data.shape_keys:
                    ob.shape_key_add(name="Rest")
                p=_coordinates(ob.data)
                x,y,z=p.T
                # 検品中だけ中指をMCP関節から起こす。各指が密着していても
                # 隣の指や爪を引かず、硝子の縁をつまむ示指の先はその場に残す。
                from bench.support import BASE,weights
                if ob==skin:
                    influence=weights(p*1000.).sum(axis=1)
                else:
                    influence=float(ob.name.startswith("middle • nail"))
                knuckle,_,rise=BASE[-1]*.001
                angle=.114*influence
                dx,dz=x-knuckle,z-rise
                open_=p.copy()
                open_[:,0]=knuckle+dx*np.cos(angle)+dz*np.sin(angle)
                open_[:,2]=rise+dz*np.cos(angle)-dx*np.sin(angle)
                key=ob.shape_key_add(name="Check • middle finger",from_mix=False)
                key.data.foreach_set('co',open_.ravel())
                self.curve.append(key)
                for mark,side,size in [('Forefinger',1.,.0046),('Thumb',-1.,.0051)]:
                    coef=_ease(.065,.003,x)*_ease(.019,.039,z*side)*_ease(.024,.011,y)
                    key=ob.shape_key_add(name="Loosen "+mark,from_mix=False)
                    loc=p.copy()
                    loc[:,2]+=size*coef*side
                    loc[:,0]+=.00081*coef
                    key.data.foreach_set('co',loc.ravel())
                    self.release.append((key,side))

    def pose(self,g,direction):
        tilt=self.axis.rotation_difference(direction)
        activate(self.keys,g,Quaternion().slerp(tilt,.91))
        from clock9 import ease
        for key in self.curve:
            key.value=ease(1778.,1806.,g)-ease(1851.,1882.,g)
            s.key(key,g,'value')
        for key,side in self.release:
            key.value=ease(1985.+(.97 if side>0. else .0),1990.+side,g)
            s.key(key,g,'value')


class Cotton(Sleeves):
    def __init__(self,actor):
        super().__init__(actor)
        self.folds={}
        self.wrists={}
        for side,root in self.cuffs.items():
            for piece in list(root.children):
                if piece.name.startswith("Sleeve • pleated"):
                    self.folds[side]=_keys(piece,side)
                else:
                    bpy.data.objects.remove(piece,do_unlink=True)

    def trace(self):
        """袖口の折り返し4段を16方位で採寸。原画と接触検査の双方で呼ぶ。"""
        from bench.contacts import vertices
        trace={}
        for side,root in self.cuffs.items():
            obj,=[o for o in root.children if o.name.startswith('Sleeve • pleated')]
            mesh=vertices(obj).reshape(27,128,3)
            world=np.asarray(obj.matrix_world)
            sample=mesh[[4,7,14,22],:,:][:,::8].reshape(-1,3)
            position=sample@world[:3,:3].T+world[:3,3]
            trace[side]=np.round(1000.*position,4).tolist()
        return trace

    def fit(self,left,right):
        from bench.action import LEFT_WRIST,RIGHT_WRIST
        self.wrists['L']=Wrist(left,LEFT_WRIST,(.038,.014,-.092),lens=True)
        self.wrists['R']=Wrist(right,RIGHT_WRIST,(-.059,.082,.023))

    def pose(self,g):
        from bench.action import holding,knuckles,polishing
        super().pose(g)
        rotations={'L':holding(g)[1].to_quaternion()@knuckles(g)[1],'R':polishing(g)[1]}
        palms={'L':rotations['L']@Vector((-.038,-.014,.092)),
               'R':rotations['R']@Vector((.059,-.082,-.023))}
        for side,root in self.cuffs.items():
            point=root.rotation_quaternion.inverted()@palms[side].normalized()
            bend=Vector((.0,.0,-1.)).rotation_difference(point)
            rotate=Quaternion().slerp(bend,min(.957,1.46/max(.001,bend.angle)))
            activate(self.folds[side],g,rotate)
            if side in self.wrists:
                axis=root.rotation_quaternion@Vector((.0,.0,1.))
                self.wrists[side].pose(g,rotations[side].inverted()@axis)
