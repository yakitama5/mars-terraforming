"""机の近接用の袖。上腕側を縮め、シャツの袖口だけ手根の曲げに沿わせる。"""
import bpy
import numpy as np
from mathutils import Quaternion,Vector

import stage as s
from bench.action import holding,knuckles,polishing,LEFT_WRIST,RIGHT_WRIST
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
        pick=(along>-.172)&(along<.042)&(r2<.128**2)
        w=_ease(-.172,-.004,along[pick])
        edge=radial[pick]
        a=np.arctan2(edge@np.asarray(axis.cross(tangent)),edge@np.asarray(tangent))
        t=w*(-.236+.046*np.sin(4.*a+phase)+.023*np.cos(7.*a-.91))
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
    soften.iterations=8


def _keys(o):
    # 変形量は、当て布が手首で曲がる回転行列の9係数で十分。
    mesh=o.data
    v=_coordinates(mesh)
    x,y,z=v.T
    a=np.arctan2(y,x)
    upper=_ease(-.029,.002,z)
    turnback=_ease(-.009,-.034,z)
    factor=1.-.168*upper-.051*turnback+.049*np.sin(4.*a+28.*z)+.026*np.cos(7.*a-42.*z)
    x*=factor
    y*=factor
    # 指寄りの折り返しは厚い母指球よりも手首側へ引いておく。
    z+=upper*.0091+turnback*.0061+.00174*np.sin(3.*a-.371)+.00123*np.sin(6.*a+.72)
    mesh.vertices.foreach_set('co',v.ravel())
    seam,_,_=s.pigment("Inset • topstitch",(.115,.068,.039),rough=.83)
    mesh.materials.append(seam)
    for face in mesh.polygons:
        if face.index//128 in (5,9) and face.index%4:
            face.material_index=1
    mesh.update()
    return _bend_keys(o,v,v,_ease(.015,-.037,z))


def _bend_keys(o,v,d,w):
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


def _activate(keys,g,rotation):
    a=rotation.to_matrix()
    for (i,j),key in keys.items():
        key.value=a[i][j]-float(i==j)
        s.key(key,g,'value')


class Wrist:
    """手首の裏側もシャツに合わせ、カフの上から皮膚の端がのぞくのを防ぐ。"""
    def __init__(self,skin,pivot,axis):
        self.axis=Vector(axis).normalized()
        v=_coordinates(skin.data)
        d=v-np.asarray(pivot,dtype='f')
        axial=d@np.asarray(self.axis,dtype='f')
        weight=_ease(-.023,.026,axial)
        # 袖の中へ入る側をほんの少し圧迫。つまむ指と爪には影響しない。
        radial=d-axial[:,None]*np.asarray(self.axis,dtype='f')
        d-=radial*(.129*weight)[:,None]
        v[:]=d+np.asarray(pivot,dtype='f')
        skin.data.vertices.foreach_set('co',v.ravel())
        skin.data.update()
        self.keys=_bend_keys(skin,v,d,weight)

    def pose(self,g,direction):
        tilt=self.axis.rotation_difference(direction)
        _activate(self.keys,g,Quaternion().slerp(tilt,.91))


class Cotton(Sleeves):
    def __init__(self,actor):
        super().__init__(actor)
        self.folds={}
        self.wrists={}
        for side,root in self.cuffs.items():
            for piece in list(root.children):
                if piece.name.startswith("Sleeve • pleated"):
                    self.folds[side]=_keys(piece)
                else:
                    bpy.data.objects.remove(piece,do_unlink=True)

    def fit(self,left,right):
        self.wrists['L']=Wrist(left,LEFT_WRIST,(.016,.028,-.022))
        self.wrists['R']=Wrist(right,RIGHT_WRIST,(-.022,.034,.014))

    def pose(self,g):
        super().pose(g)
        rotations={'L':holding(g)[1].to_quaternion()@knuckles(g)[1],'R':polishing(g)[1]}
        palms={'L':rotations['L']@Vector((-.021,-.018,.031)),
               'R':rotations['R']@Vector((.022,-.034,-.014))}
        for side,root in self.cuffs.items():
            point=root.rotation_quaternion.inverted()@palms[side].normalized()
            bend=Vector((.0,.0,-1.)).rotation_difference(point)
            rotate=Quaternion().slerp(bend,min(.77,.86/max(.001,bend.angle)))
            _activate(self.folds[side],g,rotate)
            if side in self.wrists:
                axis=root.rotation_quaternion@Vector((.0,.0,1.))
                self.wrists[side].pose(g,rotations[side].inverted()@axis)
