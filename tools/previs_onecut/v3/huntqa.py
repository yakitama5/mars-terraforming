"""同じポーズの評価後メッシュで、手指、槍、地面、カメラを比較する。"""
from pathlib import Path
import bpy
import json
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from math import cos,sin,atan2,degrees,hypot
import grip
import metrics
import hunt
import stride


def ground(p):
    from v4.s02_terrain import height,STAGE_ROTATION,ORIGIN
    x,y,z=STAGE_ROTATION.inverted()@(Vector(p)-ORIGIN)
    return z-height(x,y)


def overlap(a,b):
    va,ia=a
    vb,ib=b
    lo=np.maximum(va.min(axis=0),vb.min(axis=0))-.002
    hi=np.minimum(va.max(axis=0),vb.max(axis=0))+.002
    if np.any(lo>hi):
        return 0
    def tree(points,tris):
        p=points[tris]
        keep=((p.min(axis=1)<=hi)&(p.max(axis=1)>=lo)).all(axis=1)
        use,ids=np.unique(tris[keep],return_inverse=True)
        if not len(use):
            return None
        return BVHTree.FromPolygons(points[use].tolist(),ids.reshape(-1,3).tolist(),all_triangles=True)
    ta=tree(va,ia)
    tb=tree(vb,ib) if ta else None
    return len(ta.overlap(tb)) if tb else 0


def bbox(v):
    return np.array([v.min(axis=0),v.max(axis=0)])


def grip_sight(sc,mesh,staff,offset):
    # 劇中カメラから柄の中心と両側へレイを出し、最初に当たる体の部分を記録。
    inv=mesh.matrix_world.inverted()
    eye=inv@sc.camera.matrix_world.translation
    results=[]
    for dx in (-.043,0.,.043):
        location=staff.matrix_world@Vector((offset+dx,0,0))
        hit,q,_,idx=mesh.ray_cast(eye,(inv@location-eye).normalized())
        if not hit:
            results.append(dict(group=None))
            continue
        weights=mesh.data.vertices[mesh.data.polygons[idx].vertices[0]].groups
        results.append(dict(group=mesh.vertex_groups[max(weights,key=lambda w:w.weight).group].name if weights else None,
                            ahead_of_grip_m=(location-sc.camera.matrix_world.translation).length-
                                (mesh.matrix_world@q-sc.camera.matrix_world.translation).length,
                            offset_m=(location-mesh.matrix_world@q).length))
    return results


def hand_report(sc,graph,cache):
    people=[]
    bodies=[]
    shafts=[]
    for j,(arm,g,body,prop) in enumerate(grip.actors(sc)):
        evaluated=body.evaluated_get(graph)
        xyz=grip.xyz(evaluated,g)
        if j not in cache:
            v=grip.xyz(prop,g)
            faces=grip.faces(prop)
            cache[j]=grip.faces(evaluated),BVHTree.FromPolygons(v.tolist(),faces.tolist(),all_triangles=True),bbox(v),v,faces
        triangles,tree,box,wood,faces=cache[j]
        mask=((xyz>=box[0]-.04)&(xyz<=box[1]+.04)).all(axis=1)
        tri=triangles[mask[triangles].any(axis=1)]
        subset,indices=np.unique(tri,return_inverse=True)
        surface=BVHTree.FromPolygons(xyz[subset].tolist(),indices.reshape(-1,3).tolist(),all_triangles=True)
        crossings=surface.overlap(tree)
        count=len(crossings)
        hit_region={}
        if count:
            from collections import Counter
            indices=np.unique(tri[[a for a,b in crossings]])
            x=xyz[indices,0]
            dominant=Counter()
            for idx in indices:
                weights=evaluated.data.vertices[int(idx)].groups
                if weights:
                    dominant[body.vertex_groups[max(weights,key=lambda v:v.weight).group].name]+=1
            hit_region=dict(x_range=[float(x.min()),float(x.max())],bones=dominant.most_common(4))
        if prop.hide_viewport or body.hide_viewport:
            raise RuntimeError('握り検査用メッシュが無効です')
        grips=[]
        for side,offset in g['holds'].items():
            hand=arm.pose.bones[side+'_Hand']
            target=next(c.target for c in hand.constraints if c.type=='COPY_ROTATION')
            actual=arm.matrix_world@hand.matrix
            goal=target.matrix_world
            error=actual.translation-goal.translation
            q=actual.to_quaternion().rotation_difference(goal.to_quaternion())
            degree=degrees(2*atan2(hypot(q.x,q.y,q.z),abs(q.w)))
            near=xyz[(np.abs(xyz[:,0]-offset)<.09)&(np.linalg.norm(xyz[:,1:],axis=1)<.016)]
            distance=np.fromiter((tree.find_nearest(Vector(v))[3] for v in near),dtype=float)
            # 4本の指腹は握りごとの掌固有の向きへ戻して測る。
            roll=target['staff_roll']
            z=near[:,2]*cos(roll)-near[:,1]*sin(roll)
            axial=np.digitize(near[:,0]-offset,[-.031,-.002,.029])
            pads=[]
            for zone in reversed(range(4)):
                d=distance[(axial==zone)&(z<.002)]
                pads.append(round(float(d.min())*1000,5) if len(d) else None)
            contacts=(distance<.0005)
            grips.append(dict(side=side,offset=offset,roll=roll,
                sight=grip_sight(sc,evaluated,g,offset) if sc.frame_current>=658 and not sc.frame_subframe else [],
                center=list(g.matrix_world@Vector((offset,0,0))),
                wrist_error_mm=error.length*1000,wrist_error_deg=degree,
                pads_mm=pads,closest_mm=round(float(distance.min())*1000,5) if len(distance) else None,
                samples=int(contacts.sum()),axial_mm=1000*abs((g.matrix_world.to_quaternion().inverted()@error).x)))
        world=np.array(g.matrix_world)
        end=wood@world[:3,:3].T+world[:3,3]
        points=xyz@world[:3,:3].T+world[:3,3]
        bodies.append((points,triangles))
        shafts.append((end,faces))
        bottom=points[np.argmin(points[:,2])]
        lowest=end[np.argmin(end[:,2])]
        people.append(dict(name=arm.parent.name,hand=arm.name,shaft_hits=count,hit_region=hit_region,grips=grips,
            spear_tip=end[np.argmax(wood[:,0])].tolist(),
            spear_butt=end[np.argmin(wood[:,0])].tolist(),
            floor_z_m=(pelvis:=arm.matrix_world@arm.pose.bones['Pelvis'].head).z-ground(pelvis),
            closest_mm=max(v['closest_mm'] for v in grips),
            forward=list(arm.matrix_world.to_quaternion()@Vector((1,0,0))),
            center_of_mass=g['center_m'],pads_index_to_pinky_mm=grips[0]['pads_mm'],
            toe_markers={side:list(stride.marker(arm,side)) for side in stride.SIDES},
            nearest_support=min(arm.get('plant_contacts',[0]),key=lambda k:abs(k-sc.frame_current_final)),
            sole_world=bottom.tolist(),ground_gap_m=ground(bottom),shaft_ground_m=ground(lowest),
            contact_samples=sum(v["samples"] for v in grips),staff_min_z=float(end[:,2].min()),grip_world=world.tolist(),
            bones={k:list(arm.matrix_world@arm.pose.bones[k].head) for k in ('Head','Pelvis','L_Foot','R_Foot','L_Hand','R_Hand','L_Upperarm','R_Upperarm','L_Forearm','R_Forearm','L_Calf','R_Calf','L_Thigh','R_Thigh','L_ToeBase','R_ToeBase')}))
    for j,p in enumerate(people):
        p['neighbour_hits']=sum(overlap(shafts[j],b) for k,b in enumerate(bodies) if j!=k)
        p['shaft_pairs']=sum(overlap(shafts[j],s) for s in shafts[:j])
    return people


def scan(sc,folder,full):
    cam=sc.camera
    group=sc.objects['Armature']
    stored=[]
    for o in sc.objects:
        if o.type=='VOLUME' or (o.type=='MESH' and not (o.parent and o.parent.type=='ARMATURE' and o.parent!=group) and not o.name.startswith('tripo_node_01a28d7b')):
            stored.append((o,o.hide_viewport))
            o.hide_viewport=True
    cache={}
    rows=[]
    prev=None
    start=1 if full else 618
    times=list(range(start,618))+[v/4 for v in range(2471,4*sc.frame_end+2)]
    motion=[]
    for f in times:
        mat,r=metrics.sample(sc,f,30)
        if prev is not None and f==int(f):
            r.update(metrics.deriv(prev,mat,1/30))
        r.update(source_frame=hunt.clock(f))
        if f>=485:
            r['coat']={key.name:key.value for key in sc.objects['Mammoth • weighted guard hairs'].data.shape_keys.key_blocks}
            r['animal']={b.name:list(group.matrix_world@b.head) for b in group.pose.bones if b.name.endswith('Limb_2') or b.name in ('tripo::Head_0','tripo::Spine_3')}
        if f>=617.75:
            r['hunters']=hand_report(sc,bpy.context.evaluated_depsgraph_get(),cache)
        if f!=int(f):
            motion.append(r)
            continue
        rows.append(r)
        prev=mat
    for o,state in stored:
        o.hide_viewport=state
    sc.frame_set(sc.frame_end)
    from flight import SKY
    from look import SKY as galaxy
    import hashlib
    end=dict(samples=rows[-3:],sea=None,sky=sc.world.name,units='m, s, rad, Z-up, -Z camera, +Y up',
             sky_rotation=SKY[:3],sky_gain=SKY[3],sky_texture_sha256=hashlib.sha256(galaxy.read_bytes()).hexdigest(),
             lens_rate_mm_s=(rows[-1]['lens_mm']-rows[-2]['lens_mm'])*30,
             focus_rate_m_s=(rows[-1]['focus_m']-rows[-2]['focus_m'])*30,
             exposure_rate_ev_s=(rows[-1]['exposure_ev']-rows[-2]['exposure_ev'])*30,
             actors={name:[list(x) for x in sc.objects[name].matrix_world] for name in ('Woolly Mammoth','Hunter A','Hunter B','Hunter C')},
             sun={o.name:dict(energy=o.data.energy,color=list(o.data.color),direction=list(o.matrix_world.to_quaternion()@Vector((0,0,1)))) for o in sc.objects if o.type=='LIGHT' and o.data.type=='SUN' and not o.hide_render},
             world_values={n.name:n.outputs[0].default_value for n in sc.world.node_tree.nodes if n.type=='VALUE'},
             world_colors={n.name:list(n.outputs[0].default_value) for n in sc.world.node_tree.nodes if n.type=='RGB'},
             field_clock=hunt.clock(sc.frame_end),field_rate=24/hunt.SCALE,
             cloud_transforms={o.name:[list(row) for row in o.matrix_world] for o in sc.objects if o.type=='VOLUME' and not o.hide_render},
             fur={k.name:k.value for k in sc.objects['Mammoth • weighted guard hairs'].data.shape_keys.key_blocks})
    pairs=[(r['frame'],p) for r in rows+motion for p in r.get('hunters',[])]
    grips=[v for f,p in pairs for v in p['grips']]
    report=dict(rows=rows,subframe_checks=len(motion),shaft_tests=len(pairs),grip_tests=len(grips),
        wrist_mm=max(v['wrist_error_mm'] for v in grips),
        wrist_angle_deg=max(v['wrist_error_deg'] for v in grips),
        axial_mm=max(v['axial_mm'] for v in grips),
        min_samples=min(v['samples'] for v in grips),
        hits=[(f,p['name'],k,p[k]) for f,p in pairs for k in ('shaft_hits','neighbour_hits','shaft_pairs') if p[k]],
        min_staff_ground_m=min(p['shaft_ground_m'] for f,p in pairs),
        min_sole_ground_m=min(p['ground_gap_m'] for f,p in pairs),
        max_grip_gap_mm=max(p['closest_mm'] for f,p in pairs))
    (folder/'subframes.json').write_text(json.dumps(motion))
    (folder/'camera.json').write_text(json.dumps(report))
    (folder/'end_state.json').write_text(json.dumps(end))
    print('HUNT_CONTACT',len(report['hits']),report['hits'][:8],report['max_grip_gap_mm'],flush=True)
