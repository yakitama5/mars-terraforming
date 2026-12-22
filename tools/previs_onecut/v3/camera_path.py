"""引き渡された光学値とカメラを使い、露光時刻でも速度を連続にする。"""
import bpy
from mathutils import Vector,Matrix,Quaternion
from flight import key,curve
from retime import curves
import handoff


def mix(a,b,t):
    return a+(b-a)*t


def linear(owner):
    if owner.animation_data and owner.animation_data.action:
        for fc in curves(owner.animation_data.action):
            for p in fc.keyframe_points:
                p.interpolation='LINEAR'


def inherit(base,n):
    r=handoff.predict(base,n)
    return (Vector(r['position_m']),Matrix(r['camera_world']).to_quaternion(),
            r['lens_mm'],r['focus_m'],r['fstop'],r['exposure_ev'])


def align(base,n,duration,target):
    if n<=3:
        return inherit(base,n)
    if n>=duration+3:
        return target
    t=curve(n,3,duration)
    p,q,*optics=inherit(base,n)
    a,b,*rest=target
    return (p.lerp(a,t),q.slerp(b,t),*(mix(x,y,t) for x,y in zip(optics,rest,strict=True)))


def film(sc,offset,end,base,path,far=350000.):
    cam=sc.camera
    cam.parent=None
    cam.constraints.clear()
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    cam.rotation_mode='QUATERNION'
    cam.scale=(1.,1.,1.)
    cam.delta_location=(0.,0.,0.)
    cam.delta_rotation_quaternion=(1.,0.,0.,0.)
    cam.data.clip_start=.025
    cam.data.clip_end=far
    cam.data.sensor_fit='HORIZONTAL'
    cam.data.sensor_width=base['sensor_mm']
    cam.data.dof.focus_object=None
    cam.data.dof.use_dof=True
    sc.frame_end=offset+end
    if sc.animation_data and sc.animation_data.action:
        for fc in curves(sc.animation_data.action):
            if fc.data_path=='view_settings.exposure':
                fc.keyframe_points.clear()
    # 以降のブラーに必要なガード原画と入口の1/4刻みを含む。
    for n in sorted([*range(-2,end+4),-.25,.25,.75,1.25]):
        p,r,lens,focus,fstop,ev=path(n)
        key(cam,n+offset,location=p,rotation_quaternion=r)
        key(cam.data,n+offset,lens=lens)
        key(cam.data.dof,n+offset,focus_distance=focus,aperture_fstop=fstop)
        key(sc.view_settings,n+offset,exposure=ev)
    linear(cam)
    linear(cam.data)
    return cam


def previous_set(sc,keep):
    """新規舞台と旧舞台の依存グラフをカメラから分離して排他切替。"""
    root=sc.collection
    old=bpy.data.collections.new('Far side of the lens')
    for col in list(root.children):
        old.children.link(col)
        root.children.unlink(col)
    for o in list(root.objects):
        if o not in keep:
            old.objects.link(o)
            root.objects.unlink(o)
    for o in keep:
        if o.name not in root.objects:
            root.objects.link(o)
    root.children.link(old)
    return old


def enable(col,active):
    lc=bpy.context.view_layer.layer_collection.children[col.name]
    if lc.exclude==active:
        lc.exclude=not active
    col.hide_render=not active
