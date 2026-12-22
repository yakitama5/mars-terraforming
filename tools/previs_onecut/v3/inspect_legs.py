"""側面と斜め前から、接地直前・接地・荷重・屈曲の輪郭を静止して比較する。"""
import bpy
from mathutils import Vector
from column import NAMES,Z


def prepare(sc):
    sc.camera.animation_data_clear()
    sc.camera.data.animation_data_clear()
    sc.render.use_motion_blur=False
    sc.camera.data.dof.use_dof=False
    sc.camera.data.lens=55
    sc.camera.data.clip_start=.015
    body=sc.objects['Mammoth • weighted guard hairs'].parent
    keep={body.name,'Wool undercoat','Ankle wool','Mammoth • weighted guard hairs'}
    for obj in sc.objects:
        if obj.type in ('MESH','VOLUME','CURVES','CURVE') and obj.name not in keep:
            if obj.active_material and obj.active_material.name.startswith('Savanna • dry loam'):
                continue
            obj.animation_data_clear()
            obj.hide_render=True
    # 明暗の境界と外形の判読用に広い補助光を置く。
    source=bpy.data.lights.new('Sole inspection fill','AREA')
    source.energy=230
    source.size=4
    light=bpy.data.objects.new(source.name,source)
    sc.collection.objects.link(light)


def aim(sc,stats,number):
    index,which=divmod(number-101,8)
    leg=stats['legs'][index]
    frame=leg['max_bend_frame'] if which%4==0 else leg['key_strike']+(which%4-2)
    sc.frame_set(int(frame),subframe=frame%1.)
    arm=sc.objects['Armature']
    feet=[arm.matrix_world@arm.pose.bones[NAMES[index]+str(i)].head for i in range(4)]
    left=arm.matrix_world.to_quaternion()@Vector(stats['axes']['lateral'])
    side=left*(1 if index<2 else -1)
    forward=arm.matrix_world.to_quaternion()@Vector(stats['axes']['forward'])
    direction=(side-.13*forward) if which<4 else .62*side+forward*(1 if index%2 else -1)
    camera=sc.camera
    center=feet[3].lerp(feet[0],.48)
    distance=(feet[3]-feet[0]).length*3.44
    camera.location=center+direction.normalized()*distance+Z*.21
    camera.rotation_quaternion=(center-camera.location).to_track_quat('-Z','Y')
    light=sc.objects['Sole inspection fill']
    light.location=center+side*2.5+forward*1.7+Z*2.25
    light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    return dict(source_frame=frame,bone=leg['leg'],aspect='lateral' if which<4 else 'oblique',
                joints=[list(p) for p in feet],camera_world=[list(r) for r in camera.matrix_world],
                sensor_width=camera.data.sensor_width,lens=camera.data.lens)
