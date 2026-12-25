"""握りを掌側・甲側・軸方向から確認する。"""
from mathutils import Vector
import bpy
import bmesh
import grip


def prepare(sc):
    sc.frame_set(692)
    graph=bpy.context.evaluated_depsgraph_get()
    # 走者の胴体と逆の腕による遮蔽を除き、評価済みの手と手首を表面のまま抜き出す。
    sections=[]
    for i,(arm,sensor,skin,wood) in enumerate(grip.actors(sc)):
        evaluated=skin.evaluated_get(graph)
        if i==2:
            original=bpy.data.meshes.new_from_object(evaluated,depsgraph=graph)
            sections.append((i,'Full',original,evaluated.matrix_world.copy()))
        for side in sensor['holds']:
            data=bpy.data.meshes.new_from_object(evaluated,preserve_all_data_layers=True,depsgraph=graph)
            weights={g.index for g in skin.vertex_groups if g.name.startswith(side+'_') and
                     g.name.split('_',1)[1].startswith(('Hand','Forearm','Mid','Index','Thumb','Pinky','Ring'))}
            remove=[v.index for v in data.vertices if sum(g.weight for g in v.groups if g.group in weights)<.5]
            bm=bmesh.new()
            bm.from_mesh(data)
            bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm,geom=[bm.verts[k] for k in remove],context='VERTS')
            bm.to_mesh(data)
            bm.free()
            if len(data.polygons)<100:
                raise ValueError('手の切り出しに失敗')
            sections.append((i,side,data,evaluated.matrix_world.copy()))
    sc.camera.animation_data_clear()
    sc.camera.data.animation_data_clear()
    sc.render.use_motion_blur=False
    sc.camera.data.dof.use_dof=False
    sc.camera.delta_location=(0,0,0)
    sc.camera.delta_rotation_quaternion=(1,0,0,0)
    sc.camera.data.shift_x=sc.camera.data.shift_y=0
    sc.camera.data.lens=46
    sc.camera.data.clip_start=.002
    for obj in sc.objects:
        if obj.type in ('MESH','VOLUME','LIGHT'):
            obj.animation_data_clear()
            obj.hide_render=True
    for i,side,data,matrix in sections:
        obj=bpy.data.objects.new(f'Grip section {i}{side}',data)
        sc.collection.objects.link(obj)
        obj.matrix_world=matrix
    for number,location in enumerate(((1,1,2),(-1,-.5,.8),(.5,-1,-.4))):
        light=bpy.data.lights.new(f'Softbox {number}','AREA')
        light.energy=(80,55,20)[number]
        light.size=1.8
        ob=bpy.data.objects.new(light.name,light)
        sc.collection.objects.link(ob)
    sc.world=bpy.data.worlds.new('Inspection')
    sc.world.color=(.052,.052,.052)


def aim(sc,number):
    actors=list(grip.actors(sc))
    uncut=number>=13
    socket,side=divmod((number-4 if uncut else number-1),3)
    actor,hand=[(0,'R'),(0,'L'),(1,'R'),(2,'L')][socket]
    for i,(_,staff,body,prop) in enumerate(actors):
        prop.hide_render=i!=actor
        for s in staff['holds']:
            sc.objects[f'Grip section {i}{s}'].hide_render=uncut or (i,s)!=(actor,hand)
    sc.objects['Grip section 2Full'].hide_render=not uncut
    arm,g,skin,wood=actors[actor]
    camera=sc.camera
    center=g.matrix_world @ Vector((g['holds'][hand],0,0))
    axis=[(0,.52,.17),(0,-.50,-.135),(.53,.074,.083)][side]
    from mathutils import Quaternion
    roll=arm.pose.bones[hand+'_Hand'].constraints[0].target['staff_roll']
    camera.location=center+g.matrix_world.to_quaternion()@Quaternion((1,0,0),roll)@Vector(axis)
    if uncut:
        elbow=arm.matrix_world@arm.pose.bones['L_Forearm'].head
        center=center.lerp(elbow,.4)
        sideview=arm.matrix_world.to_quaternion()
        camera.location=center+sideview@Vector(((.3,.71,.05),(-.45,.67,-.19),(.14,.49,-.46))[side])
    camera.rotation_quaternion=(center-camera.location).to_track_quat('-Z','Y')
    for i,off in enumerate(((1,1,2),(-1,-.5,.8),(.5,-1,-.4))):
        light=sc.objects[f'Softbox {i}']
        light.location=center+Vector(off)
        light.rotation_euler=(-Vector(off)).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
