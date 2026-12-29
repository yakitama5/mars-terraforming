"""同じ尺と目盛り位置を保ち、芯側の縁だけ薄く長い面取りにする。"""
from mathutils import Vector
import bpy

def bevel(sc):
    root=sc.objects['WS_Forma_BrassRuler']
    ob=next(o for o in root.children_recursive if o.type=='MESH')
    bpy.context.view_layer.update()
    mat=ob.matrix_world.to_3x3()
    rel=root.matrix_world.to_quaternion().inverted().to_matrix()@mat
    inv=rel.inverted()
    xyz=[rel@v.co for v in ob.data.vertices]
    high=max(v.z for v in xyz)
    low=min(v.z for v in xyz)
    x=max(v.x for v in xyz)
    count=[0,0]
    for v,p in zip(ob.data.vertices,xyz):
        dx=(x-p.x)*1000.
        h=(p.z-low)*1000.
        if dx<.01 and 3.7<h<3.8:
            v.co+=inv@Vector((0.,0.,low+.00036-p.z))
            count[0]+=1
        if 1.85<dx<1.90 and abs(high-p.z)<.00001:
            v.co+=inv@Vector((x-.00434-p.x,0.,0.))
            count[1]+=1
    ob.data.update()
    bpy.context.view_layer.update()
    print('VERIFIED bevel',count,(high-low)*1000.,flush=True)
    assert min(count)>1
