"""製図面の上で立ち上がる発光材。元の3D継手と紙の同じ座標で受光を解く。"""
from math import cos, sin, radians
import numpy as np
from blocking8 import mix, ease

START, STOP = 424, 542
RIBS, BOUNCE = 'Hoop01', 'Paper01'
PILOT = (445, 459, 473, 489, 504, 518, 534)
TIP = 110.54


def projection(row, foot, axis, paper):
    # 実際の軸線上のステーション、同じ光線がその背後の紙に当たる距離を測る。
    c = row['camera']
    m = np.linalg.inv(np.asarray(c['camera_world']))
    camera = np.asarray(c['position_m'])
    datum = np.asarray(foot)
    px = c['lens_mm']*1280./c['sensor_mm']
    values = {}
    for label, height in [('foot',.102),('section',56.),('tip', TIP)]:
        point = datum+height*row['launch']['scale']*np.asarray(axis)
        xyz = m[:3,:3]@point+m[:3,3]
        z = -xyz[2]
        ray = point-camera
        back = (paper[2]-camera[2])/ray[2] if ray[2]<-1.e-5 else None
        values[label] = dict(x=640.+xyz[0]*px/z,y=360.-xyz[1]*px/z,
                             z=z,sheet=z*back if back else None)
    return values


def plan(k, row, foot, axis, paper):
    camera = row['camera']
    planes = projection(row,foot,axis,paper)
    f = k-87
    open_lens = ease(f,425.,465.)*(1.-ease(f,503.,543.))
    # 先端と足元は読める幅を残し、中心の継手が紙面から離れた時に奥行きが生じる。
    middle = planes['section']['z']
    weight = ease(f,432.,461.)*(1.-ease(f,501.,543.))
    distance = mix(camera['focus_m'],middle,weight)
    pupil = mix(1./camera['fstop'],1./4.67,open_lens)
    factor = camera['lens_mm']**2 * 1280./(1000.*camera['sensor_mm'])*pupil
    for point in planes.values():
        point['coc_px'] = abs(1./point['z']-1./distance)*factor
        if point['sheet']:
            point['sheet_coc_px'] = abs(1./point['sheet']-1./distance)*factor
    return dict(focus_m=distance,fstop=1./pupil,original_m=camera['focus_m'],
                original_fstop=camera['fstop'],planes=planes)


def wire(tree):
    from materials import Shader
    s = Shader(tree)
    p, = [n for n in tree.nodes if n.type=='BSDF_PRINCIPLED']
    # カメラの向きには固定しない。模型の手前側へ回る灯りと反対側の冷たい返りを分ける。
    pos = s.node('TexCoord').outputs['Object']
    x,y,_ = s.node('SeparateXYZ',pos).outputs
    ring = s.node('CombineXYZ',x,y,0.).outputs[0]
    normal = s.node('VectorMath',ring,operation='NORMALIZE').outputs['Vector']
    facing = s.vec('DOT_PRODUCT',normal,(.262,-.965,0.))
    front = s.range(facing,-.81,.825)
    amount = s.value('Lift8 bright side',0.)
    emission = tuple(p.inputs['Emission Color'].default_value[:3])
    strength = p.inputs['Emission Strength'].default_value
    assert abs(strength-1.16)<1.e-5
    color = s.mix(front,(.273,.372,.474),(1.,.693,.342))
    power = s.add(.258,s.mul(1.21,front))
    s.set(p,Emission_Color=s.mix(amount,emission,color),
          Emission_Strength=s.add(strength,s.mul(amount,s.add(-strength,power))))
    assert all(link.is_valid for link in tree.links)
    tree.update_tag()
    return amount


def line_irradiance(s, position, anchor, direction, length, radius):
    # 紙の点 x から線上の点 a+t*d への逆二乗と入射角の積
    # (a.z + t*d.z) / |x-a-t*d|³ を区間全体で積分する。
    # 横断面に幅を持つ発光材を表すため垂直距離の二乗に半径の二乗を加える。
    dot = lambda a,b:s.vec('DOT_PRODUCT',a,b)
    sub = lambda a,b:s.calc('SUBTRACT',a,b)
    div = lambda a,b:s.calc('DIVIDE',a,b)
    offset = s.vec('SUBTRACT',position,anchor)
    u = dot(offset,direction)
    perp = s.vec('SUBTRACT',offset,s.scale(direction,u))
    r2 = s.add(dot(perp,perp),radius**2)
    rise = s.node('SeparateXYZ',direction).outputs[2]
    height = s.mul(-1.,s.node('SeparateXYZ',perp).outputs[2])
    slope = div(height,r2)

    def primitive(t):
        delta = sub(t,u)
        distance = s.calc('SQRT',s.add(r2,s.mul(delta,delta)))
        return div(sub(s.mul(delta,slope),rise),distance)

    return s.calc('MAXIMUM',0.,sub(primitive(length),primitive(0.)))


def reflection(tree, origin, length, width, cross):
    from materials import Shader
    from workshop import drive
    s = Shader(tree)
    p, = [n for n in tree.nodes if n.type=='BSDF_PRINCIPLED']
    out, = [n for n in tree.nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
    before = out.inputs['Surface'].links[0].from_socket
    position = s.node('NewGeometry').outputs['Position']
    angle = s.node('CombineXYZ',0.,0.,1.)
    direction = angle.outputs[0]
    # 胴の線光源と、下端に実在する3本の短いノズルの縁。墨の吸収を保持する。
    anchor = s.plus(origin,s.scale(direction,4.*width))
    energy = line_irradiance(s,position,anchor,direction,length-4.*width,.0218)
    for x in (-5.135,0.,5.135):
        bell = s.plus(origin,tuple(x*width*v for v in cross))
        intensity = line_irradiance(s,position,bell,direction,width*4.12,.0079)
        energy = s.add(energy,s.mul(.148,intensity))
    amount = s.value('Lift8 paper return',0.)
    color = s.vec('MULTIPLY',drive(p,'Base Color'),(1.,.782,.449))
    returned = s.node('Emission',color,s.mul(amount,energy))
    s.out(out,'Surface',s.node('AddShader',before,returned.outputs[0]).outputs[0])
    assert all(link.is_valid for link in tree.links)
    tree.update_tag()
    return amount,angle


class Lift:
    def __init__(self, shot, take):
        from mathutils import Vector
        from stage04 import FOOT, ORBIT
        from projection import MODEL
        self.wires = [wire(obj.data.materials[0].node_tree) for obj in shot.build.frames]
        assert len(self.wires)==3
        self.paper = tuple(FOOT)
        self.take = take
        self.sheet = None
        if take==BOUNCE:
            tree = shot.sc.objects['WS_Blueprint_Sheet'].active_material.node_tree
            self.sheet = reflection(tree,tuple(FOOT),TIP*MODEL,MODEL,
                                    tuple(ORBIT@Vector((1.,0.,0.))))
        else:
            assert take==RIBS

    def update(self, shot, k, row):
        from stage04 import FOOT, ORBIT
        from mathutils import Vector
        from projection import MODEL
        f = k-87
        assert START<=f<=STOP and abs(row['launch']['scale']-MODEL)<1.e-7
        theta = radians(row['launch']['degrees'])
        axis = ORBIT@Vector((0.,cos(theta),sin(theta)))
        foot = FOOT+Vector((0.,0.,.154*(1.-theta/radians(90))*MODEL))
        detail = plan(k,row,tuple(foot),tuple(axis),self.paper)
        shader = ease(f,433.,463.)*(1.-ease(f,505.,543.))
        for strength in self.wires:
            strength.default_value = shader
        power = 0.
        bias = 1.
        if self.sheet:
            amount, angle = self.sheet
            for socket, value in zip(angle.inputs,axis,strict=True):
                socket.default_value = value
            phase = ease(f,438.,464.)*(1.-ease(f,506.,539.))
            power = .0107*phase
            amount.default_value = power
            bias = 1.-.39*phase
            lamp = shot.study.lamps['Print'][0]
            lamp.data.energy *= bias
            row['lights'][lamp.name] = lamp.data.energy
        return dict(take=self.take,**detail,phase=shader,reflection=power,light_ratio=bias,
                    axis=list(axis),origin=list(foot))
