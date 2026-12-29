"""右示指の形状と筆圧。爪と関節は変形前の骨座標に固定。"""
import bpy,numpy as np
from designer_source import RIG,BODY

def pads(sc):
    ob=sc.objects[BODY]
    arm=sc.objects[RIG]
    mesh=ob.data
    n=len(mesh.vertices)
    group=[g.name for g in ob.vertex_groups]
    tags=np.array([group[max(v.groups,key=lambda g:g.weight).group]if v.groups else ''for v in mesh.vertices])
    scale=ob.matrix_world.to_scale().x
    p=np.empty((n,3),'f')
    mesh.vertices.foreach_get('co',p.ravel())
    a=np.array(arm.matrix_world.inverted()@ob.matrix_world)
    pts=np.c_[p,np.ones(n)]@a.T
    shrink=np.zeros(n,'f')
    nail=np.tile(np.array([0.,-3.,-3.],'f'),(n,1))
    joint=np.zeros(n,'f')
    def space(name):
        mat=np.array(arm.data.bones[name].matrix_local.inverted())
        return (pts@mat.T)[:,:3]*(1000.*arm.matrix_world.to_scale().x)
    for finger in ('Index','Mid','Ring','Pinky'):
        key='R_'+finger
        mask=np.char.startswith(tags,key)
        x,y,z=space(key+'3')[mask].T
        h=np.max(y)
        last=y>h*.22
        u=(x-x[last].mean())/(np.ptp(x[last])*.327)
        v=(y/h-.617)/.314
        w=(z[last].mean()-z)/(np.ptp(z[last])*.5)
        nail[mask]=np.column_stack((u,v,w))
        # 指骨側面に沿って末節を絞る。DIPとPIPの二重溝。
        strength=1.18 if finger=='Index' else .77
        shrink[mask]=-strength*np.clip((y/h-.06)/.36,0,1)*np.clip((1.1-y/h)/.36,0,1)*np.minimum(1,u*u)
        for bone in ('2','3'):
            a,b,c=space(key+bone)[mask].T
            joint[mask]+=np.exp(-((b+.17*a)/4.7)**2)*np.clip((4.-c)/9.,0.,1.)
    def attribute(name,typ,data):
        atr=mesh.attributes.new(name,typ,'POINT')
        atr.data.foreach_set('value'if typ=='FLOAT'else'vector',data.ravel())
    attribute('Lateral contour','FLOAT',shrink/(1000.*scale))
    attribute('Plate coords','FLOAT_VECTOR',nail)
    attribute('Dorsal fold','FLOAT',joint)
    attribute('Writing pad','FLOAT',np.isin(tags,['R_Index3','R_Index2']).astype('f'))
    mod=ob.modifiers.new('Pinch • contact','NODES')
    group=mod.node_group=bpy.data.node_groups.new('Writing pads','GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    add=group.nodes.new
    def link(n,k,x):
        if hasattr(x,'is_output'):group.links.new(x,n.inputs[k])
        else:n.inputs[k].default_value=x
    def fld(name):
        n=add('GeometryNodeInputNamedAttribute')
        n.data_type='FLOAT'
        n.inputs['Name'].default_value=name
        return n.outputs['Attribute']
    def calc(op,a,b):
        n=add('ShaderNodeMath')
        n.operation=op
        link(n,0,a);link(n,1,b)
        return n.outputs[0]
    def vec(op,a,b):
        n=add('ShaderNodeVectorMath')
        n.operation=op
        link(n,0,a);link(n,'Scale'if op=='SCALE'else 1,b)
        return n.outputs[0]
    tip=add('GeometryNodeObjectInfo')
    tip.transform_space='RELATIVE'
    tip.inputs['Object'].default_value=next(o for o in sc.objects['WS_Tripo_Pencil4K'].children_recursive if o.type=='MESH')
    proximity=add('GeometryNodeProximity')
    proximity.target_element='FACES'
    link(proximity,0,tip.outputs['Geometry'])
    distance=proximity.outputs['Distance']
    def ease(a,b):
        m=add('ShaderNodeMapRange')
        m.interpolation_type='SMOOTHERSTEP'
        m.clamp=True
        for j,v in enumerate([distance,a*.001/scale,b*.001/scale,1.,0.]):link(m,j,v)
        return m.outputs[0]
    weight=calc('MULTIPLY',fld('Writing pad'),calc('MULTIPLY',.61,ease(.85,3.65)))
    strength=calc('MULTIPLY',weight,calc('MAXIMUM',0.,calc('SUBTRACT',1.,calc('DIVIDE',.00061/scale,distance))))
    delta=vec('SUBTRACT',proximity.outputs['Position'],add('GeometryNodeInputPosition').outputs[0])
    contour=calc('MULTIPLY',fld('Lateral contour'),calc('SUBTRACT',1.,ease(1.25,5.)))
    offset=vec('ADD',vec('SCALE',delta,strength),vec('SCALE',add('GeometryNodeInputNormal').outputs[0],contour))
    move=add('GeometryNodeSetPosition')
    link(move,'Geometry',add('NodeGroupInput').outputs[0])
    link(move,'Offset',offset)
    link(add('NodeGroupOutput'),'Geometry',move.outputs[0])
    bpy.context.view_layer.update()

def enamel(sc):
    from materials import Shader
    from workshop import drive
    body=sc.objects[BODY]
    # level6の古い爪マスクを、今回再計測した右手4指だけ差し替える。
    original=body.data.attributes['Cuticle']
    coord=np.empty((len(original.data),3),'f')
    original.data.foreach_get('vector',coord.ravel())
    fingers=[g.index for g in body.vertex_groups if g.name.startswith(('R_Index','R_Mid','R_Ring','R_Pinky'))]
    for v in body.data.vertices:
        if v.groups and max(v.groups,key=lambda g:g.weight).group in fingers:coord[v.index]=(0.,-4.,-2.)
    original.data.foreach_set('vector',coord.ravel())
    mat=body.active_material
    s=Shader(mat.node_tree)
    p=next(n for n in s.tree.nodes if n.type=='BSDF_PRINCIPLED')
    uv=s.node('Attribute',attribute_name='Plate coords').outputs['Vector']
    x,y,z=s.node('SeparateXYZ',uv).outputs[:3]
    sq=lambda a:s.mul(a,a)
    shape=s.add(s.mul(sq(x),s.add(.71,s.mul(.29,sq(x)))),s.mul(sq(y),s.add(.64,s.mul(.36,sq(y)))))
    # 甘皮側だけカーブを強め、板の根元を薄くなじませる。
    root=s.range(y,-.22,-.85)
    shape=s.add(shape,s.mul(root,s.mul(.195,sq(x))))
    dorsal=s.range(z,.12,.34)
    nail=s.mul(dorsal,s.range(shape,.795,1.075,1.,0.))
    edge=s.mul(dorsal,s.mul(s.range(shape,.79,.993),s.range(shape,1.,1.32,1.,0.)))
    tip=s.range(y,.726,.822)
    ridge=s.noise(s.node('CombineXYZ',s.mul(x,24.),s.mul(y,.47),z).outputs[0],1.13,2,.4)
    hue=s.mix(s.range(y,-.91,.63),(.46,.201,.158),(.62,.294,.242))
    hue=s.vec('MULTIPLY',s.mix(tip,hue,(.872,.692,.522)),s.range(ridge,.14,.91,.942,1.039))
    knuckle=s.node('Attribute',attribute_name='Dorsal fold').outputs['Fac']
    wrinkle=s.add(s.range(knuckle,.56,.626),s.mul(-1.,s.range(knuckle,.655,.756)))
    wrinkle=s.add(s.mul(wrinkle,.53),s.range(knuckle,.86,.974))
    skin=s.mix(s.mul(wrinkle,.386),drive(p,'Base Color'),(.165,.047,.023))
    color=s.mix(nail,s.mix(edge,skin,(.279,.096,.071)),hue)
    # 甲の上では元の微細な凹凸を遮断し、縦の繊維と爪縁だけを法線に加える。
    around=s.mul(dorsal,s.range(shape,.98,2.34,.42,0.))
    gloss=s.calc('MAXIMUM',nail,around)
    base=s.vec('ADD',s.scale(drive(p,'Normal'),s.calc('SUBTRACT',1.,gloss)),s.scale(s.node('NewGeometry').outputs['Normal'],gloss))
    contour=s.node('Bump')
    depth=s.add(s.mul(nail,s.range(ridge,.15,.85,.958,1.)),s.add(s.mul(edge,-.383),s.mul(wrinkle,-.23)))
    s.set(contour,Normal=base,Height=depth,Distance=.00032,Strength=.64)
    def blend(k,goal):return s.add(s.mul(nail,goal),s.mul(s.calc('SUBTRACT',1.,nail),drive(p,k)))
    s.set(p,Base_Color=color,Normal=contour.outputs[0],Coat_Normal=contour.outputs[0],
          Roughness=blend('Roughness',s.range(ridge,.25,.76,.228,.313)),Coat_Weight=blend('Coat Weight',.28),
          Sheen_Weight=blend('Sheen Weight',.013),Subsurface_Weight=blend('Subsurface Weight',.026))
