"""顎を支える左手。細分後の手座標で橈側の腱と母指球の境界を彫る。"""
import numpy as np
from designer_source import BODY, RIG
from knuckle40 import fingers
from materials import Shader, connect
from workshop import drive
from finish29 import layer, blend, bump


def install(shot):
    body = shot.sc.objects[BODY]
    rig = shot.sc.objects[RIG]
    m = body.data
    wrist = rig.data.bones['L_Hand'].matrix_local.inverted()
    transform = wrist @ rig.matrix_world.inverted() @ body.matrix_world
    rest = np.c_[fingers.read(m,'position'), np.ones(len(m.vertices))]
    mm = (rest @ np.array(transform).T)[:,:3] * (1000 * rig.matrix_world.to_scale().x)
    # 布や他の身体が手の座標に重なっても補間に参加させない。
    names = [g.name for g in body.vertex_groups]
    mask = np.array([bool(v.groups) and names[max(v.groups,key=lambda w:w.weight).group]
                     in ('L_Hand','L_Forearm','L_Index1','L_Thumb1','L_Thumb2')
                     for v in m.vertices])
    m.attributes.new('T75 local','FLOAT_VECTOR','POINT').data.foreach_set(
        'vector',np.ascontiguousarray(mm,'f').ravel())
    m.attributes.new('T75 skin','FLOAT','POINT').data.foreach_set('value',mask.astype('f'))
    m.update()
    tree = body.modifiers['K40 Profile'].node_group
    new = tree.nodes.new
    s = Shader(tree)
    add,mul,r = s.add,s.mul,s.range
    def get(key,kind='FLOAT'):
        n = new('GeometryNodeInputNamedAttribute')
        n.data_type = kind
        n.inputs['Name'].default_value = key
        return n.outputs['Attribute']
    def product(*terms):
        a,*tail = terms
        for b in tail:
            a = mul(a,b)
        return a
    def bell(a,b,w):
        t = mul(add(a,-b),1./w)
        return s.calc('EXPONENT',mul(-1.,mul(t,t)))

    x,y,z = s.node('SeparateXYZ',get('T75 local','FLOAT_VECTOR')).outputs[:3]
    frame = new('GeometryNodeInputSceneTime').outputs['Frame']
    area = product(r(get('T75 skin'),.5,.96),r(frame,155.,133.),
                   r(y,-87.,-39.),r(y,130.,109.),r(x,7.,31.),r(z,-46.,-29.),
                   r(add(y,mul(-.8,z)),131.,106.))
    # 橈骨茎状突起、舟状骨上のくぼみ、長・短母指伸筋腱。
    styloid = mul(bell(y,-6.,14.),bell(z,4.,13.))
    hollow = mul(bell(y,30.,19.),bell(z,-1.,10.))
    long = mul(bell(add(z,mul(.38,y)),16.,6.9),bell(y,38.,46.))
    short = mul(bell(add(z,mul(.23,y)),-7.,8.2),bell(y,33.,52.))
    # 示指中手骨頭と第一背側骨間筋。母指中手骨との間の凹みは斜めに走る。
    joint = mul(bell(y,108.,14.),bell(z,8.,13.))
    web = mul(bell(y,76.,17.),bell(z,3.,12.))
    valley = mul(bell(y,78.,23.),bell(add(z,mul(.28,y)),10.,8.))
    thumb = mul(bell(y,77.,14.),bell(z,-27.,12.))
    trough = add(hollow,valley)
    ridge = add(add(long,short),mul(.59,web))
    cap = add(joint,thumb)
    shape = add(add(mul(2.45,styloid),mul(2.28,ridge)),add(mul(2.58,cap),mul(-2.74,trough)))
    # P56 で隣接平均する直前に局所的に置換。接触保護と K40 before は共通。
    blur, = [n for n in tree.nodes if n.bl_idname=='GeometryNodeBlurAttribute'
             and n.data_type=='FLOAT_VECTOR' and n.inputs['Iterations'].default_value==4]
    strength = blur.inputs['Value'].links[0].from_node.inputs['Scale']
    limit = r(get('K40 digit'),.025,.34,3.15,1.94)
    relief = mul(limit,s.calc('TANH',s.calc('DIVIDE',mul(1.49,shape),limit)))
    connect(tree,strength,blend(s,area,strength.links[0].from_socket,relief))
    out = next(n for n in tree.nodes if n.bl_idname=='NodeGroupOutput')
    geo = out.inputs[0].links[0].from_socket
    for name,value,kind in [('T75 force',area,'FLOAT'),
                            ('T75 relief',s.node('CombineXYZ',trough,ridge,cap).outputs[0],'FLOAT_VECTOR')]:
        n = new('GeometryNodeStoreNamedAttribute')
        n.domain = 'POINT'
        n.data_type = kind
        n.inputs['Name'].default_value = name
        tree.links.new(geo,n.inputs['Geometry'])
        tree.links.new(value,n.inputs['Value'])
        geo = n.outputs[0]
    tree.links.new(geo,out.inputs[0])
    assert all(l.is_valid for l in tree.links)
    tree.update_tag()
    dermis(body)
    body.update_tag()
    shot.office.update()


def dermis(body):
    s = Shader(body.active_material.node_tree)
    add,mul,r = s.add,s.mul,s.range
    t = s.node('Attribute',attribute_name='T75 force').outputs['Fac']
    p = s.node('Attribute',attribute_name='T75 local').outputs['Vector']
    a = s.node('Attribute',attribute_name='T75 relief').outputs['Vector']
    trough,ridge,cap = s.node('SeparateXYZ',a).outputs[:3]
    grain = layer(s,p,.49,2.,22.)
    wash = layer(s,p,.085,3.,33.)
    # 窪みと節に赤み。腱の上はやや白く、手首の薄い皺は橈側で途切れる。
    x,y,z = s.node('SeparateXYZ',p).outputs[:3]
    arc = add(add(y,mul(.31,z)),add(mul(.019,mul(z,z)),mul(3.,wash)))
    line = mul(r(s.calc('ABSOLUTE',add(arc,-7.)),.17,1.55,1.,0.),r(x,19.,34.))
    scale = add(add(r(wash,.2,.8,.65,.88),mul(.15,ridge)),mul(-.28,trough))
    tone = s.scale((1.,.94,.95),mul(scale,add(1.,mul(-.19,line))))
    p = s.tree.nodes['Principled BSDF']
    color = drive(p,'Base Color')
    skin = s.vec('MULTIPLY',color,tone)
    skin = s.mix(mul(.32,cap),skin,(.37,.075,.039))
    normal = drive(p,'Normal')
    n = bump(s,normal,add(mul(.65,grain),mul(-.81,line)),.00039)
    s.set(p,Base_Color=s.mix(t,color,skin),
          Roughness=blend(s,t,drive(p,'Roughness'),r(grain,.18,.8,.47,.69)),
          Subsurface_Weight=blend(s,t,drive(p,'Subsurface Weight'),.118),
          Normal=s.plus(s.scale(normal,add(1.,mul(-1.,t))),s.scale(n,t)))
    s.tree.update_tag()
    assert all(l.is_valid for l in s.tree.links)
