"""本番と同じ撮影式を Blender 上で再評価し、マッチカットの比較点を保存する。"""
import json
import math
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent)]
from camera_trace import matrix, sample, measure
from shoot import axis, retake, metal, digest, D, distance, gaze, SKY, look

folder = HERE.parents[1]/'assets/v4_retake_assets/scene01'/sys.argv[sys.argv.index('--')+1]
(folder/'qa').mkdir(exist_ok=True)
settings = json.loads((folder/'settings.json').read_text())
assert digest(Path(bpy.data.filepath))==settings['source']
assert digest(look.SKY)==settings['sky']
for name,sha in settings['scripts'].items():
    assert digest(HERE.parents[1]/name)==sha
sc = bpy.context.scene
metal(sc)
rd = sc.render
rd.fps,rd.fps_base = 30,1
rd.resolution_x,rd.resolution_y = settings['size']
rd.resolution_percentage = 100
rd.use_motion_blur,rd.motion_blur_shutter,rd.motion_blur_position = True,.5,'CENTER'
sc.view_settings.view_transform = 'AgX'
ship = retake(sc)
title = sc.objects['title']
title.hide_render = False
alpha = next(n for n in title.data.materials[0].node_tree.nodes if n.type=='VALUE').outputs[0]
end = 360
assert rd.resolution_y==720
camera = json.loads((folder/'camera.json').read_text())
checkpoints = {r['frame']:r for r in camera['rows']}


def trace(f):
    row = sample(sc,f,end)
    t = row['time_s']
    shift = np.array(D)*(9000*(t-8.75)-distance(t))
    view = np.linalg.inv(row['camera_world'])
    clip = np.asarray(row['projection'])@view
    def project(p):
        v = clip@np.r_[np.array(p),1.]
        return ([640,360]+v[:2]/v[3]*[640,-360]).tolist()
    if f in checkpoints:
        old = checkpoints[f]
        for key in ('camera_world','lens_mm','exposure_ev','focus_m','fstop'):
            assert np.allclose(old[key],row[key],rtol=0,atol=1e-7), (f,key)
    mars = sc.objects['Mars']
    target = mars.matrix_world.translation
    source = sc.objects['Sun_Mars']
    normal = source.matrix_world.to_quaternion()@Vector((0,0,1))
    radius = 17400
    center = np.array(target)
    ray = center-row['position_m']
    ray_length = np.linalg.norm(ray)
    ray /= ray_length
    x = np.cross(ray,[0,0,1])
    x /= np.linalg.norm(x)
    y = np.cross(ray,x)
    offset = center-ray*radius**2/ray_length
    circle = radius*math.sqrt(1-(radius/ray_length)**2)
    angles = np.linspace(0,math.tau,720,endpoint=False)
    points = offset+circle*(np.outer(np.cos(angles),x)+np.outer(np.sin(angles),y))
    uv = np.c_[points,np.ones(len(points))]@clip.T
    px = [640,360]+uv[:,:2]/uv[:,3:]*[640,-360]
    box = np.array([project(title.matrix_world@Vector(v)) for v in title.bound_box])
    row.update(ship_world=matrix(ship.matrix_world),ship_center_px=project(ship.matrix_world.translation),
        mars_center_px=project(center),mars_diameter_px=np.ptp(px,axis=0).tolist(),
        mars_world=matrix(mars.matrix_world),sun_direction=list(normal),
        title_alpha=alpha.default_value,title_world=matrix(title.matrix_world),
        title_bounds_px=[box.min(0).tolist(),box.max(0).tolist()],
        eye_inertial_m=(shift+row['position_m']).tolist(),origin_offset_m=shift.tolist(),
        ship_inertial_m=(shift+ship.matrix_world.translation).tolist(),
        lights={name:dict(matrix_world=matrix(sc.objects[name].matrix_world),energy=sc.objects[name].data.energy)
                for name in ('Sun_Ship','Cold_fill','Mars_bounce','Rim_ship','Sun_Mars')})
    if f==end:
        # 太陽と直交する大円のうち、視点に向く部分を明暗境界の幾何的な比較点とする。
        axis_x = normal.cross(Vector((0,0,1))).normalized()
        axis_y = normal.cross(axis_x)
        arc = []
        for ang in np.linspace(0,math.tau,96,endpoint=False):
            outward = axis_x*math.cos(ang)+axis_y*math.sin(ang)
            pos = target+radius*outward
            if outward.dot(sc.camera.matrix_world.translation-pos)>0:
                arc.append(project(pos))
        row['terminator_px'] = arc
    return row


def tangent(row):
    # F360では積分した追走分の速度と原点移動の速度が一致する。レンズとロール以外の補正は完了済み。
    t = row['time_s']
    pan = .5+.5*math.tanh((t-5.38)/1.92)
    rate = 2*pan*(1-pan)/1.92
    aim = np.array(gaze(t))
    azimuth = math.radians(-15+75*pan)
    right = np.array([math.cos(azimuth),-math.sin(azimuth),0])
    spin = math.radians(rate)*(-75*np.array([0,0,1])+32*right+2*aim)
    velocity = np.array(axis(46.8,23))*286+np.array(D)*9000
    relative = np.subtract(row['ship_inertial_m'],row['eye_inertial_m'])
    depth = relative@aim+10*(1-pan)
    depth_rate = velocity@aim+relative@np.cross(spin,aim)-10*rate
    u = (t-6.5)/5.5
    k = 1-.54*u**3*(10-15*u+6*u*u)
    dk = -.54*30*u*u*(1-u)**2/5.5
    return dict(velocity_world_m_s=[0,0,0],angular_velocity_world_rad_s=spin.tolist(),lens_mm_s=0,
                fov_x_rad_s=0,fov_y_rad_s=0,focus_m_s=depth_rate/k-depth*dk/(k*k),exposure_ev_s=0,
                fstop_s=0,origin_velocity_m_s=[0,0,0],ship_velocity_m_s=velocity.tolist())


# 前シーン側の15fと露光・微分用のガード。次シーンの値は実撮影時に別収録する。
rows = [trace(end+j/8) for j in range(-123,6)]
data = measure(rows,end)
boundary = data['terminal']
data.update(analytic=tangent(boundary),camera_name=sc.camera.name, path='direct',sky_rotation=SKY[:3],
            sky_gain=SKY[3],sky_texture_sha256=settings['sky'],mars_radius=17400,
            grain=dict(seed='frame',sigma=.016),color=sc.view_settings.view_transform,
            projection_max_error=max(max(r['projection_error_rad']) for r in rows),
            units='m, s, rad, Z-up, -Z camera, +Y up',origin_formula='D * (9000 * (t - 8.75) - distance(t))',
            source_sha256=settings['source'],trajectory=settings['scripts'],
            sampler_sha256=digest(Path(__file__)),trace_sha256=digest(HERE.parent/'camera_trace.py'))
assert len(boundary['terminator_px'])>0 and boundary['title_alpha']==1
assert all(np.linalg.norm(np.subtract(estimate['angular_velocity_world_rad_s'],data['analytic']['angular_velocity_world_rad_s']))<.00018
           for estimate in data['one_sided'].values())
(folder/'qa/transfer.json').write_text(json.dumps(data,allow_nan=False))
print('MATCH',boundary['mars_center_px'],boundary['mars_diameter_px'],boundary['title_bounds_px'],data['analytic'])
