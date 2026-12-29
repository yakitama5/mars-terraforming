"""骨変形後の肘周囲で頂点の速い折れだけを和らげる。衣装や掌の頂点順は変えない。"""
import bpy
import numpy as np
from mathutils import Vector
from footing import get_xyz
from olecranon import curve

def attach(body,arm,sc):
    # 曲げた後の表面から近い点を抽出し、UV縫い目で分断されない仮の面を作る。
    mask='After flexion'
    a=body.data.attributes.new(mask,'FLOAT','POINT')
    v=get_xyz(body.data.vertices)
    x,y,z=v.T
    b=curve((abs(y)-.098)/.033)*curve((.24-abs(y))/.052)
    strength=b*curve((.089-abs(z-.638))/.04)*curve((.073-abs(x))/.033)
    a.data.foreach_set('value',strength.astype('f'))
    mod=body.modifiers.new('Olecranon | skin follows tendon','NODES')
    tree=mod.node_group=bpy.data.node_groups.new('Cortex | deformed continuity','GeometryNodeTree')
    for io in ['INPUT','OUTPUT']:
        tree.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
    def node(name,**attrs):
        obj=tree.nodes.new(name)
        for k,v in attrs.items():setattr(obj,k,v)
        return obj
    def put(n,**values):
        for k,v in values.items():
            if hasattr(v,'is_output'):tree.links.new(v,n.inputs[k])
            else:n.inputs[k].default_value=v
        return n
    root=node('NodeGroupInput').outputs['Geometry']
    pos=node('GeometryNodeInputPosition').outputs[0]
    inf=put(node('GeometryNodeInputNamedAttribute',data_type='FLOAT'),Name=mask).outputs['Attribute']
    piece=put(node('GeometryNodeSeparateGeometry',domain='POINT'),Geometry=root,Selection=inf)
    merged=put(node('GeometryNodeMergeByDistance'),Geometry=piece.outputs['Selection'],Distance=.000002)
    rolled=put(node('GeometryNodeBlurAttribute',data_type='FLOAT_VECTOR'),Value=pos,Iterations=8,Weight=1.)
    index=put(node('GeometryNodeSampleNearest',domain='POINT'),Geometry=merged.outputs['Geometry'],**{'Sample Position':pos})
    source=put(node('GeometryNodeSampleIndex',data_type='FLOAT_VECTOR',domain='POINT'),
               Geometry=merged.outputs['Geometry'],Value=rolled.outputs['Value'],Index=index.outputs['Index'])
    def vector(op,x,y):
        v=node('ShaderNodeVectorMath',operation=op)
        tree.links.new(x,v.inputs[0])
        if op=='SCALE':put(v,Scale=y)
        else:tree.links.new(y,v.inputs[1])
        return v.outputs['Vector']
    offset=vector('SCALE',vector('SUBTRACT',source.outputs['Value'],pos),inf)
    final=put(node('GeometryNodeSetPosition'),Geometry=root,Selection=inf,Offset=offset)
    put(node('NodeGroupOutput'),Geometry=final.outputs['Geometry'])
    # 走路と平行な長い草地からの反射。走り手に追従する近距離の反射板は外す。
    # 半径ではなく進路に沿う長さを決め、土の反射は草の余白に限定する。
    gel=bpy.data.lights.new('Hunt | light returned from dry grass','AREA')
    gel.shape='RECTANGLE'
    gel.size=2.39
    gel.size_y=15.45
    gel.energy=23.5
    gel.color=(.917,.872,.722)
    bounce=bpy.data.objects.new(gel.name,gel)
    sc.collection.objects.link(bounce)
    bounce.location=(4.885,11.52,-23.751)
    along=Vector((.164,.986,0.)).normalized()
    up=Vector((-.127,.021,1.)).normalized()
    from mathutils import Matrix
    across=along.cross(-up).normalized()
    bounce.rotation_euler=Matrix((across,along,across.cross(along))).transposed().to_euler()
    gel.specular_factor=0.
    bounce.visible_glossy=False
    coll=bpy.data.collections.new('Hunt | arm and bodice')
    coll.objects.link(body)
    bounce.light_linking.receiver_collection=coll
    return dict(region=int((strength>.1).sum()),steps=8,target=body.name,bounce=bounce.name,
                location=list(bounce.location),area=gel.size*gel.size_y,power=gel.energy)
