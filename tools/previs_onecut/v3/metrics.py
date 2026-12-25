"""原画から独立した時刻・姿勢検査。Blenderに読み込んだシーンを評価する。"""
import bpy
import numpy as np
import json
from mathutils import Vector
from math import degrees, atan2


def deriv(a,b,dt):
    q = b.to_quaternion() @ a.to_quaternion().inverted()
    if q.w < 0:
        q.negate()
    # 微小回転も保持。単精度のacos(w)は、小角度でゼロに丸まる。
    xyz = Vector((q.x,q.y,q.z))
    w = xyz * (2*atan2(xyz.length,q.w)/max(1e-20,xyz.length)/dt)
    return dict(velocity_world_m_s=list((b.translation-a.translation)/dt),
                angular_velocity_world_rad_s=list(w), pan_deg_s=degrees(w.length))


def sample(sc, f, fps):
    sc.frame_set(int(f),subframe=f%1)
    camera = sc.camera
    m = camera.matrix_world.copy()
    data = camera.data
    return m,dict(frame=f,time_s=(f-1)/fps,fps=fps,camera_world=[list(r) for r in m],
                  position_m=list(m.translation),rotation_quaternion_wxyz=list(m.to_quaternion()),
                  lens_mm=data.lens,sensor_mm=data.sensor_width,focus_m=data.dof.focus_distance,
                  fstop=data.dof.aperture_fstop,shutter_frames=sc.render.motion_blur_shutter,
                  exposure_ev=sc.view_settings.exposure,view_transform=sc.view_settings.view_transform,
                  look=sc.view_settings.look)


def local_points(root):
    graph = bpy.context.evaluated_depsgraph_get()
    to_local = root.matrix_world.inverted()
    pieces = []
    for part in root.children_recursive:
        if part.type!='MESH':
            continue
        ob = part.evaluated_get(graph)
        xyz = np.empty((len(ob.data.vertices),3),dtype='f')
        ob.data.vertices.foreach_get('co',xyz.ravel())
        mat = np.array(to_local @ ob.matrix_world)
        xyz = xyz[::max(1,len(xyz)//800)]
        pieces.append(xyz @ mat[:3,:3].T + mat[:3,3])
    return np.concatenate(pieces)


def flight_metrics(sc, folder, sky, sky_hash):
    root = sc.objects['AURORA_ROOT']
    sc.frame_set(121)
    points = local_points(root)
    rows = []
    last = last_ship = None
    for half in range(1,2*sc.frame_end+3):
        f = half/2
        m,row = sample(sc,f,30)
        ship = root.matrix_world.copy()
        if last is not None:
            row.update(deriv(last,m,1/60))
            row['ship_velocity_world_m_s'] = list((ship.translation-last_ship.translation)*60)
        last,last_ship = m,ship
        rel = np.array(m.inverted() @ ship)
        xyz = points @ rel[:3,:3].T + rel[:3,3]
        row['ship_world'] = [list(r) for r in ship]
        row['nearest_sample_m'] = float(np.linalg.norm(xyz,axis=1).min())
        front = xyz[xyz[:,2]<-.30]
        row['ship_visible'] = False
        if len(front):
            uv = .5 + front[:,:2]/front[:,2:]*[-row['lens_mm']/36,row['lens_mm']/20.25]
            row['bounds'] = np.round([uv.min(0),uv.max(0)],6).tolist()
            row['ship_visible'] = bool(np.any(((uv>=0)&(uv<=1)).all(axis=1)))
        row['title_alpha'] = next(n for n in sc.objects['title'].data.materials[0].node_tree.nodes if n.type=='VALUE').outputs[0].default_value
        rows.append(row)
    motion = rows[1:-2]
    report = dict(samples=len(points),rows=motion,nearest_sample_m=min(r['nearest_sample_m'] for r in motion),
                  first_visible=next(r['frame'] for r in motion if r['ship_visible']),
                  unexpected_exits=[r['frame'] for r in motion if r['frame']>=90 and not r['ship_visible']],
                  peak_pan=max((r['pan_deg_s'],r['frame']) for r in motion))
    (folder/'camera.json').write_text(json.dumps(report))
    state = dict(samples=rows[-7::2],sky_texture_sha256=sky_hash,sky_rotation=sky[:3],sky_gain=sky[3],
                 sea=None,mars_center=list(sc.objects['Mars'].location),mars_radius=17400,
                 mars_rotation=list(next(n for n in bpy.data.materials['MARS_surface'].node_tree.nodes if n.type=='MAPPING').inputs['Rotation'].default_value),
                 sun_direction=list(sc.objects['Sun_Mars'].matrix_world.to_quaternion() @ Vector((0,0,1))),
                 star_seed=[3.1,11.7,27.3],transition='cut',units='m, s, rad, Z-up, -Z camera, +Y up')
    (folder/'end_state.json').write_text(json.dumps(state,indent=2))
    print('CAMERA', {k:v for k,v in report.items() if k!='rows'},flush=True)
