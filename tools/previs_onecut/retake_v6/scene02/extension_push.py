"""I04　左足に踏み込む位置を変え、肩から手首までの送りを早める。whip.install の直後。"""
import math
import numpy as np
from mathutils import Quaternion,Vector
from runners import actors,R,D,U
from throw import world
from timing import source
from transition import interpolate
from whip import replace,tangents

from extension import settle

# 離手の世界座標と全ての飛翔キーを固定。走者の軌道に対して右手と柄を一緒に前へ運ぶ。
# 離手に合わせて鎖骨を先に送り、肘は一度だけ伸ばす。PUSH は原板時刻、他は上映時刻。
# 各行は離手時刻との差、値、接線。PUSH と WRIST は右・前・上の順で mm と mm/コマ。
CLAVICLE=[
    (-2.5, 0.0, 0.0),
    (-1.4, 6.8371244, 26.3788424),
    (-0.85, 25.5659133, 32.3438544),
    (-0.6, 30.3295538, 4.0912978),
    (-0.37, 27.8774769, -24.8599505),
    (-0.2, 21.9728955, -44.3931656),
    (-0.1, 16.9644398, -55.9098183),
    (0.0, 10.8272221, -66.3377611),
    (0.12, 2.5608671, -68.6207797),
    (0.28, -7.1747452, -49.4072458),
    (0.52, -13.8008602, -6.6731362),
    (0.82, -10.868616, 17.5775658),
    (1.3, -3.6976085, 11.0083795),
    (2.25, -0.0, -0.0),
]
YAW=[
    (-2.5, 0.0, 0.0),
    (-1.4, 13.3758394, -0.2486058),
    (-0.85, 14.2547359, 23.7795789),
    (-0.6, 23.7833351, 42.8303909),
    (-0.37, 31.6482193, 21.4352682),
    (-0.2, 33.0803077, -5.1185259),
    (-0.1, 31.7072915, -22.6746507),
    (0.0, 28.7564561, -33.8984188),
    (0.12, 24.6327233, -32.960773),
    (0.28, 19.7584259, -29.8360051),
    (0.52, 12.2926224, -31.7909716),
    (0.82, 3.7111265, -22.1137615),
    (1.3, -1.2154982, -2.2382242),
    (2.25, -0.0, -0.0),
]
POLE=[
    (-2.375, 71.9148657, -53.3030865),
    (-1.65, 48.7663952, -26.4337856),
    (-1.27, 40.488574, -7.0410619),
    (-0.9, 42.3253817, 4.7934098),
    (-0.6, 47.8997344, 23.4329674),
    (-0.36, 54.0584592, 33.3854715),
    (-0.19, 61.1207681, 48.4939777),
    (-0.08, 68.0631518, 88.6327881),
    (0.0, 76.9005609, 127.6486716),
    (0.08, 87.6369775, 134.7909861),
    (0.19, 101.5450411, 117.1331963),
    (0.35, 115.5653623, 43.5287371),
    (0.57, 114.2279742, -24.5953512),
    (0.83, 109.5244102, -19.9427256),
    (1.1, 103.8825365, -12.2004738),
    (1.45, 102.6287076, -10.1251734),
    (1.85, 95.4746263, -8.601016),
    (2.25, 97.1811816, 3.6727921),
]
PUSH=[
    (-2.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    (-1.9, -12.2694859, 11.8635593, 2.2812886, -29.6733089, 44.1807953, -1.1839159),
    (-1.3, -27.9803719, 52.1436677, -4.5381262, -21.2086237, 83.9951571, -17.9549675),
    (-0.85, -32.5210588, 90.4580692, -16.3007915, 7.2980967, 79.3611034, -40.2602507),
    (-0.5, -43.2484323, 117.8406445, -27.9803225, -124.9464105, 85.8726761, -3.9893311),
    (-0.25, -80.7868325, 136.9640962, -19.3043289, -92.963833, 46.0227344, 75.0396184),
    (-0.1, -88.1668874, 138.6931398, -6.8084464, -45.4254664, -26.5266307, 74.6516242),
    (0.0, -92.0, 136.0, -2.4, 0.0, 0.0, -0.0),
]
WRIST=[
    (0.0, -92.0, 136.0, -2.4, 10.7214514, 579.6656591, 183.7158203),
    (0.0625, -91.8191562, 170.3034315, 6.353576, 4.4487863, 521.9899169, 106.2309182),
    (0.125, -91.4158164, 201.4499127, 11.4970647, -0.4757816, 473.970484, 58.4196134),
    (0.219, -93.5426517, 243.1885794, 13.5986894, -43.0680749, 421.894862, -13.9448621),
    (0.34, -101.2196824, 290.7428997, 7.5170371, -80.0881436, 353.6825075, -75.8553418),
    (0.5, -113.5032996, 339.5663945, -8.8909969, -53.0773934, 273.8908621, -136.2761141),
    (0.72, -111.9819858, 394.783646, -47.3734345, 66.2969973, 224.3982032, -196.1675044),
    (0.95, -89.5096027, 442.2901218, -93.1640907, 99.081205, 202.5046779, -200.9087817),
    (1.23, -71.5250091, 501.431256, -149.5442314, 29.4184355, 216.7665013, -201.3841588),
    (1.5, -73.5230329, 559.603235, -201.5880401, -47.505065, 210.5247441, -175.8779239),
    (1.78, -90.8084115, 614.2867489, -245.0406, -45.1918351, 173.7009077, -139.8623669),
    (2.0, -93.023823, 648.823273, -274.1609505, 22.9999959, 145.5258259, -125.1970499),
    (2.25, -84.8612575, 681.9079718, -299.7861694, 16.7027118, 113.0102366, -64.8803711),
]



def ease_shoulder(body):
    # 上腕内側の小さな折り込み。UV境界の両側に同じ補正を施す。
    from footing import get_xyz
    mesh=body.data
    pos=get_xyz(mesh.vertices)*1000
    dist=np.linalg.norm(pos-[-.2633,-167.2937,710.0836],axis=1)
    collar=body.vertex_groups['R_Clavicle']
    upper=body.vertex_groups['R_Upperarm']
    shifted=[]
    for i in np.flatnonzero(dist<6.):
        vertex=mesh.vertices[int(i)]
        weights={g.group:g.weight for g in vertex.groups}
        if not (collar.index in weights and upper.index in weights):continue
        # 鎖骨から上腕へ少量を移す。総和と前腕等の他の荷重は変えない。
        transfer=.18*weights[collar.index]*(1.-float(dist[i]/6.)**2)**2
        collar.add([int(i)],weights[collar.index]-transfer,'REPLACE')
        upper.add([int(i)],weights[upper.index]+transfer,'REPLACE')
        shifted.append(transfer)
    mesh.update()
    return dict(vertices=len(shifted),max_transfer=max(shifted))

# 離手後の手の回転を一部早め、F689前後へ分散。右方向を軸とする角度と接線。
TURN=[
    (0.34375, 0.0, 0.0),
    (0.5, -2.4, -26.3252989),
    (0.625, -6.4, -38.0929238),
    (0.75, -11.3, -34.9030057),
    (0.875, -14.4, -14.2950534),
    (1.0, -14.7, 10.4832193),
    (1.125, -11.7, 37.1621764),
    (1.25, -6.0, 49.6680752),
    (1.375, 0.1, 47.3655228),
    (1.5, 5.4, 34.4698336),
    (1.625, 8.3, 11.5551426),
    (1.75, 8.4, -8.6904041),
    (1.875, 6.6, -17.5935261),
    (2.0, 4.2, -21.7354913),
    (2.25, 0.0, 0.0),
]


def install(sc):
    muted=[o for o in sc.objects if o.type in ('MESH','CURVE','VOLUME') and not o.hide_viewport]
    for o in muted:o.hide_viewport=True
    try:
        info=solve(sc)
        import grip
        body=list(grip.actors(sc))[1][2]
        info['sleeve']=settle(body)
        info['upper_arm']=ease_shoulder(body)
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
    def offset(t):
        return sum((axis*(.001*interpolate(t,[(v[0],v[j],v[j+3])for v in PUSH]))
                    for j,axis in enumerate((R,D,U),1)),Vector())
    def displaced(t):
        return origin+sum((axis*(.001*interpolate(t,[(v[0],v[j],v[j+3])for v in WRIST]))
                           for j,axis in enumerate((R,D,U),1)),Vector((0,0,0)))
    margins=[]
    turns=[]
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
        if t<=0:wrist+=offset(k/32)
        if t>=0:
            pitch=math.radians(interpolate(t,TURN))
            turns.append((time,Quaternion(R,pitch)@hand.rotation_quaternion.normalized()))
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
        if l1<=x:raise ValueError(f"腕の長さを超えた {time} {length}")
        elbow=n*x+(u*math.cos(angle)+v*math.sin(angle))*math.sqrt(l1*l1-x*x)
        for i,value in enumerate((local,guide(upper,elbow),guide(fore,d-elbow),wrist)):
            # 保持中の手は、全身移動と柄の補正をまとめて後段で加える。
            if i==3:value=wrist-offset(0)
            if i==3 and k< -48:continue
            tracks[i].append((time,value))
    # 離手で接触していた手首と柄の接線は共通のため、既存の左右ハンドルを維持。
    def handles():
        ad=hand.animation_data
        bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
        for i in range(3):
            fc=bag.fcurves.find('location',index=i)
            yield next(k for k in fc.keyframe_points if k.co.x==720)
    velocity=[(k.handle_left.copy(),k.handle_right.copy())for k in handles()]
    for (obj,name),keys in zip(channels,tracks):
        replace(obj,name,keys)
        tangents(obj,name,keys)
    for key,(a,b) in zip(handles(),velocity):
        key.handle_left=a
        key.handle_right=b
    rotation=hand.animation_data
    curves=rotation.action.layers[0].strips[0].channelbag(rotation.action_slot).fcurves
    for axis in range(4):
        fc=curves.find('rotation_quaternion',index=axis)
        for point in fc.keyframe_points:
            index=round((point.co.x-720)*32)
            if not 10<=index<=73:continue
            q=turns[index][1][axis]
            slope=16*(turns[index+1][1][axis]-turns[index-1][1][axis])
            x=point.co.x
            left,right=point.handle_left.x,point.handle_right.x
            point.co.y=q
            point.handle_left=(left,q+(left-x)*slope)
            point.handle_right=(right,q+(right-x)*slope)
        fc.update()
    step=offset(0)
    def ease(x):
        x=max(0.,min(1.,x))
        return x*x*(3.-2.*x)
    def stride(t):
        # 右足が地面を離れた後に軌道を寄せる。支持中はオフセットを一定とする。
        return .47*ease((t-690)/4)+.53*ease((t-700)/5)-ease((t-732)/5)
    def runner(t):
        a=math.floor(t)
        return -step*((a+1-t)*stride(a)+(t-a)*stride(a+1)) + .001*U*(ease((t-701)/3)-ease((t-711)/4))
    def move(obj):
        ac=obj.animation_data
        bag=ac.action.layers[0].strips[0].channelbag(ac.action_slot)
        for i in range(3):
            fc=bag.fcurves.find('location',index=i)
            for key in fc.keyframe_points:
                t=key.co.x
                if obj==hand and 718.5<=t<=723:continue
                if t<=690 or t>=739 or (obj==staff and t>=720):continue
                delta=runner(t)
                held=obj!=arm.parent and t<=720
                if held:delta+=offset(t-720)
                # 原板のベジェ接線に押しの接線を加算。離手点では押しの相対速度がゼロ。
                slope=(offset(t-720+.001)-offset(t-720-.001))[i]*500 if held and 717.5<t<720 else 0.
                if key.handle_left_type=='FREE':
                    left,right=key.handle_left.copy(),key.handle_right.copy()
                    left.y+=delta[i]+slope*(left.x-t)
                    right.y+=delta[i]+slope*(right.x-t)
                    key.co.y+=delta[i]
                    key.handle_left=left
                    key.handle_right=right
                else:key.co.y+=delta[i]
            fc.update()
            if obj!=arm.parent:
                # 旧1/8キーの間でも押しの曲線を上腕の球面解と1/32間隔で合わせる。
                knots=[]
                for j in range(717*32+17,718*32+16):
                    if j%4==0:continue
                    t=j/32
                    t0=math.floor(t*8)/8
                    v=offset(t-720)-offset(t0-720).lerp(offset(t0+.125-720),(t-t0)*8)
                    knots.append((t,fc.evaluate(t)+v[i]))
                for t,value in knots:
                    pt=fc.keyframe_points.insert(t,value,options={'FAST'})
                    pt.interpolation='LINEAR'
                fc.update()
    for obj in (arm.parent,staff,hand):move(obj)
    return dict(push=PUSH,start=717,end=723,margin_mm=min(margins)*1000,
                clavicle=CLAVICLE,yaw=YAW,pole=POLE,wrist=WRIST,turn=TURN)
