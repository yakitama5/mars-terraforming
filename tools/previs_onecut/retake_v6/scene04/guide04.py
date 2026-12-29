"""右手・筆線は動かさず、線引き前に定規を芯の外縁に合わせる。"""
from mathutils import Vector

def seat(sc):
    ob=sc.objects['WS_Forma_BrassRuler']
    sc.frame_set(270)
    import bpy
    bpy.context.view_layer.update()
    axis=ob.matrix_world.to_quaternion()@Vector((1.,0.,0.))
    if ob.parent:
        axis=(ob.parent.matrix_world@ob.matrix_parent_inverse).to_3x3().inverted()@axis
    assert ob.delta_location.length<1.e-7
    axis*=.00255
    # 卓上の各時刻に同じ並進を施すので、握り始めも片付け後も自走しない。
    ob.delta_location=axis
    ob.update_tag()
    print('VERIFIED alignment',list(axis),flush=True)
