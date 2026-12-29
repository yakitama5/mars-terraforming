"""顎に添えた手と定規を押す手。同一の支給骨、皮膚、接触マスクを使う。"""
import numpy as np
from designer_source import BODY, RIG
from finish29 import blend, bump, layer
from knuckle40 import fingers
from materials import Shader
from workshop import drive

PREFIX = 'P56 '


def ease(x):
    x = np.clip(x, 0., 1.)
    return x*x*(3.-2.*x)


def bell(x, radius):
    return np.exp(-(x/radius)**2)


def anatomy(body, rig, pinch):
    """手根から基節へ連続した稜線を作る。変位は mm で K40 の接触検査より上流へ。"""
    m = body.data
    groups = [g.name for g in body.vertex_groups]
    tags = np.array([groups[max(v.groups, key=lambda w:w.weight).group]
                     if v.groups else '' for v in m.vertices])
    n = len(tags)
    rest = np.c_[fingers.read(m, 'position'), np.ones(n)] @ np.array(
        rig.matrix_world.inverted() @ body.matrix_world).T
    scale = 1000.*rig.matrix_world.to_scale().x
    nail = fingers.read(m, 'NB plate')
    cover, mass, hollow, crest, warmth, pad, tilt = np.zeros((7,n))
    bones = rig.data.bones
    for side, sign in [('L', 1.), ('R', -1.)]:
        names = [side+'_'+s for s in ('Index','Mid','Ring','Pinky','Thumb')]
        wrist = bones[side+'_Hand'].matrix_local.inverted()
        ids = (tags == side+"_Hand") | np.isin(tags,[name+str(k) for name in names for k in (1,2,3)])
        x,y,z = ((rest[ids] @ np.array(wrist).T)[:,:3]*scale).T
        cover[ids] = ease((y-1.)/39.)
        dorsal = ease((sign*z+6.+.07*y)/19.)
        # 第1背側骨間筋のふくらみと母指の伸筋に挟まれた窪み。
        tx,ty,tz = np.array(wrist @ bones[names[-1]+'2'].head_local)*scale
        ix,iy,_ = np.array(wrist @ bones[names[0]+'1'].head_local)*scale
        across = (x-ix*.89)/16.
        web = bell(across-.46,1.06)*bell(y-.79*iy,17.)*bell(z-.31*tz,24.)
        cord = bell(x-tx*(.43+.57*y/ty),8.)*bell(y-.76*ty,32.)*bell(z-.54*tz,18.)
        mass[ids] += 1.55*cord - 2.65*web
        hollow[ids] += 1.18*web
        crest[ids] += .62*cord
        for j,name in enumerate(names[:4]):
            # 在来の手首・指のグループ境界を跨いで中手骨頭を拾う。
            end, stop, level = np.array(wrist @ bones[name+'1'].head_local)*scale
            t = np.clip(y/stop,0.,1.)
            axis = end*(.34+.66*t) - 3.*(1.-t)
            across = x-axis
            reach = ease((y-12.)/50.)*ease((stop+3.-y)/33.)
            knuckle = bell(y-stop+4.,15.)*ease((sign*(z-level)+1.)/15.)
            head = knuckle*bell(across,11.)
            rim = bell(y-stop+1.,19.)*bell(across-11.,7.)*dorsal
            ridge = reach*dorsal*bell(across,6.8)
            trough = reach*dorsal*bell(across-10.,7.)
            # 示指と中指の間、親指と示指の間で明るい面を切る。
            mass[ids] += (3.35,2.96,2.45,2.08)[j]*head + 1.65*ridge - 1.62*rim - .94*trough
            hollow[ids] += .83*rim + .54*trough
            warmth[ids] += head
            crest[ids] += .87*ridge + .48*head
        for j,name in enumerate(names):
            sel = np.char.startswith(tags,name)
            def local(k):
                inv = np.array(bones[name+str(k)].matrix_local.inverted())
                return ((rest[sel] @ inv.T)[:,:3]*scale).T
            x,pip,z = local(2)
            a,dip,b = local(3)
            u,v,w = nail[sel].T
            back = ease((sign*np.where(dip>-8.,b,z)+7.)/13.)
            sidewall = ease((abs(np.where(dip>-8.,a,x))-1.)/9.)
            taper = (1.12,.77,1.29,1.55,.74)[j]
            length = dip.max()
            tip = bell(dip-.62*length, .42*length)
            # 基節と中節の軸のくびれ、関節の側副靭帯、末節の爪床を別々に。
            slope = (.16,-.06,.09,-.17,.02)[j]*sign
            tilt[sel] = slope
            joint = bell(pip+slope*x,7.6) + .68*bell(dip-.09*a,5.9)
            shaft = bell(pip+16.,9.5) + .79*bell(dip+13.,8.4)
            mass[sel] += (.37+.63*back)*(
                joint*(1.19+.62*sidewall) - shaft*(.72+.82*sidewall)
                - tip*taper*sidewall*1.37 + .56*bell(u,.89)*bell(v,.94)*ease(w/.5))
            warmth[sel] += .81*joint + .45*tip
            if side == 'L' and j < 2:
                pad[sel] = (1.29,.71)[j]*tip*sidewall*ease((.56-w)/.65)
    # 右手の強く畳まれる一角を実寸で避ける。頂点番号で変位を切らず、
    # 皮膚の変形前の距離を取り、節の反対側まで緩やかに補間する。
    mass *= ease((np.linalg.norm(fingers.read(m,'NB rest')-pinch,axis=1)-13.)/18.)
    m.attributes['K40 flesh'].data.foreach_set('value', np.clip(mass,-1.93,1.93).astype('f'))
    for key,data in [('cover',cover),('hollow',hollow),('crest',crest),
                     ('warmth',warmth),('pad',pad),('tilt',tilt)]:
        attr = m.attributes.new(PREFIX+key,'FLOAT','POINT')
        assert attr.name == PREFIX+key
        attr.data.foreach_set('value', data.astype('f'))
    m.update()


def pressure(body):
    """既存の法線変位の内側へ圧力を加え、評価済みの局所曲率をしわへ渡す。"""
    tree = body.modifiers['K40 Profile'].node_group
    new = tree.nodes.new
    link = tree.links.new
    def source(n,key):
        return n.inputs[key].links[0].from_socket
    flesh = next(n for n in tree.nodes if n.bl_idname=='GeometryNodeInputNamedAttribute'
                 and n.inputs['Name'].default_value=='K40 flesh').outputs['Attribute']
    dest, = [l.to_socket for l in flesh.links]
    gate = source(dest.node,1).node
    assert gate.bl_idname == 'ShaderNodeMapRange'
    # 距離を決める既存の計算を共用。5mm 以内はすべて不動。
    proximity = new('ShaderNodeMapRange')
    proximity.interpolation_type='SMOOTHERSTEP'
    link(source(gate,0),proximity.inputs[0])
    unit = .001/body.matrix_world.to_scale().x
    for k,v in enumerate([19.*unit,7.*unit],1):
        proximity.inputs[k].default_value=v
    pad = new('GeometryNodeInputNamedAttribute')
    pad.data_type='FLOAT'
    pad.inputs['Name'].default_value=PREFIX+'pad'
    add = new('ShaderNodeMath')
    add.operation='MULTIPLY_ADD'
    link(proximity.outputs[0],add.inputs[0])
    link(pad.outputs['Attribute'],add.inputs[1])
    link(flesh,add.inputs[2])
    link(add.outputs[0],dest)
    out = next(n for n in tree.nodes if n.bl_idname=='NodeGroupOutput')
    geometry = source(out,0)
    # 強く曲げた指の内側では近接する法線が交差する。変位ベクトルを
    # 隣接点間で平均した後にだけ接触保護の倍率を掛ける。
    move = geometry.node
    offset = source(move,'Offset').node
    scale = source(offset,0).node
    assert scale.operation=='SCALE' and offset.operation=='ADD'
    raw = new('ShaderNodeVectorMath')
    raw.operation='SCALE'
    link(source(scale,0),raw.inputs[0])
    link(add.outputs[0],raw.inputs['Scale'])
    soften = new('GeometryNodeBlurAttribute')
    soften.data_type='FLOAT_VECTOR'
    soften.inputs['Iterations'].default_value=4
    link(raw.outputs[0],soften.inputs['Value'])
    strength = new('ShaderNodeMath')
    strength.operation='MULTIPLY'
    link(gate.outputs[0],strength.inputs[0])
    strength.inputs[1].default_value=unit
    link(soften.outputs[0],scale.inputs[0])
    link(strength.outputs[0],scale.inputs['Scale'])
    edge = new('GeometryNodeInputMeshEdgeAngle')
    point = new('GeometryNodeFieldOnDomain')
    point.domain='POINT'
    point.data_type='FLOAT'
    link(edge.outputs[0],point.inputs['Value'])
    blur = new('GeometryNodeBlurAttribute')
    blur.data_type='FLOAT'
    blur.inputs['Iterations'].default_value=3
    link(point.outputs[0],blur.inputs['Value'])
    store = new('GeometryNodeStoreNamedAttribute')
    store.data_type='FLOAT'
    store.domain='POINT'
    store.inputs['Name'].default_value=PREFIX+'bend'
    link(geometry,store.inputs['Geometry'])
    link(blur.outputs[0],store.inputs['Value'])
    link(store.outputs[0],out.inputs[0])
    assert all(l.is_valid for l in tree.links)


def skin(body):
    s = Shader(body.active_material.node_tree)
    mul,add,r = s.mul,s.add,s.range
    def field(key):
        return s.node('Attribute',attribute_name=PREFIX+key).outputs['Fac']
    def nb(label):
        return next(n.outputs[0] for n in s.tree.nodes if n.label=='NB '+label)
    def absolute(v):
        return s.calc('ABSOLUTE',v)
    region = r(field('cover'),.01,.97)
    finger = r(s.node('Attribute',attribute_name='K40 digit').outputs['Fac'],.8,.99)
    p = s.node('Attribute',attribute_name='NB rest').outputs['Vector']
    hue = layer(s,p,.044,3.,37.)
    grain = layer(s,p,.25,3.,16.)
    pore = layer(s,p,1.33,2.,32.)
    # 二重の溝は引き継がない。屈曲と局所曲率に応じ、短い一本の弧に強弱を付ける。
    x,pip,dip = s.node('SeparateXYZ',s.node('Attribute',attribute_name='NB joint').outputs['Vector']).outputs[:3]
    stress = r(field('bend'),.135,.267)
    def crease(y,skew):
        arc = add(y,add(mul(x,add(mul(skew,field('tilt')),mul(.028,x))),mul(1.34,grain)))
        span = r(add(absolute(x),mul(-2.,stress)),2.,7.,1.,0.)
        line = r(absolute(arc),.05,1.14,1.,0.)
        return mul(span,line)
    fold = mul(mul(finger,add(.23,mul(.77,stress))),add(crease(pip,1.),mul(.54,crease(dip,-.65))))
    plate = mul(finger,nb('nail'))
    rim = mul(finger,nb('rim'))
    skin = s.mix(r(hue,.18,.83),(.342,.113,.069),(.474,.192,.124))
    skin = s.mix(mul(.64,field('warmth')),skin,(.436,.088,.056))
    skin = s.mix(mul(.67,field('hollow')),skin,(.182,.048,.032))
    skin = s.scale(skin,add(r(grain,.13,.86,.903,1.086),mul(.118,field('crest'))))
    skin = s.mix(add(mul(.25,fold),mul(.46,rim)),skin,(.171,.052,.031))
    u,v,w = s.node('SeparateXYZ',s.node('Attribute',attribute_name='NB plate').outputs['Vector']).outputs[:3]
    bed = s.mix(r(v,-.73,.88),(.365,.107,.089),(.566,.228,.173))
    moon = r(absolute(add(add(v,.84),mul(-.36,mul(u,u)))),.04,.28,1.,0.)
    bed = s.mix(mul(.34,moon),bed,(.684,.368,.268))
    bed = s.mix(nb('free'),bed,(.727,.49,.311))
    color = s.mix(plate,skin,bed)
    height = add(add(mul(.29,pore),mul(.19,grain)),mul(-.31,fold))
    height = add(height,add(mul(-.29,rim),mul(.44,plate)))
    normal = bump(s,s.node('NewGeometry').outputs['Normal'],height,.000233)
    roughness = blend(s,plate,r(grain,.19,.82,.453,.622),r(pore,.15,.88,.267,.332))
    for node in (s.tree.nodes['Principled BSDF'],next(n for n in s.tree.nodes if n.label=='NB middle dermis')):
        def overlay(key):
            return s.plus(s.scale(drive(node,key),add(1.,mul(-1.,region))),s.scale(normal,region))
        s.set(node,Base_Color=s.mix(region,drive(node,'Base Color'),color),
              Normal=overlay('Normal'),Roughness=blend(s,region,drive(node,'Roughness'),roughness))
        if node.label!='NB middle dermis':
            s.set(node,Coat_Normal=overlay('Coat Normal'))
    s.tree.update_tag()
    assert all(l.is_valid for l in s.tree.links)


def install(shot):
    body = shot.sc.objects[BODY]
    # motion12 の評価後の頂点列で、F175〜270 に折り畳まれる面の中心。
    evaluated = body.evaluated_get(shot.office.depsgraph).data
    assert len(evaluated.vertices) == 111079
    pinch = fingers.read(evaluated,'NB rest')[6070]
    anatomy(body,shot.sc.objects[RIG],pinch)
    pressure(body)
    skin(body)
    shot.office.update()
