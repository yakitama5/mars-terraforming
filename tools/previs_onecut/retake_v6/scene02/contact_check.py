"""評価済みの肌と革巻きの接触。変形後の断面と実カメラの別角度を共通で評価する。"""
import math

import bpy
import numpy as np
import grip
from mathutils import Matrix, Vector, Quaternion
from mathutils.bvhtree import BVHTree
from runners import R,D,U
from huntqa import ground
from stride import marker
from throw import world
from timing import source


def tree(vertices,faces):
    used,mapper=np.unique(faces,return_inverse=True)
    return BVHTree.FromPolygons(vertices[used].tolist(),mapper.reshape(-1,3).tolist(),all_triangles=True)


def contact(xyz,faces,shaft,offset):
    mask=(abs(xyz[:,0])<1.16)&(np.abs(xyz[:,1:])<.06).all(axis=1)
    nearby=faces[mask[faces].any(axis=1)]
    hits=len(tree(xyz,nearby).overlap(shaft)) if len(nearby) else 0
    q=xyz[(np.abs(xyz[:,0]-offset)<.083)&(np.linalg.norm(xyz[:,1:],axis=1)<.017)]
    if not len(q):return dict(hits=hits,gap_mm=None)
    distance=np.array([shaft.find_nearest(Vector(p))[3] for p in q])*1000
    # 四指と母指球の5領域。旧原板と同じ柄の座標に戻す。
    roll=3.46
    y=q[:,1]*math.cos(roll)+q[:,2]*math.sin(roll)
    z=q[:,2]*math.cos(roll)-q[:,1]*math.sin(roll)
    digit=np.digitize(q[:,0]-offset,[-.031,-.002,.029])
    areas=[(digit==i)&(z<.002)for i in range(3,-1,-1)]+[(y>.008)&(z>=.002)]
    return dict(hits=hits,gap_mm=distance.min(),pads_mm=[distance[a].min() if a.any() else None for a in areas],
                under_05mm=int((distance<.5).sum()))


def times():
    return [*sorted(set(range(587,619,4))|{600,612}),*range(619,680),*(k/8 for k in range(680*8,691*8+1))]


def measure(sc,frames):
    a,s,b,w=list(grip.actors(sc))[1]
    old=[o for o in sc.objects if o.type in ('MESH','VOLUME','CURVE') and o not in (b,w) and not o.hide_viewport]
    for o in old:o.hide_viewport=True
    sc.frame_set(651)
    graph=bpy.context.evaluated_depsgraph_get()
    wood=grip.xyz(w,s)
    shaft=tree(wood,grip.faces(w))
    # 質量配分は原板にない。握り中心に加え、木部の長軸中点を別々に追う。
    midpoint=.5*float(wood[:,0].min()+wood[:,0].max())
    faces=grip.faces(b.evaluated_get(graph))
    local=Matrix(s['socket_R'])
    offset=s['holds']['R']
    seq=[]
    for n in frames:
        f=source(n)
        sc.frame_set(int(f),subframe=f%1)
        obj=b.evaluated_get(graph)
        xyz=grip.xyz(obj,s)
        stats=contact(xyz,faces,shaft,offset)
        if 'Nail margin' in b.data.attributes:
            from pad_check import Pads
            if not seq:pads=Pads(xyz,faces,offset)
            stats["opposed"]=pads.evaluate(shaft,xyz)
        base=s.matrix_world
        points=xyz@np.array(base)[:3,:3].T+np.array(base)[:3,3]
        lowest=points[points[:,2].argmin()]
        foot={side:list(marker(a,side)) for side in ('L','R')}
        ankle=min(foot,key=lambda side:foot[side][2])
        axial=(s.matrix_world.to_quaternion().inverted()@((s.matrix_world@local).translation-world(a,'R_Hand'))).x
        sh,e,h=[world(a,'R_'+j) for j in ('Upperarm','Forearm','Hand')]
        delta=(s.matrix_world@local).translation-h
        grip_point=s.matrix_world@Vector((offset,0,0))
        staff_q=s.matrix_world.to_quaternion()
        hand_q=(a.matrix_world@a.pose.bones['R_Hand'].matrix).to_quaternion()
        palm_q=hand_q@local.to_quaternion().inverted()
        inward=palm_q@Quaternion(Vector((1,0,0)),3.46)@(-U)
        def rdu(p):
            return [p.dot(v) for v in (R,D,U)]
        arm=a.pose.bones
        parent=arm['R_Forearm']
        child=arm['R_Hand']
        rest=parent.bone.matrix_local.to_quaternion().inverted()@child.bone.matrix_local.to_quaternion()
        q=(parent.matrix.to_quaternion()@rest).rotation_difference(child.matrix.to_quaternion())
        torso={name:list((a.matrix_world@arm[name].matrix).to_quaternion())for name in ('Waist','Spine02')}
        seq.append(dict(frame=n,source=f,shoulder=list(sh),elbow=list(e),hand=list(h),grip=list(grip_point),
                        shaft_mid=list(base@Vector((midpoint,0,0))),torso=torso,
                        shaft_axis=list(staff_q@Vector((1,0,0))),elbow_local=rdu(e-sh),hand_local=rdu(h-sh),projected_palm_normal=rdu(inward),
                        wrist_from_rest_deg=math.degrees(2*math.atan2(math.hypot(*q[1:]),abs(q.w))),
                        lead_mm=(e-h).dot(D)*1000,elbow_deg=math.degrees((h-e).angle(sh-e)),
                        slip_mm=delta.length*1000,axial_mm=1000*axial,foot=foot,lower=ankle,
                        nearest_plant_source=min(a['plant_contacts'],key=lambda t:abs(t-f)),sole_gap_mm=1000*ground(lowest),**stats))
    timestamps=np.array([item['frame']for item in seq])/30.
    for channel in ('grip','hand','elbow','shoulder','shaft_mid'):
        velocity=np.gradient([r[channel]for r in seq],timestamps,axis=0,edge_order=2)
        for row,v in zip(seq,velocity):
            row[channel+'_mps']=float(np.linalg.norm(v))
            row[channel+'_forward_mps']=float(v@np.asarray(D))
    for o in old:o.hide_viewport=False
    return seq


def views(sc,c,folder,samples):
    # 2方向、同じ実寸画角と時刻。主観カメラには書き込まず、切り替える前の値を保つ。
    import time
    a,s,b,w=list(grip.actors(sc))[1]
    saved=sc.camera
    camera=bpy.data.cameras.new('Finger inspection')
    eye=bpy.data.objects.new(camera.name,camera)
    sc.collection.objects.link(eye)
    eye.parent=s
    camera.lens=58
    camera.clip_start=.01
    camera.dof.use_dof=False
    rd=sc.render
    sc.camera=eye
    out=folder/'views'
    out.mkdir(exist_ok=True)
    for n in samples:
        f=source(n)
        sc.frame_set(int(f),subframe=f%1)
        center=s.matrix_world@Vector((s['holds']['R'],0,0))-.019*U
        for label,offset in [('thumb',.386*R+.253*D+.144*U),('tip',-.227*R+.389*D+.191*U)]:
            p=out/f'{n:04}-{label}.png'
            if p.with_suffix('.json').exists():
                assert c.digest(p)==c.read(p.with_suffix('.json'))['sha256']
                continue
            start=time.monotonic()
            # 柄に追従し、露光中心だけ世界の固定方位を一致させる。露光中は相対運動だけを写す。
            eye.matrix_parent_inverse=s.matrix_world.inverted()
            eye.location=center+offset
            eye.rotation_euler=(-offset).to_track_quat('-Z','Y').to_euler()
            rd.filepath=str(p)
            assert 'FINISHED' in bpy.ops.render.render(write_still=True)
            dt=time.monotonic()-start
            c.write(p.with_suffix('.json'),dict(frame=n,source=f,sha256=c.digest(p),seconds=dt,
                    tracking=s.name,view_offset=list(offset),camera=[list(v) for v in eye.matrix_world],lens=camera.lens,samples=sc.cycles.samples,mb=rd.motion_blur_shutter))
            print('SHOT',p.name,dt,flush=True)
    sc.camera=saved
