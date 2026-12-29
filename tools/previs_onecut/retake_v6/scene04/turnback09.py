"""右前腕の細分後の各面に折り返しを縫い、サブフレームにも追従させる。"""
from pathlib import Path
import bpy,numpy as np
from designer_source import BODY
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]/'assets/v6_retake_assets/scene04'
BAND='Sleeve turnback'

def sew(sc):
    body=sc.objects[BODY]
    source=np.load(ROOT/'turnbackF.npz')
    ix,weights,height=source['ix'],source['weights'],source['height']
    j,i=np.indices((26,80),dtype=float)
    # 折り返しの山を上袖の谷へ斜めに落として、前腕側で立ち上げる。
    tuck=np.exp(-.5*((i-14.2)/3.4)**2-.5*((j-9.6+(i-14.)*.29)/1.88)**2)
    height=height*(1.-.66*tuck.ravel())
    cloth=bpy.data.meshes.new(BAND)
    cloth.from_pydata([(0.,0.,0.)]*len(height),[],source['faces'].tolist())
    cloth.shade_smooth()
    sleeve=bpy.data.objects.new(BAND,cloth)
    sleeve.parent=body
    layer=bpy.context.view_layer
    for coll in body.users_collection:
        if coll.name in ('Artist and chair','Window return • portrait'):coll.objects.link(sleeve)
    if not any(c.name=='Artist and chair'for c in sleeve.users_collection):
        sc.collection.objects.link(sleeve)
    size=np.array(body.matrix_world.to_scale())
    assert np.ptp(size)<.0001,size
    def attr(name,typ,values):
        a=cloth.attributes.new(name,typ,'POINT')
        a.data.foreach_set('value',np.ascontiguousarray(values,'i'if typ=='INT'else'f'))
    for j in range(3):
        attr('v'+str(j),'INT',ix[:,j])
        attr('b'+str(j),'FLOAT',weights[:,j])
    attr('loft','FLOAT',height*.001/size[0])
    mod=sleeve.modifiers.new(BAND,'NODES')
    group=mod.node_group=bpy.data.node_groups.new(BAND,'GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    add=group.nodes.new
    link=group.links.new
    src=add('GeometryNodeObjectInfo')
    src.inputs['Object'].default_value=body
    def field(name,typ):
        a=add('GeometryNodeInputNamedAttribute')
        a.data_type=typ
        a.inputs['Name'].default_value=name
        return a.outputs['Attribute']
    def vector(op,a,b=None):
        node=add('ShaderNodeVectorMath')
        node.operation=op
        link(a,node.inputs[0])
        if b:link(b,node.inputs['Scale' if op=='SCALE' else 1])
        return node.outputs[0]
    def interpolate(value):
        terms=[]
        for j in range(3):
            node=add('GeometryNodeSampleIndex')
            node.data_type='FLOAT_VECTOR'
            node.domain='POINT'
            link(src.outputs['Geometry'],node.inputs['Geometry'])
            link(value,node.inputs['Value'])
            link(field('v'+str(j),'INT'),node.inputs['Index'])
            terms.append(vector('SCALE',node.outputs['Value'],field('b'+str(j),'FLOAT')))
        return vector('ADD',vector('ADD',*terms[:2]),terms[2])
    point=interpolate(add('GeometryNodeInputPosition').outputs[0])
    normal=vector('NORMALIZE',interpolate(add('GeometryNodeInputNormal').outputs[0]))
    move=add('GeometryNodeSetPosition')
    link(add('NodeGroupInput').outputs[0],move.inputs['Geometry'])
    link(point,move.inputs['Position'])
    link(vector('SCALE',normal,field('loft','FLOAT')),move.inputs['Offset'])
    link(move.outputs[0],add('NodeGroupOutput').inputs[0])
    smooth=sleeve.modifiers.new('Crease rounding','SUBSURF')
    smooth.levels=smooth.render_levels=1
    m=bpy.data.materials.new('Flax cuff')
    m.use_nodes=True
    p=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    p.inputs['Base Color'].default_value=(.439,.375,.309,1.)
    p.inputs['Sheen Weight'].default_value=.19
    p.inputs['Roughness'].default_value=.73
    from materials import Shader
    s=Shader(m.node_tree)
    # 縫い代に沿う織り目を布の頂点に持たせ、手首が返っても同じ位置に留める。
    j=np.arange(len(height))
    theta=(j%80)*np.pi/40
    yarn=np.stack((np.cos(theta)*.056,np.sin(theta)*.056,(j//80)*.00272),1)
    field0=cloth.attributes.new('Weave','FLOAT_VECTOR','POINT')
    field0.data.foreach_set('vector',yarn.astype('f').ravel())
    uv=s.node('Attribute',attribute_name='Weave').outputs['Vector']
    tex=s.noise(uv,615.,4,.47)
    fold=s.noise(uv,94.,3,.53)
    bump=s.node('Bump')
    s.set(bump,Height=s.add(s.mul(tex,.27),fold),Distance=.00074,Strength=.386)
    tone=s.mix(s.range(fold,.25,.8),(.335,.261,.204),(.511,.434,.336))
    s.set(p,Base_Color=tone,Normal=bump.outputs[0],Roughness=s.range(tex,.24,.74,.55,.8))
    cloth.materials.append(m)
    layer.update()
    print('VERIFIED band',size,list(c.name for c in sleeve.users_collection),flush=True)
    return sleeve
