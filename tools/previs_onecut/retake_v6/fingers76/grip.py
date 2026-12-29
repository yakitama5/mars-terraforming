"""F239〜331 示指を軸に尺を送り、中指を先に離す。"""
import numpy as np
from designer_source import BODY
from frame04 import ROTATION
from knuckle40 import fingers
from palm56.hand import ease, bell
from materials import Shader
from workshop import drive


def install(shot):
    body = shot.sc.objects[BODY]
    mesh = body.data
    tree = body.modifiers['K40 Profile'].node_group
    names = [g.name for g in body.vertex_groups]
    tags = np.array([names[max(v.groups,key=lambda w:w.weight).group] if v.groups else ''
                     for v in mesh.vertices])
    mid = np.char.startswith(tags, 'L_Mid')
    index = np.char.startswith(tags, 'L_Index')
    _, pip, dip = fingers.read(mesh,'NB joint').T
    side, _, back = fingers.read(mesh,'NB phalanx').T
    axes = np.array(body.matrix_world.to_3x3().inverted() @ ROTATION.to_matrix())*.001

    def node(kind, **props):
        n = tree.nodes.new(kind)
        for k,v in props.items():
            setattr(n,k,v)
        return n

    def plug(n,key,v):
        if hasattr(v,'is_output'):
            tree.links.new(v,n.inputs[key])
        else:
            n.inputs[key].default_value = v

    def field(name,data):
        key = 'F76 '+name
        attr = mesh.attributes.new(key,'FLOAT','POINT')
        attr.data.foreach_set('value',np.ascontiguousarray(data,'f'))
        n = node('GeometryNodeInputNamedAttribute',data_type='FLOAT')
        plug(n,'Name',key)
        return n.outputs['Attribute']

    def pair(op,a,b,vector=False):
        n = node('ShaderNodeVectorMath' if vector else 'ShaderNodeMath',operation=op)
        plug(n,0,a)
        plug(n,'Scale' if op=='SCALE' else 1,b)
        return n.outputs[0]

    def mul(a,b):return pair('MULTIPLY',a,b)
    def shift(a,b):return pair('ADD',a,b,True)
    def scale(a,b):return pair('SCALE',a,b,True)
    frame = node('GeometryNodeInputSceneTime').outputs['Frame']

    def ramp(start,end):
        n = node('ShaderNodeMapRange',interpolation_type='SMOOTHERSTEP')
        for i,v in enumerate((frame,start,end)):plug(n,i,v)
        return n.outputs[0]

    # P65 の圧縮を先に解いてから中指を離す。荷重側は接点を保存。
    store = next(n for n in tree.nodes if n.bl_idname=='GeometryNodeStoreNamedAttribute'
                 and n.inputs['Name'].default_value=='K40 before')
    press = store.inputs['Geometry'].links[0].from_node
    combined = press.inputs['Offset'].links[0].from_node
    middle = combined.inputs[1].links[0].from_node
    assert middle.operation=='SCALE'
    plug(middle,'Scale',mul(middle.inputs['Scale'].links[0].from_socket,ramp(281,263)))
    w = mul(ramp(272,301),ramp(331,312))
    hold = mul(ramp(239,269),ramp(331,317))

    # F307 の定規外接箱の中心→中指 PIP。尺送り中も中心を追う。
    rule = fingers.subjects(shot.sc)['rule']
    target = next(n for n in tree.nodes if n.bl_idname=='GeometryNodeObjectInfo'
                  and n.inputs['Object'].default_value==rule)
    xyz = fingers.read(rule.data,'position') @ np.array(rule.matrix_world.to_3x3()).T
    local = 1000.*xyz @ np.array(ROTATION.to_matrix())
    center = .5*(local.max(0)+local.min(0))
    pivot = shift(target.outputs['Location'],axes@(center+[111.05,-58.35,51.6]))
    position = node('GeometryNodeInputPosition').outputs[0]
    rel = pair('SUBTRACT',position,pivot,True)
    rot = node('ShaderNodeVectorRotate',rotation_type='AXIS_ANGLE')
    plug(rot,'Vector',rel)
    plug(rot,'Axis',axes@np.array([.502,.865,0.])*1000.)
    plug(rot,'Angle',mul(.34,w))
    swing = pair('SUBTRACT',rot.outputs[0],rel,True)
    free = field('release',mid*ease((pip+14.)/30.))
    offset = scale(swing,free)
    # 示指は支持点を保って節だけ高くする。
    arch = index*bell(pip,18.)*ease((pip+31.)/24.)*ease((-dip-1.)/16.)
    offset = shift(offset,scale(axes[:,2],mul(hold,field('arch',5.2*arch))))
    move = node('GeometryNodeSetPosition')
    plug(move,'Geometry',press.outputs[0])
    plug(move,'Offset',offset)
    geo = move.outputs[0]
    for name,mask,time in [
        ('bed',index*ease((dip+3.)/16.)*ease((back+1.)/7.),hold),
        ('flush',mid*ease((dip+10.)/21.),w)]:
        save = node('GeometryNodeStoreNamedAttribute',data_type='FLOAT',domain='POINT')
        plug(save,'Geometry',geo)
        plug(save,'Name','F76 '+name)
        plug(save,'Value',mul(field(name+' mask',mask),time))
        geo = save.outputs[0]
    plug(store,'Geometry',geo)
    # 押した末節の爪床は白みを増し、先に離した指は赤みを取り戻す。
    s = Shader(body.active_material.node_tree)
    p = s.tree.nodes['Principled BSDF']
    def strength(name):
        return s.node('Attribute',attribute_name='F76 '+name).outputs['Fac']
    bed = s.mix(s.mul(.43,strength('bed')),drive(p,'Base Color'),(.709,.384,.244))
    s.set(p,Base_Color=s.mix(s.mul(.37,strength('flush')),bed,(.356,.068,.042)))
    for t in (tree,s.tree):
        assert all(l.is_valid for l in t.links)
        t.update_tag()
    body.update_tag()
    mesh.update()
    shot.office.update()
