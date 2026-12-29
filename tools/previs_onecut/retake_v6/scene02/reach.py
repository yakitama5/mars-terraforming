"""前腕と上腕が重なって見える屈曲域で、右上腕の張り出しを骨の向きに沿わせる。"""
import bpy
import numpy as np
from mathutils import Vector
from footing import get_xyz
from olecranon import curve
from underfur import scalar


def attach(body,arm,sc):
    # 既存の肘の平滑化後にだけ変位させ、隣接する革や折れた内側の面へ補正を広げない。
    mesh=body.data
    x,y,z=get_xyz(mesh.vertices).T
    weight=curve((x-.020)/.011)*curve((.051-x)/.012)
    weight*=curve((.021-abs(y+.164))/.01)*curve((.024-abs(z-.666))/.012)
    weight*=np.exp(-((z-.662)/.039)**2-((y+.168)/.047)**2)
    weight*=scalar(mesh,'Pelt only')==0
    weight*=scalar(mesh,'Arm only')>.9999
    label='Outer upper arm'
    scalar(mesh,label,weight)
    mod=body.modifiers.new('Upper arm | lateral contour','NODES')
    tree=mod.node_group=bpy.data.node_groups.new('Flexion | radius','GeometryNodeTree')
    for kind in ('INPUT','OUTPUT'):
        tree.interface.new_socket(name='Geometry',in_out=kind,socket_type='NodeSocketGeometry')
    def node(name,**attrs):
        v=tree.nodes.new(name)
        for k,val in attrs.items():setattr(v,k,val)
        return v
    def put(v,k,x):
        if hasattr(x,'is_output'):tree.links.new(x,v.inputs[k])
        else:v.inputs[k].default_value=x
        return v
    def op(k,a,b):
        v=node('ShaderNodeVectorMath',operation=k)
        put(v,0,a)
        put(v,'Scale' if k=='SCALE' else 1,b)
        return v.outputs['Value' if k=='DOT_PRODUCT' else 'Vector']
    def sensor(name):
        proxy=bpy.data.objects.new('Flexion | '+name,None)
        proxy.empty_display_size=.008
        sc.collection.objects.link(proxy)
        con=proxy.constraints.new('COPY_TRANSFORMS')
        con.target=arm
        con.subtarget=name
        return put(node('GeometryNodeObjectInfo',transform_space='RELATIVE'),'Object',proxy).outputs['Rotation']
    def direction(rotation,v):
        n=node('ShaderNodeVectorRotate',rotation_type='EULER_XYZ')
        put(n,'Vector',v)
        put(n,'Rotation',rotation)
        return n.outputs['Vector']
    upper,fore=[sensor(name)for name in ('R_Upperarm','R_Forearm')]
    yaxis=(0.,1.,0.)
    cosine=op('DOT_PRODUCT',direction(upper,yaxis),direction(fore,yaxis))
    def gate(a,b):
        v=node('ShaderNodeMapRange',interpolation_type='SMOOTHSTEP',clamp=True)
        put(v,'Value',cosine)
        put(v,'From Min',np.cos(np.radians(a)))
        put(v,'From Max',np.cos(np.radians(b)))
        return v.outputs['Result']
    weight_attr=put(node('GeometryNodeInputNamedAttribute',data_type='FLOAT'),'Name',label).outputs['Attribute']
    local=(arm.matrix_world@arm.data.bones['R_Upperarm'].matrix_local).inverted()@body.matrix_world
    offset=direction(upper,local.to_quaternion()@Vector((-.00525,0,0)))
    for f in (weight_attr,gate(121.,117.),gate(96.,110.)):
        offset=op('SCALE',offset,f)
    root=node('NodeGroupInput').outputs['Geometry']
    result=put(node('GeometryNodeSetPosition'),'Geometry',root)
    put(result,'Offset',offset)
    put(node('NodeGroupOutput'),'Geometry',result.outputs['Geometry'])
    return dict(vertices=int((weight>0).sum()),shift_mm=5.25)
