"""描画前の柱状脚検査。FKの入力値と独立に、評価後の関節中心と足底の頂点を測る。"""
import json
from math import atan2,degrees,asin,hypot,cos,sin,pi
import bpy
import numpy as np
from mathutils import Vector,Matrix
from column_math import violations,DUTY
from column import NAMES,SHAPES,START,Z,at,limb_phase,STRIDE,BOTTOM
from huntqa import ground


def sole_ids(body):
    mesh=body.data
    v=np.empty((len(mesh.vertices),3),'f')
    mesh.shape_keys.key_blocks['Shared ankle surface'].data.foreach_get('co',v.ravel())
    ids=[]
    for name,(x,y,*rest) in zip(NAMES,SHAPES):
        center=np.array([x,y])
        subset=np.flatnonzero((v[:,2]<.012)&(np.linalg.norm(v[:,:2]-center,axis=1)<.095))
        surface=subset[np.abs(v[subset,2]-BOTTOM)<1e-6]
        if len(surface)<80:
            raise ValueError((name,len(surface)))
        # 足裏の最も低いパッドを放射状に採取する。
        group=body.vertex_groups[name+'2'].index
        sample=[surface[np.argmin(np.linalg.norm(v[surface,:2]-center,axis=1))]]
        for angle in np.arange(32)*pi/16:
            d=np.array([cos(angle),sin(angle)])
            sample.append(surface[np.argmax(v[surface,:2]@d)])
        for idx in sample:
            if not any(g.group==group and g.weight==1. for g in mesh.vertices[int(idx)].groups):
                raise ValueError('荷重面の剛体ウェイトが異常')
        ids.append(sorted(set(map(int,sample))))
    return ids


def angle(a,b):
    return degrees(atan2(a.cross(b).length,a.dot(b)))


def examine(arm,leg,forward,side,points,f,index):
    bones=[arm.pose.bones[leg+str(j)] for j in range(4)]
    limbs=[b.head for b in bones]
    u,v,w=[b-a for a,b in zip(limbs,limbs[1:])]
    length=(u.length+v.length+w.length)*arm.matrix_world.to_scale().z
    drift=max(abs(vec.length/b.bone.length-1) for vec,b in zip((u,v,w),bones))
    lateral=max(degrees(asin(min(1.,abs(vec.normalized().dot(side))))) for vec in (u,v,w))
    # 長軸回りを含む軸外回転を、局所Zヒンジの向きと元の横軸の角度差から検出。
    twist=max(angle(b.matrix.to_quaternion()@Z,side) for b in bones)
    knee=angle(u,v)
    ankle=angle(v,w)
    pitch=degrees(atan2(u.dot(forward),-u.z))
    polarity=u.cross(v).dot(side)*(1 if index%2==0 else -1)
    gaps=[ground(p) for p in points]
    low=min(gaps)
    center=points.mean(axis=0)
    normal=np.linalg.svd(points-center,full_matrices=False)[2][-1]
    tilt=degrees(atan2(hypot(*normal[:2]),abs(normal[2])))
    phase=limb_phase(at(f),index)/STRIDE
    support=phase<=DUTY[index]
    fails=violations(knee,ankle,lateral,twist,low/length,tilt,support,drift,polarity)
    return dict(upper_deg=pitch,bend_deg=knee,ankle_deg=ankle,side_deg=lateral,twist_deg=twist,
                length_m=length,ground_m=low,high_m=max(gaps),lift_ratio=low/length,
                lift_excluding_foot=low/(length-w.length*arm.matrix_world.to_scale().z),
                tilt_deg=tilt,support=support,phase=phase,center=center.tolist(),joint_world=[
                    list(arm.matrix_world@b.head) for b in bones],errors=fails)


def inspect(sc,folder):
    arm=sc.objects['Armature']
    axes=json.loads(arm['column_axes'])
    forward=Vector(axes['forward'])
    side=Vector(axes['lateral'])
    body=sc.objects['Mammoth • weighted guard hairs'].parent
    ids=sole_ids(body)
    from action_sample import Probe
    performance=Probe(body,forward,side)
    p=np.empty((len(body.data.vertices),3),'f')
    body.data.vertices.foreach_get('co',p.ravel())
    tip_mask=(p[:,0]>.22)&(p[:,2]<.165)
    # 右前足の爪が前後位置だけでは鼻先と重なる。影響骨で識別する。
    groups={g.index for g in body.vertex_groups if g.name in ('tripo::Head_4','tripo::Head_5','bone_18')}
    trunk_ids=np.array([i for i in np.flatnonzero(tip_mask) if
        sum(g.weight for g in body.data.vertices[int(i)].groups if g.group in groups)>.8],dtype=int)
    if len(trunk_ids)<10:
        raise ValueError('鼻先の検査頂点が不足')
    sample=np.vstack((np.eye(3),-np.eye(3),np.random.default_rng(67).normal(size=(38,3))))
    tip=trunk_ids[np.unique(np.argmax(p[trunk_ids]@sample.T,axis=0))].tolist()
    restore=[]
    hull=[]
    for i,(x,y,ankle,*_) in enumerate(SHAPES):
        group=body.vertex_groups[NAMES[i]+'2'].index
        idx=np.flatnonzero((p[:,2]<ankle+.01)&(np.linalg.norm(p[:,:2]-[x,y],axis=1)<.14))
        idx=np.array([j for j in idx if any(g.group==group and g.weight>.85
                       for g in body.data.vertices[int(j)].groups)])
        if len(idx)<100:
            raise ValueError('趾先の検査点が足りない')
        hull.append(idx[np.unique(np.argmax(p[idx]@sample.T,axis=0))].tolist())
    for o in sc.objects:
        if o.type in ('MESH','VOLUME'):
            restore.append((o,o.hide_viewport))
            o.hide_viewport=o!=body
    rows=[]
    errors=[]
    tools=bpy.context.evaluated_depsgraph_get()
    # 検査時は胴体メッシュを常に評価し、描画用の非表示キーで検査を飛ばさない。
    anchors=[None]*4
    touching=[None]*4
    pad_drift=[]
    spans=[]
    drift=[]
    separation=[]
    camera_clearance=[]
    for tick in range(4,sc.frame_end*4+2):
        if tick%4 and tick<4*START-1:
            continue
        f=tick*.25
        sc.frame_set(int(f),subframe=f%1.)
        rig=arm.evaluated_get(tools)
        skin=body.evaluated_get(tools)
        world=skin.matrix_world
        vertices=skin.data.vertices
        if len(vertices)!=len(body.data.vertices):
            raise RuntimeError(f'評価後メッシュに頂点数差 {f}')
        legs=[]
        for i,leg in enumerate(NAMES):
            points=np.array([world@vertices[k].co for k in ids[i]],float)
            record=examine(rig,leg,forward,side,points,f,i)
            legs.append(record)
            if record['errors']:
                errors.append((f,i,record['errors']))
            if record['support']:
                pos=Vector(record['joint_world'][3])
                if anchors[i] is None:
                    anchors[i]=pos
                delta=(pos-anchors[i]).length
                drift.append(delta)
                if delta>.0001:
                    errors.append((f,i,'support_slip'))
            else:
                anchors[i]=None
            if record['ground_m']<=0.:
                xy=points[:,:2]
                if touching[i] is None:
                    touching[i]=xy.copy()
                travel=float(np.linalg.norm(xy-touching[i],axis=1).max())
                pad_drift.append((travel*1000,f,i))
                if travel>=.000044 or record['tilt_deg']>.28:
                    errors.append((f,i,'loaded_pad_moved'))
            else:
                touching[i]=None
        if not any(leg['support'] for leg in legs):
            errors.append((f,-1,'aerial'))
        span=[]
        for i in (0,1):
            left,right=[rig.pose.bones[NAMES[j]+'0'] for j in (i,i+2)]
            rest=rig.matrix_world.to_scale().z*(left.bone.head_local-right.bone.head_local).length
            now=(Vector(legs[i]['joint_world'][0])-Vector(legs[i+2]['joint_world'][0])).length
            span.append(now)
            if abs(now-rest)>.0001 or left.parent!=right.parent or not left.parent:
                errors.append((f,i,'shoulder_span' if i else 'hip_span'))
        spans.append(span)
        edges=[]
        for indices in hull:
            along=[vertices[j].co.dot(forward) for j in indices]
            edges.append((min(along),max(along)))
        gap=min(edges[i+1][0]-edges[i][1] for i in (0,2))*world.to_scale().z
        separation.append((gap,f))
        if gap<.015:
            errors.append((f,-1,'toe_clearance'))
        if 500<=f<=640:
            # 鼻、脚、腹の向こうへレンズが入り込まないか、肌の全頂点を距離検査する。
            local_eye=world.inverted()@sc.camera.matrix_world.translation
            vertices.foreach_get('co',p.ravel())
            p-=np.array(local_eye,dtype='f')
            radius=float(np.sqrt(np.einsum('ij,ij->i',p,p).min())*world.to_scale().z)
            camera_clearance.append((radius,f))
            if radius<sc.camera.data.clip_start+.06:
                errors.append((f,-1,'camera_clearance'))
        height={}
        for name in ('Spine_0','Spine_2','Spine_4','Head_0','Head_1','Head_5'):
            b=rig.pose.bones['tripo::'+name]
            q=(b.matrix@b.bone.matrix_local.inverted()).to_quaternion()
            height[name]=dict(z_m=(b.head.z-b.bone.head_local.z)*rig.matrix_world.to_scale().z,
                roll_deg=degrees(asin((q@side).z)),pitch_deg=degrees(asin((q@forward).z)))
        probes=[world@vertices[k].co for k in tip]
        clearance=min(ground(pt) for pt in probes)
        if clearance<.01:
            errors.append((f,-1,'trunk_contact'))
        rows.append(dict(frame=f,legs=legs,body=height,trunk_ground_m=clearance,
                         camera=list(sc.camera.matrix_world.translation)))
        if f>=635:
            rows[-1]['action']=performance.sample(f,rig,skin,sc.camera)
            if rows[-1]['action']['intersections']:
                errors.append((f,-1,'鼻と頭・牙の交差'))
        if tick%400==0:
            print('EVALUATED',f,'issues',len(errors),flush=True)
    for obj,state in restore:
        obj.hide_viewport=state
    summary=[]
    strikes=[]
    for i,name in enumerate(NAMES):
        ints=[(r['frame'],r['legs'][i]) for r in rows if r['frame'].is_integer() and r['frame']>=545]
        peak=max(ints,key=lambda p:p[1]['bend_deg'])
        seq=[(r['frame'],r['legs'][i]) for r in rows]
        touch=[f for (k,a),(f,b) in zip(seq,seq[1:]) if not a['support'] and b['support'] and 540<=f<=sc.frame_end]
        strikes.extend((f,i) for f in touch)
        cuts=[f for (k,a),(f,b) in zip(seq,seq[1:]) if a['ground_m']>.003>=b['ground_m'] and f>=540]
        support=[m for f,m in seq if m['support']]
        summary.append(dict(leg=name,max_bend_frame=int(peak[0]),key_strike=min(touch,key=lambda f:abs(f-565)),
            landings=touch,first_touch=cuts,pad_samples=len(ids[i]),
            support_highest_low_m=max(m['ground_m'] for m in support),
            peak_support_tilt_deg=max(m['tilt_deg'] for m in support),
            bounds={k:[min(d[k] for f,d in seq),max(d[k] for f,d in seq)]
                for k in ('bend_deg','ankle_deg','upper_deg','side_deg','twist_deg','ground_m','lift_ratio')}))
        if summary[-1]['bounds']['lift_ratio'][1]<.15:
            errors.append((None,i,'歩幅に対する遊脚が低すぎる'))
    strikes.sort()
    if any((b-a)%4!=1 for (_,a),(_,b) in zip(strikes,strikes[1:])):
        errors.append((None,None,'接地順'))
    ticks=[int(r['frame']) for r in rows if r['frame'].is_integer()]
    if ticks!=list(range(1,sc.frame_end+1)):
        errors.append((None,None,'原画の欠測'))
    # 腰、肩、頭蓋の高さは前進と地形変化を除いて相互相関をとる。
    active=[r for r in rows if r['frame']>=610 and r['frame'].is_integer()]
    def channel(name,sig):
        return np.array([r['body'][name][sig] for r in active])
    z=channel('Spine_4','z_m')
    head=channel('Head_0','z_m')
    lag=[float(np.corrcoef(z[5:-5],head[5+j:len(head)-5+j])[0,1]) for j in range(-5,6)]
    wave=dict(shoulder_range_m=float(np.ptp(z)),hip_range_m=float(np.ptp(channel('Spine_0','z_m'))),
              toe_clearance_m_frame=min(separation),camera_clearance_m_frame=min(camera_clearance),
              max_contact_slide_mm_frame_leg=max(pad_drift),
              girth_m={k:[float(fun(np.array(spans)[:,i])) for fun in (min,max)]
                       for i,k in enumerate(('hips','shoulders'))},max_pivot_drift_mm=max(drift)*1000,
              spine_pitch_deg=float(np.ptp(channel('Spine_2','pitch_deg'))),
              roll_correlation=float(np.corrcoef(channel('Spine_0','roll_deg'),channel('Spine_4','roll_deg'))[0,1]),
              head_lag_frames=int(np.argmax(lag))-5,correlation=lag,
              min_trunk_clearance_m=min(r['trunk_ground_m'] for r in rows))
    if not 2<=wave['head_lag_frames']<=4 or wave['roll_correlation']>=0:
        errors.append((None,None,'肩と腰の荷重、頭の追従'))
    stats=dict(axes=axes,source_frames=len(ticks),times=len(rows),evaluated_legs=4*len(rows),body=wave,
        landing_order=strikes,errors=errors,legs=summary,verdict='FAIL' if errors else 'PASS')
    folder.mkdir(exist_ok=True,parents=True)
    (folder/'limbs.json').write_text(json.dumps(rows,allow_nan=False))
    (folder/'column_check.json').write_text(json.dumps(stats,ensure_ascii=False,allow_nan=False,indent=2))
    print('COLUMN_GATE',stats['verdict'],len(errors),errors[:3],flush=True)
    if errors:
        raise ValueError('柱状脚の描画前検査に不合格')
    return stats
