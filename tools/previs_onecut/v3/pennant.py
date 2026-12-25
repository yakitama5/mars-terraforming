"""月面の国際探査旗。元の布と刺突部を同一メッシュで保持し、左手を竿で駆動する。"""
from pathlib import Path
from math import sin,cos,exp,pi,sqrt
import bpy
import numpy as np
from mathutils import Matrix,Vector
from flight import key,curve
from camera_path import linear
from retime import curves
from eva import POST,HEAD,raw,surface
import v2_asset_loader as loader

RADIUS=.015865
IMPACT=105


def load(sc,scale):
    parent=sc.objects[POST]
    bpy.data.batch_remove([sc.objects[name] for name in ('S06 flag shaft','S06 ferrule','tripo_node_01a28cb8')])
    fps,base=sc.render.fps,sc.render.fps_base
    origin=loader.load_v2_asset('p2_08',target_size_m=2.4,ground=True,center_xy=True)
    # BlenderのFBX読込は静止メッシュでもファイルのフレームレートを書き戻す。
    sc.render.fps,sc.render.fps_base=fps,base
    bpy.context.view_layer.update()
    flag,=[o for o in origin.children_recursive if o.type=='MESH']
    me=flag.data
    before=len(me.vertices)
    tr=Matrix.Translation((.582,0,0))@Matrix.Rotation(-pi/2,4,'Z')@flag.matrix_world
    me.transform(tr)
    flag.parent=parent
    flag.matrix_basis=Matrix.Identity(4)
    flag.matrix_parent_inverse=Matrix.Identity(4)
    bpy.data.batch_remove([*origin.children_recursive,origin])
    points=raw(me).astype(float)
    u,v,h=points.T
    r=np.hypot(u,v)
    h-=np.min(h)
    # 前版の継ぎ手の切断を取りやめ、原本の刃とスリーブを握り径に合わせる。
    from spray import value_noise as ease
    shaft=1.-ease((h-1.425)/.082)
    grip=ease((h-.29)/.04)
    point=.675+.325*ease((h-.161)/.173)
    norm=(1.-grip)*RADIUS/.03356*point+grip*RADIUS/np.maximum(.0001,r)
    u*=1.+shaft*(norm-1.)
    v*=1.+shaft*(norm-1.)
    h+=.107*ease((h-1.28)/.164)*(1.-ease((h-1.56)/.818))
    me.vertices.foreach_set('co',points.astype('f').ravel())
    me.update()
    if before!=len(me.vertices) or before!=19931 or min(h)<-.00001:
        raise ValueError('旗の元データが変化')
    surface(me.materials[0],scale,True)
    # 横棒と竿から離れた布だけに二つの振動モード。空気の力は加えない。
    flag.shape_key_add(name='Rest in vacuum')
    loose=ease((u-.05)/.9)*ease((2.301-h)/.45)*ease((h-1.58)/.07)
    loose+=ease((u-.085)/.893)*ease((2.238-h)/.473)*(1.-ease((h-1.57)/.119))
    for i in range(2):
        k=flag.shape_key_add(name='Damped mode '+str(i))
        k.slider_min=-1.
        delta=np.zeros_like(points)
        wave=np.sin((.6+i)*pi*u+.76*h+1.07*i)
        delta[:,1]=loose*(.029-.011*i)*wave
        delta[:,2]=loose*.009*wave
        k.data.foreach_set('co',(points+delta).astype('f').ravel())
        for n in range(83,202):
            t=(n-101-i*3)/30.
            k.value=0. if t<0 else exp(-1.75*t)*sin((10.2+i*5.4)*t)*(1.-curve(n,179,21))
            k.keyframe_insert('value',frame=n)
    linear(me.shape_keys)
    paths=[Path(loader.resolve_asset('p2_08')[1]),Path(loader.__file__)]
    return flag,paths


def depth(n):
    # 一気に押し込み、着地した瞬間も速度ゼロにしない。
    t=n-IMPACT
    z0=.4*curve(0.,-9.468,20.)
    d=.4*curve(t,-9.468,20.)
    if d<z0:
        return .18*(1.-d/z0)
    return -.22*(d-z0)/(.4-z0)+.0032*curve(t,10.7,2.45)*(1.-curve(t,13.15,5.))


def crew(sc):
    arm=sc.objects['Armature']
    post=sc.objects[POST]
    helmet=sc.objects[HEAD]
    bones=[arm.pose.bones['mixamorig:Left'+name] for name in ('Arm','ForeArm','Hand')]
    u,l,h=bones
    sc.frame_set(84)
    A=arm.matrix_world.copy()
    bind=lambda b:A@b.bone.matrix_local
    U,L,H=map(bind,bones)
    P,Q,R=(m.translation for m in (U,L,H))
    a,c=(P-Q).length,(Q-R).length
    wrist=A@h.matrix
    post.animation_data_clear()
    # 既存の体幹・頭のキーを保持。竿を中心に肩、肘、手首の順で逆運動学を解く。
    for ob in (arm,helmet):
        for fc in list(curves(ob.animation_data.action)):
            if any(b.name in fc.data_path for b in bones):
                fc.keyframe_points.clear()
                continue
            for p in fc.keyframe_points:
                p.co.x*=1.25
                p.interpolation='LINEAR'
            fc.update()
    ref=u.parent
    previous={}
    times=sorted(set(range(0,244))|{i/4 for i in range(350,548)})
    for t in times:
        sc.frame_set(int(t),subframe=t%1.)
        phase=max(0.,t-IMPACT-4.)
        q=.016*sin(.387*phase)*exp(-phase*.096)*(1.-curve(t,141,28))
        key(post,t,location=(0,0,depth(t)),rotation_euler=(0.,0.,q))
        d=(A@ref.matrix).to_quaternion()@bind(ref).to_quaternion().inverted()
        shoulder=A@u.head
        target=wrist.translation+Vector((0.,0.,depth(t)))
        b=target-shoulder
        length=b.length
        axis=Vector((.12,.62,-1.))
        n=b.normalized()
        el=(axis-n*axis.dot(n)).normalized()
        distance=(a*a-c*c+length**2)/(2*length)
        if length>=a+c or length<=abs(a-c):
            raise ValueError(('手首の可動範囲外',t,length))
        elbow=shoulder+n*distance+el*sqrt(a*a-distance**2)
        upper=(Q-P).rotation_difference(elbow-shoulder)
        fore=(R-Q).rotation_difference(target-elbow)
        hand=wrist.to_quaternion()@H.to_quaternion().inverted()
        for bone,mat,parent,rotation in ((u,U,d,upper),(l,L,upper,fore),(h,H,fore,hand)):
            rest=mat.to_quaternion()
            local=rest.inverted()@parent.inverted()@rotation@rest
            if bone.name in previous and previous[bone.name].dot(local)<0:
                local.negate()
            previous[bone.name]=local
            bone.rotation_quaternion=local
            bone.keyframe_insert('rotation_quaternion',frame=t)
    linear(arm)
    linear(post)
    sc.frame_set(IMPACT)
    return wrist.translation
