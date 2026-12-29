"""カメラ境界の等時刻サンプリング。Blender で評価した投影と画角を照合する。"""
import math
import numpy as np
import bpy


def matrix(value):
    return [list(row) for row in value]


def sample(scene, f, end, offset=0):
    scene.frame_set(math.floor(f),subframe=f%1)
    graph = bpy.context.evaluated_depsgraph_get()
    cam = scene.camera.evaluated_get(graph)
    data, rd = cam.data, scene.render
    width = rd.resolution_x
    height = rd.resolution_y
    px,py = rd.pixel_aspect_x,rd.pixel_aspect_y
    projection = cam.calc_matrix_camera(graph,x=width,y=height,scale_x=px,scale_y=py)
    ratio = width*px/(height*py)
    horizontal = data.sensor_fit=='HORIZONTAL' or (data.sensor_fit=='AUTO' and ratio>=1)
    if horizontal:
        sx,sy = data.sensor_width,data.sensor_width/ratio
    else:
        sx,sy = data.sensor_height*ratio,data.sensor_height
    tangent = [sx/(2*data.lens),sy/(2*data.lens)]
    errors = [abs(2*math.atan(v)-2*math.atan(1/projection[i][i])) for i,v in enumerate(tangent)]
    if max(errors)>1e-5:
        raise ValueError((f,errors))
    pose = cam.matrix_world
    return dict(frame=f,time_s=(f-1)/30,global_time_s=(offset+f-1)/30,
                relative_frame=f-end,camera=cam.name,fps=rd.fps,shutter_frames=rd.motion_blur_shutter,
                shutter_position=rd.motion_blur_position,camera_world=matrix(pose),
                position_m=list(pose.translation),rotation_quaternion_wxyz=list(pose.to_quaternion()),
                projection=matrix(projection),pixel_aspect=[px,py],shift=[data.shift_x,data.shift_y],
                sensor_fit=data.sensor_fit,sensor_mm=sx,sensor_height_mm=sy,
                lens_mm=data.lens,fov_x_rad=2*math.atan(tangent[0]),fov_y_rad=2*math.atan(tangent[1]),
                projection_error_rad=errors,focus_m=data.dof.focus_distance,
                dof_enabled=data.dof.use_dof,fstop=data.dof.aperture_fstop,
                exposure_ev=scene.view_settings.exposure,view_transform=scene.view_settings.view_transform,
                look=scene.view_settings.look,clip_m=[data.clip_start,data.clip_end])


def rotation_delta(a,b):
    # 世界回転 q_b q_a^-1。w が負なら符号を揃え、微小角にも atan2 を使う。
    p,q = [np.array(r['rotation_quaternion_wxyz']) for r in (a,b)]
    s = float(p@q)
    v = p[0]*q[1:]-q[0]*p[1:]-np.cross(q[1:],p[1:])
    if s<0:
        s,v = -s,-v
    mag = np.linalg.norm(v)
    return v*2*math.atan2(mag,s)/max(mag,1e-30)


def difference(a,b):
    d = dict(velocity_world_m_s=np.subtract(b['position_m'],a['position_m']),
             angular_velocity_world_rad_s=rotation_delta(a,b))
    for key in ('lens_mm','fov_x_rad','fov_y_rad','focus_m','fstop','exposure_ev'):
        d[key+'_s'] = b[key]-a[key]
    return d


def weighted(*terms):
    values = {}
    for k in terms[0][1]:
        v = sum(w*row[k] for w,row in terms)
        values[k] = np.asarray(v).tolist()
    return values


def measure(rows,end):
    by_frame = {r['frame']:r for r in rows}
    for f,row in by_frame.items():
        if f-.125 in by_frame and f+.125 in by_frame:
            row.update(weighted((120,difference(by_frame[f-.125],by_frame[f+.125]))))
    origin = by_frame[end]
    edge = {}
    for h in (.25,.125):
        for sign,label in [(-1,'left'),(1,'right')]:
            d1 = difference(origin,by_frame[end+sign*h])
            d2 = difference(origin,by_frame[end+sign*h*2])
            edge[f'{label}_{h}'] = weighted((60*sign/h,d1),(-15*sign/h,d2))
    return dict(terminal=origin,one_sided=edge,
                last_interval=weighted((30,difference(by_frame[end-1],origin))),
                samples=[r for r in rows if 'velocity_world_m_s' in r])
