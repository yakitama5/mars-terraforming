"""屈曲した右肘の皮膚が裏返る方向にだけ厚みを戻す。骨・掌・柄は変更しない。"""
import bpy
import numpy as np
from footing import get_xyz
from underfur import scalar
from timing import source
from crook_form import masks,motion,ease

def attach(body,sc):
    xyz=get_xyz(body.data.vertices)*1000
    field1,field2=masks(xyz)
    inner=ease((1.-np.linalg.norm((xyz-[7,-180,664])/[51,49,49],axis=1))/.51)
    mesh=body.data
    mod=body.modifiers.new('Folding | cubital fossa','NODES')
    tree=mod.node_group=bpy.data.node_groups.new('Moving skin | inner elbow','GeometryNodeTree')
    for io in ('INPUT','OUTPUT'):tree.interface.new_socket(name='Geometry',in_out=io,socket_type='NodeSocketGeometry')
    def node(name,**attrs):
        n=tree.nodes.new(name)
        for k,v in attrs.items():setattr(n,k,v)
        return n
    def put(n,**params):
        for k,v in params.items():
            if hasattr(v,'is_output'):tree.links.new(v,n.inputs[k])
            else:n.inputs[k].default_value=v
        return n
    def named(name,values):
        scalar(mesh,name,values)
        return put(node('GeometryNodeInputNamedAttribute',data_type='FLOAT'),Name=name).outputs['Attribute']
    def vector(op,v,w):
        n=node('ShaderNodeVectorMath',operation=op)
        tree.links.new(v,n.inputs[0])
        if op=='SCALE':put(n,Scale=w)
        else:tree.links.new(w,n.inputs[1])
        return n.outputs['Vector']
    root=node('NodeGroupInput').outputs['Geometry']
    pos=node('GeometryNodeInputPosition').outputs[0]
    u=node('ShaderNodeCombineXYZ')
    v=node('ShaderNodeCombineXYZ')
    amount=node('ShaderNodeValue').outputs[0]
    # 反復歩で同じ屈曲が再来する。見切れる時刻やカメラの向きでは切り替えない。
    for f in np.arange(691.,726.,.25):
        first,last=motion(f)
        for n,d in ((u,first),(v,last)):
            for i,x in enumerate(d):
                n.inputs[i].default_value=float(x*.001)
                n.inputs[i].keyframe_insert('default_value',frame=source(float(f)))
        amount.default_value=float(max(ease((f-691.25)/1.)*ease((695.-f)/1.),ease((f-697.)/2.)*ease((712.-min(f,1429.-f))/4.)))
        amount.keyframe_insert('default_value',frame=source(float(f)))
    def layer(n,name,values):
        return vector('SCALE',n.outputs[0],named(name,values))
    pressure=vector('ADD',layer(u,'Inner elbow | bend',field1),layer(v,'Inner elbow | turn',field2))
    base=put(node('GeometryNodeSetPosition'),Geometry=root,Offset=pressure).outputs[0]
    def smooth(geo,selection,weight,steps):
        # UV境界の両側が同じ方向に動くように、結合した一時面だけで近傍を評価する。
        patch=put(node('GeometryNodeSeparateGeometry',domain='POINT'),Geometry=geo,Selection=selection)
        merged=put(node('GeometryNodeMergeByDistance'),Geometry=patch.outputs['Selection'],Distance=.000002).outputs[0]
        roll=put(node('GeometryNodeBlurAttribute',data_type='FLOAT_VECTOR'),Value=pos,Iterations=steps,Weight=1.)
        near=put(node('GeometryNodeSampleNearest',domain='POINT'),Geometry=merged,**{'Sample Position':pos})
        q=put(node('GeometryNodeSampleIndex',data_type='FLOAT_VECTOR',domain='POINT'),Geometry=merged,Value=roll.outputs['Value'],Index=near.outputs['Index'])
        offset=vector('SCALE',vector('SUBTRACT',q.outputs['Value'],pos),weight)
        return put(node('GeometryNodeSetPosition'),Geometry=geo,Selection=selection,Offset=offset).outputs[0]
    strength=named('Inner elbow | join',inner)
    scale=node('ShaderNodeMath',operation='MULTIPLY')
    tree.links.new(strength,scale.inputs[0])
    tree.links.new(amount,scale.inputs[1])
    final=smooth(base,named('Inner elbow | support',np.abs(field1)+np.abs(field2)),scale.outputs[0],7)
    put(node('NodeGroupOutput'),Geometry=final)
    return dict(elbow=int((inner>0).sum()),steps=7)
