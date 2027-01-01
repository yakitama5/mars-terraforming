"""高精細な原型の近傍三角形で顔の毛束を頭と首の変形に追従させる。"""
import bpy


def anchor(actor,hair):
    """顔の原型から毛束へウェイトだけを渡す。首に近い顎は頭と首が別の割合で動く。"""
    bpy.ops.object.select_all(action='DESELECT')
    for mesh in hair:
        mesh.parent=actor.root
        mesh.select_set(True)
    actor.body.select_set(True)
    bpy.context.view_layer.objects.active=actor.body
    bpy.context.view_layer.update()
    result=bpy.ops.object.data_transfer(data_type='VGROUP_WEIGHTS',vert_mapping='POLYINTERP_NEAREST',
                use_create=True,layers_select_src='ALL',layers_select_dst='NAME',mix_mode='REPLACE')
    if result!={'FINISHED'}:
        raise ValueError("顎のウェイトを毛束へ渡せない")
    for mesh in hair:
        if not mesh.vertex_groups.get("Head") or not all(len(v.groups) for v in mesh.data.vertices):
            raise ValueError("毛束のウェイトがない "+mesh.name)
        deform=mesh.modifiers.new("Groom • skin weights",'ARMATURE')
        deform.object=actor.rig
        deform.use_deform_preserve_volume=True
        mesh.select_set(False)
    bpy.context.view_layer.update()
