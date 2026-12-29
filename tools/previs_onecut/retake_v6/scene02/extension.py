"""I04　肩を沈めて肘を先に通し、柄の離手時に右腕を伸ばす。whip.install の直後。"""
import math
import numpy as np
from mathutils import Quaternion,Vector
from runners import actors,R,D,U
from throw import world
from timing import source
from transition import interpolate
from whip import replace,tangents

# extension_fit による試算。F688からの時間と角度・角速度、手首は離手点からのmmとmm/コマ。
CLAVICLE=[
    (-2.5, 0.0, 0.0),
    (-1.4, -2.4772853, 13.0732724),
    (-0.85, 9.0751634, 20.4154228),
    (-0.5, 13.8846241, 6.1898918),
    (-0.25, 14.3721105, -0.5094161),
    (-0.105, 13.703792, -12.4147557),
    (0.015, 11.3720873, -23.9362263),
    (0.16, 7.9872281, -19.7489878),
    (0.4, 4.874392, -10.3322552),
    (0.77, 1.0158289, -8.3039393),
    (1.32, -0.8615608, -0.0919752),
    (2.25, 0.0, -0.0),
]
YAW=[
    (-2.5, 0.0, 0.0),
    (-1.4, -0.0914681, 0.0311745),
    (-0.85, 0.9255072, 5.328885),
    (-0.5, 3.6531265, 9.4497655),
    (-0.25, 6.0888453, 9.7227927),
    (-0.105, 7.3635256, 7.1204103),
    (0.015, 7.9622225, 2.720327),
    (0.16, 7.8067018, -5.7506405),
    (0.4, 5.2230437, -11.5862518),
    (0.77, 2.6112771, -3.20338),
    (1.32, 2.0967186, -1.1321136),
    (2.25, 0.0, 0.0),
]
POLE=[
    (-2.375, 71.9148657, -53.3030865),
    (-1.65, 57.7830923, -30.3833713),
    (-1.27, 38.3107703, -63.8234397),
    (-0.9, 15.9935408, -49.1154318),
    (-0.5, -0.947186, -49.2529187),
    (-0.2, -14.7470134, -24.0680727),
    (0.0, -13.184273, 44.5044442),
    (0.24, 7.550472, 120.3757724),
    (0.52, 42.8625734, 107.1754438),
    (0.93, 70.5379729, 52.0202011),
    (1.5, 97.2226263, 24.2920537),
    (2.25, 97.1811816, 3.6727921),
]
WRIST=[
    (0.0, 0.0, 0.0, 0.0, 10.7214514, 579.6656591, 183.7158203),
    (0.18, -1.1087822, 98.958128, 14.8723889, -23.6225409, 511.4460156, -0.3517444),
    (0.42, -11.1887109, 210.9770929, -1.8943121, -54.6954572, 439.670954, -122.3991844),
    (0.75, -30.6866412, 349.5478036, -56.8407037, -58.2182703, 393.384389, -205.8105499),
    (1.18, -53.7106207, 496.3444391, -156.5778345, -52.1729143, 280.7768885, -239.2548563),
    (1.75, -82.7019925, 615.8635193, -263.8320923, -45.6797346, 159.2566, -101.2573242),
]


def install(sc):
    muted=[o for o in sc.objects if o.type in ('MESH','CURVE','VOLUME') and not o.hide_viewport]
    for o in muted:o.hide_viewport=True
    try:
        info=solve(sc)
        import grip
        body=list(grip.actors(sc))[1][2]
        info['sleeve']=settle(body)
        return info
    finally:
        for o in muted:o.hide_viewport=False


def solve(sc):
    arm,staff,arms=actors(sc)[2]
    _,_,(upper,fore,hand)=arms['R']
    collar=arm.pose.bones['R_Clavicle']
    sc.frame_set(720)
    a,b,c=[world(arm,'R_'+name)for name in ('Upperarm','Forearm','Hand')]
    l1,l2=(b-a).length,(c-b).length
    origin=hand.location.copy()
    channels=[(collar,'rotation_quaternion'),(upper,'rotation_quaternion'),
              (fore,'rotation_quaternion'),(hand,'location')]
    tracks=[[]for _ in channels]
    shaft=Vector((0,1,0))
    def guide(obj,direction):
        q=obj.rotation_quaternion.normalized()
        return (q@shaft).rotation_difference(direction)@q
    def displaced(t):
        return origin+sum((axis*(.001*interpolate(t,[(v[0],v[j],v[j+3])for v in WRIST]))
                           for j,axis in enumerate((R,D,U),1)),Vector((0,0,0)))
    margins=[]
    for k in range(-96,97):
        time=720+k/32
        t=k/32
        for _ in range(3):t+=time-source(688+t)
        sc.frame_set(int(time),subframe=time%1)
        # 生成済みの前腕と上腕はワールド空間の回転、鎖骨だけは親に対する回転。
        root=world(arm,'R_Clavicle')
        s,e,w=[world(arm,'R_'+name)for name in ('Upperarm','Forearm','Hand')]
        q=(arm.matrix_world@collar.matrix).to_quaternion()
        turn=Quaternion(U,math.radians(interpolate(t,YAW)))@Quaternion(D,math.radians(interpolate(t,CLAVICLE)))
        local=collar.rotation_quaternion.normalized()@q.inverted()@turn@q
        shoulder=root+turn@(s-root)
        # 柄と手の姿勢は原板を共用する。離手後の手首は初速を引き継いでわずかに外へ。
        wrist=displaced(t) if 0<t<WRIST[-1][0] else hand.location.copy()
        d=wrist-shoulder
        length=d.length
        margins.append(l1+l2-length)
        n=d.normalized()
        u=n.cross(R).normalized()
        v=u.cross(n).normalized()
        if POLE[0][0]<=t<=POLE[-1][0]:
            angle=math.radians(interpolate(t,POLE))
        else:
            angle=math.atan2((e-s).dot(v),(e-s).dot(u))
        x=(l1*l1-l2*l2+length*length)/(2*length)
        elbow=n*x+(u*math.cos(angle)+v*math.sin(angle))*math.sqrt(l1*l1-x*x)
        for i,value in enumerate((local,guide(upper,elbow),guide(fore,d-elbow),wrist)):
            # 手はwhipの既存範囲を維持し、接触中の位置を変えない。
            if i==3 and k< -48:continue
            tracks[i].append((time,value))
    for (obj,name),keys in zip(channels,tracks):
        replace(obj,name,keys)
        tangents(obj,name,keys)
    return dict(start=717,end=723,margin_mm=min(margins)*1000,
                clavicle=CLAVICLE,yaw=YAW,pole=POLE,wrist=WRIST)


def settle(body):
    """肩を送る動きで畳まれる右上腕のUV境界と背中側の毛皮。"""
    from footing import get_xyz
    mesh=body.data
    xyz=get_xyz(mesh.vertices)*1000
    # 同じUV境界に属する2点を、隣の頂点へ約0.1mm移動する。
    seam=np.flatnonzero(np.linalg.norm(xyz-[-12.3624,-182.1898,720.5199],axis=1)<.03)
    target=np.flatnonzero(np.linalg.norm(xyz-[-12.3176,-183.1664,719.5433],axis=1)<.03)
    assert len(seam)==2 and len(target)==1
    delta=Vector(.075*(xyz[target[0]]-xyz[seam[0]])*.001)
    for j in seam.tolist():
        if mesh.shape_keys:
            for key in mesh.shape_keys.key_blocks:key.data[j].co+=delta
        mesh.vertices[j].co+=delta
    # 毛皮の細い折り返しに量子化されたウェイトの段差がある。
    # 同じ元位置の複数のUVには必ず同じ値を戻す。形状そのものは変更しない。
    x,y,z=xyz.T
    mask=(x< -51)&(x> -100)&(y< -110)&(y> -200)&(z>628)&(z<750)
    ids=np.flatnonzero(mask)
    centers=np.array([[-70,-143,703],[-67,-137,725],[-80,-171,650],[-84,-159,653],[-70,-152,692]])
    gap=np.linalg.norm(xyz[ids,None]-centers[None],axis=2).min(1)
    active=ids[gap<8.]
    weights=np.zeros((len(ids),len(body.vertex_groups)))
    for i,j in enumerate(ids):
        for g in mesh.vertices[int(j)].groups:weights[i,g.group]=g.weight
    values=weights[gap<8.]
    distance=np.linalg.norm(xyz[active,None]-xyz[ids],axis=2)
    blur=np.exp(-.5*(distance/1.9)**2)
    blur/=blur.sum(axis=1,keepdims=True)
    change=(blur@weights)-values
    fade=np.clip((8-gap[gap<8.])/4,0.,1.)
    factor=fade*fade*(3-2*fade)*np.minimum(1.,.012/np.maximum(abs(change).max(axis=1),1e-12))
    final=values+change*factor[:,None]
    for i,j in zip(*np.where(abs(final-values)>1e-7)):
        body.vertex_groups[int(j)].add([int(active[i])],float(final[i,j]),'REPLACE')
    mesh.update()
    return dict(seam=seam.tolist(),shift_mm=delta.length*1000,pelt=len(active),max_weight=float(np.max(abs(final-values))))
