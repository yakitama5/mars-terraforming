"""定規に触れる左の2本の指の位置から検査用レンズを構える。映画用のカメラには触れない。"""
import numpy as np
from mathutils import Vector
from frame04 import LOCATION, ROTATION, RIG
from instruments25 import tools

def inspect(shot,group):
    sc=shot.sc
    dg=shot.office.depsgraph
    rig=sc.objects[RIG].evaluated_get(dg)
    ob=tools(sc)[0].evaluated_get(dg)
    points=[rig.matrix_world@rig.pose.bones['L_'+k+'3'].tail for k in ('Index','Mid','Ring','Pinky')]
    palm=rig.matrix_world@rig.pose.bones['L_Mid1'].head
    inv=ob.matrix_world.inverted()
    corners=np.array(ob.bound_box)
    lo=corners.min(0);hi=corners.max(0)
    p=(np.array([inv@q for q in points])-lo)/(hi-lo)
    # 目盛りの端、指先からの視線と、影を見る低い角度の2方向。
    middle=(points[0]+points[1])*.5
    up=(ob.matrix_world.to_3x3()@Vector((0.,0.,1.))).normalized()
    if up.z<0:up.negate()
    target=ob.matrix_world@Vector(lo+np.array([.5,np.mean(p[:3,1]),1.])*(hi-lo))+up*.007
    axis=middle-palm
    axis=(axis-up*axis.dot(up)).normalized()
    tangent=up.cross(axis).normalized()
    if tangent.dot(points[3]-points[0])<0:tangent.negate()
    low=group=='rail67'
    pos=target+axis*(.245 if low else .064)+up*(.084 if low else .272)+tangent*(.068 if low else .026)
    c=sc.camera=shot.cuff_cam
    c.data.lens=46. if low else 50.
    c.location=pos
    c.rotation_mode='QUATERNION'
    c.rotation_quaternion=(target-pos).to_track_quat('-Z','Y')
    shot.office.update()
    room=lambda v:list(ROTATION.inverted()@(v-LOCATION))
    obs=dict(local=room(pos),target=room(target),lens=c.data.lens,tips=p.tolist(),
             inches=((455.6*(1.-p[:,1])-11.9)/25.4).tolist(),contacts=[])
    for q in [*points,target]:
        b,loc,n,i,obj,m=sc.ray_cast(dg,pos,(q-pos).normalized(),distance=(q-pos).length+.014)
        obs['contacts'].append(dict(first=obj.name if b else None,miss_mm=(q-loc).length*1000. if b else None))
    print('RULEVIEW',group,obs,flush=True)
    return obs
